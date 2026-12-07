# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Scout shows its best results first, and says when a platform's search did not run.

  1. A scout's results came back WORST-first: a scout stores its rows best
     first, so the best row has the oldest `created_at`, and the route read
     `ORDER BY created_at DESC`. The route also left out `views_per_hour` and
     `outlier_score`, so the Scout page's chips never rendered.
  2. Channel baselines went to 15 channels taken from a `set`: which videos
     could show an outlier chip was arbitrary.
  3. A search that did not run (no key) was an empty list and a log line: the
     scout read as "nothing is trending", and a keyword retry ran on the
     user's AI key for a search that could never answer.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest

from backend.agents.scout import (
    MAX_BASELINE_CHANNELS,
    ScoutAgent,
    _ranking_score,
    search_problem_message,
)


@pytest.fixture(scope="module", autouse=True)
def _schema():
    from backend.database import init_db
    asyncio.run(init_db())


def _row(video_id: str, score: float, **over) -> dict:
    base = {
        "video_id": video_id, "platform": "youtube",
        "video_url": f"https://youtube.com/watch?v={video_id}",
        "title": f"Title {video_id}", "author": "Someone",
        "views": 1000, "likes": 10, "comments": 1,
        "virality_score": score, "views_per_hour": 1234.5, "outlier_score": 6.2,
    }
    base.update(over)
    return base


async def _store(job_id: str, niche: str, rows: list[dict]):
    """What ScoutAgent.run does before saving: best first."""
    rows = sorted(rows, key=lambda r: r["virality_score"], reverse=True)
    return await ScoutAgent()._save_results(rows, job_id, niche, "local")


# ── 1. best first, and the chips' fields ────────────────────────────────────

@pytest.mark.asyncio
async def test_a_scouts_results_come_back_best_first_with_chip_fields():
    from backend.api.scout import get_scout_results

    tag = uuid4().hex[:8]
    job = f"job-{tag}"
    await _store(job, "cats", [_row(f"{tag}-low", 10.0), _row(f"{tag}-top", 90.0), _row(f"{tag}-mid", 50.0)])

    out = await get_scout_results(job_id=job, limit=50, offset=0, sort=None)
    assert out["total"] == 3
    assert [r["virality_score"] for r in out["results"]] == [90.0, 50.0, 10.0]
    assert out["results"][0]["views_per_hour"] == 1234.5
    assert out["results"][0]["outlier_score"] == 6.2

    # An unknown sort reads as the default; `newest` is the old order.
    odd = await get_scout_results(job_id=job, limit=50, offset=0, sort="banana")
    assert [r["id"] for r in odd["results"]] == [r["id"] for r in out["results"]]
    old = await get_scout_results(job_id=job, limit=50, offset=0, sort="newest")
    assert [r["virality_score"] for r in old["results"]] == [10.0, 50.0, 90.0]


@pytest.mark.asyncio
async def test_equal_scores_keep_one_order_across_pages():
    from backend.api.scout import get_scout_results

    tag = uuid4().hex[:8]
    job = f"job-{tag}"
    await _store(job, "ties", [_row(f"{tag}-{i}", 40.0) for i in range(6)])

    whole = await get_scout_results(job_id=job, limit=50, offset=0, sort=None)
    paged = []
    for offset in (0, 2, 4):
        paged += (await get_scout_results(job_id=job, limit=2, offset=offset, sort=None))["results"]
    assert [r["id"] for r in paged] == [r["id"] for r in whole["results"]]
    assert len({r["id"] for r in paged}) == 6
    # and it is the scout's own order
    assert [r["video_id"] for r in whole["results"]] == [f"{tag}-{i}" for i in range(6)]


@pytest.mark.asyncio
async def test_all_results_newest_scout_first_and_best_first_inside_it():
    from backend.api.scout import get_scout_results

    tag = uuid4().hex[:8]
    first, second = f"job-{tag}-1", f"job-{tag}-2"
    await _store(first, "one", [_row(f"{tag}-a", 20.0), _row(f"{tag}-b", 95.0)])
    await asyncio.sleep(1.1)        # created_at has second resolution
    await _store(second, "two", [_row(f"{tag}-c", 30.0), _row(f"{tag}-d", 60.0)])

    out = await get_scout_results(job_id=None, limit=500, offset=0, sort=None)
    mine = [r["video_id"] for r in out["results"] if r["video_id"].startswith(tag)]
    # The newer scout leads although the older one holds the highest score.
    assert mine == [f"{tag}-d", f"{tag}-c", f"{tag}-b", f"{tag}-a"]


# ── 2. baselines for the top-scored channels ────────────────────────────────

