<div align="center">

<img src="frontend/public/icon-192.png" alt="ViralMint" width="80" height="80" />

# ViralMint

### 自分のパソコンで動く、オープンソースの Opus Clip 代替

ViralMint は長い動画を、字幕付きの縦型クリップに切り出します。フリーソフトウェア（AGPL-3.0）で、透かしなし、月ごとの制限なし、利用データの収集なし。AI 機能には自分のキーを使います。AI を使わず手動で切ることもできます。

<img src="docs/demo/long-video-to-clip.webp" alt="ビフォーアフター：1962年の演説フィルムと、ViralMint が切り出した字幕付き縦型クリップ" width="860" />

<sub>合成イメージではなく v1.4.0 の実際の出力です。Crop ツールで構図を決め、Clip Studio で切り出して字幕を付けました。フィルム：ライス大学でのケネディ大統領、1962年9月12日、NASA、パブリックドメイン。推奨や提携を示すものではありません。</sub>

<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-mac.dmg"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Mac%EF%BC%88Apple%20%E3%82%B7%E3%83%AA%E3%82%B3%E3%83%B3%EF%BC%89%20282%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="ダウンロード Mac（Apple シリコン） 282 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-mac-intel.dmg"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Mac%EF%BC%88Intel%EF%BC%89%20315%20MB-d9744f?style=for-the-badge&logo=apple&logoColor=white" alt="ダウンロード Mac（Intel） 315 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-win.zip"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Windows%20312%20MB-d9744f?style=for-the-badge&logo=windows11&logoColor=white" alt="ダウンロード Windows 312 MB" height="36"></a>
<a href="https://github.com/openclaw-easy/ViralMint/releases/download/v1.4.0/ViralMint-1.4.0-linux.tar.gz"><img src="https://img.shields.io/badge/%E3%83%80%E3%82%A6%E3%83%B3%E3%83%AD%E3%83%BC%E3%83%89-Linux%20412%20MB-d9744f?style=for-the-badge&logo=linux&logoColor=white" alt="ダウンロード Linux 412 MB" height="36"></a>

<!-- The badges auto-update from GitHub. Glama and AlternativeTo link this
     project's entries there; awesome-list reviewers look for the license, CI
     and release badges, so keep those. -->
