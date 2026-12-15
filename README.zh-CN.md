<div align="center">

<img src="frontend/public/icon-192.png" alt="ViralMint" width="80" height="80" />

# ViralMint

### 在你自己电脑上运行的开源 Opus Clip 替代品

ViralMint 把长视频剪成带字幕的竖屏短片。它是自由软件（AGPL-3.0）：没有水印，没有每月限额，不收集任何使用数据。AI 功能用你自己的密钥；不用 AI，也可以手动剪。

<img src="docs/demo/long-video-to-clip.webp" alt="前后对比：1962 年的演讲影片，以及 ViralMint 从中剪出的带字幕竖屏短片" width="860" />

<sub>这是 v1.4.0 的真实输出，不是效果图：先用「裁切画面」工具取景，再在 Clip Studio 里剪切并加字幕。影片：肯尼迪总统在莱斯大学的演讲，1962 年 9 月 12 日，NASA，公有领域。不代表任何形式的背书。</sub>

<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-mac.dmg"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Mac%EF%BC%88Apple%20%E8%8A%AF%E7%89%87%EF%BC%89%20282%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="下载 Mac（Apple 芯片） 282 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-mac-intel.dmg"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Mac%EF%BC%88Intel%EF%BC%89%20315%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="下载 Mac（Intel） 315 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-win.zip"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Windows%20312%20MB-d9744f?style=for-the-badge&logo=windows11&logoColor=white" alt="下载 Windows 312 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-linux.tar.gz"><img src="https://img.shields.io/badge/%E4%B8%8B%E8%BD%BD-Linux%20412%20MB-d9744f?style=for-the-badge&logo=linux&logoColor=white" alt="下载 Linux 412 MB" height="36"></a>

<!-- The badges auto-update from GitHub. Glama and AlternativeTo link this
     project's entries there; awesome-list reviewers look for the license, CI
     and release badges, so keep those. -->
