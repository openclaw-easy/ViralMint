# PyInstaller spec for ViralMint OSS — single-bundle desktop build.
#
# Builds one .app/.exe whose entry point is launcher.py: a system-tray app that
# supervises the FastAPI backend and opens the user's browser at
# http://127.0.0.1:16888. The bundle embeds the backend, the React SPA and a
# vendored ffprobe binary. At runtime the tray launcher re-invokes THIS binary
# with `--run-backend` to run uvicorn in a supervised child process — one binary
# that plays both roles, with the backend still in its own process so the tray's
# watchdog can restart it. User data lives in ~/ViralMint (or $VIRALMINT_DATA_DIR).
#
# Build with:
#   bash desktop/scripts/build-app.sh
# or directly:
#   pyinstaller desktop/scripts/viralmint.spec --noconfirm --clean
#
# Simpler than the private installer's two-stage (separate backend bundle +
# launcher) layout — OSS ships ONE binary that self-reinvokes via --run-backend.

# ruff: noqa
import os
import sys

from PyInstaller.utils.hooks import (
    collect_all,
    collect_data_files,
    collect_submodules,
    copy_metadata,
)

PROJECT_ROOT = os.path.abspath(os.path.join(SPECPATH, "..", ".."))
IS_DARWIN = sys.platform == "darwin"
IS_WINDOWS = sys.platform.startswith("win")

datas = []
binaries = []
hiddenimports = []

# faster-whisper bundles model configs + ctranslate2 native libs. Actual
# weights download on first use into VIRALMINT_DATA_DIR/whisper-cache.
for pkg in ("faster_whisper", "ctranslate2"):
    d, b, h = collect_all(pkg)
    datas += d
    binaries += b
    hiddenimports += h

# neonize (WhatsApp). Ships ~30MB native Go library + generated protobuf
# stubs under neonize/proto/** that PyInstaller can't follow statically.
# google.protobuf is explicit because neonize's *_pb2.py files import
# runtime_version from it (only exists in protobuf >=5.26).
for pkg in ("neonize", "google.protobuf"):
    try:
        d, b, h = collect_all(pkg)
        datas += d
        binaries += b
        hiddenimports += h
    except Exception as exc:
        print(f"WARN: collect_all({pkg!r}) failed — {pkg} may not work in packaged build: {exc}")

# fastmcp + mcp (the /mcp server) both call `importlib.metadata.version(...)`
# at import time. PyInstaller doesn't bundle .dist-info METADATA by default, so
# without copy_metadata the import dies inside the frozen app with
# PackageNotFoundError and the MCP server silently fails to mount.
# collect_submodules covers anything fastmcp imports lazily. mcp.cli is left
# out: it is the `mcp` command-line tool, needs the `typer` extra we don't
# install, and its ImportError made collect_submodules drop the WHOLE mcp list
# (with a warning that the server would not start) on every platform.
def _not_mcp_cli(name: str) -> bool:
    return name != "mcp.cli" and not name.startswith("mcp.cli.")

for meta_pkg in ("fastmcp", "mcp"):
    try:
        datas += copy_metadata(meta_pkg)
        hiddenimports += collect_submodules(meta_pkg, filter=_not_mcp_cli)
    except Exception as exc:
        print(f"WARN: copy_metadata/collect_submodules({meta_pkg!r}) failed — the MCP server will not start in the packaged build: {exc}")

# ffmpeg and ffprobe, side by side in bin/ under their plain names. The backend
# runs them as "ffmpeg" and "ffprobe", and launcher.py puts bin/ on its PATH
# (add_bundled_tools_to_path). v1.4.1 shipped both files but neither under a
# name and folder the app looked in, so every cut failed unless the user had
# an ffmpeg of their own. A missing one stops the build.
#
# ffmpeg is the static build inside imageio_ffmpeg, a DIRECT requirement
# (requirements.txt), whose file name carries the platform and version.
# ffprobe is not in that package: desktop/scripts/fetch-ffprobe.sh puts it in
# vendor/ before this spec runs.
import shutil
import imageio_ffmpeg
_exe_suffix = ".exe" if IS_WINDOWS else ""
_vendor = os.path.join(PROJECT_ROOT, "desktop", "scripts", "vendor")
_ffmpeg_src = os.path.join(_vendor, f"ffmpeg{_exe_suffix}")
os.makedirs(_vendor, exist_ok=True)
_ffmpeg_static = os.path.realpath(imageio_ffmpeg.get_ffmpeg_exe())
if not _ffmpeg_static.startswith(os.path.dirname(os.path.realpath(imageio_ffmpeg.__file__)) + os.sep):
    # IMAGEIO_FFMPEG_EXE, or a system ffmpeg when the wheel carries none: it may need libraries a user doesn't have.
    raise SystemExit(f"ERROR: {_ffmpeg_static} is not the static ffmpeg inside imageio_ffmpeg.")
