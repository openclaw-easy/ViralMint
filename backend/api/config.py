# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""REST /api/config — serve app config defaults to frontend."""
from fastapi import APIRouter, HTTPException

router = APIRouter()

_DEFAULTS = {
    "model_registry": {
        # Checked 2026-12-23 against each provider's own model list. The
        # default is the best price for the quality; OpenRouter defaults to a
        # premium model because people who route through it typically want the
        # top tier without juggling keys. A saved model that is no longer
        # listed keeps working and stays selectable (AIProviderSection.jsx);
        # one the provider has withdrawn is mapped in ai_provider.RETIRED_MODELS.
        # The defaults must match ai_provider.PROVIDER_DEFAULTS.
        "anthropic": {
            "default_model": "claude-sonnet-5-6",
            "models": [
                "claude-haiku-5-5",
                "claude-sonnet-5-6",
                "claude-opus-5-6",
                "claude-fable-5-2",
            ],
        },
        "openai": {
            "default_model": "gpt-6.1-terra",
            "models": [
                "gpt-6-luna",
                "gpt-6.1-terra",
                "gpt-6.2-sol",
                "gpt-6.3-astra",
            ],
        },
        # OpenRouter slugs use the vendor/model format.
        "openrouter": {
            "default_model": "anthropic/claude-opus-5.6",
            "models": [
                "anthropic/claude-opus-5.6",
                "anthropic/claude-sonnet-5.6",
                "anthropic/claude-haiku-5.5",
                "openai/gpt-6.3-astra",
                "openai/gpt-6.2-sol",
                "openai/gpt-6.1-terra",
                "openai/gpt-6-luna",
                "google/gemini-4-neon",
                "google/gemini-3.8-flash",
                "google/gemini-3.5-flash-lite",
            ],
        },
        # Any OpenAI-compatible server — the model is whatever that server
        # serves, so Settings shows a free-text field instead of a list.
        "openai_compatible": {
            "default_model": "",
            "models": [],
        },
    },
    "tts_providers": {
        "edge_tts":   {"label": "Edge TTS — Free",          "cost_1k": 0.0,   "requires_key": False},
        "openai_tts": {"label": "OpenAI TTS — Standard",    "cost_1k": 0.015, "requires_key": True},
    },
    # Mirrors caption_service.CAPTION_STYLES (minus `brainrot`, which is a
    # pipeline look rather than a picker option) plus the "none" sentinel.
    # This list used to stop at the original three, so Video Studio offered 3 of
    # the engine's 10 styles. tests/test_caption_styles_parity.py pins it.
    "caption_styles": {
        "viral":   {"label": "Viral — yellow word highlight",   "words_per_group": 6},
        "classic": {"label": "Classic — full sentence",         "words_per_group": 8},
        "bold":    {"label": "Bold — green word highlight",     "words_per_group": 4},
        "neon":    {"label": "Neon — pink text, yellow pop",    "words_per_group": 6},
        "minimal": {"label": "Minimal — plain, no highlight",   "words_per_group": 10},
        "karaoke": {"label": "Karaoke — words light up",        "words_per_group": 6},
        "glow":    {"label": "Glow — soft orange glow",         "words_per_group": 6},
        "urban":   {"label": "Bold Urban — punchy bursts",      "words_per_group": 3},
        "warm":    {"label": "Warm Glow — serif, cream tone",   "words_per_group": 6},
        "mono":    {"label": "Monochrome — understated grey",   "words_per_group": 6},
        "none":    {"label": "No captions"},
    },
}


@router.get("/config/voices/{provider}")
async def get_voices(provider: str):
    """Available voices for a TTS provider.

    The frontend has always called this route; it did not exist, so both voice
    pickers fell back to a hand-typed list on EVERY load — and those lists had
    drifted from what the engines accept (see the comment on the fallbacks in
    Voiceover.jsx). Serving the real vocabulary is what stops that class of
    bug: one source, the engine itself.

    Declared before `/config/{key}` for readability; the two path shapes do not
    collide.
    """
    from backend.services.tts_service import TTSProvider, list_voices

    try:
        tts_provider = TTSProvider(provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown TTS provider: {provider}")

    voices = await list_voices(tts_provider)
    return {"provider": provider, "voices": voices}


@router.get("/config/{key}")
async def get_config(key: str):
    """Return config for a given key."""
    value = _DEFAULTS.get(key)
    if value is None:
        raise HTTPException(status_code=404, detail=f"Unknown config key: {key}")
    return {"key": key, "value": value}
