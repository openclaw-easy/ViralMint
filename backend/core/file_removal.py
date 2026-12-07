# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Removing the files a deleted Library row owned.

On Windows a file that something still holds (the player's range stream, an
ffmpeg pass, Explorer's preview) can't be removed: `unlink` raises
PermissionError. A delete route that unlinks unguarded then answers 500
part-way, with some of the row's files gone and the row left pointing at
them; a bulk delete commits nothing. So every delete removes what it can, the
row goes regardless, and the answer NAMES what is still on disk
(`left_behind`), which the Library shows as a warning. One wording, here.
"""
from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

LEFT_BEHIND_SAID = "Removed from your Library. A file was in use and is still on disk: "


def remove_file(path: Path | str | None, left_behind: list[str] | None, what: str) -> bool:
    """Remove one file; True when it is gone (or was never there). A file that
    refuses is logged and, when `left_behind` is a list, named in it. Pass None
    for a derived copy nobody would look for (a scaled poster)."""
    if not path:
        return True
    p = Path(path)
    try:
        p.unlink(missing_ok=True)
        return True
    except OSError as e:
        logger.warning("%s: could not remove %s: %s", what, p, e)
        if left_behind is not None:
            left_behind.append(p.name)
        return False


def with_left_behind(answer: dict, left_behind: list[str]) -> dict:
    """`answer` unchanged when every file went; with `left_behind` and the
    sentence when one stayed."""
    if not left_behind:
        return answer
    return {**answer, "message": LEFT_BEHIND_SAID + ", ".join(left_behind), "left_behind": list(left_behind)}
