# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Singleton faster-whisper transcription service."""
import asyncio
import logging
import os
import re
import threading
import time
from pathlib import Path

from backend.core.executors import transcribe_pool

logger = logging.getLogger(__name__)

WHISPER_QUALITY_MAP = {
    "fast":     "base",
    "balanced": "small",
    "accurate": "medium",
    "best":     "large-v3",
}

# Approximate download sizes for first-time use
WHISPER_MODEL_SIZES = {
    "base":     "~150 MB",
    "small":    "~500 MB",
    "medium":   "~1.5 GB",
    "large-v3": "~3 GB",
}


# Models heavy enough that keeping them resident after a one-off job is a real
# memory cost (~1.5 GB / ~3 GB RSS). These get evicted after an idle period;
# base/small are cheap enough to keep hot for the process lifetime.
_HEAVY_MODELS = {"medium", "large-v3"}
_IDLE_EVICT_SECONDS = 600  # 10 min

# ── Mandarin in Simplified characters (2026-12-15) ────────────────────────────
#
# Whisper's language code "zh" covers both scripts, and on its own it writes Mandarin in TRADITIONAL
# characters on some clips: 3 of 8 Simplified-voice clips (macOS Tingting, the "small" model) came back
# as 視頻/這裡/們. Every transcription goes through `transcribe`, so this is the one place that pins it.
# OpenCC t2s is phrase-aware and leaves Simplified text as it is. Not "tw2s": this port's Taiwan tables
# turn Simplified 什么 into 什幺 and 抬头 into 擡头. Left alone: "yue" (Cantonese is written in
# Traditional), "ja", and a segment with kana (kanji would be "simplified" into Chinese forms).
#
# ⚠️ So a Taiwan or Hong Kong user gets Simplified characters for text only Whisper wrote (subtitles,
# transcripts, heard lyrics): no caller can ask Whisper for Traditional (faster-whisper takes bare codes
# only), and `_TRADITIONAL_HINT` below only guards a request that names a Traditional variant. Text the
# person wrote themselves keeps their characters: a script aligned to Whisper's timings is compared
# through `fold_for_compare` and shown as written.
_HAN = re.compile(r"[\u3400-\u9fff]")      # CJK ideographs (Extension A + the main block)
_KANA = re.compile(r"[\u3040-\u30ff]")     # hiragana + katakana
_TRADITIONAL_HINT = re.compile(r"hant|zh-tw|zh-hk|zh-mo|taiwan|hong ?kong|traditional|cantonese|yue", re.I)
_zh_lock = threading.Lock()
_zh_converter = None          # an opencc.OpenCC("t2s"), made on first use
_zh_unavailable = False       # the import or the tables failed: logged once, text stays as Whisper wrote it


def _simplified_converter():
    global _zh_converter, _zh_unavailable
    if _zh_converter is not None or _zh_unavailable:
        return _zh_converter
    with _zh_lock:
        if _zh_converter is None and not _zh_unavailable:
            try:
                import opencc    # opencc-python-reimplemented (Apache-2.0): pure Python, tables are package data
                _zh_converter = opencc.OpenCC("t2s")
            except Exception as exc:      # noqa: BLE001: a missing converter never fails a transcription
                _zh_unavailable = True
                logger.warning("Chinese script converter unavailable (%s: %s); Mandarin transcripts keep "
                               "the script Whisper wrote", type(exc).__name__, exc)
    return _zh_converter


def fold_for_compare(text: str) -> str:
    """`text` in Simplified characters, ONE CHARACTER FOR ONE CHARACTER, for comparing what a person wrote
    with what Whisper heard. Never for display: the caller indexes its own text with the same positions.

    t2s keeps every length (no entry of TSPhrases or TSCharacters changes one: tests pin it); if a
    conversion ever did, or there is no converter, the text comes back unchanged."""
    if not text or not _HAN.search(text):
        return text
    conv = _simplified_converter()
    if conv is None:
        return text
    try:
        folded = conv.convert(text)
    except Exception:                     # noqa: BLE001: a comparison falls back to the raw text
        return text
    return folded if len(folded) == len(text) else text


