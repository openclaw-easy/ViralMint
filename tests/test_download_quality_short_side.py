# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""A download's quality names the picture's SHORT side, as it does everywhere else.

1080p is 1920x1080, 1080x1920 and 1080x1080 alike. Until 2026-12-01 the format chain's first
step was `bestvideo[height<=1080]`, and height is the LONG side of a vertical video: every
YouTube Short downloaded with defaults came down at 608x1080, a Short asked at 720p at
360x640, a TikTok at 576x1024. And no quality changed the sort, whose fixed `res:1080` beat
every bigger ask, so "4K" came down at 1080p. Now the first step's cap measures the short side
(portrait by width, the rest by height) and a quality carries its own `res:N` in the sort.

These tests run yt-dlp's OWN selector and sorter (YoutubeDL.process_ie_result, no network)
over the format lists real links returned (tests/fixtures/download_format_lists.json), with
the options and the chain the engine hands an attempt. A yt-dlp release that changed what
`aspect_ratio`, `res:N` or the alternatives mean fails here first.
"""
import json
from pathlib import Path

import pytest
import yt_dlp
from yt_dlp.utils import ExtractorError

from backend.download import engine, opts
from backend.services import download_options as dlo
from tests.download_fakes import ytdlp  # noqa: F401  (fixture)

LISTS = json.loads((Path(__file__).parent / "fixtures" / "download_format_lists.json").read_text())["links"]
REAL_YDL = yt_dlp.YoutubeDL      # the `ytdlp` fixture replaces yt_dlp.YoutubeDL; this keeps the real one


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    def refuse(self, *a, **k):
        raise AssertionError("format selection must not touch the network")
    monkeypatch.setattr(REAL_YDL, "urlopen", refuse)


def pick(formats: list[dict], quality: str | None = None, *, url: str = "https://example.com/v",
         extractor: str = "generic", extractor_key: str = "Generic") -> tuple[int | None, int | None, str, int]:
    """What the engine downloads from these formats at this quality: (width, height, format_id, step).

    The chain is walked as the engine walks it when a step matches nothing ("Requested format is not
    available" is NO_FORMATS, and NO_FORMATS without cookies is the next step)."""
    options = {"quality": quality} if quality else None
    chain = dlo.format_chain(options) or opts.FORMAT_CHAIN            # the engine's own line
    o = {**opts.build(url, jar=None), **dlo.ydl_overrides(options)}
    for step, fmt in enumerate(chain, start=1):
        info = {"id": "v", "title": "v", "_type": "video", "webpage_url": url, "original_url": url,
                "extractor": extractor, "extractor_key": extractor_key, "formats": [dict(f) for f in formats]}
        try:
            with REAL_YDL({**o, "format": fmt}) as ydl:
                chosen = ydl.process_ie_result(info, download=False)
        except ExtractorError as miss:
            assert "requested format is not available" in str(miss).lower()
            continue
        video = next(f for f in chosen.get("requested_formats") or [chosen] if f.get("vcodec") != "none")
        return video.get("width"), video.get("height"), chosen["format_id"], step
    raise AssertionError(f"no step of {chain} found a format")


def link(label: str, quality: str | None = None):
    src = LISTS[label]
    return pick(src["formats"], quality, url=src["url"], extractor=src["extractor"], extractor_key=src["extractor_key"])


# ── Vertical video: the bug ──────────────────────────────────────────────────

@pytest.mark.parametrize("quality,size", [
    (None, (1080, 1920)),        # was 608x1080, the reported Short
    ("best", (1080, 1920)),      # unchanged: "best" never had the gate
    ("1080p", (1080, 1920)),     # was 608x1080
    ("720p", (720, 1280)),       # was 360x640, the report's other two Shorts
    ("480p", (480, 854)),        # was 240x426
    ("1440p", (1440, 2560)),     # was 720x1280
    ("2160p", (1440, 2560)),     # the largest it has; was 1080x1920
])
def test_a_youtube_short_comes_down_at_the_size_asked_for_on_its_short_side(quality, size):
    assert link("yt-short-report", quality)[:2] == size


def test_a_short_by_default_is_the_h264_stream_in_an_mp4_not_a_vp9_mkv():
    # The old pick (608x1080) only exists as VP9/AV1, and VP9 + AAC merges into an MKV.
    assert link("yt-short-report")[2] == "137+140"


@pytest.mark.parametrize("label,quality,size", [
    ("tiktok-1", None, (1080, 1920)),          # was 576x1024
    ("tiktok-1", "720p", (720, 1280)),         # was: the first step found nothing, the second gave 1080x1920
    ("tiktok-1", "480p", (576, 1024)),         # nothing at or under 480: the closest above, never a failure
    ("instagram-reel", None, (720, 1280)),     # was 472x840
    ("instagram-reel", "480p", (472, 840)),    # was 720x1280, after a miss
    ("x-vertical", None, (720, 1280)),         # was 480x852
    ("x-vertical", "720p", (720, 1280)),       # was 320x568
    ("x-vertical", "480p", (480, 852)),        # was 720x1280, after a miss
])
def test_other_sites_vertical_videos_are_measured_on_the_short_side_too(label, quality, size):
    assert link(label, quality)[:2] == size


# ── Landscape and square: unchanged where they were right ────────────────────

@pytest.mark.parametrize("quality,size", [
    (None, (1920, 1080)), ("best", (1920, 1080)), ("1080p", (1920, 1080)),
    ("720p", (1280, 720)), ("480p", (854, 480)),
    ("1440p", (2560, 1440)),     # was 1920x1080: the shared res:1080 sort beat the ask
    ("2160p", (3840, 2160)),     # was 1920x1080
])
def test_a_4k_landscape_video_keeps_1080p_by_default_and_gets_4k_when_asked(quality, size):
    assert link("yt-4k-landscape", quality)[:2] == size


@pytest.mark.parametrize("quality,size", [(None, (2048, 872)), ("720p", (1280, 546)), ("480p", (854, 364))])
def test_a_scope_video_wider_than_1920_is_1080p_by_its_short_side(quality, size):
    assert link("yt-ultrawide", quality)[:2] == size


def test_a_square_video_is_its_side():
    assert link("x-square")[:2] == (720, 720)
    square = [{"format_id": str(s), "url": f"https://media.invalid/{s}", "ext": "mp4", "width": s, "height": s,
               "vcodec": "avc1.64001F", "acodec": "mp4a.40.2", "tbr": s * 2} for s in (1080, 720, 480)]
    assert pick(square)[:2] == (1080, 1080)
    assert pick(square, "720p")[:2] == (720, 720)


def test_a_single_file_under_the_cap_beats_separate_streams_over_it():
    # This square tweet's separate (HLS) streams are 720 only, its single files 320, 540 and 720: the cap
    # holds with the 320 file, as it always did.
    assert link("x-square", "480p")[:3] == (320, 320, "http-432")


# ── The chain keeps its steps ────────────────────────────────────────────────

@pytest.mark.parametrize("label", sorted(LISTS))
def test_every_real_list_downloads_on_the_first_step_at_every_quality(label):
    # The old explicit first step found nothing whenever a source had nothing under the cap by height
    # (a TikTok at 720p): a wasted attempt, and with cookies the policy then dropped them.
    for quality in (None, *dlo.QUALITY_CHOICES):
        assert link(label, quality)[3] == 1, (label, quality)


def test_formats_that_report_no_size_still_download_the_best_bitrate():
    # A plain HLS playlist without RESOLUTION: nothing to measure, so every quality takes the same stream.
    hls = [{"format_id": f"hls-{b}", "url": f"https://media.invalid/{b}.m3u8", "ext": "mp4", "protocol": "m3u8_native",
            "vcodec": "avc1.64001F", "acodec": "mp4a.40.2", "tbr": b} for b in (800, 2000, 5000)]
    assert {pick(hls, q)[2] for q in (None, *dlo.QUALITY_CHOICES)} == {"hls-5000"}


# ── The engine hands the attempt exactly that ────────────────────────────────

@pytest.mark.asyncio
@pytest.mark.parametrize("quality,first,res", [
    (None, dlo.first_step(1080), 1080), ("720p", dlo.first_step(720), 720),
    ("2160p", dlo.first_step(2160), 2160), ("best", "bestvideo+bestaudio/best", 1080)])
async def test_the_engine_hands_the_attempt_the_quality_as_its_first_step_and_its_sort(
        ytdlp, tmp_path, quality, first, res):  # noqa: F811
    req = engine.Request(url="https://www.youtube.com/watch?v=abc", output_dir=tmp_path,
                         stem="vid1", extract_audio=False, options={"quality": quality} if quality else {})
    await engine.run(req)
    attempt = ytdlp.calls[0]
    assert attempt["format"] == first
    assert attempt["format_sort"] == dlo.format_sort(res)
