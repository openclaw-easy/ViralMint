# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Clipper audit, 2026-11-28: one regression per defect fixed.

- a fractional source duration made the clip count a float (`valid[:6.0]`);
- the clip picker and the metadata call trusted the model's TYPES;
- a cue whose words all ended before the cut flashed its text over the clip;
- an odd-sized source (853x479) could not be cut, sped up, flipped,
  compressed, watermarked or silence-trimmed: libx264 refuses odd sizes;
- a long silence cut put a filter graph longer than Windows' command line
  on argv;
- a cut that failed after the user cancelled was written "failed";
- Save clips with no file left answered a success;
- deleting a source whose file was in use answered 500 part-way.
"""
from __future__ import annotations

import re
import asyncio
import shutil
import subprocess
import uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

HAVE_FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
needs_ffmpeg = pytest.mark.skipif(not HAVE_FFMPEG, reason="needs ffmpeg")


# ── Clip count and model output types ──────────────────────────────────────

def test_a_fractional_duration_never_yields_a_fractional_clip_count():
    """X and Bilibili store 23.333 in `duration_seconds`; the estimate came
    back 6.0 and `[:6.0]` raised TypeError, failing the Auto-cut."""
    from backend.services.clip_windows import _estimate_realistic_clip_count
    segs = [{"start": i * 5, "end": i * 5 + 5, "text": "word " * 20} for i in range(20)]
    n = _estimate_realistic_clip_count(segs, 100.5, 10)
    assert isinstance(n, int) and n == 6
    assert [1, 2, 3][:n] == [1, 2, 3]


def _picker(reply: str):
    from backend.services import clip_extractor as ce
    ai = SimpleNamespace(chat=AsyncMock(return_value=reply))
    segs = [{"start": 0, "end": 60, "text": "hello world " * 30}]
    with patch("backend.core.ai_provider.get_ai_client", return_value=ai):
        # max_clips arrives as a float from a fractional-duration estimate.
        return asyncio.run(ce._select_clip_windows(segs, "T", 60.5, 3.0, None))


def test_the_picker_survives_junk_entries_and_non_text_fields():
    out = _picker('["not a clip", 7, {"start": 5, "end": 40, "title": 12345, "hook": ["a"], '
                  '"reason": {"x": 1}, "virality_score": 8}]')
    assert len(out) == 1
    assert out[0]["title"] == "12345" and out[0]["hook"] == "" and out[0]["reason"] == ""


@pytest.mark.parametrize("hook_type", ['["question"]', "7", '{"a": 1}'])
def test_a_hook_type_that_is_not_text_becomes_general(hook_type):
    """hook_type went to .strip() as the model sent it: a list or a number
    failed the whole Auto-cut."""
    out = _picker(f'[{{"start": 5, "end": 40, "title": "t", "hook_type": {hook_type}}}]')
    assert len(out) == 1 and out[0]["hook_type"] == "general"


def test_metadata_keeps_only_values_of_the_right_type():
    from backend.services.clip_prompts import _metadata_only
    out = _metadata_only({"youtube_title": ["a", "b"], "youtube_description": 42, "tiktok_title": None,
                          "youtube_tags": "tag1, tag2", "video_path": "/etc/passwd"})
    assert out == {"youtube_description": "42", "youtube_tags": []}
    assert _metadata_only({"youtube_tags": ["a", 3, {"x": 1}], "youtube_title": "ok"}) == \
        {"youtube_title": "ok", "youtube_tags": ["a", "3"]}


def test_a_cue_whose_words_all_ended_before_the_cut_is_dropped():
    """It used to be kept with `words: []`, and the caption builder then
    spread the cue's whole text (spoken BEFORE the clip) over the sliver."""
    from backend.services.clip_caption_timing import _filter_and_offset_segments
    seg = {"start": 10.0, "end": 18.0, "text": "said before the cut",
           "words": [{"word": "said", "start": 10.0, "end": 12.0}, {"word": "cut", "start": 16.0, "end": 17.2}]}
    assert _filter_and_offset_segments([seg], 17.5, 40.0) == []
    kept = _filter_and_offset_segments([seg], 16.5, 40.0)
    assert [w["word"] for w in kept[0]["words"]] == ["cut"]