shutil.copy2(_ffmpeg_static, _ffmpeg_src)
os.chmod(_ffmpeg_src, 0o755)
_ffprobe_src = os.path.join(_vendor, f"ffprobe{_exe_suffix}")
if not os.path.exists(_ffprobe_src):
    raise SystemExit(f"ERROR: {_ffprobe_src} is missing. Run desktop/scripts/fetch-ffprobe.sh first.")
binaries += [(_ffmpeg_src, "bin"), (_ffprobe_src, "bin")]

# Desktop tray launcher — launcher.py is the entry point (below). pystray picks
# its platform backend via lazy import, so PyInstaller's static analysis misses
# it; collect every backend. Pillow (the icon renderer) is handled by its own
# bundled hook. On macOS the Dock-icon + tray backend use pyobjc. tkinter is
# intentionally NOT bundled — the frozen launcher runs tray-only (see
# launcher.py __main__), which sidesteps the flaky bundled-Tcl/Tk on macOS.
hiddenimports += collect_submodules("pystray")
hiddenimports += [
    "pystray._darwin", "pystray._win32", "pystray._xorg", "pystray._appindicator",
]
if IS_DARWIN:
    hiddenimports += ["AppKit", "Foundation", "objc"]

# Playwright Python lib only — Chromium browser (~450MB) is NEVER bundled.
# (OSS doesn't currently use playwright at runtime, but it's a transitive
# dep of tiktok-uploader, so collect it defensively. Filter out any
# locally-cached browser snapshot that might be on the build machine.)
try:
    d, b, h = collect_all("playwright")
    def _is_browser_blob(entry):
        src = entry[0] if isinstance(entry, tuple) else entry
        return any(m in str(src) for m in (".local-browsers", ".cache", "/browsers/", "chromium-"))
    d = [e for e in d if not _is_browser_blob(e)]
    b = [e for e in b if not _is_browser_blob(e)]
    datas += d
    binaries += b
    hiddenimports += h
    hiddenimports += ["playwright.async_api", "playwright.sync_api"]
except Exception as exc:
    print(f"WARN: collect_all('playwright') failed: {exc}")

# Frontend SPA — backend/main.py reads VIRALMINT_FRONTEND_DIST, which the
# launcher's --run-backend child sets to _MEIPASS/frontend/dist at runtime.
_frontend_dist = os.path.join(PROJECT_ROOT, "frontend", "dist")
if os.path.isdir(_frontend_dist):
    datas.append((_frontend_dist, "frontend/dist"))
else:
    raise SystemExit(
        f"ERROR: {_frontend_dist} is missing. Run "
        "`npm install && npm run build` inside frontend/ first."
    )

# Bundled Motion Graphics templates. These are read by the BACKEND process
# (motion_render_service stages them per render), so they have to land in this
# bundle's _MEIPASS rather than the launcher's. They deliberately do NOT go into
# DATA_DIR/motion, which the plugin uninstall deletes wholesale.
_motion_assets = os.path.join(PROJECT_ROOT, "motion_assets")
if os.path.isdir(_motion_assets):
    datas.append((_motion_assets, "motion_assets"))
else:
    print(f"WARN: {_motion_assets} not found — Motion Graphics templates will be missing")

