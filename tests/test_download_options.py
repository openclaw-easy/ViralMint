# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Guards for per-download yt-dlp options.

Downloading is the most load-bearing feature in the app, and these options are
now reachable from several surfaces — the Video Download tool page, the batch
endpoint, and every internal caller that passes nothing. The tests below encode
the two properties that make that safe:

  1. NO OPTIONS == THE STANDARD DOWNLOAD. Anything that makes `normalize(None)`
     return a non-empty dict, or `format_chain(None)` return a list, silently
     changes what every caller that asks for nothing downloads.
  2. A QUALITY CAP CANNOT CAUSE A HARD FAILURE. Every ladder ends in the
     unconstrained steps, so a source with nothing at the requested size
     yields the closest larger file rather than an error (what yt-dlp then
     picks is pinned in tests/test_download_quality_short_side.py).

"""

import pytest

from backend.services import download_options as dlo


class TestDefaultPathUntouched:
    """The properties that keep existing callers byte-identical."""

    @pytest.mark.parametrize("empty", [None, {}, "", 0, [], "nonsense", 42])
    def test_normalize_of_nothing_is_empty(self, empty):
        assert dlo.normalize(empty) == {}

    @pytest.mark.parametrize("empty", [None, {}])
    def test_format_chain_of_nothing_is_none(self, empty):
        # None is the sentinel the engine reads as "keep opts.FORMAT_CHAIN".
        assert dlo.format_chain(empty) is None

    @pytest.mark.parametrize("empty", [None, {}])
    def test_ydl_overrides_of_nothing_is_empty(self, empty):
        # No quality: the shared sort in opts.base_opts decides.
        assert dlo.ydl_overrides(empty) == {}

    def test_the_standard_download_is_the_1080_ladder_under_the_shared_sort(self):
        from backend.download import opts
        assert opts.FORMAT_CHAIN == dlo.ladder(dlo.DEFAULT_MAX_RES) == dlo.format_chain({"quality": "1080p"})
        assert opts.base_opts()["format_sort"] == dlo.format_sort(dlo.DEFAULT_MAX_RES) == dlo.format_sort()
        assert dlo.DEFAULT_MAX_RES == 1080

    def test_unknown_keys_and_values_are_dropped_not_raised(self):
        # These dicts can arrive from an LLM. Failing a download because a
        # model invented an option would be worse than ignoring it.
        assert dlo.normalize({"audio_quality": 0, "sponsorblock": "all"}) == {}
        assert dlo.normalize({"quality": "8k"}) == {}
        assert dlo.normalize({"subtitles": "yes"}) == {}
        assert dlo.normalize({"container": "avi"}) == {}


class TestQualityIsTheShortSide:
    """A quality names the picture's SHORT side (1080p = 1920x1080 = 1080x1920).
    2026-12-01: the ladders' `[height<=N]` gate measured the long side of a
    vertical video, so every Short came down at half the size asked for, and no
    quality changed the sort, whose `res:1080` beat every larger ask."""

    CAPPED = (("2160p", 2160), ("1440p", 1440), ("1080p", 1080), ("720p", 720), ("480p", 480))

    def test_the_choices_and_their_order_are_unchanged(self):
        # The chat schema, MCP and the Video Download page all offer these.
        assert dlo.QUALITY_CHOICES == ("best", "2160p", "1440p", "1080p", "720p", "480p")

    def test_every_ladder_ends_unconstrained(self):
        # The safety property: a cap degrades, never fails.
        for quality in dlo.QUALITY_CHOICES:
            ladder = dlo.format_chain({"quality": quality})
            assert ladder[-2:] == ["bestvideo+bestaudio/best", "best"], quality

    @pytest.mark.parametrize("quality,res", CAPPED)
    def test_a_capped_ladder_is_three_different_steps(self, quality, res):
        # policy.decide's NEXT_FORMAT moves to a DIFFERENT selection; its budget is measured on three.
        ladder = dlo.format_chain({"quality": quality})
        assert len(ladder) == 3 and len(set(ladder)) == 3

    @pytest.mark.parametrize("quality,res", CAPPED)
    def test_a_capped_ladder_leads_with_its_cap_on_the_short_side(self, quality, res):
        first = dlo.format_chain({"quality": quality})[0]
        assert first == dlo.first_step(res)
        # portrait first (its width is the short side), then everything else by height
        assert first.index(f"[aspect_ratio<1][width<={res}]") < first.index(f"[height<={res}]")
        assert first.endswith("/best")         # never a miss on the first step when a single file exists

    @pytest.mark.parametrize("quality,res", CAPPED)
    def test_a_capped_quality_is_its_own_res_limit_in_the_sort(self, quality, res):
        sort = dlo.ydl_overrides({"quality": quality})["format_sort"]
        assert sort == dlo.format_sort(res)
        # `lang` stays first (original audio), the size right behind it.
        assert sort[:2] == ["lang", f"res:{res}"]

    def test_best_has_no_cap_anywhere_and_keeps_the_shared_sort(self):
        # Unchanged: two uncapped steps, and the shared sort's 1080 preference
        # (lifting that is a product decision; see QUALITY_MAX_RES).
        assert dlo.format_chain({"quality": "best"}) == ["bestvideo+bestaudio/best", "best"]
        assert "format_sort" not in dlo.ydl_overrides({"quality": "best"})

    @pytest.mark.parametrize("w,h,side", [
        (1080, 1920, 1080), (1920, 1080, 1080), (720, 720, 720), (2048, 872, 872),
        (None, 1080, 1080), (608, None, 608), (None, None, None), (0, 0, None), (1080.0, 1920.0, 1080)])
    def test_short_side_is_the_delivered_quality(self, w, h, side):
        assert dlo.short_side(w, h) == side

    @pytest.mark.parametrize(
        "raw,expected",
        [("4k", "2160p"), ("2160", "2160p"), ("1080", "1080p"), ("720P", "720p"),
         ("best", "best"), ("highest", "best"), ("max", "best"), ("2k", "1440p")],
    )
    def test_casual_spellings_normalize(self, raw, expected):
        # A model writes "4k" or "1080"; a UI writes the canonical id.
        assert dlo.normalize({"quality": raw})["quality"] == expected


class TestSubtitlesAndExtras:
    def test_embed_adds_the_postprocessor_and_writes_autosubs(self):
        over = dlo.ydl_overrides({"subtitles": "embed"})
        pp = over.pop("_vm_postprocessors")
        assert {"key": "FFmpegEmbedSubtitle"} in pp
        # Most videos only have auto-generated captions; without this the
        # toggle silently does nothing on the majority of YouTube URLs.
        assert over["writeautomaticsub"] is True
        assert over["subtitleslangs"] == ["en"]

    def test_file_mode_writes_but_does_not_embed(self):
        over = dlo.ydl_overrides({"subtitles": "file"})
        assert over["writesubtitles"] is True
        assert "_vm_postprocessors" not in over

    def test_off_is_the_same_as_absent(self):
        assert dlo.normalize({"subtitles": "off"}) == {}

    def test_sub_langs_are_capped_and_all_is_rejected(self):
        # "all" on a heavily-subtitled video pulls 100+ sidecar files.
        assert "sub_langs" not in dlo.normalize({"subtitles": "file", "sub_langs": ["all"]})
        many = dlo.normalize({"subtitles": "file",
                              "sub_langs": ["en", "es", "fr", "de", "pt", "ru"]})
        assert len(many["sub_langs"]) == 5

    @pytest.mark.parametrize("sneaky", [".*", "en.*", "", "  ", "english!"])
    def test_a_regex_cannot_smuggle_in_the_all_fan_out(self, sneaky):
        """yt-dlp's subtitleslangs takes REGEXES — ".*" is "all" spelled
        differently, and these values can come from an LLM. Shape-check the
        code instead of blacklisting the spellings we thought of."""
        assert "sub_langs" not in dlo.normalize(
            {"subtitles": "file", "sub_langs": [sneaky]})

    @pytest.mark.parametrize("ok", ["en", "zh-hans", "pt-br", "fil"])
    def test_real_language_codes_survive(self, ok):
        assert dlo.normalize({"subtitles": "file", "sub_langs": [ok]})["sub_langs"] == [ok]

    def test_sub_langs_accept_a_comma_string(self):
        got = dlo.normalize({"subtitles": "file", "sub_langs": "en, es"})
        assert got["sub_langs"] == ["en", "es"]

    def test_thumbnail_and_metadata_only_on_explicit_true(self):
        assert dlo.normalize({"thumbnail": "yes", "metadata": 1}) == {}
        assert dlo.normalize({"thumbnail": True, "metadata": True}) == {
            "thumbnail": True, "metadata": True}

    def test_normalize_is_idempotent(self):
        # ydl_overrides() re-normalizes whatever it is handed; that is only
        # safe if a second pass is a no-op.
        once = dlo.normalize({"quality": "4k", "subtitles": "embed",
                              "sub_langs": "en", "container": "mkv", "thumbnail": True})
        assert dlo.normalize(once) == once


class TestContainerIsAPreference:
    """A container request must degrade, never fail.

    yt-dlp's merge_output_format takes a '/'-separated preference list. A
    bare "mp4" FORCES codec pairs that can't be stream-copied into mp4
    (vp9+opus — YouTube's routine bestvideo+bestaudio pick) into the
    container anyway, and ffmpeg's merge then fails — an option turning a
    working download into an error. The "/mkv" tail is the escape hatch.
    """

    def test_mp4_request_carries_the_mkv_fallback(self):
        over = dlo.ydl_overrides({"container": "mp4"})
        assert over["merge_output_format"] == "mp4/mkv"

    def test_mkv_request_is_literal(self):
        # mkv holds anything — no fallback needed, and "mkv/mkv" would be odd.
        over = dlo.ydl_overrides({"container": "mkv"})
        assert over["merge_output_format"] == "mkv"

    def test_thumbnail_without_container_steers_away_from_webm(self):
        # EmbedThumbnail hard-raises on webm; an unconstrained YouTube merge
        # routinely produces webm. Cover-art embedding must pick a container
        # that can hold the art.
        over = dlo.ydl_overrides({"thumbnail": True})
        assert over["merge_output_format"] == "mp4/mkv"

    def test_explicit_container_wins_over_the_thumbnail_steer(self):
        over = dlo.ydl_overrides({"thumbnail": True, "container": "mkv"})
        assert over["merge_output_format"] == "mkv"

    def test_no_container_no_thumbnail_leaves_merge_format_alone(self):
        # Anything here would silently change what every subtitles/metadata
        # request downloads — merge container stays yt-dlp's choice.
        over = dlo.ydl_overrides({"subtitles": "file", "metadata": True})
        assert "merge_output_format" not in over
