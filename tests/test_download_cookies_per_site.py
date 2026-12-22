# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Per-site cookies: a download carries the cookies of the site it downloads
from and nothing else, and nothing readable is left on disk.

Before, every download, link lookup and Scout search read the cookies of
every site the person was signed in to and left them all, as plain text, in
TMP_DIR/browser_cookies.txt. Now `CookieStore` keeps one encrypted file per
site and hands yt-dlp an in-memory stream. No real browser, no Keychain, no
network: the browser's read is the text below.
"""
from __future__ import annotations

import asyncio
import os
import time
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest
import yt_dlp

from backend.config import DATA_DIR, settings
from backend.core.exceptions import DownloadError, ExtractorMissingError
from backend.download import cookie_sites, engine, opts
from backend.download import cookies as cookies_mod
from backend.download.cookies import EXTRACT_COOLDOWN_S, CookieState, CookieStore, remove_legacy_jar
from tests.download_fakes import ytdlp  # noqa: F401  (fixture)

MARK = "MARKER-c00k1e-9f3a"          # one YouTube cookie's value; must never be readable on disk
YT = "https://www.youtube.com/watch?v=abc"
X = "https://x.com/someone/status/1"
E403 = "ERROR: unable to download video data: HTTP Error 403: Forbidden"
BOT = "ERROR: [youtube] abc: Sign in to confirm you're not a bot. Use --cookies-from-browser or --cookies for the authentication."

BROWSER = "# Netscape HTTP Cookie File\n\n" + "".join(line + "\n" for line in (
    f".youtube.com\tTRUE\t/\tTRUE\t1999999999\tSAPISID\tyt-{MARK}",
    "#HttpOnly_.youtube.com\tTRUE\t/\tTRUE\t1999999999\tLOGIN_INFO\tyt-login",
    "www.youtube.com\tFALSE\t/\tTRUE\t0\tPREF\tyt-pref",
    ".google.com\tTRUE\t/\tTRUE\t1999999999\tSID\tgoogle-sid",               # the Google account: never sent
    "#HttpOnly_accounts.google.com\tFALSE\t/\tTRUE\t1999999999\tLSID\tgoogle-lsid",
    ".google.co.uk\tTRUE\t/\tTRUE\t1999999999\tSID\tgoogle-uk",
    "#HttpOnly_.x.com\tTRUE\t/\tTRUE\t1999999999\tauth_token\tx-token",
    ".twitter.com\tTRUE\t/\tTRUE\t1999999999\tct0\tx-ct0",
    ".bilibili.com\tTRUE\t/\tFALSE\t1999999999\tSESSDATA\tbili-sess",
    ".notyoutube.com\tTRUE\t/\tTRUE\t1999999999\tlook\tlook-1",
    "youtube.com.evil.com\tFALSE\t/\tTRUE\t1999999999\tlook\tlook-2",
    ".evil-youtube.com\tTRUE\t/\tTRUE\t1999999999\tlook\tlook-3",
    ".bbc.co.uk\tTRUE\t/\tFALSE\t1999999999\tckns\tbbc-1",
    "#HttpOnly_.other.co.uk\tTRUE\t/\tFALSE\t1999999999\tsid\tother-uk",
    ".globo.com.br\tTRUE\t/\tFALSE\t1999999999\tglbid\tglobo-1",
    ".nhk.or.jp\tTRUE\t/\tFALSE\t1999999999\tnhk\tnhk-1",
    ".qq.com.cn\tTRUE\t/\tFALSE\t1999999999\tqq\tqq-1",
    ".example.jp\tTRUE\t/\tFALSE\t1999999999\tex\texjp-parent",
    "api.example.jp\tFALSE\t/\tFALSE\t1999999999\tex\texjp-sibling",
    ".vimeo.com\tTRUE\t/\tTRUE\t1999999999\tvuid\tvimeo-1",
    "#HttpOnly_.reddit.com\tTRUE\t/\tTRUE\t1999999999\treddit_session\treddit-sess",
    ".nicovideo.jp\tTRUE\t/\tTRUE\t1999999999\tuser_session\tnico-sess",
))
YOUTUBE_VALUES = {f"yt-{MARK}", "yt-login", "yt-pref"}
# What one read stores without being asked: every FAMILIES site the browser has cookies on.
FAMILY_FILES = ["bilibili.cookies", "niconico.cookies", "reddit.cookies", "vimeo.cookies", "x.cookies",
                "youtube.cookies"]


class Browser:
    def __init__(self):
        self.reads = 0

    def __call__(self, browser):
        self.reads += 1
        return BROWSER


def make_store(tmp_path, **kw) -> CookieStore:
    kw.setdefault("extract", Browser())
    return CookieStore(tmp_path / "data" / "site_cookies", detect=lambda: "chrome",
                       diagnose=lambda b: "error", disabled=lambda: False, **kw)


def values(jar) -> set[str]:
    return {line.split("\t")[6] for line in jar.text.splitlines() if line.count("\t") == 6}


def readable_files(needles: tuple[str, ...], *roots: Path) -> list[str]:
    """Every file under `roots` whose bytes contain one of `needles`."""
    found = []
    for root in roots:
        for path in Path(root).rglob("*"):
            try:
                data = path.read_bytes() if path.is_file() else b""
            except OSError:
                continue
            if any(n.encode() in data for n in needles):
                found.append(str(path))
    return found


def data_roots(tmp_path) -> list[Path]:
    roots = [tmp_path, settings.TMP_DIR]
    if os.environ.get("VIRALMINT_DATA_DIR"):           # an isolated data dir: search all of it
        roots.append(DATA_DIR)
    return [r for r in roots if Path(r).exists()]


# ── Which cookies go with which link ─────────────────────────────────────────

@pytest.mark.parametrize("target, expected", [
    (YT, YOUTUBE_VALUES),                                         # YouTube's, not the Google account's
    ("https://youtu.be/abc", YOUTUBE_VALUES),                     # a short link maps to its family
    ("https://music.youtube.com/watch?v=abc", YOUTUBE_VALUES),
    ("ytsearch15:cats", YOUTUBE_VALUES),                          # a search key names its site
    (X, {"x-token", "x-ct0"}),
    ("https://twitter.com/someone/status/1", {"x-token", "x-ct0"}),
    ("https://b23.tv/abc", {"bili-sess"}),
    ("bilisearch10:cats", {"bili-sess"}),
    ("https://player.vimeo.com/video/1", {"vimeo-1"}),
    ("https://notyoutube.com/v/1", {"look-1"}),                   # lookalikes are their own sites
    ("https://youtube.com.evil.com/v/1", {"look-2"}),
    ("https://www.bbc.co.uk/news/1", {"bbc-1"}),                  # co.uk: not other.co.uk's
    ("https://g1.globo.com.br/v", {"globo-1"}),
    ("https://www3.nhk.or.jp/v", {"nhk-1"}),
    ("https://v.qq.com.cn/x", {"qq-1"}),
    ("https://www.example.jp/v", {"exjp-parent"}),                # unsure of .jp: fewer (no sibling api.)
    ("https://unknown.example.org/v", set()),
])
def test_a_site_gets_its_own_cookies_and_never_another_sites(tmp_path, target, expected):
    jar = make_store(tmp_path).jar_for_attempt(target)
    assert (values(jar) if jar else set()) == expected


def test_httponly_lines_and_leading_dots_survive_and_stay_scoped(tmp_path):
    jar = make_store(tmp_path).jar_for_attempt(YT)
    assert "#HttpOnly_.youtube.com\tTRUE\t/\tTRUE\t1999999999\tLOGIN_INFO\tyt-login" in jar.text.splitlines()
    assert jar.count == 3 and "google-" not in jar.text and "x-token" not in jar.text
    assert "yt-" not in repr(jar) and MARK not in repr(jar)        # a jar's repr names no cookie


def test_owns_matches_whole_labels_only():
    yt = cookie_sites.site_for(YT)
    for domain in (".youtube.com", "youtube.com", "m.youtube.com", "#HttpOnly_.youtube.com", "YOUTUBE.COM."):
        assert yt.owns(domain), domain
    for domain in (".notyoutube.com", "youtube.com.evil.com", ".evil-youtube.com", ".google.com", ".google.co.uk",
                   "#HttpOnly_accounts.google.com", "com", ".com", ""):
        assert not yt.owns(domain), domain
    assert cookie_sites.site_for("http://localhost:8080/x") is None
    assert cookie_sites.site_for("https://abc.github.io/x").domains == ("abc.github.io",)   # a shared host: not all of github.io
    assert cookie_sites.site_for("https://co.uk/").domains == ()                           # a public suffix owns nothing below it


def test_every_family_domain_resolves_to_its_family():
    for family, domains in cookie_sites.FAMILIES.items():
        for d in domains:
            assert cookie_sites.site_for(f"https://www.{d}/x").key == family, d


# ── yt-dlp gets a stream, and a new one every time ───────────────────────────

def test_real_yt_dlp_reads_the_stream_and_writes_the_jar_back_into_memory_only(tmp_path, monkeypatch):
    """The installed yt-dlp, no network: `cookiefile` as a text stream is loaded
    (load_cookies → YoutubeDLCookieJar.load) and saved back into the same
    stream on close (YoutubeDL.close → save_cookies), never to a file."""
    monkeypatch.chdir(tmp_path)
    jar = make_store(tmp_path).jar_for_attempt(YT)
    o = opts.with_jar({"quiet": True, "no_warnings": True}, jar)
    stream = o["cookiefile"]
    with yt_dlp.YoutubeDL(o) as ydl:
        names = sorted(c.name for c in ydl.cookiejar)
        header = ydl.cookiejar.get_cookie_header("https://www.youtube.com/watch?v=abc")
    assert names == ["LOGIN_INFO", "PREF", "SAPISID"]
    assert "LOGIN_INFO=yt-login" in header and "SAPISID=" in header
    assert MARK in stream.getvalue() and stream.tell() > 0                   # written back: a used stream is spent
    assert opts.with_jar({}, jar)["cookiefile"].tell() == 0                  # the next call gets a new one
    assert readable_files((MARK,), tmp_path) == []


# ── Nothing readable on disk ─────────────────────────────────────────────────

def install(monkeypatch, ytdlp, tmp_path):  # noqa: F811
    """The scripted yt-dlp's store, swapped for one whose browser holds BROWSER."""
    browser = Browser()
    store = make_store(tmp_path, extract=browser)
    monkeypatch.setattr(cookies_mod, "_store", store)
    ytdlp.store = store
    ytdlp.browser = browser
    return store