# ── Odd-sized sources ───────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def odd_source(tmp_path_factory):
    """853x479 VP9 + audio: tone, two seconds of silence, tone."""
    if not HAVE_FFMPEG:
        pytest.skip("needs ffmpeg")
    src = tmp_path_factory.mktemp("odd") / "odd.webm"
    subprocess.run([
        "ffmpeg", "-v", "error", "-y",
        "-f", "lavfi", "-i", "testsrc=size=853x479:rate=25:duration=5",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=1.5",
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
        "-f", "lavfi", "-i", "sine=frequency=660:duration=1.5",
        "-filter_complex", "[2:a]atrim=duration=2[s];[1:a][s][3:a]concat=n=3:v=0:a=1[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "libvpx-vp9", "-b:v", "200k",
        "-pix_fmt", "yuv420p", "-c:a", "libopus", "-shortest", str(src),
    ], check=True, timeout=120)
    return src


def _dims(path: Path) -> tuple[int, int]:
    from backend.services.video_utils import probe_media
    w, h, _ = probe_media(path)
    return w, h


@needs_ffmpeg
def test_a_source_with_an_odd_width_or_height_can_be_cut(odd_source, tmp_path):
    from backend.services.ffmpeg_service import extract_clip
    out = tmp_path / "cut.mp4"
    asyncio.run(extract_clip(odd_source, 0.5, 2.5, out, vertical=False))
    assert _dims(out) == (852, 478)


@pytest.fixture
def runner_env(tmp_path, monkeypatch):
    """The tool runners with their job bookkeeping stubbed; ffmpeg is real."""
    from backend.core import tool_runners as tr
    monkeypatch.setattr("backend.api.tools.tool_out_path",
                        lambda job_id, ext=".mp4": tmp_path / f"{job_id}{ext}")
    ok, fail = AsyncMock(), AsyncMock()
    monkeypatch.setattr(tr, "_tool_progress", AsyncMock())
    monkeypatch.setattr(tr, "_tool_success", ok)
    monkeypatch.setattr(tr, "_tool_fail", fail)
    monkeypatch.setattr("backend.core.ws_manager.ws_manager.send_constraint_warning", AsyncMock())
    return SimpleNamespace(tr=tr, ok=ok, fail=fail, dir=tmp_path)


def _staged(odd_source: Path, tmp_path: Path) -> Path:
    # The runners delete their input (a staged copy) when they finish.
    p = tmp_path / "in.webm"
    shutil.copy2(odd_source, p)
    return p


@needs_ffmpeg
@pytest.mark.parametrize("run", [
    lambda tr, src: tr.run_tool_speed("odd-speed", src, speed=1.5),
    lambda tr, src: tr.run_tool_transform("odd-flip", src, "flip_h"),
    lambda tr, src: tr.run_tool_compress("odd-compress", src, resolution="original"),
    lambda tr, src: tr.run_tool_remove_silence("odd-silence", src),
], ids=["speed", "flip", "compress", "remove_silence"])
def test_the_source_sized_tools_encode_an_odd_sized_source(run, odd_source, runner_env):
    env = runner_env
    asyncio.run(run(env.tr, _staged(odd_source, env.dir)))
    env.fail.assert_not_awaited()
    env.ok.assert_awaited_once()
    out = env.ok.await_args.args[1]
    assert _dims(out) == (852, 478)


@needs_ffmpeg
def test_a_watermark_lands_on_an_odd_sized_source(odd_source, runner_env):
    env = runner_env
    logo = env.dir / "logo.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=red:size=64x64:d=1",
                    "-frames:v", "1", str(logo)], check=True, timeout=60)
    asyncio.run(env.tr.run_tool_watermark("odd-wm", _staged(odd_source, env.dir), logo,
                                          "bottom-right", 0.8, 15.0))
    env.fail.assert_not_awaited()
    assert _dims(env.ok.await_args.args[1]) == (852, 478)


# ── Long filter graphs go to ffmpeg in a file ───────────────────────────────

