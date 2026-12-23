# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""A slow Chrome download no longer fails the Motion Graphics install (#54).

The engine shows that download by redrawing ONE line it never ends. The runner
waited for finished lines, saw none, and killed every download that needed more
than three minutes as "no progress".
"""
import sys

import pytest

from backend.services import hyperframes_service as svc
from backend.services.motion_proc import run_capped

S = svc.HyperFramesService

CHILD = r"""
import sys, time
out = sys.stdout.buffer
def put(text, wait=0.05):
    out.write(text.encode()); out.flush(); time.sleep(wait)
"""
SPIN = "\u25d2\u25d0\u25d3\u25d1"


async def _run(tmp_path, body, **kw):
    script = tmp_path / "child.py"
    script.write_text(CHILD + body, encoding="utf-8")
    lines = []
    opts = {"overall_timeout": 30, "line_timeout": 0.2, "silence_timeout": 1.0, **kw}
    result = await run_capped([sys.executable, str(script)], on_line=lines.append, **opts)
    return (*result, lines)


async def test_a_download_that_moves_is_left_alone(tmp_path):
    rc, tail, timed_out, lines = await _run(tmp_path, f"""
for i in range(50):
    put("\\x1b[1G\\x1b[J" + "{SPIN}"[i % 4] + f"  Downloading Chrome... {{i * 2}}% (1 MB / 94.5 MB)" + "." * (i % 4))
put("\\nready\\n")
""")
    assert (rc, timed_out) == (0, False)
    assert any("50%" in x for x in lines)
    assert tail[-1] == "ready" and len(tail) == 2, "a redrawn line fills the tail once"


async def test_a_spinner_over_a_stuck_download_is_still_stopped(tmp_path):
    _, tail, timed_out, lines = await _run(tmp_path, f"""
for i in range(400):
    put("\\x1b[1G\\x1b[J" + "{SPIN}"[i % 4] + "  Downloading Chrome... 7% (1 MB / 94.5 MB)" + "." * (i % 4))
""")
    assert timed_out and len(lines) == 1 and "7%" in tail[-1]


async def test_the_spinner_of_a_console_without_unicode_is_not_progress(tmp_path):
    _, _, timed_out, lines = await _run(tmp_path, """
for i in range(400):
    put("\\x1b[1G\\x1b[J" + "\u2022oO0"[i % 4] + "  Downloading Chrome... 7%")
""")
    assert timed_out and len(lines) == 1


async def test_a_count_that_starts_with_a_digit_is_progress(tmp_path):
    rc, _, timed_out, _ = await _run(tmp_path, """
for i in range(1, 10):
    put(f"\\r{i} / 9 files", 0.2)
""")
    assert (rc, timed_out) == (0, False)


async def test_windows_line_endings_stay_whole_lines(tmp_path):
    rc, tail, _, lines = await _run(tmp_path, """
put("one\\r", 0.3); put("\\ntwo\\r\\n"); put("three")
""")
    assert rc == 0 and lines == tail == ["one", "two", "three"]


async def test_the_same_finished_line_again_is_output(tmp_path):
    rc, _, timed_out, lines = await _run(tmp_path, """
for i in range(8):
    put("still working\\n", 0.25)
""")
    assert (rc, timed_out, len(lines)) == (0, False, 8)


async def test_a_stuck_line_wrapped_at_80_columns_is_still_stopped(tmp_path):
    """Windows' 115 MB archive: the frame outgrows 80 columns, and the CLI breaks it with a newline."""
    _, _, timed_out, _ = await _run(tmp_path, f"""
for i in range(400):
    put("\\x1b[1G\\x1b[J" + "{SPIN}"[i % 4] + "  Downloading Chrome... 90% (103.8 MB / 115.3 \\nMB)" + "." * (i % 4))
""")
    assert timed_out


async def test_a_wrapped_line_that_moves_is_left_alone(tmp_path):
    rc, _, timed_out, _ = await _run(tmp_path, f"""
for i in range(50):
    put("\\x1b[1G\\x1b[J" + "{SPIN}"[i % 4] + f"  Downloading Chrome... {{i * 2}}% (103.8 MB / 115.3 \\nMB)" + "." * (i % 4))
""")
    assert (rc, timed_out) == (0, False)


async def test_doubled_carriage_returns_keep_every_line(tmp_path):
    _, tail, _, _ = await _run(tmp_path, """
put("one\\r\\r\\ntwo\\r\\r\\nthree\\r", 0.3); put("\\r\\n")
""")
    assert tail == ["one", "two", "three"]


async def test_a_caller_can_end_a_process_that_said_it_failed(tmp_path):
    import time
    script = tmp_path / "child.py"
    script.write_text(CHILD + 'put("Failed to download x\\nadvice\\n")\ntime.sleep(20)\n', encoding="utf-8")
    t = time.monotonic()
    rc, tail, timed_out = await run_capped([sys.executable, str(script)], overall_timeout=30,
                                        on_line=lambda x: "Failed" in x)
    assert time.monotonic() - t < 8 and rc != 0 and not timed_out
    assert tail == ["Failed to download x"], "nothing after the line that ended it"


# ── the install step ─────────────────────────────────────────────────────────

