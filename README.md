<div align="center">

<img src="frontend/public/icon-192.png" alt="ViralMint" width="80" height="80" />

# ViralMint

### The open-source Opus Clip alternative that runs on your own computer

**Opus Clip costs $15 to $29 a month. This costs $0: no watermark, no monthly limit, and your videos stay on your computer.**

<img src="docs/demo/long-video-to-clip.webp" alt="Before and after: a 1962 film of a speech, and the upright captioned clip ViralMint cut from it" width="900" />

<sub>Real output of v1.4.0, not a mock-up: framed with the Crop tool, then cut and captioned in the Clipper. Film: President Kennedy at Rice University, 12 September 1962, NASA, public domain. No endorsement implied.</sub>

<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-mac.dmg"><img src="https://img.shields.io/badge/Download%20for-Mac%20%28Apple%20chip%29%20261%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="Download for Mac (Apple chip) 261 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-mac-intel.dmg"><img src="https://img.shields.io/badge/Download%20for-Mac%20%28Intel%29%20288%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="Download for Mac (Intel) 288 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-win.zip"><img src="https://img.shields.io/badge/Download%20for-Windows%20312%20MB-d9744f?style=for-the-badge&logo=windows11&logoColor=white" alt="Download for Windows 312 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-linux.tar.gz"><img src="https://img.shields.io/badge/Download%20for-Linux%20396%20MB-d9744f?style=for-the-badge&logo=linux&logoColor=white" alt="Download for Linux 396 MB" height="36"></a>

|  | ViralMint (this repository) | Opus Clip Free | Opus Clip Starter | Opus Clip Pro |
|:--|:--|:--|:--|:--|
| **Price** | **$0** | $0 | $15 a month | $29 a month |
| **Watermark** | None | Yes | None | None |
| **How long you can export a clip** | No limit, it is on your disk | 3 days | 30 days | No limit |
| **Your video** | Stays on your computer | Processed in their cloud | Processed in their cloud | Processed in their cloud |
| **The AI that picks the moments** | Your own key, or a local model | Included | Included | Included |
| **Source code** | Open (AGPL-3.0) | Closed | Closed | Closed |

<sub>Opus Clip's prices and limits are from [opus.pro/pricing](https://www.opus.pro/pricing), read on 24 December 2026. What Opus Clip does better: it needs no setup, the AI is included, and it frames the speaker by itself. Here you draw the crop box yourself, or get blurred bars.</sub>

**And it is more than a clipper: an all-in-one video pipeline.** Find trending videos, download from 1,000+ sites, cut long videos into captioned shorts, turn a script into a finished video, design motion graphics, and edit with 22 built-in tools. Work in the app, by chat, or from Claude Code, Codex and Cursor.

ViralMint is free software (AGPL-3.0): no watermark, no monthly limit, no telemetry. AI features run on your own key. Downloading, transcribing, cutting by hand and most of the tools need none.

<!-- The badges auto-update from GitHub. Glama and AlternativeTo link this
     project's entries there; awesome-list reviewers look for the license, CI
     and release badges, so keep those. -->