def video(tmp_path, url=YT, stem="vid1", **kw):
    out = tmp_path / "out"
    out.mkdir(exist_ok=True)
    return engine.Request(url=url, output_dir=out, stem=stem, extract_audio=False, **kw)


def assert_nothing_readable(tmp_path, store, caplog):
    assert readable_files((MARK, "SAPISID", "LOGIN_INFO"), tmp_path) == []
    assert readable_files((MARK,), *data_roots(tmp_path)) == []     # shared folders: the marker is unique to this file
    assert MARK not in caplog.text and "SAPISID" not in caplog.text and "LOGIN_INFO" not in caplog.text
    stored = list(store.folder.iterdir())
    assert stored and all(p.suffix == ".cookies" for p in stored)
    if os.name != "nt":
        assert all((p.stat().st_mode & 0o777) == 0o600 for p in stored)
    assert MARK in store.jar_for_attempt(YT).text                  # it was kept: encrypted


@pytest.mark.asyncio
async def test_nothing_readable_on_disk_after_extract_refresh_end_failure_and_cancel(ytdlp, tmp_path, monkeypatch, caplog):  # noqa: F811
    caplog.set_level("DEBUG")
    store = install(monkeypatch, ytdlp, tmp_path)

    store.jar_for_attempt(YT)                                              # an extraction
    assert_nothing_readable(tmp_path, store, caplog)

    await engine.run(video(tmp_path))                                      # a download that ends well
    assert_nothing_readable(tmp_path, store, caplog)

    ytdlp.calls.clear()
    ytdlp.script = [BOT, "ok"]                                             # a sign-in wall: one refresh
    await engine.run(video(tmp_path, stem="vid2"))
    assert ytdlp.browser.reads == 1                                        # the read is seconds old: reused
    assert_nothing_readable(tmp_path, store, caplog)

    ytdlp.calls.clear()
    ytdlp.script = [E403]                                                  # a failure
    with pytest.raises(ExtractorMissingError):
        await engine.run(video(tmp_path, stem="vid3"))
    assert_nothing_readable(tmp_path, store, caplog)

    ytdlp.calls.clear()
    ytdlp.script = [BOT]                                                   # a cancel
    ytdlp.cancel_after_attempt = 1
    with pytest.raises(DownloadError):
        await engine.run(video(tmp_path, stem="vid4", job_id="job-1"))
    assert_nothing_readable(tmp_path, store, caplog)


