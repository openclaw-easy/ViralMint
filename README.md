<div align="center">

<img src="frontend/public/icon-192.png" alt="ViralMint" width="80" height="80" />

# ViralMint

### The open-source Opus Clip alternative that runs on your own computer

ViralMint turns long videos into captioned, upright clips. It is free software (AGPL-3.0): no watermark, no monthly limit, no telemetry. You bring your own AI key, or cut by hand without one.

<img src="docs/demo/long-video-to-clip.webp" alt="Before and after: a 1962 film of a speech, and the upright captioned clip ViralMint cut from it" width="860" />

<sub>Real output of v1.4.0, not a mock-up: framed with the Crop tool, then cut and captioned in Clip Studio. Film: President Kennedy at Rice University, 12 September 1962, NASA, public domain. No endorsement implied.</sub>

<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-mac.dmg"><img src="https://img.shields.io/badge/Download%20for-Mac%20%28Apple%20chip%29%20282%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="Download for Mac (Apple chip) 282 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-mac-intel.dmg"><img src="https://img.shields.io/badge/Download%20for-Mac%20%28Intel%29%20315%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="Download for Mac (Intel) 315 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-win.zip"><img src="https://img.shields.io/badge/Download%20for-Windows%20312%20MB-d9744f?style=for-the-badge&logo=windows11&logoColor=white" alt="Download for Windows 312 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-linux.tar.gz"><img src="https://img.shields.io/badge/Download%20for-Linux%20412%20MB-d9744f?style=for-the-badge&logo=linux&logoColor=white" alt="Download for Linux 412 MB" height="36"></a>

<!-- The badges auto-update from GitHub. Glama and AlternativeTo link this
     project's entries there; awesome-list reviewers look for the license, CI
     and release badges, so keep those. -->