def fold_tokens_for_compare(tokens: list[str]) -> list[str]:
    """`fold_for_compare` over a token list, converted as one string so a phrase split across tokens folds
    as a phrase; each token keeps its length (and position)."""
    joined = "".join(tokens)
    folded = fold_for_compare(joined)
    if folded == joined:
        return list(tokens)
    out, at = [], 0
    for t in tokens:
        out.append(folded[at:at + len(t)])
        at += len(t)
    return out


def _pin_simplified(result: dict, requested: str | None) -> dict:
    """Write a "zh" transcript's text, segment texts and word texts in Simplified characters, in place.

    Times and the word list are never touched. A segment with kana is left as written; the others are
    converted. The words of a segment are converted as one string and cut back at the same lengths (so a
    phrase split across two words reads the same as in the segment text); if a conversion ever changed
    the length, each word is converted on its own instead. `text` is rebuilt the way `transcribe` builds
    it, the segment texts joined by a space."""
    if result.get("language") != "zh" or _TRADITIONAL_HINT.search(requested or ""):
        return result
    segs = result.get("segments") or []
    todo = [seg for seg in segs if _HAN.search(seg.get("text") or "") and not _KANA.search(seg.get("text") or "")]
    if not todo:
        return result
    conv = _simplified_converter()
    if conv is None:
        return result
    try:
        out = conv.convert
        done = []
        for seg in todo:
            raw = [w.get("word") or "" for w in seg.get("words") or []]
            joined = out("".join(raw))
            if len(joined) == sum(len(r) for r in raw):
                cut, at = [], 0
                for r in raw:
                    cut.append(joined[at:at + len(r)])
                    at += len(r)
            else:
                cut = [out(r) for r in raw]
            done.append((seg, out(seg.get("text") or ""), cut))
    except Exception as exc:              # noqa: BLE001: same rule as a missing converter
        logger.warning("Chinese script conversion failed (%s); the transcript keeps Whisper's script",
                       type(exc).__name__)
        return result
    for seg, seg_text, cut in done:
        seg["text"] = seg_text
        for w, new in zip(seg.get("words") or [], cut):
            w["word"] = new
    result["text"] = " ".join(seg.get("text") or "" for seg in segs)
    return result


# Min seconds between on_progress emissions during a streaming transcription.
# Module-level so tests can shrink it instead of monkeypatching time.monotonic
# (which asyncio's event loop also uses — patching it breaks loop timing).
_PROGRESS_EMIT_INTERVAL = 3.0

# Only transcriptions of audio AT LEAST this long take the serialization gate.
# The gate exists to stop two BATCH transcriptions (analyze + clip extraction
# on 30-minute-plus audio) from thrashing the machine. Short interactive
# transcriptions must NEVER wait on it — Video Studio and the caption tools
# align captions on ~1-minute TTS output mid-pipeline, and head-of-line
# blocking those behind a 30-minute batch job would stall them for tens of
# minutes. Short jobs run concurrently exactly as before the gate existed:
# they interleave inside ctranslate2 at generation-window granularity and
# finish fast. Unknown duration (ffprobe failed) counts as short — the safe
# default is the old concurrent behaviour.
_SERIALIZE_MIN_SECONDS = 120.0

