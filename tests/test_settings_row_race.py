# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""One `user_settings` row per user, even when first-boot callers race.

On a fresh data dir, first-boot requests fired together could each read "no
row" and insert one: several `user_id="local"` rows, and from
then on every `scalar_one_or_none()` read raised MultipleResultsFound, so
`GET /api/settings` and the chat socket failed for that install for good.
Every get-or-create site read "no row" before any of them inserted one.

The race is made deterministic here: each session's first SELECT on
`user_settings` waits at a barrier until every racer has read, so all of them
see an empty table before any writes, the exact interleaving of the bug.
"""
import asyncio
from pathlib import Path

import pytest
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from backend.database import AsyncSessionLocal, init_db
from backend.models.user_settings import UserSettings


def _first_settings_read_waits_for(barrier: asyncio.Barrier, monkeypatch):
    """Hold each session's first SELECT on user_settings at `barrier`."""
    real_execute = AsyncSession.execute
    seen: set[int] = set()

    async def execute(self, statement, *args, **kwargs):
        result = await real_execute(self, statement, *args, **kwargs)
        is_settings_read = getattr(statement, "is_select", False) and "user_settings" in str(statement)
        if is_settings_read and id(self) not in seen:
            seen.add(id(self))
            try:
                await asyncio.wait_for(barrier.wait(), timeout=3)
            except (asyncio.TimeoutError, asyncio.BrokenBarrierError):
                pass
        return result

    monkeypatch.setattr(AsyncSession, "execute", execute)


async def _local_rows() -> int:
    async with AsyncSessionLocal() as db:
        return (await db.execute(
            select(func.count()).select_from(UserSettings).where(UserSettings.user_id == "local")
        )).scalar_one()


async def _empty_local():
    await init_db()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(UserSettings).where(UserSettings.user_id == "local"))
        await db.commit()


@pytest.mark.asyncio
async def test_first_boot_callers_racing_leave_one_settings_row(monkeypatch, caplog):
    """Three real creation sites at once on an empty table: one row, and it
    carries what each of them wrote."""
    import logging
    caplog.set_level(logging.DEBUG, logger="backend.models.user_settings")
    from backend.api import chat as chat_api
    from backend.api import settings as settings_api

    await _empty_local()
    _first_settings_read_waits_for(asyncio.Barrier(3), monkeypatch)

    results = await asyncio.gather(
        settings_api.update_settings(settings_api.SettingsUpdate(music_genre="cinematic")),
        settings_api.update_settings(settings_api.SettingsUpdate(caption_enabled=False)),
        chat_api._handle_wizard_step({"field": "tiktok_cookie", "value": "sessionid=abc"}, "local"),
        return_exceptions=True,
    )
    monkeypatch.undo()

    assert not [r for r in results if isinstance(r, BaseException)], results
    assert await _local_rows() == 1
    async with AsyncSessionLocal() as db:
        row = (await db.execute(select(UserSettings).where(UserSettings.user_id == "local"))).scalar_one()
    assert row.music_genre == "cinematic"
    assert row.caption_enabled is False
    assert row.tiktok_cookie_encrypted
    # The two losers really raced: each hit the unique index and re-read.
    assert sum("created concurrently" in r.message for r in caplog.records) == 2


@pytest.mark.asyncio
async def test_shared_helper_returns_the_one_row(monkeypatch):
    """The helper itself, two sessions racing: both get the same row id."""
    from backend.models.user_settings import get_or_create_settings

    await _empty_local()
    _first_settings_read_waits_for(asyncio.Barrier(2), monkeypatch)

    async def create():
        async with AsyncSessionLocal() as db:
            row = await get_or_create_settings(db)
            await db.commit()
            return row.id

    ids = await asyncio.gather(create(), create())
    monkeypatch.undo()
    assert ids[0] == ids[1]
    assert await _local_rows() == 1

    # An existing row is returned as is, nothing inserted.
    async with AsyncSessionLocal() as db:
        again = await get_or_create_settings(db)
        await db.commit()
    assert again.id == ids[0] and await _local_rows() == 1


# ── The startup migration ────────────────────────────────────────────────────

# The table as an already-shipped build created it: user_id indexed, NOT unique.
_OLD_SCHEMA = [
    "CREATE TABLE user_settings (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id VARCHAR(36), "
    "preferred_tts_voice VARCHAR(10), music_genre VARCHAR(200), ai_api_key_encrypted TEXT, "
    "music_enabled BOOLEAN, upload_to_tiktok BOOLEAN, created_at DATETIME NOT NULL, updated_at DATETIME)",
    "CREATE INDEX ix_user_settings_user_id ON user_settings (user_id)",
]


