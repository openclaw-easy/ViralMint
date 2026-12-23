<div align="center">

<img src="frontend/public/icon-192.png" alt="ViralMint" width="80" height="80" />

# ViralMint

### 在你自己电脑上运行的开源 Opus Clip 替代品

**Opus Clip 每月 15 到 29 美元。ViralMint 是 0 美元：没有水印，没有每月限额，视频留在你自己的电脑上。**

<img src="docs/demo/long-video-to-clip.webp" alt="前后对比：1962 年的演讲影片，以及 ViralMint 从中剪出的带字幕竖屏短片" width="900" />

<sub>这是 v1.4.0 的真实输出，不是效果图：先用「裁切画面」工具取景，再在 Clipper 里剪切并加字幕。影片：肯尼迪总统在莱斯大学的演讲，1962 年 9 月 12 日，NASA，公有领域。不代表任何形式的背书。</sub>

<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-mac.dmg"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Mac%EF%BC%88Apple%20%E8%8A%AF%E7%89%87%EF%BC%89%20261%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="下载 Mac（Apple 芯片） 261 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-mac-intel.dmg"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Mac%EF%BC%88Intel%EF%BC%89%20288%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="下载 Mac（Intel） 288 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-win.zip"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Windows%20312%20MB-d9744f?style=for-the-badge&logo=windows11&logoColor=white" alt="下载 Windows 312 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-linux.tar.gz"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Linux%20396%20MB-d9744f?style=for-the-badge&logo=linux&logoColor=white" alt="下载 Linux 396 MB" height="36"></a>

|  | ViralMint（本仓库） | Opus Clip 免费版 | Opus Clip Starter | Opus Clip Pro |
|:--|:--|:--|:--|:--|
| **价格** | **$0** | $0 | 每月 $15 | 每月 $29 |
| **水印** | 没有 | 有 | 没有 | 没有 |
| **片段可导出的期限** | 不限，文件就在你的硬盘上 | 3 天 | 30 天 | 不限 |
| **你的视频** | 留在你的电脑上 | 在对方的云端处理 | 在对方的云端处理 | 在对方的云端处理 |
| **挑选精彩片段的 AI** | 用你自己的密钥，或本地模型 | 已包含 | 已包含 | 已包含 |
| **源代码** | 开源（AGPL-3.0） | 闭源 | 闭源 | 闭源 |

