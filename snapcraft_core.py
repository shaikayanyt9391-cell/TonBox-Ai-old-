import os
import re
import time
import glob
import urllib.parse
import requests
import yt_dlp
import streamlit as st

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def clean_video_url(raw_url: str) -> str:
    """Strips playlist and tracking parameters to prevent timeout errors and playlist bulk parsing."""
    if not raw_url:
        return ""
    url = raw_url.strip()
    if "youtube.com/watch" in url:
        parsed = urllib.parse.urlparse(url)
        params = urllib.parse.parse_qs(parsed.query)
        if "v" in params and params["v"]:
            return f"https://www.youtube.com/watch?v={params['v'][0]}"
    if "youtu.be/" in url:
        parsed = urllib.parse.urlparse(url)
        video_id = parsed.path.lstrip("/").split("/")[0].split("?")[0]
        if video_id:
            return f"https://www.youtube.com/watch?v={video_id}"
    if "youtube.com/shorts/" in url:
        parsed = urllib.parse.urlparse(url)
        video_id = parsed.path.split("/shorts/")[-1].split("/")[0].split("?")[0]
        if video_id:
            return f"https://www.youtube.com/watch?v={video_id}"
    if "instagram.com" in url:
        match = re.search(r"(https?://(?:www\.)?instagram\.com/(?:reel|p|tv)/[a-zA-Z0-9_-]+)", url)
        if match:
            return match.group(1)
    return url


def get_base_ydl_opts():
    """Returns resilient extraction options for cloud server environments."""
    cookie_file = "cookies.txt" if os.path.exists("cookies.txt") else None
    return {
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 30,
        "extractor_retries": 3,
        "noplaylist": True,
        "cookiefile": cookie_file,
        "http_headers": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/128.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        },
        "extractor_args": {
            "youtube": {
                "player_client": ["mweb", "tv_embedded", "web"],
            }
        },
    }


@st.cache_data(ttl=3600, max_entries=300, show_spinner=False)
def extract(url: str) -> dict:
    """
    Extracts and caches media metadata without downloading files.
    Cached for 1 hour to eliminate redundant external calls to YouTube.
    """
    cleaned_url = clean_video_url(url)
    opts = get_base_ydl_opts()
    opts["skip_download"] = True

    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(cleaned_url, download=False)
        
        # Return a trimmed schema to keep memory utilization tiny
        return {
            "id": info.get("id"),
            "title": info.get("title", "video"),
            "duration": info.get("duration", 0),
            "thumbnail": info.get("thumbnail"),
            "webpage_url": info.get("webpage_url") or cleaned_url,
            "formats": [
                {
                    "format_id": f.get("format_id"),
                    "ext": f.get("ext"),
                    "height": f.get("height"),
                    "vcodec": f.get("vcodec", "none"),
                    "acodec": f.get("acodec", "none"),
                }
                for f in info.get("formats", [])
                if f.get("acodec") != "none" or f.get("vcodec") != "none"
            ],
        }


def get_video_qualities(info: dict) -> list:
    """Scans formats and returns available video resolutions."""
    formats = info.get("formats", [])
    available_heights = set()

    for f in formats:
        h = f.get("height")
        vcodec = f.get("vcodec", "none")
        if h and vcodec != "none":
            available_heights.add(h)

    standard_map = {
        2160: "4K (2160p)",
        1440: "2K (1440p)",
        1080: "Full HD (1080p)",
        720: "HD (720p)",
        480: "SD (480p)",
        360: "Low (360p)",
    }

    qualities = []
    for h in sorted(available_heights, reverse=True):
        label = standard_map.get(h, f"{h}p")
        if label not in qualities:
            qualities.append(label)

    return qualities if qualities else ["Auto Best Quality (MP4)"]


def _height_from_label(label: str) -> int:
    match = re.search(r"(\d+)p", label)
    return int(match.group(1)) if match else 1080


def download_video(info: dict, quality_label: str) -> str:
    """Downloads chosen video stream, merges best audio, and returns local file path."""
    cleanup(max_age_seconds=600)

    webpage_url = info.get("webpage_url") or f"https://www.youtube.com/watch?v={info.get('id')}"
    title = re.sub(r'[^A-Za-z0-9_\-\. ]', '_', info.get("title", "video"))[:50].strip()
    out_template = os.path.join(DOWNLOAD_DIR, f"{title}_{int(time.time())}.%(ext)s")

    opts = get_base_ydl_opts()

    if "Auto" in quality_label:
        format_selector = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
    else:
        target_h = _height_from_label(quality_label)
        format_selector = (
            f"bestvideo[height<={target_h}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={target_h}]+bestaudio/"
            f"best[height<={target_h}]/best"
        )

    opts.update({
        "format": format_selector,
        "outtmpl": out_template,
        "merge_output_format": "mp4",
    })

    with yt_dlp.YoutubeDL(opts) as ydl:
        meta = ydl.extract_info(webpage_url, download=True)
        filename = ydl.prepare_filename(meta)
        mp4_path = os.path.splitext(filename)[0] + ".mp4"
        if os.path.exists(mp4_path):
            return mp4_path
        if os.path.exists(filename):
            return filename

    matches = glob.glob(os.path.join(DOWNLOAD_DIR, f"{title}_*"))
    if matches:
        return matches[-1]

    raise RuntimeError("Failed to locate downloaded video output.")


def download_audio(info: dict) -> str:
    """Extracts and converts audio stream to a high-bitrate MP3."""
    cleanup(max_age_seconds=600)

    webpage_url = info.get("webpage_url") or f"https://www.youtube.com/watch?v={info.get('id')}"
    title = re.sub(r'[^A-Za-z0-9_\-\. ]', '_', info.get("title", "audio"))[:50].strip()
    out_template = os.path.join(DOWNLOAD_DIR, f"{title}_{int(time.time())}.%(ext)s")

    opts = get_base_ydl_opts()
    opts.update({
        "format": "bestaudio/best",
        "outtmpl": out_template,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "320",
        }],
    })

    with yt_dlp.YoutubeDL(opts) as ydl:
        meta = ydl.extract_info(webpage_url, download=True)
        filename = ydl.prepare_filename(meta)
        mp3_path = os.path.splitext(filename)[0] + ".mp3"
        if os.path.exists(mp3_path):
            return mp3_path

    matches = glob.glob(os.path.join(DOWNLOAD_DIR, f"{title}_*.mp3"))
    if matches:
        return matches[-1]

    raise RuntimeError("Failed to locate extracted MP3 audio.")


def download_thumbnail(info: dict) -> str:
    """Fetches the thumbnail image directly."""
    cleanup(max_age_seconds=600)
    thumb_url = info.get("thumbnail")
    if not thumb_url:
        raise ValueError("No thumbnail image found for this media.")

    title = re.sub(r'[^A-Za-z0-9_\-\. ]', '_', info.get("title", "thumbnail"))[:50].strip()
    out_file = os.path.join(DOWNLOAD_DIR, f"{title}_{int(time.time())}.jpg")

    resp = requests.get(thumb_url, timeout=20)
    resp.raise_for_status()

    with open(out_file, "wb") as f:
        f.write(resp.content)

    return out_file


def cleanup(max_age_seconds: int = 600):
    """Purges leftover media files older than 10 minutes to protect ephemeral disk quota."""
    now = time.time()
    for root, _, files in os.walk(DOWNLOAD_DIR):
        for file in files:
            path = os.path.join(root, file)
            try:
                if os.path.isfile(path) and (now - os.path.getmtime(path) > max_age_seconds):
                    os.remove(path)
            except Exception:
                pass