def test_a_short_graph_stays_on_the_command_line():
    from backend.services.video_utils import filter_graph_args
    made: list[Path] = []
    assert filter_graph_args("-vf", "hflip", made) == ["-vf", "hflip"]
    assert made == []


@needs_ffmpeg
@pytest.mark.parametrize("slash", [True, False], ids=["ffmpeg7+", "ffmpeg6-spelling"])
def test_a_long_graph_runs_from_a_file_under_either_spelling(slash, tmp_path, monkeypatch):
    """`-/vf` exists from ffmpeg 7; `-filter_script:v` / `-filter_complex_script`
    is the spelling ffmpeg 6 understands (7 and 8 still accept it). Both are
    run against the real binary with a graph past the argv limit."""
    from backend.services import video_utils as vu
    from backend.services.clip_extractor import _keep_ranges_expr
    if slash and not vu._ffmpeg_reads_slash_options():
        pytest.skip("the installed ffmpeg is older than 7 and has no `-/vf` (CI's Ubuntu ships 6.1)")
    monkeypatch.setattr(vu, "_ffmpeg_reads_slash_options", lambda: slash)
    ranges = [(i * 0.01, i * 0.01 + 0.005) for i in range(400)]
    expr = _keep_ranges_expr(ranges)
    made: list[Path] = []
    vf = vu.filter_graph_args("-vf", f"select='{expr}',setpts=N/FRAME_RATE/TB", made)
    af = vu.filter_graph_args("-af", f"aselect='{expr}',asetpts=N/SR/TB", made)
    assert len(made) == 2 and max(len(a) for a in vf + af) < 1000
    assert vf[0] == ("-/vf" if slash else "-filter_script:v")
    out = tmp_path / "out.mp4"
    res = subprocess.run(["ffmpeg", "-v", "error", "-y",
                          "-f", "lavfi", "-i", "testsrc=size=64x48:rate=25:duration=4",
                          "-f", "lavfi", "-i", "sine=duration=4", *vf, *af,
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(out)],
                         capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    assert out.stat().st_size > 1000
    fc_args = vu.filter_graph_args("-filter_complex", "[0:v]" + ",".join(["null"] * 2000) + "[v]", made)
    assert fc_args[0] == ("-/filter_complex" if slash else "-filter_complex_script")
    res = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                          "testsrc=size=64x48:rate=25:duration=1", *fc_args, "-map", "[v]",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", str(tmp_path / "fc.mp4")],
                         capture_output=True, text=True, timeout=120)
    assert res.returncode == 0, res.stderr
    for p in made:
        p.unlink()


def test_a_long_silence_cut_sends_its_filters_in_files(tmp_path, monkeypatch):
    """Hundreds of kept ranges make the select expressions longer than the
    Windows command line; past a safe size they go to ffmpeg in files, and
    the files are removed afterwards."""
    from backend.services import clip_extractor as ce
    from backend.services import video_utils as vu
    monkeypatch.setattr(vu, "_ffmpeg_reads_slash_options", lambda: True)
    seen = {}

    def fake_run(cmd, **_k):
        seen["cmd"] = cmd
        if "-/vf" in cmd:
            seen["vf_text"] = Path(cmd[cmd.index("-/vf") + 1]).read_text()
            seen["vf_file"] = Path(cmd[cmd.index("-/vf") + 1])
        Path(cmd[-1]).write_bytes(b"x" * 4096)
        return SimpleNamespace(returncode=0, stderr="", stdout="")
    monkeypatch.setattr("subprocess.run", fake_run)
    monkeypatch.setattr(ce, "_has_video_stream", lambda _p: True)
    monkeypatch.setattr("backend.services.video_utils.probe_duration", lambda *_a, **_k: 900.0)
    monkeypatch.setattr("backend.services.filler_words.find_fillers", AsyncMock(return_value=set()))

    def words(n):
        return [{"start": i * 2.0, "end": i * 2.0 + 0.5, "text": "w",
                 "words": [{"word": "w", "start": i * 2.0, "end": i * 2.0 + 0.5}]} for i in range(n)]

    clip = tmp_path / "long.mp4"
    clip.write_bytes(b"x" * 4096)
    asyncio.run(ce._remove_silence_and_fillers(clip, words(440)))
    assert "-/vf" in seen["cmd"] and "-/af" in seen["cmd"] and "-vf" not in seen["cmd"]
    assert seen["vf_text"].startswith("select='(") and "between(" in seen["vf_text"]
    assert max(len(a) for a in seen["cmd"]) < 1000
    assert not seen["vf_file"].exists()

    clip = tmp_path / "short.mp4"
    clip.write_bytes(b"x" * 4096)
    asyncio.run(ce._remove_silence_and_fillers(clip, words(10)))
    assert "-vf" in seen["cmd"] and "-/vf" not in seen["cmd"]


