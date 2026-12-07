# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Clip file names: Save clips and the clips ZIP keep a title in any language
and write a name every OS accepts; no two ZIP members share a name.

The old rule kept only A-Z, so a Chinese title was saved as `clip`, `clip_1`,
… and a title "CON" became `CON.mp4`, a reserved device name on Windows.
Inside the ZIP, titles a, a, a_2, A gave two members called a_2 and one that
collides with a.mp4 when unpacked on Windows and macOS.
"""
from __future__ import annotations

import asyncio
import io
import re
import zipfile
from types import SimpleNamespace

import pytest

from backend.api import videos
from backend.api.videos import clip_file_stem

WINDOWS_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


@pytest.mark.parametrize("title", [
    "What is Faith? - Bishop David Oyedepo || YouthAliveFT",
    'He said: "No!" <3 * 100%',
    "a/b\\c",
    "tabs\tand\nnewlines",
    "ends with dots...",
    "ends with space ",
    "CON",
    "nul.mp4",
    "???",
    "",
    None,
    "x" * 200,
])
def test_stem_is_legal_on_windows(title):
    stem = clip_file_stem(title, "abc-123")
    assert stem
    assert not WINDOWS_BAD.search(stem)
    assert not stem.endswith((".", " "))
    assert stem.split(".")[0].upper() not in videos._WINDOWS_RESERVED
    assert len(stem) <= 81


def test_a_title_keeps_its_words_in_any_language():
    assert clip_file_stem("What is Faith? - Bishop David Oyedepo || YouthAliveFT", "id") == \
        "What is Faith_ - Bishop David Oyedepo _ YouthAliveFT"
    assert clip_file_stem("信仰是什么？", "id") == "信仰是什么？"
    assert clip_file_stem("Plain title", "id") == "Plain title"
    assert clip_file_stem("???", "clip-id-1") == "clip-id-1"


def test_zip_member_names_keep_any_language_and_stay_legal():
    from backend.api.videos import _sanitize_filename
    assert _sanitize_filename("信仰是什么？| 第一部分") == "信仰是什么？_ 第一部分"
    assert _sanitize_filename("Café: déjà vu") == "Café_ déjà vu"
    assert _sanitize_filename("") == "clip"
    assert _sanitize_filename("???") == "clip"
    assert len(_sanitize_filename("x" * 200)) <= 60


class _Db:
    def __init__(self, rows):
        self._rows = rows

    async def execute(self, _q):
        return SimpleNamespace(scalars=lambda: SimpleNamespace(all=lambda: self._rows))


def test_save_clips_keeps_a_chinese_title(tmp_path, monkeypatch):
    src = tmp_path / "src.mp4"
    src.write_bytes(b"video")
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(videos, "_safe_resolve_path", lambda p: src)
    clips = [SimpleNamespace(id="c1", video_path=str(src), title="信仰是什么？| 第一部分"),
             SimpleNamespace(id="c2", video_path=str(src), title="CON")]
    res = asyncio.run(videos.save_clips({"clip_ids": ["c1", "c2"], "destination": str(out)}, db=_Db(clips)))
    assert res["count"] == 2
    assert sorted(p.name for p in out.iterdir()) == ["_CON.mp4", "信仰是什么？_ 第一部分.mp4"]


def test_zip_members_never_share_a_name_whatever_the_titles(tmp_path):
    src = tmp_path / "v.mp4"
    src.write_bytes(b"x" * 10)
    names = ["a.mp4", "a.mp4", "a_2.mp4", "A.mp4", "b.mp4", "a.mp4"]

    async def _go():
        resp = videos._zip_stream([(n, src) for n in names], "pack")
        body = b""
        async for chunk in resp.body_iterator:
            body += chunk if isinstance(chunk, bytes) else chunk.encode()
        return body
    members = zipfile.ZipFile(io.BytesIO(asyncio.run(_go()))).namelist()
    assert len(members) == len(names)
    assert len({m.lower() for m in members}) == len(names)
    assert members[:2] == ["a.mp4", "a_2.mp4"]   # the first repeat is still _2


def test_a_long_title_in_a_wide_script_stays_inside_the_file_name_byte_limit():
    # 80 emoji are 80 characters but 320 bytes: past the 255-byte name limit of macOS and Linux.
    stem = clip_file_stem("😀" * 80, "id")
    assert stem and set(stem) == {"😀"}
    assert len(stem.encode("utf-8")) <= 200
    cjk = clip_file_stem("信" * 80, "id")
    assert len(cjk.encode("utf-8")) <= 200 and len(cjk) == 66      # whole characters, 3 bytes each
