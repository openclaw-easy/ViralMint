# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Shared test configuration — runs before any test module imports."""
import os
import tempfile
from pathlib import Path

from cryptography.fernet import Fernet

# ── The suite must never write into the developer's own database ────────────
#
# `backend.config._resolve_data_dir()` falls back to `Path.cwd()` when
# VIRALMINT_DATA_DIR is unset, and pytest runs from the repo root — the SAME
# cwd `python run.py` uses. So the whole suite shared one `./viralmint.db`
# with the running dev app: measured on this checkout, 2,335 untitled job rows
# and `generated_videos` rows pointing at `pytest-of-*` tmpdirs, which surface
# in the Library as tiles whose stream 403s (the path is outside STORAGE_ROOT).
#
# This must be set BEFORE any `backend.*` import, because DATA_DIR is resolved
# once at module import time. conftest.py is the earliest hook pytest offers.
# The on-demand plugin trees are large, read-only and expensive to install, so
# they are SYMLINKED into the isolated dir rather than isolated away —
# otherwise the tests that exercise an installed plugin silently skip on a
# machine that has it, and the isolation costs real local coverage.
#
# Set VIRALMINT_DATA_DIR yourself to opt out of all of this.
_READ_ONLY_PLUGIN_TREES = ("motion", "voxcpm", "whisper-cache", "models")

if not os.environ.get("VIRALMINT_DATA_DIR"):
    _dev_dir = Path.cwd()
    _tmp = Path(tempfile.mkdtemp(prefix="viralmint-tests-"))
    for _name in _READ_ONLY_PLUGIN_TREES:
        _src = _dev_dir / _name
        if _src.is_dir():
            try:
                (_tmp / _name).symlink_to(_src, target_is_directory=True)
            except OSError:  # a symlink is a convenience, never a requirement
                pass
    os.environ["VIRALMINT_DATA_DIR"] = str(_tmp)

# Generate a valid Fernet key for all tests
_TEST_KEY = Fernet.generate_key().decode()
os.environ.setdefault("ENCRYPTION_KEY", _TEST_KEY)


# ── Hermetic stock-search cache ────────────────────────────────────────────
#
# The Pexels searcher is cache-through (stock_search_cache, 24 h). Without
# isolation, searcher unit tests would write junk into the test data dir's
# cache and flake on cache HITS from earlier tests bypassing their HTTP mocks.
import pytest as _pytest_for_fixtures  # noqa: E402


@_pytest_for_fixtures.fixture(autouse=True)
def _isolate_stock_search_cache(tmp_path, monkeypatch):
    from backend.services import stock_search_cache
    monkeypatch.setattr(stock_search_cache, "_db_path", lambda: tmp_path / "stock_search_cache.db")


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "real_aselect: ask the installed ffmpeg whether its aselect cuts (no stand-in)")
    config.addinivalue_line(
        "markers", "real_speech_detector: transcribe() runs the real Silero speech detector (no stand-in)")


@_pytest_for_fixtures.fixture(autouse=True)
def _assume_a_working_aselect(request, monkeypatch):
    """Silence removal first asks whether the installed ffmpeg's `aselect` cuts at all
    (video_utils.ffmpeg_aselect_cuts: Ubuntu's ffmpeg 8.0.1 doesn't). Tests that build or
    fake the cut must not depend on the machine's ffmpeg, and the cached answer must not
    leak between tests (a test that fakes subprocess.run would otherwise cache a wrong
    one). Tests marked `real_aselect` get the real probe, with a fresh cache."""
    from backend.services import video_utils
    video_utils.reset_aselect_probe()
    if "real_aselect" not in request.keywords:
        monkeypatch.setattr(video_utils, "ffmpeg_aselect_cuts", lambda: True)
    yield
    video_utils.reset_aselect_probe()


@_pytest_for_fixtures.fixture(autouse=True)
def _speech_detector_is_unsure(request, monkeypatch):
    """whisper_service.transcribe asks the Silero speech detector first and skips the decode when it
    hears no speech (the default since 2026-12-07). Tests fake the model and feed it silent or
    synthetic files, expecting the fake to be called; an unsure detector (None) decodes exactly as
    before. Tests marked `real_speech_detector` get the real one."""
    if "real_speech_detector" in request.keywords:
        yield
        return
    from backend.services import whisper_service
    monkeypatch.setattr(whisper_service, "speech_check", lambda path: (None, False))
    yield
