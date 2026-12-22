# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""CookieStore: every state, every cooldown, with a fake clock and a fake
browser. No real browser, no Keychain, no sleeping, no patched globals.

The store answers per site: the states below are YouTube's (`YT`);
tests/test_download_cookies_per_site.py proves what stays apart."""
import os
import threading

import pytest

from backend.download import cookie_jar
from backend.download.cookies import (
    EXTRACT_COOLDOWN_S, JAR_MAX_AGE_S, NO_BROWSER_TTL_S, REFRESH_COOLDOWN_S, REFRESH_REUSE_S, UNREADABLE_TTL_S,
    CookieState, CookieStore,
)
from tests.download_fakes import seed_site

T0 = 1_800_000_000.0
YT = "https://www.youtube.com/watch?v=abc"
CHROME_EPOCH_EXPIRY = "13453825375953964"      # microseconds since 1601: a real cookie, wrong unit


def jar_text(n: int, expiry: str = "1999999999") -> str:
    """A browser with `n` YouTube cookies and as many on another site."""
    lines = ["# Netscape HTTP Cookie File", ""]
    lines += [f".youtube.com\tTRUE\t/\tTRUE\t{expiry}\tname{i}\tvalue{i}" for i in range(n)]
    lines += [f".example{i}.com\tTRUE\t/\tTRUE\t{expiry}\tother{i}\tvalue{i}" for i in range(n)]
    return "\n".join(lines) + "\n"


class Clock:
    def __init__(self):
        self.now = T0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class Browser:
    """Stands in for the real cookie read."""
    def __init__(self, n=25, error=None):
        self.n, self.error, self.calls = n, error, 0

    def __call__(self, browser):
        self.calls += 1
        if self.error:
            raise self.error
        return jar_text(self.n)


COOKIE_DB_ERROR = Exception('could not find chrome cookies database in "/Users/x/Library/Application Support/Google/Chrome"')


def make(tmp_path, *, browser=None, detect="chrome", diagnose="no_access", disabled=False):
    clock = Clock()
    browser = browser or Browser()
    flags = {"disabled": disabled, "detect": detect}
    s = CookieStore(
        tmp_path / "site_cookies", clock=clock, extract=browser,
        detect=lambda: flags["detect"], diagnose=lambda b: diagnose,
        disabled=lambda: flags["disabled"],
    )
    return s, clock, browser, flags


def put_jar(s, clock, n=25, age=0.0, expiry="1999999999"):
    """YouTube's cookies stored by an earlier read, `age` seconds ago."""
    return seed_site(s, YT, cookie_jar.sanitize_text(jar_text(n, expiry))[0], clock.now - age)


def yt_count(s) -> int:
    jar = s.jar_for_attempt(YT)
    return jar.count if jar else 0


# ── The state table ──────────────────────────────────────────────────────────

def test_no_jar_extracts_once_and_then_is_fresh(tmp_path):
    s, clock, browser, _ = make(tmp_path)
    assert s.status(YT).state is CookieState.NO_JAR and s.will_prompt(YT)
    assert yt_count(s) == 25                          # YouTube's 25, not the other site's
    assert browser.calls == 1
    st = s.status(YT)
    assert (st.state, st.browser) == (CookieState.JAR_FRESH, "chrome")
    assert not s.will_prompt(YT)
    assert yt_count(s) == 25 and browser.calls == 1                      # fresh: no second read


def test_fresh_jar_from_an_earlier_run_is_used_without_reading_the_browser(tmp_path):
    s, clock, browser, _ = make(tmp_path)
    put_jar(s, clock, age=600)
    assert s.status(YT).state is CookieState.JAR_FRESH
    assert yt_count(s) == 25 and browser.calls == 0


def test_stale_jar_is_re_extracted(tmp_path):
    s, clock, browser, _ = make(tmp_path)
    put_jar(s, clock, age=JAR_MAX_AGE_S + 1)
    assert s.status(YT).state is CookieState.JAR_STALE
    assert yt_count(s) == 25 and browser.calls == 1
    assert s.status(YT).state is CookieState.JAR_FRESH


