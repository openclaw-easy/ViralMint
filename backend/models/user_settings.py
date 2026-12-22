# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
import logging

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Float, Index, select
from sqlalchemy.exc import IntegrityError
from backend.database import Base
from backend.models.base import TimestampMixin

logger = logging.getLogger(__name__)

# One row per user. Without it, first-boot callers that each read "no row"
# inserted one apiece, and every later scalar_one_or_none() read raised
# MultipleResultsFound. A fresh DB gets the index from create_all; an
# existing one from backend/database.py's _one_settings_row_per_user, which
# removes duplicates first.
SETTINGS_UNIQUE_INDEX = "uq_user_settings_user_id"


class UserSettings(Base, TimestampMixin):
    __tablename__ = "user_settings"
    __table_args__ = (Index(SETTINGS_UNIQUE_INDEX, "user_id", unique=True),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(36), default="local", index=True)  # SaaS-ready

    # ── AI Provider (BYOK) ─────────────────────────────
    ai_provider = Column(String(20), default="openai")              # "anthropic" | "openai" | "openrouter" | "openai_compatible"
    ai_model = Column(String(100), nullable=True)                   # Optional model override
    ai_api_key_encrypted = Column(Text, nullable=True)              # Optional per-user key (overrides .env)
    ai_base_url = Column(String(500), nullable=True)                # OpenAI-compatible provider endpoint

    # ── Service API keys (BYOK — override .env per-user) ──
    youtube_api_key_encrypted = Column(Text, nullable=True)         # YouTube Data API v3 key

    # ── Scout credentials (user-specific cookies) ──────
    douyin_cookie_encrypted = Column(Text, nullable=True)
    douyin_cookie_set_at = Column(DateTime, nullable=True)

    tiktok_cookie_encrypted = Column(Text, nullable=True)
    tiktok_cookie_set_at = Column(DateTime, nullable=True)

    # ── YouTube upload OAuth ───────────────────────────
    youtube_credentials_json_encrypted = Column(Text, nullable=True)
    youtube_channel_title = Column(String(200), nullable=True)

    # ── TikTok upload (dual method) ────────────────────
    tiktok_upload_token_encrypted = Column(Text, nullable=True)   # OAuth access token
    tiktok_upload_token_expiry = Column(DateTime, nullable=True)
    tiktok_upload_refresh_token_encrypted = Column(Text, nullable=True)

    # ── My Channels (connected by URL — no OAuth needed) ──
    my_youtube_channel_url = Column(Text, nullable=True)
    my_youtube_channel_id = Column(String(100), nullable=True)
    my_tiktok_profile_url = Column(Text, nullable=True)

    # ── Video generation ───────────────────────────────
    preferred_voice_id = Column(String(100), nullable=True)  # Provider-specific voice ID
    whisper_quality = Column(String(20), default="balanced")  # fast|balanced|accurate|best

    # ── TTS Provider ───────────────────────────────────
    tts_provider = Column(String(20), default="edge_tts")  # edge_tts|openai_tts
    preferred_tts_voice = Column(String(200), nullable=True)

    # ── Caption Style ──────────────────────────────────
    caption_style = Column(String(20), default="viral")  # viral|classic|bold|none
    caption_enabled = Column(Boolean, default=True)
    caption_emoji_style = Column(String(20), default="moderate")  # none|minimal|moderate|heavy
    auto_zoom_enabled = Column(Boolean, default=False)

    # ── Sound Effects ──────────────────────────────────
    sfx_enabled = Column(Boolean, default=True)
    sfx_style = Column(String(20), default="moderate")  # none|minimal|moderate|heavy

    # ── Background Music ───────────────────────────────
    music_enabled = Column(Boolean, default=True)
    music_genre = Column(String(20), default="lofi")  # lofi|cinematic|upbeat|ambient|corporate
    music_volume_db = Column(Float, default=-14.0)

    # ── Instagram Upload ───────────────────────────────
    instagram_access_token_encrypted = Column(Text, nullable=True)
    instagram_user_id = Column(String(100), nullable=True)

    # ── Upload preferences ─────────────────────────────
    upload_to_youtube = Column(Boolean, default=True)
    upload_to_tiktok = Column(Boolean, default=False)
    tiktok_default_privacy = Column(String(30), default="PUBLIC_TO_EVERYONE")


async def get_or_create_settings(db, user_id: str = "local") -> UserSettings:
    """The user's settings row, created if there is none yet. Race-safe.

    The ONE get-or-create for `user_settings`: two callers that both read
    "no row" used to insert one each. Here the insert runs in a SAVEPOINT
    against the unique index on `user_id`; the loser of a race rolls back to
    it and reads the winner's row.

    ⚠️ A NEW row is COMMITTED here, not only flushed: with SQLite (pysqlite /
    aiosqlite) the read before it opens no transaction, so the SAVEPOINT is
    the outermost one and its RELEASE commits. The caller then sets its fields
    and commits them as before; if the caller rolls back instead, only its
    field writes are undone and a default row stays (the same row the next
    caller would create). Call it before adding anything else to the session:
    that would be committed with the new row.
    """
    query = select(UserSettings).where(UserSettings.user_id == user_id).order_by(UserSettings.id).limit(1)
    row = (await db.execute(query)).scalar_one_or_none()  # limit(1): never MultipleResultsFound
    if row is not None:
        return row
    try:
        async with db.begin_nested():
            row = UserSettings(user_id=user_id)
            db.add(row)
            await db.flush()  # inside the savepoint, so a lost race rolls back only this
    except IntegrityError:
        # Another caller created it between our read and our insert.
        logger.debug("user_settings row for %r was created concurrently; using that one", user_id)
        row = (await db.execute(query)).scalar_one_or_none()  # limit(1): never MultipleResultsFound
        if row is None:
            raise
    return row
