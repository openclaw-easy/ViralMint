# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""edge-tts is never an open range.

2026-12-02: the requirement read `edge-tts>=7.3.1`. edge-tts 7.4.0 to 7.4.2 came out on 2026-11-29/30 (a rework:
modules removed, retries inside the library, new error classes), and any fresh install took them unseen. The retry
rule matched the library's errors by exact class name, so under 7.4 a dropped connection failed the voice at once
instead of being tried again (tests/test_edge_tts_retry.py).

The free voice makes every first draft. A new edge-tts line is a decision with its own run against the real
service, never something an install picks up.
"""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def _spec(rel: str) -> str:
    for line in (REPO / rel).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^edge-tts\s*(.*)$", line, re.IGNORECASE)
        if m:
            return m.group(1).replace(" ", "")
    raise AssertionError(f"{rel} has no edge-tts requirement")


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(n) for n in text.split("."))


def test_edge_tts_has_a_floor_and_a_ceiling():
    spec = _spec("requirements.txt")
    floors = re.findall(r">=([0-9.]+)", spec)
    caps = re.findall(r"<(?!=)([0-9.]+)", spec)
    assert floors and _version(floors[0]) >= (7, 3, 1), spec     # 7.3 carries the Sec-MS-GEC v2 token
    assert caps, f"edge-tts must not be an open range: {spec}"
    # The cap sits on the line that was tested: at most one minor above the floor.
    floor, cap = _version(floors[0]), _version(caps[0])
    assert cap[0] == floor[0] and cap[1] <= floor[1] + 1, spec
