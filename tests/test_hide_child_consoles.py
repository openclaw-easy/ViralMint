# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""The packaged Windows app opens no console window for the tools it runs (#54)."""
import ast
import subprocess
import sys
from pathlib import Path

import pytest

import launcher

NO_WINDOW, NEW_CONSOLE, DETACHED, NEW_GROUP = 0x08000000, 0x10, 0x8, 0x200


@pytest.fixture
def started(monkeypatch):
    """Popen as on Windows; the flags each start was given, without starting anything."""
    seen = []

    def init(self, *args, **kwargs):
        seen.append(kwargs.get("creationflags", 0))

    monkeypatch.setattr(launcher.platform, "system", lambda: "Windows")
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", NO_WINDOW, raising=False)
    monkeypatch.setattr(subprocess, "CREATE_NEW_CONSOLE", NEW_CONSOLE, raising=False)
    monkeypatch.setattr(subprocess, "DETACHED_PROCESS", DETACHED, raising=False)
    monkeypatch.setattr(subprocess.Popen, "__init__", init)
    monkeypatch.setattr(subprocess.Popen, "__del__", lambda self: None)
    return seen


def test_a_tool_starts_without_a_window_and_keeps_its_other_flags(started):
    launcher.hide_child_consoles()
    launcher.hide_child_consoles()                       # twice: wrapped once
    subprocess.Popen(["ffmpeg"])
    subprocess.Popen(["ffmpeg"], creationflags=NEW_GROUP)
    assert started == [NO_WINDOW, NO_WINDOW | NEW_GROUP]


def test_a_library_with_its_own_popen_is_covered(started):
    launcher.hide_child_consoles()

    class Theirs(subprocess.Popen):                      # yt-dlp and asyncio do this
        def __init__(self, args, **kw):
            super().__init__(args, **kw)

    Theirs(["ffprobe"])
    assert started == [NO_WINDOW]


@pytest.mark.parametrize("flag", [NEW_CONSOLE, DETACHED])
def test_a_caller_that_asked_for_its_own_console_gets_it(started, flag):
    launcher.hide_child_consoles()
    subprocess.Popen(["cmd"], creationflags=flag)
    assert started == [flag]


@pytest.mark.skipif(sys.platform == "win32", reason="the other platforms")
def test_nothing_changes_elsewhere():
    before = subprocess.Popen.__init__
    launcher.hide_child_consoles()
    assert subprocess.Popen.__init__ is before


def test_both_halves_of_the_packaged_app_do_it_first():
    """The tray and the backend child start here; everything else comes after."""
    tree = ast.parse(Path(launcher.__file__).read_text(encoding="utf-8"))
    main = next(n for n in tree.body if isinstance(n, ast.If) and "__main__" in ast.unparse(n.test))
    assert ast.unparse(main.body[0]) == "if FROZEN:\n    hide_child_consoles()"
