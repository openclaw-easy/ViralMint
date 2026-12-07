# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Every emoji the caption map can insert is drawn by the bundled emoji font:
a frame check saw "First" burn as a boxed keycap. Never a glyph libass would box."""
import re

from fontTools.ttLib import TTFont

from backend.services import caption_service as cs

_JOINERS = {0xFE0F, 0x200D}
_KEYCAP = re.compile("[0-9#*]️?⃣")


def test_no_keycap_emoji_in_the_map():
    assert not [w for w, e in cs.EMOJI_KEYWORDS.items() if _KEYCAP.search(e)]


def test_every_mapped_emoji_has_a_glyph_in_the_bundled_font():
    cmap = TTFont(str(cs.EMOJI_FONT_FILE)).getBestCmap()
    missing = {w: e for w, e in cs.EMOJI_KEYWORDS.items()
               if any(ord(ch) not in cmap for ch in e if ord(ch) not in _JOINERS)}
    assert not missing, missing