# ── First-run model download ─────────────────────────────────────────────────
#
# The installer ships faster-whisper's CODE but no WEIGHTS: `WhisperModel(name)`
# fetches them from HuggingFace into DATA_DIR/whisper-cache the first time a
# quality tier is used. That is 150 MB - 3 GB of silence unless somebody says
# so, and exactly ONE of the many call sites did (the analyzer): every tool job,
# the clip extractor and both request handlers sat on a frozen step or a blank
# spinner for minutes on a fresh install. Worse, `transcribe()` ran the download
# on the EVENT LOOP — `load()` is synchronous and was called outside a thread —
# so the whole backend froze with it: no WebSocket, no progress, no other
# request served for the length of the download.
#
# `ensure_model()` below is the single door: it loads off the loop, announces a
# cold download exactly once per call, records the outcome for the Settings
# poller, and maps a failed fetch to a typed, user-readable error instead of a
# raw huggingface_hub traceback.
_download_state: dict[str, dict] = {}   # quality -> {"downloading": bool, "error": str|None}
# Keyed by (event loop, quality), NOT by quality alone. An asyncio.Lock binds
# itself to the loop that first awaits it, so one module-level lock reused from
# a second loop either raises "is bound to a different event loop" or waits
# forever on a lock no live loop can release. The packaged app runs one loop —
# but the boot sweep, a helper spawned in a thread and every test bring their
# own, and this only bites where the weights are ABSENT, because a cached model
# returns before the lock is taken. That is CI and a first-run user.
#
# The key holds the loop OBJECT, not its id: ids are recycled the moment a dead
# loop is collected, which would hand a new loop the old loop's lock. The dict
# is pruned to the live loop on every miss, so the strong reference costs one
# entry.
_ensure_locks: dict[tuple[object, str], asyncio.Lock] = {}


def _ensure_lock(quality: str) -> asyncio.Lock:
    loop = asyncio.get_running_loop()
    key = (loop, quality)
    lock = _ensure_locks.get(key)
    if lock is None:
        for stale in [k for k in _ensure_locks if k[0] is not loop]:
            _ensure_locks.pop(stale, None)
        lock = _ensure_locks[key] = asyncio.Lock()
    return lock


def download_state(quality: str) -> dict:
    """{"downloading", "error"} for a quality tier — never raises."""
    st = _download_state.get(quality) or {}
    return {"downloading": bool(st.get("downloading")), "error": st.get("error")}


def job_download_notice(job_id: str, user_id: str = "local", pct: float = 5.0):
    """An `on_download` callback that reports the first-run fetch as JOB progress.

    Use this from anything that owns a Job row: the user is already watching a
    progress bar, so the honest thing is to name the wait there rather than
    leaving the bar parked on "Transcribing audio…" for four minutes. Writes the
    DB row AND the WS event — the UI listens on WS, the /api/jobs poll reads the
    row, and a first-run download is long enough that a user will reload the page
    part-way through it.
    """
    async def _notify(model_name: str, size: str):
        from backend.agents.job_helper import update_job_status
        from backend.core.ws_manager import ws_manager
        step = (
            f"Downloading the speech-recognition model ({model_name}, {size}) — "
            "one-time setup, this can take a few minutes…"
        )
        try:
            await update_job_status(job_id, "running", progress_pct=pct, current_step=step)
            await ws_manager.send_progress(job_id, pct, step, user_id)
        except Exception:  # a notice must never break the work it describes
            logger.debug("whisper download notice failed for job %s", job_id, exc_info=True)
    return _notify


def _toast_download_notice(user_id: str = "local"):
    """The DEFAULT `on_download` — a constraint warning (warn — never fail silently).

    Not every caller owns a Job: the voice-clip and staged-audio endpoints
    transcribe inside a request handler with nothing but a spinner on screen. A
    toast is the one surface that reaches the user from there. Deliberately the
    DEFAULT rather than an opt-in, so a call site added later degrades to "says
    something" instead of "says nothing" — the failure mode this whole change
    exists to remove.
    """
    async def _notify(model_name: str, size: str):
        from backend.core.ws_manager import ws_manager
        try:
            await ws_manager.send_constraint_warning(
                constraint="whisper_model_download",
                severity="warning",
                message=(
                    f"Preparing speech recognition — downloading the {model_name} "
                    f"model ({size}). One-time setup; this step may take a few minutes."
                ),
                user_id=user_id,
            )
        except Exception:
            logger.debug("whisper download toast failed", exc_info=True)
    return _notify


