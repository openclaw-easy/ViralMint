<div align="center">

<img src="frontend/public/icon-192.png" alt="ViralMint" width="80" height="80" />

# ViralMint

### 自分のパソコンで動く、オープンソースの Opus Clip 代替ツール

**Opus Clip は月 15〜29 ドル。ViralMint は 0 ドルです。透かしなし、月ごとの制限なし、動画は自分のパソコンに残ります。**

<img src="docs/demo/long-video-to-clip.webp" alt="ビフォーアフター：1962年の演説フィルムと、ViralMint が切り出した字幕付き縦型クリップ" width="900" />

<sub>合成イメージではなく v1.4.0 の実際の出力です。Crop ツールで構図を決め、Clipper で切り出して字幕を付けました。フィルム：ライス大学でのケネディ大統領、1962年9月12日、NASA、パブリックドメイン。推奨や提携を示すものではありません。</sub>

<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-mac.dmg"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Mac%EF%BC%88Apple%20%E3%82%B7%E3%83%AA%E3%82%B3%E3%83%B3%EF%BC%89%20261%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="ダウンロード Mac（Apple シリコン） 261 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-mac-intel.dmg"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Mac%EF%BC%88Intel%EF%BC%89%20288%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="ダウンロード Mac（Intel） 288 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-win.zip"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Windows%20312%20MB-d9744f?style=for-the-badge&logo=windows11&logoColor=white" alt="ダウンロード Windows 312 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.5.0/ViralMint-1.5.0-linux.tar.gz"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Linux%20396%20MB-d9744f?style=for-the-badge&logo=linux&logoColor=white" alt="ダウンロード Linux 396 MB" height="36"></a>

|  | ViralMint（このリポジトリ） | Opus Clip 無料プラン | Opus Clip Starter | Opus Clip Pro |
|:--|:--|:--|:--|:--|
| **価格** | **$0** | $0 | 月 $15 | 月 $29 |
| **透かし** | なし | あり | なし | なし |
| **クリップを書き出せる期間** | 無期限（自分のディスクにあります） | 3日間 | 30日間 | 無期限 |
| **動画の置き場所** | 自分のパソコン | 相手のクラウドで処理 | 相手のクラウドで処理 | 相手のクラウドで処理 |
| **見どころを選ぶ AI** | 自分のキー、またはローカルモデル | 料金に含む | 料金に含む | 料金に含む |
| **ソースコード** | 公開（AGPL-3.0） | 非公開 | 非公開 | 非公開 |