@needs_ffmpeg
@pytest.mark.real_aselect
def test_a_silence_cut_with_more_than_a_hundred_kept_ranges_runs(tmp_path, monkeypatch):
    from backend.services.video_utils import ffmpeg_aselect_cuts
    if not ffmpeg_aselect_cuts():
        pytest.skip("this ffmpeg's aselect keeps every sample (Ubuntu's 8.0.1); "
                    "test_a_broken_aselect_keeps_the_clip_and_says_so covers it")
    """ffmpeg's expression parser refuses a sum of more than 100 terms at one
    level, so every cut keeping more than 100 ranges failed, file or not.
    Real ffmpeg, 150 words a second apart."""
    from backend.services import clip_extractor as ce
    monkeypatch.setattr("backend.services.filler_words.find_fillers", AsyncMock(return_value=set()))
    clip = tmp_path / "talk.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=size=64x48:rate=10:duration=151",
                    "-f", "lavfi", "-i", "sine=duration=151", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(clip)], check=True, timeout=120)
    words = [{"word": "w", "start": i * 1.0, "end": i * 1.0 + 0.3} for i in range(150)]
    out, segs = asyncio.run(ce._remove_silence_and_fillers(clip, [{"start": 0, "end": 150, "text": "w",
                                                                   "words": words}]))
    assert out != clip and out.exists()
    from backend.services.video_utils import probe_duration
    assert 40 < probe_duration(out) < 70   # ~150 x 0.36 s kept


def test_the_keep_ranges_expression_stays_shallow_for_ffmpegs_parser():
    from backend.services.clip_extractor import _keep_ranges_expr
    assert _keep_ranges_expr([(0, 1), (2, 3)]) == "between(t\\,0.000\\,1.000)+between(t\\,2.000\\,3.000)"
    # `a+b+c…` nests one level per term, and a parenthesis adds one: the parser's depth on the
    # deepest path is the sum of both, and ffmpeg gives up at about 100.
    expr = _keep_ranges_expr([(i, i + 0.5) for i in range(20000)])
    depth, deepest, chain = 0, 0, [0]
    for ch in re.sub(r"between\([^)]*\)", "B", expr):
        if ch == "(":
            chain.append(0)
        elif ch == ")":
            chain.pop()
        elif ch == "+":
            chain[-1] += 1
        deepest = max(deepest, sum(chain) + len(chain))
    assert deepest < 60, deepest
    assert expr.count("between(") == 20000


# ── Cancel + failure, Save clips, deleting a source ─────────────────────────

@pytest.fixture(scope="module")
def _schema():
    from backend.database import init_db
    asyncio.run(init_db())


