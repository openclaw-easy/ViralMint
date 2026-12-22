# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""
Word-by-word animated caption renderer.
Generates ASS (Advanced SubStation Alpha) subtitle files with per-word highlighting.
This is THE key visual feature for viral short-form content.
"""
import logging
import re
import subprocess
import sys
import asyncio
from pathlib import Path

from backend.config import settings
from backend.core.exceptions import VideoGenerationError
from backend.services import safe_zones
from backend.services.video_utils import encode_preset

logger = logging.getLogger(__name__)

# ── Auto Emoji Mapping ───────────────────────────────────────────────────────

EMOJI_KEYWORDS = {
    # Money/finance
    "money": "💰", "cash": "💵", "save": "💰", "invest": "📈",
    "rich": "🤑", "expensive": "💸", "budget": "📊", "profit": "💹",
    "dollar": "💵", "earn": "💰", "income": "💰", "cost": "💸",
    # Emotions
    "amazing": "🤩", "incredible": "😱", "love": "❤️", "hate": "😤",
    "happy": "😊", "sad": "😢", "angry": "😡", "surprised": "😲",
    "crazy": "🤪", "wow": "😮", "funny": "😂", "scary": "😨",
    "beautiful": "😍", "awesome": "🔥", "perfect": "👌",
    # Actions
    "subscribe": "🔔", "like": "👍", "share": "📤", "comment": "💬",
    "click": "👆", "watch": "👀", "listen": "👂", "learn": "📚",
    "stop": "🛑", "wait": "⏳", "think": "🤔", "remember": "💭",
    # Objects
    "phone": "📱", "computer": "💻", "food": "🍕", "house": "🏠",
    "car": "🚗", "book": "📖", "music": "🎵", "video": "🎬",
    "coffee": "☕", "water": "💧", "brain": "🧠", "heart": "❤️",
    # Concepts
    "time": "⏰", "secret": "🤫", "warning": "⚠️", "tip": "💡",
    "fire": "🔥", "growth": "📈", "success": "🏆", "fail": "❌",
    "number": "🔢", "first": "🥇", "new": "✨", "free": "🆓",
    "important": "‼️", "question": "❓", "idea": "💡", "goal": "🎯",
    "world": "🌍", "power": "⚡", "king": "👑", "game": "🎮",
    "mistake": "❌", "wrong": "❌", "right": "✅", "yes": "✅",
    "no": "❌", "best": "🏆", "worst": "👎", "top": "🔝",
}


def insert_emojis_into_words(words: list[dict], style: str = "moderate") -> list[dict]:
    """
    Insert emojis after matching keywords in word list.

    Styles:
    - "none": no emojis
    - "minimal": emoji every 4-5 keyword matches
    - "moderate": emoji every 2-3 keyword matches
    - "heavy": emoji on every keyword match

    Mutates word dicts in place (adds emoji to text field).
    """
    if style == "none":
        return words

    interval = {"minimal": 5, "moderate": 3, "heavy": 1}.get(style, 3)
    match_count = 0

    for w in words:
        text_lower = re.sub(r"[^a-z]", "", w["text"].lower())
        emoji = EMOJI_KEYWORDS.get(text_lower)
        if emoji:
            match_count += 1
            if match_count % interval == 0:
                w["text"] = w["text"] + " " + emoji

    return words


# ── Emoji glyphs in BURNED captions ───────────────────────────────────────────
#
# libass (FreeType) cannot draw colour-bitmap emoji fonts — Apple Color Emoji
# is `sbix`, Noto Color Emoji is `CBDT` — and its per-glyph fallback lands on
# exactly those on macOS/Linux, so every AutoEmoji burned as an empty box
# ("A video ▢ with 10"; AutoEmoji is ON by default via
# `caption_emoji_style="moderate"`). Windows' Segoe UI Emoji has outlines
# and may have drawn, but nothing guaranteed it.
#
# The fix ships ONE monochrome outline emoji font with the backend and makes
# every emoji run in an ASS event name it explicitly (`{\fnNoto Emoji}…`),
# with the font's folder handed to libass as `fontsdir=` (`ass_filter`). Same
# glyphs on all three OSes, no dependence on what the user has installed.
#
# caption_fonts/NotoEmoji-Bold.ttf = Google "Noto Emoji" (monochrome, SIL OFL
# 1.1 — see caption_fonts/OFL.txt; no Reserved Font Name), the static wght=700
# instance of google/fonts ofl/notoemoji/NotoEmoji[wght].ttf @ b979dba4
# (fontTools varLib.instancer, 885 KB vs 1.98 MB for the variable font).
#
# If the file is missing (a stripped build), emoji are NOT burned at all:
# `emojify_ass_text` drops them and `generate_captions_ass` skips AutoEmoji.
# Tofu is never the answer.
EMOJI_FONT_DIR = Path(__file__).resolve().parent / "caption_fonts"
EMOJI_FONT_FILE = EMOJI_FONT_DIR / "NotoEmoji-Bold.ttf"
EMOJI_FONT_NAME = "Noto Emoji"


def emoji_font_available() -> bool:
    return EMOJI_FONT_FILE.is_file()


# One emoji "run": keycap sequences (digit/#/* + FE0F? + U+20E3) as a unit so
# the base digit and its keycap never split across two fonts, then runs of
# pictographic code points plus their joiners/modifiers (VS16, ZWJ, tags).
# Ranges are the emoji-bearing blocks Noto Emoji covers; © ® ™ are left alone
# on purpose — the caption font draws those as text.
_EMOJI_CHARS = (
    "‼⁉ℹ↔-↙↩↪⌚⌛⌨⏏"
    "⏩-⏺Ⓜ▪▫▶◀◻-◾☀-➿"
    "⤴⤵⬅-⬇⬛⬜⭐⭕〰〽㊗㊙"
    "\U0001F000-\U0001FAFF"
)
_EMOJI_JOINERS = "️‍\U000E0020-\U000E007F"
_EMOJI_RUN_RE = re.compile(
    rf"[0-9#*]️?⃣"
    rf"|[{_EMOJI_CHARS}][{_EMOJI_CHARS}{_EMOJI_JOINERS}]*"
)


def emojify_ass_text(text: str, base_font: str) -> str:
    """Route every emoji run in (already brace-escaped) caption text to the
    bundled outline emoji font, switching back to `base_font` after it.

    Must run AFTER `_ass_safe` (it emits override blocks) and only at event
    emission — the line grouper's char budget measures the visible text.
    Without the bundled font the runs are removed instead, so a burn never
    carries a glyph libass would draw as a box.
    """
    if not text or not _EMOJI_RUN_RE.search(text):
        return text
    if not emoji_font_available():
        return " ".join(_EMOJI_RUN_RE.sub("", text).split())
    return _EMOJI_RUN_RE.sub(
        lambda m: f"{{\\fn{EMOJI_FONT_NAME}}}{m.group(0)}{{\\fn{base_font}}}", text,
    )


def ass_filter(ass_path: Path) -> str:
    """The `ass=` filter for burning a file this module wrote — with the
    bundled emoji font's folder as `fontsdir=` so `{\\fnNoto Emoji}` resolves.
    Both paths go through `ff_filter_path` (Windows drive colon)."""
    from backend.services.video_utils import ff_filter_path
    f = f"ass={ff_filter_path(Path(ass_path).resolve())}"
    if emoji_font_available():
        f += f":fontsdir={ff_filter_path(EMOJI_FONT_DIR)}"
    return f

# ── Caption Style Presets ──────────────────────────────────────────────────────

# Style names that mean "don't burn captions at all".
#
# `generate_captions_ass` falls back to the "viral" preset for ANY unknown
# style name (a deliberate never-crash default), so a caller that forwards
# "none" straight through gets fully-burned viral captions instead of a bare
# clip. Every caller that exposes a "no captions" choice MUST check this
# BEFORE reaching the ASS builder. Bug: Clip Studio's "none" chip burned
# viral subtitles onto every extracted clip.
CAPTIONS_OFF = frozenset({"none", "off", "disabled"})


def captions_disabled(style: str | None) -> bool:
    """True when `style` is a "no captions" sentinel (see CAPTIONS_OFF).

    `None` / empty is NOT disabled — those mean "caller didn't specify",
    and existing callers normalize them to their own default.
    """
    return (style or "").strip().lower() in CAPTIONS_OFF


# Caption styles. Note on positioning:
# - `alignment` is ASS numpad: 1=bot-L, 2=bot-C, 3=bot-R, 5=mid-C, 8=top-C, etc.
#   ALL "active" styles use alignment=2 (bottom-center) so margin_v actually
#   pushes the text up from the bottom edge — that's how libass interprets it.
#   alignment=5 (mid-center) ignores margin_v and pins to the literal center
#   of the frame, which looked like a placement bug on every video.
# - margin_v_portrait / margin_v_landscape — pixel offset from the BOTTOM edge,
#   different per aspect ratio because absolute pixels don't translate. A
#   1920-tall portrait at 480px-from-bottom puts text at ~75% screen height
#   (the lower-third TikTok zone); the same 480px on a 1080-tall landscape
#   would land in the upper half. _build_ass_header picks the right one.
# - A single `margin_v` field is kept on every style as a fallback (and for
#   custom styles loaded from the DB, which only ship that one field) — it's
#   used when the dual portrait/landscape fields aren't set.
CAPTION_STYLES = {
    "viral": {
        "font": "Arial Bold",
        "font_size_portrait": 56,
        "font_size_landscape": 42,
        "primary_color": "&H00FFFFFF",       # white (ASS uses BGR, &HBBGGRR)
        "highlight_color": "&H0000FFFF",     # yellow
        "outline_color": "&H00000000",       # black
        "outline_width": 3,
        "shadow_depth": 1,
        "alignment": 2,                      # bottom-center (was 5 = literal middle, broken)
        "margin_v": 80,                      # fallback for DB/custom styles
        "margin_v_portrait": 480,            # text bottom ≈ 75% down on 1920px frame (lower-third)
        "margin_v_landscape": 120,           # text bottom ≈ 89% down on 1080px frame
        "words_per_group": 6,
    },
    "classic": {
        "font": "Arial",
        "font_size_portrait": 42,
        "font_size_landscape": 32,
        "primary_color": "&H00FFFFFF",
        "highlight_color": "&H00FFFFFF",     # no highlight
        "outline_color": "&H00000000",
        "outline_width": 2,
        "shadow_depth": 0,
        "alignment": 2,                      # bottom-center
        "margin_v": 40,
        "margin_v_portrait": 100,            # near-bottom subtitle position
        "margin_v_landscape": 50,
        "words_per_group": 8,
    },
    "bold": {
        "font": "Impact",
        "font_size_portrait": 64,
        "font_size_landscape": 48,
        "primary_color": "&H00FFFFFF",
        "highlight_color": "&H0000FF00",     # green
        "outline_color": "&H00000000",
        "outline_width": 4,
        "shadow_depth": 2,
        "alignment": 2,                      # was 5 = literal middle, broken
        "margin_v": 60,
        "margin_v_portrait": 460,            # lower-third for big animated callouts
        "margin_v_landscape": 110,
        "words_per_group": 4,
    },
    "brainrot": {
        # Big, centered, 1–2 words at a time — the recognizable gameplay-overlay
        # TikTok look. Bottom-anchored (alignment 2) with a large margin_v so the
        # text sits near the vertical CENTER on a 1920px frame (alignment 5 is
        # broken in our renderer, same as the other styles note).
        "font": "Impact",
        "font_size_portrait": 84,
        "font_size_landscape": 60,
        "primary_color": "&H00FFFFFF",       # white
        "highlight_color": "&H0000FFFF",     # yellow (ASS BGR)
        "outline_color": "&H00000000",       # black
        "outline_width": 6,
        "shadow_depth": 3,
        "alignment": 2,
        "margin_v": 300,
        "margin_v_portrait": 840,            # ≈ vertical center on a 1920px frame
        "margin_v_landscape": 300,
        "words_per_group": 2,
    },
    "neon": {
        "font": "Arial Bold",
        "font_size_portrait": 58,
        "font_size_landscape": 44,
        "primary_color": "&H00FFAAFF",       # pink/magenta
        "highlight_color": "&H0000FFFF",     # cyan
        "outline_color": "&H00330033",       # dark purple outline
        "outline_width": 3,
        "shadow_depth": 2,
        "alignment": 2,                      # was 5 = literal middle, broken
        "margin_v": 70,
        "margin_v_portrait": 460,
        "margin_v_landscape": 110,
        "words_per_group": 6,
    },
    "minimal": {
        "font": "Arial",
        "font_size_portrait": 40,
        "font_size_landscape": 30,
        "primary_color": "&H00FFFFFF",       # white
        "highlight_color": "&H00FFFFFF",     # no highlight
        "outline_color": "&H00333333",       # subtle gray outline
        "outline_width": 1,
        "shadow_depth": 0,
        "alignment": 2,                      # bottom-center
        "margin_v": 30,
        "margin_v_portrait": 80,             # very bottom — minimal is supposed to feel subtle
        "margin_v_landscape": 40,
        "words_per_group": 10,               # long phrases
    },
    "karaoke": {
        "font": "Arial Bold",
        "font_size_portrait": 52,
        "font_size_landscape": 40,
        "primary_color": "&H00AAAAAA",       # gray (unspoken)
        "highlight_color": "&H0000FFFF",     # yellow (spoken)
        "outline_color": "&H00000000",
        "outline_width": 3,
        "shadow_depth": 1,
        "alignment": 2,                      # bottom-center
        "margin_v": 50,
        "margin_v_portrait": 140,
        "margin_v_landscape": 70,
        "words_per_group": 7,
    },
    "glow": {
        "font": "Arial Bold",
        "font_size_portrait": 60,
        "font_size_landscape": 46,
        "primary_color": "&H00FFFFFF",       # white
        "highlight_color": "&H0066CCFF",     # orange-gold
        "outline_color": "&H000066CC",       # dark orange outline
        "outline_width": 4,
        "shadow_depth": 3,
        "alignment": 2,                      # was 5 = literal middle, broken
        "margin_v": 75,
        "margin_v_portrait": 470,
        "margin_v_landscape": 115,
        "words_per_group": 6,
    },
    # ── Themed look pack ─────────────────────────────────────────────────────
    # Named looks. Fonts stick to cross-platform system families (Arial Black /
    # Georgia / Verdana ship on macOS + Windows; Linux resolves close metrics
    # via fontconfig) — resolve_caption_font still swaps in script-aware fonts
    # for CJK etc.
    "urban": {
        # Bold street look: heavy black-outlined white with a hot-orange pop.
        "font": "Arial Black",
        "font_size_portrait": 62,
        "font_size_landscape": 46,
        "primary_color": "&H00FFFFFF",       # white
        "highlight_color": "&H00008CFF",     # hot orange (RGB 255,140,0)
        "outline_color": "&H00000000",       # hard black
        "outline_width": 5,
        "shadow_depth": 0,
        "alignment": 2,
        "margin_v": 115,
        "margin_v_portrait": 470,
        "margin_v_landscape": 115,
        "words_per_group": 3,
    },
    "warm": {
        # Cozy lifestyle look: cream text, amber highlight, soft brown edge.
        "font": "Georgia",
        "font_size_portrait": 54,
        "font_size_landscape": 40,
        "primary_color": "&H00E1F5FF",       # cream (RGB 255,245,225)
        "highlight_color": "&H0078C8FF",     # amber (RGB 255,200,120)
        "outline_color": "&H000A1E3C",       # deep warm brown (RGB 60,30,10)
        "outline_width": 3,
        "shadow_depth": 2,
        "alignment": 2,
        "margin_v": 110,
        "margin_v_portrait": 460,
        "margin_v_landscape": 110,
        "words_per_group": 5,
    },
    "mono": {
        # Monochrome editorial look: zero saturation, thin edge, calm pacing.
        "font": "Verdana",
        "font_size_portrait": 50,
        "font_size_landscape": 38,
        "primary_color": "&H00FFFFFF",       # white
        "highlight_color": "&H00C8C8C8",     # light gray (RGB 200,200,200)
        "outline_color": "&H00141414",       # near-black
        "outline_width": 2,
        "shadow_depth": 1,
        "alignment": 2,
        "margin_v": 105,
        "margin_v_portrait": 450,
        "margin_v_landscape": 105,
        "words_per_group": 5,
    },
}


# ── Script-aware font fallback ────────────────────────────────────────────────
#
# Every built-in style pins a Latin display font (Arial Bold / Impact). libass
# does NOT glyph-fallback per character the way a browser does, so any script
# those fonts lack — Chinese/Japanese/Korean, Arabic, Thai, … — renders as
# tofu boxes (□□□□) burned permanently into the video. When the caption text
# contains such a script, swap the style's font for a platform system font that
# covers it. These fonts also cover Latin, so mixed-language text stays
# readable; pure-Latin (and Cyrillic/Greek, which Arial covers) keeps the
# style's designed font.

# Ordered — first match wins. Kana before Han (Japanese text contains Han, so
# kana is the discriminator); Hangul before Han for the same reason.
_SCRIPT_RANGES: list[tuple[str, tuple[tuple[int, int], ...]]] = [
    ("kana", ((0x3040, 0x30FF), (0x31F0, 0x31FF))),
    ("hangul", ((0xAC00, 0xD7AF), (0x1100, 0x11FF), (0x3130, 0x318F))),
    ("han", ((0x4E00, 0x9FFF), (0x3400, 0x4DBF), (0xF900, 0xFAFF))),
    ("arabic", ((0x0600, 0x06FF), (0x0750, 0x077F), (0x08A0, 0x08FF))),
    ("hebrew", ((0x0590, 0x05FF),)),
    ("devanagari", ((0x0900, 0x097F),)),
    ("thai", ((0x0E00, 0x0E7F),)),
]

# System fonts guaranteed (macOS/Windows) or conventional (Linux: Noto via
# fonts-noto-cjk etc.) per platform. libass resolves the name via CoreText /
# DirectWrite / fontconfig at burn time.
_SCRIPT_FONTS: dict[str, dict[str, str]] = {
    "darwin": {
        # Not "PingFang SC": current macOS ships it as a system asset that
        # fontconfig (libass's font lookup in ffmpeg) can't see, so every
        # Chinese caption burned as tofu boxes. Hiragino Sans GB is a regular
        # system font with Simplified Chinese, Japanese and Korean coverage.
        "han": "Hiragino Sans GB", "kana": "Hiragino Sans", "hangul": "Apple SD Gothic Neo",
        "arabic": "Geeza Pro", "hebrew": "Arial Hebrew",
        "devanagari": "Kohinoor Devanagari", "thai": "Thonburi",
    },
    "win32": {
        "han": "Microsoft YaHei", "kana": "Yu Gothic UI", "hangul": "Malgun Gothic",
        "arabic": "Segoe UI", "hebrew": "Segoe UI",
        "devanagari": "Nirmala UI", "thai": "Leelawadee UI",
    },
    "linux": {
        "han": "Noto Sans CJK SC", "kana": "Noto Sans CJK JP", "hangul": "Noto Sans CJK KR",
        "arabic": "Noto Sans Arabic", "hebrew": "Noto Sans Hebrew",
        "devanagari": "Noto Sans Devanagari", "thai": "Noto Sans Thai",
    },
}


def detect_non_latin_script(text: str) -> str | None:
    """Return the first non-Latin script (per _SCRIPT_RANGES order) present in
    `text`, or None when the default Latin fonts can render everything."""
    if not text:
        return None
    present: set[str] = set()
    for ch in text:
        cp = ord(ch)
        if cp < 0x0370:  # Latin / Latin-1 / extended — Arial territory
            continue
        for name, ranges in _SCRIPT_RANGES:
            if any(lo <= cp <= hi for lo, hi in ranges):
                present.add(name)
                break
    for name, _ in _SCRIPT_RANGES:  # honor priority order (kana > han, …)
        if name in present:
            return name
    return None


def resolve_caption_font(preferred_font: str, text: str) -> str:
    """The style's designed font, unless `text` needs a script it can't render —
    then a platform system font with coverage for that script."""
    script = detect_non_latin_script(text)
    if not script:
        return preferred_font
    platform = sys.platform if sys.platform in _SCRIPT_FONTS else "linux"
    font = _SCRIPT_FONTS[platform].get(script, preferred_font)
    if font != preferred_font:
        logger.info(
            "Caption text contains %s script — overriding font %r → %r",
            script, preferred_font, font,
        )
    return font


_CJK_SCRIPT_NAMES = {"kana", "hangul", "han"}


def _cjk_char_count(text: str) -> int:
    ranges = [
        r for name, rs in _SCRIPT_RANGES if name in _CJK_SCRIPT_NAMES for r in rs
    ]
    return sum(1 for ch in text if any(lo <= ord(ch) <= hi for lo, hi in ranges))


def align_script_to_segments(script: str, segments: list[dict]) -> list[dict]:
    """Replace ASR-recognized caption text with the KNOWN narration script,
    keeping Whisper's word timings.

    The pipeline synthesizes the script to audio, then Whisper re-transcribes
    that audio purely to obtain word TIMESTAMPS — but the captions displayed
    Whisper's recognized text. For Chinese that text is riddled with homophone
    substitutions (observed live: 崇祯→重真, 勤政→情政, 印制→硬质, 读客→独克),
    so viewers saw wrong characters for a script we had verbatim. Char-level
    sequence alignment maps the true script onto the timed ASR words: each word
    keeps its start/end, only its text is corrected. Script punctuation survives
    too, which also improves the phrase-aware line grouping.

    Scope + safety:
    - CJK-dominant scripts align char by char (below). Every other script
      aligns WORD by word (`_align_latin_words`) — Latin ASR of our own TTS is
      good but not perfect ("Did you know" was captioned "Did you pay?" on a
      real render), and char-level alignment would split words.
    - Fail-open: if overall similarity < 0.5 (audio doesn't actually match
      the script — shouldn't happen for our own TTS) the original segments
      are returned untouched.
    """
    import difflib

    if not script or not segments:
        return segments

    # CJK-dominant gate.
    stripped = "".join(script.split())
    cjk = _cjk_char_count(stripped)
    if not stripped:
        return segments
    if cjk < len(stripped) * 0.5:
        return _align_latin_words(script, segments)

    # Flatten timed words; remember (segment_idx, word_idx) per flat index.
    flat: list[dict] = []
    for si, seg in enumerate(segments):
        for w in seg.get("words") or []:
            text = (w.get("word") or w.get("text") or "")
            if text.strip():
                flat.append({"seg": si, "text": text, "start": w.get("start"), "end": w.get("end")})
    if not flat:
        return segments

    # Char streams (whitespace stripped) with a char→flat-word-index map.
    asr_chars: list[str] = []
    asr_char_word: list[int] = []
    for wi, w in enumerate(flat):
        for ch in w["text"]:
            if not ch.isspace():
                asr_chars.append(ch)
                asr_char_word.append(wi)
    script_chars = [ch for ch in script if not ch.isspace()]
    if not asr_chars or not script_chars:
        return segments

    # Compared in Simplified characters, one for one (whisper_service.fold_for_compare): Whisper writes
    # Mandarin in Simplified, and a script typed in Traditional must still match it. Indexes stay the
    # same, so the captions below are built from the script's OWN characters.
    from backend.services.whisper_service import fold_tokens_for_compare
    sm = difflib.SequenceMatcher(a=fold_tokens_for_compare(asr_chars), b=fold_tokens_for_compare(script_chars),
                                 autojunk=False)
    if sm.ratio() < 0.5:
        logger.warning(
            "Caption script alignment skipped — ASR/script similarity %.2f too low",
            sm.ratio(),
        )
        return segments

    # Distribute the true script chars into per-word buffers.
    buffers: dict[int, list[str]] = {wi: [] for wi in range(len(flat))}
    last_word = 0
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for off in range(i2 - i1):
                wi = asr_char_word[i1 + off]
                buffers[wi].append(script_chars[j1 + off])
                last_word = wi
        elif tag == "replace":
            a_span, b_span = i2 - i1, j2 - j1
            for off in range(b_span):
                a_off = min(a_span - 1, int(off * a_span / b_span))
                wi = asr_char_word[i1 + a_off]
                buffers[wi].append(script_chars[j1 + off])
                last_word = wi
        elif tag == "insert":
            # Script chars the ASR missed (typically punctuation) — attach to
            # the previous word so sentence breaks land where they belong.
            buffers[last_word].extend(script_chars[j1:j2])
        # "delete": ASR hallucinated chars — contribute nothing.

    # Rebuild segments with corrected words (empty words dropped).
    out: list[dict] = []
    words_by_seg: dict[int, list[dict]] = {}
    for wi, w in enumerate(flat):
        text = "".join(buffers[wi])
        if not text:
            continue
        words_by_seg.setdefault(w["seg"], []).append(
            {"word": text, "start": w["start"], "end": w["end"]},
        )
    for si, seg in enumerate(segments):
        words = words_by_seg.get(si, [])
        if not words:
            # Segments Whisper returned WITHOUT word timestamps never entered
            # the alignment — pass them through untouched rather than dropping
            # them (a dropped segment is a silent caption gap). Segments whose
            # words were all consumed by the alignment (ASR hallucinations)
            # are legitimately dropped.
            if not (seg.get("words") or []):
                out.append(seg)
            continue
        out.append({
            **seg,
            "text": "".join(w["word"] for w in words),
            "words": words,
        })
    logger.info(
        "Caption text realigned to the true script (%d chars, similarity %.2f)",
        len(script_chars), sm.ratio(),
    )
    return out or segments


_WORD_KEY_RE = re.compile(r"[^\w']+", re.UNICODE)


def _word_key(text: str) -> str:
    """A word's comparison form: lowercase, punctuation stripped."""
    return _WORD_KEY_RE.sub("", text.lower())


def _align_latin_words(script: str, segments: list[dict]) -> list[dict]:
    """Word-level twin of the CJK char alignment: each timed ASR word takes
    the script's word(s) it was heard as, keeping Whisper's timing.

    - equal / one-for-one replace: the script word replaces the ASR word.
    - ASR split one script word ("thirty seconds" for "30s"): the script word
      spans the ASR words' time.
    - ASR merged script words ("icecream" for "ice cream"): the ASR word's
      time is shared evenly between them.
    - a script word the ASR missed shares the previous word's time (or the
      next one's at the very start) — it is never dropped from the captions.
    - ASR words with no script counterpart contribute nothing.
    Fail-open below 0.5 word similarity, like the CJK path.
    """
    import difflib

    flat: list[dict] = []
    for si, seg in enumerate(segments):
        for w in seg.get("words") or []:
            text = (w.get("word") or w.get("text") or "")
            if text.strip() and w.get("start") is not None and w.get("end") is not None:
                flat.append({"seg": si, "start": float(w["start"]), "end": float(w["end"]),
                             "key": _word_key(text)})
    # A token with no letters or digits ("—", "🔥", "...") is never heard, so it
    # can't be matched: it rides with the word before it (or after, at the start).
    tokens: list[str] = []
    lead = ""
    for t in script.split():
        if not _word_key(t):
            if tokens:
                tokens[-1] = f"{tokens[-1]} {t}"
            else:
                lead = f"{lead}{t} "
            continue
        tokens.append(lead + t)
        lead = ""
    if not flat or not tokens:
        return segments
    sm = difflib.SequenceMatcher(a=[w["key"] for w in flat], b=[_word_key(t) for t in tokens],
                                 autojunk=False)
    if sm.ratio() < 0.5:
        logger.warning("Caption script alignment skipped — ASR/script word similarity %.2f too low",
                       sm.ratio())
        return segments

    out_words: list[dict] = []          # {seg, start, end, word}
    pending: list[str] = []             # script words before the first timed word

    def share(seg: int, start: float, end: float, words: list[str]) -> None:
        step = (end - start) / len(words)
        for k, t in enumerate(words):
            out_words.append({"seg": seg, "start": round(start + k * step, 3),
                              "end": round(end if k == len(words) - 1 else start + (k + 1) * step, 3),
                              "word": t})

    def emit(seg: int, start: float, end: float, words: list[str]) -> None:
        nonlocal pending
        share(seg, start, end, pending + words)
        pending = []

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag in ("equal", "replace"):
            a, b = i2 - i1, j2 - j1
            if b >= a:      # each ASR word carries one or more script words
                for k in range(a):
                    w = flat[i1 + k]
                    emit(w["seg"], w["start"], w["end"],
                         tokens[j1 + k * b // a: j1 + (k + 1) * b // a])
            else:           # each script word spans one or more ASR words
                for k in range(b):
                    first, last = flat[i1 + k * a // b], flat[i1 + (k + 1) * a // b - 1]
                    emit(first["seg"], first["start"], last["end"], [tokens[j1 + k]])
        elif tag == "insert":
            missed = tokens[j1:j2]
            if not out_words:
                pending.extend(missed)
                continue
            prev = out_words.pop()
            share(prev["seg"], prev["start"], prev["end"], [prev["word"], *missed])
        # "delete": ASR words with no script counterpart contribute nothing.

    words_by_seg: dict[int, list[dict]] = {}
    for w in out_words:
        words_by_seg.setdefault(w["seg"], []).append(
            {"word": " " + w["word"], "start": w["start"], "end": w["end"]})
    out: list[dict] = []
    for si, seg in enumerate(segments):
        words = words_by_seg.get(si, [])
        if not words:
            if not (seg.get("words") or []):
                out.append(seg)         # never aligned (no word timings) — keep it
            continue
        out.append({**seg, "text": "".join(w["word"] for w in words).strip(), "words": words})
    logger.info("Caption text realigned to the true script (%d words, similarity %.2f)",
                len(tokens), sm.ratio())
    return out or segments


# ── Sanitising a style that came out of a language model ────────────────────
#
# The ASS `Style:` line is COMMA-DELIMITED and one-per-line:
#
#   Style: Default,{font},{size},{primary},&H000000FF,{outline},...
#
# so a comma or a newline inside any interpolated field silently shifts every
# field after it — libass reads the next fragment as Fontsize, gets 0, and the
# burn produces captions that are invisible or unstyled. ffmpeg still exits 0
# and the clip still reports "applied": a broken artifact, reported as a good
# one.
#
# The values reaching that line come from `CaptionStyle` rows, and those rows
# are written from MODEL OUTPUT by the AI style generator in api/captions.py,
# which clamps every numeric field and validates none of the strings. The two
# plausible slips are a CSS-style stack ("Arial Bold, Helvetica") and a web
# colour ("#FFFFFF") instead of ASS's &HBBGGRR.
#
# Sanitising HERE rather than at the write endpoint is deliberate: this is the
# one choke point every style — the Default line, the Hook line and the
# per-word override tags — passes through (derive, don't duplicate), and it repairs rows that
# were written before this existed.
_ASS_COLOUR_RE = re.compile(r"^&H[0-9A-Fa-f]{2,8}$")
_HEX_COLOUR_RE = re.compile(r"^#?([0-9A-Fa-f]{6})$")


def _ass_font_name(value: str | None, default: str = "Arial Bold") -> str:
    """One comma-free, single-line font name for a Style: line.

    A CSS-style stack degrades to its first family rather than being rejected —
    that is what the author meant, and libass takes one name.
    """
    if not isinstance(value, str) or not value.strip():
        return default
    name = value.split(",")[0]                      # first family only
    name = " ".join(name.split())                   # collapse newlines/tabs
    name = name.replace("{", "").replace("}", "")   # override-block chars
    return name.strip() or default


def _ass_colour(value: str | None, default: str) -> str:
    """An ASS &HBBGGRR / &HAABBGGRR colour, or `default`.

    `#RRGGBB` is CONVERTED rather than dropped — a model emitting web hex is
    expressing a real colour, and silently substituting white would be a worse
    answer than honouring it in the right byte order.
    """
    if not isinstance(value, str):
        return default
    v = value.strip()
    if _ASS_COLOUR_RE.match(v):
        return v
    m = _HEX_COLOUR_RE.match(v)
    if m:
        rr, gg, bb = m.group(1)[0:2], m.group(1)[2:4], m.group(1)[4:6]
        return f"&H00{bb}{gg}{rr}".upper()
    logger.warning(
        "Caption style carried an unusable colour %r — falling back to %s",
        value, default,
    )
    return default


async def style_id_known(style_id: str | None, *, allow_off: bool = False) -> bool:
    """True when `style_id` renders as ITSELF: a built-in preset or a saved
    custom preset (a CaptionStyle row).

    The ASS builder falls back to "viral" for anything else — a deliberate
    never-crash default at render time, which makes it the WRITERS' job to
    refuse an unknown id up front. Otherwise a typo, or a preset deleted since
    the page loaded, is accepted and quietly renders as something the user
    didn't pick. `allow_off` admits the "no captions" sentinels (CAPTIONS_OFF)
    on the routes that honour them.
    """
    sid = (style_id or "").strip()
    if not sid:
        return False
    if allow_off and captions_disabled(sid):
        return True
    if sid in CAPTION_STYLES:
        return True
    try:
        from sqlalchemy import select
        from backend.database import AsyncSessionLocal
        from backend.models.caption_style import CaptionStyle
        async with AsyncSessionLocal() as db:
            row = await db.execute(select(CaptionStyle.id).where(CaptionStyle.id == sid))
            return row.scalar_one_or_none() is not None
    except Exception:  # noqa: BLE001
        # A DB hiccup must not reject a real preset with "unknown style" — the
        # renderer still falls back safely if it really is gone.
        logger.warning("caption style lookup failed for %r", sid, exc_info=True)
        return True


def unknown_style_message(style_id: str | None) -> str:
    built_in = ", ".join(k for k in CAPTION_STYLES if k != "brainrot")
    return (f"Unknown caption style {style_id!r}. Use a built-in style ({built_in}) "
            "or the id of a saved custom style (GET /api/captions/styles).")


async def _load_custom_style(style_id: str) -> dict | None:
    """Load a custom caption style from the database by ID."""
    try:
        from backend.database import AsyncSessionLocal
        from backend.models.caption_style import CaptionStyle
        from sqlalchemy import select
        async with AsyncSessionLocal() as db:
            result = await db.execute(select(CaptionStyle).where(CaptionStyle.id == style_id))
            s = result.scalar_one_or_none()
            if s:
                return {
                    "font": _ass_font_name(s.font),
                    "font_size_portrait": s.font_size_portrait,
                    "font_size_landscape": s.font_size_landscape,
                    "primary_color": _ass_colour(s.primary_color, "&H00FFFFFF"),
                    "highlight_color": _ass_colour(s.highlight_color, "&H0000FFFF"),
                    "outline_color": _ass_colour(s.outline_color, "&H00000000"),
                    "outline_width": s.outline_width,
                    "shadow_depth": s.shadow_depth,
                    "alignment": s.alignment,
                    "margin_v": s.margin_v,
                    "words_per_group": s.words_per_group,
                }
    except Exception as e:
        logger.warning(f"Failed to load custom caption style {style_id}: {e}")
    return None


def _format_ass_time(seconds: float) -> str:
    """Convert seconds to ASS time format: H:MM:SS.cc"""
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    cs = int((seconds % 1) * 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _build_ass_header(
    style_config: dict,
    aspect_ratio: str,
    resolution: tuple[int, int],
    include_hook_style: bool = False,
    platform: str | None = None,
    respect_safe_zone: bool = True,
) -> str:
    """Build ASS file header with style definitions.

    When include_hook_style is True, appends a `Style: Hook` entry used by
    the hook-line overlay (see `_build_hook_event`).

    Margins are raised, never lowered, to clear the destination platform's UI
    (see `safe_zones`). `platform` narrows the zone when the caller knows
    where the video is going; `respect_safe_zone=False` opts out entirely for
    a caller that genuinely wants text in the chrome band.
    """
    style = style_config
    width, height = resolution
    is_portrait = aspect_ratio == "9:16"

    font_size = style["font_size_portrait"] if is_portrait else style["font_size_landscape"]

    # Pick portrait or landscape margin_v. Built-in styles (CAPTION_STYLES)
    # ship with both; custom styles loaded from the DB only have a single
    # `margin_v` — fall back to it. Final fallback (80) covers the unlikely
    # case where a custom style is missing all three.
    margin_v_key = "margin_v_portrait" if is_portrait else "margin_v_landscape"
    margin_v = style.get(margin_v_key) or style.get("margin_v") or 80

    # Platform safe zone. A FLOOR, not a setting: a style that already clears
    # the chrome is left exactly where its designer put it, and only the ones
    # that would be burned underneath the app's own UI move — by the minimum
    # distance needed. Custom styles from the DB go through the same floor,
    # including AI-generated ones, which is where an unreviewed low margin is
    # most likely to come from.
    #
    # `pad` is the outline + shadow: libass draws both OUTSIDE the text box,
    # so the visible bottom of the glyphs sits below MarginV.
    if respect_safe_zone:
        pad = int(style.get("outline_width", 0) or 0) + int(style.get("shadow_depth", 0) or 0)
        margin_v = max(margin_v, safe_zones.min_margin_v(aspect_ratio, height, platform, pad))

    # Hook style: top-center, bold, big, white with thick black outline. Sized
    # ~2.2x caption font so it reads as the scroll-stopper even on bright
    # backgrounds. Alignment=8 is top-center in ASS numbering.
    hook_size = hook_font_size(style, aspect_ratio)
    # Alignment=8 makes this a TOP margin, so it clears the status bar / tab
    # row rather than the bottom chrome.
    hook_margin_v = 200 if aspect_ratio == "9:16" else 80
    if respect_safe_zone:
        hook_margin_v = max(hook_margin_v, safe_zones.min_margin_top(aspect_ratio, height, platform, 6))
    hook_style_line = (
        f"Style: Hook,{style['font']},{hook_size},&H00FFFFFF,&H000000FF,"
        f"&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,6,2,8,40,40,{hook_margin_v},1\n"
    ) if include_hook_style else ""

    return f"""[Script Info]
Title: ViralMint Captions
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
YCbCr Matrix: TV.709
PlayResX: {width}
PlayResY: {height}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{style['font']},{font_size},{style['primary_color']},&H000000FF,{style['outline_color']},&H80000000,-1,0,0,0,100,100,0,0,1,{style['outline_width']},{style['shadow_depth']},{style['alignment']},20,20,{margin_v},1
{hook_style_line}
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


_HOOK_MAX_CHARS = 80


def _sanitize_hook_text(raw: str) -> str:
    """Prepare hook text for safe ASS embedding: escape braces, collapse
    whitespace, truncate at the last word boundary with ellipsis when over
    the cap."""
    if not raw:
        return ""
    text = raw.strip().replace("{", "(").replace("}", ")")
    text = " ".join(text.split())  # collapse whitespace, including newlines
    if len(text) <= _HOOK_MAX_CHARS:
        return text
    cap = _HOOK_MAX_CHARS - 1  # leave room for ellipsis
    cut = text.rfind(" ", 0, cap)
    if cut < int(cap * 0.6):  # no reasonable word boundary — hard-cut
        cut = cap
    return text[:cut].rstrip(" ,;:.") + "…"


def hook_font_size(style: dict, aspect_ratio: str) -> int:
    """The opening title's font size — one formula for the header's Hook style
    and the line-capacity wrap below (~2.2x the caption size)."""
    font_size = style["font_size_portrait"] if aspect_ratio == "9:16" else style["font_size_landscape"]
    return int(font_size * 2.2)


def _is_wide(ch: str) -> bool:
    """A full-width (CJK / kana / hangul / full-width form) character."""
    o = ord(ch)
    return (0x2E80 <= o <= 0x9FFF or 0xAC00 <= o <= 0xD7AF or 0xF900 <= o <= 0xFAFF
            or 0xFF00 <= o <= 0xFFEF or 0x3000 <= o <= 0x303F)


def _wrap_spaceless_title(text: str, capacity_em: float) -> str:
    """Hard-break (ASS `\\N`) a title's space-free runs that are wider than the
    frame. libass wraps only at spaces, so a Chinese/Japanese title — the auto
    title of a CJK script is its whole first clause — burned as ONE line at the
    title size and ran off both edges. Latin text keeps wrapping at its spaces;
    widths are estimated (wide glyph ≈ 1 em, others ≈ 0.55 em)."""
    if capacity_em <= 0 or not any(_is_wide(c) for c in text):
        return text
    out: list[str] = []
    run = 0.0
    for ch in text:
        if ch == " ":
            run = 0.0
            out.append(ch)
            continue
        w = 1.0 if _is_wide(ch) else 0.55
        if run + w > capacity_em and run > 0:
            out.append("\\N")
            run = 0.0
        out.append(ch)
        run += w
    return "".join(out)


def _build_hook_event(hook_text: str, hook_duration: float, font: str | None = None,
                      capacity_em: float = 0.0) -> str:
    """Return a single ASS Dialogue line rendering the hook at top-center,
    fading out. Returns empty string if hook_text is blank. `capacity_em` is
    how many title-size ems fit across the frame (0 = don't hard-wrap)."""
    clean = _sanitize_hook_text(hook_text)
    if not clean:
        return ""
    clean = _wrap_spaceless_title(clean, capacity_em)
    end_s = max(0.5, min(10.0, hook_duration))
    # Format seconds as H:MM:SS.cc (centiseconds)
    centis = int(round(end_s * 100))
    end_ts = f"0:00:{centis // 100:02d}.{centis % 100:02d}"
    # No fade-IN: the title must be on the very first frame — it is the
    # scroll-stopper, and a cover taken from an early frame should carry it.
    if font:
        clean = emojify_ass_text(clean, font)
    return f"Dialogue: 0,0:00:00.00,{end_ts},Hook,,0,0,0,,{{\\fad(0,500)}}{clean}\n"


# How long a fully-overlapped segment gets at the tail of its own window.
# Long enough to read, short enough that stacked rolling captions don't all
# collide on the same instant.
_OVERLAP_TAIL_SECONDS = 0.6


_CONTINUES_WORD = frozenset(",.;:!?%'’)]}…\"”-")


def _continues_word(prev: str, raw: str) -> bool:
    """A Whisper token with no leading space that belongs to the word before it: ",000", ".99",
    "%", "'s", "?", or digits after digits. Whisper hears "60,000" as " 60" + ",000", and each
    token used to be its own caption word ("60 ,000"). A letter never qualifies, so a producer
    that drops the leading spaces can't glue two real words together."""
    if not prev or not raw or raw[0].isspace():
        return False
    first = raw[0]
    return first in _CONTINUES_WORD or (first.isdigit() and prev[-1].isdigit())


def _extract_word_timestamps(segments: list[dict]) -> list[dict]:
    """
    Extract flat list of words with timestamps from Whisper segments.
    Each segment may have 'words' (if word_timestamps=True was used).
    Falls back to splitting segment text evenly across segment duration.
    Validates all timestamps to prevent downstream crashes.
    """
    words = []
    last_end = 0.0  # track for monotonicity enforcement

    for seg in segments:
        if not isinstance(seg, dict):
            continue

        if "words" in seg and seg["words"]:
            # Whisper provided word-level timestamps. Tokens are glued (" 60" + ",000") only where the
            # segment keeps Whisper's own leading spaces: a producer that strips them (the Studio's voice
            # takes, caption_timing.flat_words) would otherwise read every separate number or quote as the
            # rest of the word before it ("1 2 3" -> "123").
            spaced = any(isinstance(w, dict) and isinstance(w.get("word") or w.get("text"), str)
                         and (w.get("word") or w.get("text"))[:1].isspace() for w in seg["words"])
            for w in seg["words"]:
                if not isinstance(w, dict):
                    continue
                raw = w.get("word") or w.get("text") or ""
                if not isinstance(raw, str):
                    continue
                text = raw.strip()
                if not text:
                    continue
                try:
                    start = float(w.get("start", 0))
                    end = float(w.get("end", 0))
                except (TypeError, ValueError):
                    continue
                # Guard: end must be > start, timestamps must be non-negative
                if start < 0:
                    start = 0
                if end <= start:
                    end = start + 0.1  # minimum 100ms word duration
                # Enforce monotonicity — prevent overlapping timestamps
                if start < last_end:
                    start = last_end
                if end <= start:
                    end = start + 0.1
                last_end = end
                if spaced and words and _continues_word(words[-1]["text"], raw):
                    # The rest of the word before it: " 60" + ",000", " $9" + ".99" (Whisper's own
                    # tokens). One caption word, the first token's start, the last token's end.
                    words[-1]["text"] += text
                    words[-1]["end"] = max(words[-1]["end"], end)
                    continue
                words.append({"text": text, "start": start, "end": end})
        else:
            # Fall back: split segment text evenly
            seg_text = seg.get("text", "")
            if not isinstance(seg_text, str):
                continue
            seg_words = seg_text.strip().split()
            if not seg_words:
                continue
            try:
                seg_start = max(float(seg.get("start", 0)), 0)
                seg_end = float(seg.get("end", seg_start + 1))
            except (TypeError, ValueError):
                continue
            if seg_end <= seg_start:
                seg_end = seg_start + len(seg_words) * 0.3  # ~300ms per word fallback
            # Spread the words across the window this segment ACTUALLY has
            # left, and never let one run past the segment's own end.
            #
            # Segments reaching this path overlap by construction — imported
            # subtitle cues (YouTube auto-captions roll, repeating text across
            # cues), translated sentences, scripted lines. The old math took
            # `per_word` from the segment's FULL duration but derived `w_end`
            # from the overlap-clamped `w_start`, so every overlapping segment
            # pushed the cursor past its own seg_end and the error COMPOUNDED:
            # a 200-cue import produced a caption track twice the video's
            # length, so the back half never rendered and everything before it
            # drifted. Clamping `last_end` to seg_end is what makes the error
            # non-accumulating.
            win_start = max(seg_start, min(last_end, seg_end))
            avail = seg_end - win_start
            if avail <= 0:
                # Fully swallowed by the previous segment. Show it in this
                # segment's own tail rather than borrowing time from the next.
                win_start = max(seg_start, seg_end - _OVERLAP_TAIL_SECONDS)
                avail = max(seg_end - win_start, 0.001)
            per_word = avail / len(seg_words)
            for i, w in enumerate(seg_words):
                w_start = win_start + i * per_word
                w_end = min(w_start + per_word, seg_end)
                last_end = w_end
                words.append({"text": w, "start": w_start, "end": w_end})
            # A wordless segment IS a meaningful unit — an imported subtitle
            # cue, a translated sentence, a scripted line. Mark its boundary
            # so the line grouper never glues two of them into one caption
            # (cues authored back-to-back — zero gap, no closing punctuation —
            # trip none of the grouper's break rules and rendered as a single
            # long line, showing text long before its own cue time). Whisper's
            # worded path above stays unmarked: its segment bounds are
            # arbitrary and the pause/punctuation rules handle it better.
            words[-1]["line_break"] = True

    return [w for w in words if w.get("text")]


# Phrase-aware line building (caption overhaul).
#
# The old grouper cut every `words_per_group` words blind — mid-sentence,
# mid-phrase — and each highlight event only spanned the active word's own
# start→end. Whisper words have natural gaps (breaths, pauses), so the
# caption VANISHED between words and between groups: the user saw 2-3-word
# fragments flash on and off. Two rules fix it:
#   1. Lines break at natural points (sentence punctuation, real speech
#      pauses, a per-style word/char budget) instead of a blind count.
#   2. Display is CONTINUOUS: each word's highlight event runs until the
#      next word starts, and the line holds on screen until the next line
#      appears (bounded by _LINE_HOLD_S so text doesn't linger through
#      long silences).
_SENTENCE_END = (".", "!", "?", "…", "。", "！", "？")
_TRAILING_QUOTES = "\"'”’)»]"
_PAUSE_BREAK_S = 0.6   # speech gap that forces a new line
_LINE_HOLD_S = 1.0     # max linger after a line's last word before clearing


def _max_chars_for(style: dict) -> int:
    """Char budget per caption line, derived from the portrait font size so
    bigger presets get shorter lines (ASS wraps overflow to a second visual
    line; the budget keeps us at 1-2 wrapped lines max)."""
    font_size = style.get("font_size_portrait") or 56
    return max(12, int(2200 / max(int(font_size), 1)))


def _group_words_into_lines(
    words: list[dict], max_words: int, max_chars: int,
) -> list[list[dict]]:
    """Split timed words into caption lines at natural boundaries: sentence
    punctuation, speech pauses > _PAUSE_BREAK_S, or the word/char budget."""
    lines: list[list[dict]] = []
    cur: list[dict] = []
    cur_chars = 0
    for w in words:
        text = w["text"]
        if cur:
            prev = cur[-1]
            gap = float(w["start"]) - float(prev["end"])
            prev_token = prev["text"].rstrip(_TRAILING_QUOTES)
            if (
                len(cur) >= max_words
                or cur_chars + 1 + len(text) > max_chars
                or gap > _PAUSE_BREAK_S
                or prev_token.endswith(_SENTENCE_END)
                or prev.get("line_break")   # segment/cue boundary — author's break
            ):
                lines.append(cur)
                cur = []
                cur_chars = 0
        cur.append(w)
        cur_chars += (1 if cur_chars else 0) + len(text)
    if cur:
        lines.append(cur)

    # Orphan control: a 1-word line reads as a flash (the exact complaint
    # this grouper fixes), so fold it back into the previous line when it
    # continues that line's sentence — allowing the word budget to stretch
    # by 2 for a complete phrase. Char budget still applies.
    merged: list[list[dict]] = []
    for line in lines:
        if merged and len(line) == 1:
            prev = merged[-1]
            prev_token = prev[-1]["text"].rstrip(_TRAILING_QUOTES)
            gap = float(line[0]["start"]) - float(prev[-1]["end"])
            prev_chars = sum(len(w["text"]) for w in prev) + len(prev) - 1
            if (
                not prev_token.endswith(_SENTENCE_END)
                and not prev[-1].get("line_break")  # never fold across a cue boundary
                and gap <= _PAUSE_BREAK_S
                and len(prev) + 1 <= max_words + 2
                and prev_chars + 1 + len(line[0]["text"]) <= max_chars
            ):
                prev.append(line[0])
                continue
        merged.append(line)
    return merged


def _generate_ass_events(words: list[dict], style: dict) -> str:
    """
    Generate ASS dialogue events with word-by-word highlighting over
    phrase-length lines. The full line stays on screen for its whole
    duration; the highlight walks word to word with no display gaps.
    """
    max_words = style.get("words_per_group", 6)
    highlight = style.get("highlight_color", "&H0000FFFF")
    primary = style.get("primary_color", "&H00FFFFFF")
    font = style.get("font") or "Arial Bold"
    lines = _group_words_into_lines(words, max_words, _max_chars_for(style))
    events = []

    for li, line in enumerate(lines):
        line_start = float(line[0]["start"])
        last_word_end = float(line[-1]["end"])
        if li + 1 < len(lines):
            next_start = float(lines[li + 1][0]["start"])
            # Hold the line until the next one appears, unless the silence
            # is long — then clear after a short linger.
            line_end = (
                next_start
                if next_start - last_word_end <= _LINE_HOLD_S
                else last_word_end + _LINE_HOLD_S * 0.6
            )
        else:
            line_end = last_word_end + 0.5
        if line_end <= line_start:
            continue  # degenerate line

        # Continuous per-word segments: word i is highlighted from its own
        # start (or the line start, for word 0) until word i+1 starts (or
        # the line end, for the last word). Pauses inside the line keep the
        # previous word highlighted instead of blanking the caption.
        bounds = [line_start]
        for w in line[1:]:
            bounds.append(max(float(w["start"]), bounds[-1]))
        bounds.append(max(line_end, bounds[-1]))

        # Emoji runs name the bundled outline emoji font (see
        # `emojify_ass_text`) — libass would otherwise draw them as boxes.
        texts = [emojify_ass_text(w["text"], font) for w in line]

        for active_idx in range(len(line)):
            seg_start, seg_end = bounds[active_idx], bounds[active_idx + 1]
            if seg_end <= seg_start:
                continue  # zero-length segment (stacked timestamps)

            parts = []
            for j, w in enumerate(line):
                if j == active_idx:
                    parts.append(f"{{\\1c{highlight}\\b1}}{texts[j]}{{\\1c{primary}\\b0}}")
                else:
                    parts.append(texts[j])

            text = " ".join(parts)
            start_ts = _format_ass_time(seg_start)
            end_ts = _format_ass_time(seg_end)
            events.append(f"Dialogue: 0,{start_ts},{end_ts},Default,,0,0,0,,{text}")

    return "\n".join(events)


async def generate_captions_ass(
    segments: list[dict],
    style: str = "viral",
    aspect_ratio: str = "9:16",
    output_path: Path = None,
    emoji_style: str = "moderate",
    hook_text: str | None = None,
    hook_duration: float = 2.5,
    platform: str | None = None,
    respect_safe_zone: bool = True,
) -> Path:
    """
    Generate ASS subtitle file with word-by-word animation.

    Args:
        segments: Whisper segments with word timestamps.
                  Each: {"start": float, "end": float, "text": str, "words": [...]}
        style: Caption style preset name.
        aspect_ratio: "9:16", "1:1" or "16:9".
        output_path: Where to write the ASS file.
        emoji_style: "none" | "minimal" | "moderate" | "heavy"
        hook_text: If set and non-empty, a top-center big-text "hook" event
                   is rendered from 0s to hook_duration with fade-in/out.
                   Used to surface clip_extractor's `hook` field as a
                   scroll-stopper overlay.
        hook_duration: Seconds the hook stays on screen.
        platform: Optional destination ("tiktok", …) — narrows the safe zone
                  (see `safe_zones`). Omit and vertical output gets the
                  conservative zone that clears every vertical platform.
        respect_safe_zone: Set False to place text exactly where the style
                  says, even if the platform's UI will cover it.

    Returns:
        Path to the generated ASS file.
    """
    if output_path is None:
        from uuid import uuid4
        output_path = settings.TMP_DIR / f"captions_{uuid4().hex[:8]}.ass"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    style_config = CAPTION_STYLES.get(style) or await _load_custom_style(style) or CAPTION_STYLES["viral"]

    if aspect_ratio == "9:16":
        resolution = (1080, 1920)
    elif aspect_ratio == "1:1":
        resolution = (1080, 1080)
    else:  # 16:9
        resolution = (1920, 1080)

    # Extract word-level timestamps
    words = _extract_word_timestamps(segments)
    if not words and not _sanitize_hook_text(hook_text or ""):
        logger.warning("No words found in segments — generating empty caption file")
        output_path.write_text("")
        return output_path

    # Auto-insert emojis based on keyword matching. Without the bundled
    # outline emoji font every one would burn as a box — skip them instead.
    if emoji_style != "none" and not emoji_font_available():
        logger.warning(
            "Emoji caption font missing (%s) — AutoEmoji disabled for this burn",
            EMOJI_FONT_FILE,
        )
        emoji_style = "none"
    words = insert_emojis_into_words(words, emoji_style) if words else []

    # Script-aware font fallback: if the caption/hook text needs a script the
    # style's Latin display font can't render (CJK, Arabic, …), swap in a
    # platform system font with coverage — otherwise libass burns tofu boxes.
    # Copy-on-write: CAPTION_STYLES entries are shared module state.
    full_text = " ".join(w["text"] for w in words) + " " + (hook_text or "")
    fallback_font = resolve_caption_font(style_config["font"], full_text)
    if fallback_font != style_config["font"]:
        style_config = {**style_config, "font": fallback_font}

    # Built after the font is final: the hook's emoji switch back to it.
    # The Hook style's side margins are 40 px each.
    hook_capacity = (resolution[0] - 80) / max(1, hook_font_size(style_config, aspect_ratio))
    hook_event = (
        _build_hook_event(hook_text, hook_duration, font=style_config["font"], capacity_em=hook_capacity)
        if hook_text else ""
    )

    # Build ASS file. include_hook_style only when we'll actually emit a hook event.
    header = _build_ass_header(
        style_config, aspect_ratio, resolution,
        include_hook_style=bool(hook_event),
        platform=platform, respect_safe_zone=respect_safe_zone,
    )
    events = _generate_ass_events(words, style_config) if words else ""

    content = header + hook_event + events + "\n"
    output_path.write_text(content, encoding="utf-8")

    logger.info(
        f"ASS captions generated: {output_path} ({len(words)} words, "
        f"style={style}, emoji={emoji_style}, hook={'yes' if hook_event else 'no'})"
    )
    return output_path


def _check_ffmpeg_ass_support() -> bool:
    """Check if FFmpeg was built with libass support (required for ASS captions)."""
    try:
        result = subprocess.run(
            ["ffmpeg", "-filters"],
            capture_output=True, text=True, timeout=10,
        )
        return "ass" in result.stdout and "libass" in result.stdout
    except Exception:
        return False


# Cache the check — FFmpeg build doesn't change during runtime
_ffmpeg_has_ass: bool | None = None


async def burn_captions(
    video_path: Path,
    ass_path: Path,
    output_path: Path = None,
) -> Path:
    """Burn ASS captions into video using FFmpeg's libass filter."""
    global _ffmpeg_has_ass

    if output_path is None:
        output_path = video_path.parent / f"{video_path.stem}_captioned.mp4"

    if not ass_path.exists() or ass_path.stat().st_size == 0:
        logger.warning("Empty or missing ASS file — returning original video")
        return video_path

    # Check libass support once
    if _ffmpeg_has_ass is None:
        _ffmpeg_has_ass = _check_ffmpeg_ass_support()

    if not _ffmpeg_has_ass:
        logger.error(
            "FFmpeg is missing libass support — captions CANNOT be burned. "
            "Install FFmpeg with libass: brew install homebrew-ffmpeg/ffmpeg/ffmpeg "
            "(macOS) or sudo apt install ffmpeg libass-dev (Linux)"
        )
        return video_path

    # The burn is a full H.264 re-encode, so its wall-clock scales with the
    # SOURCE length — a flat 600 s cap killed a 17-minute video at the last
    # step, after transcription and (for the translate tool) translation had
    # already run. Budget 3x realtime with the same floor, and a 90 min
    # ceiling so a pathological input can't pin a worker forever.
    from backend.services.video_utils import probe_duration
    duration = await asyncio.to_thread(probe_duration, video_path, 0.0)
    timeout_s = int(min(max(duration * 3, 600), 5400))

    def _burn():
        # The Windows drive colon splits an unquoted filter value, and the old
        # single-backslash escape here failed identically — see ff_filter_path.
        from backend.services.ffmpeg_service import ffmpeg_error

        cmd = [
            "ffmpeg", "-y",
            "-i", str(video_path),
            "-vf", ass_filter(ass_path),
            "-c:a", "copy",
            "-c:v", "libx264", "-preset", encode_preset(), "-crf", "23",
            str(output_path),
        ]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
        except subprocess.TimeoutExpired:
            logger.error(
                "ASS caption burn timed out after %d min on a %.0f min source "
                "— returning the original video", timeout_s // 60, duration / 60,
            )
            return video_path
        if result.returncode != 0:
            # The TAIL of stderr, not the head: the first 500 characters are
            # ffmpeg's version banner, which is why a failed burn logged no
            # cause at all.
            logger.error(
                "ASS caption burn FFmpeg error (exit %s): %s",
                result.returncode, ffmpeg_error(result.stderr, 800),
            )
            return video_path  # Return original on failure
        # An ffmpeg that exits 0 can still write nothing (its siblings
        # extract_clip and extract_thumbnail both check). An empty burn is a
        # failure, and returning the INPUT is the signal every caller already
        # keys on to know the captions are missing.
        try:
            # A playable mp4 is never under a kilobyte, so this catches a
            # truncated write as well as an empty one.
            size = output_path.stat().st_size if output_path.exists() else -1
            if size < 1000:
                logger.error(
                    "ASS caption burn exited 0 but produced %s — treating it as "
                    "a failure so the caller knows the captions are missing",
                    "no file" if size < 0 else f"only {size} bytes",
                )
                try:
                    output_path.unlink(missing_ok=True)
                except OSError:
                    pass
                return video_path
        except OSError as e:
            logger.error("ASS caption burn output unreadable (%s) — returning the original", e)
            return video_path
        logger.info(f"Captions burned successfully: {output_path}")
        return output_path

    return await asyncio.to_thread(_burn)