def test_a_site_with_few_or_no_cookies_is_an_answer_not_a_reason_to_read_again(tmp_path):
    # Was "a jar with too few cookies counts as stale" (10+ for a whole browser).
    # Per site, a person not signed in has 0 to 3 cookies there: that is fresh.
    s, clock, browser, _ = make(tmp_path, browser=Browser(n=3))
    assert yt_count(s) == 3 and browser.calls == 1
    assert s.status(YT).state is CookieState.JAR_FRESH and not s.will_prompt(YT)
    nowhere = "https://www.reddit.com/r/x/comments/1"               # no reddit cookies at all
    clock.advance(EXTRACT_COOLDOWN_S + 1)                           # the read in memory is gone too
    # That read stored every family the person has cookies on, Reddit not among them: a
    # read within 30 minutes is the answer (no prompt up front; a sign-in wall's refresh may read).
    assert s.status(nowhere).state is CookieState.NO_JAR and not s.will_prompt(nowhere)
    for _ in range(5):
        assert s.jar_for_attempt(nowhere) is None
    assert browser.calls == 1 and s.hint() is None and s.take_notice() is None
    clock.advance(JAR_MAX_AGE_S)                                    # 30 minutes after that read: asked again
    assert s.will_prompt(nowhere) and s.jar_for_attempt(nowhere) is None and browser.calls == 2


def test_fresh_jar_goes_stale_after_30_minutes(tmp_path):
    s, clock, browser, _ = make(tmp_path)
    s.jar_for_attempt(YT)
    clock.advance(JAR_MAX_AGE_S + 1)
    assert s.status(YT).state is CookieState.JAR_STALE
    s.jar_for_attempt(YT)
    assert browser.calls == 2


def test_disabled_gives_nothing_and_never_looks_for_a_browser(tmp_path):
    s, clock, browser, _ = make(tmp_path, disabled=True)
    put_jar(s, clock)
    assert s.status(YT).state is CookieState.DISABLED
    assert s.jar_for_attempt(YT) is None and s.refresh(YT) is None
    assert not s.refresh_allowed(YT) and not s.will_prompt(YT) and browser.calls == 0


def test_no_browser_uses_a_leftover_jar_and_rechecks_after_30_minutes(tmp_path):
    s, clock, browser, flags = make(tmp_path, detect=None)
    assert s.status(YT).state is CookieState.NO_BROWSER
    assert s.jar_for_attempt(YT) is None and not s.refresh_allowed(YT) and browser.calls == 0
    put_jar(s, clock, age=JAR_MAX_AGE_S * 3)
    assert yt_count(s) == 25                          # old cookies beat none
    flags["detect"] = "brave"                         # installed after the app started
    assert s.status(YT).state is CookieState.NO_BROWSER  # still inside the 30 minutes
    clock.advance(NO_BROWSER_TTL_S + 1)
    assert s.status(YT).browser == "brave"


# ── The browser can't be read (2026-11-12) ───────────────────────────────────

def test_unreadable_browser_is_asked_once_not_on_every_download(tmp_path):
    s, clock, browser, _ = make(tmp_path, browser=Browser(error=COOKIE_DB_ERROR))
    assert s.jar_for_attempt(YT) is None
    st = s.status(YT)
    assert (st.state, st.browser, st.reason) == (CookieState.UNREADABLE, "chrome", "no_access")
    for _ in range(20):
        clock.advance(30)
        assert s.jar_for_attempt(YT) is None
        assert s.jar_for_attempt("https://x.com/a/status/1") is None        # nor for another site
        assert s.refresh(YT) is None
    assert browser.calls == 1
    assert not s.refresh_allowed(YT) and not s.will_prompt(YT)


def test_unreadable_heals_after_30_minutes(tmp_path):
    browser = Browser(error=COOKIE_DB_ERROR)
    s, clock, _, _ = make(tmp_path, browser=browser)
    s.jar_for_attempt(YT)
    browser.error = None                              # access granted, app reopened
    clock.advance(UNREADABLE_TTL_S + 1)
    assert s.status(YT).state is CookieState.NO_JAR
    assert yt_count(s) == 25


