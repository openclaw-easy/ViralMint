# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""whisper_service.transcribe writes Mandarin in Simplified characters.

Whisper's "zh" writes some Mandarin clips in Traditional characters (3 of 8 Simplified-voice clips with the
"small" model). Every caller goes through `transcribe`, so the rule lives there.
The model is faked; no audio is decoded.
"""
import builtins
from types import SimpleNamespace

import pytest

import backend.services.whisper_service as ws
from backend.services.whisper_service import WhisperService, whisper_service


def _w(word, start, end):
    return SimpleNamespace(word=word, start=start, end=end, probability=0.9)


def _seg(text, words, start=0.0, end=3.0):
    return SimpleNamespace(start=start, end=end, text=text, words=words, temperature=0.0)


class _Model:
    def __init__(self, segments, language):
        self.segments, self.language, self.calls = segments, language, []

    def transcribe(self, path, **kwargs):
        self.calls.append(kwargs)
        return iter(self.segments), SimpleNamespace(language=kwargs.get("language") or self.language,
                                                    language_probability=0.99)


@pytest.fixture
def run(monkeypatch, tmp_path):
    audio = tmp_path / "a.wav"
    audio.write_bytes(b"\x00" * 2048)

    async def _has_audio(p):
        return True
    import backend.services.audio_utils as au
    import backend.services.ffmpeg_service as ff
    monkeypatch.setattr(ff, "has_audio_stream", _has_audio)
    monkeypatch.setattr(au, "probe_audio_duration", lambda p: 30.0)

    async def go(segments, detected, **kw):
        model = _Model(segments, detected)
        monkeypatch.setattr(WhisperService, "load", classmethod(lambda cls, q="balanced": model))
        return await whisper_service.transcribe(audio, skip_if_no_speech=False, **kw)
    return go


def _traditional():
    # What the "small" model wrote for a Simplified voice (c1, 2026-12-15), cut into Whisper-like words.
    words = [_w("大家", 0.0, 0.4), _w("好,", 0.4, 0.6), _w("歡迎", 0.6, 1.0), _w("來到", 1.0, 1.3),
             _w("我的", 1.3, 1.5), _w("頻道。", 1.5, 1.9), _w("這裡", 2.0, 2.3), _w("面", 2.3, 2.4),
             _w("頭", 2.4, 2.5), _w("髮", 2.5, 2.7)]
    return [_seg("大家好,歡迎來到我的頻道。", words[:6], 0.0, 1.9),
            _seg(" 這裡面頭髮", words[6:], 2.0, 2.7)]


@pytest.mark.asyncio
async def test_traditional_mandarin_comes_back_simplified_everywhere(run):
    out = await run(_traditional(), "zh")
    assert out["language"] == "zh"
    assert out["text"] == "大家好,欢迎来到我的频道。 这里面头发"
    assert [s["text"] for s in out["segments"]] == ["大家好,欢迎来到我的频道。", "这里面头发"]
    assert [w["word"] for w in out["segments"][0]["words"]] == ["大家", "好,", "欢迎", "来到", "我的", "频道。"]
    assert [w["word"] for w in out["segments"][1]["words"]] == ["这里", "面", "头", "发"]


@pytest.mark.asyncio
async def test_the_word_list_and_every_time_stay_exactly_as_whisper_gave_them(run):
    segs = _traditional()
    out = await run(segs, "zh")
    got = [(w["start"], w["end"], w["probability"]) for s in out["segments"] for w in s["words"]]
    want = [(w.start, w.end, w.probability) for s in segs for w in s.words]
    assert got == want
    assert [(s["start"], s["end"]) for s in out["segments"]] == [(s.start, s.end) for s in segs]


@pytest.mark.asyncio
async def test_a_phrase_split_across_two_words_reads_as_in_the_segment(run):
    # 乾隆 stays 乾隆 as a phrase; converted one character at a time 乾 would become 干.
    out = await run([_seg("乾隆皇帝", [_w("乾", 0.0, 0.3), _w("隆", 0.3, 0.6), _w("皇帝", 0.6, 1.0)])], "zh")
    assert out["segments"][0]["text"] == "乾隆皇帝"
    assert "".join(w["word"] for w in out["segments"][0]["words"]) == "乾隆皇帝"


@pytest.mark.asyncio
async def test_a_conversion_that_changes_length_converts_each_word_and_keeps_the_times(run, monkeypatch):
    class _Stretch:
        def convert(self, text):
            return text.replace("這", "这这")
    monkeypatch.setattr(ws, "_zh_converter", _Stretch())
    out = await run([_seg("這個", [_w("這", 0.0, 0.5), _w("個", 0.5, 1.0)])], "zh")
    words = out["segments"][0]["words"]
    assert [w["word"] for w in words] == ["这这", "個"]
    assert [(w["start"], w["end"]) for w in words] == [(0.0, 0.5), (0.5, 1.0)]


@pytest.mark.asyncio
async def test_simplified_text_is_left_exactly_as_it_was(run):
    text = "我们发现,很多观众在前三秒就会离开,所以开头一定要直接说重点,告诉他们为什么要继续看下去。"
    out = await run([_seg(text, [_w(text, 0.0, 3.0)])], "zh")
    assert out["text"] == text and out["segments"][0]["words"][0]["word"] == text


@pytest.mark.asyncio
async def test_cantonese_keeps_its_traditional_characters(run):
    out = await run([_seg("我哋今日去飲茶,好開心。", [_w("我哋今日去飲茶,好開心。", 0.0, 2.0)])], "yue")
    assert out["text"] == "我哋今日去飲茶,好開心。"
    assert out["segments"][0]["words"][0]["word"] == "我哋今日去飲茶,好開心。"


@pytest.mark.asyncio
async def test_japanese_kanji_are_never_simplified(run):
    out = await run([_seg("今日は東京で映画を見ました。", [_w("東京", 0.0, 1.0)])], "ja")
    assert out["text"] == "今日は東京で映画を見ました。" and out["segments"][0]["words"][0]["word"] == "東京"


@pytest.mark.asyncio
async def test_a_segment_with_kana_is_left_alone_and_the_others_are_converted(run):
    # One Japanese line (or Whisper's stray "ご視聴ありがとうございました") in a Mandarin transcript: that
    # segment keeps its kanji, the Mandarin ones are still converted, and the text is rebuilt from them.
    segs = [_seg("東京で映画を見ました。", [_w("東京", 0.0, 1.0)]), _seg(" 這裡", [_w("這裡", 1.0, 2.0)], 1.0, 2.0)]
    out = await run(segs, "zh")
    assert out["segments"][0]["text"] == "東京で映画を見ました。"
    assert out["segments"][0]["words"][0]["word"] == "東京"
    assert out["segments"][1]["text"] == "这里" and out["segments"][1]["words"][0]["word"] == "这里"
    assert out["text"] == "東京で映画を見ました。 这里"


@pytest.mark.asyncio
async def test_the_rebuilt_text_is_exactly_how_transcribe_joins_segments(run):
    segs = _traditional()
    out = await run(segs, "zh")
    assert out["text"] == " ".join(s["text"] for s in out["segments"])


@pytest.mark.asyncio
async def test_a_request_for_traditional_is_respected(run):
    # Unreachable today (faster-whisper takes bare codes), so Taiwan / Hong Kong users get Simplified;
    # the guard covers a request that names Traditional.
    def one():
        return {"language": "zh", "text": "這裡", "segments": [{"text": "這裡", "words": [{"word": "這裡"}]}]}
    assert ws._pin_simplified(one(), "zh-TW")["text"] == "這裡"
    assert ws._pin_simplified(one(), "zh")["text"] == "这里"


@pytest.mark.asyncio
async def test_other_languages_are_untouched(run):
    out = await run([_seg(" Hello there.", [_w(" Hello", 0.0, 0.5), _w(" there.", 0.5, 1.0)])], "en")
    assert out["text"] == "Hello there." and [w["word"] for w in out["segments"][0]["words"]] == [" Hello", " there."]


@pytest.mark.asyncio
async def test_without_the_converter_the_transcript_is_unchanged_and_said_once(run, monkeypatch, caplog):
    monkeypatch.setattr(ws, "_zh_converter", None)
    monkeypatch.setattr(ws, "_zh_unavailable", False)
    real_import = builtins.__import__

    def _no_opencc(name, *a, **kw):
        if name == "opencc" or name.startswith("opencc."):
            raise ImportError("No module named 'opencc'")
        return real_import(name, *a, **kw)
    monkeypatch.setattr(builtins, "__import__", _no_opencc)
    caplog.set_level("WARNING", logger=ws.logger.name)
    first = await run(_traditional(), "zh")
    second = await run(_traditional(), "zh")
    for out in (first, second):
        assert out["text"] == "大家好,歡迎來到我的頻道。 這裡面頭髮"
        assert out["segments"][0]["words"][2]["word"] == "歡迎"
    assert sum("converter unavailable" in r.getMessage() for r in caplog.records) == 1


@pytest.mark.asyncio
async def test_a_converter_that_raises_never_fails_the_transcription(run, monkeypatch):
    class _Broken:
        def convert(self, text):
            raise RuntimeError("table broke")
    monkeypatch.setattr(ws, "_zh_converter", _Broken())
    out = await run(_traditional(), "zh")
    assert out["segments"][0]["text"] == "大家好,歡迎來到我的頻道。"


@pytest.mark.asyncio
async def test_a_requested_zh_is_converted_too(run):
    out = await run(_traditional(), "en", language="zh")    # the model echoes the requested language
    assert out["language"] == "zh" and out["text"].startswith("大家好,欢迎")


def test_the_tables_ship_with_the_package():
    # The pure-Python port reads its tables from beside opencc.py: they are package data, not a download.
    from pathlib import Path
    import opencc
    root = Path(opencc.__file__).parent
    for rel in ("config/t2s.json", "dictionary/TSPhrases.txt", "dictionary/TSCharacters.txt"):
        assert (root / rel).is_file() and (root / rel).stat().st_size > 0, rel


# ── comparing a person's own text with what Whisper heard (fold_for_compare) ──

def test_t2s_never_changes_a_length():
    # The aligners index the person's text by the folded text's positions: that holds only while no
    # entry of the t2s tables maps to a different length.
    from pathlib import Path
    import opencc
    root = Path(opencc.__file__).parent / "dictionary"
    for name in ("TSPhrases.txt", "TSCharacters.txt"):
        for line in (root / name).read_text(encoding="utf-8").splitlines():
            key, values = line.split("\t")
            for v in values.split(" "):
                assert len(v) == len(key), (name, key, v)


def test_fold_for_compare_is_simplified_one_for_one_and_falls_back_unchanged(monkeypatch):
    assert ws.fold_for_compare("歡迎來到我的頻道！") == "欢迎来到我的频道！"
    assert ws.fold_for_compare("hello 123") == "hello 123"
    assert ws.fold_tokens_for_compare(["乾", "隆", "皇帝"]) == ["乾", "隆", "皇帝"]   # a phrase across tokens
    assert ws.fold_tokens_for_compare(["頭", "髮", "ok"]) == ["头", "发", "ok"]

    class _Stretch:
        def convert(self, text):
            return text + "多"
    monkeypatch.setattr(ws, "_zh_converter", _Stretch())
    assert ws.fold_for_compare("這裡") == "這裡"            # a length change: the raw text
    monkeypatch.setattr(ws, "_zh_converter", None)
    monkeypatch.setattr(ws, "_zh_unavailable", True)
    assert ws.fold_for_compare("這裡") == "這裡"            # no converter: the raw text


TRAD_SCRIPT = "這個軟體會幫你們選擇聲音，讓觀眾覺得畫面變得更專業。"


def _heard(text, per=0.2):
    words = [{"word": ch, "start": i * per, "end": (i + 1) * per} for i, ch in enumerate(text)]
    return [{"start": 0.0, "end": len(text) * per, "text": text, "words": words}]


def test_a_traditional_script_aligns_onto_a_simplified_transcript_as_well_as_a_simplified_one(caplog):
    import difflib
    from backend.services.caption_service import align_script_to_segments
    simplified_script = ws.fold_for_compare(TRAD_SCRIPT)
    # What Whisper hears, now in Simplified, with one homophone slip and no punctuation.
    heard = simplified_script.replace("，", "").replace("。", "").replace("专业", "专页")
    raw = difflib.SequenceMatcher(a=list(heard), b=[c for c in TRAD_SCRIPT], autojunk=False).ratio()
    assert raw < 0.5            # compared as written, the Traditional script would be refused as "not this audio"

    def ratio(script):
        return difflib.SequenceMatcher(a=ws.fold_tokens_for_compare(list(heard)),
                                       b=ws.fold_tokens_for_compare(list(script)), autojunk=False).ratio()
    assert ratio(TRAD_SCRIPT) == ratio(simplified_script) > 0.9
    caplog.set_level("WARNING")
    for script in (TRAD_SCRIPT, simplified_script):
        out = align_script_to_segments(script, _heard(heard))
        caption = "".join(w["word"] for s in out for w in s["words"])
        assert caption == script                       # the person's OWN characters, punctuation included
        timed = _heard(heard)[0]["words"]
        assert [(w["start"], w["end"]) for w in out[0]["words"]] == [(w["start"], w["end"]) for w in timed]
    assert not any("alignment skipped" in r.getMessage() for r in caplog.records)
