"""The speech check in front of Whisper ("My audio"; the narrower default since 2026-12-07).

On audio with no speech, Whisper's beam-5 decode and temperature fallbacks ran every window to the
token cap: 20 s of silence or steady noise took 98-157 s, once 437 s holding the CPU while every
other transcription waited, and sometimes came back as invented text. The bundled Silero detector
decides first, and only whether to decode:
  - `skip_if_no_speech=True` ("My audio"): skip whenever it hears no speech.
  - the default: skip only when it hears no speech AND the sound is steady (silence, hum, tone,
    noise). Music, sung or not, decodes: Silero doesn't hear singing, and the first version of
    this default dropped the lyrics of short sung clips.
  - `skip_if_no_speech=False`: never.
A file the detector can't read, or any error, decodes exactly as before. The model is faked; the
detector runs for real on files ffmpeg writes (marked `real_speech_detector`).
"""
import subprocess
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
import shutil

import backend.services.whisper_service as W
from backend.services.whisper_service import (WhisperService, speech_check, speech_seconds,
                                              steady_sound, whisper_service)


pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")


class _Model:
    calls = 0

    def transcribe(self, path, **kwargs):
        type(self).calls += 1
        seg = SimpleNamespace(start=0.0, end=1.0, text="hello there", temperature=0.0,
                              words=[SimpleNamespace(word=" hello", start=0.0, end=0.5, probability=0.9)])
        return iter([seg]), SimpleNamespace(language="en", language_probability=0.9)


@pytest.fixture
def model(monkeypatch):
    _Model.calls = 0
    monkeypatch.setattr(WhisperService, "load", classmethod(lambda cls, q="balanced": _Model()))
    monkeypatch.setattr(WhisperService, "is_model_cached", classmethod(lambda cls, q="balanced": True), raising=False)
    return _Model


def _wav(tmp_path: Path, lavfi: str, name: str) -> Path:
    p = tmp_path / name
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", lavfi, "-ac", "1", "-ar", "16000", str(p)],
                   check=True, timeout=60)
    return p


SR = 16000


def _notes(seconds=20, seed=0):
    """Music-like: a note every half second over a slow swell, the shape a bed or a song has."""
    t = np.arange(seconds * SR) / SR
    freq = 220 + 110 * (np.floor(t * 2) % 4)
    return (0.3 * np.sin(2 * np.pi * freq * t) * (0.55 + 0.45 * np.sin(2 * np.pi * 0.5 * t))).astype(np.float32)


# ── steady_sound: silence, hums, tones and noise are steady; music is not ─────────────────────────

@pytest.mark.parametrize("name,audio", [
    ("silence", np.zeros(20 * SR, np.float32)),
    ("near-silence", (np.random.default_rng(0).standard_normal(20 * SR) * 1e-5).astype(np.float32)),
    ("440 Hz tone", (0.3 * np.sin(2 * np.pi * 440 * np.arange(20 * SR) / SR)).astype(np.float32)),
    ("50 Hz hum", (0.3 * np.sin(2 * np.pi * 50 * np.arange(20 * SR) / SR)).astype(np.float32)),
    ("white noise", (np.random.default_rng(1).standard_normal(20 * SR) * 0.1).astype(np.float32)),
    ("quiet noise", (np.random.default_rng(2).standard_normal(20 * SR) * 0.003).astype(np.float32)),
    ("empty", np.zeros(0, np.float32)),
    ("noise with silent gaps (still no speech, still stalls)", np.concatenate([
        (np.random.default_rng(3).standard_normal(4 * SR) * 0.1).astype(np.float32), np.zeros(4 * SR, np.float32)] * 3)),
])
def test_steady_sounds_are_steady(name, audio):
    assert steady_sound(audio) is True, name


@pytest.mark.parametrize("name,audio", [
    ("notes", _notes()),
    ("notes, 10 s", _notes(10)),
    ("too short to judge", (np.random.default_rng(4).standard_normal(SR) * 0.1).astype(np.float32)),
    ("3 s of noise: too short to judge", (np.random.default_rng(6).standard_normal(3 * SR) * 0.1).astype(np.float32)),
])
def test_changing_or_short_sounds_are_not(name, audio):
    assert steady_sound(audio) is False, name


def test_a_steady_bed_of_noise_under_music_is_still_music():
    rng = np.random.default_rng(5)
    mixed = _notes() + (rng.standard_normal(20 * SR) * 0.02).astype(np.float32)
    assert steady_sound(mixed) is False


# ── transcribe(): who skips, who decodes ───────────────────────────────────────────────────────