@pytest.fixture
def step(tmp_path, monkeypatch):
    monkeypatch.setattr(svc, "_motion_dir", lambda: tmp_path)
    monkeypatch.setattr(svc, "_node_bin", lambda: tmp_path / "node")
    monkeypatch.setattr(svc, "_cli_js", lambda: tmp_path / "cli.js")
    S._reset_install_state()
    yield monkeypatch
    S._reset_install_state()


def _fake(step, result, lines=()):
    seen = {}

    async def run(cmd, *, on_line, **kw):
        seen.update(cmd=cmd, **kw)
        for x in lines:
            if on_line(x):
                return (-9, lines, False)
            seen.setdefault("steps", []).append((S._install_step, S._install_progress_pct))
        return result

    step.setattr(svc, "run_capped", run)
    return seen


async def test_the_step_shows_how_far_it_is(step):
    seen = _fake(step, (0, [], False), ["Looking for a browser", "Downloading 0%", "Downloading 45%", "Downloading 100%"])
    await S._step_fetch_browser()
    assert seen["cmd"][-2:] == ["browser", "ensure"]
    assert seen["silence_timeout"] == 180 and seen["overall_timeout"] >= 1800
    assert [p for _, p in seen["steps"]] == [0, 80, 84, 90]
    assert seen["steps"][2][0].endswith("45%")
    assert S._install_error is None and S._install_progress_pct == 90


@pytest.mark.parametrize("result, says", [
    ((-9, ["7%"], True), "stopped moving"),
    ((1, ["Chrome not found", "getaddrinfo ENOTFOUND"], False), "ENOTFOUND"),
])
async def test_a_failed_download_says_why(step, result, says):
    _fake(step, result)
    await S._step_fetch_browser()
    assert says in S._install_error


@pytest.mark.parametrize("lines", [
    ["Failed to download chrome-headless-shell 152: getaddrinfo ENOTFOUND storage.googleapis.com"],
    ["Failed to download chrome-headless-shell 152: All providers failed for 152:",
     "- DefaultProvider: getaddrinfo ENOTFOUND storage.googleapis.com"],
])
async def test_a_download_that_cannot_start_says_so_at_once(step, lines):
    """The CLI prints the reason and keeps its spinner going: not three minutes of 0%."""
    _fake(step, (0, [], False), ["Looking for a browser", *lines, "never read"])
    await S._step_fetch_browser()
    assert "ENOTFOUND" in S._install_error and "stopped moving" not in S._install_error
    assert "never read" not in S._install_error


async def test_npm_scripts_find_the_node_that_was_downloaded(step, tmp_path):
    """esbuild's set-up script runs `node install.js`; most computers have no node of their own."""
    import os
    seen = {}

    async def run(cmd, *, env, **kw):
        seen.update(env)
        return 1, [], False

    step.setattr(svc, "run_capped", run)
    step.setattr(svc, "_npm_cli_js", lambda: tmp_path / "npm-cli.js")
    for before in ("/usr/bin", ""):
        step.setenv("PATH", before)
        await S._step_npm_install()
        assert seen["PATH"].split(os.pathsep) == [str(tmp_path), *filter(None, [before])]


async def test_the_browser_comes_before_the_first_render_and_a_failure_ends_the_install(step, tmp_path):
    ran = []

    def mark(name, error=None):
        async def go(cls):
            ran.append(name)
            cls._install_error = error
        return classmethod(go)

    step.setattr(svc, "_marker_path", lambda: tmp_path / ".installed")
    for name in ("_step_download_node", "_step_npm_install", "_step_prune", "_step_smoke_render"):
        step.setattr(S, name, mark(name))
    step.setattr(S, "_step_fetch_browser", mark("browser", "no connection"))
    await S._run_install()
    assert ran[-1] == "browser" and not (tmp_path / ".installed").exists()
    ran.clear()
    step.setattr(S, "_step_fetch_browser", mark("browser"))
    await S._run_install()
    assert ran[-2:] == ["browser", "_step_smoke_render"] and (tmp_path / ".installed").exists()


async def test_a_failed_npm_install_repeats_what_npm_said(step, tmp_path):
    async def run(cmd, **kw):
        return 127, ["npm error command failed", "npm error sh: node: command not found",
                     "npm error A complete log of this run can be found in: /x"], False

    step.setattr(svc, "run_capped", run)
    step.setattr(svc, "_npm_cli_js", lambda: tmp_path / "npm-cli.js")
    await S._step_npm_install()
    assert "sh: node: command not found" in S._install_error and "complete log" not in S._install_error


NPM_OFFLINE = """npm error code ENOTFOUND
npm error syscall getaddrinfo
npm error errno ENOTFOUND
npm error network request to https://registry.npmjs.org/hyperframes failed, reason: getaddrinfo ENOTFOUND registry.npmjs.org
npm error network This is a problem related to network connectivity.
npm error network In most cases you are behind a proxy or have bad network settings.
npm error network
npm error network If you are behind a proxy, please make sure that the
npm error network 'proxy' config is set properly.  See: 'npm help config'
npm error A complete log of this run can be found in: /x""".splitlines()


def test_npms_reason():
    assert svc._npm_reason(NPM_OFFLINE).endswith("failed, reason: getaddrinfo ENOTFOUND registry.npmjs.org")
    assert svc._npm_reason(["npm error command failed", "npm error sh: node: command not found"]) == "sh: node: command not found"
    assert svc._npm_reason([]) == "no output"