def test_a_cut_that_fails_after_a_cancel_stays_cancelled(_schema, tmp_path):
    async def run():
        from sqlalchemy import select
        from backend.agents.job_helper import create_job, update_job_status
        from backend.core import task_runner
        from backend.database import AsyncSessionLocal
        from backend.models.downloaded_video import DownloadedVideo
        from backend.models.job import Job
        from backend.services.clip_options import ExtractOptions
        import backend.services.clip_extractor as CE

        src = tmp_path / "src.mp4"
        src.write_bytes(b"fake")
        async with AsyncSessionLocal() as db:
            video = DownloadedVideo(user_id="local", title="Cancel+fail src", platform="youtube",
                                    video_path=str(src), duration_seconds=60)
            db.add(video)
            await db.commit()
            video_id = video.id
        job = await create_job("clip_extraction", "local", {})

        async def fake_extract(**_kw):
            await update_job_status(job.id, "cancelled")
            raise RuntimeError("ffmpeg died mid-cut")

        sent = []
        with patch.object(CE, "extract_viral_clips", fake_extract), \
             patch("backend.core.ws_manager.ws_manager.send", AsyncMock(side_effect=lambda m, *_a, **_k: sent.append(m))):
            await task_runner.run_extract_clips(
                job_id=job.id, downloaded_video_id=video_id,
                opts=ExtractOptions(mode="manual", max_clips=1, time_ranges=[{"start": 0, "end": 10}]),
                user_id="local",
            )
        async with AsyncSessionLocal() as db:
            row = (await db.execute(select(Job).where(Job.id == job.id))).scalar_one()
        return row, sent

    row, sent = asyncio.run(run())
    assert row.status == "cancelled"
    assert "ffmpeg died mid-cut" in (row.error_message or "")
    assert not [m for m in sent if isinstance(m, dict) and m.get("type") == "job_failed"]


def test_save_clips_with_no_file_left_is_not_a_success(tmp_path, monkeypatch):
    from backend.api import videos

    class _Db:
        async def execute(self, _q):
            row = SimpleNamespace(id="c1", title="t", video_path=str(tmp_path / "gone.mp4"))
            return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: [row]))
    monkeypatch.setattr(videos, "_safe_resolve_path", lambda p: Path(p))
    with pytest.raises(HTTPException) as e:
        asyncio.run(videos.save_clips({"clip_ids": ["c1"], "destination": str(tmp_path)}, db=_Db()))
    assert e.value.status_code == 404


def _seed_download(row_id: str, video: Path, thumb: Path | None) -> None:
    async def run():
        from backend.database import AsyncSessionLocal
        from backend.models.downloaded_video import DownloadedVideo
        async with AsyncSessionLocal() as db:
            db.add(DownloadedVideo(id=row_id, user_id="local", platform="import", title="x",
                                   video_path=str(video), thumbnail_path=str(thumb) if thumb else None))
            await db.commit()
    asyncio.run(run())


def _row_exists(row_id: str) -> bool:
    async def run():
        from backend.database import AsyncSessionLocal
        from backend.models.downloaded_video import DownloadedVideo
        async with AsyncSessionLocal() as db:
            return (await db.get(DownloadedVideo, row_id)) is not None
    return asyncio.run(run())


def test_deleting_a_source_whose_file_is_in_use_removes_the_row_and_says_so(_schema, tmp_path, monkeypatch):
    """On Windows an open file refuses to go: the route answered 500 with the
    row left pointing at a half-deleted set of files."""
    from backend.api.downloaded import delete_downloaded
    from backend.config import settings
    video = tmp_path / "held.mp4"
    video.write_bytes(b"x" * 64)
    settings.THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
    held_id = f"audit-1128-held-{uuid.uuid4().hex[:8]}"
    thumb = settings.THUMBNAILS_DIR / f"dl_{held_id}_thumb.jpg"
    thumb.write_bytes(b"x")
    _seed_download(held_id, video, thumb)
    real_unlink = Path.unlink

    def unlink(self, missing_ok=False):
        if self == video:
            raise PermissionError(32, "The process cannot access the file")
        return real_unlink(self, missing_ok=missing_ok)
    monkeypatch.setattr(Path, "unlink", unlink)
    answer = asyncio.run(delete_downloaded(held_id))
    monkeypatch.undo()
    assert answer["ok"] is True and answer["left_behind"] == ["held.mp4"]
    assert "held.mp4" in answer["message"]
    assert not _row_exists(held_id)
    assert not thumb.exists(), "the row's own poster is removed with it"


