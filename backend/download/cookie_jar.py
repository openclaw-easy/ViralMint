# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Cookie jar TEXT (Netscape format): cleaning, counting, splitting by site,
and the one private file writer.

yt-dlp's Netscape writer sometimes emits Chrome's native expiry (microseconds
since 1601) where the format wants Unix seconds; an on-disk audit found 97.8%
of lines that way, and yt-dlp's own reader then rejects the WHOLE file
("invalid Netscape format cookies file"). The lines are real cookies in the
wrong unit, so they are converted, not dropped.

Nothing here logs a cookie's name or value.
"""
from __future__ import annotations

import logging
import os
import time
from pathlib import Path
from typing import Callable

logger = logging.getLogger(__name__)

HEADER = "# Netscape HTTP Cookie File\n\n"
_PLAUSIBLE_UNIX_MAX = 7_258_118_400                          # year 2200, Unix seconds
_CHROME_EPOCH_OFFSET_US = 11_644_473_600 * 1_000_000         # 1601 → 1970, microseconds
_PLAUSIBLE_CHROME_MAX = _CHROME_EPOCH_OFFSET_US + _PLAUSIBLE_UNIX_MAX * 1_000_000


def harden_permissions(path: Path) -> None:
    """0600: what the cookie store writes is the person's live sessions (encrypted, but still theirs)."""
    try:
        path.chmod(0o600)
    except OSError as e:
        logger.debug("Couldn't chmod cookies file to 0600: %s", e)


REPLACE_TRIES = 5                     # Windows: ~0.5 s in all, then the old file stays


def _while_in_use(step) -> None:
    """Run a rename or a delete; on PermissionError (Windows: somebody has the
    file open) try it a few more times, briefly, then let the error stand."""
    for attempt in range(REPLACE_TRIES):
        try:
            step()
            return
        except PermissionError:
            if attempt == REPLACE_TRIES - 1:
                raise
            time.sleep(0.05 * (attempt + 1))


def remove(path: Path) -> None:
    """Delete a stored file. Raises OSError when it can't be deleted."""
    _while_in_use(lambda: path.unlink(missing_ok=True))


def atomic_write(path: Path, content: str) -> None:
    """Temp file + rename. The temp file is created 0600, so the content is
    never readable by others, not even for the moment before a chmod.

    On Windows the rename fails with PermissionError while another thread
    reads the file or an antivirus has it open; it is tried a few more times,
    briefly, then the error stands (the caller keeps the old file)."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        harden_permissions(tmp)                   # an existing temp file kept its old mode
        _while_in_use(lambda: tmp.replace(path))
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _is_data_line(stripped: str) -> bool:
    # `#HttpOnly_<domain>` is a cookie line: the prefix is part of the domain.
    return bool(stripped) and (not stripped.startswith("#") or stripped.startswith("#HttpOnly_"))


def count_text(text: str) -> int:
    """Well-formed cookie lines in Netscape text."""
    return sum(1 for line in text.splitlines()
               if _is_data_line(line.strip()) and line.count("\t") == 6)


def only(text: str, keep: Callable[[str], bool]) -> tuple[str, int]:
    """The cookie lines of `text` whose domain `keep` accepts (an `#HttpOnly_`
    line is passed with its prefix), under a fresh header, and how many."""
    kept = [line for line in text.splitlines()
            if _is_data_line(line.strip()) and line.count("\t") == 6 and keep(line.split("\t", 1)[0])]
    return HEADER + "".join(line + "\n" for line in kept), len(kept)


def normalize_expiry(raw: str) -> str | None:
    """A valid Unix-seconds expiry for `raw`, or None when it can't be recovered."""
    try:
        v = int(raw)
    except ValueError:
        return None
    if v == 0:
        return "0"                                           # session cookie
    if 0 < v <= _PLAUSIBLE_UNIX_MAX:
        return str(v)
    if _CHROME_EPOCH_OFFSET_US <= v <= _PLAUSIBLE_CHROME_MAX:
        return str((v - _CHROME_EPOCH_OFFSET_US) // 1_000_000)
    return None


def sanitize_text(text: str) -> tuple[str, int, int]:
    """Fix every expiry and drop lines that can't be fixed. Returns
    (text, dropped, converted)."""
    dropped = converted = 0
    out: list[str] = []
    for raw in text.splitlines():
        if not _is_data_line(raw.strip()):
            out.append(raw)
            continue
        parts = raw.split("\t")
        expiry = normalize_expiry(parts[4]) if len(parts) == 7 else None
        if expiry is None:
            dropped += 1
            continue
        if expiry != parts[4]:
            parts[4] = expiry
            converted += 1
            out.append("\t".join(parts))
        else:
            out.append(raw)
    return "\n".join(out) + "\n", dropped, converted
