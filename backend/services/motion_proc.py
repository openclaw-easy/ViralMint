# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Shared capped-subprocess runner for the Motion Graphics (HyperFrames) plugin.

The npm-install step (hyperframes_service) and the render step
(motion_render_service) both spawn a Node subprocess and need the SAME loop:
stream stdout (stderr merged) line-by-line with a per-read idle timeout, enforce
an overall wall-clock cap (kill + drain on breach), keep a short tail for error
detail, and report the exit code. That loop was duplicated; centralizing it here
keeps the kill/drain edge cases written once.

NOT used by the studio preview server (studio_service), which spawns with DEVNULL
and polls an HTTP endpoint instead of streaming stdout — a different pattern.
"""
import asyncio
import platform
import re
import time
from collections import deque
from typing import Callable, Optional

__all__ = ["run_capped"]

# What ends a piece of output: a line ending, or a jump back to the start of the
# line. A progress spinner only ever does the second: it redraws one line and
# never ends it, so waiting for "\n" sees nothing at all for the whole download.
# A "\r" at the very end of the buffer is held back: it may be half of "\r\n".
_BREAK = re.compile(rb"\r*\n|\r(?=[^\r\n])|\x1b\[1?G")
_ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
# The moving parts of a spinner: one leading glyph (o, O and 0 where the console
# has no Unicode) and a run of trailing dots. Never a leading digit such as "7 / 90".
_SPIN = re.compile(r"^(?:[^\w\s]|[oO0])\s+|[.\u2026\s]+$")
_READ_BYTES = 8192
_MAX_PIECE_BYTES = 64 * 1024


async def _kill_tree(proc: asyncio.subprocess.Process) -> None:
    """Kill a capped subprocess AND its descendants on a timeout breach.

    On Windows, ``proc.kill()`` is TerminateProcess — parent only. The
    HyperFrames CLI is a Node process that spawns Chromium + ffmpeg
    grandchildren; killing only node on a cap breach orphans a headless
    Chromium that keeps burning CPU (2026-07-10 Windows stability audit).
    ``taskkill /T /F`` takes the whole tree. POSIX keeps plain kill() —
    the node process group dies with it in practice, and changing
    process-group semantics there risks the working macOS path.
    """
    if platform.system() == "Windows":
        try:
            killer = await asyncio.create_subprocess_exec(
                "taskkill", "/PID", str(proc.pid), "/T", "/F",
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
            )
            await asyncio.wait_for(killer.wait(), timeout=10.0)
        except Exception:
            pass
    try:
        proc.kill()
    except ProcessLookupError:
        pass
    try:
        await asyncio.wait_for(proc.wait(), timeout=5.0)
    except asyncio.TimeoutError:
        pass


async def run_capped(
    cmd: list[str],
    *,
    env: Optional[dict] = None,
    cwd: Optional[str] = None,
    overall_timeout: float,
    line_timeout: float = 15.0,
    silence_timeout: Optional[float] = None,
    tail_lines: int = 12,
    on_line: Optional[Callable[[str], Optional[bool]]] = None,
    on_idle: Optional[Callable[[], None]] = None,
) -> tuple[int, list[str], bool]:
    """Run ``cmd`` to completion (or until the cap), streaming stdout.

    Returns ``(returncode, tail, timed_out)``:
      - ``tail``     — last ``tail_lines`` non-empty stdout lines (for error detail).
      - ``timed_out``— True iff ``overall_timeout`` was hit (the process was then
                       killed); callers should treat this as a failure regardless
                       of ``returncode``.

    ``on_line(line)`` fires for each non-empty line, and returning True ends the
    process there (it said it failed, but goes on running); ``on_idle()`` fires when a
    read times out while the process is still running (e.g. to heartbeat a
    progress bar). Spawn failures propagate to the caller (wrap in try/except).

    ``silence_timeout`` (optional) kills the process after that many seconds
    with NO output at all. It separates "this job is long" from "this job is
    stuck", which a wall-clock cap alone cannot do: a 30s motion piece with a
    video background legitimately renders for minutes, so a cap tight enough to
    catch a hang would kill healthy work, and a cap loose enough for the long
    job lets a hang sit there instead. Progress output resets the clock.

    A line redrawn in place counts as output only when its text changed. A
    spinner keeps turning while the download behind it is stuck, so its motion
    alone says nothing; "12%" becoming "13%" does.
    """
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        cwd=cwd,
        env=env,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )
    assert proc.stdout is not None
    tail: list[str] = []
    start = time.monotonic()
    last_output = start
    timed_out = False
    buf = b""
    # What a redrawn line said lately, without its spinner. More than the last
    # one, because a line wider than 80 columns is redrawn as two pieces, the
    # first ended by a newline like any finished line.
    drawn: deque[str] = deque(maxlen=6)
    redraws = open_line = stop = False   # open_line: tail[-1] is replaced by the next line

    def take(raw: bytes, *, ended: bool) -> None:
        nonlocal last_output, redraws, open_line, stop
        line = _ANSI.sub("", raw.decode("utf-8", errors="replace")).strip()
        if line and not ended:
            redraws = True
        if redraws:
            text = _SPIN.sub("", line)
            if not text or text in drawn:
                return
            drawn.append(text)
        last_output = time.monotonic()
        if not line:
            return
        if open_line:
            tail.pop()
        open_line = not ended
        tail.append(line)
        if len(tail) > tail_lines:
            tail.pop(0)
        if on_line and on_line(line):
            stop = True

    while True:
        now = time.monotonic()
        if now - start > overall_timeout:
            await _kill_tree(proc)
            timed_out = True
            break
        if silence_timeout and now - last_output > silence_timeout:
            await _kill_tree(proc)
            timed_out = True
            break
        try:
            chunk = await asyncio.wait_for(proc.stdout.read(_READ_BYTES), timeout=line_timeout)
        except asyncio.TimeoutError:
            if proc.returncode is not None:
                take(buf, ended=True)
                break
            if on_idle:
                on_idle()
            continue
        if not chunk:
            take(buf, ended=True)
            break
        buf += chunk
        pos = 0
        for m in _BREAK.finditer(buf):
            take(buf[pos:m.start()], ended=m.group().endswith(b"\n"))
            pos = m.end()
            if stop:
                break
        buf = buf[pos:]
        if len(buf) > _MAX_PIECE_BYTES:
            take(buf, ended=True)
            buf = b""
        if stop:
            await _kill_tree(proc)
            break

    rc = proc.returncode if proc.returncode is not None else await proc.wait()
    return rc, tail, timed_out
