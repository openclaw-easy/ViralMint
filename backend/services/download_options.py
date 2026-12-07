# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Per-download yt-dlp options — the single source of truth.

WHY THIS MODULE EXISTS
Downloading is the most load-bearing feature in the app, and it is reached
from several places: the Video Download tool page, the chat planner's
`download_url` action, channel batch downloads, and the internal scout path.
Letting each one build its own yt-dlp option dict is how the download ladder
gets bypassed and how the surfaces drift apart on what "1080p" means. So the
vocabulary, the validation and the translation to yt-dlp live here once, and
every caller takes the same road.

THE SAFETY PROPERTY THAT SHAPES EVERYTHING BELOW
`normalize(None)` and `normalize({})` return {}, and `format_chain(None)`
returns None, which callers MUST treat as "use opts.FORMAT_CHAIN", the
standard download (`ladder(DEFAULT_MAX_RES)` under the shared `format_sort`).
Options are strictly opt-in.

The second property: a quality request must never turn a download that would
have worked into a failure. Every capped ladder therefore ENDS in the same
unconstrained steps the default chain uses. If a source has nothing at or
below the requested size, the user gets the closest larger file rather than
an error — and the download reports what it delivered (`width`, `height`, and
`short_side`, the delivered quality's number) so the UI can say so instead of
quietly implying the cap was honoured.

NOT HANDLED HERE, ON PURPOSE
There is no "audio only" or "subtitles only" quality. `download_video`
already extracts a companion .mp3 next to every video for the transcript
pipeline, and the Export Subtitles tool already turns a video into an
.srt/.vtt. This module covers options that modify the VIDEO download —
including embedding subtitles/thumbnail/metadata INTO the container, which no
existing path does.
"""

from __future__ import annotations

import re

# WHAT A QUALITY MEANS
# A quality names the SHORT side of the picture, as it does everywhere else:
# "1080p" is 1920x1080, 1080x1920 and 1080x1080 alike. A cap of N is said in
# the two places yt-dlp chooses a format, both built here from the same N:
#
#   * the first step of the format chain (`first_step`) admits only formats N or
#     smaller on their short side: format SELECTORS gate eligibility;
#   * the sort (`format_sort`) carries `res:N`: yt-dlp's `res` IS the short side
#     ("calculated as the smallest dimension"), and `res:N` prefers the largest
#     format at most N, else the smallest above. Format SORT picks the best of
#     what's eligible, at every step of the chain.
#
# Until 2026-12-01 the gate was `bestvideo[height<=N]`, and height is the LONG
# side of a vertical video: it threw away a Short's 1080x1920 and 720x1280
# streams before the sort could choose. Every YouTube Short downloaded with
# defaults came down at 608x1080 (a VP9 in an MKV), a 1080x1920 TikTok at
# 576x1024, a Short asked at 720p at 360x640 (measured 2026-12-01; the 1080 gate
# is from 2026-05-04). And no quality changed the sort, whose fixed `res:1080`
# beat every larger ask: "4K" and "1440p" came down at 1080p.

#: The standard ceiling: what a download that names no quality gets.
DEFAULT_MAX_RES = 1080

#: Quality id → the largest short side it asks for.
#: "best" asks for none: no gate and no sort of its own, so it keeps the shared
#: sort's 1080 preference it has always had (since the Video Download page
#: shipped it as its default, 2026-08-15). Lifting that is a product decision,
#: not this fix: YouTube serves 1440p and 4K only as VP9 or AV1, the sort then
#: takes VP9, and VP9 merges into an MKV QuickTime can't open, at about four
#: times the bytes of 1080p. An explicit "2160p" or "1440p" is a person asking
#: for exactly that, so those now get it.
QUALITY_MAX_RES: dict[str, int | None] = {
    "best": None,
    "2160p": 2160,
    "1440p": 1440,
    "1080p": 1080,
    "720p": 720,
    "480p": 480,
}

QUALITY_CHOICES = tuple(QUALITY_MAX_RES)

# The unconstrained steps every ladder ends with: the best video merged with the
# best audio, then the single best stream.
_UNCAPPED_TAIL = ["bestvideo+bestaudio/best", "best"]


def first_step(max_res: int) -> str:
    """The format chain's first step for a cap of `max_res` on the SHORT side:
    the best video stream that small merged with the best audio, else the best
    single file that small, else the best single file (the sort then takes the
    closest size above).

    A selector can't name the short side (yt-dlp's `res` exists only in the
    sort), so the cap is said per shape, portrait first: `width` for a picture
    narrower than it is tall (`aspect_ratio` < 1, which yt-dlp works out from
    width and height), `height` for everything else, including a format that
    reports no width. The portrait alternative matches nothing on a landscape or
    square source, where this is the old `[height<=N]` step. (An explicit
    quality's old step had no closing `/best`, so a source with nothing that
    small failed it: one attempt lost, and with cookies the policy dropped them.)
    """
    n = int(max_res)
    return (f"bestvideo[aspect_ratio<1][width<={n}]+bestaudio/bestvideo[height<={n}]+bestaudio"
            f"/best[aspect_ratio<1][width<={n}]/best[height<={n}]/best")


def ladder(max_res: int | None) -> list[str]:
    """The format chain for a cap of `max_res` on the short side (None: no cap):
    three different selections for a cap, as policy.decide's NEXT_FORMAT expects."""
    return [first_step(max_res), *_UNCAPPED_TAIL] if max_res else list(_UNCAPPED_TAIL)


