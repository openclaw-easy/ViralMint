# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""The packaged app finds the ffmpeg and ffprobe it ships.

v1.4.1 shipped both and ran neither: ffmpeg sat under its versioned name in
imageio_ffmpeg/binaries, and nothing put a folder of the bundle on PATH. Every
cut failed on a machine without its own ffmpeg. The real proof is
desktop/scripts/smoke_ffmpeg.py, which every desktop build runs.
"""
import ast
import os
import shutil
import sys
from pathlib import Path

import pytest

import launcher

ROOT = Path(__file__).resolve().parents[1]


def _tool(folder: Path, name: str) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / (name + (".exe" if sys.platform == "win32" else ""))
    path.write_text("#!/bin/sh\n")
    path.chmod(0o755)
    return path


def test_the_bundles_own_tools_are_found_with_finders_path(monkeypatch, tmp_path):
    want = {n: _tool(tmp_path / "bin", n) for n in ("ffmpeg", "ffprobe")}
    monkeypatch.setenv("PATH", str(tmp_path / "nothing-here"))
    launcher.add_bundled_tools_to_path(tmp_path)
    assert {n: Path(shutil.which(n)) for n in want} == want


def test_the_bundles_copy_wins_and_the_users_path_stays(monkeypatch, tmp_path):
    other = _tool(tmp_path / "user", "ffmpeg").parent
    mine = _tool(tmp_path / "bin", "ffmpeg")
    monkeypatch.setenv("PATH", str(other))
    launcher.add_bundled_tools_to_path(tmp_path)
    launcher.add_bundled_tools_to_path(tmp_path)          # twice: not listed twice
    assert os.environ["PATH"].split(os.pathsep) == [str(mine.parent), str(other)]
    assert Path(shutil.which("ffmpeg")) == mine


@pytest.mark.parametrize("before", ["", None])
def test_an_empty_path_gains_no_empty_entry(monkeypatch, tmp_path, before):
    """An empty entry in PATH means the current folder."""
    if before is None:
        monkeypatch.delenv("PATH", raising=False)
    else:
        monkeypatch.setenv("PATH", before)
    launcher.add_bundled_tools_to_path(tmp_path)
    assert os.environ["PATH"] == str(tmp_path / "bin")


def test_the_backend_child_does_it_before_it_imports_the_backend():
    tree = ast.parse((ROOT / "launcher.py").read_text(encoding="utf-8"))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_run_backend_server")
    call = next(n.lineno for n in ast.walk(fn)
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "add_bundled_tools_to_path")
    backend = next(n.lineno for n in ast.walk(fn) if isinstance(n, ast.ImportFrom) and n.module == "backend.main")
    assert call < backend


def test_the_spec_and_the_build_put_both_in_bin_and_prove_it():
    spec = (ROOT / "desktop" / "scripts" / "viralmint.spec").read_text(encoding="utf-8")
    assert '(_ffmpeg_src, "bin"), (_ffprobe_src, "bin")' in spec
    gate = (ROOT / "desktop" / "scripts" / "check_frozen_data.py").read_text(encoding="utf-8")
    assert "bin/ffmpeg" in gate and "bin/ffprobe" in gate
    build = (ROOT / ".github" / "workflows" / "build-desktop.yml").read_text(encoding="utf-8")
    step = build.split("desktop/scripts/smoke_ffmpeg.py")[0].rsplit("- name:", 1)[1]
    assert "if:" not in step, "the ffmpeg check has to run on every platform"