[![Stars](https://img.shields.io/github/stars/openclaw-easy/ViralMint?style=flat-square&logo=github&color=yellow)](https://github.com/openclaw-easy/ViralMint)
[![Release](https://img.shields.io/github/v/release/openclaw-easy/ViralMint?style=flat-square&color=blue&label=latest)](https://github.com/openclaw-easy/ViralMint/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/openclaw-easy/ViralMint/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI)](https://github.com/openclaw-easy/ViralMint/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](LICENSE)
[![openclaw-easy/ViralMint MCP server](https://glama.ai/mcp/servers/openclaw-easy/ViralMint/badges/score.svg)](https://glama.ai/mcp/servers/openclaw-easy/ViralMint)
[![ViralMint on AlternativeTo](https://img.shields.io/badge/AlternativeTo-ViralMint-lightgrey?style=flat-square)](https://alternativeto.net/software/viralmint/about/)

[Quick Start](#-quick-start) • [Features](#-features) • [What works without keys](#-what-works-without-api-keys) • [Use it from Claude Code](#-use-it-from-claude-code-codex-or-cursor-mcp) • [Contributing](CONTRIBUTING.md)

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

</div>

**The installers are not signed**, so your computer will warn you the first time. On a Mac, open ViralMint once, then go to System Settings → Privacy & Security and click **Open Anyway** ([Apple's steps](https://support.apple.com/en-us/102445)). On Windows, click **More info** → **Run anyway**.

**Known fault in v1.4.0:** downloading from YouTube fails, often with "The page needs to be reloaded". It is fixed in the source and will be in the next release. Until then, install from source, or import a video file you already have.

### Or let your coding agent install it from source

Paste this into Claude Code, Codex or another agent that can run commands:

```text
Install ViralMint from https://github.com/openclaw-easy/ViralMint on this computer.

1. Check that Git, Python 3.11 or 3.12, Node.js 18+ and FFmpeg are installed. Ask me
   before you install anything that is missing.
2. Clone the repository, create a virtual environment in it with that Python, and
   install requirements.txt.
3. Start `python run.py` in the background from that environment. The first start builds
   the interface. Wait until http://localhost:16888 answers.
4. Tell me to open the MCP page in ViralMint and give you the one-line command it shows,
   so you can connect to it.

Don't ask for API keys in this chat. I add them myself under Settings.
```

## Two editions

This repository is the open-source edition. There is also a closed-source [ViralMint app](https://viralmint.net) for the web and the desktop. They share a clipping and editing core, and differ here:

|  | This repository | ViralMint app |
|---|---|---|
| **License** | AGPL-3.0 | Closed source |
| **You pay** | Your own AI provider, if you use one | ViralMint, per use, from a prepaid balance |
| **API keys** | Yours | None to set up |
| **Upright framing** | A crop box you draw, or blurred bars | The desktop app can also follow the speaker by itself |
| **AI shorts, AI video clips, music videos, AI music** | No | Yes |
| **Voice cloning** | No | Yes, on your computer |
| **Installers** | Not signed | Signed and notarized on Mac |
| **Best for** | People who want the code, their own keys and full control | People who want no setup |

More detail: [the two editions compared](docs/hosted-vs-self-hosted.md).

---

> **What manual creators do across a dozen tabs and apps, ViralMint runs as one local workflow.**
> Find trending videos across YouTube, TikTok and Douyin, transcribe and analyze them with local Whisper, cut long videos into publishable shorts on a real timeline, write original scripts with the AI of your choice, build captioned videos scene by scene in a studio where you hear every line before you render, design animated motion graphics — and get back a finished MP4 with an AI-drafted title, description and tags, ready to post. Drive it from a browser, or chat with it on Telegram, WhatsApp, Discord, or Slack.

## ✨ Why ViralMint

|   |   |
|---|---|
| 🔒 **Local first** | SQLite, local Whisper, local FFmpeg. Your videos, transcripts and projects are stored on your machine. When you use an AI feature, the text it needs goes straight to the provider you chose, and nowhere else. |
| 🔑 **BYOK, no middleman** | Bring your own Anthropic / OpenAI / OpenRouter / YouTube / Pexels keys, or point it at any OpenAI-compatible server (Ollama, LM Studio, vLLM…). Encrypted at rest with Fernet (AES-128-CBC, HMAC-signed), sent straight to the provider — there is no ViralMint server in between. |
| 🤖 **Agents, not a chat wrapper** | Purpose-built agents — Planner, Scout, Download, Analyzer and Generator — orchestrated by a streaming AI chat that actually runs the work. |
| ✂️ **Clip, build, or design** | Three ways to a finished video: cut shorts from a long source on a real timeline, turn a script into a captioned video scene by scene, or author motion graphics with no footage at all. |
| 🧩 **Drive it from your AI agent** | A built-in **MCP server** exposes 69 tools — scout, download, clip, generate, the editing tools, job control — to Claude Code, Claude Desktop, Codex, Cursor, Windsurf and Gemini CLI. Copy one snippet from the **/mcp** page. |
| 📱 **Runs from your phone** | Two-way chat with the planner over Telegram, WhatsApp, Discord, or Slack — and job alerts in the same thread. |
| 🆓 **Free out of the box** | Local Whisper, Edge TTS (400+ voices), royalty-free music, Pexels or Pixabay stock, and 22 built-in tools (most of them pure FFmpeg + Whisper) — the heavy lifting costs $0. Pay only for the AI you choose to plug in. |

<sub>Battle-tested: a **4,000-test pytest suite** runs on every commit, plus a browser harness that drives the real app end to end. AGPL-3.0 — fork it, modify it, build a business on it.</sub>

---

## 🎯 Features

<table>
<tr>
<td width="50%" valign="top">

### 🔍 Scout
Multi-platform trend discovery across **YouTube, TikTok, and Douyin** (plus any yt-dlp-supported site via dynamic search), with AI virality scoring, Google-Trends demand signals, view-velocity analysis, and outlier detection (3×–20× the channel baseline).

</td>
<td width="50%" valign="top">

### 🧠 Analyze
Local Whisper transcription with clean long-form handling, plus AI insight extraction — hook, structure, tone, retention risks, suggested titles, and a ready-to-run recreate prompt — scored per segment with concrete improvement suggestions.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🎬 Smart Video Studio
Write or paste a script — or let your AI draft one from a topic — and it becomes a project of up to 40 scenes. Every scene has a voice take you can play and a stock clip you can watch (Pexels or Pixabay, portrait-first for vertical video) or one of your own. Rewrite a line and only that scene is re-voiced; split, merge, reorder, swap clips, pick the look, music and caption style, then render exactly what you previewed. Captions are word-by-word, with CJK / Arabic / Thai support.

</td>
<td width="50%" valign="top">

### ✂️ Clip Studio
One long video → many publishable shorts, cut on a **real timeline**. Drag across a filmstrip of the source's own frames, watch the first and last frame of your cut as you move the handles, and snap to sentence boundaries so a clip never opens mid-word. Type an exact timecode, paste times from show notes, or **ask the AI** — its picks land as blocks you can retime or delete before anything renders, scored on hook, flow, value, trend-fit and shareability. In a hurry, **Auto-cut** does the whole thing in one press and tells you how many clips that means first.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🎞️ Motion Graphics
A third kind of output, with no footage in it at all: kinetic typography, animated stat cards, lower thirds, product showcases. Describe what you want and the AI writes a real composition; refine it in an embedded animation studio with a timeline, layers and an inspector, then **render it entirely on your own machine**. Installs on demand — it isn't in the download.

</td>
<td width="50%" valign="top">

### 🗂️ Library
One faceted view over everything you own — renders, downloads, every tool output, your music folder. Two questions get two controls: tabs say what a file **is** (video / image / audio / files), chips say where it **came from** (created / edited / sources), so a downloaded mp3 doesn't have to pick a side. Group **by source** to see a download beside everything you made from it, and open **Activity** from any page to watch work in flight.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 💬 Chat
Streaming WebSocket chat that orchestrates every agent. Say *"scout cooking videos"* or *"download this URL"* and it just runs. Tappable quick-reply chips, follow-up questions that never lock the composer, and rich result cards that persist across reloads. The chat reads your live pipeline — *downloaded-but-not-clipped*, *generated-but-not-posted*, *scouted-but-not-downloaded* — and suggests the single highest-value next step instead of waiting to be asked.

</td>
<td width="50%" valign="top">

### 📲 Messaging
Two-way chat from your phone via **Telegram, WhatsApp, Discord, Slack** — connect one under Settings → Messaging with a one-time pairing code, so the bot answers only you. Command the planner from anywhere and get job alerts as they finish.

</td>
</tr>
<tr>
<td width="50%" valign="top">

### ⬇️ Universal downloader
yt-dlp under the hood — YouTube, TikTok, Bilibili, Instagram, Twitter/X, SoundCloud, Vimeo, and **1,800+ other sites**. No watermarks, no ads, no cap. (YouTube needs the source version until the release after v1.4.0.) Pick quality, container, subtitles, cover art and metadata; a stalled or failing download says why instead of hanging, and Cancel really stops it.

</td>
<td width="50%" valign="top">

### 🧰 22 built-in tools
Single-purpose utilities — captions, reframe, crop, compress, GIF, speed, trim, subtitles, watermark, merge, auto-zoom, music-visualizer, voice-over, silence removal, video download, plus AI helpers (translate, metadata, hook analysis, auto-chapters). **Most run 100% locally on FFmpeg + Whisper — no API key.** Each has an inline result preview and a history of what it produced.

</td>
</tr>
</table>

---

## 🆓 What works without API keys

The expensive parts are free and local. You only pay for the AI you choose to plug in.

| Feature | Powered by | Cost |
|:--------|:-----------|:-----|
| Video downloading from 1,800+ sites | yt-dlp | $0 |
| Audio transcription | Local faster-whisper | $0 |
| Voiceover (400+ voices, 70+ languages) | Edge TTS | $0 |
| Word-by-word animated captions | FFmpeg + ASS subtitles | $0 |
| Background music library | Royalty-free local library | $0 |
| Sound-effects auto-placement | FFmpeg-synthesized | $0 |
| Tools: reframe, crop, compress, GIF, speed, trim, watermark, merge, auto-zoom, music-visualizer, subtitles… | FFmpeg + Whisper | $0 |
| Motion-graphics rendering | Local HyperFrames engine | $0 |

YouTube / TikTok / Pexels still need free API keys — links in the [BYOK section](#-bring-your-own-keys-byok).

---

## 🚀 Quick Start

### Prerequisites

| Tool | macOS | Linux | Windows |
|:-----|:-----|:------|:--------|
| **Python 3.11 or 3.12** | `brew install python@3.12` | `apt install python3.12 python3.12-venv` | 3.12 from [python.org](https://www.python.org/downloads/windows/) |
| **Node.js 18+** | `brew install node` | `apt install nodejs npm` | [nodejs.org](https://nodejs.org/) |
| **FFmpeg** | `brew install ffmpeg` | `apt install ffmpeg` | [ffmpeg.org](https://ffmpeg.org/download.html) |

### Install & run

```bash
git clone https://github.com/openclaw-easy/ViralMint.git
cd ViralMint

python3.12 -m venv venv && source venv/bin/activate   # Windows: py -3.12 -m venv venv, then venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                                  # optional — keys can also be set in the UI
python run.py
```

The first run installs frontend deps, builds the SPA, starts the API, and opens your browser at **http://localhost:16888**.

> 📦 **Prefer an installer?** The download buttons are at the top of this page, and every version is on the [Releases page](https://github.com/openclaw-easy/ViralMint/releases).

> 💡 **No API key yet?** Open **Settings → AI Provider** after launch and paste an Anthropic, OpenAI, or OpenRouter key. OpenRouter is a single gateway to 300+ models — one key gets you Claude, GPT, Gemini, Llama, and Mistral. Prefer your own server? Pick **OpenAI-compatible** and enter its base URL (e.g. `http://localhost:11434/v1` for Ollama) and model name — no key needed for local servers. Edge TTS, Whisper, FFmpeg and yt-dlp need no key at all (Edge TTS and yt-dlp use the internet; Whisper downloads its model once).

### Build a desktop app from source (optional)

Prefer a clickable app to a terminal command? A self-contained PyInstaller pipeline builds a macOS `.dmg`, Linux `.tar.gz`, or Windows `.zip` from this source — your browser is still the UI.

```bash
PYTHON_BIN=./venv/bin/python VIRALMINT_VERSION=0.1.0-dev \
  bash desktop/scripts/build-app.sh
```

Output lands in `desktop/release/`. First build takes ~10–15 min (PyInstaller bundling is the long pole). Skip flags, signing/notarization env vars, and the smoke-test recipe are in **[`desktop/README.md`](desktop/README.md)**.

---

## 🧩 Use it from Claude Code, Codex or Cursor (MCP)

ViralMint serves the [Model Context Protocol](https://modelcontextprotocol.io) at `http://127.0.0.1:16888/mcp/`, so an AI agent can run the whole pipeline in plain language — *"find a breakout in home espresso, analyze it, and make me an original 45-second Short"*.

1. Start ViralMint and open **MCP** in the sidebar.
2. Pick your client (Claude Code, Claude Desktop, Codex, Cursor, Windsurf, Gemini CLI) and paste the snippet it shows. For Claude Code that's one `claude mcp add` line.
3. Click **Test connection** — it runs the same handshake your client will.

**69 tools** cover research (scout, breakouts, news, search demand, keyword scoring), acquisition (download, import, channels), creation (Smart Video, scripts, batch, motion graphics), the Clip Studio picker (suggest / auto-cut / manual cut), all the single-purpose editing tools, and job control (`wait_for_job` returns the finished file's path). Six built-in prompts (`viralmint:create_viral_short`, `viralmint:repurpose_long_form`, …) give the agent known-good recipes, and resources expose your recent videos, channels, niches and transcripts.

- **Your keys, your bill.** AI-backed tools run on the provider you configured under Settings → AI Provider — exactly like the UI.
- **Token-gated.** Every request needs the Bearer token from the /mcp page (stored at `<data dir>/mcp_token`; rotate it there). The page only shows the token to a browser on the same computer, even in LAN mode.
- **File-path tools read files on the machine running ViralMint.** That's what lets an agent say *"caption ~/Desktop/clip.mp4"* — and why the token deserves the same care as an SSH key.
- **Nothing is posted for you.** No MCP tool uploads or publishes; you post the finished video yourself.

**Motion graphics from Claude Code.** The agent writes the animation itself, ViralMint checks it, sends back what is wrong, and renders it on your computer. No AI key is needed, because your agent is the author. Claude Code made this one through the MCP server:

<img src="docs/demo/motion-from-claude-code.webp" alt="An animated title made by Claude Code through the ViralMint MCP server" width="640" />

Install the engine once under Settings → Motion Graphics (about 350 MB). In v1.4.0, also open the Motion Graphics page once before your agent starts; the source no longer needs that.

---

## 🔑 Bring your own keys (BYOK)

Every key can be set in `.env` *or* per-user inside the app under **Settings** — whichever is set takes priority. Per-user keys are **Fernet-encrypted** (AES-128-CBC + HMAC-SHA256) before storage. Keys go straight to the provider; ViralMint has no backend server in the middle.

| For | Provider | Where | Cost |
|:----|:---------|:------|:-----|
| AI chat, scripting, analysis | **Anthropic** · **OpenAI** · **OpenRouter** · any **OpenAI-compatible** server | [console.anthropic.com](https://console.anthropic.com) · [platform.openai.com](https://platform.openai.com/api-keys) · [openrouter.ai/keys](https://openrouter.ai/keys) · your server's base URL — Settings → AI Provider | Pay-per-use (free on a local server) |
| YouTube scouting · comments · My Channels | YouTube Data API v3 | [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials) — Settings → Service API Keys | Free 10K units/day |
| Stock footage | **Pexels** or **Pixabay** — set either key | [pexels.com/api](https://www.pexels.com/api/) · [pixabay.com/api/docs](https://pixabay.com/api/docs/) | Free |
| Premium voiceover (optional) | OpenAI TTS | [platform.openai.com](https://platform.openai.com/api-keys) | Pay-per-use |
| TikTok / Douyin scouting | **TikHub API** (recommended) | [tikhub.io](https://tikhub.io) | Free tier |
| Telegram / Discord / Slack | Bot tokens | Settings → Messaging | Free |
| WhatsApp | QR-scan pairing | Settings → Messaging | Free |

> ⚠️ **TikTok / Douyin session-cookie scouting** is available as an advanced fallback in Settings, but it violates the platforms' Terms of Service and the cookie's account is the one the platform sees acting. **Use the TikHub API path unless you have specifically accepted that risk.** See [LEGAL.md](LEGAL.md#tiktok) for details.

---

## 🏗️ Architecture

```
                     ┌────────────────────────────────────────────────┐
                     │            React 18 + MUI 7 SPA                │
                     │       (served by FastAPI in production)        │
                     │  Chat · Scout · Channels · Library             │
                     │  Smart Video · Clip Studio · Motion Graphics   │
                     │  Tools · MCP · Settings (incl. Messaging)      │
                     └─────────────────┬──────────────────────────────┘
                                       │  HTTP + WebSocket
                                       ▼
                     ┌────────────────────────────────────────────────┐
                     │           FastAPI · localhost:16888            │
                     ├────────────────────────────────────────────────┤
                     │  Planner Agent ─── streaming chat + actions    │
                     │  Scout Agent ───── YouTube · TikTok · Douyin   │
                     │                    (+ yt-dlp dynamic search)   │
                     │  Download Agent ── yt-dlp (1,800+ sites)       │
                     │  Analyzer Agent ── Whisper + AI insights       │
                     │  Smart Video ───── scenes → voice takes →      │
                     │                    stock/own clips → render    │
                     │  Motion Renderer ─ local HyperFrames engine    │
                     │  Messaging ─────── Telegram · WhatsApp ·       │
                     │                    Discord · Slack             │
                     └─────────────────┬──────────────────────────────┘
                                       │
              ┌────────────────────────┼─────────────────────────┐
              ▼                        ▼                         ▼
    ┌─────────────────┐    ┌──────────────────────┐    ┌──────────────────┐
    │  SQLite local   │    │  storage/ on disk    │    │  External APIs   │
    │  (encrypted     │    │  videos · audio ·    │    │  (BYOK, direct)  │
    │   credentials)  │    │  thumbnails · sfx    │    │                  │
    └─────────────────┘    └──────────────────────┘    └──────────────────┘
```

### Tech stack

| Layer | Stack |
|:------|:------|
| **Backend** | Python 3.11 / 3.12 · FastAPI · SQLAlchemy 2.0 (async) · SQLite · WebSockets |
| **Frontend** | React 18 · Vite · MUI 7 · Zustand · React Router 6 |
| **AI (BYOK)** | Anthropic Claude SDK · OpenAI SDK · OpenRouter (300+ models via one key) · any OpenAI-compatible server (Ollama, LM Studio, vLLM…) |
| **Transcription** | faster-whisper (local, multilingual, CPU int8) |
| **TTS** | Edge TTS (free) · OpenAI TTS |
| **Video** | Pexels / Pixabay stock · FFmpeg · Ken Burns for stills |
| **Captions** | FFmpeg + ASS (word-by-word highlight animation) |
| **Download** | yt-dlp (1,800+ sites) |
| **Messaging** | python-telegram-bot · discord.py · slack-sdk · neonize (WhatsApp) |
| **Security** | Fernet (AES-128-CBC + HMAC-SHA256) for credentials at rest |

---

## 📸 Screenshots

<table>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/clipper-bench.webp"><img src="docs/screenshots/clipper-bench.webp" alt="Clip Studio — the cutting bench, with a filmstrip timeline and pending cuts" /></a>
  <sub><b>Clip Studio — the cutting bench</b><br/>Drag across the source's own frames. Speech lane, sentence snapping, IN/OUT previews, and typeable timecodes. Nothing renders until you press Cut.</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/auto-cut.webp"><img src="docs/screenshots/auto-cut.webp" alt="Auto-cut — the AI picks the moments and cuts them in one press" /></a>
  <sub><b>Auto-cut — the express lane</b><br/>Trust the AI and skip the review step. It says how many clips that means for <i>this</i> video before you press the button.</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/library.webp"><img src="docs/screenshots/library.webp" alt="Library — media tabs and origin chips over renders, downloads and tool outputs" /></a>
  <sub><b>Library — everything you own</b><br/>One view over renders, downloads, every tool output and your music folder. Tabs say what a file is; chips say where it came from.</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/motion-graphics.webp"><img src="docs/screenshots/motion-graphics.webp" alt="Motion Graphics — an embedded animation studio with a timeline and inspector" /></a>
  <sub><b>Motion Graphics — designed video, rendered locally</b><br/>Kinetic type, stat cards, lower thirds. The AI writes the composition; you refine it on a timeline and render on your own machine.</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/smart-video.webp"><img src="docs/screenshots/smart-video.webp" alt="Smart Video studio" /></a>
  <sub><b>Smart Video Studio</b><br/>Each sentence or two becomes a scene you can watch, hear and change before you render — up to 40 of them. Mix stock with your own clips and pick a look.</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/tools.webp"><img src="docs/screenshots/tools.webp" alt="Tools — 22 single-purpose utilities" /></a>
  <sub><b>Tools — 22 utilities</b><br/>Reframe, crop, compress, watermark, GIF, speed, trim, subtitles, voice-over, hook analysis — most run locally with no API key.</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/chat.webp"><img src="docs/screenshots/chat.webp" alt="Chat — the agent that runs the pipeline" /></a>
  <sub><b>Chat — the agent that runs it</b><br/>Paste a URL, name a niche, or ask for a video. It dispatches the right agent and reports back in the same thread.</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/messaging.webp"><img src="docs/screenshots/messaging.webp" alt="Settings → Messaging — Telegram, WhatsApp, Discord, Slack" /></a>
  <sub><b>Messaging — drive it from your phone</b><br/>Connect Telegram, WhatsApp, Discord or Slack in Settings to command the same agent and get job alerts as they finish.</sub>
</td>
</tr>
</table>

---

## 📁 Project structure

```
ViralMint/
├── run.py                          # 🚀 Single entry point
├── launcher.py                     # System-tray launcher (the desktop app's entry point)
│
├── backend/
│   ├── agents/                     # Planner, Scout, Download, Analyzer, Generator
│   ├── api/                        # REST + WebSocket endpoints
│   ├── core/                       # AI client, BYOK key resolver, crypto, WebSocket manager
│   ├── mcp/                        # MCP server at /mcp — tools, prompts, resources
│   ├── messaging/                  # Telegram / WhatsApp / Discord / Slack channels
│   ├── models/                     # SQLAlchemy models
│   └── services/                   # TTS, video gen, captions, music, yt-dlp, Whisper,
│                                   #   motion rendering, library index, …
│
├── frontend/
│   └── src/
│       ├── pages/                  # Chat · Scout · Channels · Library · Smart Video ·
│       │                           #   Clip Studio · Motion Graphics · Tools · MCP · Settings
│       ├── components/             # Reusable UI (chat, settings, videos, …)
│       ├── hooks/                  # WebSocket, settings, jobs, source video
│       └── store/                  # Zustand global state
│
├── tests/                          # pytest suite (4,000+ tests)
├── storage/                        # Downloaded videos, audio, generated output (gitignored)
│
├── requirements.txt
├── .env.example
├── CONTRIBUTING.md
├── SECURITY.md
└── LICENSE                         # AGPL-3.0
```

---

## 🤝 Contributing

Pull requests welcome — bug fixes, new platforms, additional messaging channels, performance work, docs, anything. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and house style, and the [Code of Conduct](CODE_OF_CONDUCT.md) before opening your first issue.

- 📋 **Recent changes:** [CHANGELOG.md](CHANGELOG.md)
- 🐛 **Report a bug:** [open an issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=bug_report.md)
- 💡 **Request a feature:** [open an issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=feature_request.md)
- 🔐 **Security vulnerability:** [SECURITY.md](SECURITY.md) — **do not** file a public issue.

## 📜 License & responsible use

ViralMint is licensed under the **GNU Affero General Public License v3.0** ([LICENSE](LICENSE)).

- ✅ Free for personal use, commercial use, modification, and redistribution
- ✅ Run a SaaS on top of it
- ⚠️ If you distribute it (or run it as a public network service), you must share your modified source under the same AGPL-3.0 terms

**ViralMint is a tool you run on your own machine.** The maintainers don't host your content or proxy your API calls — every action is you, acting on your own platforms and keys. Read [LEGAL.md](LEGAL.md) before using the scouting and downloader features so you understand what's sanctioned (YouTube Data API, Pexels), what's at-your-own-risk (TikTok/Douyin session-cookie scouting), and what you're responsible for under each platform's Terms of Service.

---

### 🙋 Don't want to self-host?

The other edition is the **[ViralMint app](https://viralmint.net)** (web and desktop, one account, pay as you go, no API keys). It is closed-source and adds AI shorts, AI video clips, music videos from your own song, AI music, on-device voice cloning and a hosted MCP server. Full comparison: **[docs/hosted-vs-self-hosted.md](docs/hosted-vs-self-hosted.md)**. The app pages people use most: the [AI clipper](https://viralmint.net/ai-clipper/), [Video Studio](https://viralmint.net/video-studio/), the [music video generator](https://viralmint.net/ai-music-video-generator/) and the [MCP server](https://viralmint.net/mcp/). Otherwise, everything you need is right here — read on and `python run.py`.

---

<div align="center">

## ⭐ If ViralMint is useful to you, star it

Stars are the single biggest thing that helps this project — they attract contributors, unlock awesome-list eligibility, and tell other creators it's worth a look. It takes one click.

**[⭐ Star openclaw-easy/ViralMint](https://github.com/openclaw-easy/ViralMint)**

<!-- Star-history chart. The repo slug is LOWERCASE on purpose: the
     mixed-case URL answers 301, and GitHub's image proxy caches whatever the
     first fetch returned. Re-probe before touching this (200 + an SVG with
     an axis = working; verified rendering on github.com 2026-10-17):
     curl -s -o /dev/null -w '%{http_code}' 'https://api.star-history.com/svg?repos=openclaw-easy/viralmint&type=Date'
     NEVER put a raw github_pat_ token in this URL (it would be public). -->
<a href="https://www.star-history.com/#openclaw-easy/ViralMint&Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=openclaw-easy/viralmint&type=Date&theme=dark" />
    <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=openclaw-easy/viralmint&type=Date" />
    <img alt="ViralMint star history chart" src="https://api.star-history.com/svg?repos=openclaw-easy/viralmint&type=Date" width="600" />
  </picture>
</a>


<br/>

**Built with FastAPI, React, Whisper, FFmpeg, and a lot of async Python.**

Website: **[viralmint.net](https://viralmint.net)** · Source: **[github.com/openclaw-easy/ViralMint](https://github.com/openclaw-easy/ViralMint)** · License: **[AGPL-3.0](LICENSE)**

</div>