[![Stars](https://img.shields.io/github/stars/openclaw-easy/ViralMint?style=flat-square&logo=github&color=yellow)](https://github.com/openclaw-easy/ViralMint)
[![Release](https://img.shields.io/github/v/release/openclaw-easy/ViralMint?style=flat-square&color=blue&label=latest)](https://github.com/openclaw-easy/ViralMint/releases)
[![CI](https://img.shields.io/github/actions/workflow/status/openclaw-easy/ViralMint/ci.yml?branch=main&style=flat-square&logo=githubactions&logoColor=white&label=CI)](https://github.com/openclaw-easy/ViralMint/actions/workflows/ci.yml)
[![License: AGPL-3.0](https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square)](LICENSE)
[![openclaw-easy/ViralMint MCP server](https://glama.ai/mcp/servers/openclaw-easy/ViralMint/badges/score.svg)](https://glama.ai/mcp/servers/openclaw-easy/ViralMint)
[![ViralMint on AlternativeTo](https://img.shields.io/badge/AlternativeTo-ViralMint-lightgrey?style=flat-square)](https://alternativeto.net/software/viralmint/about/)

[クイックスタート](#-クイックスタート) • [機能](#-機能) • [キーなしで動くもの](#-api-キーなしで動くもの) • [Claude Code から使う](#-claude-codecodexcursor-から使うmcp) • [コントリビュート](CONTRIBUTING.md)

[English](README.md) · [简体中文](README.zh-CN.md) · **日本語**

</div>

**インストーラーは署名されていません。** そのため初回起動時に警告が出ます。Mac では ViralMint を一度開いてから、「システム設定 → プライバシーとセキュリティ」で**このまま開く**をクリックします（[Apple の手順](https://support.apple.com/ja-jp/102445)）。Windows では**詳細情報** → **実行**をクリックします。

**v1.4.0 の既知の不具合：** YouTube からのダウンロードが失敗します（多くの場合 “The page needs to be reloaded” と表示されます）。ソースでは修正済みで、次のリリースに入ります。それまではソースからインストールするか、手元の動画ファイルを読み込んでください。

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

Don't ask for API keys in this chat. I add them myself under Settings.
```

## 2つのエディション

このリポジトリはオープンソース版です。ほかに、ウェブとデスクトップで使えるクローズドソースの [ViralMint アプリ](https://viralmint.net)があります。切り出しと編集の中核は共通で、違いは次のとおりです：

|  | このリポジトリ | ViralMint アプリ |
|---|---|---|
| **ライセンス** | AGPL-3.0 | クローズドソース |
| **支払い** | AI を使う場合のみ、自分のプロバイダーへ | 使った分だけ、前払い残高から |
| **API キー** | 自分のもの | 設定不要 |
| **縦型の構図** | 自分で描く切り抜き枠、またはぼかし背景 | デスクトップ版は話している人を自動で追うことも可能 |
| **AI ショート、AI 動画クリップ、ミュージックビデオ、AI 音楽** | なし | あり |
| **音声クローン** | なし | あり（自分のパソコン上で動作） |
| **インストーラー** | 署名なし | Mac 版は署名・公証済み |
| **向いている人** | コードと自分のキーで、すべて自分で管理したい人 | 設定なしで使いたい人 |

詳細（英語）：[2つのエディションの比較](docs/hosted-vs-self-hosted.md)。

---

> **手動のクリエイターが十数個のタブとアプリを横断してやっていることを、ViralMint は1つのローカルワークフローとして実行します。**
> YouTube・TikTok・Douyin を横断してトレンド動画を見つけ、ローカルの Whisper で文字起こし・分析し、長尺動画を公開できるショートに切り分け、好みの AI でオリジナル台本を書き、スタジオでシーンごとにキャプション付き動画を組み立てる（レンダリング前に全セリフを試聴できます）。最後に、AI が下書きしたタイトル・説明文・タグ付きの完成 MP4 が手元に残り、そのまま投稿できます。ブラウザから操作するのも、Telegram・WhatsApp・Discord・Slack でチャットするのも自由自在です。

## ✨ ViralMint を選ぶ理由

|   |   |
|---|---|
| 🔒 **ローカル優先** | SQLite、ローカル Whisper、ローカル FFmpeg。動画・文字起こし・プロジェクトは自分のパソコンに保存されます。AI 機能を使うときは、必要なテキストが選んだプロバイダーへ直接送られ、それ以外には送られません。 |
| 🔑 **BYOK、仲介者なし** | 自分の Anthropic / OpenAI / OpenRouter / YouTube / Pexels キーを使用（OpenAI 互換サーバー — Ollama・LM Studio・vLLM など — にも接続可能）。Fernet（AES-128-CBC + HMAC-SHA256）で暗号化して保存し、プロバイダーへ直接送信 — 間に ViralMint のサーバーはありません。 |
| 🤖 **チャットのラッパーではなくエージェント** | 目的特化型のエージェント群 — Planner、Scout、Download、Analyzer、Generator — を、実際に処理を実行するストリーミング AI チャットがオーケストレーションします。 |
| ✂️ **切る・組み立てる・設計する** | 完成動画への3つの道: 本物のタイムラインで長尺動画からショートを切り出す、台本をシーンごとにキャプション付き動画に仕上げる、あるいは映像を一切使わずにモーショングラフィックスを作る。 |
| 🧩 **AI エージェントから操作** | 内蔵の **MCP サーバー**が69個のツール — 発掘、ダウンロード、クリップ、生成、編集ツール、ジョブ管理 — を Claude Code・Claude Desktop・Codex・Cursor・Windsurf・Gemini CLI に公開します。**/mcp** ページからスニペットを1つコピーするだけです。 |
| 📱 **スマホから操作** | Telegram・WhatsApp・Discord・Slack でプランナーと双方向チャット — 同じスレッドでジョブ通知も届きます。 |
| 🆓 **すぐに無料で使える** | ローカル Whisper、Edge TTS（400以上の音声）、ロイヤリティフリー音楽、Pexels または Pixabay のストック、22の内蔵ツール（ほとんどは FFmpeg + Whisper だけで動作） — 重い処理はすべて $0。プラグインする AI のぶんだけ課金されます。 |

<sub>実戦仕込み: 毎コミットで **4,000テストの pytest スイート** と、実アプリをエンドツーエンドで操作するブラウザハーネスが走ります。AGPL-3.0 — フォークして、改変して、その上でビジネスを構築できます。</sub>

---

## 🎯 機能

<table>
<tr>
<td width="50%" valign="top">

### 🔍 Scout
**YouTube、TikTok、Douyin** を横断するマルチプラットフォームのトレンド発掘（さらに動的検索で yt-dlp 対応の任意のサイトにも対応）。AI によるバイラリティスコアリング、Google トレンドの需要シグナル、再生速度分析、外れ値検出（チャンネル基準の3×〜20×）を備えます。

</td>
<td width="50%" valign="top">

### 🧠 Analyze
ローカル Whisper による文字起こし（長尺もクリーンに処理）に加え、AI によるインサイト抽出 — フック、構成、トーン、離脱リスク、推奨タイトル、そのまま実行できる再現プロンプト — をセグメント単位で採点し、具体的な改善提案を添えます。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🎬 Smart Video スタジオ
台本を書くか貼り付ける（またはトピックから AI に下書きさせる）と、最大40シーンのプロジェクトになります。各シーンには再生できる音声テイクと確認できるストッククリップ（Pexels または Pixabay、縦動画では縦素材を優先）があり、自分のクリップにも差し替えられます。1行を書き直すとそのシーンだけ録り直し。分割・結合・並べ替え・クリップの差し替え、ルック・BGM・キャプションスタイルを選び、プレビューどおりにレンダリング。単語単位キャプションは CJK / アラビア語 / タイ語に対応。

</td>
<td width="50%" valign="top">

### ✂️ Clip Studio
1本の長尺動画 → 公開できる多数のショートを、**本物のタイムライン** の上で切り出します。元動画そのもののフィルムストリップをドラッグすると、ハンドルを動かすあいだカットの最初と最後のフレームがそのまま見え、切れ目は文の境界にスナップするので単語の途中から始まることがありません。正確なタイムコードを直接入力しても、番組ノートの時刻を貼り付けても構いませんし、**AI に提案させる** こともできます — AI のピックは調整も削除もできるブロックとして並び、レンダリングは何も起きません（フック・流れ・価値・トレンド適合・シェアされやすさで採点済み）。急ぐときは **Auto-cut**: 一度押すだけで全部やり、しかも「何本になるか」を先に伝えます。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 🎞️ Motion Graphics
実写素材をまったく含まない第三の出力: キネティックタイポグラフィ、アニメーションする数値カード、ロワーサード、プロダクト紹介。作りたいものを説明すれば AI が本物のコンポジションを書き、埋め込みのアニメーションスタジオ（タイムライン・レイヤー・インスペクター付き）で仕上げて、**すべて自分のマシン上でレンダリング** します。オンデマンドインストール — ダウンロードには同梱されていません。

</td>
<td width="50%" valign="top">

### 🗂️ Library
所有するものすべてを一つのファセット表示に: レンダリング成果物、ダウンロード、あらゆるツールの出力、音楽フォルダ。2つの問いに2つのコントロールが対応します — タブはそのファイルが**何であるか**（動画 / 画像 / 音声 / ファイル）、チップは**どこから来たか**（作成 / 編集 / ソース）を示すので、ダウンロードした mp3 がどちらか一方を選ぶ必要はありません。**ソース別** にまとめれば、ダウンロード1本とそこから作ったすべてが並びます。**Activity** はどのページからでも開けて、進行中の処理を確認できます。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### 💬 Chat
すべてのエージェントをオーケストレーションするストリーミング WebSocket チャット。*「料理動画を発掘して」* や *「この URL をダウンロードして」* と言えばそのまま実行。タップできるクイックリプライのチップ、コンポーザーをロックしない追加質問、リロードをまたいで残るリッチな結果カード。 チャットはあなたのライブなパイプラインを読み取り — *ダウンロード済みだが未クリップ*、*生成済みだが未投稿*、*発掘済みだが未ダウンロード* — 頼まれるのを待たずに、最も価値の高い次の一手を1つ提案します。

</td>
<td width="50%" valign="top">

### 📲 Messaging
**Telegram・WhatsApp・Discord・Slack** でスマホから双方向チャット — Settings → Messaging でワンタイムのペアリングコードを使って接続するので、ボットはあなたにだけ応答します。どこからでもプランナーに指示し、ジョブが完了したら通知を受け取る — 同じエージェント、異なるトランスポート。

</td>
</tr>
<tr>
<td width="50%" valign="top">

### ⬇️ ユニバーサルダウンローダー
内部は yt-dlp — YouTube・TikTok・Bilibili・Instagram・Twitter/X・SoundCloud・Vimeo、その他 **1,800以上のサイト** に対応。ウォーターマークなし、広告なし、上限なし。（v1.4.0 の次のリリースまで、YouTube のダウンロードにはソース版が必要です。）

</td>
<td width="50%" valign="top">

### 🧰 22の内蔵ツール
単機能ユーティリティ — キャプション、リフレーム、クロップ、圧縮、GIF、速度、トリム、字幕、ウォーターマーク、結合、オートズーム、ミュージックビジュアライザー、ボイスオーバー、無音カット、動画ダウンロード、さらに AI ヘルパー（翻訳、メタデータ、フック分析、自動チャプター）。**ほとんどが FFmpeg + Whisper で100% ローカルに動作 — API キー不要。** それぞれにインラインの結果プレビューが付いています。

</td>
</tr>
</table>

---

## 🆓 API キーなしで動くもの

高価な部分は無料でローカルに動きます。プラグインする AI のぶんだけ課金されます。

| 機能 | 使用技術 | コスト |
|:--------|:-----------|:-----|
| 1,800以上のサイトからの動画ダウンロード | yt-dlp | $0 |
| 音声の文字起こし | ローカル faster-whisper | $0 |
| ボイスオーバー（400以上の音声、70以上の言語） | Edge TTS | $0 |
| 単語ごとのアニメーションキャプション | FFmpeg + ASS 字幕 | $0 |
| BGM ライブラリ | ロイヤリティフリーのローカルライブラリ | $0 |
| 効果音の自動配置 | FFmpeg 合成 | $0 |
| Tools: リフレーム、クロップ、圧縮、GIF、速度、トリム、ウォーターマーク、結合、オートズーム、ミュージックビジュアライザー、字幕… | FFmpeg + Whisper | $0 |
| モーショングラフィックスのレンダリング | ローカルの HyperFrames エンジン | $0 |

YouTube / TikTok / Pexels には引き続き無料の API キーが必要です — リンクは [BYOK セクション](#-自分のキーを使う-byok) に。

---

## 🚀 クイックスタート

### 前提条件

| ツール | macOS | Linux | Windows |
|:-----|:-----|:------|:--------|
| **Python 3.11 または 3.12** | `brew install python@3.12` | `apt install python3.12 python3.12-venv` | [python.org](https://www.python.org/downloads/windows/) から 3.12 |
| **Node.js 18+** | `brew install node` | `apt install nodejs npm` | [nodejs.org](https://nodejs.org/) |
| **FFmpeg** | `brew install ffmpeg` | `apt install ffmpeg` | [ffmpeg.org](https://ffmpeg.org/download.html) |

### インストールと実行

```bash
git clone https://github.com/openclaw-easy/ViralMint.git
cd ViralMint

python3.12 -m venv venv && source venv/bin/activate   # Windows: py -3.12 -m venv venv, then venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env                                  # optional — keys can also be set in the UI
python run.py
```

初回起動時に、フロントエンドの依存関係をインストールし、SPA をビルドし、API を起動して、ブラウザで **http://localhost:16888** を開きます。

> 📦 **インストーラーを使いたい場合:** ダウンロードボタンはこのページの先頭にあります。すべてのバージョンは [Releases ページ](https://github.com/openclaw-easy/ViralMint/releases)にあります。

> 💡 **まだ API キーがない？** 起動後に **Settings → AI Provider** を開き、Anthropic・OpenAI・OpenRouter のキーを貼り付けてください。OpenRouter は300以上のモデルへの統一ゲートウェイで、1つのキーで Claude・GPT・Gemini・Llama・Mistral を利用できます。自前のサーバーを使う場合は **OpenAI-compatible** を選び、Base URL（Ollama なら `http://localhost:11434/v1`）とモデル名を入力してください。ローカルサーバーならキーは不要です。Edge TTS・Whisper・FFmpeg・yt-dlp にキーは不要です（Edge TTS と yt-dlp はインターネットを使い、Whisper は初回にモデルをダウンロードします）。

### ソースからデスクトップアプリをビルド（任意）

ターミナルコマンドよりクリックできるアプリが欲しい場合、自己完結型の PyInstaller パイプラインがこのソースから macOS `.dmg`・Linux `.tar.gz`・Windows `.zip` をビルドします — UI は引き続きブラウザです。

```bash
PYTHON_BIN=./venv/bin/python VIRALMINT_VERSION=0.1.0-dev \
  bash desktop/scripts/build-app.sh
```

出力は `desktop/release/` に置かれます。初回ビルドは約10〜15分（PyInstaller のバンドルが最も時間のかかる部分です）。スキップ用フラグ、署名・公証の環境変数、スモークテストの手順は **[`desktop/README.md`](desktop/README.md)** にあります。

---

## 🧩 Claude Code・Codex・Cursor から使う（MCP）

ViralMint は `http://127.0.0.1:16888/mcp/` で [Model Context Protocol](https://modelcontextprotocol.io) を提供しているので、AI エージェントがパイプライン全体を自然な言葉で動かせます — *「家庭用エスプレッソで伸びている動画を探して分析し、オリジナルの45秒 Short を作って」*。

1. ViralMint を起動し、サイドバーの **MCP** を開きます。
2. クライアント（Claude Code、Claude Desktop、Codex、Cursor、Windsurf、Gemini CLI）を選び、表示されるスニペットを貼り付けます。Claude Code なら `claude mcp add` の1行です。
3. **Test connection** をクリック — クライアントと同じハンドシェイクを実行します。

**69個のツール**が、リサーチ（発掘、ブレイクアウト、ニュース、検索需要、キーワード評価）、取得（ダウンロード、インポート、チャンネル）、制作（Smart Video、台本、一括生成、モーショングラフィックス）、Clip Studio の選定（提案 / 自動カット / 手動カット）、すべての単機能編集ツール、ジョブ管理（`wait_for_job` は完成ファイルのパスを返します）をカバーします。6つの組み込みプロンプト（`viralmint:create_viral_short`、`viralmint:repurpose_long_form` など）が実績あるレシピを提供し、リソースから最近の動画・チャンネル・ニッチ・文字起こしを参照できます。

- **自分のキー、自分の請求。** AI を使うツールは Settings → AI Provider で設定したプロバイダーで動きます — UI とまったく同じです。
- **トークンで保護。** すべてのリクエストに /mcp ページの Bearer トークンが必要です（`<データフォルダ>/mcp_token` に保存、同ページでローテーション可能）。LAN モードでも、トークンは同じコンピューター上のブラウザにしか表示されません。
- **ファイルパス系ツールは ViralMint を動かしているマシン上のファイルを読みます。** だからエージェントが *「~/Desktop/clip.mp4 に字幕を付けて」* と言えるのであり、トークンは SSH 鍵と同じように扱ってください。
- **勝手に投稿はしません。** MCP ツールがアップロードや公開をすることはなく、完成した動画は自分で投稿します。

**Claude Code からモーショングラフィックス。** アニメーションはエージェント自身が書き、ViralMint が検査して問題点を返し、あなたのパソコンでレンダリングします。書き手はエージェントなので、AI キーは不要です。これは Claude Code が MCP サーバー経由で作ったものです：

<img src="docs/demo/motion-from-claude-code.webp" alt="Claude Code が ViralMint の MCP サーバー経由で作ったアニメーションタイトル" width="640" />

最初に **Settings → Motion Graphics** でエンジンをインストールします（約 350 MB）。v1.4.0 では、エージェントが始める前に Motion Graphics ページを一度開く必要もあります。ソース版では不要です。

---

## 🔑 自分のキーを使う (BYOK)

各キーは `.env` *または* アプリ内の **Settings** でユーザーごとに設定できます — 設定されているほうが優先されます。ユーザーごとのキーは保存前に **Fernet で暗号化**（AES-128-CBC + HMAC-SHA256）されます。キーはプロバイダーへ直接送られ、間に入る ViralMint のバックエンドサーバーはありません。

| 用途 | プロバイダー | 場所 | コスト |
|:----|:---------|:------|:-----|
| AI チャット、台本作成、分析 | **Anthropic** · **OpenAI** · **OpenRouter** · 任意の **OpenAI 互換**サーバー | [console.anthropic.com](https://console.anthropic.com) · [platform.openai.com](https://platform.openai.com/api-keys) · [openrouter.ai/keys](https://openrouter.ai/keys) · サーバーの Base URL — Settings → AI Provider | 従量課金（ローカルサーバーは無料） |
| YouTube 発掘・コメント・My Channels | YouTube Data API v3 | [console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials) — Settings → Service API Keys | 無料 1日1万ユニット |
| ストック映像 | **Pexels** または **Pixabay**（どちらか一方） | [pexels.com/api](https://www.pexels.com/api/) · [pixabay.com/api/docs](https://pixabay.com/api/docs/) | 無料 |
| プレミアムボイスオーバー（任意） | OpenAI TTS | [platform.openai.com](https://platform.openai.com/api-keys) | 従量課金 |
| TikTok / Douyin 発掘 | **TikHub API**（推奨） | [tikhub.io](https://tikhub.io) | 無料枠あり |
| Telegram / Discord / Slack | Bot トークン | Settings → Messaging | 無料 |
| WhatsApp | QR スキャンでペアリング | Settings → Messaging | 無料 |

> ⚠️ **TikTok / Douyin のセッションクッキーによる発掘** も Settings に高度なフォールバックとして用意されていますが、これは各プラットフォームの利用規約に違反しており、そのクッキーのアカウントが、プラットフォームから見て実際に動作しているアカウントとみなされます。**そのリスクを明確に受け入れた場合を除き、TikHub API 経路を使用してください。** 詳細は [LEGAL.md](LEGAL.md#tiktok) を参照してください。

---

## 🏗️ アーキテクチャ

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

### 技術スタック

| レイヤー | スタック |
|:------|:------|
| **バックエンド** | Python 3.11 / 3.12 · FastAPI · SQLAlchemy 2.0 (async) · SQLite · WebSockets |
| **フロントエンド** | React 18 · Vite · MUI 7 · Zustand · React Router 6 |
| **AI (BYOK)** | Anthropic Claude SDK · OpenAI SDK · OpenRouter (1つのキーで300以上のモデル) · 任意の OpenAI 互換サーバー（Ollama・LM Studio・vLLM…） |
| **文字起こし** | faster-whisper（ローカル、多言語、CPU int8） |
| **TTS** | Edge TTS（無料）· OpenAI TTS |
| **動画** | Pexels / Pixabay ストック · FFmpeg · 静止画に Ken Burns |
| **キャプション** | FFmpeg + ASS（単語ごとのハイライトアニメーション） |
| **ダウンロード** | yt-dlp (1,800+ sites) |
| **メッセージング** | python-telegram-bot · discord.py · slack-sdk · neonize (WhatsApp) |
| **セキュリティ** | 保存時の認証情報に Fernet (AES-128-CBC + HMAC-SHA256) |

---

## 📸 スクリーンショット

<table>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/clipper-bench.webp"><img src="docs/screenshots/clipper-bench.webp" alt="Clip Studio — カッティングベンチ" /></a>
  <sub><b>Clip Studio — カッティングベンチ</b><br/>元動画そのもののフレームをドラッグ。音声レーン、文境界へのスナップ、IN/OUT プレビュー、入力できるタイムコード。Cut を押すまで何もレンダリングされません。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/auto-cut.webp"><img src="docs/screenshots/auto-cut.webp" alt="Auto-cut — 特急レーン" /></a>
  <sub><b>Auto-cut — 特急レーン</b><br/>AI に任せてレビュー工程を省略。押す前に、*この*動画では何本になるのかを伝えます。</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/library.webp"><img src="docs/screenshots/library.webp" alt="Library — 所有するものすべて" /></a>
  <sub><b>Library — 所有するものすべて</b><br/>レンダリング成果物・ダウンロード・全ツール出力・音楽フォルダを1つのビューに。タブは「何であるか」、チップは「どこから来たか」。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/motion-graphics.webp"><img src="docs/screenshots/motion-graphics.webp" alt="Motion Graphics — デザインされた映像をローカルで" /></a>
  <sub><b>Motion Graphics — デザインされた映像をローカルで</b><br/>キネティックタイポグラフィ、数値カード、ロワーサード。AI がコンポジションを書き、タイムラインで仕上げ、自分のマシンでレンダリング。</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/smart-video.webp"><img src="docs/screenshots/smart-video.webp" alt="Smart Video スタジオ" /></a>
  <sub><b>Smart Video スタジオ</b><br/>1〜2文がひとつのシーンになり、レンダリング前に見て・聴いて・直せます（最大40シーン）。自分のクリップを混ぜ、ルックも選べます。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/tools.webp"><img src="docs/screenshots/tools.webp" alt="Tools — 22のユーティリティ" /></a>
  <sub><b>Tools — 22のユーティリティ</b><br/>リフレーム、クロップ、圧縮、ウォーターマーク、GIF、速度、トリム、字幕、ボイスオーバー、フック分析 — ほとんどが API キー不要でローカル動作。</sub>
</td>
</tr>
<tr>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/chat.webp"><img src="docs/screenshots/chat.webp" alt="Chat — 実際に動かすエージェント" /></a>
  <sub><b>Chat — 実際に動かすエージェント</b><br/>URL を貼る、ニッチを言う、動画を頼む。適切なエージェントを起動し、同じスレッドで結果を返します。</sub>
</td>
<td width="50%" align="center" valign="top">
  <a href="docs/screenshots/messaging.webp"><img src="docs/screenshots/messaging.webp" alt="Messaging — スマホから操作" /></a>
  <sub><b>Messaging — スマホから操作</b><br/>Settings で Telegram / WhatsApp / Discord / Slack を接続して同じエージェントに指示し、ジョブ完了の通知を受け取れます。</sub>
</td>
</tr>
</table>

---

## 📁 プロジェクト構成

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

## 🤝 コントリビュート

プルリクエスト歓迎 — バグ修正、新プラットフォーム、追加のメッセージングチャンネル、パフォーマンス改善、ドキュメント、何でも。ワークフローとハウススタイルは [CONTRIBUTING.md](CONTRIBUTING.md) を、最初の issue を立てる前に [行動規範](CODE_OF_CONDUCT.md) をご確認ください。

- 📋 **最近の変更:** [CHANGELOG.md](CHANGELOG.md)
- 🐛 **バグ報告:** [issue を作成](https://github.com/openclaw-easy/ViralMint/issues/new?template=bug_report.md)
- 💡 **機能リクエスト:** [issue を作成](https://github.com/openclaw-easy/ViralMint/issues/new?template=feature_request.md)
- 🔐 **セキュリティ脆弱性:** [SECURITY.md](SECURITY.md) — 公開 issue は **立てないでください**。

## 📜 ライセンスと利用条件

ViralMint は **GNU Affero General Public License v3.0**（[LICENSE](LICENSE)）の下でライセンスされています。

- ✅ 個人利用・商用利用・改変・再配布が無料
- ✅ その上に SaaS を運営してよい
- ⚠️ 配布する場合（または公開ネットワークサービスとして運用する場合）、改変したソースを同じ AGPL-3.0 の条件で共有する必要があります

**ViralMint は自分のマシンで動かすツールです。** メンテナーはあなたのコンテンツをホストせず、API 呼び出しをプロキシもしません — すべての操作は、あなた自身のプラットフォームとキーで、あなたが行うものです。発掘やダウンローダーの機能を使う前に [LEGAL.md](LEGAL.md) を読み、何が公認されており（YouTube Data API、Pexels）、何が自己責任で（TikTok / Douyin のセッションクッキー発掘）、各プラットフォームの利用規約の下で何に対して責任を負うのかを理解してください。

---

### 🙋 セルフホストしたくない？

もう一つのエディションは **[ViralMint アプリ](https://viralmint.net)** です（ウェブとデスクトップ、アカウントは共通、使った分だけの支払い、API キー不要）。クローズドソースで、AI ショート、AI 動画クリップ、自分の曲からのミュージックビデオ、AI 音楽、パソコン上で動く音声クローン、ホスト型の MCP サーバーが加わります。詳しい比較（英語）：**[docs/hosted-vs-self-hosted.md](docs/hosted-vs-self-hosted.md)**。よく使われるページ：[AI クリッパー](https://viralmint.net/ai-clipper/)、[Video Studio](https://viralmint.net/video-studio/)、[ミュージックビデオ生成](https://viralmint.net/ai-music-video-generator/)、[MCP サーバー](https://viralmint.net/mcp/)。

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