class WhisperService:
    _model = None
    _loaded_quality = None
    _lock = threading.Lock()
    _last_used = 0.0
    _evict_task = None
    # Serializes the transcription COMPUTE (not the model load) for long
    # audio. The model is created with ctranslate2's default num_workers=1,
    # so two concurrent transcribe() calls never truly ran in parallel
    # anyway — they queued invisibly inside the library while BOTH calling
    # threads burned CPU on audio decode + word-timestamp assembly,
    # saturating the machine. An explicit gate makes the queueing observable
    # and keeps the waiting job's decode work from starting until it can
    # actually run.
    _transcribe_gate = threading.Lock()

    @classmethod
    def _hub_dir(cls) -> Path:
        """Resolve the HuggingFace hub cache directory.

        MUST honour ``HF_HOME``: it's the standard way to relocate the model
        cache, and anyone self-hosting on a machine where ``$HOME`` is small or
        ephemeral will have set it. Hardcoding ``~/.cache/huggingface`` made
        ``is_model_cached()`` read a tree that faster-whisper never writes to in
        that setup, so freshly-downloaded models were reported as missing and a
        second full copy got downloaded.
        """
        hf_home = os.environ.get("HF_HOME")
        base = Path(hf_home) if hf_home else Path.home() / ".cache" / "huggingface"
        return base / "hub"

    @classmethod
    def is_model_cached(cls, quality: str = "balanced") -> bool:
        """Check if the Whisper model is already downloaded in the HF cache."""
        model_name = WHISPER_QUALITY_MAP.get(quality, "small")
        model_dir = cls._hub_dir() / f"models--Systran--faster-whisper-{model_name}"
        if not model_dir.exists():
            return False
        # Check for .incomplete files — model is still downloading
        blobs = model_dir / "blobs"
        if blobs.exists():
            for f in blobs.iterdir():
                if f.suffix == ".incomplete":
                    return False
        return True

    @classmethod
    def load(cls, quality: str = "balanced"):
        with cls._lock:
            if cls._model is None or cls._loaded_quality != quality:
                from faster_whisper import WhisperModel
                model_name = WHISPER_QUALITY_MAP.get(quality, "small")
                logger.info(f"Loading Whisper model: {model_name}")
                cls._model = WhisperModel(
                    model_name,
                    device="cpu",
                    compute_type="int8",
                )
                cls._loaded_quality = quality
                logger.info(f"Whisper model '{model_name}' loaded")
            cls._last_used = time.monotonic()
            return cls._model

    @classmethod
    async def ensure_model(cls, quality: str = "balanced", on_download=None,
                           user_id: str = "local"):
        """Load `quality` OFF the event loop, announcing a first-run download.

        Every path that needs Whisper goes through here (`transcribe()` calls it
        itself), so there is one place that:
          * keeps the download AND the model load off the loop — `load()` is
            synchronous and, uncached, blocks for the whole HuggingFace fetch;
          * tells the user it is happening, exactly once per call, BEFORE the
            wait rather than after it;
          * records `downloading` / `error` so the Settings poller can stop on a
            real failure instead of reporting "still in progress" forever;
          * raises WhisperModelUnavailableError — a typed, user-readable failure
            — rather than leaking a huggingface_hub traceback.

        `on_download(model_name, size)` may be sync or async; None selects the
        constraint-warning toast. It fires ONLY when the weights are absent, so
        the warm path (every run after the first) costs one `Path.exists()`.
        """
        model_name = WHISPER_QUALITY_MAP.get(quality, "small")
        if cls.is_model_cached(quality):
            return await transcribe_pool.run(cls.load, quality)

        # Notify BEFORE taking the lock: a second job arriving during the
        # download must get its own notice, not sit silently behind the first.
        size = WHISPER_MODEL_SIZES.get(model_name, "")
        notify = on_download if on_download is not None else _toast_download_notice(user_id)
        try:
            result = notify(model_name, size)
            if asyncio.iscoroutine(result):
                await result
        except Exception:
            logger.debug("whisper on_download notice raised", exc_info=True)

        lock = _ensure_lock(quality)
        async with lock:
            # Re-check: we may have just waited out another caller's download.
            if cls.is_model_cached(quality):
                return await transcribe_pool.run(cls.load, quality)
            logger.info(
                "Whisper %s model not cached — downloading (%s) into %s",
                model_name, size or "unknown size", cls._hub_dir(),
            )
            _download_state[quality] = {"downloading": True, "error": None}
            try:
                model = await transcribe_pool.run(cls.load, quality)
            except Exception as e:
                msg = str(e)[:300] or type(e).__name__
                _download_state[quality] = {"downloading": False, "error": msg}
                logger.error("Whisper %s model download/load failed: %s", model_name, msg)
                from backend.core.exceptions import WhisperModelUnavailableError
                raise WhisperModelUnavailableError(
                    f"Couldn't download the speech-recognition model "
                    f"({model_name}, {size}). Check your internet connection and "
                    f"try again."
                ) from e
            finally:
                # Cancelling the job that happened to trigger the download
                # raises CancelledError, which is NOT an Exception and so skips
                # the handler above — without this the tier would report
                # "downloading" forever. A cancel is not a failure, so it clears
                # the flag without setting an error.
                if _download_state.get(quality, {}).get("downloading"):
                    _download_state[quality] = {"downloading": False, "error": None}
            logger.info("Whisper %s model ready", model_name)
            return model

    @classmethod
    def unload(cls) -> bool:
        """Drop the resident model. Returns True if something was freed."""
        with cls._lock:
            if cls._model is None:
                return False
            freed = cls._loaded_quality
            cls._model = None
            cls._loaded_quality = None
        import gc
        gc.collect()
        logger.info("Whisper model '%s' evicted (idle)", freed)
        return True

    @classmethod
    async def _evict_when_idle(cls):
        """Free a heavy model once it has gone unused for _IDLE_EVICT_SECONDS.

        Without this, a single "best"-quality analyze pins ~3 GB of RSS for the
        lifetime of the process — and the app sits in the tray holding it.
        """
        try:
            while True:
                with cls._lock:
                    quality = cls._loaded_quality
                    last = cls._last_used
                if quality is None:
                    return
                if WHISPER_QUALITY_MAP.get(quality) not in _HEAVY_MODELS:
                    return
                idle = time.monotonic() - last
                if idle >= _IDLE_EVICT_SECONDS:
                    cls.unload()
                    return
                await asyncio.sleep(min(60, _IDLE_EVICT_SECONDS - idle + 1))
        except asyncio.CancelledError:
            raise
        except Exception as e:  # never let the sweeper kill anything
            logger.debug("Whisper idle-evict sweeper stopped: %s", e)

    @classmethod
    def _arm_evictor(cls):
        if WHISPER_QUALITY_MAP.get(cls._loaded_quality) not in _HEAVY_MODELS:
            return
        if cls._evict_task is not None and not cls._evict_task.done():
            return
        try:
            cls._evict_task = asyncio.get_running_loop().create_task(cls._evict_when_idle())
        except RuntimeError:
            pass  # no running loop (sync context) — skip, not worth failing over

    async def transcribe(
        self,
        audio_path: str | Path,
        language: str = None,
        quality: str = "balanced",
        timing_only: bool = False,
        on_progress=None,
        on_download=None,
        user_id: str = "local",
        skip_if_no_speech: bool | None = None,
    ) -> dict:
        """
        Transcribe audio file. Returns:
        { "text": "...", "language": "en", "segments": [...] }

        `quality` is explicit on purpose. It used to be implicit — transcribe()
        called load() with no argument, which meant two things went wrong at
        once: a caller that had deliberately pre-loaded a bigger model (the
        analyzer does, for its `whisper_quality` setting) had it immediately
        thrown away and RE-loaded as "small", silently ignoring the user's
        choice and paying for the load twice; and conversely, whatever model an
        unrelated earlier job left resident could be reused by a later one.

        `timing_only=True` selects a greedy + VAD decode. Use it when the caller
        only needs word timings for caption alignment over clean, single-speaker
        audio (e.g. our own TTS output) rather than a publishable transcript —
        it is substantially faster on CPU for a negligible accuracy cost on that
        kind of input. Leave it False for anything the user will read.

        `on_progress(fraction)` (optional, sync, 0.0–0.99) fires from the
        worker thread as segments stream out of the decoder, throttled to one
        call every ~3 s. Callers bridging to async progress emitters should use
        `asyncio.run_coroutine_threadsafe` with a loop captured BEFORE the call
        (same pattern as yt-dlp's progress hook). Transcription used to consume
        the whole segment generator in one gulp, so a 40-minute audio showed a
        frozen progress bar for the entire 15–30 minute transcription — which
        is indistinguishable from a hung job.
        """
        # Pre-check: confirm the file actually has an audio stream before
        # invoking whisper. Without this, faster-whisper crashes with a
        # cryptic "tuple index out of range" when given a silent file
        # (e.g. video-only mp4 from a downloader that missed the audio
        # track).
        from backend.services.ffmpeg_service import has_audio_stream
        if not await has_audio_stream(Path(audio_path)):
            raise ValueError(f"No audio stream found in {audio_path}")

        # `skip_if_no_speech`: run the speech detector faster-whisper ships (Silero) first, at a
        # permissive threshold, and return an EMPTY transcript without decoding:
        #   - True ("My audio"): whenever it hears no speech at all.
        #   - None (the default since 2026-12-07): only when it hears no speech AND the audio is a
        #     steady sound (silence, a hum, a tone, steady noise: `steady_sound`), and the file is at
        #     most NO_SPEECH_CHECK_MAX_S long. On such audio beam 5 and the temperature fallbacks run
        #     every window to the token cap: 20 s took 98-157 s, once 437 s holding the CPU while
        #     every other transcription waited, and sometimes came back as invented text. Music, sung
        #     or not, decodes as before: Silero doesn't hear singing.
        #   - False: never.
        # The check costs ~15 s per hour of audio and only decides whether to decode; if it fails or
        # can't tell, the decode runs as before (`speech_check`).
        strict = skip_if_no_speech is True
        if skip_if_no_speech is not False:
            from backend.services.audio_utils import probe_audio_duration
            length = await asyncio.to_thread(probe_audio_duration, Path(audio_path))
            if strict or not length or length <= NO_SPEECH_CHECK_MAX_S:
                heard, steady = await transcribe_pool.run(speech_check, Path(audio_path))
                if heard is not None and heard < NO_SPEECH_MIN_S and (strict or steady):
                    logger.info("Whisper skipped %s: the speech detector heard %.2fs of speech%s",
                                Path(audio_path).name, heard, "" if strict else " in a steady sound")
                    return {"text": "", "language": None, "language_probability": 0.0, "segments": []}

        # NOT `self.load(quality)`: that is a synchronous call which, on a cold
        # cache, downloads 150 MB - 3 GB inline and froze the whole event loop
        # with it. ensure_model() does it in a thread and announces the wait.
        model = await self.ensure_model(
            quality, on_download=on_download, user_id=user_id)

        # Duration serves two decisions: the progress fraction denominator AND
        # whether this transcription is long enough to take the batch gate.
        # ~50 ms of ffprobe next to a transcription that runs seconds to tens
        # of minutes.
        from backend.services.video_utils import probe_duration
        total_duration = await asyncio.to_thread(probe_duration, Path(audio_path))
        # A thread can't be cancelled, but it can look. Set when the caller
        # stops waiting (a cancelled job, a wait_for that timed out), so a
        # decode nobody wants doesn't hold the batch gate until it ends — the
        # next long transcription used to queue behind it.
        abandoned = threading.Event()

        def _run():
            # Gate only BATCH-length audio (see _SERIALIZE_MIN_SECONDS —
            # short/interactive transcriptions must never queue here).
            gate = (type(self)._transcribe_gate
                    if total_duration >= _SERIALIZE_MIN_SECONDS else None)
            if gate is not None and not gate.acquire(blocking=False):
                logger.info(
                    "Whisper busy — %s (%.0fs) waits for the active batch "
                    "transcription to finish",
                    Path(audio_path).name, total_duration,
                )
                gate.acquire()
            try:
                if abandoned.is_set():
                    raise TimeoutError("Transcription abandoned before it started: nobody is waiting for it")
                segments_gen, info = model.transcribe(
                    str(audio_path),
                    beam_size=1 if timing_only else 5,
                    vad_filter=timing_only,
                    language=language,
                    word_timestamps=True,
                )
                # Stream the generator instead of list()-ing it so progress can
                # be reported as the decode advances through the audio.
                segments = []
                last_emit = 0.0
                best_fraction = 0.0
                for s in segments_gen:
                    segments.append(s)
                    if abandoned.is_set():
                        raise TimeoutError("Transcription abandoned: nobody is waiting for it")
                    if on_progress is not None and total_duration > 0:
                        now = time.monotonic()
                        if now - last_emit >= _PROGRESS_EMIT_INTERVAL:
                            # Monotonic guard: a segment with end=None maps to
                            # fraction 0.0 — emitting it would walk the bar
                            # backwards mid-transcription.
                            fraction = min(0.99, float(s.end or 0.0) / total_duration)
                            if fraction > best_fraction:
                                best_fraction = fraction
                                last_emit = now
                                try:
                                    on_progress(fraction)
                                except Exception:
                                    pass  # progress UI must never break transcription
            finally:
                if gate is not None:
                    gate.release()
            text = " ".join([s.text.strip() for s in segments])
            # A "zh" transcript comes back in Simplified characters (`_pin_simplified`).
            return _pin_simplified({
                "text": text,
                "language": info.language,
                "language_probability": info.language_probability,
                "segments": [
                    {
                        "start": s.start,
                        "end": s.end,
                        "text": s.text.strip(),
                        "words": [
                            {"word": w.word, "start": float(w.start), "end": float(w.end), "probability": float(w.probability)}
                            for w in (s.words or [])
                        ],
                    }
                    for s in segments
                ],
            }, language)

        try:
            # Whisper has no internal wall clock, so it runs on its own pool: a
            # decode that never returns can hold a transcription worker, never
            # one of the request path's (backend/core/executors.py).
            return await transcribe_pool.run(_run)
        except asyncio.CancelledError:
            abandoned.set()
            raise
        finally:
            type(self)._last_used = time.monotonic()
            type(self)._arm_evictor()


