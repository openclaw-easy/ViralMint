# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""`python run.py` checks for what the app really runs.

It used to refuse to start without ImageMagick, which nothing in the app has
used since moviepy went, and said nothing about FFmpeg, which everything uses.
"""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def run(monkeypatch):
    # run.py changes the folder and sys.path on import; put both back after
    monkeypatch.chdir(ROOT)
    monkeypatch.syspath_prepend(str(ROOT))
    spec = importlib.util.spec_from_file_location("run_under_test", ROOT / "run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _only(monkeypatch, run, *present):
    monkeypatch.setattr(run.shutil, "which", lambda name: f"/bin/{name}" if name in present else None)


def test_ffmpeg_present(monkeypatch, capsys, run):
    _only(monkeypatch, run, "ffmpeg", "ffprobe")
    run.check_ffmpeg()
    assert "FFmpeg found" in capsys.readouterr().out


@pytest.mark.parametrize("system,command", [
    ("Darwin", "brew install ffmpeg"),
    ("Linux", "apt install ffmpeg"),
    ("Windows", "winget install Gyan.FFmpeg"),
    ("FreeBSD", "ffmpeg.org"),
])
def test_missing_ffmpeg_warns_with_the_command_and_still_starts(monkeypatch, capsys, run, system, command):
    _only(monkeypatch, run)
    monkeypatch.setattr(run.platform, "system", lambda: system)
    run.check_ffmpeg()                       # returns: a warning, never sys.exit
    out = capsys.readouterr().out
    assert "ffmpeg and ffprobe not found" in out
    assert command in out


def test_a_missing_ffprobe_is_named(monkeypatch, capsys, run):
    _only(monkeypatch, run, "ffmpeg")
    run.check_ffmpeg()
    assert "ffprobe not found" in capsys.readouterr().out


def test_startup_never_asks_for_imagemagick():
    assert "magick" not in (ROOT / "run.py").read_text(encoding="utf-8").lower()


@pytest.mark.parametrize("present,status", [
    (("ffmpeg", "ffprobe"), "ok"), (("ffmpeg",), "not_found"), ((), "not_found"),
])
async def test_system_health_reports_ffmpeg(monkeypatch, present, status):
    import shutil

    from backend.api.settings import get_health
    from backend.database import init_db
    await init_db()
    monkeypatch.setattr(shutil, "which", lambda name, *a, **k: f"/bin/{name}" if name in present else None)
    health = await get_health()
    assert health["ffmpeg"] == {"status": status}
    assert "imagemagick" not in health
