# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""
AI client factory — BYOK (Bring Your Own Key).

Supports Anthropic, OpenAI, OpenRouter, and any OpenAI-compatible server
(Ollama, LM Studio, vLLM, llama.cpp, DeepSeek, Groq, Together, a corporate
gateway, ...) at a base URL the user supplies. Keys come from `.env`
(system-wide default) or per-user `UserSettings` (overrides env). No
cloud-managed keys.

OpenRouter is a unified gateway that resells access to Claude / GPT /
Gemini / Llama / Mistral / etc. behind a single key. We talk to it via
the OpenAI-compatible chat-completions endpoint at
`https://openrouter.ai/api/v1`, with `model` set to a vendor-prefixed
slug like `anthropic/claude-opus-5.6`.
"""
from enum import Enum
from typing import AsyncIterator, Optional
from urllib.parse import urlparse
import logging
import re

from backend.config import settings
from backend.core.crypto import decrypt_safe
from backend.core.exceptions import AIKeyMissingError, AIProviderError, AIRefusalError

logger = logging.getLogger(__name__)


class AIProvider(str, Enum):
    ANTHROPIC = "anthropic"
    OPENAI = "openai"
    OPENROUTER = "openrouter"
    # Any server that speaks OpenAI's /chat/completions. It has no default
    # model and the key is optional (local servers usually take none).
    OPENAI_COMPATIBLE = "openai_compatible"


PROVIDER_DEFAULTS = {
    AIProvider.ANTHROPIC:  "claude-sonnet-5-6",
    AIProvider.OPENAI:     "gpt-6.1-terra",
    # OpenRouter BYOK users pay their own bill — default to a premium
    # model so the experience matches the gateway's value prop. Users
    # can pick a cheaper model in Settings → Model dropdown.
    AIProvider.OPENROUTER: "anthropic/claude-opus-5.6",
    # No sensible default — the model name depends entirely on the server.
    AIProvider.OPENAI_COMPATIBLE: "",
}

# Models a provider has withdrawn, and what serves the same request now. A
# saved choice outlives the dropdown it was picked from, so it is mapped here
# instead of failing on every call.
RETIRED_MODELS = {
    "anthropic/claude-opus-4.6-fast": "anthropic/claude-opus-4.6",
}

# Current models think before they answer, and every provider counts that
# thinking against the output limit. The callers' limits are sized for the
# answer alone (50 tokens for a headline), so a thinking model could spend all
# of it and return nothing. These are added on top; only tokens actually used
# are billed.
_SHORT_ANSWER_TOKENS = 1500
_THINKING_ROOM_SHORT = 4000
_THINKING_ROOM_LONG = 16000


def thinks_by_default(model: str) -> bool:
    """Whether this Claude, GPT or Gemini model thinks when a request doesn't
    mention it. Takes both spellings: `claude-opus-5-6` and OpenRouter's
    `anthropic/claude-opus-5.6`. A Claude or GPT newer than this list counts
    as thinking; a name from any other family doesn't."""
    name = (model or "").lower().rsplit("/", 1)[-1]
    if name.startswith("claude"):
        m = re.match(r"claude-(?:[a-z]+-)?(\d+)", name)
        return m is None or int(m.group(1)) >= 5
    if name.startswith("gpt-"):
        m = re.match(r"gpt-(\d+)(?:\.(\d+))?", name)
        if m is None or "chat" in name:
            return False
        major, minor = int(m.group(1)), int(m.group(2) or 0)
        # 5.1 to 5.4 answer directly unless they are asked to think.
        return major >= 6 or (major == 5 and (minor == 0 or minor >= 5))
    if name.startswith(("o1", "o3", "o4")):
        return True
    if name.startswith("gemini-"):
        m = re.match(r"gemini-(\d+)", name)
        return m is not None and int(m.group(1)) >= 3
    return False


def thinking_plan(model: str, max_tokens: int) -> tuple[int, Optional[str]]:
    """(output limit to send, effort to ask for or None for the model's own).

    A short answer (a headline, a search term, a chat turn) asks for low
    effort: quick, and cheap. A long one (picking clips, writing a scene)
    keeps the model's default.
    """
    if not thinks_by_default(model):
        return max_tokens, None
    if max_tokens > _SHORT_ANSWER_TOKENS:
        return max_tokens + _THINKING_ROOM_LONG, None
    # The Lite models already default to less than "low", and the Pro ones
    # don't all accept it.
    name = model.lower()
    effort = None if ("-lite" in name or "-pro" in name) else "low"
    return max_tokens + _THINKING_ROOM_SHORT, effort


def _check_ending(model: str, reason: Optional[str], got_text: bool) -> None:
    """Say why an answer is missing or cut, instead of passing on silence."""
    if reason in ("refusal", "content_filter") and not got_text:
        raise AIRefusalError(
            f"{model} declined this request (the provider's safety check). "
            "Try rewording it, or pick another model in Settings → AI Provider."
        )
    if reason in ("max_tokens", "length"):
        logger.warning("%s hit its output limit; the answer is %s",
                       model, "cut short" if got_text else "empty")


