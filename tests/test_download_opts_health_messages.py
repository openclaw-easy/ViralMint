# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""The small modules of backend/download: options, the downloader's health
memory, and the words shown to people."""
import re

import pytest

from backend.core.exceptions import VideoUnavailableError
from backend.download import health, messages, opts
from backend.download.classify import ErrorClass as E
from backend.download.classify import headline, unavailable_kind
from backend.download.cookies import SiteJar

URL = "https://www.youtube.com/watch?v=abc"


# ── opts ─────────────────────────────────────────────────────────────────────

def test_build_has_every_layer_and_no_cookie_key_without_a_jar():
    o = opts.build(URL, jar=None, socket_timeout=15)
    assert {"quiet", "logger", "noplaylist", "extractor_args", "js_runtimes", "http_headers"} <= set(o)
    assert o["socket_timeout"] == 15 and o["http_headers"]["User-Agent"]
    assert "cookiefile" not in o and "cookiesfrombrowser" not in o


JAR = SiteJar("youtube", "# Netscape HTTP Cookie File\n\n.youtube.com\tTRUE\t/\tTRUE\t0\tSID\tv\n", 1)


def test_build_uses_the_jar_and_never_a_live_browser_read():
    o = opts.build(URL, jar=JAR, cookiesfrombrowser=("chrome",))     # even if a caller asks for one
    assert o["cookiefile"].getvalue() == JAR.text and "cookiesfrombrowser" not in o


def test_every_call_gets_a_stream_of_its_own_at_the_start():
    # yt-dlp reads `cookiefile` from where the stream stands and writes its jar
    # back into it on close: a stream handed to a second call would be spent.
    first, second = opts.build(URL, jar=JAR)["cookiefile"], opts.build(URL, jar=JAR)["cookiefile"]
    first.read()
    assert first is not second and second.tell() == 0 and second.read() == JAR.text
    base = {"format": "best"}
    a, b = opts.with_jar(dict(base), JAR)["cookiefile"], opts.with_jar(dict(base), JAR)["cookiefile"]
    assert a is not b and "cookiefile" not in opts.with_jar(dict(base, cookiefile=a), None)


def test_with_no_jar_every_cookie_source_is_removed():
    o = opts.build(URL, jar=JAR)
    o["cookiesfrombrowser"] = ("chrome",)
    assert "cookiefile" not in opts.with_jar(o, None) and "cookiesfrombrowser" not in o


def test_x_links_get_the_referer_their_cdn_checks():
    assert opts.http_headers("https://x.com/a/status/1")["Referer"] == "https://x.com/"
    assert opts.http_headers("https://video.twimg.com/v.mp4")["Referer"] == "https://x.com/"


def test_no_other_site_gets_a_referer_we_made_up():
    # 2026-11-29: Bilibili's API answered HTTP 403 to every request carrying the google.com Referer this module sent
    # to all sites (3 of 3, against 3 of 3 working with no Referer or bilibili's own, in the same minutes), so every
    # Bilibili download failed at the probe. yt-dlp's extractors send the Referer each site needs; we add one only
    # where a site's CDN is known to check it (X).
    for other in (URL, "https://www.bilibili.com/video/BV1KW1HzKENK", "https://upos-sz-mirrorcosov.bilivideo.com/x.m4s",
                  "https://www.dropbox.com/s/a.mp4", "https://box.com/f/1", None):   # a host merely ENDING in "x.com" is not X
        headers = opts.http_headers(other)
        assert "Referer" not in headers, other
        assert headers["User-Agent"]


def test_bilibili_downloads_in_ranged_chunks():
    # 2026-11-29: Bilibili's overseas CDN mirror (upos-sz-mirrorcosov.bilivideo.com) answers HTTP 567 to a GET
    # without a Range header and 206 to a ranged one; the same signed address failed plain and downloaded in chunks.
    for url in ("https://www.bilibili.com/video/BV1KW1HzKENK", "https://m.bilibili.com/video/BV1x", "https://b23.tv/abc123"):
        assert opts.build(url, jar=None)["http_chunk_size"] == 10 * 1024 * 1024, url
    for url in (URL, "https://www.tiktok.com/@a/video/1", "https://notbilibili.com/v", None):
        assert "http_chunk_size" not in opts.build(url, jar=None), url
    # a caller's own choice still wins over the site default
    assert opts.build("https://www.bilibili.com/video/BV1", jar=None, http_chunk_size=1)["http_chunk_size"] == 1



def test_youtube_uses_ytdlps_own_player_clients():
    # A hand-tuned client list was pinned for six months; on 2026-11-26 it downloaded 1 of 6
    # test videos (HTTP 403) while yt-dlp's default downloaded 6 of 6 (opts.js_opts has the
    # measurement). yt-dlp maintains its default against YouTube, so no list of ours is sent.
    youtube = opts.build(URL, jar=None)["extractor_args"]["youtube"]
    assert "player_client" not in youtube
    # the two settings that stay
    assert youtube["webpage_client"] == ["web"]
    assert youtube["formats"] == ["missing_pot"]


def test_a_playlist_result_is_unwrapped_to_its_first_video():
    nested = {"_type": "playlist", "entries": [{"_type": "playlist", "entries": [None, {"id": "v1"}]}]}
    assert opts.single_video_info(nested) == {"id": "v1"}
    assert opts.single_video_info({"id": "v2"}) == {"id": "v2"}
    assert opts.single_video_info(None) is None
    with pytest.raises(VideoUnavailableError):
        opts.single_video_info({"_type": "playlist", "entries": []})


def test_format_chain_ends_on_the_single_best_stream():
    assert len(opts.FORMAT_CHAIN) == 3 and opts.FORMAT_CHAIN[-1] == "best"


# ── health ───────────────────────────────────────────────────────────────────

@pytest.fixture
def clean_health(monkeypatch):
    monkeypatch.setattr(health, "_consecutive_download_failures", 0)
    monkeypatch.setattr(health, "_rate_limit_by_host", {})
    counted = []
    monkeypatch.setattr(health, "_count_failure", lambda: counted.append(1))
    return counted


@pytest.mark.parametrize("cls", [c for c in E if c not in (E.UNKNOWN, E.NO_FORMATS)])
def test_only_unexplained_failures_feed_the_update_streak(clean_health, cls):
    assert health.record_failure(cls, URL) is False and clean_health == []


@pytest.mark.parametrize("cls", [E.UNKNOWN, E.NO_FORMATS])
def test_an_unexplained_failure_on_a_supported_site_counts(clean_health, cls):
    assert health.record_failure(cls, URL) is True and clean_health == [1]


def test_a_failure_on_a_site_yt_dlp_has_no_extractor_for_never_counts(clean_health):
    assert health.record_failure(E.UNKNOWN, "https://some-site.example/watch/9") is False
    assert clean_health == []


def test_a_success_clears_the_streak(monkeypatch):
    monkeypatch.setattr(health, "_consecutive_download_failures", 2)
    health.record_success(URL)
    assert health._consecutive_download_failures == 0


def test_a_429_arms_a_cooldown_for_that_host_only(clean_health):
    assert health.cooldown_for(URL) == 0
    health.record_rate_limit(URL)
    assert 0 < health.cooldown_for(URL) <= health.RATE_LIMIT_BACKOFF_BASE
    assert health.cooldown_for("https://www.youtube.com/watch?v=other") > 0
    assert health.cooldown_for("https://www.tiktok.com/@a/video/1") == 0


def test_repeated_429s_back_off_longer_up_to_the_cap(clean_health):
    waits = [health.record_rate_limit(URL) for _ in range(5)]
    assert waits == [60, 120, 240, 300, 300]


# ── messages ─────────────────────────────────────────────────────────────────

def test_every_class_has_a_sentence_without_raw_ytdlp_text():
    raw = "ERROR: [youtube] abc: something /Users/me/secret/cookies.txt SESSION=abcdef"
    for cls in E:
        sentence = messages.for_class(cls, raw, URL)
        assert sentence and "\n" not in sentence
        if cls is not E.UNKNOWN and cls is not E.MERGE_RENAME and cls is not E.POSTPROCESSING:
            assert "secret" not in sentence and "SESSION" not in sentence, cls


@pytest.mark.parametrize("text,kind,sentence", [
    ("ERROR: [youtube] a: Private video. Sign in if you've been granted access", "private", "This video is private."),
    ("ERROR: [youtube] a: Join this channel to get access to members-only content", "members", "This video is members-only."),
    ("ERROR: [youtube] a: Video unavailable. The uploader has not made this video available in your country", "geo", "This video is blocked in your country."),
    ("ERROR: [youtube] a: This video has been removed by the uploader.", "removed", "This video has been removed."),
    ("ERROR: [youtube] a: Video unavailable", "", "Video unavailable. It may be removed, private or region-locked."),
])
def test_unavailable_says_why_when_the_site_said_why(text, kind, sentence):
    assert unavailable_kind(text, URL) == kind
    assert messages.for_class(E.UNAVAILABLE, text, URL) == sentence
    assert messages.humanize_download_error(text) == sentence


def test_sign_in_message_names_the_site_that_asked():
    assert re.search(r"\byoutube\.com\b", messages.sign_in_message(URL))
    msg = messages.sign_in_message("https://www.instagram.com/reel/abc/")
    assert re.search(r"\binstagram\.com\b", msg) and "YouTube" not in msg


def test_sign_in_message_does_not_say_sign_in_when_the_browser_cannot_be_read():
    hint = "macOS is blocking ViralMint from reading Chrome's cookies…"
    msg = messages.sign_in_message(URL, hint)
    assert hint in msg and "open Chrome" not in msg


def test_sign_in_advice_names_the_browser_we_read_never_chrome_for_everyone():
    """It said "open Chrome" to every YouTube user until 2026-11-18, Firefox and Edge users included."""
    assert "open Firefox →" in messages.sign_in_message(URL, browser="Firefox")
    unknown = messages.sign_in_message(URL)
    assert "Chrome, Brave, Edge or Firefox" in unknown and "Safari" in unknown
    other = messages.sign_in_message("https://vimeo.com/1", browser="Edge")
    assert "vimeo.com" in other and "in Edge" in other


def test_humanize_passes_our_own_sentences_through_and_translates_raw_text():
    ours = "Download stalled: no data for 10 minutes (0.0 MB received)."
    assert messages.humanize_download_error(ours) == ours
    assert messages.humanize_download_error("") == "Download failed."
    raw = "Download failed: ERROR: [youtube] a: Unable to download webpage: HTTP Error 429: Too Many Requests"
    assert "rate-limiting" in messages.humanize_download_error(raw, URL)


def test_headline_drops_later_lines_paths_and_long_blobs():
    assert headline("ERROR: first line\n  File \"/x/y.py\"\nTraceback") == "first line"
    long = "ERROR: Invalid cookies: " + "a/b=" * 200
    assert headline(long) == "Invalid cookies."
    assert len(headline("x" * 500)) == 201


def test_batch_failure_message():
    f = messages.download_failure_message
    assert f([], 3, abort_reason="rate-limited").startswith("The site is rate-limiting")     # unknown: never a guess
    assert f([], 3, abort_reason="rate-limited", url="https://www.tiktok.com/@a/video/1").startswith("tiktok.com is rate-limiting")
    assert f([], 3, abort_reason="rate-limited", url=URL).startswith("YouTube is rate-limiting")
    bot = f([], 3, abort_reason="bot-detection", url="https://www.instagram.com/reel/x/")
    assert bot.startswith("instagram.com blocked") and "YouTube" not in bot
    assert f(["ERROR: [youtube] a: Private video"], 1) == "This video is private."
    assert f(["ERROR: [youtube] a: Private video", "x"], 2) == "All 2 downloads failed: This video is private."
    assert f([], 2).startswith("All downloads failed")


# ── The site and the browser by name (2026-11-18; coverage sweep 2026-11-19) ──

def test_site_label_opens_a_sentence_with_the_real_site_or_the_site():
    assert messages.site_label(URL) == "YouTube"
    assert messages.site_label("https://vimeo.com/1") == "vimeo.com"
    assert messages.site_label(None) == "The site"
    assert messages.site_label("") == "The site"


def test_a_bot_check_on_an_unknown_site_says_it_not_a_guess():
    msg = messages.download_failure_message([], 3, abort_reason="bot-detection")
    assert msg.startswith("The site blocked the download") and "Open it in your browser" in msg
    assert "YouTube" not in msg


def test_browser_label_is_a_closed_name():
    from backend.download.cookies import browser_label
    assert [browser_label(b) for b in ("chrome", "brave", "edge", "firefox")] == ["Chrome", "Brave", "Edge", "Firefox"]
    assert browser_label("safari") is None and browser_label(None) is None and browser_label("") is None


def _fake_store(monkeypatch, *, browser=None, status_error=None, hint=None):
    from types import SimpleNamespace
    from backend.download import cookies

    class Store:
        def hint(self):
            return hint

        def status(self):
            if status_error:
                raise status_error
            return SimpleNamespace(browser=browser)
    monkeypatch.setattr(cookies, "store", lambda: Store())


def test_the_engine_names_the_browser_it_reads_in_the_sign_in_sentence(monkeypatch):
    from backend.core.exceptions import BotDetectionError
    from backend.download import engine
    from backend.download.policy import Outcome, Step, StepKind
    _fake_store(monkeypatch, browser="firefox")
    exc = engine._exception_for(Step(StepKind.STOP, outcome=Outcome.SIGN_IN), E.SIGN_IN_REQUIRED, "Sign in", URL)
    assert isinstance(exc, BotDetectionError)
    assert "open Firefox →" in str(exc) and exc.error_class is E.SIGN_IN_REQUIRED


def test_a_cookie_status_that_cant_be_read_still_gives_the_sentence(monkeypatch):
    from backend.download import engine
    from backend.download.policy import Outcome, Step, StepKind
    _fake_store(monkeypatch, status_error=RuntimeError("profile locked"))
    exc = engine._exception_for(Step(StepKind.STOP, outcome=Outcome.SIGN_IN), E.SIGN_IN_REQUIRED, "Sign in", URL)
    assert "Chrome, Brave, Edge or Firefox" in str(exc)       # the list, never one browser for everyone


def test_an_unreadable_browser_hint_replaces_the_sign_in_advice_in_the_engine(monkeypatch):
    from backend.download import engine
    from backend.download.policy import Outcome, Step, StepKind
    hint = "macOS is blocking ViralMint from reading Chrome's cookies."
    _fake_store(monkeypatch, browser="chrome", hint=hint)
    exc = engine._exception_for(Step(StepKind.STOP, outcome=Outcome.SIGN_IN), E.SIGN_IN_REQUIRED, "Sign in", URL)
    assert hint in str(exc) and "open Chrome" not in str(exc)