async def _scratch_engine(tmp_path: Path):
    eng = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'old.db'}")
    async with eng.begin() as conn:
        for stmt in _OLD_SCHEMA:
            await conn.execute(text(stmt))
    return eng


async def _insert(conn, **row):
    cols = ", ".join(row)
    marks = ", ".join(f":{k}" for k in row)
    await conn.execute(text(f"INSERT INTO user_settings ({cols}) VALUES ({marks})"), row)


async def _rows(eng):
    async with eng.connect() as conn:
        return (await conn.execute(text(
            "SELECT id, user_id, preferred_tts_voice, music_genre, ai_api_key_encrypted, music_enabled, upload_to_tiktok "
            "FROM user_settings ORDER BY id"
        ))).all()


async def _unique_index(eng) -> bool:
    async with eng.connect() as conn:
        idx = (await conn.execute(text("PRAGMA index_list(user_settings)"))).all()
        for row in idx:
            if row[2]:  # unique
                cols = (await conn.execute(text(f"PRAGMA index_info({row[1]})"))).all()
                if [c[2] for c in cols] == ["user_id"]:
                    return True
    return False


@pytest.mark.asyncio
async def test_migration_keeps_the_newest_row_and_adds_the_unique_index(tmp_path, caplog):
    import logging
    from backend.database import _one_settings_row_per_user
    caplog.set_level(logging.WARNING, logger="backend.database")

    eng = await _scratch_engine(tmp_path)
    async with eng.begin() as conn:
        # The repro's shape: three rows inside one millisecond; the newest got
        # the language, an older one got the token; "other" has one row.
        await _insert(conn, user_id="local", created_at="2026-12-20 05:46:35.820340",
                      updated_at="2026-12-20 05:46:35.823704", preferred_tts_voice="en", music_enabled=1)
        await _insert(conn, user_id="local", created_at="2026-12-20 05:46:35.820775",
                      updated_at="2026-12-20 05:46:35.820776", ai_api_key_encrypted="SECRET-VALUE-123",
                      preferred_tts_voice="fr", music_enabled=0)
        await _insert(conn, user_id="local", created_at="2026-12-20 05:46:35.819833",
                      updated_at=None, music_genre="cooking")
        await _insert(conn, user_id="other", created_at="2026-12-20 05:00:00", updated_at=None)
        await _insert(conn, user_id=None, created_at="2026-12-20 05:00:00", updated_at=None)
        await _insert(conn, user_id=None, created_at="2026-12-20 05:00:00", updated_at=None)

    async with eng.begin() as conn:
        removed = await _one_settings_row_per_user(conn)
    assert removed == 2

    rows = await _rows(eng)
    local = [r for r in rows if r.user_id == "local"]
    assert len(local) == 1
    kept = local[0]
    assert kept.id == 1                                 # the newest updated_at
    assert kept.preferred_tts_voice == "en"                     # its own values win
    assert kept.music_enabled == 1
    assert kept.ai_api_key_encrypted == "SECRET-VALUE-123"  # an empty column is filled from a removed row
    assert kept.music_genre == "cooking"
    assert [r.id for r in rows if r.user_id == "other"] == [4]   # a lone row is never touched
    assert len([r for r in rows if r.user_id is None]) == 2      # NULL user_id is not a duplicate
    assert await _unique_index(eng)

    # The log names each removed row and its non-default COLUMNS, never a value.
    log = "\n".join(r.getMessage() for r in caplog.records)
    assert "row 2 non-default columns: ai_api_key_encrypted, music_enabled, preferred_tts_voice" in log
    assert "row 3 non-default columns: music_genre" in log
    assert "SECRET-VALUE-123" not in log and "cooking" not in log
    assert "removed 2 duplicate row(s) in total" in log

    # The index now refuses a second row for the same user.
    with pytest.raises(Exception):
        async with eng.begin() as conn:
            await _insert(conn, user_id="local", created_at="2026-12-20 06:00:00")
    await eng.dispose()