[![Stars](https://img.shields.io/github/stars/openclaw-easy/ViralMint?style=flat-square&logo=github&color=yellow)](https://github.com/openclaw-easy/ViralMint)
[![Release](https://img.shields.io/github/v/release/openclaw-easy/ViralMint?style=flat-square&color=blue&label=latest)](https://github.com/openclaw-easy/ViralMint/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/openclaw-easy/ViralMint/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI)](https://github.com/openclaw-easy/ViralMint/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](LICENSE)
[![openclaw-easy/ViralMint MCP server](https://glama.ai/mcp/servers/openclaw-easy/ViralMint/badges/score.svg)](https://glama.ai/mcp/servers/openclaw-easy/ViralMint)
[![ViralMint on AlternativeTo](https://img.shields.io/badge/AlternativeTo-ViralMint-lightgrey?style=flat-square)](https://alternativeto.net/software/viralmint/about/)

[Features](#-features) • [What works without keys](#-what-works-without-api-keys) • [Quick Start](#-quick-start) • [Use it from Claude Code](#-use-it-from-claude-code-codex-or-cursor-mcp) • [Two editions](#two-editions) • [Contributing](CONTRIBUTING.md)

**English** · [简体中文](README.zh-CN.md) · [日本語](README.ja.md)

</div>

**The installers are not signed**, so your computer will warn you the first time. On a Mac, open ViralMint once, then go to System Settings → Privacy & Security and click **Open Anyway** ([Apple's steps](https://support.apple.com/en-us/102445)). On Windows, click **More info** → **Run anyway**.

## 🎯 Features

<img src="docs/demo/all-in-one.webp" alt="Four parts of ViralMint: the Clipper, Video Studio, Motion Graphics and the Library" width="900" />

<table>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/clipper-bench.webp"><img src="docs/screenshots/clipper-bench.webp" alt="Clipper: a long video on the timeline with clips marked on it" /></a>

### ✂️ Clipper
Cut one long video into many shorts on a real timeline. Drag across the video's own frames, see the first and last frame of each cut, and snap to sentence boundaries so no clip opens mid-word. Mark clips by hand, paste timecodes, or ask the AI for the best moments and change its picks before anything renders.

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/auto-cut.webp"><img src="docs/screenshots/auto-cut.webp" alt="The Auto-cut dialog, which says how many clips it will make" /></a>

### ⚡ Auto-cut
Skip the review: the AI picks the moments, scores them on hook, flow, value and trend fit, and cuts them in one press. It tells you how many clips to expect first. Captions, silence removal and vertical 9:16 are switches in the same window. Clips keep the shape of your video unless you switch vertical on, which puts a landscape picture over a blurred background.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/video-studio.webp"><img src="docs/screenshots/video-studio.webp" alt="Video Studio: a four-scene project with preview, voices and timeline" /></a>

### 🎬 Video Studio
Write or paste a script, or let your AI draft one from a topic. It becomes a project of up to 40 scenes, each with a voice take you can play and a clip you can watch: stock footage or your own. Change a line and only that scene is voiced again. Then render what you previewed, with word-by-word captions and music.

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/motion-graphics.webp"><img src="docs/screenshots/motion-graphics.webp" alt="Motion Graphics: an animated title card open in the studio" /></a>

### 🎞️ Motion Graphics
Animated titles, stat cards, lower thirds and product showcases, with no footage at all. Describe what you want and the AI writes the animation. Refine it on a timeline with layers and an inspector, then render it on your own computer. The engine installs on demand.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/tools.webp"><img src="docs/screenshots/tools.webp" alt="The Tools page" /></a>

### 🧰 22 built-in tools
Captions, reframe, crop, compress, GIF, speed, trim, merge, watermark, subtitles, voice-over, silence removal, audio clean-up, auto-zoom and music visualizer, plus AI helpers: translate and dub, metadata, hook analysis and auto-chapters. Most run on your computer with no API key.

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/library.webp"><img src="docs/screenshots/library.webp" alt="The Library with videos, clips, audio and subtitles" /></a>

### 🗂️ Library
Everything you downloaded, imported or made, in one place. Tabs say what a file is, chips say where it came from, and **By source** shows a video next to everything you made from it.

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/chat.webp"><img src="docs/screenshots/chat.webp" alt="The chat page" /></a>

### 💬 Chat
Say *"scout cooking videos"* or paste a link, and the chat runs the job and reports back in the same thread. It knows what you have downloaded, clipped and made, and suggests the next step. Needs an AI key or a local model.

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/messaging.webp"><img src="docs/screenshots/messaging.webp" alt="Messaging settings: Telegram, WhatsApp, Discord and Slack" /></a>

### 📲 Messaging
The same chat on your phone through **Telegram, WhatsApp, Discord or Slack**. A one-time pairing code makes the bot answer only you, and it tells you when a job is done.

</td>
</tr>
</table>

**🔍 Scout.** Find trending videos on **YouTube, TikTok and Douyin**, with AI virality scores, Google Trends demand, view velocity, and outliers that beat their channel's usual views 3 to 20 times over.

**⬇️ Downloader.** YouTube, TikTok, Bilibili, Instagram, X, SoundCloud, Vimeo and **1,000+ other sites** through yt-dlp. Pick the quality, format, subtitles and cover art. A download that fails says why, and Cancel really stops it.

**🧠 Analyze.** Whisper transcribes on your computer. Your AI then explains the hook, structure, tone and weak spots, segment by segment, and suggests titles.

## ✨ Why ViralMint

|   |   |
|---|---|
| 🔒 **Local first** | Your videos, transcripts and projects stay on your computer, and so do cutting, captions, transcription and rendering. An AI feature sends what it needs straight to the provider you chose. The free voices send the line to be spoken to Microsoft's Edge service. |
| 🔑 **Your keys, no middleman** | Use Anthropic, OpenAI, OpenRouter, or any OpenAI-compatible server such as Ollama, LM Studio or vLLM. Keys are encrypted on your disk, and there is no ViralMint server in between. |
| 🧩 **Made for AI agents** | A built-in MCP server gives Claude Code, Codex, Cursor and others 69 tools: scout, download, clip, make, edit and wait for the result. |
| 🧪 **Tested and open** | Over 5,000 automated tests run on every change. Fork it, change it, build a business on it: AGPL-3.0. |

## 🆓 What works without API keys

| Feature | Powered by | Cost |
|:--------|:-----------|:-----|
| Video downloads from 1,000+ sites | yt-dlp | $0 |
| Transcription | Whisper, on your computer (downloads its model once) | $0 |
| Voice-over (300+ voices, 70+ languages) | Edge TTS, over the internet | $0 |
| Cutting clips by hand | FFmpeg | $0 |
| Word-by-word animated captions | FFmpeg | $0 |
| Background music and sound effects | Your own music folder, built-in effects | $0 |
| Reframe, crop, compress, GIF, speed, trim, watermark, merge, auto-zoom, music visualizer, subtitles… | FFmpeg and Whisper | $0 |
| Motion graphics written by your coding agent | HyperFrames, on your computer | $0 |

YouTube scouting and stock footage need a free key, and TikTok and Douyin scouting need a TikHub key. The links are under [Bring your own keys](#-bring-your-own-keys-byok).

## 🚀 Quick Start

**The easy way:** use a download button at the top of this page. Every version is on the [Releases page](https://github.com/openclaw-easy/ViralMint/releases).

### Let your coding agent install it from source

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

Don't ask for API keys in this chat. I add them myself, in Settings or in .env.
```

### Install it from source yourself

| Tool | macOS | Linux | Windows |
|:-----|:-----|:------|:--------|
| **Python 3.11 or 3.12** | `brew install python@3.12` | `apt install python3.12 python3.12-venv` | 3.12 from [python.org](https://www.python.org/downloads/windows/) |
| **Node.js 18+** | `brew install node` | `apt install nodejs npm` | [nodejs.org](https://nodejs.org/) |
| **FFmpeg** | `brew install ffmpeg` | `apt install ffmpeg` | [ffmpeg.org](https://ffmpeg.org/download.html) |

```bash
git clone https://github.com/openclaw-easy/ViralMint.git
cd ViralMint

python3.12 -m venv venv && source venv/bin/activate   # Windows: py -3.12 -m venv venv, then venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                                  # optional — AI and YouTube keys can also be set in the UI
python run.py
```

The first run installs the frontend's packages, builds the interface, starts the app and opens your browser at **http://localhost:16888**.

**To use AI features,** open **Settings → AI Provider** and paste an Anthropic, OpenAI or OpenRouter key. One OpenRouter key covers 300+ models. For your own server, pick **OpenAI-compatible** and enter its address (for Ollama, `http://localhost:11434/v1`) and a model name. Local servers need no key.

### Build a desktop app from source (optional)

Prefer a clickable app to a terminal command? A self-contained PyInstaller pipeline builds a macOS `.dmg`, Linux `.tar.gz`, or Windows `.zip` from this source — your browser is still the UI.

```bash
PYTHON_BIN=./venv/bin/python VIRALMINT_VERSION=0.1.0-dev \
  bash desktop/scripts/build-app.sh
```

Output lands in `desktop/release/`. First build takes ~10–15 min (most of that is PyInstaller). Skip flags, signing/notarization env vars, and the smoke-test recipe are in **[`desktop/README.md`](desktop/README.md)**.

## 🧩 Use it from Claude Code, Codex or Cursor (MCP)

ViralMint serves the [Model Context Protocol](https://modelcontextprotocol.io) at `http://127.0.0.1:16888/mcp/`, so an AI agent can run the whole pipeline in plain language — *"find a breakout in home espresso, analyze it, and make me an original 45-second Short"*.

1. Start ViralMint and open **MCP** in the sidebar.
2. Pick your client (Claude Code, Claude Desktop, Codex, Cursor, Windsurf, Gemini CLI) and paste the snippet it shows. For Claude Code that's one `claude mcp add` line.
3. Click **Test connection** — it runs the same handshake your client will.

The **69 tools** cover:

- **Research:** scout, breakouts, news, search demand, keyword scoring
- **Getting videos:** download, import, channels
- **Making videos:** Video Studio, scripts, batch, motion graphics
- **Clipper:** suggest clips, auto-cut, cut by hand
- **Editing:** every single-purpose tool
- **Jobs:** `wait_for_job` returns the finished file's path

Six built-in prompts (`viralmint:create_viral_short`, `viralmint:repurpose_long_form`, …) give the agent recipes that work. Resources let it read your recent videos, channels, niches and transcripts.

- **Your keys, your bill.** AI-backed tools run on the provider you configured under Settings → AI Provider — exactly like the UI.
- **Token-gated.** Every request needs the Bearer token from the /mcp page (stored at `<data dir>/mcp_token`; rotate it there). The page only shows the token to a browser on the same computer, even in LAN mode.
- **File-path tools read files on the machine running ViralMint.** That's what lets an agent say *"caption ~/Desktop/clip.mp4"* — and why the token deserves the same care as an SSH key.
- **Nothing is posted for you.** No MCP tool uploads or publishes.

**Motion graphics from Claude Code.** The agent writes the animation itself, ViralMint checks it, sends back what is wrong, and renders it on your computer. No AI key is needed, because your agent is the author. Claude Code made this one through the MCP server:

<img src="docs/demo/motion-from-claude-code.webp" alt="An animated title made by Claude Code through the ViralMint MCP server" width="640" />

Install the engine once under Settings → Add-ons (about 350 MB).

## 🔑 Bring your own keys (BYOK)

Set your AI provider and YouTube keys in the app under **Settings**, or in `.env`. If a key is in both places, the one in the app is used. Stock footage, TikHub and OpenAI voice keys go in `.env` only; with the installed app that file is `ViralMint/.env` in your home folder. Bot tokens are set in the app. Keys and tokens saved in the app are **Fernet-encrypted** (AES-128-CBC + HMAC-SHA256) before storage. Keys go straight to the provider; ViralMint has no backend server in the middle.

| For | Provider | Where | Cost |
|:----|:---------|:------|:-----|
| AI chat, scripting, analysis | **Anthropic** · **OpenAI** · **OpenRouter** · any **OpenAI-compatible** server | [console.anthropic.com](https://console.anthropic.com) · [platform.openai.com](https://platform.openai.com/api-keys) · [openrouter.ai/keys](https://openrouter.ai/keys) · your server's base URL — Settings → AI Provider | Pay-per-use (free on a local server) |
| YouTube scouting · comments · My Channels | YouTube Data API v3 | [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials) — Settings → Service API Keys | Free 10K units/day |
| Stock footage | **Pexels** or **Pixabay** — set either key | [pexels.com/api](https://www.pexels.com/api/) · [pixabay.com/api/docs](https://pixabay.com/api/docs/) — `PEXELS_API_KEY` / `PIXABAY_API_KEY` | Free |
| Premium voiceover (optional) | OpenAI TTS | [platform.openai.com](https://platform.openai.com/api-keys) — `OPENAI_API_KEY` | Pay-per-use |
| TikTok / Douyin scouting | **TikHub API** (recommended) | [tikhub.io](https://tikhub.io) — `TIKHUB_API_KEY` | Free tier |
| Telegram / Discord / Slack | Bot tokens | Settings → Messaging | Free |
| WhatsApp | QR-scan pairing | Settings → Messaging | Free |

> ⚠️ **TikTok / Douyin session-cookie scouting** is available as an advanced fallback in Settings, but it violates the platforms' Terms of Service and the cookie's account is the one the platform sees acting. **Use the TikHub API path unless you have specifically accepted that risk.** See [LEGAL.md](LEGAL.md#tiktok) for details.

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
| **Upload to YouTube or TikTok from the Library** | Yes | No, you post the file yourself |
| **WhatsApp and Discord bots** | Yes | No, Telegram and Slack only |
| **Installers** | Not signed | Signed and notarized on Mac |
| **Best for** | People who want the code, their own keys and full control | People who want no setup |

More detail: [the two editions compared](docs/hosted-vs-self-hosted.md).

App pages: [AI clipper](https://viralmint.net/ai-clipper/) · [Video Studio](https://viralmint.net/video-studio/) · [music video generator](https://viralmint.net/ai-music-video-generator/) · [MCP server](https://viralmint.net/mcp/)

## 🏗️ Architecture

```
                     ┌────────────────────────────────────────────────┐
                     │            React 18 + MUI 7 SPA                │
                     │       (served by FastAPI in production)        │
                     │  Chat · Scout · Channels · Library             │
                     │  Video Studio · Clipper · Motion Graphics      │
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
                     │  Download Agent ── yt-dlp (1,000+ sites)       │
                     │  Analyzer Agent ── Whisper + AI insights       │
                     │  Video Studio ──── scenes → voice takes →      │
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
| **Captions** | FFmpeg + ASS (word-by-word highlight; Chinese, Japanese, Korean, Arabic and Thai too) |
| **Download** | yt-dlp (1,000+ sites) |
| **Messaging** | python-telegram-bot · discord.py · slack-sdk · neonize (WhatsApp) |
| **Security** | Fernet (AES-128-CBC + HMAC-SHA256) for credentials at rest |

<details>
<summary><b>Project structure</b></summary>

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
│       ├── pages/                  # Chat · Scout · Channels · Library · Video Studio ·
│       │                           #   Clipper · Motion Graphics · Tools · MCP · Settings
│       ├── components/             # Reusable UI (chat, settings, videos, …)
│       ├── hooks/                  # WebSocket, settings, jobs, source video
│       └── store/                  # Zustand global state
│
├── tests/                          # pytest suite (5,000+ tests)
├── storage/                        # Downloaded videos, audio, generated output (gitignored)
│
├── requirements.txt
├── .env.example
├── CONTRIBUTING.md
├── SECURITY.md
└── LICENSE                         # AGPL-3.0
```

</details>

## 🤝 Contributing

Pull requests welcome — bug fixes, new platforms, additional messaging channels, performance work, docs, anything. Read [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and house style, and the [Code of Conduct](CODE_OF_CONDUCT.md) before opening your first issue.

- 📋 **Recent changes:** [CHANGELOG.md](CHANGELOG.md)
- 🐛 **Report a bug:** [open an issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=bug_report.yml)
- 💡 **Request a feature:** [open an issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=feature_request.md)
- 🔐 **Security vulnerability:** [SECURITY.md](SECURITY.md) — **do not** file a public issue.

## 📜 License & responsible use

ViralMint is licensed under the **GNU Affero General Public License v3.0** ([LICENSE](LICENSE)).

- ✅ Free for personal use, commercial use, modification, and redistribution
- ✅ Run a SaaS on top of it
- ⚠️ If you distribute it (or run it as a public network service), you must share your modified source under the same AGPL-3.0 terms

**ViralMint is a tool you run on your own machine.** The maintainers don't host your content or proxy your API calls — every action is you, acting on your own platforms and keys. Read [LEGAL.md](LEGAL.md) before using the scouting and downloader features so you understand what's sanctioned (YouTube Data API, Pexels, Pixabay), what's at-your-own-risk (TikTok/Douyin session-cookie scouting), and what you're responsible for under each platform's Terms of Service.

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

<a href="https://www.opensourcealternatives.to"><img src="https://www.opensourcealternatives.to/badge-osa.svg" alt="As seen on Open Source Alternatives" height="12" /></a>

</div>