# The OpenAI SDK refuses an empty api_key, but local servers ignore it.
_NO_KEY_PLACEHOLDER = "not-needed"

# The longest silence allowed on a stream. A thinking model sends nothing
# while it thinks.
_THINKING_TIMEOUT_S = 180.0


def normalize_base_url(raw: Optional[str]) -> str:
    """Validate a user-supplied OpenAI-compatible base URL; return it without
    a trailing slash, or "" when empty.

    Raises ValueError for anything that isn't an http(s) URL with a host.
    The URL is used as given (e.g. `http://localhost:11434/v1`); we don't
    guess a `/v1` suffix because servers disagree on it.
    """
    url = (raw or "").strip()
    if not url:
        return ""
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            "Base URL must start with http:// or https:// and include a host, "
            "e.g. http://localhost:11434/v1"
        )
    return url.rstrip("/")

# OpenRouter's optional app-name headers: they name the app on the public
# rankings at openrouter.ai/rankings. The same two values for everyone, and
# nothing about the user; they go to OpenRouter only.
_OPENROUTER_HEADERS = {
    "HTTP-Referer": "https://github.com/openclaw-easy/ViralMint",
    "X-Title": "ViralMint (OSS)",
}


class AIClient:
    """Universal AI client — same interface regardless of underlying provider."""

    def __init__(
        self,
        provider: AIProvider,
        api_key: str,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        self.provider = provider
        self.api_key = api_key
        model = model or PROVIDER_DEFAULTS[provider]
        self.model = RETIRED_MODELS.get(model, model)
        self.base_url = base_url or None
        if provider == AIProvider.OPENAI_COMPATIBLE and not (self.base_url and self.model):
            raise AIKeyMissingError(
                "The OpenAI-compatible provider needs a base URL and a model name. "
                "Set them in Settings → AI Provider, or CUSTOM_AI_BASE_URL and "
                "CUSTOM_AI_MODEL in your .env."
            )

    async def chat_stream(
        self,
        messages: list[dict],
        system: Optional[str] = None,
        max_tokens: int = 2048,
    ) -> AsyncIterator[str]:
        """Yield text chunks as they stream in."""
        if self.provider == AIProvider.ANTHROPIC:
            async for chunk in self._anthropic_stream(messages, system, max_tokens):
                yield chunk
        elif self.provider == AIProvider.OPENAI:
            async for chunk in self._openai_stream(messages, system, max_tokens):
                yield chunk
        elif self.provider == AIProvider.OPENROUTER:
            async for chunk in self._openrouter_stream(messages, system, max_tokens):
                yield chunk
        elif self.provider == AIProvider.OPENAI_COMPATIBLE:
            async for chunk in self._compatible_stream(messages, system, max_tokens):
                yield chunk

    async def chat(
        self,
        messages: list[dict],
        system: Optional[str] = None,
        max_tokens: int = 2048,
    ) -> str:
        """Non-streaming — returns full response string."""
        chunks = []
        async for chunk in self.chat_stream(messages, system, max_tokens):
            chunks.append(chunk)
        return "".join(chunks)

    # ── Provider implementations ──────────────────────────────────────────────

    async def _anthropic_stream(self, messages, system, max_tokens):
        import anthropic
        client = anthropic.AsyncAnthropic(api_key=self.api_key)
        limit, effort = thinking_plan(self.model, max_tokens)
        extra = {"output_config": {"effort": effort}} if effort else {}
        got_text = False
        async with client.messages.stream(
            model=self.model,
            max_tokens=limit,
            system=system or "",
            messages=messages,
            **extra,
        ) as stream:
            async for text in stream.text_stream:
                got_text = True
                yield text
            final = await stream.get_final_message()
        _check_ending(self.model, final.stop_reason, got_text)

    async def _openai_stream(self, messages, system, max_tokens):
        import openai
        client = openai.AsyncOpenAI(api_key=self.api_key, timeout=_THINKING_TIMEOUT_S)
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        # `max_completion_tokens` for every model: the reasoning models refuse
        # the older `max_tokens`, and the older models take both. Choosing by
        # name broke each time a new family came out.
        limit, effort = thinking_plan(self.model, max_tokens)
        extra = {"reasoning_effort": effort} if effort else {}
        stream = await client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            stream=True,
            max_completion_tokens=limit,
            **extra,
        )
        async for text in self._text_of(stream):
            yield text

    async def _text_of(self, stream):
        """The text of a chat-completions stream."""
        got_text, reason, refused = False, None, False
        async for chunk in stream:
            # Keepalive and usage chunks carry no choices.
            if not chunk.choices:
                continue
            choice = chunk.choices[0]
            reason = getattr(choice, "finish_reason", None) or reason
            if not choice.delta:        # some OpenRouter providers end on a null delta
                continue
            # OpenAI says no in a field of its own and then ends with "stop".
            refused = refused or bool(getattr(choice.delta, "refusal", None))
            if choice.delta.content:
                got_text = True
                yield choice.delta.content
        _check_ending(self.model, "refusal" if refused else reason, got_text)

    async def _openrouter_stream(self, messages, system, max_tokens):
        """OpenRouter is OpenAI-compatible — same client, different base URL."""
        import openai
        client = openai.AsyncOpenAI(
            api_key=self.api_key,
            base_url="https://openrouter.ai/api/v1",
            default_headers=_OPENROUTER_HEADERS,
            timeout=_THINKING_TIMEOUT_S,
        )
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        # OpenRouter normalises max_tokens vs max_completion_tokens internally
        # for downstream models, so we always send max_tokens here regardless
        # of which underlying provider is being routed to. `reasoning` is its
        # own field, for every vendor.
        limit, effort = thinking_plan(self.model, max_tokens)
        extra = {"extra_body": {"reasoning": {"effort": effort}}} if effort else {}
        stream = await client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            stream=True,
            max_tokens=limit,
            **extra,
        )
        async for text in self._text_of(stream):
            yield text

    async def _compatible_stream(self, messages, system, max_tokens):
        """A user-supplied OpenAI-compatible server. Sends the classic
        `max_tokens` — the parameter every compatible server accepts."""
        import openai
        client = openai.AsyncOpenAI(
            api_key=self.api_key or _NO_KEY_PLACEHOLDER,
            base_url=self.base_url,
            # Local models on CPU can be slow to first token.
            timeout=120.0,
        )
        full_messages = []
        if system:
            full_messages.append({"role": "system", "content": system})
        full_messages.extend(messages)

        stream = await client.chat.completions.create(
            model=self.model,
            messages=full_messages,
            stream=True,
            max_tokens=max_tokens,
        )
        async for text in self._text_of(stream):
            yield text