@pytest.mark.asyncio
async def test_migration_is_a_noop_on_a_clean_db_and_safe_twice(tmp_path):
    from backend.database import _one_settings_row_per_user

    eng = await _scratch_engine(tmp_path)
    async with eng.begin() as conn:
        await _insert(conn, user_id="local", created_at="2026-12-20 05:00:00",
                      updated_at="2026-12-20 05:00:01", preferred_tts_voice="es")
    before = await _rows(eng)

    for _ in range(2):
        async with eng.begin() as conn:
            assert await _one_settings_row_per_user(conn) == 0
        assert await _rows(eng) == before
        assert await _unique_index(eng)
    await eng.dispose()


@pytest.mark.asyncio
async def test_migration_on_a_db_without_the_table_does_nothing(tmp_path):
    from backend.database import _one_settings_row_per_user

    eng = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'empty.db'}")
    async with eng.begin() as conn:
        assert await _one_settings_row_per_user(conn) == 0
    await eng.dispose()


@pytest.mark.asyncio
async def test_init_db_leaves_the_app_db_with_the_unique_index():
    await init_db()
    async with AsyncSessionLocal() as db:
        idx = (await db.execute(text("PRAGMA index_list(user_settings)"))).all()
    assert any(r[1] == "uq_user_settings_user_id" and r[2] for r in idx), idx


@pytest.mark.asyncio
async def test_a_kept_rows_choice_wins_over_a_removed_copys_and_the_loss_is_named(tmp_path, caplog):
    """The kept row's 0 stays 0 when a removed copy has 1; the log says which
    row held a non-default upload_to_tiktok."""
    import logging
    from backend.database import _one_settings_row_per_user
    caplog.set_level(logging.WARNING, logger="backend.database")

    eng = await _scratch_engine(tmp_path)
    async with eng.begin() as conn:
        await _insert(conn, user_id="local", created_at="2026-12-20 05:00:00",
                      updated_at="2026-12-20 05:00:00", upload_to_tiktok=1)
        await _insert(conn, user_id="local", created_at="2026-12-20 05:00:00",
                      updated_at="2026-12-20 05:00:09", upload_to_tiktok=0)
    async with eng.begin() as conn:
        assert await _one_settings_row_per_user(conn) == 1

    (kept,) = await _rows(eng)
    assert kept.id == 2 and kept.upload_to_tiktok == 0
    assert "row 1 non-default columns: upload_to_tiktok" in "\n".join(r.getMessage() for r in caplog.records)
    await eng.dispose()


@pytest.mark.asyncio
async def test_with_no_updated_at_anywhere_the_lowest_id_wins(tmp_path):
    from backend.database import _one_settings_row_per_user

    eng = await _scratch_engine(tmp_path)
    async with eng.begin() as conn:
        for lang in ("en", "fr", "es"):
            await _insert(conn, user_id="local", created_at="2026-12-20 05:00:00",
                          updated_at=None, preferred_tts_voice=lang)
    async with eng.begin() as conn:
        assert await _one_settings_row_per_user(conn) == 2

    (kept,) = await _rows(eng)
    assert kept.id == 1 and kept.preferred_tts_voice == "en"
    await eng.dispose()


@pytest.mark.asyncio
async def test_a_failed_unique_index_is_an_error_that_says_creation_is_not_race_safe(tmp_path, caplog):
    import logging
    from backend.database import _one_settings_row_per_user
    caplog.set_level(logging.WARNING, logger="backend.database")

    eng = await _scratch_engine(tmp_path)
    async with eng.begin() as conn:
        # A table holding the index's name makes CREATE INDEX fail.
        await conn.execute(text("CREATE TABLE uq_user_settings_user_id (x INTEGER)"))
        assert await _one_settings_row_per_user(conn) == 0

    errors = [r for r in caplog.records if r.levelno == logging.ERROR]
    assert errors and "NO LONGER race-safe" in errors[0].getMessage()
    assert not await _unique_index(eng)
    await eng.dispose()


@pytest.mark.asyncio
async def test_a_new_row_is_committed_by_the_helper_even_if_the_caller_rolls_back():
    """SQLite: the helper's SAVEPOINT is the outermost one, so its release
    commits the new row; the caller's rollback undoes only its own fields."""
    from backend.models.user_settings import get_or_create_settings

    await _empty_local()
    async with AsyncSessionLocal() as db:
        row = await get_or_create_settings(db)
        row.music_genre = "cinematic"
        await db.rollback()
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(UserSettings).where(UserSettings.user_id == "local"))).scalars().all()
    assert len(rows) == 1 and rows[0].music_genre != "cinematic"
