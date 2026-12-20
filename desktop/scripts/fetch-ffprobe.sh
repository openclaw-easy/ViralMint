#!/usr/bin/env bash
# Get an ffprobe binary matching the host platform: downloaded on Linux and
# Windows, built from source on macOS.
#
# Why: imageio_ffmpeg (our bundled ffmpeg source) only ships ffmpeg, not
# ffprobe. Several backend services (thumbnail_service, ffmpeg_service,
# backend/download, clip_extractor) shell out to "ffprobe" and fail in the
# packaged desktop build without it.
#
# Output: desktop/scripts/vendor/ffprobe  (or ffprobe.exe on Windows)
#         PyInstaller picks it up via viralmint.spec's `binaries` list.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
VENDOR="$REPO_ROOT/desktop/scripts/vendor"
mkdir -p "$VENDOR"

OS="$(uname -s)"
ARCH="$(uname -m)"

# Skip if we already fetched a valid binary — keeps local rebuilds fast.
if [[ -x "$VENDOR/ffprobe" ]] || [[ -f "$VENDOR/ffprobe.exe" ]]; then
  echo "==> ffprobe already vendored at $VENDOR, skipping download"
  ls -lh "$VENDOR"/ffprobe* 2>/dev/null || true
  exit 0
fi

case "$OS" in
  Darwin)
    # Built from FFmpeg's own source release, pinned by its SHA-256 (the same
    # archive and checksum Homebrew's ffmpeg@7 formula uses). The third-party
    # site that hosted ready-made macOS builds replaces its files with each
    # FFmpeg release, so a pinned link there stopped working days after a
    # release had used it. ffmpeg.org keeps every release. About two minutes;
    # the result is LGPL, links only to macOS system libraries and runs on
    # macOS 12 or later, on the architecture that builds it.
    FF_VERSION="7.1.6"
    FF_SHA256="d1406dea139dba8b99409d78222272fe25fe30cc5dad7e11c70874f45e4ed17f"
    URL="https://ffmpeg.org/releases/ffmpeg-$FF_VERSION.tar.xz"
    command -v cc >/dev/null 2>&1 && command -v make >/dev/null 2>&1 || {
      echo "fetch-ffprobe.sh: building ffprobe needs the Xcode Command Line Tools (xcode-select --install)" >&2
      exit 1
    }
    TMP="$(mktemp -d)"
    trap 'rm -rf "$TMP"' EXIT
    echo "==> Fetching the FFmpeg $FF_VERSION source from $URL"
    curl -fL --retry 3 -o "$TMP/ffmpeg.tar.xz" "$URL"
    GOT="$(shasum -a 256 "$TMP/ffmpeg.tar.xz" | awk '{print $1}')"
    if [[ "$GOT" != "$FF_SHA256" ]]; then
      echo "fetch-ffprobe.sh: $URL has SHA-256 $GOT, expected $FF_SHA256" >&2
      exit 1
    fi
    tar -xJf "$TMP/ffmpeg.tar.xz" -C "$TMP"
    echo "==> Building ffprobe ($ARCH)"
    (
      cd "$TMP/ffmpeg-$FF_VERSION"
      export MACOSX_DEPLOYMENT_TARGET=12.0
      # ffprobe only reads: no encoders, muxers, filters or devices. x86
      # assembly needs nasm, which a build machine may not have, and speeds up
      # decoding only.
      ./configure --disable-programs --enable-ffprobe --disable-doc \
        --disable-autodetect --enable-zlib --disable-network \
        --disable-encoders --disable-muxers --disable-filters \
        --disable-avdevice --disable-x86asm \
        --extra-cflags=-mmacosx-version-min=12.0 \
        --extra-ldflags=-mmacosx-version-min=12.0 >"$TMP/build.log" 2>&1 &&
      make -j"$(sysctl -n hw.ncpu)" ffprobe >>"$TMP/build.log" 2>&1
    ) || { tail -30 "$TMP/build.log" >&2; echo "fetch-ffprobe.sh: the ffprobe build failed" >&2; exit 1; }
    cp "$TMP/ffmpeg-$FF_VERSION/ffprobe" "$VENDOR/ffprobe"
    chmod +x "$VENDOR/ffprobe"
    "$VENDOR/ffprobe" -version | head -1
    ;;

  Linux)
    # Static linux64 ffprobe. Prefer BtbN's GitHub-hosted build (reliable +
    # UA-agnostic); fall back to johnvansickle.com (the classic mirror, but it
    # intermittently 4xx's CI runners — a 415 there is what broke the build).
    # A browser UA avoids the picky-WAF rejections both hosts can throw.
    UA="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
    BTBN="https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz"
    JVS="https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz"
    fetched=0
    for URL in "$BTBN" "$JVS"; do
      echo "==> Fetching Linux static ffprobe from $URL"
      if curl -fL --retry 3 --retry-all-errors -A "$UA" -o "$VENDOR/ff.tar.xz" "$URL"; then
        fetched=1; break
      fi
      echo "==> source failed, trying next"
    done
    [[ "$fetched" == "1" ]] || { echo "fetch-ffprobe.sh: all Linux ffprobe sources failed" >&2; exit 1; }
    tar -xJf "$VENDOR/ff.tar.xz" -C "$VENDOR"
    # Archive layout differs per source (ffmpeg-*-amd64-static/ vs
    # ffmpeg-*-linux64-gpl/bin/) — locate ffprobe wherever it landed.
    FF="$(find "$VENDOR" -type f -name ffprobe 2>/dev/null | head -1)"
    [[ -n "$FF" ]] || { echo "fetch-ffprobe.sh: ffprobe not found in archive" >&2; exit 1; }
    mv "$FF" "$VENDOR/ffprobe"
    chmod +x "$VENDOR/ffprobe"
    rm -f "$VENDOR/ff.tar.xz"
    find "$VENDOR" -maxdepth 1 -type d -name 'ffmpeg-*' -exec rm -rf {} +
    ;;

  MINGW*|MSYS*|CYGWIN*)
    # gyan.dev essentials: the de-facto Windows static build. Ships ffprobe.exe
    # inside ffmpeg-<version>-essentials_build/bin/.
    URL="https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
    echo "==> Fetching Windows ffprobe from $URL"
    curl -fL --retry 3 -o "$VENDOR/ffmpeg-win.zip" "$URL"
    # Git Bash on the windows-2022 runner no longer has unzip (v1.4.1 build, 2026-12-20); the build step
    # always has Python (PYTHON_BIN), so unpack with its zipfile module.
    "${PYTHON_BIN:-python}" -m zipfile -e "$VENDOR/ffmpeg-win.zip" "$VENDOR"
    mv "$VENDOR"/ffmpeg-*-essentials_build/bin/ffprobe.exe "$VENDOR/ffprobe.exe"
    rm -rf "$VENDOR"/ffmpeg-*-essentials_build "$VENDOR/ffmpeg-win.zip"
    ;;

  *)
    echo "fetch-ffprobe.sh: unsupported OS: $OS" >&2
    exit 1
    ;;
esac

echo "==> ffprobe vendored:"
ls -lh "$VENDOR"/ffprobe*