[![Stars](https://img.shields.io/github/stars/openclaw-easy/ViralMint?style=flat-square&logo=github&color=yellow)](https://github.com/openclaw-easy/ViralMint)
[![Release](https://img.shields.io/github/v/release/openclaw-easy/ViralMint?style=flat-square&color=blue&label=latest)](https://github.com/openclaw-easy/ViralMint/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/openclaw-easy/ViralMint/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI)](https://github.com/openclaw-easy/ViralMint/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](LICENSE)
[![openclaw-easy/ViralMint MCP server](https://glama.ai/mcp/servers/openclaw-easy/ViralMint/badges/score.svg)](https://glama.ai/mcp/servers/openclaw-easy/ViralMint)
[![ViralMint on AlternativeTo](https://img.shields.io/badge/AlternativeTo-ViralMint-lightgrey?style=flat-square)](https://alternativeto.net/software/viralmint/about/)

[快速开始](#-快速开始) • [功能特性](#-功能特性) • [无需密钥的功能](#-无需-api-密钥即可使用的功能) • [在 Claude Code 里使用](#-在-claude-codecodex-或-cursor-里使用mcp) • [参与贡献](CONTRIBUTING.md)

[English](README.md) · **简体中文** · [日本語](README.ja.md)

</div>

**安装包没有签名**，第一次打开时系统会提示警告。Mac：先打开一次 ViralMint，再到「系统设置 → 隐私与安全性」点击**仍要打开**（[Apple 官方说明](https://support.apple.com/zh-cn/102445)）。Windows：点击**更多信息** → **仍要运行**。

**v1.4.0 的已知问题：** 从 YouTube 下载会失败，常见的提示是 “The page needs to be reloaded”。源码里已经修好，会随下一个版本发布。在那之前，请从源码安装，或者导入你已有的视频文件。

### 也可以让编程智能体替你从源码安装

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

Don't ask for API keys in this chat. I add them myself under Settings.
```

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
| **安装包** | 未签名 | Mac 版已签名并公证 |
| **适合** | 想要源码、自己的密钥和完全掌控的人 | 不想做任何配置的人 |

详细说明（英文）：[两个版本的对比](docs/hosted-vs-self-hosted.md)。

---

> **手动创作者要在十几个标签页和应用之间来回折腾的事，ViralMint 用一条本地工作流全部搞定。**
> 跨 YouTube、TikTok 和抖音发现热门视频，用本地 Whisper 转写并分析，把长视频切成可发布的短视频，用你选择的 AI 撰写原创脚本，在工作室里逐个场景搭建带字幕的视频、渲染前先听每一句——最后交给你一条成品 MP4，附带 AI 起草的标题、描述和标签，随时可以发布。可以在浏览器里驱动它，也可以在 Telegram、WhatsApp、Discord 或 Slack 上跟它聊。

## ✨ 为什么选择 ViralMint

|   |   |
|---|---|
| 🔒 **本地优先** | SQLite、本地 Whisper、本地 FFmpeg。视频、转写和项目都保存在你的电脑上。使用 AI 功能时，所需的文字会直接发给你选择的服务商，不会发往别处。 |
| 🔑 **BYOK，无中间商** | 使用你自己的 Anthropic / OpenAI / OpenRouter / YouTube / Pexels 密钥（也可以接入任何兼容 OpenAI 接口的服务器，如 Ollama、LM Studio、vLLM），落盘时以 Fernet（AES-128-CBC + HMAC-SHA256）加密，直接发往服务提供方——中间没有任何 ViralMint 服务器。 |
| 🤖 **是智能体架构，不是套壳聊天** | 各司其职的智能体——Planner、Scout、Download、Analyzer 和 Generator——由一个真正会去执行工作的流式 AI 对话统一编排。 |
| ✂️ **剪、搭建或设计** | 通往成片的三条路：在真正的时间轴上从长视频剪出短视频；把脚本逐个场景做成带字幕的视频；或者完全不用素材，直接创作动态图形。 |
| 🧩 **让你的 AI 智能体来驱动** | 内置 **MCP 服务器**向 Claude Code、Claude Desktop、Codex、Cursor、Windsurf 和 Gemini CLI 暴露 69 个工具——发现、下载、剪辑、生成、各类剪辑工具、任务控制。在 **/mcp** 页面复制一段配置即可。 |
| 📱 **用手机随时随地掌控** | 通过 Telegram、WhatsApp、Discord 或 Slack 与规划智能体（Planner）双向对话——任务提醒也发到同一个会话里。 |
| 🆓 **开箱即免费** | 本地 Whisper、Edge TTS（400+ 语音）、免版税音乐、Pexels 或 Pixabay 素材，以及 22 个内置工具（大多只靠 FFmpeg + Whisper）——最重的活儿花费 $0。只为你主动选择接入的 AI 付费。 |

<sub>经过实战检验：一套 **4,000 个测试的 pytest 测试集** 在每次提交时运行，另有一套浏览器测试装置端到端驱动真实应用。AGPL-3.0——尽管 fork、修改，并在其之上创业。</sub>

---

## 🎯 功能特性

<table>
<tr>
<td width="50%" valign="top">

### 🔍 Scout（发现）
跨 **YouTube、TikTok 和抖音**（外加任意 yt-dlp 支持的站点，通过动态搜索）的多平台趋势发现，配合 AI 爆款评分、Google Trends 需求信号、播放增速分析，以及异常值检测（相对频道基线的 3×–20×）。

</td>
<td width="50%" valign="top">

### 🧠 Analyze（分析）
本地 Whisper 转写，长视频也处理得干净利落；外加 AI 洞察提取——钩子、结构、语气、留存风险、建议标题，以及一条可直接运行的复刻提示词——分段级评分，并附上具体的改进建议。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🎬 Smart Video 工作室
写下或粘贴脚本（也可以让你的 AI 根据主题起草），它会变成最多 40 个场景的项目。每个场景都有可试听的配音和可预览的素材片段（Pexels 或 Pixabay，竖屏视频优先竖屏素材），也可以换成你自己的片段。改写一句，只重新配音那一个场景；拆分、合并、调整顺序、换片段，挑选风格、音乐和字幕样式，然后按你预览的样子渲染。逐字字幕支持 CJK / 阿拉伯语 / 泰语。

</td>
<td width="50%" valign="top">

### ✂️ Clip Studio（切片工作室）
一条长视频 → 众多可发布的短视频，在**真正的时间轴**上剪。在源视频自己的胶片条上拖拽，拖动手柄时实时看到这一刀的首帧和末帧，切点自动吸附到句子边界，绝不会从半个词开始。可以直接输入精确时间码、粘贴节目笔记里的时间，也可以**让 AI 提议**——它给出的片段会变成可以再调整、可以删除的色块，落地之前什么都不会渲染，并按钩子、流畅度、价值、趋势契合度和传播力打分。赶时间就用 **Auto-cut（一键切）**：一次按下全部搞定，而且会先告诉你这意味着多少条片段。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🎞️ Motion Graphics（动态图形）
第三种产出形态，画面里完全没有实拍素材：动态排版、数据卡片、下三分之一字幕条、产品展示。描述你想要的效果，AI 会写出真正的合成工程；再在内嵌的动画工作室里用时间轴、图层和检查器打磨，最后**完全在你自己的机器上渲染**。按需安装——安装包里并不包含它。

</td>
<td width="50%" valign="top">

### 🗂️ Library（素材库）
把你拥有的一切收进一个可筛选的视图——渲染成品、下载、每一个工具的产出、你的音乐目录。两个问题对应两个控件：标签页说明文件**是什么**（视频 / 图片 / 音频 / 文件），标记说明它**从哪来**（生成 / 编辑 / 来源），于是一个下载来的 mp3 不必二选一。切到**按来源**分组，就能看到一条下载和你用它做出的所有东西并排；在任意页面打开 **Activity（活动）** 即可查看正在进行的任务。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 💬 Chat（对话）
流式 WebSocket 对话，统一编排每一个智能体。说一句 *「去发现做菜的视频」* 或 *「下载这个链接」*，它就直接跑起来。可点按的快捷回复标签、绝不锁住输入框的追问，以及刷新后依然保留的富结果卡片。 对话会读取你的实时流水线——*已下载但未切片*、*已生成但未发布*、*已发现但未下载*——并主动建议价值最高的那一步，而不是干等你开口。

</td>
<td width="50%" valign="top">

### 📲 Messaging（消息）
通过 **Telegram、WhatsApp、Discord、Slack** 从手机双向对话——在 设置 → Messaging 里用一次性配对码连接，机器人只回应你。随时随地指挥规划智能体，并在任务完成时收到提醒——同一个智能体，不同的通道。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### ⬇️ 通用下载器
底层由 yt-dlp 驱动——支持 YouTube、TikTok、Bilibili、Instagram、Twitter/X、SoundCloud、Vimeo，以及 **1,800+ 其他站点**。无水印、无广告、不限量。（v1.4.0 之后的版本发布前，下载 YouTube 需要从源码运行。）

</td>
<td width="50%" valign="top">

### 🧰 22 个内置工具
单一用途的小工具——字幕、重构图、裁切画面、压缩、GIF、变速、修剪、字幕文件、水印、合并、自动缩放、音乐可视化、配音、去除静音、视频下载，外加 AI 助手（翻译、元数据、钩子分析、自动章节）。**大多数 100% 本地运行于 FFmpeg + Whisper——无需 API 密钥。** 每个都带内嵌的结果预览。

</td>
</tr>
</table>

---

## 🆓 无需 API 密钥即可使用的功能

最烧钱的部分都是免费且本地的。你只为主动选择接入的 AI 付费。

| 功能 | 由谁驱动 | 费用 |
|:--------|:-----------|:-----|
| 从 1,800+ 站点下载视频 | yt-dlp | $0 |
| 音频转写 | 本地 faster-whisper | $0 |
| 配音（400+ 语音，70+ 语言） | Edge TTS | $0 |
| 逐字动态字幕 | FFmpeg + ASS 字幕 | $0 |
| 背景音乐库 | 本地免版税曲库 | $0 |
| 音效自动铺放 | FFmpeg 合成 | $0 |
| 工具：重构图、裁切画面、压缩、GIF、变速、修剪、水印、合并、自动缩放、音乐可视化、字幕文件…… | FFmpeg + Whisper | $0 |
| 动态图形渲染 | 本地 HyperFrames 引擎 | $0 |

YouTube / TikTok / Pexels 仍需免费的 API 密钥——链接见 [BYOK 章节](#-自带密钥-byok)。

---

## 🚀 快速开始

### 前置依赖

| 工具 | macOS | Linux | Windows |
|:-----|:-----|:------|:--------|
| **Python 3.11 或 3.12** | `brew install python@3.12` | `apt install python3.12 python3.12-venv` | 从 [python.org](https://www.python.org/downloads/windows/) 安装 3.12 |
| **Node.js 18+** | `brew install node` | `apt install nodejs npm` | [nodejs.org](https://nodejs.org/) |
| **FFmpeg** | `brew install ffmpeg` | `apt install ffmpeg` | [ffmpeg.org](https://ffmpeg.org/download.html) |

### 安装与运行

```bash
git clone https://github.com/openclaw-easy/ViralMint.git
cd ViralMint

python3.12 -m venv venv && source venv/bin/activate   # Windows: py -3.12 -m venv venv, then venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                                  # optional — keys can also be set in the UI
python run.py
```

首次运行会安装前端依赖、构建 SPA、启动 API，并在浏览器中打开 **<http://localhost:16888>**。

> 📦 **想用安装包？** 下载按钮在本页顶部，所有版本都在 [Releases 页面](https://github.com/openclaw-easy/ViralMint/releases)。

> 💡 **还没有 API 密钥？** 启动后打开「设置 → AI 提供方」，粘贴一个 Anthropic、OpenAI 或 OpenRouter 密钥即可。OpenRouter 是通往 300+ 模型的单一网关——一把密钥就能用上 Claude、GPT、Gemini、Llama 和 Mistral。想用自己的服务器？选择 **OpenAI-compatible**，填入它的 Base URL（例如 Ollama 的 `http://localhost:11434/v1`）和模型名即可，本地服务器无需密钥。Edge TTS、Whisper、FFmpeg 和 yt-dlp 完全不需要密钥（Edge TTS 和 yt-dlp 需要联网；Whisper 会下载一次模型）。

### 从源码构建桌面应用（可选）

比起终端命令，更想要一个可点击的应用？一套自包含的 PyInstaller 流水线能从这份源码构建出 macOS 的 `.dmg`、Linux 的 `.tar.gz` 或 Windows 的 `.zip`——你的浏览器依然是界面。

```bash
PYTHON_BIN=./venv/bin/python VIRALMINT_VERSION=0.1.0-dev \
  bash desktop/scripts/build-app.sh
```

产物会输出到 `desktop/release/`。首次构建约需 10–15 分钟（PyInstaller 打包是耗时大头）。跳过标志、签名/公证的环境变量以及冒烟测试步骤都写在 **[`desktop/README.md`](desktop/README.md)** 里。

---

## 🧩 在 Claude Code、Codex 或 Cursor 里使用（MCP）

ViralMint 在 `http://127.0.0.1:16888/mcp/` 提供 [Model Context Protocol](https://modelcontextprotocol.io) 服务，AI 智能体可以用自然语言驱动整条流水线——*“在家用咖啡领域找一个爆款，分析它，再给我做一条原创的 45 秒 Short”*。

1. 启动 ViralMint，在侧边栏打开 **MCP**。
2. 选择你的客户端（Claude Code、Claude Desktop、Codex、Cursor、Windsurf、Gemini CLI），粘贴它显示的配置片段。Claude Code 只需一行 `claude mcp add`。
3. 点击 **Test connection**——它会执行和你的客户端完全相同的握手。

**69 个工具**覆盖选题研究（发现、爆款、新闻、搜索需求、关键词评分）、获取（下载、导入、频道）、创作（Smart Video、脚本、批量、动态图形）、Clip Studio 选段（建议 / 自动剪 / 手动剪）、全部单一用途剪辑工具，以及任务控制（`wait_for_job` 会返回成品文件路径）。六个内置提示词（`viralmint:create_viral_short`、`viralmint:repurpose_long_form` 等）给智能体现成的配方，资源则暴露你最近的视频、频道、细分领域和转写稿。

- **你的密钥，你的账单。** 需要 AI 的工具使用你在「设置 → AI 提供方」配置的服务——和界面里完全一样。
- **令牌保护。** 每个请求都需要 /mcp 页面上的 Bearer 令牌（保存在 `<数据目录>/mcp_token`，可在该页面轮换）。即使在局域网模式下，页面也只向同一台电脑上的浏览器显示令牌。
- **文件路径类工具读取运行 ViralMint 那台机器上的文件。** 正因如此智能体才能说 *“给 ~/Desktop/clip.mp4 加字幕”*——也因此这个令牌应当像 SSH 密钥一样小心保管。
- **不会替你发布任何内容。** 没有任何 MCP 工具会上传或发布；成片由你自己发布。

**用 Claude Code 做动态图形。** 动画由智能体自己编写，ViralMint 负责检查、指出问题，并在你的电脑上渲染。作者就是你的智能体，所以不需要 AI 密钥。下面这段就是 Claude Code 通过 MCP 服务器做出来的：

<img src="docs/demo/motion-from-claude-code.webp" alt="Claude Code 通过 ViralMint 的 MCP 服务器制作的动态标题" width="640" />

先在「设置 → Motion Graphics」里安装一次引擎（约 350 MB）。在 v1.4.0 里，智能体开始之前还需要先打开一次 Motion Graphics 页面；从源码运行则不需要。

---

## 🔑 自带密钥 (BYOK)

每把密钥都可以在 `.env` *或* 应用内「设置」中按用户设置——谁被设置了就以谁优先。按用户设置的密钥在存储前会经 **Fernet 加密**（AES-128-CBC + HMAC-SHA256）。密钥直连服务提供方；ViralMint 中间没有任何后端服务器。

| 用于 | 提供方 | 在哪里设置 | 费用 |
|:----|:---------|:------|:-----|
| AI 对话、脚本撰写、分析 | **Anthropic** · **OpenAI** · **OpenRouter** · 任意 **OpenAI 兼容**服务器 | [console.anthropic.com](https://console.anthropic.com) · [platform.openai.com](https://platform.openai.com/api-keys) · [openrouter.ai/keys](https://openrouter.ai/keys) · 你的服务器地址 —— 设置 → AI 提供方 | 按用量付费（本地服务器免费） |
| YouTube 发现 · 评论 · My Channels | YouTube Data API v3 | [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials) —— 设置 → 服务 API 密钥 | 每天免费 10K 配额 |
| 素材视频 | **Pexels** 或 **Pixabay**——任选其一 | [pexels.com/api](https://www.pexels.com/api/) · [pixabay.com/api/docs](https://pixabay.com/api/docs/) | 免费 |
| 高级配音（可选） | OpenAI TTS | [platform.openai.com](https://platform.openai.com/api-keys) | 按用量付费 |
| TikTok / 抖音发现 | **TikHub API**（推荐） | [tikhub.io](https://tikhub.io) | 有免费额度 |
| Telegram / Discord / Slack | Bot 令牌 | 设置 → Messaging | 免费 |
| WhatsApp | 扫码配对 | 设置 → Messaging | 免费 |

> ⚠️ **TikTok / 抖音会话 Cookie 发现** 也作为高级兜底方案在设置中提供，但它违反平台的服务条款，而且平台看到「在活动」的正是那把 Cookie 对应的账号。**除非你已明确接受这一风险，否则请使用 TikHub API 路径。** 详见 [LEGAL.md](LEGAL.md#tiktok)。

---

## 🏗️ 架构

```
                     ┌────────────────────────────────────────────────┐
                     │            React 18 + MUI 7 SPA                │
                     │       (served by FastAPI in production)        │
                     │  Chat · Scout · Channels · Library             │
                     │  Stock Video · Clip Studio · Motion Graphics   │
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

### 技术栈

| 层 | 技术栈 |
|:------|:------|
| **后端** | Python 3.11 / 3.12 · FastAPI · SQLAlchemy 2.0（异步）· SQLite · WebSockets |
| **前端** | React 18 · Vite · MUI 7 · Zustand · React Router 6 |
| **AI（BYOK）** | Anthropic Claude SDK · OpenAI SDK · OpenRouter（一把密钥用上 300+ 模型）· 任意 OpenAI 兼容服务器（Ollama、LM Studio、vLLM…） |
| **转写** | faster-whisper（本地、多语言、CPU int8） |
| **TTS** | Edge TTS（免费）· OpenAI TTS |
| **视频** | Pexels / Pixabay 素材 · FFmpeg · 静态图片 Ken Burns |
| **字幕** | FFmpeg + ASS（逐字高亮动画） |
| **下载** | yt-dlp（1,800+ 站点） |
| **消息** | python-telegram-bot · discord.py · slack-sdk · neonize（WhatsApp） |
| **安全** | Fernet（AES-128-CBC + HMAC-SHA256）加密落盘凭据 |

---

## 📸 界面截图

<table>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/clipper-bench.webp"><img src="docs/screenshots/clipper-bench.webp" alt="Clip Studio——剪辑台" /></a>
  <sub><b>Clip Studio——剪辑台</b><br/>在源视频自己的帧上拖拽。语音轨、句子吸附、首末帧预览、可直接输入的时间码。按下 Cut 之前什么都不会渲染。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/auto-cut.webp"><img src="docs/screenshots/auto-cut.webp" alt="Auto-cut——快车道" /></a>
  <sub><b>Auto-cut——快车道</b><br/>信任 AI，跳过复核。按下按钮之前，它会先说明对*这条*视频而言这意味着多少片段。</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/library.webp"><img src="docs/screenshots/library.webp" alt="Library——你拥有的一切" /></a>
  <sub><b>Library——你拥有的一切</b><br/>渲染成品、下载、每个工具的产出和音乐目录，统一在一个视图里。标签页说明文件是什么，标记说明它从哪来。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/motion-graphics.webp"><img src="docs/screenshots/motion-graphics.webp" alt="Motion Graphics——设计出来的视频，本地渲染" /></a>
  <sub><b>Motion Graphics——设计出来的视频，本地渲染</b><br/>动态排版、数据卡片、下三分之一字幕条。AI 写出合成工程，你在时间轴上打磨，最后在自己的机器上渲染。</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/smart-video.webp"><img src="docs/screenshots/smart-video.webp" alt="Smart Video 工作室" /></a>
  <sub><b>Smart Video 工作室</b><br/>每一两句话成为一个场景，渲染前就能观看、试听、修改——最多 40 个。可混入你自己的片段并挑选风格。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/tools.webp"><img src="docs/screenshots/tools.webp" alt="Tools——22 个工具" /></a>
  <sub><b>Tools——22 个工具</b><br/>重构图、裁切画面、压缩、水印、GIF、变速、修剪、字幕文件、配音、钩子分析——大多数本地运行，无需 API 密钥。</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/chat.webp"><img src="docs/screenshots/chat.webp" alt="Chat——真正干活的智能体" /></a>
  <sub><b>Chat——真正干活的智能体</b><br/>粘贴一个链接、说出一个赛道，或者直接要一条视频。它会调度对应的 agent，并在同一个会话里回报结果。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/messaging.webp"><img src="docs/screenshots/messaging.webp" alt="Messaging——用手机指挥它" /></a>
  <sub><b>Messaging——用手机指挥它</b><br/>在设置里接入 Telegram、WhatsApp、Discord 或 Slack，用同一个智能体干活，并在任务完成时收到提醒。</sub>
</td>
</tr>
</table>

---

## 📁 项目结构

```
ViralMint/
├── run.py                          # 🚀 Single entry point
├── launcher.py                     # System-tray launcher (the desktop app's entry point)
│
├── backend/
│   ├── agents/                     # Planner, Scout, Download, Analyzer, Generator
│   ├── api/                        # REST + WebSocket endpoints
│   ├── core/                       # AI client, BYOK key resolver, crypto, WebSocket manager
│   ├── messaging/                  # Telegram / WhatsApp / Discord / Slack channels
│   ├── models/                     # SQLAlchemy models
│   └── services/                   # TTS, video gen, captions, music, yt-dlp, Whisper, …
│
├── frontend/
│   └── src/
│       ├── pages/                  # Chat · Scout · Channels · Library · Smart Video · Clip Studio · …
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

## 🤝 参与贡献

欢迎提交 Pull Request——修 bug、加新平台、加新消息通道、性能优化、文档，什么都行。请先读 [CONTRIBUTING.md](CONTRIBUTING.md) 了解流程与代码风格，并在提第一个 issue 前查阅 [行为准则](CODE_OF_CONDUCT.md)。

- 📋 **最近变更：** [CHANGELOG.md](CHANGELOG.md)
- 🐛 **报告 bug：** [新建 issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=bug_report.md)
- 💡 **提功能需求：** [新建 issue](https://github.com/openclaw-easy/ViralMint/issues/new?template=feature_request.md)
- 🔐 **安全漏洞：** [SECURITY.md](SECURITY.md)——**请勿** 公开提 issue。

## 📜 许可证与负责任地使用

ViralMint 采用 **GNU Affero 通用公共许可证 v3.0（AGPL-3.0）** 授权（[LICENSE](LICENSE)）。

- ✅ 个人使用、商业使用、修改、再分发均免费
- ✅ 可以在它之上运营 SaaS
- ⚠️ 若你对外分发它（或将其作为公开的网络服务运行），必须以相同的 AGPL-3.0 条款公开修改后的源码

**ViralMint 是一个你在自己机器上运行的工具。** 维护者既不托管你的内容，也不代理你的 API 调用——每一步动作都是你在用自己的平台和密钥亲自完成。使用发现与下载功能前，请先读 [LEGAL.md](LEGAL.md)，弄清楚哪些是被认可的（YouTube Data API、Pexels）、哪些是自担风险的（TikTok/抖音会话 Cookie 发现），以及在各平台服务条款下你需要为哪些内容负责。

---

### 🙋 不想自托管？

另一个版本是 **[ViralMint 应用](https://viralmint.net)**（网页版和桌面版，同一个账号，按次计费，无需 API 密钥）。它是闭源的，另外提供 AI 短片、AI 视频片段、用你自己的歌制作音乐视频、AI 音乐、在本机运行的声音克隆，以及托管的 MCP 服务器。完整对比（英文）：**[docs/hosted-vs-self-hosted.md](docs/hosted-vs-self-hosted.md)**。常用页面：[AI 剪辑](https://viralmint.net/ai-clipper/)、[Video Studio](https://viralmint.net/video-studio/)、[音乐视频生成器](https://viralmint.net/ai-music-video-generator/)、[MCP 服务器](https://viralmint.net/mcp/)。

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
</content>
</invoke>