# `transcribe(skip_if_no_speech=True)`: the speech detector's bar for "there is no speech here".
# Permissive on purpose (Silero's own default threshold is 0.5): a wrongly skipped recording is a
# refusal of real speech, a wrongly decoded one only costs the old wait.
NO_SPEECH_THRESHOLD = 0.2
NO_SPEECH_MIN_SPAN_MS = 250
NO_SPEECH_MIN_S = 0.25
# The default speech pre-check (2026-12-07) skips only audio that is ALSO steady: silence, a hum, a
# tone, fan or tape noise, whose Whisper decode stalls (20 s took 98-157 s). Music, sung or not,
# always decodes: Silero doesn't hear singing (it skipped 2 of 14 sung 30 s windows) and an
# instrumental decodes in seconds. "Steady" = the mean over 24 log bands of each band's level
# spread across 1 s blocks. Measured 2026-12-07: silence/tones/hums 0.0, white/pink/brown noise at
# any level 0.54-0.65; 30 music tracks and beds >= 2.62, 75 sung song windows of 10-30 s >= 2.55.
STEADY_MAX_VARIATION_DB = 1.5
STEADY_LIVE_DBFS = -60.0           # a 100 ms frame quieter than this counts as silence
STEADY_MIN_LIVE_FRACTION = 0.1     # less than this much audible audio = silence
# Fewer audible seconds than this can't be called steady: with 2-3 one-second blocks the spread is
# small by chance (138 of 706 two-second music windows scored steady; 1 of 279 five-second ones).
STEADY_MIN_SECONDS = 5
# Above this length the pre-check is skipped: it holds the whole decoded file in memory twice
# (60 min peaked ~900 MB, 180 min ~1.6 GB) and a long file with no speech at all is rare.
NO_SPEECH_CHECK_MAX_S = 1800


