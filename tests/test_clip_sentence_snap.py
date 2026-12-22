# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Clips start and end on whole sentences. Measured on a real clip run (Kennedy at Rice, 1962): 6 of 9
suggestions began or ended inside a sentence. Numbers below are from that run."""
from backend.services.clip_windows import _snap_to_sentence_boundaries as snap

SEGS = [
    {"start": 379.5, "end": 385.3, "text": "We have vowed that we shall not see space filled with weapons of mass destruction"},
    {"start": 385.3, "end": 389.1, "text": "but with instruments of knowledge and understanding."},
    {"start": 389.8, "end": 394.8, "text": "Yet the vows of this nation can only be fulfilled"},
    {"start": 394.8, "end": 400.7, "text": "if we in this nation are first and therefore we intend to be first."},
    {"start": 438.8, "end": 446.2, "text": "and new rights to be won, and they must be won for the progress of all people."},
    {"start": 447.2, "end": 453.8, "text": "For space science has no conscience of its own."},
    {"start": 454.8, "end": 459.0, "text": "Whether it will become a force for good or ill depends on man."},
    {"start": 491.3, "end": 498.3, "text": "But I do say that space can be explored without feeding the fires of war,"},
    {"start": 498.3, "end": 505.1, "text": "without repeating the mistakes that man has made around this globe of ours."},
]


def _one(a, b, segs=SEGS, **kw):
    w = snap([{"start": a, "end": b}], segs, **kw)[0]
    return w["start"], w["end"]


def test_end_reaches_the_punchline_instead_of_the_line_break():
    assert _one(379.5, 395.0) == (379.5, 400.7)


def test_start_goes_back_to_the_sentence_and_end_goes_on():
    assert _one(452.0, 499.0) == (447.2, 505.1)


def test_a_close_sentence_edge_still_wins_in_either_direction():
    assert _one(446.9, 460.2) == (447.2, 459.0)


def test_pinned_maximum_is_kept():
    a, b = _one(379.5, 395.0, max_duration=16)
    assert b - a <= 16


def test_extension_never_runs_into_the_next_clip():
    out = snap([{"start": 379.5, "end": 395.0}, {"start": 396.0, "end": 459.0}], SEGS)
    out.sort(key=lambda w: w["start"])
    assert out[0]["end"] <= out[1]["start"]


def test_an_end_in_the_pause_after_a_sentence_does_not_grow():
    segs = [{"start": 0, "end": 20, "text": "Then we must be bold."}, {"start": 31, "end": 35, "text": "I am doing all the work."}]
    assert _one(0, 29.5, segs) == (0, 29.5)


def test_touching_clips_never_come_out_overlapping():
    # real lines 301.8-359.0: the shared boundary falls inside a sentence, so both want the same gap
    segs = [{"start": 281.3, "end": 300.0, "text": "One thought."}, {"start": 301.0, "end": 311.9, "text": "a line that goes"},
            {"start": 311.9, "end": 320.0, "text": "on and on."}, {"start": 321.0, "end": 366.5, "text": "The rest."}]
    a, b = snap([{"start": 281.3, "end": 310.1}, {"start": 310.1, "end": 359.0}], segs, min_duration=15, max_duration=60)
    assert a["end"] <= b["start"] + 0.01


def test_chinese_punctuation_counts():
    segs = [{"start": 0, "end": 5, "text": "我们选择登月"}, {"start": 5, "end": 10, "text": "因为这很难。"}]
    assert _one(0, 5.1, segs) == (0, 10)


def test_a_transcript_without_punctuation_behaves_as_before():
    segs = [{"start": 0, "end": 10, "text": "one"}, {"start": 10, "end": 20, "text": "two"}, {"start": 20, "end": 30, "text": "three"}]
    assert _one(0.5, 18.5, segs) == (0, 20)
    assert _one(5.0, 25.0, segs) == (5.0, 25.0)


def test_suggestions_are_snapped_too():
    import inspect
    from backend.core import task_runner as clips
    assert "_snap_to_sentence_boundaries(" in inspect.getsource(clips.run_suggest_clips)