def test_a_poster_another_download_shares_is_kept(_schema, tmp_path):
    from backend.api.downloaded import delete_downloaded
    from backend.config import settings
    settings.THUMBNAILS_DIR.mkdir(parents=True, exist_ok=True)
    share = f"audit-1128-share-{uuid.uuid4().hex[:8]}"
    thumb = settings.THUMBNAILS_DIR / f"dl_{share}_thumb.jpg"
    thumb.write_bytes(b"x")
    for n in ("a", "b"):
        v = tmp_path / f"{n}.mp4"
        v.write_bytes(b"x")
        _seed_download(f"{share}-{n}", v, thumb)
    answer = asyncio.run(delete_downloaded(f"{share}-a"))
    assert answer == {"ok": True, "message": "Deleted"}
    assert thumb.exists()
    asyncio.run(delete_downloaded(f"{share}-b"))
    assert not thumb.exists()


# ── an ffmpeg whose aselect cuts nothing ────────────────────────────────────

@pytest.mark.real_aselect
def test_the_aselect_probe_reads_what_comes_out(monkeypatch):
    from backend.services import video_utils as vu
    calls = []

    def runs(stdout=b"", exc=None):
        def fake(*a, **k):
            calls.append(a)
            if exc:
                raise exc
            return subprocess.CompletedProcess(a[0], 0, stdout=stdout, stderr=b"")
        return fake

    monkeypatch.setattr(vu.subprocess, "run", runs(b"\0" * 88200))
    assert vu.ffmpeg_aselect_cuts() is False
    assert vu.ffmpeg_aselect_cuts() is False and len(calls) == 2   # a broken answer is asked again
    monkeypatch.setattr(vu.subprocess, "run", runs(b""))           # the user installed a working ffmpeg
    assert vu.ffmpeg_aselect_cuts() is True                        # ...and it counts without a restart
    monkeypatch.setattr(vu.subprocess, "run", runs(b"\0" * 88200))
    assert vu.ffmpeg_aselect_cuts() is True and len(calls) == 3    # a working answer is kept
    vu.reset_aselect_probe()
    monkeypatch.setattr(vu.subprocess, "run", runs(exc=FileNotFoundError("ffmpeg")))
    assert vu.ffmpeg_aselect_cuts() is True          # no ffmpeg: the ordinary error path says so


@pytest.mark.real_aselect
@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_the_probe_agrees_with_a_real_aselect_cut(tmp_path):
    """Everywhere else a working aselect is stood in; this ties the probe to what this machine's
    ffmpeg really does, so a probe that wrongly said False can't hide behind a green suite."""
    from backend.services.video_utils import ffmpeg_aselect_cuts, probe_duration
    out = tmp_path / "cut.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=duration=4",
                    "-af", "aselect='between(t\\,0\\,1)',asetpts=N/SR/TB", str(out)], check=True, timeout=60)
    assert ffmpeg_aselect_cuts() is (probe_duration(out) < 2.0)


def test_a_broken_aselect_refuses_the_cut_before_any_encode(tmp_path, monkeypatch):
    """Ubuntu 26.04's ffmpeg 8.0.1 cuts the picture and keeps all the sound: the "cleaned"
    clip used to come back out of sync with ffmpeg exiting 0."""
    from backend.services import clip_extractor as ce
    from backend.services import video_utils as vu
    monkeypatch.setattr("backend.services.filler_words.find_fillers", AsyncMock(return_value=set()))
    monkeypatch.setattr(vu, "ffmpeg_aselect_cuts", lambda: False)
    ran = []
    monkeypatch.setattr("subprocess.run", lambda *a, **k: ran.append(a) or None)
    clip = tmp_path / "talk.mp4"
    clip.write_bytes(b"x")
    words = [{"word": "w", "start": i * 2.0, "end": i * 2.0 + 0.3} for i in range(5)]
    seg = [{"start": 0, "end": 10, "text": "w", "words": words}]
    monkeypatch.setattr(ce, "_has_video_stream", lambda p: True)
    monkeypatch.setattr("backend.services.video_utils.probe_duration", lambda p, d=0.0: 10.0)
    with pytest.raises(RuntimeError, match="out of sync"):
        asyncio.run(ce._remove_silence_and_fillers(clip, seg))
    assert ran == []                                     # no encode was started
    assert clip.exists()                                 # the clip is kept as it was
