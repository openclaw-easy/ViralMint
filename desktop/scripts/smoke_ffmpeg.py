#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-only
# Copyright (c) 2025-2026 ViralMint Contributors
"""Cut a real video with the built app on a machine that has no ffmpeg.

v1.4.1 shipped an ffmpeg its backend could not find. The app started, every
page answered and every cut failed, because the build only checked that the
API was up. This starts the frozen backend with a PATH that holds no ffmpeg,
sends the Trim tool a small video and reads the result.

Usage: python desktop/scripts/smoke_ffmpeg.py <frozen binary>
Needs only the standard library and the imageio-ffmpeg the build installed.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
import uuid
from pathlib import Path

PORT = 17998
BASE = f"http://127.0.0.1:{PORT}/api"
START_S = 120
JOB_S = 90


def bundle_bin(binary: Path) -> Path:
    """The bin/ folder inside the bundle that belongs to this executable."""
    if sys.platform == "darwin":
        return binary.parent.parent / "Frameworks" / "bin"
    return binary.parent / "_internal" / "bin"


def bare_env(data_dir: Path, empty: Path) -> dict[str, str]:
    """This environment, with a PATH that has no ffmpeg on it."""
    env = {k: v for k, v in os.environ.items() if k.upper() != "PATH"}
    if sys.platform == "win32":
        root = os.environ.get("SystemRoot", r"C:\Windows")
        env["PATH"] = os.pathsep.join([rf"{root}\System32", root])
    else:
        env["PATH"] = str(empty)
    env |= {"PORT": str(PORT), "HOST": "127.0.0.1", "VIRALMINT_DATA_DIR": str(data_dir), "PYTHONUTF8": "1"}
    return env


def get(path: str) -> dict:
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return json.load(r)


def submit_trim(video: Path) -> str:
    """Ask for 0.5 s to 60 s of a 3 s video: only a working ffprobe inside the app can cut the end back to 3 s."""
    boundary = uuid.uuid4().hex
    parts = [f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
             for k, v in (("start_seconds", "0.5"), ("end_seconds", "60"))]
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="in.mp4"\r\n'
                 f"Content-Type: video/mp4\r\n\r\n".encode() + video.read_bytes() + b"\r\n")
    body = b"".join(parts) + f"--{boundary}--\r\n".encode()
    req = urllib.request.Request(BASE + "/tools/trim", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["job_id"]


def job_row(job_id: str) -> dict:
    return next((j for j in get("/jobs?limit=20")["jobs"] if j["id"] == job_id), {})


def run(binary: Path, work: Path) -> str | None:
    """The reason it failed, or None."""
    import imageio_ffmpeg

    suffix = ".exe" if sys.platform == "win32" else ""
    tools = bundle_bin(binary)
    ffmpeg, ffprobe = tools / f"ffmpeg{suffix}", tools / f"ffprobe{suffix}"
    for exe in (ffmpeg, ffprobe):
        if not exe.is_file():
            return f"{exe} is not in the bundle"
        subprocess.run([str(exe), "-version"], check=True, capture_output=True, timeout=60)
    filters = subprocess.run([str(ffmpeg), "-hide_banner", "-filters"], check=True, capture_output=True,
                             text=True, timeout=60).stdout
    if " ass " not in filters:
        return "the bundled ffmpeg has no `ass` filter, so it can't burn captions"

    video = work / "in.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y",
                    "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=25",
                    "-f", "lavfi", "-i", "sine=duration=3", "-pix_fmt", "yuv420p", "-shortest", str(video)],
                   check=True, timeout=60)
    data, empty = work / "data", work / "empty"
    data.mkdir()
    empty.mkdir()

    log_path = work / "backend.log"
    with log_path.open("wb") as log:
        proc = subprocess.Popen([str(binary), "--run-backend"], env=bare_env(data, empty), cwd=data,
                                stdout=log, stderr=subprocess.STDOUT)
        try:
            deadline = time.monotonic() + START_S
            while True:
                try:
                    get("/jobs")
                    break
                except OSError:
                    if proc.poll() is not None:
                        return f"the backend stopped with code {proc.returncode}"
                    if time.monotonic() > deadline:
                        return f"the backend did not answer within {START_S} s"
                    time.sleep(1)
            job_id = submit_trim(video)
            deadline = time.monotonic() + JOB_S
            job: dict = {}
            while time.monotonic() < deadline:
                job = job_row(job_id)
                if job.get("status") in ("success", "failed", "cancelled"):
                    break
                time.sleep(1)
            if job.get("status") != "success":
                return f"the trim ended as {job.get('status')!r}: {job.get('error_message')}"
            end = float(json.loads(job.get("output_json") or "{}").get("end_seconds") or 0)
            if not 2.8 <= end <= 3.3:
                return f"the app's own ffprobe did not read the video: the trim kept end_seconds={end}"
        finally:
            proc.kill()
            proc.wait(timeout=30)
            if log_path.exists():
                print("----- backend log -----")
                print("\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-25:]))

    made = [p for p in data.rglob("*.mp4") if p.stat().st_size and p.read_bytes() != video.read_bytes()]
    if not made:
        return "the trim reported success but left no video"
    seconds = float(subprocess.run([str(ffprobe), "-v", "error", "-show_entries", "format=duration", "-of",
                                    "csv=p=0", str(made[0])], check=True, capture_output=True, text=True,
                                   timeout=60).stdout)
    if not 2.2 <= seconds <= 2.8:
        return f"the trimmed video is {seconds:.2f} s long, not 2.5 s"
    print(f"OK: the built app cut a {seconds:.2f} s video with its own ffmpeg and ffprobe")
    return None


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    binary = Path(argv[1]).resolve()
    if not binary.is_file():
        print(f"ERROR: no such file: {binary}", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        problem = run(binary, Path(tmp))
    if problem:
        print(f"ERROR: {problem}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