def steady_sound(audio) -> bool:
    """True when 16 kHz mono `audio` is silence or a sound that doesn't change over time (a hum, a
    tone, fan or tape noise): the inputs whose no-speech decode stalls. Music and anything else
    that changes is False, so it decodes. Too short to judge (under STEADY_MIN_SECONDS audible) is False. Works
    through the file in 1 s blocks, so memory stays small next to the decoded array itself."""
    import numpy as np
    frame, sr = 1600, 16000                                      # 100 ms frames
    n = len(audio) // frame
    if n == 0:
        return True
    edges = np.geomspace(60, 7600, 25)
    freqs = np.fft.rfftfreq(frame, 1 / sr)
    masks = [(freqs >= lo) & (freqs < hi) for lo, hi in zip(edges[:-1], edges[1:])]
    window = np.hanning(frame)
    live_frames, blocks = 0, []
    for start in range(0, n, 600):                               # 60 s of frames at a time
        fr = np.asarray(audio[start * frame:min(n, start + 600) * frame], dtype=np.float32).reshape(-1, frame)
        rms_db = 20 * np.log10(np.sqrt(np.mean(fr.astype(np.float64) ** 2, axis=1)) + 1e-12)
        live = rms_db > STEADY_LIVE_DBFS
        live_frames += int(live.sum())
        fr = fr[live]
        if not len(fr):
            continue
        spec = np.abs(np.fft.rfft(fr * window, axis=1)) ** 2
        bands = 10 * np.log10(np.stack([spec[:, m].sum(axis=1) for m in masks], axis=1) + 1e-12)
        k = len(bands) // 10
        if k:
            blocks.append(bands[:k * 10].reshape(k, 10, -1).mean(axis=1))
    if live_frames < STEADY_MIN_LIVE_FRACTION * n:
        return True
    if not blocks or sum(len(b) for b in blocks) < STEADY_MIN_SECONDS:
        return False
    variation = float(np.mean(np.std(np.concatenate(blocks), axis=0)))
    return variation < STEADY_MAX_VARIATION_DB