def format_sort(max_res: int = DEFAULT_MAX_RES) -> list[str]:
    """yt-dlp's `format_sort` for a video capped at `max_res` on the short side.

    `lang` is FIRST so that on YouTube multi-language videos the ORIGINAL audio
    track wins: yt-dlp's `lang` key prefers the formats whose language is the
    video page's own. Without it, plain `bestaudio` sorted by bitrate alone and
    commonly picked a dub (a Tesla Semi video came down in Portuguese,
    2026-04-30). No-op where formats carry no language. Then the size
    (`res:N`, above), then high fps, then h264+aac (plays everywhere), then the
    smaller file, then the higher bitrate.
    """
    return ["lang", f"res:{int(max_res)}", "fps", "codec:avc:m4a", "size", "br"]


def short_side(width, height) -> int | None:
    """The delivered quality's number: the shorter edge of the picture (1080
    for 1920x1080 and for 1080x1920). With one edge known it is that edge,
    as yt-dlp's `res` does; None when neither is known (Enhanced Download)."""
    sides = [int(s) for s in (width, height) if isinstance(s, (int, float)) and s > 0]
    return min(sides) if sides else None


#: How subtitles are attached. "off" = untouched (today's behaviour — note the
#: downloader ALREADY writes sidecar subs for its own transcript pipeline, so
#: "off" does not mean "no subtitle files exist"; it means the user asked for
#: nothing extra). "embed" muxes them into the container as a selectable
#: track. "file" keeps the sidecar .srt next to the video and leaves it there.
SUBTITLE_MODES = ("off", "embed", "file")

#: Container to remux into. None = whatever yt-dlp's merge produced.
CONTAINER_CHOICES = ("mp4", "mkv")

_MAX_SUB_LANGS = 5

#: A subtitle language code, and nothing else. yt-dlp's `subtitleslangs`
#: accepts REGEXES — ".*" pulls every track a video has, which is the exact
#: fan-out the "all" rejection below exists to prevent, just spelled
#: differently. Since these values can come from an LLM, shape-check them
#: rather than blacklisting the spellings we happened to think of.
_LANG_RE = re.compile(r"^[a-z]{2,3}(-[a-z0-9]{2,8})?$")


def normalize(raw: dict | None) -> dict:
    """Validate + canonicalize a raw options dict from any surface.

    Unknown keys are DROPPED rather than rejected: these dicts can arrive from
    an LLM (the chat planner) as well as from our own UI, and failing a whole
    download because a model invented `--audio-quality` would be a worse
    outcome than ignoring it. Invalid VALUES for known keys are also dropped,
    for the same reason — the result is a plain download, never an exception.

    Returns {} when nothing usable was supplied, which every caller reads as
    "default path, untouched".
    """
    if not isinstance(raw, dict):
        return {}

    out: dict = {}

    q = str(raw.get("quality") or "").strip().lower()
    # Accept the bare numbers people actually type ("1080", "4k") as well as
    # the canonical ids — an LLM will produce both.
    q = {"4k": "2160p", "2k": "1440p", "2160": "2160p", "1440": "1440p",
         "1080": "1080p", "720": "720p", "480": "480p",
         "highest": "best", "max": "best"}.get(q, q)
    if q in QUALITY_MAX_RES:
        out["quality"] = q

    subs = str(raw.get("subtitles") or "").strip().lower()
    if subs in SUBTITLE_MODES and subs != "off":
        out["subtitles"] = subs
        langs = raw.get("sub_langs")
        if isinstance(langs, str):
            langs = [x.strip() for x in langs.split(",")]
        if isinstance(langs, (list, tuple)):
            clean = [str(x).strip().lower() for x in langs if str(x).strip()]
            # Cap the fan-out: "all" (or a ".*" regex — yt-dlp accepts those
            # here) on a heavily-subtitled YouTube video pulls 100+ sidecar
            # files and slows the download for no user benefit.
            # ("all" is itself a valid-looking 3-letter code, so the shape
            # check can't catch it — it needs naming.)
            clean = [x for x in clean
                     if x != "all" and _LANG_RE.match(x)][:_MAX_SUB_LANGS]
            if clean:
                out["sub_langs"] = clean

    container = str(raw.get("container") or "").strip().lower()
    if container in CONTAINER_CHOICES:
        out["container"] = container

    for flag in ("thumbnail", "metadata"):
        if raw.get(flag) is True:
            out[flag] = True

    return out


