# Snippy: TikTok Audio -> Transcript (MVP)

Simple Python pipeline that:
- downloads TikTok audio with `yt-dlp`
- transcribes it locally with `faster-whisper`
- saves transcript text to `outputs/<video_id>.txt`

## Prerequisites

- Python `3.13+`
- `ffmpeg` and `ffprobe` available in PATH
- Internet connection (for TikTok fetch and first Whisper model download)

## 1) Install `ffmpeg` (Windows)

PowerShell:

```powershell
winget install --id Gyan.FFmpeg --exact
```

Restart terminal, then verify:

```powershell
ffmpeg -version
ffprobe -version
```

If these commands fail, install did not add PATH correctly. Reopen terminal or add the `ffmpeg\bin` folder to PATH manually.

## 2) Create and activate a virtual environment

### Option A: `uv` (recommended)

```powershell
uv venv
.venv\Scripts\activate
```

### Option B: built-in `venv`

```powershell
python -m venv .venv
.venv\Scripts\activate
```

## 3) Install project dependencies

From project root:

```powershell
pip install -e .
```

## 4) Run the pipeline

Basic:

```powershell
python main.py "https://www.tiktok.com/@user/video/1234567890"
```

With explicit options:

```powershell
python main.py "https://www.tiktok.com/@user/video/1234567890" --model small --language en --output-dir outputs
```

## Environment variables (optional)

You can set these in `.env`:

```env
TIKTOK_URL=
WHISPER_MODEL=small
WHISPER_LANGUAGE=en
TRANSCRIPT_OUTPUT_DIR=outputs
```

Notes:
- `WHISPER_LANGUAGE=en` is recommended for English clips.
- Use `WHISPER_LANGUAGE=auto` if you want language auto-detection.

## Output

For a TikTok video id like `7631179647870340372`, the pipeline writes:

- audio: `outputs/7631179647870340372.mp3`
- transcript: `outputs/7631179647870340372.txt`

The script also prints a short transcript preview to terminal.

## Troubleshooting

- **`ffprobe and ffmpeg not found`**
  - Install ffmpeg, reopen terminal, re-check `ffmpeg -version` and `ffprobe -version`.
- **Wrong language transcript**
  - Force language: `--language en` (or set `WHISPER_LANGUAGE=en`).
- **TikTok extraction fails**
  - Some videos are region-restricted or removed; try another public URL.
- **First run is slow**
  - `faster-whisper` downloads model files on first use.
