# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Deleting a Library item whose file is still open (Windows) removes the item
and SAYS which file stayed.

On Windows a file that something still holds (the player's range stream, an
ffmpeg pass, Explorer's preview) can't be removed: `unlink` raises
PermissionError. The Library asset deletes unlinked unguarded, so the request
answered 500 part-way: the file gone or not, the row kept, and in a bulk
delete nothing committed at all. The generated-video deletes logged the
refusal but answered a plain "ok", so the file became an orphan nobody was
told about. All five routes now behave alike: the row goes, every file that
can go goes, and the answer names what is still on disk (`left_behind`).

macOS and Linux remove an open file without complaint, so the refusal is
simulated on the one path under test.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from pathlib import Path

import pytest

from backend.config import settings
from backend.database import AsyncSessionLocal, init_db
from backend.models.downloaded_video import DownloadedVideo
from backend.models.generated_video import GeneratedVideo
from backend.models.job import Job

PREFIX = "inuse-"


@pytest.fixture(scope="module", autouse=True)
def _schema():
    asyncio.run(init_db())


@pytest.fixture()
def held(monkeypatch):
    """Paths in this set refuse to be removed, as Windows refuses an open file."""
    busy: set[Path] = set()
    real = Path.unlink

    def unlink(self, missing_ok=False):
        if self in busy:
            raise PermissionError(13, "The process cannot access the file because it is being used by another process",
                                  str(self))
        return real(self, missing_ok=missing_ok)
    monkeypatch.setattr(Path, "unlink", unlink)
    return busy


def _file(folder: str, name: str) -> Path:
    d = settings.STORAGE_ROOT / folder
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{PREFIX}{uuid.uuid4().hex[:8]}_{name}"
    f.write_bytes(b"bytes")
    return f


async def _generated() -> tuple[str, dict[str, Path]]:
    files = {"video": _file("generated", "v.mp4"), "audio": _file("audio", "v.mp3"),
             "thumb": _file("thumbnails", "v.jpg"), "landscape": _file("generated", "v_16x9.mp4")}
    async with AsyncSessionLocal() as db:
        gv = GeneratedVideo(user_id="local", title="a video", status="ready", video_path=str(files["video"]),
                            audio_path=str(files["audio"]), thumbnail_path=str(files["thumb"]),
                            video_path_landscape=str(files["landscape"]))
        db.add(gv)
        await db.commit()
        await db.refresh(gv)
        return gv.id, files


async def _asset(job_type="tool:captions") -> tuple[str, Path]:
    f = _file("generated", "asset.mp4")
    jid = PREFIX + uuid.uuid4().hex[:12]
    async with AsyncSessionLocal() as db:
        db.add(Job(id=jid, job_type=job_type, status="success", user_id="local",
                   output_json=json.dumps({"file": str(f)})))
        await db.commit()
    return jid, f


async def _gone(model, row_id) -> bool:
    async with AsyncSessionLocal() as db:
        return await db.get(model, row_id) is None


# ── a generated video ───────────────────────────────────────────────────────

async def test_a_video_whose_file_is_in_use_is_still_removed_and_the_answer_names_the_file(held):
    from backend.api.videos import delete_video
    vid, files = await _generated()
    held.add(files["video"])

    async with AsyncSessionLocal() as db:
        answer = await delete_video(vid, db)

    assert await _gone(GeneratedVideo, vid)
    assert files["video"].exists()
    assert not files["audio"].exists() and not files["thumb"].exists() and not files["landscape"].exists()
    assert answer["ok"] is True and answer["left_behind"] == [files["video"].name]
    assert files["video"].name in answer["message"] and "still on disk" in answer["message"]


async def test_a_video_with_nothing_in_use_answers_as_it_always_did(held):
    from backend.api.videos import delete_video
    vid, files = await _generated()

    async with AsyncSessionLocal() as db:
        answer = await delete_video(vid, db)

    assert answer == {"ok": True}
    assert await _gone(GeneratedVideo, vid) and not any(f.exists() for f in files.values())


async def test_a_bulk_delete_with_one_file_in_use_removes_every_row_and_names_what_stayed(held):
    from backend.api.videos import bulk_delete_videos
    (a, fa), (b, fb) = await _generated(), await _generated()
    held.add(fa["video"])

    async with AsyncSessionLocal() as db:
        answer = await bulk_delete_videos({"clip_ids": [a, b]}, db)

    assert await _gone(GeneratedVideo, a) and await _gone(GeneratedVideo, b)
    assert answer["ok"] is True and answer["deleted"] == 2 and answer["left_behind"] == [fa["video"].name]
    assert fa["video"].exists() and not fb["video"].exists() and not fa["thumb"].exists()


async def test_a_bulk_delete_with_nothing_in_use_answers_as_it_always_did(held):
    from backend.api.videos import bulk_delete_videos
    a, _files = await _generated()
    async with AsyncSessionLocal() as db:
        assert await bulk_delete_videos({"clip_ids": [a]}, db) == {"ok": True, "deleted": 1}


# ── a Library asset (a tool's result) ───────────────────────────────────────

async def test_an_asset_whose_file_is_in_use_is_still_removed_and_the_answer_names_the_file(held):
    from backend.api.library import delete_asset
    jid, f = await _asset()
    held.add(f.resolve())

    async with AsyncSessionLocal() as db:
        answer = await delete_asset(jid, db)

    assert await _gone(Job, jid) and f.exists()
    assert answer["ok"] is True
    assert answer["left_behind"] == [f.name] and f.name in answer["message"]


async def test_an_asset_with_nothing_in_use_answers_as_it_always_did(held):
    from backend.api.library import delete_asset
    jid, f = await _asset()
    async with AsyncSessionLocal() as db:
        assert await delete_asset(jid, db) == {"ok": True}
    assert not f.exists()


async def test_a_bulk_asset_delete_with_one_file_in_use_removes_every_row(held):
    from backend.api.library import bulk_delete_assets
    (a, fa), (b, fb) = await _asset(), await _asset()
    held.add(fa.resolve())

    async with AsyncSessionLocal() as db:
        answer = await bulk_delete_assets({"job_ids": [a, b]}, db)

    assert await _gone(Job, a) and await _gone(Job, b)
    assert answer["ok"] is True and answer["deleted"] == 2 and answer["left_behind"] == [fa.name]
    assert fa.exists() and not fb.exists()


# ── a source ────────────────────────────────────────────────────────────────

async def test_a_source_whose_file_is_in_use_says_the_same_sentence(held):
    from backend.api.downloaded import delete_downloaded
    from backend.core.file_removal import LEFT_BEHIND_SAID
    video = _file("videos", "src.mp4")
    async with AsyncSessionLocal() as db:
        dv = DownloadedVideo(user_id="local", title="a source", platform="upload", video_path=str(video))
        db.add(dv)
        await db.commit()
        await db.refresh(dv)
    held.add(video)

    answer = await delete_downloaded(dv.id)

    assert await _gone(DownloadedVideo, dv.id) and video.exists()
    assert answer["left_behind"] == [video.name] and answer["message"] == LEFT_BEHIND_SAID + video.name


def test_one_sentence_for_all_three_stores():
    """The Library shows the answer's own `message` (assetModel.leftBehindNote):
    one wording, one place."""
    root = Path(__file__).resolve().parent.parent / "backend" / "api"
    for name in ("videos.py", "library.py", "downloaded.py"):
        text = (root / name).read_text(encoding="utf-8")
        assert "still on disk" not in text, f"{name} words it again instead of using backend.core.file_removal"
        assert "file_removal" in text