<sub>Opus Clip の料金と制限は [opus.pro/pricing](https://www.opus.pro/pricing) より（2026年12月24日に確認）。Opus Clip のほうが優れている点：設定が要らず、AI が料金に含まれ、話している人に自動で構図を合わせます。ViralMint では切り抜き枠を自分で描くか、ぼかした余白を使います。</sub>

**クリップ作成だけではありません。オールインワンの動画制作ツールです。** トレンド動画を見つける、1,000以上のサイトからダウンロードする、長い動画を字幕付きショートに切り出す、台本を完成動画に仕上げる、モーショングラフィックスを作る、22の内蔵ツールで編集する。そのすべてを、アプリの画面からも、チャットからも、Claude Code・Codex・Cursor からも操作できます。

ViralMint はフリーソフトウェア（AGPL-3.0）で、透かしなし、月ごとの制限なし、利用データの収集なし。AI 機能には自分のキーを使います。ダウンロード、文字起こし、手動での切り出し、ほとんどのツールにはキーが要りません。

<!-- The badges auto-update from GitHub. Glama and AlternativeTo link this
     project's entries there; awesome-list reviewers look for the license, CI
     and release badges, so keep those. -->
[![Stars](https://img.shields.io/github/stars/openclaw-easy/ViralMint?style=flat-square&logo=github&color=yellow)](https://github.com/openclaw-easy/ViralMint)
[![Release](https://img.shields.io/github/v/release/openclaw-easy/ViralMint?style=flat-square&color=blue&label=latest)](https://github.com/openclaw-easy/ViralMint/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/openclaw-easy/ViralMint/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI)](https://github.com/openclaw-easy/ViralMint/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](LICENSE)
[![openclaw-easy/ViralMint MCP server](https://glama.ai/mcp/servers/openclaw-easy/ViralMint/badges/score.svg)](https://glama.ai/mcp/servers/openclaw-easy/ViralMint)
[![ViralMint on AlternativeTo](https://img.shields.io/badge/AlternativeTo-ViralMint-lightgrey?style=flat-square)](https://alternativeto.net/software/viralmint/about/)

[機能](#-機能) • [キーなしで動くもの](#-api-キーなしで動くもの) • [クイックスタート](#-クイックスタート) • [Claude Code から使う](#-claude-codecodexcursor-から使うmcp) • [2つのエディション](#2つのエディション) • [コントリビュート](CONTRIBUTING.md)

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

</div>

**インストーラーは署名されていません。** そのため初回起動時に警告が出ます。Mac では ViralMint を一度開いてから、「システム設定 → プライバシーとセキュリティ」で**このまま開く**をクリックします（[Apple の手順](https://support.apple.com/ja-jp/102445)）。Windows では**詳細情報** → **実行**をクリックします。

## 🎯 機能

<img src="docs/demo/all-in-one.webp" alt="ViralMint の4つの機能：Clipper、Video Studio、Motion Graphics、Library" width="900" />

<table>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/clipper-bench.webp"><img src="docs/screenshots/clipper-bench.webp" alt="Clipper：タイムライン上の長い動画と、印を付けたクリップ" /></a>

### ✂️ Clipper
1本の長い動画を、本物のタイムラインでたくさんのショートに切り分けます。動画のコマの上をドラッグし、各クリップの最初と最後のコマを確認し、文の区切りに合わせるので、言葉の途中から始まりません。手動で印を付けても、タイムコードを貼り付けても、AI に見どころを探させても構いません。AI の選択はレンダリング前に変更できます。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/auto-cut.webp"><img src="docs/screenshots/auto-cut.webp" alt="Auto-cut の画面。何本できるかを先に表示" /></a>

### ⚡ Auto-cut
確認を省く方法です。AI が場面を選び、フック、流れ、価値、トレンドとの相性で採点し、ワンクリックで切り出します。始める前に、何本くらいできるかを表示します。字幕、無音カット、縦型 9:16 も同じ画面で切り替えられます。クリップは元の動画の形のままです。縦型をオンにすると、横長の映像がぼかし背景付きの 9:16 になります。

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/video-studio.webp"><img src="docs/screenshots/video-studio.webp" alt="Video Studio：4シーンのプロジェクト。プレビュー、音声、タイムライン付き" /></a>

### 🎬 Video Studio
台本は、自分で書いても、貼り付けても、テーマから AI に下書きさせてもかまいません。最大40シーンのプロジェクトになり、各シーンの音声を聴き、映像を確認できます。映像はストック素材でも自分のクリップでも使えます。1行を直すと、そのシーンだけ音声を作り直します。あとはプレビューしたとおりに、単語ごとの字幕と音楽付きでレンダリングします。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/motion-graphics.webp"><img src="docs/screenshots/motion-graphics.webp" alt="Motion Graphics：スタジオで開いたアニメーションのタイトルカード" /></a>

### 🎞️ Motion Graphics
アニメーションのタイトル、統計カード、ローワーサード、製品紹介を、映像素材なしで作れます。作りたいものを説明すると AI がアニメーションを書きます。レイヤーとインスペクター付きのタイムラインで調整し、自分のパソコンでレンダリングします。エンジンは必要なときに追加します。

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/tools.webp"><img src="docs/screenshots/tools.webp" alt="Tools ページ" /></a>

### 🧰 22の内蔵ツール
字幕、縦型化、クロップ、圧縮、GIF、速度変更、トリム、結合、透かし、字幕ファイル、ナレーション、無音カット、音声補正、自動ズーム、音楽ビジュアライザー。さらに AI ヘルパーとして、翻訳と吹き替え、メタデータ、フック分析、自動チャプターがあります。ほとんどは API キーなしで、自分のパソコン上で動きます。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/library.webp"><img src="docs/screenshots/library.webp" alt="動画、クリップ、音声、字幕が並ぶ Library" /></a>

### 🗂️ Library
ダウンロードしたもの、取り込んだもの、作ったものを一か所にまとめます。タブはファイルの種類、チップは入手元を示します。**By source** では、動画とそこから作ったものを並べて見られます。

</td>
</tr>
<tr>
<td width="50%" valign="top">

<a href="docs/screenshots/chat.webp"><img src="docs/screenshots/chat.webp" alt="チャットページ" /></a>

### 💬 Chat
「料理の動画を探して」と書くか、リンクを貼り付けると、チャットが作業を実行し、同じスレッドで結果を知らせます。何をダウンロードし、切り出し、作ったかを把握していて、次の一手を提案します。AI キーまたはローカルモデルが必要です。

</td>
<td width="50%" valign="top">

<a href="docs/screenshots/messaging.webp"><img src="docs/screenshots/messaging.webp" alt="Messaging の設定：Telegram、WhatsApp、Discord、Slack" /></a>

### 📲 Messaging
同じチャットをスマホの **Telegram、WhatsApp、Discord、Slack** から使えます。1回限りのペアリングコードにより、ボットはあなたにだけ返事をし、作業が終わると知らせます。

</td>
</tr>
</table>

**🔍 Scout。** **YouTube、TikTok、Douyin** のトレンド動画を見つけます。AI によるバイラルスコア、Google トレンドの需要、再生の伸び、そしてチャンネルの普段の3〜20倍再生された動画がわかります。

**⬇️ ダウンローダー。** YouTube、TikTok、Bilibili、Instagram、X、SoundCloud、Vimeo、ほか **1,000以上のサイト**に yt-dlp で対応します。画質、形式、字幕、カバー画像を選べます。失敗したときは理由を表示し、キャンセルすれば本当に止まります。

**🧠 Analyze。** Whisper が自分のパソコン上で文字起こしします。そのあと AI がフック、構成、トーン、弱い部分を場面ごとに説明し、タイトルを提案します。

## ✨ ViralMint を選ぶ理由

|   |   |
|---|---|
| 🔒 **ローカル優先** | 動画、文字起こし、プロジェクトは自分のパソコンに残ります。切り出し、字幕、文字起こし、レンダリングも手元で行います。AI 機能は、必要な内容だけを選んだプロバイダーへ直接送ります。無料の音声は、読み上げる文を Microsoft の Edge サービスへ送ります。 |
| 🔑 **自分のキーで、仲介なし** | Anthropic、OpenAI、OpenRouter、または Ollama・LM Studio・vLLM など OpenAI 互換のサーバーを使えます。キーは暗号化してディスクに保存され、間に ViralMint のサーバーはありません。 |
| 🧩 **AI エージェントのために** | 内蔵の MCP サーバーが、Claude Code、Codex、Cursor などに69個のツールを提供します。発掘、ダウンロード、切り出し、制作、編集、そして完了待ちまで任せられます。 |
| 🧪 **テスト済みで、オープン** | 変更のたびに5,000以上の自動テストが走ります。フォークも改変も、これを使った事業も自由です（AGPL-3.0）。 |

## 🆓 API キーなしで動くもの

| 機能 | 使っているもの | 費用 |
|:-----|:-----|:-----|
| 1,000以上のサイトから動画をダウンロード | yt-dlp | $0 |
| 文字起こし | Whisper（自分のパソコン上。モデルは初回に一度だけダウンロード） | $0 |
| ナレーション（300以上の音声、70以上の言語） | Edge TTS（インターネット経由） | $0 |
| 手動でのクリップ切り出し | FFmpeg | $0 |
| 単語ごとのアニメーション字幕 | FFmpeg | $0 |
| BGM と効果音 | 自分の音楽フォルダ、内蔵の効果音 | $0 |
| 縦型化、クロップ、圧縮、GIF、速度変更、トリム、透かし、結合、自動ズーム、音楽ビジュアライザー、字幕ファイルなど | FFmpeg と Whisper | $0 |
| コーディングエージェントが書くモーショングラフィックス | HyperFrames（自分のパソコン上） | $0 |

YouTube の発掘とストック素材には無料のキーが、TikTok と Douyin の発掘には TikHub のキーが必要です。リンクは[自分のキーを使う](#-自分のキーを使う-byok)にあります。

## 🚀 クイックスタート

**いちばん簡単な方法：** このページ上部のダウンロードボタンを使います。すべてのバージョンは [Releases ページ](https://github.com/openclaw-easy/ViralMint/releases)にあります。

### コーディングエージェントにソースからインストールさせる

Claude Code や Codex など、コマンドを実行できるエージェントに次の文を貼り付けます：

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

### 自分でソースからインストールする

| ツール | macOS | Linux | Windows |
|:-----|:-----|:------|:--------|
| **Python 3.11 または 3.12** | `brew install python@3.12` | `apt install python3.12 python3.12-venv` | [python.org](https://www.python.org/downloads/windows/) から 3.12 |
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

初回起動時に、フロントエンドのパッケージをインストールし、画面をビルドし、アプリを起動して、ブラウザで **http://localhost:16888** を開きます。

**AI 機能を使うには、** **Settings → AI Provider** を開き、Anthropic、OpenAI、OpenRouter のいずれかのキーを貼り付けます。OpenRouter なら1つのキーで300以上のモデルを使えます。自前のサーバーを使う場合は **OpenAI-compatible** を選び、アドレス（Ollama なら `http://localhost:11434/v1`）とモデル名を入力します。ローカルサーバーにキーは不要です。

### ソースからデスクトップアプリをビルド（任意）

ターミナルコマンドよりクリックできるアプリが欲しい場合、自己完結型の PyInstaller パイプラインがこのソースから macOS `.dmg`・Linux `.tar.gz`・Windows `.zip` をビルドします — UI は引き続きブラウザです。

```bash
PYTHON_BIN=./venv/bin/python VIRALMINT_VERSION=0.1.0-dev \
  bash desktop/scripts/build-app.sh
```

出力は `desktop/release/` に置かれます。初回ビルドは約10〜15分（PyInstaller のバンドルが最も時間のかかる部分です）。スキップ用フラグ、署名・公証の環境変数、スモークテストの手順は **[`desktop/README.md`](desktop/README.md)** にあります。

## 🧩 Claude Code・Codex・Cursor から使う（MCP）

ViralMint は `http://127.0.0.1:16888/mcp/` で [Model Context Protocol](https://modelcontextprotocol.io) を提供しているので、AI エージェントがパイプライン全体を自然な言葉で動かせます — *「家庭用エスプレッソで伸びている動画を探して分析し、オリジナルの45秒 Short を作って」*。

1. ViralMint を起動し、サイドバーの **MCP** を開きます。
2. クライアント（Claude Code、Claude Desktop、Codex、Cursor、Windsurf、Gemini CLI）を選び、表示されるスニペットを貼り付けます。Claude Code なら `claude mcp add` の1行です。
3. **Test connection** をクリック — クライアントと同じハンドシェイクを実行します。

**69個のツール**の内訳：

- **リサーチ：** 発掘、ブレイクアウト、ニュース、検索需要、キーワード評価
- **動画の取得：** ダウンロード、インポート、チャンネル
- **動画の制作：** Video Studio、台本、一括生成、モーショングラフィックス
- **Clipper：** クリップの提案、自動カット、手動カット
- **編集：** すべての単機能ツール
- **ジョブ：** `wait_for_job` が完成ファイルのパスを返します

6つの組み込みプロンプト（`viralmint:create_viral_short`、`viralmint:repurpose_long_form` など）には、そのまま使える手順が入っています。リソースからは、最近の動画・チャンネル・ニッチ・文字起こしを参照できます。

- **自分のキー、自分の請求。** AI を使うツールは Settings → AI Provider で設定したプロバイダーで動きます — UI とまったく同じです。
- **トークンで保護。** すべてのリクエストに /mcp ページの Bearer トークンが必要です（`<データフォルダ>/mcp_token` に保存、同ページでローテーション可能）。LAN モードでも、トークンは同じコンピューター上のブラウザにしか表示されません。
- **ファイルパス系ツールは ViralMint を動かしているマシン上のファイルを読みます。** だからエージェントが 「~/Desktop/clip.mp4 に字幕を付けて」 と言えるのであり、トークンは SSH 鍵と同じように扱ってください。
- **勝手に投稿はしません。** MCP ツールがアップロードや公開をすることはありません。

**Claude Code からモーショングラフィックス。** アニメーションはエージェント自身が書き、ViralMint が検査して問題点を返し、あなたのパソコンでレンダリングします。書き手はエージェントなので、AI キーは不要です。これは Claude Code が MCP サーバー経由で作ったものです：

<img src="docs/demo/motion-from-claude-code.webp" alt="Claude Code が ViralMint の MCP サーバー経由で作ったアニメーションタイトル" width="640" />

最初に **Settings → Add-ons** でエンジンをインストールします（約 350 MB）。

## 🔑 自分のキーを使う (BYOK)

AI プロバイダーと YouTube のキーは、アプリの **Settings** でも `.env` でも設定できます。両方にある場合は、アプリ内のキーが使われます。ストック映像、TikHub、OpenAI 音声のキーは `.env` でのみ設定します。インストーラー版では、ホームフォルダーの `ViralMint/.env` がそのファイルです。ボットのトークンはアプリで設定します。アプリに保存したキーとトークンは、保存前に **Fernet で暗号化**（AES-128-CBC + HMAC-SHA256）されます。キーはプロバイダーへ直接送られ、間に入る ViralMint のバックエンドサーバーはありません。

| 用途 | プロバイダー | 場所 | コスト |
|:----|:---------|:------|:-----|
| AI チャット、台本作成、分析 | **Anthropic** · **OpenAI** · **OpenRouter** · 任意の **OpenAI 互換**サーバー | [console.anthropic.com](https://console.anthropic.com) · [platform.openai.com](https://platform.openai.com/api-keys) · [openrouter.ai/keys](https://openrouter.ai/keys) · サーバーの Base URL — Settings → AI Provider | 従量課金（ローカルサーバーは無料） |
| YouTube 発掘・コメント・My Channels | YouTube Data API v3 | [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials) — Settings → Service API Keys | 無料 1日1万ユニット |
| ストック映像 | **Pexels** または **Pixabay**（どちらか一方） | [pexels.com/api](https://www.pexels.com/api/) · [pixabay.com/api/docs](https://pixabay.com/api/docs/) — `PEXELS_API_KEY` / `PIXABAY_API_KEY` | 無料 |
| 高品質ナレーション（任意） | OpenAI TTS | [platform.openai.com](https://platform.openai.com/api-keys) — `OPENAI_API_KEY` | 従量課金 |
| TikTok / Douyin 発掘 | **TikHub API**（推奨） | [tikhub.io](https://tikhub.io) — `TIKHUB_API_KEY` | 無料枠あり |
| Telegram / Discord / Slack | Bot トークン | Settings → Messaging | 無料 |
| WhatsApp | QR スキャンでペアリング | Settings → Messaging | 無料 |

> ⚠️ **TikTok / Douyin のセッションクッキーによる発掘** も Settings に高度なフォールバックとして用意されていますが、これは各プラットフォームの利用規約に違反しており、そのクッキーのアカウントが、プラットフォームから見て実際に動作しているアカウントとみなされます。**そのリスクを明確に受け入れた場合を除き、TikHub API 経路を使用してください。** 詳細は [LEGAL.md](LEGAL.md#tiktok) を参照してください。

## 2つのエディション

このリポジトリはオープンソース版です。ほかに、ウェブとデスクトップで使えるクローズドソースの [ViralMint アプリ](https://viralmint.net)があります。切り出しと編集の中核は共通で、違いは次のとおりです：

|  | このリポジトリ | ViralMint アプリ |
|---|---|---|
| **ライセンス** | AGPL-3.0 | クローズドソース |
| **支払い** | AI を使う場合のみ、自分のプロバイダーへ | ViralMint に、使った分だけ前払い残高から |
| **API キー** | 自分のもの | 設定不要 |
| **縦型の構図** | 自分で描く切り抜き枠、またはぼかし背景 | デスクトップ版は話している人を自動で追うことも可能 |
| **AI ショート、AI 動画クリップ、ミュージックビデオ、AI 音楽** | なし | あり |
| **音声クローン** | なし | あり（自分のパソコン上で動作） |
| **Library から YouTube や TikTok へアップロード** | あり | なし（ファイルは自分で投稿） |
| **WhatsApp と Discord のボット** | あり | なし（Telegram と Slack のみ） |
| **インストーラー** | 署名なし | Mac 版は署名・公証済み |
| **向いている人** | コードと自分のキーで、すべて自分で管理したい人 | 設定なしで使いたい人 |

詳細（英語）：[2つのエディションの比較](docs/hosted-vs-self-hosted.md)。

アプリのページ：[AI クリッパー](https://viralmint.net/ai-clipper/) · [Video Studio](https://viralmint.net/video-studio/) · [ミュージックビデオ生成](https://viralmint.net/ai-music-video-generator/) · [MCP サーバー](https://viralmint.net/mcp/)

## 🏗️ アーキテクチャ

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

### 技術スタック

| レイヤー | スタック |
|:------|:------|
| **バックエンド** | Python 3.11 / 3.12 · FastAPI · SQLAlchemy 2.0 (async) · SQLite · WebSockets |
| **フロントエンド** | React 18 · Vite · MUI 7 · Zustand · React Router 6 |
| **AI (BYOK)** | Anthropic Claude SDK · OpenAI SDK · OpenRouter (1つのキーで300以上のモデル) · 任意の OpenAI 互換サーバー（Ollama・LM Studio・vLLM…） |
| **文字起こし** | faster-whisper（ローカル、多言語、CPU int8） |
| **TTS** | Edge TTS（無料）· OpenAI TTS |
| **動画** | Pexels / Pixabay ストック · FFmpeg · 静止画に Ken Burns |
| **字幕** | FFmpeg + ASS（単語ごとのハイライト。中国語・日本語・韓国語・アラビア語・タイ語にも対応） |
| **ダウンロード** | yt-dlp（1,000以上のサイト） |
| **メッセージング** | python-telegram-bot · discord.py · slack-sdk · neonize (WhatsApp) |
| **セキュリティ** | 保存時の認証情報に Fernet (AES-128-CBC + HMAC-SHA256) |

<details>
<summary><b>プロジェクト構成</b></summary>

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

## 🤝 コントリビュート

プルリクエスト歓迎 — バグ修正、新プラットフォーム、追加のメッセージングチャンネル、パフォーマンス改善、ドキュメント、何でも。ワークフローとハウススタイルは [CONTRIBUTING.md](CONTRIBUTING.md) を、最初の issue を立てる前に [行動規範](CODE_OF_CONDUCT.md) をご確認ください。

- 📋 **最近の変更:** [CHANGELOG.md](CHANGELOG.md)
- 🐛 **バグ報告:** [issue を作成](https://github.com/openclaw-easy/ViralMint/issues/new?template=bug_report.yml)
- 💡 **機能リクエスト:** [issue を作成](https://github.com/openclaw-easy/ViralMint/issues/new?template=feature_request.md)
- 🔐 **セキュリティ脆弱性:** [SECURITY.md](SECURITY.md) — 公開 issue は **立てないでください**。

## 📜 ライセンスと利用条件

ViralMint は **GNU Affero General Public License v3.0**（[LICENSE](LICENSE)）の下でライセンスされています。

- ✅ 個人利用・商用利用・改変・再配布が無料
- ✅ その上に SaaS を運営してよい
- ⚠️ 配布する場合（または公開ネットワークサービスとして運用する場合）、改変したソースを同じ AGPL-3.0 の条件で共有する必要があります

**ViralMint は自分のマシンで動かすツールです。** メンテナーはあなたのコンテンツをホストせず、API 呼び出しをプロキシもしません — すべての操作は、あなた自身のプラットフォームとキーで、あなたが行うものです。発掘やダウンローダーの機能を使う前に [LEGAL.md](LEGAL.md) を読み、何が公認されており（YouTube Data API、Pexels、Pixabay）、何が自己責任で（TikTok / Douyin のセッションクッキー発掘）、各プラットフォームの利用規約の下で何に対して責任を負うのかを理解してください。

---

<div align="center">

## ⭐ ViralMint が役に立ったら、スターを

スターはこのプロジェクトを助ける最大の要素です — コントリビューターを引き寄せ、awesome リストへの掲載資格を解き、他のクリエイターに一見の価値があると伝えます。ワンクリックで完了します。

**[⭐ openclaw-easy/ViralMint にスター](https://github.com/openclaw-easy/ViralMint)**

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
    <img alt="ViralMint スター履歴チャート" src="https://api.star-history.com/svg?repos=openclaw-easy/viralmint&type=Date" width="600" />
  </picture>
</a>


<br/>

**FastAPI、React、Whisper、FFmpeg、そして大量の非同期 Python で構築。**

ウェブサイト: **[viralmint.net](https://viralmint.net)** · ソース: **[github.com/openclaw-easy/ViralMint](https://github.com/openclaw-easy/ViralMint)** · ライセンス: **[AGPL-3.0](LICENSE)**

</div>