def format_chain(options: dict | None) -> list[str] | None:
    """Format-selector ladder for these options, or None for the default.

    None is meaningful: it tells the engine to use opts.FORMAT_CHAIN, which is
    what every caller that asks for nothing gets. (It is `ladder(1080)`, the
    same as "1080p", but the shared sort, not a quality's, ranks it.)
    """
    quality = (options or {}).get("quality")
    return ladder(QUALITY_MAX_RES[quality]) if quality in QUALITY_MAX_RES else None


def ydl_overrides(options: dict | None) -> dict:
    """yt-dlp option overrides for these options: a capped quality's sort
    order, subtitles, embeds, container.

    Returns {} for empty options. Postprocessors are appended by the caller so
    they compose with whatever the download path already installed, rather
    than clobbering it.
    """
    # normalize() is idempotent, so calling it here is safe whether the caller
    # passed a raw dict or one this module already cleaned.
    opts = normalize(options)
    if not opts:
        return {}

    over: dict = {}
    post: list[dict] = []

    # A capped quality's size in the sort too, so every step of its ladder
    # prefers it ("best" names none and keeps the shared sort).
    max_res = QUALITY_MAX_RES.get(opts.get("quality"))
    if max_res:
        over["format_sort"] = format_sort(max_res)

    subs = opts.get("subtitles")
    if subs:
        langs = opts.get("sub_langs") or ["en"]
        over["writesubtitles"] = True
        # Auto-generated captions are the only ones most videos have. Without
        # this, "subtitles: on" silently produces nothing on the majority of
        # YouTube URLs — which reads as a broken toggle, not a missing source.
        over["writeautomaticsub"] = True
        over["subtitleslangs"] = langs
        if subs == "embed":
            over["subtitlesformat"] = "srt/best"
            post.append({"key": "FFmpegEmbedSubtitle"})

    if opts.get("thumbnail"):
        over["writethumbnail"] = True
        post.append({"key": "EmbedThumbnail"})

    if opts.get("metadata"):
        # add_chapters mirrors --embed-chapters; the two ride one postprocessor.
        post.append({"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": True})

    # Container is a PREFERENCE, never a mandate. yt-dlp's merge_output_format
    # takes a '/'-separated preference list; a bare "mp4" would FORCE codec
    # pairs that can't be stream-copied into mp4 (vp9+opus — YouTube's usual
    # bestvideo+bestaudio pick) into the container anyway and fail ffmpeg's
    # merge, turning a working download into an error. "mp4/mkv" gives mp4
    # whenever the codecs allow and falls back to mkv otherwise — the same
    # degrade-don't-fail contract the quality ladders follow. The delivered
    # extension is reported back (`ext` in the download summary) so the UI can
    # say "you asked for mp4, this one needed mkv" instead of implying the
    # request was honoured.
    container = opts.get("container")
    if container:
        over["merge_output_format"] = container if container == "mkv" else f"{container}/mkv"
    elif opts.get("thumbnail"):
        # No container chosen but cover-art embedding requested: EmbedThumbnail
        # hard-raises on webm (yt-dlp supports mp3/mkv/mka/ogg/m4a/mp4/mov
        # only), and an unconstrained YouTube merge routinely produces webm.
        # Steer merges toward containers that can hold the art. Single-stream
        # downloads (no merge) can still land on webm — the postprocessor-drop
        # recovery in the download ladder (policy.decide's POSTPROCESSING
        # row) catches that case.
        over["merge_output_format"] = "mp4/mkv"

    if post:
        over["_vm_postprocessors"] = post
    return over
