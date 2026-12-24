<p align="center">
  <img src="icone.png" alt="EternalTube" width="128">
</p>

# EternalTube

> Downloads YouTube videos at the highest quality without re-encoding (the best original video and audio in an MKV), keeps the video's page as HTML and TIFF, the full metadata and a SHA-256 list next to it, and shows how much of each channel — or of a search inside it — you have already saved.

**⬇️ The easiest way:** download **[EternalTools-Instalador.exe](https://github.com/EternalTools/EternalTools/releases/latest/download/EternalTools-Instalador.exe)**, open it and click **Install** on EternalTube. It takes care of FFmpeg and updates, with no Python needed. If Windows warns you, click **More info ▸ Run anyway**. [About EternalTools](https://github.com/EternalTools/EternalTools).

🇧🇷 **[Leia em português](README.pt-BR.md)**

<!-- imagens -->
<p align="center">
  <img src="docs/en/demo.gif" alt="EternalTube downloads the videos and shows how much of the channel is saved" width="760">
</p>

<p align="center">
  <a href="docs/en/canais.png"><img src="docs/en/canais.png" alt="How much of a channel is already saved" title="How much of a channel is already saved" width="380"></a>
  <a href="docs/en/baixar.png"><img src="docs/en/baixar.png" alt="Downloaded, each one with its page" title="Downloaded, each one with its page" width="380"></a>
</p>

<sub>In the pictures: a sample channel with <i>A Trip to the Moon</i> (Georges Méliès, 1902), in the public domain.</sub>
<!-- /imagens -->

Part of the **EternalTools** family. The interface is available in English and Portuguese (bottom bar).

**New in 1.3:** downloads from other sites supported by yt-dlp (BBC iPlayer, Vimeo…), a subtitle choice (none / uploaded / uploaded + YouTube's original-language automatic captions — embedded in the MKV without re-encoding and kept next to it as delivered; BBC TTML is embedded as SRT and the original kept), and a **Connection…** dialog to give yt-dlp a VPN proxy (SOCKS5/HTTP) with a "check the country" button — a VPN browser extension does not cover yt-dlp.

**New in 1.2:** every video you download with "Send to Ambário" ticked is sent automatically (videos already in your folders only when you ask) to **Ambário**, the EternalTools music-video archive (as a hard link, with thumbnail, subtitles, chapters as time markers and the saved YouTube page).

## What is saved for each video

```
Channel\
  _canal\avatar.jpg, canal.json           ← channel picture and data on that day
  2016-02-15 - Video title [ID]\
    Video title [ID].mkv                  ← original video + audio, not re-encoded
    Video title [ID].html                 ← the archive page (works offline)
    Video title [ID].tiff                 ← the same page as a lossless image (1920 px)
    Video title [ID].info.json            ← all metadata YouTube delivered
    Video title [ID].webp                 ← the original thumbnail
    Video title [ID].sha256               ← SHA-256 of everything (sha256sum -c)
```

- **No re-encoding:** yt-dlp picks the best video and audio and FFmpeg only muxes them into MKV; packets are copied bit for bit (the tests check it with `streamhash`).
- **Archive page:** the player page rebuilt as it was on that day — thumbnail, original title, channel with picture, subscribers, likes, views, upload date, full description with links and timestamps — plus a preservation record (URL, IDs, exact upload time, formats, file specs, SHA-256, capture time and yt-dlp version). Not branded as YouTube: the header says it is an archive copy made by EternalTube.
- **Channels:** reads a channel's full list, finds what you already have in your folders (by `[ID]` in the name, a `.info.json`, the URL stored in the file's metadata, or **title + duration** — Stacher7 saves only `Title.mkv`), and shows the percentage saved, what is missing, the oldest uploads with their dates, and videos that left the channel. Searches are typo-tolerant (“Xmal Deutschland” also finds “X-Mal Deutschland” and “Xmal Deutchland”).

- **Archive page for videos you already have (1.1):** “print” of the YouTube page for files downloaded earlier (Stacher7, yt-dlp, EternalTube) without downloading the video again — HTML, TIFF, `.info.json`, thumbnail and SHA-256 list next to the file, with the **print date**, the file date and the best format YouTube offers today. New prints never overwrite old ones.
- **Faster (1.1):** a preview in seconds from the channel's own search while the full list loads; quick refresh of new videos only; exact dates fetched in parallel.

## Usage

The easiest way is EternalTools (link above). From source: install [Python 3](https://www.python.org/downloads/) (“Add python.exe to PATH”) and FFmpeg (`winget install Gyan.FFmpeg`), then run `Iniciar_EternalTube.bat`. Use **Atualizar o yt-dlp** when YouTube changes something; **Instalar o Deno** if no JavaScript runtime is found.

Tests: `python -m unittest discover -s tests -t .` (offline; a fake yt-dlp plus one test with the real yt-dlp against a local server).

## Components

[yt-dlp](https://github.com/yt-dlp/yt-dlp) (Unlicense) · [FFmpeg](https://ffmpeg.org) (LGPL/GPL) · [Deno](https://deno.com) (MIT) · Qt/PySide6 (LGPL) · Pillow (MIT-CMU). EternalTube: MIT license.