@pytest.mark.asyncio
async def test_baselines_are_read_for_the_top_scored_results_channels(monkeypatch):
    published = (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()

    def results():
        out = [{"platform": "youtube", "video_id": f"v{i}",
                "author_url": f"https://youtube.com/channel/UCchan{i:02d}",
                "views": 1000 * (i + 1), "likes": 10 * (i + 1), "comments": 0,
                "upload_date": published} for i in range(25)]
        # a second video of the best channel must not take a second slot
        out.append({"platform": "youtube", "video_id": "v-extra",
                    "author_url": "https://youtube.com/channel/UCchan24",
                    "views": 500, "likes": 1, "comments": 0, "upload_date": published})
        out.append({"platform": "youtube", "video_id": "v-none", "author_url": None, "views": 9})
        return out

    seen = {}

    async def fake_baselines(channel_ids, api_key):
        seen["ids"] = list(channel_ids)
        return {}

    monkeypatch.setattr("backend.core.api_keys.get_youtube_api_key", lambda _s: "k")
    monkeypatch.setattr("backend.services.outlier_detection_service.batch_get_channel_baselines",
                        fake_baselines)

    rows = results()
    await ScoutAgent()._enrich_with_outlier_scores(rows, ["youtube"], None)
    picked = seen["ids"]

    ranked = sorted((r for r in rows if r.get("author_url")), key=_ranking_score, reverse=True)
    expected = []
    for r in ranked:
        cid = r["author_url"].rsplit("/", 1)[1]
        if cid not in expected:
            expected.append(cid)
    assert picked[0] == "UCchan24"                 # the strongest result's channel leads
    assert picked == expected[:MAX_BASELINE_CHANNELS]
    assert len(picked) == MAX_BASELINE_CHANNELS == 15

    await ScoutAgent()._enrich_with_outlier_scores(results(), ["youtube"], None)
    assert seen["ids"] == picked                   # the same choice every time


# ── 3. a search that did not run says so ────────────────────────────────────

@pytest.fixture()
def bus(monkeypatch):
    sent, warnings = [], []

    async def send(msg, user_id="local"):
        sent.append(msg)

    async def progress(*a, **k):
        return None

    async def warn(constraint, message, severity="warning", wizard_id=None, user_id="local"):
        warnings.append({"constraint": constraint, "message": message, "severity": severity})

    from backend.core.ws_manager import ws_manager
    monkeypatch.setattr(ws_manager, "send", send)
    monkeypatch.setattr(ws_manager, "send_progress", progress)
    monkeypatch.setattr(ws_manager, "send_constraint_warning", warn)
    return {"sent": sent, "warnings": warnings}


@pytest.fixture()
def refine(monkeypatch):
    calls = []

    async def fake(platform, niche, user_settings):
        calls.append(platform)
        return None
    monkeypatch.setattr("backend.core.ai_retry.ai_refine_search", fake)

    async def no_fallback(self, *a, **k):
        return []
    monkeypatch.setattr(ScoutAgent, "_ai_raw_search_fallback", no_fallback)
    return calls


async def _scout(platforms) -> str:
    from backend.agents.job_helper import create_job
    from backend.database import AsyncSessionLocal
    from backend.models.job import Job
    jid = (await create_job("scout", "local", {})).id
    await ScoutAgent().run(jid, f"niche-{uuid4().hex[:6]}", platforms)
    async with AsyncSessionLocal() as db:
        return (await db.get(Job, jid)).status


@pytest.mark.parametrize("platform", ["tiktok", "douyin", "youtube"])
def test_a_missing_key_is_said_not_only_logged(platform, bus, refine, monkeypatch):
    from backend.config import settings
    monkeypatch.setattr("backend.core.api_keys.get_youtube_api_key", lambda _s: "")
    monkeypatch.setattr(settings, "TIKHUB_API_KEY", "")

    status = asyncio.run(_scout([platform]))

    assert [w["constraint"] for w in bus["warnings"]] == [f"{platform}_scout"]
    assert bus["warnings"][0]["message"] == search_problem_message(platform, "no_key")
    msg = bus["warnings"][0]["message"]
    # it says where the key goes: Settings for YouTube; the chat wizard or .env for TikTok / Douyin
    assert ("Settings" in msg) if platform == "youtube" else ("chat" in msg and "TIKHUB_API_KEY" in msg)
    assert refine == []                         # other keywords can't fix a missing key
    assert status == "success"                  # the scout still ends


def test_a_search_that_ran_and_found_nothing_does_not_warn(bus, refine, monkeypatch):
    async def nothing(self, platform, niche, user_settings, user_id="local"):
        self._search_problems.pop(platform, None)
        return []
    monkeypatch.setattr(ScoutAgent, "_scout_platform", nothing)

    asyncio.run(_scout(["tiktok"]))

    assert bus["warnings"] == []
    assert refine == ["tiktok"]                 # the keyword retry is for exactly this case


def test_a_platform_that_raises_warns_without_the_exception_text(bus, refine, monkeypatch):
    async def boom(self, platform, niche, user_settings, user_id="local"):
        raise RuntimeError("HttpError 403 quotaExceeded key=AIzaSECRET")
    monkeypatch.setattr(ScoutAgent, "_scout_platform", boom)

    status = asyncio.run(_scout(["youtube"]))

    assert [w["constraint"] for w in bus["warnings"]] == ["youtube_scout"]
    assert "AIza" not in bus["warnings"][0]["message"] and "quota" not in bus["warnings"][0]["message"]
    assert bus["warnings"][0]["message"] == search_problem_message("youtube", "failed")
    assert status in ("success", "failed")


def test_every_reason_has_a_sentence_and_names_the_platform():
    for reason in ("no_key", "failed", "?"):
        for platform, name in (("tiktok", "TikTok"), ("douyin", "Douyin"), ("youtube", "YouTube")):
            assert name in search_problem_message(platform, reason)
