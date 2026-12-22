# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Browser cookies for downloads: one object, explicit states, one site at a time.

`CookieStore` answers two questions: what does this attempt get, and may we
ask the browser again? The answer is per SITE (the link's family or
registrable domain, `cookie_sites`): a YouTube download carries YouTube's
cookies and nobody else's. Before, every download, link lookup and Scout
search read every site the person was signed in to, and all of it stayed in
TMP_DIR/browser_cookies.txt as plain text.

    DISABLED     CANARY_NO_BROWSER_COOKIES=1            nothing, ever
    NO_BROWSER   none found (re-checked after 30 min)   the site's stored cookies, else nothing
    UNREADABLE   the browser's cookies can't be read    the site's stored cookies, else nothing
                 (30 min, then re-checked)
    JAR_FRESH    the site's file was read or used       the site's cookies (none when the person
                 under 30 min ago                       has none there: not an error)
    JAR_STALE    older                                  one read, else the old cookies
    NO_JAR       nothing stored for this site           one read, else nothing

Where things live:

  * A site's cookies are stored encrypted (`core.crypto`, the app's key),
    one file per site in DATA_DIR/site_cookies/, written atomically, 0600.
    A file's modification time is when the browser was read, or when a
    yt-dlp call for that site last succeeded (`renew`); its access time is
    when a download last asked for the site.
  * yt-dlp gets them as an in-memory text stream (`SiteJar.stream()`), a new
    one per YoutubeDL: yt-dlp reads it once and writes its jar back into it
    on close, so one stream is never handed to two calls. What it writes
    back is never stored.
  * The whole-browser read stays in memory only, for at most 30 minutes
    (`READ_KEEP_S`), so a second site in that time gets its cookies with no
    second read (no second Keychain prompt on a Mac).
  * Every read stores: the sites asked for, every `FAMILIES` site the person
    has cookies on, and the sites already stored. A stored site no download
    has asked for in 30 days is dropped instead.
  * The old plain file is moved in at startup (`migrate_legacy_jar`: its
    FAMILIES sites, encrypted, with the old file's time) and then deleted,
    also when moving fails. So is the older `yt_cookies.txt` name.
  * Nothing here logs, raises or stores a cookie's name or value.

Rules that hold in every state:

  * The stored cookies or nothing. An attempt is never handed a live
    `cookiesfrombrowser`: when the cookies can't be read, a live read fails
    the same way, on every attempt (a download once sat 7+ minutes at 0%).
  * At most one browser read per 5 minutes, and one forced refresh per 5
    minutes, across all sites; a refresh within 60 s of a read uses that
    read. On macOS each read can raise a Keychain prompt outside the app; a
    site that keeps answering "sign in" must not raise one per download.
  * A success keeps a site fresh: every yt-dlp call that succeeds renews the
    files of the sites it was for (as yt-dlp's write-back did before), so a
    person downloading every few minutes is asked once, not every 30 minutes.
  * A site with nothing stored is never sent off without cookies to save a
    prompt: a site the person is signed in to may answer a signed-out visitor
    with a 403, and the ladder refreshes cookies only for a sign-in wall or
    an attempt that carried some.
  * A link that leads to another site carries both sites' cookies
    (`jar_for_attempt(target, also)`, `refresh(target, also)`).
  * A site's file is replaced only after a successful read, so a failed
    refresh never costs the cookies we had. When the write fails, the read
    still serves the attempt that made it.
  * One read at a time: two downloads starting together share it, also when
    they are from two sites. `forget` (wiping the store) never waits for a read: it
    deletes at once, and a read or a download that began before it stores
    nothing afterwards.
  * "Useful" is per site and is not a count: a person who isn't signed in
    to a site has 0 to 3 cookies there. That is an answer (JAR_FRESH, nothing
    to carry), not a reason to read the browser again or to warn anyone.
  * The state is the file's age only (no decrypting): `status` and
    `will_prompt` run on the event loop.

On macOS the usual UNREADABLE cause is privacy protection: the packaged app
may not list ~/Library/Application Support/Google/Chrome, yt-dlp sees an
empty folder and says "could not find chrome cookies database" though the
file is there. Most videos download fine without cookies, so downloads go
on, and the person is told once (`take_notice`).
"""
from __future__ import annotations

import io
import logging
import os
import platform
import re
import shutil
import stat
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Callable, Iterable

from backend.download import cookie_jar, cookie_sites
from backend.download.classify import ErrorClass, classify
from backend.download.cookie_sites import Site

logger = logging.getLogger(__name__)

JAR_MAX_AGE_S = 1800
EXTRACT_COOLDOWN_S = 300
READ_KEEP_S = 1800                       # how long the whole-browser read may stay in memory
REFRESH_COOLDOWN_S = 300
REFRESH_REUSE_S = 60                     # a refresh this soon after a read uses that read
UNUSED_SITE_S = 30 * 24 * 3600           # a stored site nobody asked for in this long is dropped
NO_BROWSER_TTL_S = 1800
UNREADABLE_TTL_S = 1800

BROWSERS = ("chrome", "brave", "edge", "firefox")
_BROWSER_NAMES = {"chrome": "Chrome", "brave": "Brave", "edge": "Edge", "firefox": "Firefox"}
_MAC_APPS = {
    "chrome": "/Applications/Google Chrome.app",
    "brave": "/Applications/Brave Browser.app",
    "edge": "/Applications/Microsoft Edge.app",
    "firefox": "/Applications/Firefox.app",
}
_BINARIES = {"chrome": "google-chrome", "brave": "brave-browser", "edge": "microsoft-edge", "firefox": "firefox"}
# Profile roots yt-dlp searches on macOS; read only to word the reason.
_MAC_PROFILE_DIRS = {
    "chrome": "Google/Chrome",
    "brave": "BraveSoftware/Brave-Browser",
    "edge": "Microsoft Edge",
    "firefox": "Firefox",
}
LEGACY_JAR_NAME = "browser_cookies.txt"   # the plain whole-browser jar older releases kept in TMP_DIR
OLDER_JAR_NAME = "yt_cookies.txt"         # the same whole-browser jar under the name before that
# Every plain cookie file older releases left in TMP_DIR.
LEGACY_NAMES = (LEGACY_JAR_NAME, OLDER_JAR_NAME)
_SUFFIX = ".cookies"


class CookieState(str, Enum):
    DISABLED = "disabled"
    NO_BROWSER = "no_browser"
    UNREADABLE = "unreadable"
    JAR_FRESH = "jar_fresh"
    JAR_STALE = "jar_stale"
    NO_JAR = "no_jar"


@dataclass(frozen=True)
class CookieStatus:
    state: CookieState
    browser: str | None = None
    reason: str = ""                 # for UNREADABLE: "no_access" | "not_found" | "error"
    jar_age_s: float | None = None   # a site: since its file was read or renewed; no site: the newest stored


@dataclass(frozen=True)
class SiteJar:
    """One site's cookies, in memory. Its repr names the site and a count, never a cookie."""
    site: str
    text: str = field(repr=False)
    count: int = 0

    def stream(self) -> io.StringIO:
        """A new text stream for ONE YoutubeDL: yt-dlp reads it from the start
        and writes its jar back into it on close."""
        return io.StringIO(self.text)


def combine(jars: Iterable[SiteJar | None]) -> SiteJar | None:
    """The jars that carry cookies, as one (a link that leads to another site
    carries both sites'); None when none does."""
    useful = [j for j in jars if j is not None and j.count > 0]
    if len(useful) < 2:
        return useful[0] if useful else None
    lines = list(dict.fromkeys(
        line for j in useful for line in j.text.splitlines() if line.count("\t") == 6))
    return SiteJar("+".join(j.site for j in useful),
                   cookie_jar.HEADER + "".join(line + "\n" for line in lines), len(lines))


def browser_label(browser: str | None) -> str | None:
    """"chrome" -> "Chrome"; None for anything else."""
    return _BROWSER_NAMES.get(browser or "")


def detect_browser() -> str | None:
    """The first installed browser we can take cookies from."""
    if platform.system() == "Darwin":
        return next((b for b in BROWSERS if Path(_MAC_APPS[b]).exists()), None)
    return next((b for b in BROWSERS if shutil.which(_BINARIES[b]) or shutil.which(b)), None)


def diagnose_access(browser: str) -> str:
    """Why can't `browser`'s cookies be read: "no_access", "not_found" or "error"."""
    if platform.system() != "Darwin" or browser not in _MAC_PROFILE_DIRS:
        return "error"
    root = Path.home() / "Library" / "Application Support" / _MAC_PROFILE_DIRS[browser]
    try:
        entries = os.listdir(root)
    except PermissionError:
        return "no_access"
    except FileNotFoundError:
        return "not_found"
    except OSError:
        return "error"
    # The root may list while a profile inside does not: privacy rules apply per folder.
    for entry in entries:
        if entry == "Default" or entry.startswith("Profile"):
            try:
                os.listdir(root / entry)
            except PermissionError:
                return "no_access"
            except OSError:
                pass
    return "error"


def extract_from_browser(browser: str) -> str:
    """All of `browser`'s cookies as Netscape text, in memory. Raises on failure.

    yt-dlp's own reader, with no network request; nothing touches the disk.
    """
    from yt_dlp.cookies import extract_cookies_from_browser
    buf = io.StringIO()
    extract_cookies_from_browser(browser).save(buf, ignore_discard=True, ignore_expires=True)
    return buf.getvalue()


def remove_legacy_jar(tmp_dir: Path) -> int:
    """Delete every plain cookie file older releases left in TMP_DIR
    (`LEGACY_NAMES`), with their .new / .tmp siblings. Quiet; never raises.
    Returns how many went."""
    leftovers = []
    for name in LEGACY_NAMES:
        try:
            leftovers += [p for p in Path(tmp_dir).glob(name + "*") if p.is_file()]
        except OSError:
            pass
    removed = 0
    for path in leftovers:
        try:
            path.unlink()
            removed += 1
        except OSError as e:
            # Tried again at every start; say so, since this file is plain text.
            logger.warning("Could not delete the old plain-text cookie file %s: %s", path.name, e)
    if removed:
        logger.info("Removed the old plain-text browser cookie file (%d file(s))", removed)
    return removed


def migrate_legacy_jar(tmp_dir: Path, into: "CookieStore | None" = None) -> int:
    """At startup: store the FAMILIES sites of the old plain whole-browser jar
    (`browser_cookies.txt`, else the older `yt_cookies.txt`) encrypted, with
    the old file's time (so they count as old as they are), then delete every
    old plain file, also when storing fails. Logs nothing of the file but a
    count. Returns how many sites were stored."""
    moved = 0
    try:
        path = next((p for p in (Path(tmp_dir) / name for name in (LEGACY_JAR_NAME, OLDER_JAR_NAME))
                     if p.is_file()), None)
        if path is not None:
            at = path.stat().st_mtime
            text, _, _ = cookie_jar.sanitize_text(path.read_text(encoding="utf-8", errors="ignore"))
            moved = (into or store()).adopt(text, at)
    except Exception as e:  # noqa: BLE001 — the file goes whatever happens; its content is never logged
        logger.warning("The old cookie file couldn't be moved into encrypted storage (%s)", type(e).__name__)
    finally:
        remove_legacy_jar(tmp_dir)
    if moved:
        logger.info("Moved the browser cookies of %d site(s) from the old plain file into encrypted storage", moved)
    return moved


class CookieStore:
    def __init__(
        self,
        folder: Path,
        *,
        clock: Callable[[], float] = time.time,
        extract: Callable[[str], str] = extract_from_browser,
        detect: Callable[[], str | None] = detect_browser,
        diagnose: Callable[[str], str] = diagnose_access,
        disabled: Callable[[], bool] = lambda: os.getenv("CANARY_NO_BROWSER_COOKIES") == "1",
    ):
        self.folder = Path(folder)
        self._clock, self._extract, self._detect, self._diagnose = clock, extract, detect, diagnose
        self._disabled = disabled
        # Two locks, always taken in this order: `_lock` serializes browser reads and is
        # held across one (it may wait on a Keychain prompt); `_state` is short and never
        # held across a read: the read in memory, its timer, the generation, every file write
        # and delete. `forget` and `renew` take only `_state`, so they never wait on a prompt.
        self._lock = threading.Lock()
        self._state = threading.Lock()
        self._browser: str | None = None
        self._no_browser_at: float | None = None
        self._unreadable_at: float | None = None
        self._unreadable_browser = ""
        self._unreadable_reason = ""
        self._noticed = False
        self._last_extract_try: float | None = None
        self._last_refresh: float | None = None
        self._read: tuple[float, str] | None = None   # (when, the whole browser's text): memory only
        self._forget_timer: threading.Timer | None = None
        self._generation = 0                          # +1 at every forget()

    # ── What is true right now ───────────────────────────────────────────────

    @property
    def generation(self) -> int:
        """Changes at every `forget`: a download that started before
        one passes it to `refresh`, which then stores nothing."""
        return self._generation

    def off(self) -> bool:
        """DISABLED: nothing, ever."""
        return self._disabled()

    def status(self, target: str | None = None) -> CookieStatus:
        """The state for `target`'s site (a link, a host or a search key); without
        one, the store as a whole (for /health). Never reads the browser, never
        decrypts: the file's age is the state."""
        if self._disabled():
            return CookieStatus(CookieState.DISABLED)
        site = cookie_sites.site_for(target)
        age = self._age(site) if site is not None else self._newest_age()
        if self._is_unreadable():
            return CookieStatus(CookieState.UNREADABLE, self._unreadable_browser, self._unreadable_reason, age)
        browser = self._find_browser()
        if not browser:
            return CookieStatus(CookieState.NO_BROWSER, None, "", age)
        if age is None:
            return CookieStatus(CookieState.NO_JAR, browser)
        fresh = age < JAR_MAX_AGE_S
        return CookieStatus(CookieState.JAR_FRESH if fresh else CookieState.JAR_STALE, browser, "", age)

    def will_prompt(self, target: str | None = None, also: str | None = None) -> bool:
        """Would `jar_for_attempt(target, also)` read the browser now (a Keychain prompt on macOS)?"""
        sites = self._sites(target, also)
        if not sites or self.off() or self._is_unreadable() or not self._find_browser():
            return False
        read = self._read                  # one look, without `_state`: a save may hold it while it writes
        if read is not None and self._clock() - read[0] < READ_KEEP_S:
            return False
        return self._may_extract() and any(_stale(self._age(site)) for site in sites)

    def refresh_allowed(self, target: str | None = None) -> bool:
        """May a recovery (sign-in wall, 403) force a new browser read now?"""
        if self.status(target).state not in (CookieState.JAR_FRESH, CookieState.JAR_STALE, CookieState.NO_JAR):
            return False
        return self._last_refresh is None or self._clock() - self._last_refresh >= REFRESH_COOLDOWN_S

    # ── What an attempt gets ─────────────────────────────────────────────────

    def jar_for_attempt(self, target: str | None, also: str | None = None) -> SiteJar | None:
        """The cookies of `target`'s site (and of `also`'s, where the link leads
        to another site) for this attempt, reading the browser once when they
        are stale or missing. None means: go without cookies. Call it off the
        event loop: it decrypts, and may read the browser."""
        sites = self._sites(target, also)
        if not sites or self.off():
            return None
        generation = self._generation
        held = {site.key: self._stored(site) for site in sites}        # (age, jar): corrupt counts as none
        fresh: dict[str, SiteJar] = {}
        if any(_stale(age) for age, _ in held.values()):
            with self._lock:
                # Another download may have read the browser while we waited.
                held = {site.key: self._stored(site) for site in sites}
                if any(_stale(age) for age, _ in held.values()):
                    read = self._recent_read()
                    if read is None and self._may_extract():
                        read = self._read_browser(generation)
                    if read:
                        fresh = self._save(read, sites, generation)
        if self._generation != generation:
            return None                                   # forgotten meanwhile
        return combine(fresh.get(site.key) or held[site.key][1] for site in sites)

    def refresh(self, target: str | None, also: str | None = None, *,
                generation: int | None = None) -> SiteJar | None:
        """Force one new browser read (a recovery step), then return the sites'
        cookies. A read under 60 s old is used instead of a new one (and counts
        as the refresh). Inside the
        cooldown, or when the browser can't be read, it returns what we have; a
        read made since (for another site) still serves. `generation` is the
        store's when the download began: after a `forget` it gets nothing."""
        sites = self._sites(target, also)
        if not sites or self.off():
            return None
        if generation is not None and generation != self._generation:
            return None
        generation = self._generation
        fresh: dict[str, SiteJar] = {}
        with self._lock:
            read = self._recent_read()
            if read is not None and self._clock() - read[0] < REFRESH_REUSE_S and self.refresh_allowed(target):
                # Seconds old: that read is the refresh (no second prompt), and it spends the cooldown.
                self._last_refresh = self._clock()
                fresh = self._save(read, sites, generation)
            elif self.refresh_allowed(target):
                self._last_refresh = self._clock()
                read = self._read_browser(generation)
                if read:
                    fresh = self._save(read, sites, generation)
            elif read is not None:
                ages = [self._age(site) for site in sites]
                if any(age is None or self._clock() - age < read[0] for age in ages):
                    fresh = self._save(read, sites, generation)    # newer than what a site has
        if self._generation != generation:
            return None
        return combine(fresh.get(site.key) or self._stored(site)[1] for site in sites)

    def renew(self, target: str | None, also: str | None = None) -> None:
        """A yt-dlp call for these sites succeeded: their stored cookies count
        as fresh from now (what yt-dlp's write-back on close did before), so a
        person who keeps downloading is not asked again every 30 minutes."""
        if self.off():
            return
        now = self._clock()
        with self._state:
            for site in self._sites(target, also):
                try:
                    os.utime(self._file(site), (now, now))
                except OSError:
                    pass                                   # nothing stored for it

    def adopt(self, text: str, at: float) -> int:
        """Store the FAMILIES sites of an old plain jar (`migrate_legacy_jar`),
        as read at `at`. A site already stored keeps its own. Returns how many."""
        if not self._prepare_folder():
            return 0
        stored = 0
        with self._state:
            for name in cookie_sites.FAMILIES:
                site = cookie_sites.site_by_key(name)
                mine, count = cookie_jar.only(text, site.owns)
                if not count or self._file(site).exists():
                    continue
                try:
                    self._write(site, mine, used=at, at=at)
                    stored += 1
                except Exception:  # noqa: BLE001 — the next site may still go in; nothing of it is logged
                    continue
        return stored

    def forget(self) -> int:
        """Delete every stored site and the read in memory. Never
        waits for a browser read: a read or save already running stores
        nothing after this. Returns files removed."""
        removed = 0
        with self._state:
            self._generation += 1
            self._drop_read_locked()
            try:
                leftovers = [p for p in self.folder.glob("*" + _SUFFIX + "*") if p.is_file()]   # with .tmp files
            except OSError:
                leftovers = []
            for path in leftovers:
                try:
                    cookie_jar.remove(path)
                    removed += 1
                except OSError as e:
                    logger.warning("Couldn't remove a stored cookie file: %s", type(e).__name__)
        if removed:
            logger.info("Removed the stored browser cookies of %d site(s)", removed)
        return removed

    # ── The browser can't be read ────────────────────────────────────────────

    def mark_unreadable(self, error: object, browser: str | None = None) -> None:
        """A cookie read failed for a local reason. Stop asking for 30 minutes."""
        starting = not self._is_unreadable()
        self._unreadable_at = self._clock()
        if starting:
            self._unreadable_browser = browser or self._find_browser() or ""
            self._unreadable_reason = self._diagnose(self._unreadable_browser) if self._unreadable_browser else "error"
            self._noticed = False
            logger.warning(
                "[COOKIES_UNREADABLE] browser=%s reason=%s — downloads continue without browser cookies for %d min: %s",
                self._unreadable_browser, self._unreadable_reason, UNREADABLE_TTL_S // 60, str(error)[:200],
            )

    def hint(self) -> str | None:
        """Words for the person while the browser can't be read, else None."""
        if not self._is_unreadable():
            return None
        name = _BROWSER_NAMES.get(self._unreadable_browser) or "your browser"
        if self._unreadable_reason == "no_access":
            return (
                f"macOS is blocking ViralMint from reading {name}'s cookies, so downloads run without "
                f"your sign-in. Most videos don't need it. For ones that do (age-restricted, members-only, "
                f"bot checks): System Settings → Privacy & Security → Full Disk Access → turn on "
                f"ViralMint, then quit and reopen ViralMint."
            )
        return (
            f"ViralMint couldn't read {name}'s cookies, so downloads run without your sign-in. "
            f"Most videos don't need it; if one asks you to sign in, open {name} once, then retry."
        )

    def take_notice(self) -> str | None:
        """The hint, once per unreadable episode: for the one warning the person gets."""
        if self._noticed:
            return None
        hint = self.hint()
        if hint:
            self._noticed = True
        return hint

    # ── Internals ────────────────────────────────────────────────────────────

    def _is_unreadable(self) -> bool:
        return self._unreadable_at is not None and self._clock() - self._unreadable_at < UNREADABLE_TTL_S

    def _find_browser(self) -> str | None:
        if self._browser:
            return self._browser          # a found browser doesn't move
        now = self._clock()
        if self._no_browser_at is not None and now - self._no_browser_at < NO_BROWSER_TTL_S:
            return None
        self._browser = self._detect()
        self._no_browser_at = None if self._browser else now
        if self._browser:
            logger.info("Browser for cookies: %s", self._browser)
        else:
            logger.warning("No browser found for cookies — sign-in-walled downloads may fail "
                           "(checked again in %d min)", NO_BROWSER_TTL_S // 60)
        return self._browser

    def _may_extract(self) -> bool:
        return self._last_extract_try is None or self._clock() - self._last_extract_try >= EXTRACT_COOLDOWN_S

    def _sites(self, target: str | None, also: str | None) -> list[Site]:
        """The sites of `target` and `also`, each once, in that order."""
        sites: dict[str, Site] = {}
        for each in (target, also):
            site = cookie_sites.site_for(each)
            if site is not None:
                sites.setdefault(site.key, site)
        return list(sites.values())

    # The stored sites: a file's name is its site's key, its content the site's
    # Netscape text encrypted, its modification time the time of the read (or of
    # the last success, `renew`), its access time when a download last asked for it.

    def _file(self, site: Site) -> Path:
        return self.folder / (re.sub(r"[^a-z0-9._-]", "_", site.key) + _SUFFIX)

    def _files(self) -> list[Path]:
        try:
            return [p for p in self.folder.glob("*" + _SUFFIX) if p.is_file()]
        except OSError:
            return []

    def _age(self, site: Site) -> float | None:
        """Seconds since the site's file was read or renewed; None when there is none."""
        try:
            st = self._file(site).stat()
        except OSError:
            return None
        return max(0.0, self._clock() - st.st_mtime) if stat.S_ISREG(st.st_mode) else None

    def _newest_age(self) -> float | None:
        mtimes = []
        for path in self._files():
            try:
                mtimes.append(path.stat().st_mtime)
            except OSError:
                pass
        return max(0.0, self._clock() - max(mtimes)) if mtimes else None

    def _stored(self, site: Site) -> tuple[float | None, SiteJar | None]:
        """(age, cookies) of the site's file. (None, None) when it is missing,
        corrupt or can't be decrypted: all of those count as nothing stored."""
        from backend.core import crypto
        path = self._file(site)
        try:
            mtime = path.stat().st_mtime
            token = path.read_text(encoding="utf-8").strip()
        except (OSError, UnicodeDecodeError):
            return None, None
        text = crypto.decrypt_safe(token)
        if not text.startswith(cookie_jar.HEADER.strip()):
            return None, None
        return max(0.0, self._clock() - mtime), SiteJar(site.key, text, cookie_jar.count_text(text))

    def _prepare_folder(self) -> bool:
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            self.folder.chmod(0o700)
        except OSError as e:
            logger.warning("Couldn't prepare the cookie folder: %s", type(e).__name__)
            return False
        return True

    def _write(self, site: Site, text: str, *, used: float, at: float) -> None:
        """Encrypt and store one site (caller holds `_state`). Raises on failure."""
        from backend.core import crypto
        path = self._file(site)
        cookie_jar.atomic_write(path, crypto.encrypt(text))
        os.utime(path, (used, at))

    def _save(self, read: tuple[float, str], asked: list[Site], generation: int) -> dict[str, SiteJar]:
        """Store a browser read (caller holds `_lock`): the sites asked for, every
        FAMILIES site with cookies in it, and the sites already stored; a stored
        site nobody asked for in 30 days is dropped. Age = the read's time.
        Returns the asked sites' cookies from the read, also when a write fails
        (the read still serves this attempt); nothing after a `forget`."""
        at, text = read
        now = self._clock()
        asked_keys = {site.key for site in asked}
        parts: dict[str, tuple[Site, str, int]] = {site.key: (site, *cookie_jar.only(text, site.owns)) for site in asked}
        for name in cookie_sites.FAMILIES:
            if name not in parts:
                family = cookie_sites.site_by_key(name)
                mine, count = cookie_jar.only(text, family.owns)
                if count:
                    parts[name] = (family, mine, count)
        used: dict[str, float] = {}
        unused: list[Path] = []
        for path in self._files():
            known = cookie_sites.site_by_key(path.name[:-len(_SUFFIX)])
            if known is None or self._file(known) != path:
                continue
            try:
                used[known.key] = path.stat().st_atime
            except OSError:
                continue
            if known.key in parts:
                continue
            if now - used[known.key] >= UNUSED_SITE_S:
                unused.append(path)
            else:
                parts[known.key] = (known, *cookie_jar.only(text, known.owns))
        fresh = {key: SiteJar(key, parts[key][1], parts[key][2]) for key in asked_keys}
        if not self._prepare_folder():
            return fresh
        with self._state:
            if self._generation != generation:
                return {}                                  # forgotten since this began
            for path in unused:
                try:
                    path.unlink()
                except OSError:
                    pass
            for key, (site, mine, count) in parts.items():
                try:
                    self._write(site, mine, used=now if key in asked_keys else used.get(key, at), at=at)
                except Exception as e:  # noqa: BLE001 — a failed write keeps the old file
                    logger.warning("Couldn't store the browser cookies for %s: %s", key, type(e).__name__)
                    continue
                if key in asked_keys:
                    logger.info("Browser cookies for %s: %d", key, count)
        return fresh

    def _recent_read(self) -> tuple[float, str] | None:
        """The whole-browser read, while it is younger than READ_KEEP_S."""
        with self._state:
            read = self._read
            if read is not None and self._clock() - read[0] >= READ_KEEP_S:
                self._drop_read_locked(read)
                return None
            return read

    def _drop_read(self, read: tuple[float, str] | None = None) -> None:
        with self._state:
            self._drop_read_locked(read)

    def _drop_read_locked(self, read: tuple[float, str] | None = None) -> None:
        """Forget the read in memory: `read` only if it is still the one held
        (a timer must not drop a newer read); any read when None."""
        if read is not None and self._read is not read:
            return
        self._read = None
        timer, self._forget_timer = self._forget_timer, None
        if timer is not None:
            timer.cancel()

    def _read_browser(self, generation: int) -> tuple[float, str] | None:
        """One whole-browser read, kept in memory for READ_KEEP_S (caller holds
        `_lock`). None on any failure, and after a `forget` during the read: we
        go on with what we have."""
        browser = self._find_browser()
        if not browser or self._is_unreadable():
            return None
        self._last_extract_try = self._clock()        # before the read: a crash still spends the budget
        try:
            logger.info("Reading cookies from %s (a Keychain prompt may appear)", browser)
            text, _, _ = cookie_jar.sanitize_text(self._extract(browser) or "")
            if cookie_jar.count_text(text) == 0:
                raise OSError("the browser returned no cookies")
        except Exception as e:  # noqa: BLE001 — any failure means "go on with what we have"
            logger.warning("Couldn't read cookies from %s: %s", browser, str(e)[:200])
            if classify(e) is ErrorClass.COOKIE_SOURCE:
                self.mark_unreadable(e, browser)
            return None
        with self._state:
            if self._generation != generation:
                return None                            # forgotten while the browser was read: keep nothing
            self._drop_read_locked()
            read = self._read = (self._clock(), text)
            # Gone after READ_KEEP_S even when nothing asks again (a lookup drops it then too).
            timer = threading.Timer(READ_KEEP_S, self._drop_read, args=(read,))
            timer.daemon = True
            timer.name = "cookie-read-expiry"
            timer.start()
            self._forget_timer = timer
        return read


def _stale(age: float | None) -> bool:
    """A site's file is missing or older than JAR_MAX_AGE_S: a read would help."""
    return age is None or age >= JAR_MAX_AGE_S


_store: CookieStore | None = None
_store_lock = threading.Lock()


def store() -> CookieStore:
    """The process's one CookieStore (its sites live in DATA_DIR/site_cookies)."""
    global _store
    with _store_lock:
        if _store is None:
            from backend.config import DATA_DIR
            _store = CookieStore(DATA_DIR / "site_cookies")
        return _store