# ── Factory ───────────────────────────────────────────────────────────────────

def _resolve_user_provider_and_key(user_settings) -> tuple[Optional[AIProvider], Optional[str]]:
    """Read provider preference and decrypted API key from UserSettings, if set."""
    if not user_settings:
        return None, None

    provider_str = (getattr(user_settings, "ai_provider", None) or "").lower().strip()
    encrypted_key = getattr(user_settings, "ai_api_key_encrypted", None)
    if not provider_str:
        return None, None

    try:
        provider = AIProvider(provider_str)
    except ValueError:
        return None, None

    api_key = (decrypt_safe(encrypted_key) or "") if encrypted_key else ""
    # An OpenAI-compatible server is configured by its base URL; the key is
    # optional. Every other provider needs a key to count as configured.
    if provider == AIProvider.OPENAI_COMPATIBLE:
        if (getattr(user_settings, "ai_base_url", None) or "").strip():
            return provider, api_key
        return None, None
    if not api_key:
        return None, None
    return provider, api_key


def get_ai_client(user_settings=None, **_kwargs) -> AIClient:
    """
    Return a configured AI client.

    Resolution order:
      1. UserSettings.ai_provider + UserSettings.ai_api_key_encrypted (BYOK from UI;
         for the OpenAI-compatible provider, UserSettings.ai_base_url + optional key)
      2. .env keys (ANTHROPIC_API_KEY → OPENAI_API_KEY → OPENROUTER_API_KEY →
         CUSTOM_AI_BASE_URL)
      3. Raise AIKeyMissingError with setup instructions.
    """
    user_model = getattr(user_settings, "ai_model", None) if user_settings else None

    # 1. User-configured BYOK
    user_provider, user_key = _resolve_user_provider_and_key(user_settings)
    if user_provider == AIProvider.OPENAI_COMPATIBLE:
        return AIClient(
            provider=user_provider,
            api_key=user_key or "",
            model=user_model,
            base_url=getattr(user_settings, "ai_base_url", None),
        )
    if user_provider and user_key:
        return AIClient(provider=user_provider, api_key=user_key, model=user_model)

    # 2. .env fallback. Order is by historical precedence, not preference —
    # whichever key is set in the env wins. Users who want a different
    # default should configure it in Settings.
    if settings.ANTHROPIC_API_KEY:
        return AIClient(
            provider=AIProvider.ANTHROPIC,
            api_key=settings.ANTHROPIC_API_KEY,
            model=user_model,
        )
    if settings.OPENAI_API_KEY:
        return AIClient(
            provider=AIProvider.OPENAI,
            api_key=settings.OPENAI_API_KEY,
            model=user_model,
        )
    if settings.OPENROUTER_API_KEY:
        return AIClient(
            provider=AIProvider.OPENROUTER,
            api_key=settings.OPENROUTER_API_KEY,
            model=user_model,
        )

    if settings.CUSTOM_AI_BASE_URL:
        return AIClient(
            provider=AIProvider.OPENAI_COMPATIBLE,
            api_key=settings.CUSTOM_AI_API_KEY,
            # The .env model wins over a Settings model picked for another provider.
            model=settings.CUSTOM_AI_MODEL or user_model,
            base_url=normalize_base_url(settings.CUSTOM_AI_BASE_URL),
        )

    raise AIKeyMissingError(
        "No AI provider configured. Set ANTHROPIC_API_KEY, OPENAI_API_KEY, "
        "OPENROUTER_API_KEY, or CUSTOM_AI_BASE_URL + CUSTOM_AI_MODEL in your .env, "
        "or configure your provider and key in Settings."
    )