def speech_check(audio_path: Path) -> tuple[float | None, bool]:
    """(seconds of speech the bundled Silero detector hears at NO_SPEECH_THRESHOLD, whether the audio
    is a steady sound). (None, False) when it can't tell (missing runtime, unreadable file), and the
    decode then runs as before. Blocking: measured ~15 s per hour of audio. Never raises."""
    try:
        from faster_whisper.audio import decode_audio
        from faster_whisper.vad import VadOptions, get_speech_timestamps
        audio = decode_audio(str(audio_path), sampling_rate=16000)
        spans = get_speech_timestamps(audio, VadOptions(threshold=NO_SPEECH_THRESHOLD,
                                                        min_speech_duration_ms=NO_SPEECH_MIN_SPAN_MS))
        heard = sum(s["end"] - s["start"] for s in spans) / 16000
        return heard, (steady_sound(audio) if heard < NO_SPEECH_MIN_S else False)
    except Exception as exc:                       # the decode then runs as before: never a refusal
        logger.warning("Speech detector couldn't read %s (%s): decoding it anyway", Path(audio_path).name, exc)
        return None, False


def speech_seconds(audio_path: Path) -> float | None:
    """Seconds of speech the Silero detector hears in the file; None when it can't tell."""
    return speech_check(audio_path)[0]


whisper_service = WhisperService()
