import os
import re
import shutil
import tempfile
import time
import glob
import urllib.parse
import requests
import yt_dlp
import streamlit as st

# Binaries installed by render-build.sh (deno, ffmpeg) live in ./bin
_BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin")
if os.path.isdir(_BIN):
    os.environ["PATH"] = _BIN + os.pathsep + os.environ.get("PATH", "")

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

def _cookie_source():
    """Render secret files live in the app folder (Python runtime) or /etc/secrets (Docker)."""
    for path in ("cookies.txt", "/etc/secrets/cookies.txt"):
        if os.path.exists(path) and os.path.getsize(path) > 20:
            return path
    return None


def is_cookie_active() -> bool:
    return _cookie_source() is not None

def clean_video_url(raw_url: str) -> str:
    """Extracts raw YouTube video ID cleanly to avoid tracking/playlist errors."""
    if not raw_url:
        return ""
    url = raw_url.strip()
    
    # Extract YouTube video ID directly
    yt_regex = r"(?:v=|\/shorts\/|youtu\.be\/|embed\/)([a-zA-Z0-9_-]{11})"
    match = re.search(yt_regex, url)
    if match:
        video_id = match.group(1)
        return f"https://www.youtube.com/watch?v={video_id}"
        
    # Instagram URLs
    if "instagram.com" in url:
        match_ig = re.search(r"(https?://(?:www\.)?instagram\.com/(?:reel|p|tv)/[a-zA-Z0-9_-]+)", url)
        if match_ig:
            return match_ig.group(1)
            
    return url

def get_base_ydl_opts(player_clients=None, use_cookies=True):
    """yt-dlp options. Do NOT force old player clients (android_music / tv_embedded
    no longer work and cause 'Failed to extract any player response')."""
    opts = {
        "quiet": True,
        "no_warnings": True,
        "socket_timeout": 30,
        "extractor_retries": 3,
        "noplaylist": True,
    }

    # YouTube now needs a JS runtime (with yt-dlp-ejs) to solve its challenges.
    runtimes = {name: {} for name in ("deno", "node") if shutil.which(name)}
    if runtimes:
        opts["js_runtimes"] = runtimes

    if player_clients:
        opts["extractor_args"] = {"youtube": {"player_client": player_clients}}

    if os.environ.get("YT_PROXY"):
        opts["proxy"] = os.environ["YT_PROXY"]

    if use_cookies and is_cookie_active():
        # yt-dlp rewrites its cookie file; Render secret files are read-only,
        # so always work on a private writable copy.
        try:
            fd, tmp = tempfile.mkstemp(suffix=".txt", prefix="ck_")
            os.close(fd)
            shutil.copyfile(_cookie_source(), tmp)
            opts["cookiefile"] = tmp
        except Exception:
            opts["cookiefile"] = _cookie_source()

    return opts


# (player clients, use cookies) - fastest / most likely first.
# android_vr needs no cookies, no PO token and no JS, so it is quickest.
CLIENT_ATTEMPTS = [
    (["android_vr"], False),
    (None, True),
    (["tv"], True),
    (["mweb"], True),
    (["web_safari"], True),
]


def _extract_info(url: str, download: bool = False, extra: dict = None):
    errors = []
    notes = []
    for clients, cookies in CLIENT_ATTEMPTS:
        opts = get_base_ydl_opts(clients, cookies)
        if extra:
            opts.update(extra)
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                return ydl, ydl.extract_info(url, download=download)
        except Exception as e:
            errors.append(e)
            clean = re.sub(r"\x1b\[[0-9;]*m", "", str(e)).replace("\n", " ")
            notes.append(f"[{','.join(clients) if clients else 'default'}{'+cookies' if cookies else ''}] {clean[:220]}")
            print(f"[snapcraft] clients={clients} cookies={cookies} failed: {clean[:300]}", flush=True)
    raise RuntimeError(" || ".join(notes))


def friendly_error(e: Exception) -> str:
    """Short hint + the real per-method errors, so you can see the cause on screen."""
    msg = re.sub(r"\x1b\[[0-9;]*m", "", str(e))
    low = msg.lower()
    if "sign in to confirm" in low or "not a bot" in low:
        hint = "YouTube is blocking this server's IP (bot check). Fresh cookies or a proxy (YT_PROXY) is needed."
    elif "player response" in low:
        hint = "YouTube refused every extraction method from this server."
    elif "private" in low or "unavailable" in low:
        hint = "This video is private or unavailable."
    else:
        hint = "Extraction failed."
    return f"{hint}\n\nDetails: {msg[:900]}"


@st.cache_data(ttl=3600, max_entries=300, show_spinner=False)
def extract(url: str) -> dict:
    cleaned_url = clean_video_url(url)
    _, info = _extract_info(cleaned_url, download=False, extra={"skip_download": True})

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
    cleanup(max_age_seconds=600)
    webpage_url = info.get("webpage_url") or f"https://www.youtube.com/watch?v={info.get('id')}"
    title = re.sub(r'[^A-Za-z0-9_\-\. ]', '_', info.get("title", "video"))[:50].strip()
    out_template = os.path.join(DOWNLOAD_DIR, f"{title}_{int(time.time())}.%(ext)s")

    if "Auto" in quality_label:
        format_selector = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best"
    else:
        target_h = _height_from_label(quality_label)
        format_selector = (
            f"bestvideo[height<={target_h}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={target_h}]+bestaudio/"
            f"best[height<={target_h}]/best"
        )

    opts_extra = ({
        "format": format_selector,
        "outtmpl": out_template,
        "merge_output_format": "mp4",
    })

    ydl, meta = _extract_info(webpage_url, download=True, extra=opts_extra)
    if True:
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
    cleanup(max_age_seconds=600)
    webpage_url = info.get("webpage_url") or f"https://www.youtube.com/watch?v={info.get('id')}"
    title = re.sub(r'[^A-Za-z0-9_\-\. ]', '_', info.get("title", "audio"))[:50].strip()
    out_template = os.path.join(DOWNLOAD_DIR, f"{title}_{int(time.time())}.%(ext)s")

    opts_extra = ({
        "format": "bestaudio/best",
        "outtmpl": out_template,
        "postprocessors": [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "320",
        }],
    })

    ydl, meta = _extract_info(webpage_url, download=True, extra=opts_extra)
    if True:
        filename = ydl.prepare_filename(meta)
        mp3_path = os.path.splitext(filename)[0] + ".mp3"
        if os.path.exists(mp3_path):
            return mp3_path

    matches = glob.glob(os.path.join(DOWNLOAD_DIR, f"{title}_*.mp3"))
    if matches:
        return matches[-1]
    raise RuntimeError("Failed to locate extracted MP3 audio.")

def download_thumbnail(info: dict) -> str:
    cleanup(max_age_seconds=600)
    thumb_url = info.get("thumbnail")
    if not thumb_url:
        raise ValueError("No thumbnail found.")

    title = re.sub(r'[^A-Za-z0-9_\-\. ]', '_', info.get("title", "thumbnail"))[:50].strip()
    out_file = os.path.join(DOWNLOAD_DIR, f"{title}_{int(time.time())}.jpg")
    resp = requests.get(thumb_url, timeout=20)
    resp.raise_for_status()
    with open(out_file, "wb") as f:
        f.write(resp.content)
    return out_file

def cleanup(max_age_seconds: int = 600):
    now = time.time()
    for root, _, files in os.walk(DOWNLOAD_DIR):
        for file in files:
            path = os.path.join(root, file)
            try:
                if os.path.isfile(path) and (now - os.path.getmtime(path) > max_age_seconds):
                    os.remove(path)
            except Exception:
                pass
