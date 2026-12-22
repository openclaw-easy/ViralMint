# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""A scripted yt-dlp for the download engine's tests (no network).

`script` is a list consumed one item per `extract_info(download=True)` call:
a string raises yt-dlp's DownloadError with that text; an Exception instance
is raised as is; "ok" writes the output file and returns an info dict. The
last item repeats. Metadata-only calls (download=False) use `probe_script`
the same way, with "ok" returning info and writing nothing.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yt_dlp

from backend.download import cookies as cookies_mod
from backend.download import health, outputs, progress
from backend.download.cookies import CookieStore

VIDEO_BYTES = 200_000
INFO = {"id": "vid1", "title": "A title", "duration": 42, "uploader": "Someone", "height": 1080,
        "view_count": 10, "like_count": 2, "comment_count": 1, "tags": ["a"], "categories": ["Music"]}


# A browser signed in to several sites: what a download of one of them may
# carry is that site's lines only (cookies.CookieStore, cookie_sites).
SITE_LINES = (
    ".youtube.com\tTRUE\t/\tTRUE\t1999999999\tSAPISID\tyt-sapisid\n"
    "#HttpOnly_.youtube.com\tTRUE\t/\tTRUE\t1999999999\tLOGIN_INFO\tyt-login\n"
    ".google.com\tTRUE\t/\tTRUE\t1999999999\tSID\tgoogle-sid\n"
    "#HttpOnly_.x.com\tTRUE\t/\tTRUE\t1999999999\tauth_token\tx-token\n"
    ".some-site.example\tTRUE\t/\tTRUE\t1999999999\tsess\tsite-sess\n"
    ".notyoutube.com\tTRUE\t/\tTRUE\t1999999999\tlook\tlookalike-1\n"
    "youtube.com.evil.com\tFALSE\t/\tTRUE\t1999999999\tlook\tlookalike-2\n"
)


def jar_text(n: int = 25) -> str:
    """The whole browser's cookies as Netscape text (what the browser read returns)."""
    return "# Netscape HTTP Cookie File\n\n" + SITE_LINES + "".join(
        f".example{i}.com\tTRUE\t/\tTRUE\t1999999999\tname{i}\tvalue{i}\n" for i in range(n))


def seed_site(store: CookieStore, target: str, text: str, at: float) -> Path:
    """Store `target`'s site's part of `text`, read at `at` (an earlier run's file); no other site."""
    from backend.download import cookie_jar, cookie_sites
    site = cookie_sites.site_for(target)
    assert store._prepare_folder()
    with store._state:
        store._write(site, cookie_jar.only(text, site.owns)[0], used=at, at=at)
    return store._file(site)


class Scripted:
    def __init__(self):
        self.script: list = ["ok"]
        self.probe_script: list = ["ok"]
        self.calls: list[dict] = []          # the options of every download attempt
        self.probe_calls: list[dict] = []
        self.waits: list[float] = []         # every wait the ladder asked for
        self.cancel_after_attempt: int | None = None
        self.info = dict(INFO)
        self.browser_reads = 0
        self.browser_error: Exception | None = None
        self.streak: list = []               # failures that counted toward the yt-dlp update streak
        self.on_ok = None                    # optional hook(opts) run instead of writing the default file

    def _next(self, script: list, n: int):
        return script[min(n, len(script) - 1)]

    @property
    def cancelled(self) -> bool:
        return self.cancel_after_attempt is not None and len(self.calls) >= self.cancel_after_attempt


@pytest.fixture
def ytdlp(monkeypatch, tmp_path):
    """Installs the scripted yt-dlp, a CookieStore with a fake browser, no real
    sleeping, and a clean health memory. Returns the `Scripted` controller."""
    s = Scripted()

    class FakeYDL:
        def __init__(self, opts):
            self.opts = opts

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def extract_info(self, url, download=False):
            if not download:
                item = s._next(s.probe_script, len(s.probe_calls))
                s.probe_calls.append(dict(self.opts))
            else:
                item = s._next(s.script, len(s.calls))
                s.calls.append(dict(self.opts))
            if isinstance(item, BaseException):
                raise item
            if item != "ok":
                raise yt_dlp.utils.DownloadError(item)
            if download:
                if s.on_ok:
                    s.on_ok(self.opts)
                else:
                    stem = self.opts["outtmpl"].replace(".%(ext)s", "")
                    pps = self.opts.get("postprocessors") or []
                    audio = next((pp for pp in pps if pp.get("key") == "FFmpegExtractAudio"), None)
                    ext = audio["preferredcodec"] if audio else "mp4"
                    Path(f"{stem}.{ext}").write_bytes(b"x" * VIDEO_BYTES)
            return dict(s.info)

    monkeypatch.setattr(yt_dlp, "YoutubeDL", FakeYDL)

    def fake_browser(browser):
        s.browser_reads += 1
        if s.browser_error:
            raise s.browser_error
        return jar_text()

    store = CookieStore(tmp_path / "site_cookies", extract=fake_browser,
                        detect=lambda: "chrome", diagnose=lambda b: "no_access",
                        disabled=lambda: False)
    monkeypatch.setattr(cookies_mod, "_store", store)
    s.store = store

    monkeypatch.setattr(progress, "cancellable_sleep", lambda seconds, job_id, loop: s.waits.append(seconds))
    monkeypatch.setattr(progress, "job_cancelled_from_thread", lambda job_id, loop: s.cancelled)
    monkeypatch.setattr("backend.services.video_utils.probe_duration", lambda path, default=0.0: 42.0)
    monkeypatch.setattr(outputs, "extract_audio_locally", lambda video, audio_dir, stem: None)
    monkeypatch.setattr(health, "_rate_limit_by_host", {})
    monkeypatch.setattr(health, "_consecutive_download_failures", 0)
    monkeypatch.setattr(health, "_count_failure", lambda: s.streak.append(1))
    return s
