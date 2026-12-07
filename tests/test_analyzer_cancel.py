# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""A cancelled analysis stops, and is never announced as complete.

A cancel only flips the job's row: the coroutine runs on, and a runner has to look. The analyzer
never looked. A cancelled batch went on to transcribe every video in it and ran the AI correction
and insight calls on the user's own key for each; a cancelled import still sent job_complete; a
cancelled re-analysis announced "Re-analysis complete".

The rule every other runner follows: stop at the next boundary, store nothing that finishes after
the cancel, leave the status "cancelled", send neither job_failed nor job_complete. What was stored
BEFORE the cancel is kept.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path

import pytest

from backend.agents.job_helper import cancel_if_live, create_job, update_job_status
from backend.database import AsyncSessionLocal, init_db
from backend.models.downloaded_video import DownloadedVideo
from backend.models.job import Job


@pytest.fixture(scope="module", autouse=True)
def _schema():
    asyncio.run(init_db())


@pytest.fixture()
def user():
    # The batch analyzer reads every un-transcribed video of its user: one user per test.
    return f"cancel-{uuid.uuid4().hex[:8]}"


async def _row(job_id) -> Job:
    async with AsyncSessionLocal() as db:
        return await db.get(Job, job_id)


async def _video_row(tmp_path: Path, user: str, name: str, **cols) -> DownloadedVideo:
    audio = tmp_path / f"{name}.mp3"
    audio.write_bytes(b"ID3" + b"\0" * 64)
    async with AsyncSessionLocal() as db:
        dv = DownloadedVideo(user_id=user, title=name, platform="upload", audio_path=str(audio),
                             duration_seconds=30, **cols)
        db.add(dv)
        await db.commit()
        await db.refresh(dv)
        return dv


async def _video(dv_id: str) -> DownloadedVideo:
    async with AsyncSessionLocal() as db:
        return await db.get(DownloadedVideo, dv_id)


class _World:
    """The analyzer's outside seams: Whisper, the AI calls, the socket. `cancel_at` names the moment
    the user's cancel lands: ("transcribe", n) = while the n-th decode runs, ("insights", n) = while
    the n-th video's insights are being read (after its transcription)."""

    def __init__(self, monkeypatch, *, cancel=None, cancel_at=None):
        self.cancel, self.cancel_at = cancel, cancel_at
        self.transcribed: list[str] = []
        self.sent: list[dict] = []
        self.insight_calls = 0
        world = self

        async def transcribe(audio_path, **kw):
            world.transcribed.append(Path(audio_path).stem)
            await world._maybe_cancel("transcribe", len(world.transcribed))
            return {"text": f"words of {Path(audio_path).stem}", "language": "en",
                    "segments": [{"start": 0.0, "end": 1.0, "text": "words"}]}

        class _Ai:
            async def chat(self, messages, **kw):
                world.insight_calls += 1
                await world._maybe_cancel("insights", len(world.transcribed))
                return json.dumps({"hook": "h", "structure": "s"})

        async def send(message, user_id="local"):
            world.sent.append(message)

        async def progress(*a, **k):
            return None

        async def same(_settings, text):
            return text

        from backend.core.ws_manager import ws_manager
        from backend.services.whisper_service import whisper_service
        monkeypatch.setattr(whisper_service, "transcribe", transcribe)
        monkeypatch.setattr("backend.agents.analyzer._ai_correct_transcript", same)
        monkeypatch.setattr("backend.agents.analyzer.get_ai_client", lambda _settings: _Ai())
        monkeypatch.setattr(ws_manager, "send", send)
        monkeypatch.setattr(ws_manager, "send_progress", progress)

    async def _maybe_cancel(self, where, n):
        if self.cancel and self.cancel_at == (where, n):
            self.cancel_at = None                                  # the click happens once
            await cancel_if_live(self.cancel)                      # what DELETE /api/jobs/{id} does to a live row

    def announced(self, kind: str) -> list[dict]:
        return [m for m in self.sent if m.get("type") == kind]


# ── a batch ───────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_a_batch_cancelled_during_its_first_transcription_starts_no_other(tmp_path, monkeypatch, user):
    from backend.agents.analyzer import AnalyzerAgent
    from backend.core.exceptions import JobCancelledError
    a, b = await _video_row(tmp_path, user, "a"), await _video_row(tmp_path, user, "b")
    job = await create_job("analyze", user)
    await update_job_status(job.id, "running")
    w = _World(monkeypatch, cancel=job.id, cancel_at=("transcribe", 1))

    with pytest.raises(JobCancelledError):
        await AnalyzerAgent().run(job_id=job.id, user_id=user)

    assert len(w.transcribed) == 1                   # the second video never started
    assert w.insight_calls == 0                      # no AI call on the user's key after the cancel
    assert (await _video(a.id)).transcript is None and (await _video(b.id)).transcript is None
    assert (await _row(job.id)).status == "cancelled"


