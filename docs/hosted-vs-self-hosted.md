# The two ViralMint editions compared

ViralMint comes in two editions:

- **The open-source edition**, this repository (AGPL-3.0). It runs on your machine
  with your own API keys.
- **The ViralMint app** at **[viralmint.net](https://viralmint.net)**, for the web
  and the desktop. It is closed-source: one account, no API keys, pay as you go.

They share a clipping and editing core. This page says where they differ, so you can
pick the right one.

## Comparison

| | Open-source edition (this repo) | ViralMint app ([viralmint.net](https://viralmint.net)) |
|---|---|---|
| **License** | AGPL-3.0 | Closed source |
| **Where it runs** | Your computer (macOS, Windows, Linux) | In the browser, or as a desktop app (macOS, Windows, Linux) |
| **Setup** | An unsigned installer, or clone and `python run.py` | Sign in on the web, or an installer that is signed and notarized on Mac |
| **API keys** | Your own (Anthropic, OpenAI, OpenRouter, any OpenAI-compatible server, YouTube, Pexels or Pixabay) | None to set up |
| **Cost** | Free software; you pay your own providers | Pay per use from a prepaid balance, with a small daily allowance. No subscription |
| **Your files** | Stay on your computer. Text for an AI feature goes straight to the provider you chose | The desktop app keeps your files on your computer and sends AI steps through ViralMint's cloud. The web app stores your projects in the cloud |
| **Upright framing** | A crop box you draw, or the whole picture on a blurred background | The desktop app can also follow the speaker's face |
| **MCP server** | On your computer: 69 tools, 6 prompts, resources | On your computer with the desktop app, and a hosted one for the web |
| **Only here** | Upload a finished video to YouTube or TikTok from the Library, WhatsApp and Discord bots, your own AI server | AI shorts, AI video clips, music videos from your own song, AI images, thumbnails and music, voice cloning on your computer, dubbing into other languages |
| **Best for** | People who want the code, their own keys and full control | People who want no setup and one bill |

## Questions

### Is ViralMint open source?
This edition is, under **AGPL-3.0**. The ViralMint app at
[viralmint.net](https://viralmint.net) is a separate, closed-source product.

### Is ViralMint free?
This edition is free software: you only pay the AI or API providers you choose to use.
The [ViralMint app](https://viralmint.net) is paid per use from a prepaid balance,
with a small daily allowance to try it.

### Do I need my own API keys?
For this edition, only for AI features, YouTube scouting and stock footage. Keys are
stored encrypted on your machine. The app needs none.

### What can it do without any API key?
Downloading (yt-dlp), transcription (local faster-whisper), voice-over (Edge TTS, 400+
voices, needs the internet), animated captions, cutting clips by hand, and the tools
built on FFmpeg: reframe, crop, GIF, speed, trim, watermark, merge, auto-zoom,
music visualizer, subtitles.

### Does ViralMint post to YouTube or TikTok for me?
Never by itself. This edition can upload a finished video from its Library after you
connect your own accounts and confirm each upload; no MCP tool uploads. The app never
uploads: it hands you the finished file with a drafted title, description and tags.

### Which platforms can it scout and download from?
Scouting covers YouTube, TikTok and Douyin, with Google Trends for search demand.
Downloading works with YouTube, TikTok, Bilibili, Instagram, Twitter/X, SoundCloud,
Vimeo and 1,800+ other sites through yt-dlp. In v1.4.0, YouTube downloads fail; the
source has the fix.

---

*Start with the [README](../README.md), or use the app at [viralmint.net](https://viralmint.net).*