def test_unreadable_keeps_and_uses_the_jar_we_already_had(tmp_path):
    s, clock, browser, _ = make(tmp_path)
    stored = put_jar(s, clock, age=JAR_MAX_AGE_S + 5)
    s.mark_unreadable(COOKIE_DB_ERROR)
    assert yt_count(s) == 25 and s.refresh(YT).count == 25
    assert browser.calls == 0 and stored.exists()


def test_mark_unreadable_from_a_download_attempt_extends_the_episode(tmp_path):
    s, clock, _, _ = make(tmp_path)
    s.mark_unreadable(COOKIE_DB_ERROR)
    clock.advance(UNREADABLE_TTL_S - 10)
    s.mark_unreadable(COOKIE_DB_ERROR)                # still failing: same episode, clock restarts
    clock.advance(UNREADABLE_TTL_S - 10)
    assert s.status().state is CookieState.UNREADABLE


def test_the_person_is_told_once_per_episode_in_the_right_words(tmp_path):
    s, clock, _, _ = make(tmp_path, diagnose="no_access")
    assert s.hint() is None and s.take_notice() is None
    s.mark_unreadable(COOKIE_DB_ERROR)
    notice = s.take_notice()
    assert "Full Disk Access" in notice and "Chrome" in notice
    assert s.take_notice() is None and s.hint() == notice
    clock.advance(UNREADABLE_TTL_S + 1)
    assert s.hint() is None
    s.mark_unreadable(COOKIE_DB_ERROR)                # a new episode gets its own notice
    assert s.take_notice() is not None


def test_a_missing_profile_is_worded_without_the_privacy_steps(tmp_path):
    s, _, _, _ = make(tmp_path, diagnose="not_found")
    s.mark_unreadable(COOKIE_DB_ERROR)
    assert "Full Disk Access" not in s.hint() and "open Chrome once" in s.hint()


# ── Failures that are not "unreadable" ───────────────────────────────────────

def test_a_denied_keychain_prompt_is_not_retried_for_5_minutes(tmp_path):
    browser = Browser(error=Exception("user denied access to the keychain"))
    s, clock, _, _ = make(tmp_path, browser=browser)
    assert s.jar_for_attempt(YT) is None
    assert s.status(YT).state is CookieState.NO_JAR      # not UNREADABLE: it may work next time
    clock.advance(EXTRACT_COOLDOWN_S - 1)
    assert s.jar_for_attempt(YT) is None and browser.calls == 1 and not s.will_prompt(YT)
    assert s.jar_for_attempt("https://x.com/a/status/1") is None and browser.calls == 1   # another site waits too
    clock.advance(2)
    browser.error = None
    assert yt_count(s) == 25 and browser.calls == 2


def test_a_failed_extraction_never_costs_the_jar_we_had(tmp_path):
    browser = Browser(error=RuntimeError("boom"))
    s, clock, _, _ = make(tmp_path, browser=browser)
    stored = put_jar(s, clock, age=JAR_MAX_AGE_S + 5)
    before = stored.read_bytes()
    assert yt_count(s) == 25
    assert stored.read_bytes() == before
    assert not [p for p in s.folder.iterdir() if p != stored]          # no temp file left beside it


def test_an_empty_read_from_the_browser_keeps_the_old_jar(tmp_path):
    s, clock, browser, _ = make(tmp_path, browser=Browser(n=0))
    put_jar(s, clock, age=JAR_MAX_AGE_S + 5)
    assert yt_count(s) == 25 and s.status(YT).state is CookieState.JAR_STALE


# ── Forced refresh (sign-in wall, 403) ───────────────────────────────────────

def test_refresh_reads_the_browser_again_at_most_once_per_5_minutes(tmp_path):
    s, clock, browser, _ = make(tmp_path)
    s.jar_for_attempt(YT)
    clock.advance(REFRESH_REUSE_S + 1)                 # a read seconds old is reused (see below)
    assert s.refresh_allowed(YT)
    assert s.refresh(YT).count == 25 and browser.calls == 2
    assert not s.refresh_allowed(YT)
    assert s.refresh(YT).count == 25 and browser.calls == 2            # inside the cooldown: same cookies
    clock.advance(REFRESH_COOLDOWN_S + 1)
    assert s.refresh_allowed(YT)
    s.refresh(YT)
    assert browser.calls == 3


