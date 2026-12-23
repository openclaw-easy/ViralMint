# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""The model list and what a thinking model needs in the request (issue #66).

Current Claude, GPT and Gemini models think before they answer and count the
thinking against the output limit, so a limit sized for the answer alone can
come back empty. No provider is called here: the SDK clients are stand-ins.
"""
import logging
from types import SimpleNamespace

import pytest

from backend.api.config import _DEFAULTS
from backend.core import ai_provider as ap
from backend.core.ai_provider import (
    AIClient, AIProvider, PROVIDER_DEFAULTS, RETIRED_MODELS, thinking_plan, thinks_by_default,
)
from backend.core.exceptions import AIProviderError, AIRefusalError

HI = [{"role": "user", "content": "hi"}]


def test_the_settings_list_and_the_code_agree_on_the_default():
    registry = _DEFAULTS["model_registry"]
    for provider in AIProvider:
        entry = registry[provider.value]
        assert entry["default_model"] == PROVIDER_DEFAULTS[provider]
        if entry["models"]:
            assert entry["default_model"] in entry["models"]
        assert not set(entry["models"]) & set(RETIRED_MODELS)


def test_every_listed_model_is_known_to_think():
    # A new entry whose name the rule misses would get no room to think.
    for entry in _DEFAULTS["model_registry"].values():
        for model in entry["models"]:
            assert thinks_by_default(model), model


@pytest.mark.parametrize("model", [
    "claude-sonnet-5-6", "claude-opus-5", "claude-fable-5-2", "anthropic/claude-haiku-5.5",
    "claude-opus-6", "gpt-5", "gpt-5.5", "gpt-6-luna", "openai/gpt-6.2-sol", "gpt-7", "o3-mini",
    "google/gemini-3.8-flash",
])
def test_these_think(model):
    assert thinks_by_default(model)


@pytest.mark.parametrize("model", [
    "claude-sonnet-4-6", "claude-opus-4-7", "claude-haiku-4-5", "claude-sonnet-4-20250514",
    "claude-3-5-sonnet-20241022", "anthropic/claude-opus-4.7", "gpt-5.4-mini", "gpt-5.4",
    "gpt-4o", "gpt-4.1-mini", "gpt-5-chat-latest", "google/gemini-2.5-flash",
    "meta-llama/llama-3.3-70b-instruct", "gpt-custom", "", "qwen3:14b",
])
def test_these_answer_directly_and_their_request_is_unchanged(model):
    assert not thinks_by_default(model)
    assert thinking_plan(model, 50) == (50, None)


def test_a_short_answer_gets_room_and_low_effort_a_long_one_keeps_the_default():
    limit, effort = thinking_plan("claude-sonnet-5-6", 50)
    assert limit >= 4000 and effort == "low"
    limit, effort = thinking_plan("claude-sonnet-5-6", 8000)
    assert limit >= 20000 and effort is None
    # "low" would make a Lite model think more than it does by itself.
    assert thinking_plan("google/gemini-3.5-flash-lite", 50)[1] is None


def test_a_saved_model_the_provider_withdrew_still_works():
    c = AIClient(AIProvider.OPENROUTER, "k", model="anthropic/claude-opus-4.6-fast")
    assert c.model == "anthropic/claude-opus-4.6"
    # One that is only missing from the list is left alone.
    assert AIClient(AIProvider.ANTHROPIC, "k", model="claude-opus-4-7").model == "claude-opus-4-7"


# ── What is sent, and how an answer ends ──────────────────────────────────

def _openai_sdk(monkeypatch, *, texts=("ok",), finish="stop"):
    import sys
    sent = {}

    async def create(**kwargs):
        sent.update(kwargs)

        async def stream():
            yield SimpleNamespace(choices=[])
            for t in texts:
                yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=t), finish_reason=None)])
            yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=None), finish_reason=finish)])
        return stream()

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(AsyncOpenAI=lambda **kw: client))
    return sent


def _anthropic_sdk(monkeypatch, *, texts=("ok",), stop="end_turn"):
    import sys
    sent = {}

    class Stream:
        async def __aenter__(self): return self
        async def __aexit__(self, *a): return False

        @property
        def text_stream(self):
            async def gen():
                for t in texts:
                    yield t
            return gen()

        async def get_final_message(self): return SimpleNamespace(stop_reason=stop)

    def stream(**kwargs):
        sent.update(kwargs)
        return Stream()

    client = SimpleNamespace(messages=SimpleNamespace(stream=stream))
    monkeypatch.setitem(sys.modules, "anthropic", SimpleNamespace(AsyncAnthropic=lambda **kw: client))
    return sent


async def test_openai_gets_the_new_limit_name_for_every_model(monkeypatch):
    for model in ("gpt-6.1-terra", "gpt-5.4-mini", "gpt-4o"):
        sent = _openai_sdk(monkeypatch)
        assert await AIClient(AIProvider.OPENAI, "k", model=model).chat(HI, max_tokens=50) == "ok"
        assert "max_tokens" not in sent and sent["max_completion_tokens"] >= 50
        assert sent.get("reasoning_effort") == ("low" if model == "gpt-6.1-terra" else None)


async def test_openrouter_gets_its_own_effort_field(monkeypatch):
    sent = _openai_sdk(monkeypatch)
    await AIClient(AIProvider.OPENROUTER, "k").chat(HI, max_tokens=50)
    assert sent["extra_body"] == {"reasoning": {"effort": "low"}} and sent["max_tokens"] > 4000
    assert "reasoning_effort" not in sent


async def test_anthropic_gets_effort_only_where_the_model_takes_it(monkeypatch):
    sent = _anthropic_sdk(monkeypatch)
    await AIClient(AIProvider.ANTHROPIC, "k").chat(HI, max_tokens=50)
    assert sent["output_config"] == {"effort": "low"} and sent["max_tokens"] > 4000
    sent = _anthropic_sdk(monkeypatch)
    await AIClient(AIProvider.ANTHROPIC, "k", model="claude-haiku-4-5").chat(HI, max_tokens=50)
    assert "output_config" not in sent and sent["max_tokens"] == 50


async def test_a_declined_request_says_so(monkeypatch):
    _anthropic_sdk(monkeypatch, texts=(), stop="refusal")
    with pytest.raises(AIProviderError, match="declined"):
        await AIClient(AIProvider.ANTHROPIC, "k").chat(HI)
    _openai_sdk(monkeypatch, texts=(), finish="content_filter")
    with pytest.raises(AIProviderError, match="declined"):
        await AIClient(AIProvider.OPENAI, "k").chat(HI)


async def test_openai_says_no_in_its_own_field(monkeypatch):
    """`delta.refusal`, with an ordinary "stop" at the end."""
    async def stream():
        yield SimpleNamespace(choices=[SimpleNamespace(
            delta=SimpleNamespace(content=None, refusal="I can't help"), finish_reason=None)])
        yield SimpleNamespace(choices=[SimpleNamespace(
            delta=SimpleNamespace(content=None, refusal=None), finish_reason="stop")])

    with pytest.raises(AIRefusalError):
        [x async for x in AIClient(AIProvider.OPENAI, "k")._text_of(stream())]


async def test_a_last_chunk_without_a_delta_ends_the_answer(monkeypatch):
    async def stream():
        yield SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content="ok"), finish_reason=None)])
        yield SimpleNamespace(choices=[SimpleNamespace(delta=None, finish_reason="stop")])

    assert [x async for x in AIClient(AIProvider.OPENROUTER, "k")._text_of(stream())] == ["ok"]


async def test_an_answer_cut_at_the_limit_is_kept_and_logged(monkeypatch, caplog):
    _anthropic_sdk(monkeypatch, texts=("half",), stop="max_tokens")
    with caplog.at_level(logging.WARNING, logger=ap.logger.name):
        assert await AIClient(AIProvider.ANTHROPIC, "k").chat(HI) == "half"
    assert "output limit" in caplog.text
