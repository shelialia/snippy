#!/usr/bin/env python3
"""YouTube URL tester — fetches video metadata and transcript."""

import os
import re
import sys
import requests
from dotenv import load_dotenv
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, TranscriptsDisabled, VideoUnavailable

load_dotenv()
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
YOUTUBE_API_URL = "https://www.googleapis.com/youtube/v3/videos"

_ytt = YouTubeTranscriptApi()


def extract_video_id(url: str) -> str | None:
    patterns = [
        r"(?:youtube\.com/watch\?.*v=)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/shorts/)([A-Za-z0-9_-]{11})",
        r"(?:youtu\.be/)([A-Za-z0-9_-]{11})",
        r"(?:youtube\.com/embed/)([A-Za-z0-9_-]{11})",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def fetch_metadata(video_id: str) -> dict:
    """Fetch title, description, tags, channel, and stats via YouTube Data API v3."""
    resp = requests.get(YOUTUBE_API_URL, params={
        "part": "snippet,statistics",
        "id": video_id,
        "key": YOUTUBE_API_KEY,
    })
    resp.raise_for_status()
    items = resp.json().get("items", [])
    if not items:
        raise ValueError("Video not found or API key invalid")

    snippet = items[0]["snippet"]
    stats = items[0].get("statistics", {})
    return {
        "title": snippet.get("title", "N/A"),
        "channel": snippet.get("channelTitle", "N/A"),
        "published": snippet.get("publishedAt", "N/A")[:10],
        "description": snippet.get("description", "").strip(),
        "tags": snippet.get("tags", []),
        "views": stats.get("viewCount", "N/A"),
        "likes": stats.get("likeCount", "N/A"),
    }


def fetch_transcript(video_id: str) -> dict:
    """Fetch transcript, preferring manual captions over auto-generated."""
    transcript_list = _ytt.list(video_id)
    all_codes = [t.language_code for t in transcript_list]

    try:
        transcript = transcript_list.find_manually_created_transcript(all_codes)
        source = "manual"
    except NoTranscriptFound:
        transcript = transcript_list.find_generated_transcript(all_codes)
        source = "auto-generated"

    snippets = list(transcript.fetch())
    total_duration = snippets[-1].start + snippets[-1].duration if snippets else 0
    full_text = " ".join(s.text for s in snippets)

    return {
        "source": source,
        "language": transcript.language,
        "language_code": transcript.language_code,
        "duration_seconds": round(total_duration),
        "segment_count": len(snippets),
        "full_text": full_text,
    }


def test_url(url: str) -> None:
    print(f"\n{'='*60}")
    print(f"URL: {url}")
    print("-" * 60)

    video_id = extract_video_id(url)
    if not video_id:
        print("  Status  : ERROR")
        print("  Reason  : Could not extract a valid video ID from URL")
        return

    print(f"  Video ID: {video_id}")

    # --- Metadata ---
    if YOUTUBE_API_KEY:
        try:
            meta = fetch_metadata(video_id)
            print(f"  Title   : {meta['title']}")
            print(f"  Channel : {meta['channel']}")
            print(f"  Published: {meta['published']}")
            print(f"  Views   : {int(meta['views']):,}" if meta['views'] != 'N/A' else f"  Views   : N/A")
            print(f"  Likes   : {int(meta['likes']):,}" if meta['likes'] != 'N/A' else f"  Likes   : N/A")
            print(f"  Tags    : {', '.join(meta['tags'][:5]) or 'None'}")
            print(f"  Description:\n{meta['description'] or '(no description)'}")
        except Exception as e:
            print(f"  Metadata: ERROR — {e}")
    else:
        print("  Metadata: SKIPPED (no YOUTUBE_API_KEY in .env)")

    # --- Transcript ---
    print()
    try:
        info = fetch_transcript(video_id)
        print(f"  Transcript ({info['source']}, {info['language']}, {info['duration_seconds']}s, {info['segment_count']} segments):")
        print(info['full_text'])
    except TranscriptsDisabled:
        print("  Transcript: ERROR — captions are disabled for this video")
    except NoTranscriptFound:
        print("  Transcript: ERROR — no transcript found in any language")
    except VideoUnavailable:
        print("  Transcript: ERROR — video is unavailable or private")
    except Exception as e:
        print(f"  Transcript: ERROR — {e}")


TEST_URLS = [
    "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://www.youtube.com/shorts/lkg4HB_723Q",
    "https://youtube.com/bad-url",
]

if __name__ == "__main__":
    urls = sys.argv[1:] if len(sys.argv) > 1 else TEST_URLS
    print("YouTube Tester")
    for url in urls:
        test_url(url)
    print(f"\n{'='*60}")