def test_refresh_is_not_blocked_by_the_extraction_cooldown(tmp_path):
    # A sign-in wall seconds after the first extraction still gets its one refresh.
    s, clock, browser, _ = make(tmp_path)
    s.jar_for_attempt(YT)
    clock.advance(REFRESH_REUSE_S + 1)                 # still inside the 5-minute extraction cooldown
    s.refresh(YT)
    assert browser.calls == 2


def test_a_refresh_seconds_after_a_read_uses_that_read_not_a_second_prompt(tmp_path):
    s, clock, browser, _ = make(tmp_path)
    s.jar_for_attempt(YT)
    clock.advance(REFRESH_REUSE_S - 1)
    assert s.refresh(YT).count == 25 and browser.calls == 1
    assert not s.refresh_allowed(YT)                   # it was the refresh: one per 5 minutes, as ever


# ── Concurrency ──────────────────────────────────────────────────────────────

def test_two_downloads_starting_together_read_the_browser_once(tmp_path):
    s, clock, _, _ = make(tmp_path)
    gate, calls = threading.Event(), []

    def slow_extract(browser):
        calls.append(browser)
        gate.wait(5)
        return jar_text(25)

    s._extract = slow_extract
    results = []
    threads = [threading.Thread(target=lambda: results.append(s.jar_for_attempt(YT))) for _ in range(6)]
    for t in threads:
        t.start()
    gate.set()
    for t in threads:
        t.join(10)
    assert len(calls) == 1
    assert [(j.site, j.count) for j in results] == [("youtube", 25)] * 6


# ── The jar text ─────────────────────────────────────────────────────────────

def test_chrome_epoch_expiries_are_converted_not_dropped_and_age_is_kept(tmp_path):
    s, clock, browser, _ = make(tmp_path, browser=Browser())
    s._extract = lambda b: jar_text(25, expiry=CHROME_EPOCH_EXPIRY)
    jar = s.jar_for_attempt(YT)
    clock.advance(600)
    st = s.status(YT)
    assert (st.state, jar.count) == (CookieState.JAR_FRESH, 25)
    assert 599 <= st.jar_age_s <= 601                  # its age is the read's, not the write's
    assert CHROME_EPOCH_EXPIRY not in jar.text


def test_unrecoverable_lines_are_dropped_and_httponly_lines_kept():
    text, dropped, _ = cookie_jar.sanitize_text(
        "# Netscape HTTP Cookie File\n"
        "#HttpOnly_.a.com\tTRUE\t/\tTRUE\t1999999999\tk\tv\n"
        ".b.com\tTRUE\t/\tTRUE\tnot-a-number\tk\tv\n"
        ".c.com\tTRUE\t/\tTRUE\t0\tk\tv\n"
        "garbage line\n"
    )
    assert dropped == 2 and cookie_jar.count_text(text) == 2
    assert "#HttpOnly_.a.com" in text and ".b.com" not in text


@pytest.mark.skipif(os.name == "nt", reason="POSIX permissions")
def test_the_jar_is_private(tmp_path):
    s, _, _, _ = make(tmp_path)
    s.jar_for_attempt(YT)
    files = list(s.folder.iterdir())
    assert files and all((p.stat().st_mode & 0o777) == 0o600 for p in files)
    assert (s.folder.stat().st_mode & 0o777) == 0o700


def test_a_missing_or_unreadable_jar_file_is_no_jar_not_a_crash(tmp_path):
    from backend.download import cookie_sites
    s, _, _, _ = make(tmp_path, detect=None)
    assert s.status(YT).state is CookieState.NO_BROWSER
    s._file(cookie_sites.site_for(YT)).mkdir(parents=True)   # a directory where the site's file should be
    assert s.jar_for_attempt(YT) is None