@pytest.mark.asyncio
@pytest.mark.real_speech_detector
@pytest.mark.parametrize("lavfi", [
    "anullsrc=r=16000:cl=mono:d=5",                          # an imported video's silent track
    "sine=f=440:r=16000:d=20",                               # a test tone
    "anoisesrc=color=brown:amplitude=0.05:r=16000:d=20",     # room tone
])
async def test_every_caller_skips_a_steady_sound_by_default(model, tmp_path, lavfi):
    audio = _wav(tmp_path, lavfi, "x.wav")
    for kwargs in ({}, {"quality": "fast"}, {"timing_only": True}, {"skip_if_no_speech": True}):
        out = await whisper_service.transcribe(audio, **kwargs)
        assert out["segments"] == [] and out["text"] == "", kwargs
    assert model.calls == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("check,decodes", [
    ((None, False), True),                 # the detector couldn't tell
    ((W.NO_SPEECH_MIN_S, False), True),    # it heard speech
    ((3.0, True), True),
    ((0.0, False), True),                  # no speech heard, but it is music (a sung clip): decode
    ((0.0, True), False),                  # no speech in a steady sound: skip
])
async def test_the_default_decodes_unless_no_speech_and_steady(model, monkeypatch, tmp_path, check, decodes):
    audio = _wav(tmp_path, "anullsrc=r=16000:cl=mono:d=2", "a.wav")
    monkeypatch.setattr(W, "speech_check", lambda p: check)
    out = await whisper_service.transcribe(audio, quality="balanced")
    assert model.calls == (1 if decodes else 0)
    assert (out["text"] == "hello there") is decodes


@pytest.mark.asyncio
@pytest.mark.parametrize("check,decodes", [((None, False), True), ((3.0, False), True), ((0.0, False), False), ((0.0, True), False)])
async def test_my_audio_skips_whenever_no_speech_is_heard(model, monkeypatch, tmp_path, check, decodes):
    audio = _wav(tmp_path, "anullsrc=r=16000:cl=mono:d=2", "a.wav")
    monkeypatch.setattr(W, "speech_check", lambda p: check)
    out = await whisper_service.transcribe(audio, quality="balanced", skip_if_no_speech=True)
    assert model.calls == (1 if decodes else 0) and bool(out["segments"]) is decodes


def _boom(_p):
    raise AssertionError("the speech check ran for a call that shouldn't run it")


@pytest.mark.asyncio
@pytest.mark.parametrize("kwargs", [{"skip_if_no_speech": False}])
async def test_the_check_never_runs_when_turned_off(model, monkeypatch, tmp_path, kwargs):
    audio = _wav(tmp_path, "anullsrc=r=16000:cl=mono:d=2", "a.wav")
    monkeypatch.setattr(W, "speech_check", _boom)
    out = await whisper_service.transcribe(audio, quality="balanced", **kwargs)
    assert model.calls == 1 and out["segments"]


@pytest.mark.asyncio
async def test_a_long_file_skips_the_default_check_but_my_audio_still_runs_it(model, monkeypatch, tmp_path):
    """The check holds the decoded file in memory (180 min peaked ~1.6 GB): past the bound, decode as before."""
    import backend.services.audio_utils as AU
    audio = _wav(tmp_path, "anullsrc=r=16000:cl=mono:d=2", "a.wav")
    monkeypatch.setattr(AU, "probe_audio_duration", lambda p: W.NO_SPEECH_CHECK_MAX_S + 1)
    monkeypatch.setattr(W, "speech_check", _boom)
    out = await whisper_service.transcribe(audio, quality="balanced")
    assert model.calls == 1 and out["segments"]
    monkeypatch.setattr(W, "speech_check", lambda p: (0.0, False))
    out = await whisper_service.transcribe(audio, quality="balanced", skip_if_no_speech=True)
    assert out["segments"] == [] and model.calls == 1


# ── the real detector ──────────────────────────────────────────────────────────────────────────

@pytest.mark.real_speech_detector
@pytest.mark.parametrize("lavfi", [
    "anullsrc=r=16000:cl=mono:d=5",
    "sine=f=440:r=16000:d=20",
    "anoisesrc=color=pink:amplitude=0.2:r=16000:d=20",
    "anoisesrc=color=brown:amplitude=0.01:r=16000:d=20",
])
def test_the_real_check_finds_no_speech_and_a_steady_sound(tmp_path, lavfi):
    heard, steady = speech_check(_wav(tmp_path, lavfi, "x.wav"))
    assert heard is not None and heard < W.NO_SPEECH_MIN_S and steady is True
    assert speech_seconds(tmp_path / "x.wav") == heard


@pytest.mark.real_speech_detector
def test_a_file_the_detector_cant_read_is_unsure_never_no_speech(tmp_path):
    bad = tmp_path / "not-audio.wav"
    bad.write_bytes(b"this is not a wav file")
    assert speech_check(bad) == (None, False) and speech_seconds(bad) is None


def test_the_bars_stay_permissive():
    # A wrongly skipped recording refuses real speech; a wrongly decoded one only costs the old wait.
    assert W.NO_SPEECH_THRESHOLD <= 0.25 and W.NO_SPEECH_MIN_S <= 0.5
    # Steady sounds measured 0.0-0.65, music and sung windows >= 2.55 (2026-12-07): stay between.
    assert 0.8 <= W.STEADY_MAX_VARIATION_DB <= 2.0