<sub>Opus Clip 的价格和限制来自 [opus.pro/pricing](https://www.opus.pro/pricing)，读取于 2026 年 12 月 24 日。Opus Clip 做得更好的地方：不用配置，AI 已包含在价格里，还会自动把画面对准说话的人。在这里要自己画裁切框，或者用模糊背景补边。</sub>

**而且不只是剪片：它是一站式视频创作工具。** 发现热门视频，从 1,000 多个网站下载，把长视频剪成带字幕的短视频，把脚本做成完整的视频，设计动态图形，还有 22 个内置工具可用来编辑。可以在应用里操作，可以用聊天指挥，也可以从 Claude Code、Codex 和 Cursor 里调用。

ViralMint 是自由软件（AGPL-3.0）：没有水印，没有每月限额，不收集任何使用数据。AI 功能用你自己的密钥；下载、转写、手动剪辑和大多数工具都不需要密钥。

<!-- The badges auto-update from GitHub. Glama and AlternativeTo link this
     project's entries there; awesome-list reviewers look for the license, CI
     and release badges, so keep those. -->
[![Stars](https://img.shields.io/github/stars/openclaw-easy/ViralMint?style=flat-square&logo=github&color=yellow)](https://github.com/openclaw-easy/ViralMint)
[![Release](https://img.shields.io/github/v/release/openclaw-easy/ViralMint?style=flat-square&color=blue&label=latest)](https://github.com/openclaw-easy/ViralMint/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/openclaw-easy/ViralMint/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI)](https://github.com/openclaw-easy/ViralMint/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](LICENSE)
[![openclaw-easy/ViralMint MCP server](https://glama.ai/mcp/servers/openclaw-easy/ViralMint/badges/score.svg)](https://glama.ai/mcp/servers/openclaw-easy/ViralMint)
[![ViralMint on AlternativeTo](https://img.shields.io/badge/AlternativeTo-ViralMint-lightgrey?style=flat-square)](https://alternativeto.net/software/viralmint/about/)

[功能特性](#-功能特性) • [无需密钥的功能](#-无需-api-密钥即可使用的功能) • [快速开始](#-快速开始) • [在 Claude Code 里使用](#-在-claude-codecodex-或-cursor-里使用mcp) • [两个版本](#两个版本) • [参与贡献](CONTRIBUTING.md)

[English](README.md) · **简体中文** · [日本語](README.ja.md)

</div>

**安装包没有签名**，第一次打开时系统会提示警告。Mac：先打开一次 ViralMint，再到「系统设置 → 隐私与安全性」点击**仍要打开**（[Apple 官方说明](https://support.apple.com/zh-cn/102445)）。Windows：点击**更多信息** → **仍要运行**。

## 🎯 功能特性

<img src="docs/demo/all-in-one.webp" alt="ViralMint 的四个部分：Clipper、Video Studio、Motion Graphics 和素材库" width="900" />

<table>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/clipper-bench.webp"><img src="docs/screenshots/clipper-bench.webp" alt="Clipper：时间轴上的长视频，已标出多个片段" /></a>

### ✂️ Clipper（剪片）
在真正的时间轴上，把一条长视频剪成多条短视频。直接在视频画面上拖选，查看每个片段的第一帧和最后一帧，并自动对齐到句子边界，不会从半句话开始。可以手动标记、粘贴时间码，也可以让 AI 找出最精彩的部分，渲染之前随时修改它的选择。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/auto-cut.webp"><img src="docs/screenshots/auto-cut.webp" alt="自动剪辑窗口，会先说明将剪出多少个片段" /></a>

### ⚡ 自动剪辑（Auto-cut）
跳过逐条检查：AI 挑选片段，按钩子、流畅度、价值和趋势契合度打分，一键剪好。开始之前会先告诉你大约能剪出几条。字幕、去除静音和 9:16 竖屏都在同一个窗口里开关。片段默认保持原视频的画面比例；打开竖屏后，横屏画面会变成 9:16，上下用模糊背景填充。

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/video-studio.webp"><img src="docs/screenshots/video-studio.webp" alt="Video Studio：四个场景的项目，带预览、语音和时间轴" /></a>

### 🎬 Video Studio
写一段脚本、粘贴一段，或者让你的 AI 根据主题起草。它会变成一个最多 40 个场景的项目，每个场景都有可以试听的配音和可以预览的画面：免费素材视频（Pexels / Pixabay）或你自己的视频。改一句话，只有那个场景会重新配音。然后渲染出你预览过的成片，带逐词字幕和音乐。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/motion-graphics.webp"><img src="docs/screenshots/motion-graphics.webp" alt="Motion Graphics：在工作室里打开的动态标题卡" /></a>

### 🎞️ Motion Graphics（动态图形）
动态标题、数据卡片、字幕条和产品展示，完全不需要拍摄素材。描述你想要的效果，AI 就会编写动画。在带图层和检查器的时间轴上调整，然后在自己的电脑上渲染。引擎按需安装。

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/tools.webp"><img src="docs/screenshots/tools.webp" alt="工具页面" /></a>

### 🧰 22 个内置工具
字幕、转竖屏、裁切画面、压缩、GIF、变速、修剪、合并、水印、字幕文件、配音、去除静音、音频增强、自动缩放和音乐可视化，另有 AI 助手：翻译与配音、标题描述、钩子分析和自动章节。大多数在你的电脑上运行，不需要 API 密钥。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/library.webp"><img src="docs/screenshots/library.webp" alt="素材库，包含视频、片段、音频和字幕" /></a>

### 🗂️ Library（素材库）
你下载、导入和制作的一切都在这里。标签页说明文件是什么，筛选按钮说明它从哪里来，**按来源**则把一条视频和你用它做出的所有内容放在一起。

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/chat.webp"><img src="docs/screenshots/chat.webp" alt="聊天页面" /></a>

### 💬 Chat（对话）
说一句“找找做饭的视频”，或者粘贴一个链接，聊天就会执行任务，并在同一个对话里汇报结果。它知道你下载、剪辑和制作过什么，会建议下一步。需要 AI 密钥或本地模型。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/messaging.webp"><img src="docs/screenshots/messaging.webp" alt="消息设置：Telegram、WhatsApp、Discord 和 Slack" /></a>

### 📲 Messaging（消息）
在手机上通过 **Telegram、WhatsApp、Discord 或 Slack** 使用同一个聊天。一次性配对码让机器人只回复你，任务完成时它会通知你。

</td>
</tr>
</table>

**🔍 Scout（发现）。** 在 **YouTube、TikTok 和抖音**上发现热门视频，提供 AI 爆款评分、Google Trends 需求、播放增速，以及播放量达到频道平时 3 到 20 倍的黑马视频。

**⬇️ 下载器。** 通过 yt-dlp 支持 YouTube、TikTok、Bilibili、Instagram、X、SoundCloud、Vimeo 以及 **1,000 多个其他网站**。可选画质、格式、字幕和封面。下载失败会说明原因，点取消就会真正停止。

**🧠 Analyze（分析）。** Whisper 在你的电脑上转写。随后你的 AI 会逐段解释钩子、结构、语气和薄弱之处，并建议标题。

## ✨ 为什么选择 ViralMint

|   |   |
|---|---|
| 🔒 **本地优先** | 视频、转写和项目都留在你的电脑上，剪辑、字幕、转写和渲染也都在本机完成。AI 功能只把所需内容直接发给你选择的服务商。免费语音会把要朗读的句子发给微软的 Edge 服务。 |
| 🔑 **用你自己的密钥，没有中间商** | 支持 Anthropic、OpenAI、OpenRouter，以及任何兼容 OpenAI 接口的服务器，例如 Ollama、LM Studio 或 vLLM。密钥加密保存在你的硬盘上，中间没有任何 ViralMint 服务器。 |
| 🧩 **为 AI 智能体而做** | 内置的 MCP 服务器为 Claude Code、Codex、Cursor 等提供 69 个工具：发现、下载、剪辑、制作、编辑，并等待结果。 |
| 🧪 **经过测试，完全开放** | 每次改动都会运行 5,000 多个自动化测试。可以 fork、修改，也可以用它创业：AGPL-3.0。 |

## 🆓 无需 API 密钥即可使用的功能

| 功能 | 依托 | 费用 |
|:-----|:-----|:-----|
| 从 1,000 多个网站下载视频 | yt-dlp | $0 |
| 转写 | Whisper，在你的电脑上运行（首次使用时下载一次模型） | $0 |
| 配音（300+ 语音，70+ 语言） | Edge TTS，需要联网 | $0 |
| 手动剪片段 | FFmpeg | $0 |
| 逐词动画字幕 | FFmpeg | $0 |
| 背景音乐和音效 | 你自己的音乐文件夹，内置音效 | $0 |
| 转竖屏、裁切画面、压缩、GIF、变速、修剪、水印、合并、自动缩放、音乐可视化、字幕文件等 | FFmpeg 和 Whisper | $0 |
| 由你的编程智能体编写的动态图形 | HyperFrames，在你的电脑上运行 | $0 |

YouTube 发现和素材视频需要免费密钥，TikTok 和抖音发现需要 TikHub 密钥。链接见[自带密钥](#-自带密钥-byok)。

## 🚀 快速开始

**最简单的方法：** 使用本页顶部的下载按钮。所有版本都在 [Releases 页面](https://github.com/openclaw-easy/ViralMint/releases)。

### 让编程智能体替你从源码安装

把下面这段粘贴给 Claude Code、Codex 或其他能执行命令的智能体：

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

### 自己从源码安装

| 工具 | macOS | Linux | Windows |
|:-----|:-----|:------|:--------|
| **Python 3.11 或 3.12** | `brew install python@3.12` | `apt install python3.12 python3.12-venv` | 从 [python.org](https://www.python.org/downloads/windows/) 安装 3.12 |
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

首次运行会安装前端依赖、构建界面、启动应用，并在浏览器中打开 <http://localhost:16888>。

**要使用 AI 功能，** 打开 **Settings → AI Provider**（设置），粘贴 Anthropic、OpenAI 或 OpenRouter 密钥。一个 OpenRouter 密钥可用 300 多个模型。想用自己的服务器，选择 **OpenAI-compatible**，填入地址（Ollama 为 `http://localhost:11434/v1`）和模型名。本地服务器不需要密钥。

### 从源码构建桌面应用（可选）

比起终端命令，更想要一个可点击的应用？一套自包含的 PyInstaller 流水线能从这份源码构建出 macOS 的 `.dmg`、Linux 的 `.tar.gz` 或 Windows 的 `.zip`——你的浏览器依然是界面。

```bash
PYTHON_BIN=./venv/bin/python VIRALMINT_VERSION=0.1.0-dev \
  bash desktop/scripts/build-app.sh
```

产物会输出到 `desktop/release/`。首次构建约需 10–15 分钟（PyInstaller 打包是耗时大头）。跳过标志、签名/公证的环境变量以及冒烟测试步骤都写在 **[`desktop/README.md`](desktop/README.md)** 里。

## 🧩 在 Claude Code、Codex 或 Cursor 里使用（MCP）

ViralMint 在 `http://127.0.0.1:16888/mcp/` 提供 [Model Context Protocol](https://modelcontextprotocol.io) 服务，AI 智能体可以用自然语言驱动整条流水线——*“在家用咖啡领域找一个爆款，分析它，再给我做一条原创的 45 秒 Short”*。

1. 启动 ViralMint，在侧边栏打开 **MCP**。
2. 选择你的客户端（Claude Code、Claude Desktop、Codex、Cursor、Windsurf、Gemini CLI），粘贴它显示的配置片段。Claude Code 只需一行 `claude mcp add`。
3. 点击 **Test connection**——它会执行和你的客户端完全相同的握手。

**69 个工具**包括：

- **选题研究：** 发现、爆款、新闻、搜索需求、关键词评分
- **获取视频：** 下载、导入、频道
- **制作视频：** Video Studio、脚本、批量、动态图形
- **Clipper：** 片段建议、自动剪、手动剪
- **剪辑：** 全部单一用途工具
- **任务：** `wait_for_job` 会返回成品文件路径

六个内置提示词（`viralmint:create_viral_short`、`viralmint:repurpose_long_form` 等）给智能体现成可用的配方；它还可以通过资源读取你最近的视频、频道、细分领域和转写稿。

- **你的密钥，你的账单。** 需要 AI 的工具使用你在 **Settings → AI Provider** 配置的服务——和界面里完全一样。
- **令牌保护。** 每个请求都需要 /mcp 页面上的 Bearer 令牌（保存在 `<数据目录>/mcp_token`，可在该页面轮换）。即使在局域网模式下，页面也只向同一台电脑上的浏览器显示令牌。
- **文件路径类工具读取运行 ViralMint 那台机器上的文件。** 正因如此智能体才能说“给 ~/Desktop/clip.mp4 加字幕”——也因此这个令牌应当像 SSH 密钥一样小心保管。
- **不会替你发布任何内容。** 没有任何 MCP 工具会上传或发布。

**用 Claude Code 做动态图形。** 动画由智能体自己编写，ViralMint 负责检查、指出问题，并在你的电脑上渲染。作者就是你的智能体，所以不需要 AI 密钥。下面这段就是 Claude Code 通过 MCP 服务器做出来的：

<img src="docs/demo/motion-from-claude-code.webp" alt="Claude Code 通过 ViralMint 的 MCP 服务器制作的动态标题" width="640" />

先在 **Settings → Add-ons** 里安装一次引擎（约 350 MB）。

## 🔑 自带密钥 (BYOK)

AI 服务商和 YouTube 的密钥可以在应用的 **Settings** 里设置，也可以写在 `.env` 里；两处都有时，使用应用内的那一把。免费素材、TikHub 和 OpenAI 配音的密钥只能写在 `.env` 里；用安装包安装时，这个文件是用户主目录下的 `ViralMint/.env`。机器人令牌在应用里设置。保存在应用里的密钥和令牌会先经 **Fernet 加密**（AES-128-CBC + HMAC-SHA256）再存储。密钥直连服务提供方；ViralMint 中间没有任何后端服务器。

| 用于 | 提供方 | 在哪里设置 | 费用 |
|:----|:---------|:------|:-----|
| AI 对话、脚本撰写、分析 | **Anthropic** · **OpenAI** · **OpenRouter** · 任意 **OpenAI 兼容**服务器 | [console.anthropic.com](https://console.anthropic.com) · [platform.openai.com](https://platform.openai.com/api-keys) · [openrouter.ai/keys](https://openrouter.ai/keys) · 你的服务器地址 —— Settings → AI Provider | 按用量付费（本地服务器免费） |
| YouTube 发现 · 评论 · My Channels | YouTube Data API v3 | [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials) —— Settings → Service API Keys | 每天免费 10K 配额 |
| 素材视频 | **Pexels** 或 **Pixabay**——任选其一 | [pexels.com/api](https://www.pexels.com/api/) · [pixabay.com/api/docs](https://pixabay.com/api/docs/) —— `PEXELS_API_KEY` / `PIXABAY_API_KEY` | 免费 |
| 高级配音（可选） | OpenAI TTS | [platform.openai.com](https://platform.openai.com/api-keys) —— `OPENAI_API_KEY` | 按用量付费 |
| TikTok / 抖音发现 | **TikHub API**（推荐） | [tikhub.io](https://tikhub.io) —— `TIKHUB_API_KEY` | 有免费额度 |
| Telegram / Discord / Slack | Bot 令牌 | Settings → Messaging | 免费 |
| WhatsApp | 扫码配对 | Settings → Messaging | 免费 |

> ⚠️ **TikTok / 抖音会话 Cookie 发现** 也作为高级兜底方案在设置中提供，但它违反平台的服务条款，而且平台看到「在活动」的正是那把 Cookie 对应的账号。**除非你已明确接受这一风险，否则请使用 TikHub API 路径。** 详见 [LEGAL.md](LEGAL.md#tiktok)。

## 两个版本

本仓库是开源版。另外还有闭源的 [ViralMint 应用](https://viralmint.net)，提供网页版和桌面版。两者共用剪辑核心，区别如下：

|  | 本仓库 | ViralMint 应用 |
|---|---|---|
| **许可证** | AGPL-3.0 | 闭源 |
| **费用** | 只付给你自己的 AI 服务商（如果使用） | 按次计费，从预付余额中扣除 |
| **API 密钥** | 用你自己的 | 无需配置 |
| **竖屏取景** | 自己画裁切框，或用模糊边填充 | 桌面版还可以自动跟随说话的人 |
| **AI 短片、AI 视频片段、音乐视频、AI 音乐** | 无 | 有 |
| **声音克隆** | 无 | 有，在你的电脑上运行 |
| **从 Library 上传到 YouTube 或 TikTok** | 有 | 无，由你自己发布文件 |
| **WhatsApp 和 Discord 机器人** | 有 | 无，仅支持 Telegram 和 Slack |
| **安装包** | 未签名 | Mac 版已签名并公证 |
| **适合** | 想要源码、自己的密钥和完全掌控的人 | 不想做任何配置的人 |

详细说明（英文）：[两个版本的对比](docs/hosted-vs-self-hosted.md)。

应用页面：[AI 剪辑](https://viralmint.net/ai-clipper/) · [Video Studio](https://viralmint.net/video-studio/) · [音乐视频生成器](https://viralmint.net/ai-music-video-generator/) · [MCP 服务器](https://viralmint.net/mcp/)

## 🏗️ 架构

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

### 技术栈

| 层 | 技术栈 |
|:------|:------|
| **后端** | Python 3.11 / 3.12 · FastAPI · SQLAlchemy 2.0（异步）· SQLite · WebSockets |
| **前端** | React 18 · Vite · MUI 7 · Zustand · React Router 6 |
| **AI（BYOK）** | Anthropic Claude SDK · OpenAI SDK · OpenRouter（一把密钥用上 300+ 模型）· 任意 OpenAI 兼容服务器（Ollama、LM Studio、vLLM…） |
| **转写** | faster-whisper（本地、多语言、CPU int8） |
| **TTS** | Edge TTS（免费）· OpenAI TTS |
| **视频** | Pexels / Pixabay 素材 · FFmpeg · 静态图片 Ken Burns |
| **字幕** | FFmpeg + ASS（逐词高亮，也支持中文、日文、韩文、阿拉伯文和泰文） |
| **下载** | yt-dlp（1,000+ 站点） |
| **消息** | python-telegram-bot · discord.py · slack-sdk · neonize（WhatsApp） |
| **安全** | Fernet（AES-128-CBC + HMAC-SHA256）加密落盘凭据 |

<details>
<summary><b>项目结构</b></summary>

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

## 🤝 参与贡献

欢迎提交 Pull Request——修 bug、加新平台、加新消息通道、性能优化、文档，什么都行。请先读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解流程与代码风格，并在提第一个 issue 前查阅 [行为准则](CODE_OF_CONDUCT.md)。

- 📋 **最近变更：** [CHANGELOG.md](CHANGELOG.md)
- 🐛 **报告 bug：** [新建 issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=bug_report.yml)
- 💡 **提功能需求：** [新建 issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=feature_request.md)
- 🔐 **安全漏洞：** [SECURITY.md](SECURITY.md)——**请勿** 公开提 issue。

## 📜 许可证与负责任地使用

ViralMint 采用 **GNU Affero 通用公共许可证 v3.0（AGPL-3.0）** 授权（[LICENSE](LICENSE)）。

- ✅ 个人使用、商业使用、修改、再分发均免费
- ✅ 可以在它之上运营 SaaS
- ⚠️ 若你对外分发它（或将其作为公开的网络服务运行），必须以相同的 AGPL-3.0 条款公开修改后的源码

**ViralMint 是一个你在自己机器上运行的工具。** 维护者既不托管你的内容，也不代理你的 API 调用——每一步动作都是你在用自己的平台和密钥亲自完成。使用发现与下载功能前，请先读 [LEGAL.md](LEGAL.md)，弄清楚哪些是被认可的（YouTube Data API、Pexels、Pixabay）、哪些是自担风险的（TikTok/抖音会话 Cookie 发现），以及在各平台服务条款下你需要为哪些内容负责。

---

<div align="center">

## ⭐ 如果 ViralMint 对你有用，给它点个 Star

Star 是对这个项目帮助最大的一件事——它能吸引贡献者、解锁 awesome-list 收录资格，也向其他创作者宣告它值得一看。只需一次点击。

**[⭐ 给 openclaw-easy/ViralMint 点 Star](https://github.com/openclaw-easy/ViralMint)**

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
    <img alt="ViralMint Star 历史图表" src="https://api.star-history.com/svg?repos=openclaw-easy/viralmint&type=Date" width="600" />
  </picture>
</a>


<br/>

**用 FastAPI、React、Whisper、FFmpeg，以及大量异步 Python 打造。**

项目官网：**[viralmint.net](https://viralmint.net)** · 源码：**[github.com/openclaw-easy/ViralMint](https://github.com/openclaw-easy/ViralMint)** · 许可证：**[AGPL-3.0](LICENSE)**

</div>