# Pure-import packages that are loaded dynamically — PyInstaller's static
# analysis can't follow them.
hiddenimports += [
    "aiosqlite",
    "yt_dlp",
    "yt_dlp.extractor",
    # AI provider SDKs — OSS uses BYOK, so the user's Anthropic / OpenAI
    # key calls these directly from the bundled backend (no cloud Lambda).
    "anthropic",
    "openai",
    "google.api_core",
    "telegram",
    "telegram.ext",
    "discord",
    "slack_sdk",
    "uvicorn.loops.auto",
    "uvicorn.protocols.http.auto",
    "uvicorn.protocols.websockets.auto",
    "uvicorn.lifespan.on",
]
hiddenimports += collect_submodules("yt_dlp.extractor")

# Data files these read at run time, which PyInstaller doesn't follow from
# imports. Without them article extraction fails on every packaged build and
# silently falls back to raw <p> tags. desktop/scripts/check_frozen_data.py
# fails the build if one of them goes missing again.
# tld and justext only while installed: courlan dropped tld in 1.5, trafilatura
# dropped justext in 2.4 (check_frozen_data.py).
import importlib.util
for p in ("trafilatura", "justext", "tld"):
    if p in ("tld", "justext") and importlib.util.find_spec(p) is None:
        continue
    datas += collect_data_files(p)
# yt-dlp's built-in JS solver for YouTube's signature challenges.
datas += collect_data_files("yt_dlp", includes=["extractor/youtube/jsc/_builtin/vendor/*.js"])
# OpenCC's tables (config/*.json, dictionary/*.txt), read from beside opencc.py: whisper_service writes Mandarin
# transcripts in Simplified characters with them. pyinstaller-hooks-contrib's hook-opencc.py already collects the
# same files; these lines are a safeguard in case that hook changes or goes (check_frozen_data.py checks the
# result). Imported lazily, so listed as a hidden import too.
datas += collect_data_files("opencc")
hiddenimports += ["opencc", "opencc.opencc"]

# Ship the entire backend/ tree so dynamic imports (services, agents,
# messaging channels, models) work in the frozen bundle.
datas += collect_data_files("backend")

# Tray icon — launcher.py loads it from _MEIPASS/icon-192.png (ICON_PATH) to
# draw the system-tray glyph and set the macOS Dock icon.
_icon_src = os.path.join(PROJECT_ROOT, "frontend", "public", "icon-192.png")
if os.path.exists(_icon_src):
    datas.append((_icon_src, "."))

# The app's version: launcher._read_version reads it from here for the tray menu and tooltip.
datas.append((os.path.join(PROJECT_ROOT, "pyproject.toml"), "."))

block_cipher = None

a = Analysis(
    [os.path.join(PROJECT_ROOT, "launcher.py")],
    pathex=[PROJECT_ROOT],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Don't exclude `unittest` — yt-dlp and some google-api-client modules do
    # `from unittest.mock import ...` at import time.
    excludes=["tkinter", "pydoc_data"],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# Platform-specific icon for the EXE stub.
_exe_icon = None
_mac_icns = os.path.join(PROJECT_ROOT, "desktop", "build", "icon.icns")
_win_ico = os.path.join(PROJECT_ROOT, "desktop", "build", "icon.ico")
if IS_DARWIN and os.path.exists(_mac_icns):
    _exe_icon = _mac_icns
elif IS_WINDOWS and os.path.exists(_win_ico):
    _exe_icon = _win_ico

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ViralMint",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    # Windowed on macOS/Windows so no console window pops up. The browser
    # is the UI, not a terminal.
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=os.environ.get("CODESIGN_IDENTITY"),
    entitlements_file=os.environ.get("APPLE_ENTITLEMENTS"),
    icon=_exe_icon,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ViralMint",
)

# macOS .app bundle wrapping the onedir.
if IS_DARWIN:
    app = BUNDLE(
        coll,
        name="ViralMint.app",
        icon=_mac_icns if os.path.exists(_mac_icns) else None,
        bundle_identifier="net.viralmint.app",
        info_plist={
            "CFBundleName": "ViralMint",
            "CFBundleDisplayName": "ViralMint",
            "CFBundleShortVersionString": os.environ.get("VIRALMINT_VERSION", "0.1.0"),
            "CFBundleVersion": os.environ.get("VIRALMINT_VERSION", "0.1.0"),
            # Show in Dock — single-window app, browser is the UI.
            "LSUIElement": False,
            "NSHighResolutionCapable": True,
            "NSRequiresAquaSystemAppearance": False,
        },
    )