def test_a_corrupt_or_undecryptable_stored_file_counts_as_none(tmp_path):
    from cryptography.fernet import Fernet
    browser = Browser()
    store = make_store(tmp_path, extract=browser)
    path = store._file(cookie_sites.site_for(YT))
    path.parent.mkdir(parents=True)
    for bad in ("not a token at all", Fernet(Fernet.generate_key()).encrypt(BROWSER.encode()).decode(), ""):
        path.write_text(bad)
        # The state is the file's age (status runs on the event loop and never decrypts);
        # what the file holds counts as nothing when an attempt asks for it.
        assert store._stored(cookie_sites.site_for(YT)) == (None, None)
    jar = store.jar_for_attempt(YT)                                        # read again, file replaced
    assert values(jar) == YOUTUBE_VALUES and browser.reads == 1
    assert store.status(YT).state is CookieState.JAR_FRESH


# ── Two sites ────────────────────────────────────────────────────────────────

def test_one_read_stores_the_families_the_person_has_cookies_on_and_other_sites_only_when_asked(tmp_path):
    clock = [1_800_000_000.0]
    browser = Browser()
    store = make_store(tmp_path, extract=browser, clock=lambda: clock[0])
    assert values(store.jar_for_attempt(YT)) == YOUTUBE_VALUES
    clock[0] += 60
    assert values(store.jar_for_attempt(X)) == {"x-token", "x-ct0"}
    assert browser.reads == 1                                             # one browser read (a Keychain prompt on a Mac), not two
    assert sorted(p.name for p in store.folder.iterdir()) == FAMILY_FILES  # no bbc, no lookalike, no co.uk
    assert values(store.jar_for_attempt("https://www.bbc.co.uk/news/1")) == {"bbc-1"}   # the read in memory serves
    assert browser.reads == 1 and (store.folder / "bbc.co.uk.cookies").exists()
    # NHK, ten minutes later: nothing stored, and its cookies are there without a second prompt.
    clock[0] += 600
    nhk = "https://www3.nhk.or.jp/v"
    assert not store.will_prompt(nhk) and values(store.jar_for_attempt(nhk)) == {"nhk-1"} and browser.reads == 1
    clock[0] += cookies_mod.READ_KEEP_S                                    # the read in memory is gone
    assert store._recent_read() is None
    globo = "https://g1.globo.com.br/v"
    assert store.will_prompt(globo)                                        # a new site: one read, up front
    store.jar_for_attempt(globo)
    assert browser.reads == 2
    assert store.status(YT).jar_age_s == 0 and store.status("https://www.bbc.co.uk/").jar_age_s == 0


