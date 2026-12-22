# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""OpenCC goes wherever Whisper goes.

whisper_service writes Mandarin transcripts in Simplified characters with opencc-python-reimplemented. A build
that ships faster-whisper without it transcribes as before but lets Traditional characters through (the import
fails, is logged once and the text is left alone), so the requirements must pin the converter exactly and the
frozen desktop must carry its tables.
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _spec(path: Path, name: str) -> str | None:
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(rf"^{re.escape(name)}\s*([<>=!~;\[].*)?$", line, re.IGNORECASE)
        if m:
            return (m.group(1) or "").replace(" ", "")
    return None


def test_requirements_install_faster_whisper_with_opencc_at_an_exact_version():
    req = REPO / "requirements.txt"
    assert _spec(req, "faster-whisper") is not None
    spec = _spec(req, "opencc-python-reimplemented")
    assert spec and spec.startswith("=="), spec


def test_never_the_cpp_binding_of_the_same_import_name():
    # Both install a top-level `opencc`; with both present one silently replaces the other.
    for p in REPO.glob("requirements*.txt"):
        assert _spec(p, "opencc") is None, p


def test_the_frozen_desktop_carries_the_tables():
    spec = (REPO / "desktop/scripts/viralmint.spec").read_text(encoding="utf-8")
    assert 'collect_data_files("opencc")' in spec and '"opencc"' in spec
    guard = (REPO / "desktop/scripts/check_frozen_data.py").read_text(encoding="utf-8")
    for rel in ("opencc/config/t2s.json", "opencc/dictionary/TSPhrases.txt", "opencc/dictionary/TSCharacters.txt"):
        assert rel in guard, rel
