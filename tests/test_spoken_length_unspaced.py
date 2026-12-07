# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Scripts written without spaces between words are measured per character.

Thai, Lao, Burmese and Khmer: a clause is one "word", so 124 Thai characters measured 1.2 s and a
Studio plan packed its scenes by that. The free voice speaks this Thai sentence in 9.2-10.2 s.
"""
from pathlib import Path

import pytest

from backend.services.tts_service import estimate_spoken_seconds

THAI = "วันนี้อากาศดีมาก เราจะไปเดินเล่นที่สวนสาธารณะและกินข้าวกลางวันด้วยกัน หลังจากนั้นเราจะไปดูหนังเรื่องใหม่ที่โรงภาพยนตร์ใกล้บ้าน"
REPO = Path(__file__).resolve().parent.parent


def test_scripts_without_spaces_between_words_are_measured_per_character():
    assert 8.5 <= estimate_spoken_seconds(THAI) <= 11
    for sample in ("ມື້ນີ້ອາກາດດີຫຼາຍ ພວກເຮົາຈະໄປຍ່າງຫຼິ້ນ", "ថ្ងៃនេះអាកាសធាតុល្អណាស់ យើងនឹងទៅដើរលេង", "ဒီနေ့ရာသီဥတုအရမ်းကောင်းတယ်"):
        chars = len("".join(sample.split()))
        assert estimate_spoken_seconds(sample) == pytest.approx(chars / 12.5, abs=0.06)
    # the others are untouched
    assert estimate_spoken_seconds("The quick brown fox jumps over the lazy dog today") == 4.0
    assert estimate_spoken_seconds("今天天气很好我们去公园散步") == 3.7
    assert estimate_spoken_seconds("Hello สวัสดี") == pytest.approx(1 / 2.5 + 6 / 12.5, abs=0.06)


def test_the_browser_length_rule_is_the_same_one():
    js = (REPO / "frontend/src/utils/spokenLength.js").read_text()
    assert "const UNSPACED_CHARS_PER_SEC = 12.5" in js and "\\u0e00-\\u0eff\\u1000-\\u109f\\u1780-\\u17ff" in js