@pytest.mark.asyncio
async def test_a_site_that_answers_403_to_signed_out_visitors_gets_its_cookies_after_another_sites_read(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    # The ladder refreshes cookies for a sign-in wall, not for a 403 met without any: they must be there up front.
    clock = [1_800_000_000.0]
    browser = Browser()
    monkeypatch.setattr(cookies_mod, "_store", make_store(tmp_path, extract=browser, clock=lambda: clock[0]))
    await engine.run(video(tmp_path, url=YT, stem="yt"))
    clock[0] += 600
    nhk = "https://www3.nhk.or.jp/v"
    await engine.probe(nhk, max_duration_s=7200)
    await engine.run(video(tmp_path, url=nhk, stem="nhk"))
    assert "nhk-1" in sent(ytdlp.probe_calls[-1]) and "nhk-1" in sent(ytdlp.calls[-1])
    assert MARK not in sent(ytdlp.calls[-1]) and browser.reads == 1


def test_the_read_in_memory_is_dropped_in_time_even_with_nothing_asking(tmp_path, monkeypatch):
    monkeypatch.setattr(cookies_mod, "READ_KEEP_S", 0.2)
    store = make_store(tmp_path)
    store.jar_for_attempt(YT)
    assert store._read is not None
    deadline = time.time() + 5
    while store._read is not None and time.time() < deadline:
        time.sleep(0.05)
    assert store._read is None


@pytest.mark.asyncio
async def test_two_parallel_downloads_from_two_sites_each_carry_their_own_cookies(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    install(monkeypatch, ytdlp, tmp_path)
    await asyncio.gather(engine.run(video(tmp_path, url=YT, stem="yt1")),
                         engine.run(video(tmp_path, url=X, stem="x1")))
    by_stem = {c["outtmpl"].rsplit("/", 1)[-1].rsplit("\\", 1)[-1].split(".")[0]: c for c in ytdlp.calls}
    yt_sent, x_sent = by_stem["yt1"]["cookiefile"].getvalue(), by_stem["x1"]["cookiefile"].getvalue()
    assert MARK in yt_sent and "google-sid" not in yt_sent and "x-token" not in yt_sent
    assert "x-token" in x_sent and "x-ct0" in x_sent and MARK not in x_sent and "google-sid" not in x_sent
    assert by_stem["yt1"]["cookiefile"] is not by_stem["x1"]["cookiefile"]
    assert ytdlp.browser.reads == 1                                         # one read served both


@pytest.mark.asyncio
async def test_the_ladder_drops_and_refreshes_in_the_same_order_with_a_new_stream_each_attempt(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    install(monkeypatch, ytdlp, tmp_path)
    ytdlp.script = [E403]
    with pytest.raises(ExtractorMissingError):
        await engine.run(video(tmp_path))
    # refresh, drop, wait, then the formats: the same rungs as before (test_download_engine).
    assert ["cookiefile" in c for c in ytdlp.calls] == [True, True, False, False, False, False]
    assert ytdlp.browser.reads == 1 and ytdlp.waits == [8.0]               # the refresh reused the read seconds old
    first, second = ytdlp.calls[0]["cookiefile"], ytdlp.calls[1]["cookiefile"]
    assert first is not second
    for stream in (first, second):
        assert stream.getvalue().startswith("# Netscape HTTP Cookie File") and "x-token" not in stream.getvalue()


# ── Scout ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_scout_search_carries_only_the_searched_sites_cookies(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    from backend.agents.scout import ScoutAgent
    install(monkeypatch, ytdlp, tmp_path)
    monkeypatch.setattr("backend.core.ws_manager.ws_manager.send_constraint_warning", AsyncMock())

    await ScoutAgent()._scout_via_ytdlp_search("niconico", "cats")     # native: full, then flat (no entries)
    nico = list(ytdlp.probe_calls)
    assert len(nico) == 2 and nico[0]["cookiefile"] is not nico[1]["cookiefile"]
    for call in nico:
        assert call["cookiefile"].getvalue().count("\t") == 6 and "nico-sess" in call["cookiefile"].getvalue()

    ytdlp.probe_calls.clear()
    await ScoutAgent()._scout_via_ytdlp_search("instagram", "cats")    # no native search: YouTube's
    sent = ytdlp.probe_calls[0]["cookiefile"].getvalue()
    assert MARK in sent and "nico-sess" not in sent and "x-token" not in sent
    assert ytdlp.browser.reads == 1


# ── The old plain file, forget ───────────────────────────────────────────────

def test_the_old_plain_file_and_its_siblings_are_removed_and_nothing_else(tmp_path):
    for name in ("browser_cookies.txt", "browser_cookies.txt.new", "browser_cookies.txt.tmp",
                 "browser_cookies.txt.new.tmp", "keep.png"):
        (tmp_path / name).write_text(f"# {MARK}")
    assert remove_legacy_jar(tmp_path) == 4
    assert sorted(p.name for p in tmp_path.iterdir()) == ["keep.png"]
    assert remove_legacy_jar(tmp_path) == 0 and remove_legacy_jar(tmp_path / "missing") == 0


def test_the_even_older_name_is_removed_too(tmp_path):
    """Before `browser_cookies.txt`, the same whole-browser jar was `yt_cookies.txt`."""
    for name in ("yt_cookies.txt", "yt_cookies.txt.tmp", "keep.png"):
        (tmp_path / name).write_text(f"# {MARK}")
    assert remove_legacy_jar(tmp_path) == 2
    assert sorted(p.name for p in tmp_path.iterdir()) == ["keep.png"]


async def _anoop(*a, **kw):
    return None


@pytest.fixture
def quiet_lifespan(monkeypatch):
    """The real `main.lifespan` with every outward or slow step stubbed (messaging,
    the yt-dlp version check, background sweeps, the MCP sub-app) and the
    process-wide thread pools left alone, so later tests keep theirs."""
    from backend import main
    from backend.core import executors
    from backend.messaging.manager import messaging
    monkeypatch.setattr(main, "_mcp_asgi_app", None)
    monkeypatch.setattr("backend.core.task_runner.spawn_background", lambda coro: coro.close())
    monkeypatch.setattr("backend.download.health.check_ytdlp_version", lambda: None)
    monkeypatch.setattr("backend.services.sfx_service.ensure_sfx_dir", lambda: None)
    monkeypatch.setattr("backend.mcp.client.close_self_client", _anoop)
    monkeypatch.setattr(messaging, "set_planner_callback", lambda cb: None)
    monkeypatch.setattr(messaging, "start_all", _anoop)
    monkeypatch.setattr(messaging, "stop_all", _anoop)
    monkeypatch.setattr(executors, "_default_executor", None)      # a private default pool for this loop
    monkeypatch.setattr(executors, "shutdown_pools", lambda: None)  # the named pools serve the rest of the run
    return (main,)


def test_startup_moves_the_old_file_into_encrypted_storage_then_deletes_every_old_plain_file(
        quiet_lifespan, tmp_path, monkeypatch, caplog):
    """The startup function itself (`main.lifespan`, its outward steps stubbed):
    the old plain jar's FAMILIES sites go in encrypted, as old as the file was,
    and every old plain file goes. An update must not cost the cookies a Windows
    Chrome user (locked database) or a blocked macOS app still had."""
    from fastapi import FastAPI
    main = quiet_lifespan[0]
    caplog.set_level("DEBUG")
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    old = tmp / "browser_cookies.txt"
    old.write_text(BROWSER)
    at = time.time() - 3600
    os.utime(old, (at, at))
    for name in ("browser_cookies.txt.new", "yt_cookies.txt", "yt_cookies.txt.tmp"):
        (tmp / name).write_text(f"# {MARK}")
    monkeypatch.setattr(type(settings), "TMP_DIR", property(lambda self: tmp))   # never the real data folder
    store = make_store(tmp_path)
    monkeypatch.setattr(cookies_mod, "_store", store)

    async def start_and_stop():
        async with main.lifespan(FastAPI()):
            pass
    asyncio.run(start_and_stop())

    assert not [p.name for p in tmp.iterdir() if p.name.startswith(("browser_cookies", "yt_cookies"))]
    assert sorted(p.name for p in store.folder.iterdir()) == FAMILY_FILES     # FAMILIES only: no bbc, no lookalikes
    assert values(store._stored(cookie_sites.site_for(YT))[1]) == YOUTUBE_VALUES
    st = store.status(YT)
    assert st.state is CookieState.JAR_STALE and 3590 <= st.jar_age_s <= 3700   # as old as the old file
    assert readable_files((MARK,), tmp_path) == [] and MARK not in caplog.text and "SAPISID" not in caplog.text


def test_the_old_file_is_deleted_also_when_moving_it_fails_and_nothing_of_it_is_logged(tmp_path, monkeypatch, caplog):
    caplog.set_level("DEBUG")
    (tmp_path / "browser_cookies.txt").write_text(BROWSER)
    store = make_store(tmp_path)

    def broken(text, at):
        raise RuntimeError(f"cannot store {text[:300]}")       # an error that quotes the file
    monkeypatch.setattr(store, "adopt", broken)
    assert cookies_mod.migrate_legacy_jar(tmp_path, store) == 0
    assert not (tmp_path / "browser_cookies.txt").exists()
    assert MARK not in caplog.text and "SAPISID" not in caplog.text
    assert cookies_mod.migrate_legacy_jar(tmp_path / "missing", store) == 0     # nothing there: quiet


def test_the_even_older_name_is_moved_in_when_it_is_the_only_one(tmp_path, caplog):
    """An install that never had `browser_cookies.txt` still has its jar under
    the older `yt_cookies.txt` name: its sites go in encrypted too, then it goes."""
    caplog.set_level("DEBUG")
    old = tmp_path / "yt_cookies.txt"
    old.write_text(BROWSER)
    store = make_store(tmp_path)
    assert cookies_mod.migrate_legacy_jar(tmp_path, store) == len(FAMILY_FILES)
    assert not old.exists()
    assert values(store._stored(cookie_sites.site_for(YT))[1]) == YOUTUBE_VALUES
    assert readable_files((MARK,), tmp_path) == [] and MARK not in caplog.text


def test_moving_the_old_file_never_replaces_a_site_already_stored(tmp_path):
    store = make_store(tmp_path)
    store.jar_for_attempt(YT)                                  # a newer read
    before = store._file(cookie_sites.site_for(YT)).read_bytes()
    (tmp_path / "browser_cookies.txt").write_text(BROWSER.replace("yt-login", "old-login"))
    cookies_mod.migrate_legacy_jar(tmp_path, store)
    assert store._file(cookie_sites.site_for(YT)).read_bytes() == before


def test_forget_never_waits_for_a_keychain_prompt_and_a_read_or_download_from_before_stores_nothing(tmp_path):
    import threading
    prompt_open, answer = threading.Event(), threading.Event()

    def slow_browser(browser):
        prompt_open.set()
        answer.wait(10)                                        # the person hasn't answered the prompt yet
        return BROWSER
    store = make_store(tmp_path, extract=slow_browser)
    download_started = store.generation
    reader = threading.Thread(target=lambda: store.jar_for_attempt(YT))
    reader.start()
    assert prompt_open.wait(5)
    started = time.monotonic()
    store.forget()                                             # while the read waits on its prompt
    assert time.monotonic() - started < 1
    answer.set()
    reader.join(5)
    assert not store.folder.exists() or list(store.folder.iterdir()) == []   # the read stored nothing
    assert store._read is None
    assert store.refresh(YT, generation=download_started) is None             # the download's refresh neither
    assert not store.folder.exists() or list(store.folder.iterdir()) == []


# ── A link that leads to another site ────────────────────────────────────────

REDDIT = "https://www.reddit.com/r/videos/comments/abc/a_title/"


def sent(call) -> str:
    return call["cookiefile"].getvalue() if "cookiefile" in call else ""


def bot_from(extractor: str):
    """A sign-in wall as yt-dlp raises it: a DownloadError carrying the extractor's error."""
    cause = yt_dlp.utils.ExtractorError("Sign in to confirm you're not a bot.", expected=True, ie=extractor)
    return yt_dlp.utils.DownloadError(BOT, exc_info=(type(cause), cause, None))


@pytest.mark.asyncio
async def test_a_reddit_post_that_links_youtube_carries_youtubes_cookies(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    from backend.download import fetch
    install(monkeypatch, ytdlp, tmp_path)
    ytdlp.info = {**ytdlp.info, "webpage_url": YT}             # reddit.py's url_transparent to the outside link
    await fetch._once(video(tmp_path, url=REDDIT))
    attempt = sent(ytdlp.calls[0])
    assert MARK in attempt and "reddit-sess" in attempt and "google-sid" not in attempt
    assert "x-token" not in attempt and "bbc-1" not in attempt


@pytest.mark.asyncio
async def test_a_short_link_to_youtube_carries_youtubes_cookies_in_the_probe_and_the_attempt(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    from backend.download import fetch
    install(monkeypatch, ytdlp, tmp_path)
    asked = []
    monkeypatch.setattr(engine, "short_link_target", lambda url, timeout: asked.append(url) or YT)
    ytdlp.info = {**ytdlp.info, "webpage_url": YT}
    await fetch._once(video(tmp_path, url="https://bit.ly/3abcde"))
    assert asked == ["https://bit.ly/3abcde"]
    assert MARK in sent(ytdlp.probe_calls[0]) and MARK in sent(ytdlp.calls[0])
    assert "x-token" not in sent(ytdlp.calls[0])

    asked.clear()
    await fetch._once(video(tmp_path, url=YT, stem="vid2"))     # not a short link: nothing resolved
    assert asked == []


@pytest.mark.asyncio
async def test_an_unresolvable_short_link_goes_on_as_it_is(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    install(monkeypatch, ytdlp, tmp_path)

    def broken(url, timeout):
        raise OSError("no network")
    monkeypatch.setattr(engine, "short_link_target", broken)
    probed = await engine.probe("https://t.co/abc", max_duration_s=600)
    assert probed.info is not None and "x-token" in sent(ytdlp.probe_calls[0])     # t.co is X's: X's own


@pytest.mark.asyncio
async def test_a_probe_that_meets_the_other_sites_sign_in_wall_carries_that_sites_cookies_and_its_refresh(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    from backend.download import fetch
    install(monkeypatch, ytdlp, tmp_path)
    ytdlp.probe_script = [bot_from("youtube")]                # the YouTube extractor, reached from a Reddit post
    ytdlp.script = [bot_from("youtube"), "ok"]
    await fetch._once(video(tmp_path, url=REDDIT))
    assert "reddit-sess" in sent(ytdlp.probe_calls[0]) and MARK not in sent(ytdlp.probe_calls[0])
    first, second = ytdlp.calls                                # the attempt, then the one after the refresh
    assert MARK in sent(first) and "reddit-sess" in sent(first)
    assert MARK in sent(second) and "reddit-sess" in sent(second)


@pytest.mark.asyncio
async def test_an_attempt_that_fails_in_another_sites_extractor_refreshes_that_sites_cookies_too(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    install(monkeypatch, ytdlp, tmp_path)
    ytdlp.script = [bot_from("youtube"), "ok"]
    await engine.run(video(tmp_path, url=REDDIT))
    first, second = ytdlp.calls
    assert MARK not in sent(first) and MARK in sent(second) and "reddit-sess" in sent(second)


def test_extractor_names_map_to_their_family_and_nothing_else():
    from backend.download.classify import extractor_of
    assert cookie_sites.site_of_extractor("youtube:tab") == "youtube.com"
    assert cookie_sites.site_of_extractor("twitter") == "x.com"
    assert cookie_sites.site_of_extractor("Bilibili category extractor") == "bilibili.com"
    assert cookie_sites.site_of_extractor("biliIntl:series") == "bilibili.tv"
    for name, host in (("BiliBiliBangumi", "bilibili.com"), ("BiliLive", "bilibili.com"), ("WeiboVideo", "weibo.com"),
                       ("WeverseMedia", "naver.com"), ("InstagramIOS", "facebook.com"), ("YoutubeYtBe", "youtube.com"),
                       ("Odnoklassniki", "vk.com"), ("Sina", "weibo.com")):
        assert cookie_sites.site_of_extractor(name) == host, name
    for nothing in ("generic", "", None, "SomeSite", "vkplay", "vkplay:live", "NiconicoChannelPlus"):
        assert cookie_sites.site_of_extractor(nothing) is None
    assert extractor_of(bot_from("Reddit")) == "Reddit" and extractor_of(RuntimeError("x")) is None


def test_two_jars_combine_into_one_stream_once_each():
    a = cookies_mod.SiteJar("a", "# Netscape HTTP Cookie File\n\n.a.com\tTRUE\t/\tTRUE\t0\tn\tv\n", 1)
    b = cookies_mod.SiteJar("b", "# Netscape HTTP Cookie File\n\n.b.com\tTRUE\t/\tTRUE\t0\tn\tv\n"
                                 ".a.com\tTRUE\t/\tTRUE\t0\tn\tv\n", 2)
    both = cookies_mod.combine([a, None, b])
    assert (both.site, both.count) == ("a+b", 2) and both.text.startswith("# Netscape HTTP Cookie File")
    assert cookies_mod.combine([a, None]) is a and cookies_mod.combine([None]) is None


@pytest.mark.parametrize("location, expected", [
    ("https://www.youtube.com/watch?v=abc", "https://www.youtube.com/watch?v=abc"),
    ("/watch?v=abc", "https://bit.ly/watch?v=abc"),       # relative: the same host
    ("http://127.0.0.1/admin", None),
    ("http://169.254.169.254/latest", None),
    ("http://10.0.0.5/x", None),
    ("http://[::1]/x", None),
    ("file:///etc/passwd", None),                         # not http(s)
    ("javascript:alert(1)", None),
    (None, None),                                         # no redirect
])
def test_a_short_link_resolves_one_hop_to_a_web_page_only(monkeypatch, location, expected):
    from backend.download import util
    monkeypatch.setattr(util, "_location", lambda url, timeout: location)
    assert util.short_link_target("https://bit.ly/3abcde", 5) == expected


def test_a_short_link_whose_request_fails_is_left_as_it_is(monkeypatch):
    from backend.download import util

    def down(url, timeout):
        raise TimeoutError
    monkeypatch.setattr(util, "_location", down)
    assert util.short_link_target("https://bit.ly/3abcde", 5) is None


def test_the_redirect_is_read_with_one_head_request_and_never_followed():
    import http.server
    import threading
    from backend.download import util
    seen = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self):
            seen.append((self.path, self.headers.get("Cookie")))
            self.send_response({"/301": 301, "/405": 405}.get(self.path, 200))
            if self.path == "/301":
                self.send_header("Location", f"http://127.0.0.1:{self.server.server_port}/target")
            self.end_headers()

        def log_message(self, *args):
            pass
    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = f"http://127.0.0.1:{server.server_port}"
        assert util._location(base + "/301", 5) == base + "/target"
        assert util._location(base + "/200", 5) is None and util._location(base + "/405", 5) is None
    finally:
        server.shutdown()
        server.server_close()
    assert seen == [("/301", None), ("/200", None), ("/405", None)]


def test_short_links_are_known_and_family_share_links_are_not():
    for link in ("https://t.co/abc", "https://bit.ly/x", "https://pin.it/x", "http://xhslink.com/a/b"):
        assert cookie_sites.is_short_link(link), link
    for link in (YT, "https://youtu.be/abc", "https://b23.tv/abc", "https://notbit.ly/x", ""):
        assert not cookie_sites.is_short_link(link), link


# ── Keychain prompts: a person who keeps downloading is asked once ───────────

@pytest.mark.asyncio
async def test_a_download_every_10_minutes_for_3_hours_reads_the_browser_once(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    clock = [1_800_000_000.0]
    browser = Browser()
    store = make_store(tmp_path, extract=browser, clock=lambda: clock[0])
    monkeypatch.setattr(cookies_mod, "_store", store)
    for n in range(18):
        probed = await engine.probe(YT, max_duration_s=7200)
        await engine.run(video(tmp_path, stem=f"v{n}"), landed=probed.landed)
        clock[0] += 600
    assert browser.reads == 1


def test_a_success_renews_only_what_is_stored(tmp_path):
    clock = [1_800_000_000.0]
    store = make_store(tmp_path, clock=lambda: clock[0])
    store.jar_for_attempt(YT)
    clock[0] += 1700
    store.renew(YT)
    assert store.status(YT).jar_age_s == 0
    store.renew("https://never-stored.example/x")              # nothing stored: nothing created
    assert not (store.folder / "never-stored.example.cookies").exists()


def test_only_a_call_that_carried_the_cookies_keeps_them_fresh(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    # A probe that went without cookies (or the caption fetch's retry without them)
    # proves nothing about the stored ones: they keep their age.
    from backend.download import info as dl_info
    clock = [1_800_000_000.0]
    store = make_store(tmp_path, clock=lambda: clock[0])
    monkeypatch.setattr(cookies_mod, "_store", store)
    store.jar_for_attempt(YT)
    clock[0] += 1700
    engine._probe_once(YT, with_cookies=False, generic=False)
    dl_info._extract(YT, opts.with_jar({}, None))
    assert store.status(YT).jar_age_s == 1700
    engine._probe_once(YT, with_cookies=True, generic=False)
    assert store.status(YT).jar_age_s == 0


@pytest.mark.asyncio
async def test_a_download_that_only_worked_without_cookies_does_not_keep_them_fresh(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    clock = [1_800_000_000.0]
    store = install(monkeypatch, ytdlp, tmp_path)
    store._clock = lambda: clock[0]
    store.jar_for_attempt(YT)
    clock[0] += 1700
    ytdlp.script = ["ERROR: [youtube] abc: No video formats found!", "ok"]   # works only once the cookies are dropped
    await engine.run(video(tmp_path))
    assert any("cookiefile" in c for c in ytdlp.calls) and "cookiefile" not in ytdlp.calls[-1]
    assert store.status(YT).jar_age_s == 1700


@pytest.mark.asyncio
@pytest.mark.parametrize("url", [YT, "https://www.dailymotion.com/video/x8abc"])   # cookies stored; none in the browser
async def test_steady_downloads_read_the_browser_once(ytdlp, tmp_path, monkeypatch, url):  # noqa: F811
    clock = [1_800_000_000.0]
    store = install(monkeypatch, ytdlp, tmp_path)
    store._clock = lambda: clock[0]
    for n in range(18):                                     # three hours, one download every 10 minutes
        await engine.run(video(tmp_path, url=url, stem=f"v{n}"))
        clock[0] += 600
    assert ytdlp.browser.reads == 1


@pytest.mark.asyncio
async def test_a_scout_search_that_worked_keeps_the_cookies_fresh(ytdlp, tmp_path, monkeypatch):  # noqa: F811
    from backend.agents.scout import ScoutAgent
    clock = [1_800_000_000.0]
    store = install(monkeypatch, ytdlp, tmp_path)
    store._clock = lambda: clock[0]
    monkeypatch.setattr("backend.core.ws_manager.ws_manager.send_constraint_warning", AsyncMock())
    store.jar_for_attempt(YT)
    clock[0] += 1700
    await ScoutAgent()._scout_via_ytdlp_search("instagram", "cats")     # YouTube's search, with its cookies
    assert "cookiefile" in ytdlp.probe_calls[0]
    assert store.status(YT).jar_age_s == 0


def test_an_old_plain_cookie_file_that_cannot_be_deleted_is_logged(tmp_path, monkeypatch, caplog):
    legacy = tmp_path / "browser_cookies.txt"
    legacy.write_text("# Netscape HTTP Cookie File\n")
    real_unlink = Path.unlink

    def refuse(self, *a, **k):
        if self.name == "browser_cookies.txt":
            raise PermissionError("in use")
        return real_unlink(self, *a, **k)
    monkeypatch.setattr(Path, "unlink", refuse)
    caplog.set_level("WARNING")
    remove_legacy_jar(tmp_path)
    assert legacy.exists() and "browser_cookies.txt" in caplog.text


# ── The smaller fixes ────────────────────────────────────────────────────────

def test_international_names_are_punycode_and_never_share_a_file(tmp_path):
    a, b = cookie_sites.site_for("https://www.例え.jp/v"), cookie_sites.site_for("https://www.ほげ.jp/v")
    assert a.key != b.key and a.key.isascii() and b.key.isascii()
    assert a.owns(".www.xn--r8jz45g.jp") and not b.owns(".www.xn--r8jz45g.jp")
    store = make_store(tmp_path)
    assert store._file(a) != store._file(b)
    assert cookie_sites.site_for("https://" + "ü" * 80 + ".com/") is None     # not encodable: no site
    assert cookie_sites.site_for("https://faß.de/v") is None                  # the codec makes it fass.de: another site


def test_an_old_reads_timer_never_drops_a_newer_read(tmp_path):
    clock = [1_800_000_000.0]
    store = make_store(tmp_path, clock=lambda: clock[0])
    store.jar_for_attempt(YT)
    first = store._read
    clock[0] += EXTRACT_COOLDOWN_S + 1
    store.refresh(YT)                                          # a new read
    second = store._read
    assert second is not None and second is not first
    store._drop_read(first)                                    # the first read's timer fires late
    assert store._read is second


def test_a_failed_write_still_serves_the_read_it_made(tmp_path, monkeypatch, caplog):
    from backend.core import crypto

    def no_key(text):
        raise RuntimeError("ENCRYPTION_KEY is not set")
    monkeypatch.setattr(crypto, "encrypt", no_key)
    store = make_store(tmp_path)
    assert values(store.jar_for_attempt(YT)) == YOUTUBE_VALUES
    assert not any(p.suffix == ".cookies" for p in store.folder.iterdir())
    assert MARK not in caplog.text


def test_status_and_will_prompt_never_decrypt(tmp_path, monkeypatch):
    from backend.core import crypto
    store = make_store(tmp_path)
    store.jar_for_attempt(YT)

    def forbidden(token):
        raise AssertionError("decrypted on the event loop")
    monkeypatch.setattr(crypto, "decrypt_safe", forbidden)
    assert store.status(YT).state is CookieState.JAR_FRESH and not store.will_prompt(YT)
    assert store.status().state is CookieState.JAR_FRESH


def test_a_stored_site_nobody_asked_for_in_30_days_is_dropped_at_the_next_read(tmp_path):
    clock = [1_800_000_000.0]
    store = make_store(tmp_path, clock=lambda: clock[0])
    store.jar_for_attempt("https://www.bbc.co.uk/news/1")
    store.jar_for_attempt("https://g1.globo.com.br/v")
    bbc, globo = store.folder / "bbc.co.uk.cookies", store.folder / "globo.com.br.cookies"
    assert bbc.exists() and globo.exists()
    clock[0] += 29 * 24 * 3600
    store.jar_for_attempt("https://g1.globo.com.br/v")         # asked again (a read): used
    clock[0] += 2 * 24 * 3600
    store.jar_for_attempt("https://www3.nhk.or.jp/v")          # a read 31 days after bbc's last ask
    assert not bbc.exists() and globo.exists()
    assert (store.folder / "youtube.cookies").exists()         # a family with cookies: every read stores it


def test_a_rename_blocked_for_a_moment_on_windows_is_retried_briefly(tmp_path, monkeypatch):
    from backend.download import cookie_jar
    real, fails = Path.replace, []

    def flaky(self, target):
        if len(fails) < 2:
            fails.append(1)
            raise PermissionError("in use")
        return real(self, target)
    monkeypatch.setattr(Path, "replace", flaky)
    cookie_jar.atomic_write(tmp_path / "x.cookies", "new")
    assert (tmp_path / "x.cookies").read_text() == "new" and len(fails) == 2

    def always(self, target):
        raise PermissionError("in use")
    monkeypatch.setattr(Path, "replace", always)
    started = time.monotonic()
    with pytest.raises(PermissionError):
        cookie_jar.atomic_write(tmp_path / "x.cookies", "newer")
    assert time.monotonic() - started < 2 and (tmp_path / "x.cookies").read_text() == "new"
    assert not (tmp_path / "x.cookies.tmp").exists()


def test_will_prompt_never_waits_for_a_save(tmp_path):
    import threading
    store = make_store(tmp_path)
    store.jar_for_attempt(YT)
    answers = []
    with store._state:                                         # a save is writing its files
        asking = threading.Thread(target=lambda: answers.append(store.will_prompt("https://www.bbc.co.uk/")))
        asking.start()
        asking.join(2)
        assert answers == [False]


def test_forget_retries_a_file_that_is_open_elsewhere(tmp_path, monkeypatch):
    store = make_store(tmp_path)
    store.jar_for_attempt(YT)
    real, fails = Path.unlink, []

    def flaky(self, missing_ok=False):
        if len(fails) < 2:
            fails.append(1)
            raise PermissionError("in use")
        return real(self, missing_ok=missing_ok)
    monkeypatch.setattr(Path, "unlink", flaky)
    store.forget()
    assert list(store.folder.iterdir()) == [] and len(fails) == 2