@pytest.mark.asyncio
async def test_a_cancel_during_the_last_videos_insights_keeps_what_was_stored_and_announces_nothing(
        tmp_path, monkeypatch, user):
    from backend.core.task_runner import run_analyze_imported
    dv = await _video_row(tmp_path, user, "only")
    job = await create_job("analyze", user)
    w = _World(monkeypatch, cancel=job.id, cancel_at=("insights", 1))

    await run_analyze_imported(job.id, dv.id, user_id=user)

    row = await _row(job.id)
    assert row.status == "cancelled"
    assert not row.error_message                     # the cancel itself is not an error
    assert w.announced("job_complete") == [] and w.announced("job_failed") == []
    assert (await _video(dv.id)).transcript          # stored before the cancel landed: kept


@pytest.mark.asyncio
async def test_an_import_nobody_cancels_still_completes(tmp_path, monkeypatch, user):
    from backend.core.task_runner import run_analyze_imported
    dv = await _video_row(tmp_path, user, "plain")
    job = await create_job("analyze", user)
    w = _World(monkeypatch)

    await run_analyze_imported(job.id, dv.id, user_id=user)

    assert (await _row(job.id)).status == "success"
    assert len(w.announced("job_complete")) == 1
    assert (await _video(dv.id)).insights_json


# ── a re-analysis ─────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_a_reanalysis_cancelled_during_its_decode_keeps_the_old_transcript(tmp_path, monkeypatch, user):
    from backend.core.task_runner import run_reanalyze
    dv = await _video_row(tmp_path, user, "re", transcript="the old words")
    job = await create_job("analyze", user)
    w = _World(monkeypatch, cancel=job.id, cancel_at=("transcribe", 1))

    await run_reanalyze(job.id, dv.id, user_id=user)

    assert (await _video(dv.id)).transcript == "the old words"
    assert w.insight_calls == 0
    assert (await _row(job.id)).status == "cancelled"
    assert w.announced("job_complete") == [] and w.announced("job_failed") == []


@pytest.mark.asyncio
async def test_a_reanalysis_cancelled_after_its_decode_is_saved_but_not_announced(tmp_path, monkeypatch, user):
    from backend.core.task_runner import run_reanalyze
    dv = await _video_row(tmp_path, user, "re2", transcript="the old words")
    job = await create_job("analyze", user)
    w = _World(monkeypatch, cancel=job.id, cancel_at=("insights", 1))

    await run_reanalyze(job.id, dv.id, user_id=user)

    assert (await _video(dv.id)).transcript == "words of re2"
    assert (await _row(job.id)).status == "cancelled"
    assert w.announced("job_complete") == [] and w.announced("job_failed") == []


# ── a channel analysis ────────────────────────────────────────────────────────

def _channel_world(monkeypatch, job_id, *, fail_after_cancel: bool):
    sent: list[dict] = []

    async def send(message, user_id="local"):
        sent.append(message)

    async def progress(*a, **k):
        return None

    async def summary(url):
        return {"channel_title": "C", "videos": [{"title": "v"}]}

    async def analysis(summary, user_id):
        await cancel_if_live(job_id)                       # the user cancels while the AI reads the channel
        if fail_after_cancel:
            raise RuntimeError("the read failed after the cancel")
        return "strategy"

    from backend.core.ws_manager import ws_manager
    monkeypatch.setattr(ws_manager, "send", send)
    monkeypatch.setattr(ws_manager, "send_progress", progress)
    monkeypatch.setattr("backend.core.task_runner._analyze_youtube_channel", summary)
    monkeypatch.setattr("backend.core.task_runner._generate_channel_ai_analysis", analysis)
    return sent


@pytest.mark.asyncio
@pytest.mark.parametrize("fail_after_cancel", [False, True])
async def test_a_cancelled_channel_analysis_announces_nothing(monkeypatch, user, fail_after_cancel):
    from backend.core.task_runner import run_analyze_channel
    job = await create_job("analyze_channel", user)
    sent = _channel_world(monkeypatch, job.id, fail_after_cancel=fail_after_cancel)

    await run_analyze_channel(job.id, "https://www.youtube.com/@someone", user_id=user)

    assert (await _row(job.id)).status == "cancelled"
    assert [m["type"] for m in sent] == []           # no channel card, no job_complete, no job_failed
