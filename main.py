"""MVP pipeline: TikTok URL -> audio extraction -> local transcript."""

import argparse
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from faster_whisper import WhisperModel
from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError

load_dotenv()

DEFAULT_MODEL_SIZE = "small"
DEFAULT_OUTPUT_DIR = Path("outputs")
PREVIEW_CHARS = 280
DEFAULT_LANGUAGE = "en"


def sanitize_name(raw: str) -> str:
    cleaned = re.sub(r"[^\w\-.]", "_", raw.strip())
    return cleaned or "tiktok_video"


def download_tiktok_audio(url: str, output_dir: Path) -> tuple[Path, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    outtmpl = str(output_dir / "%(id)s.%(ext)s")

    ydl_opts = {
        "quiet": True,
        "noprogress": True,
        "format": "bestaudio/best",
        "outtmpl": outtmpl,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }
        ],
    }

    try:
        with YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
    except DownloadError as err:
        raise RuntimeError(f"Audio download failed for URL: {url}\nReason: {err}") from err

    if not info:
        raise RuntimeError("Audio download failed: no media metadata returned.")

    video_id = str(info.get("id") or "tiktok_video")
    requested_downloads = info.get("requested_downloads") or []
    if requested_downloads:
        audio_path = requested_downloads[0].get("filepath")
        if audio_path:
            path_obj = Path(audio_path)
            if path_obj.exists():
                return path_obj, video_id

    fallback_path = output_dir / f"{video_id}.mp3"
    if fallback_path.exists():
        return fallback_path, video_id

    raise RuntimeError("Audio extraction completed but output file was not found.")


def transcribe_audio(audio_path: Path, model_size: str, language: str | None) -> str:
    try:
        model = WhisperModel(model_size)
        transcribe_kwargs = {}
        if language:
            transcribe_kwargs["language"] = language
        segments, _info = model.transcribe(str(audio_path), **transcribe_kwargs)
    except Exception as err:  # noqa: BLE001
        raise RuntimeError(f"Transcription failed for '{audio_path}': {err}") from err

    text_chunks = [segment.text.strip() for segment in segments if segment.text.strip()]
    transcript = " ".join(text_chunks).strip()
    if not transcript:
        raise RuntimeError("Transcription returned empty output.")
    return transcript


def write_transcript(output_dir: Path, video_id: str, transcript: str) -> Path:
    safe_id = sanitize_name(video_id)
    transcript_path = output_dir / f"{safe_id}.txt"
    transcript_path.write_text(transcript + "\n", encoding="utf-8")
    return transcript_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Download TikTok audio with yt-dlp and transcribe it using faster-whisper.",
    )
    parser.add_argument(
        "url",
        nargs="?",
        default=os.environ.get("TIKTOK_URL"),
        help="TikTok URL (optional if TIKTOK_URL is set).",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("WHISPER_MODEL", DEFAULT_MODEL_SIZE),
        help=f"faster-whisper model size (default: {DEFAULT_MODEL_SIZE}).",
    )
    parser.add_argument(
        "--output-dir",
        default=os.environ.get("TRANSCRIPT_OUTPUT_DIR", str(DEFAULT_OUTPUT_DIR)),
        help=f"Directory for extracted audio and transcript (default: {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--language",
        default=os.environ.get("WHISPER_LANGUAGE", DEFAULT_LANGUAGE),
        help=(
            "Force language for transcription (default: en). "
            "Use 'auto' for language auto-detection."
        ),
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if not args.url:
        parser.error("Provide a TikTok URL as an argument or set TIKTOK_URL.")

    output_dir = Path(args.output_dir)

    try:
        print("Step 1/3: Downloading audio...")
        audio_path, video_id = download_tiktok_audio(args.url, output_dir)
        print(f"Audio saved: {audio_path}")

        print("Step 2/3: Transcribing audio...")
        language = None if str(args.language).strip().lower() == "auto" else str(args.language).strip()
        transcript = transcribe_audio(audio_path, args.model, language)

        print("Step 3/3: Writing transcript...")
        transcript_path = write_transcript(output_dir, video_id, transcript)
    except RuntimeError as err:
        print(str(err), file=sys.stderr)
        sys.exit(1)

    preview = transcript[:PREVIEW_CHARS]
    if len(transcript) > PREVIEW_CHARS:
        preview += "..."

    print(f"\nTranscript file: {transcript_path}")
    print(f"Transcript preview:\n{preview}")


if __name__ == "__main__":
    main()
