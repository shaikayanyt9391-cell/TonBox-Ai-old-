"""SnapCraft core: Aggressive single-pass TV client extractor to bypass 360p locks and timeouts."""
import os
import re
import copy
import time
import glob
import shutil
import yt_dlp
import requests

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
HAS_FFMPEG = shutil.which("ffmpeg") is not None

# In-memory result cache
_CACHE = {}

def clean_url(url: str) -> str:
    if not url: return ""
    url = url.strip()
    if "youtube.com" in url or "youtu.be" in url:
        m = re.search(r"(?:youtu\.be\/|shorts\/|watch\?v=|embed\/|v\/|live\/)([\w-]{11})", url)
        if m: return f"https://www.youtube.com/watch?v={m.group(1)}"
        return url.split("&si=")[0]
    return url.split("?")[0].rstrip("/") + "/"

def _get_cookies():
    for c in ("cookies.txt", "static/cookies.txt"):
        if os.path.exists(c) and os.path.getsize(c) > 0:
            return c
    return None

def _opts(fast=False, **extra):
    """Aggressive configuration forcing TV client to bypass 360p limits."""
    o = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 7 if fast else 30,  # 7-second strict timeout, no 70-second hanging
        "retries": 0 if fast else 3,
        # Force 'tv' then 'web'. Bypasses 'android' which locks datacenter IPs to 360p.
        "extractor_args": {"youtube": {"player_client": ["tv", "web"]}},
        "concurrent_fragment_downloads": 16,
        "geo_bypass": True,
    }
    
    if fast:
        o.update({
            "extract_flat": False,
            "skip_download": True,
            "check_formats": False,  # Skips URL validation to make extraction instant
            "youtube_include_dash_manifest": True, # Forces 1080p, 2K, 4K streams to load
        })

    if _get_cookies():
        o["cookiefile"] = _get_cookies()

    o.update(extra)
    return o

def extract(url: str):
    """Single-pass rapid extraction."""
    target = clean_url(url)
    
    # Return instantly if already analyzed
    if target in _CACHE and time.time() - _CACHE[target][0] < 600:
        return _CACHE[target][1]

    try:
        with yt_dlp.YoutubeDL(_opts(fast=True)) as ytdl:
            info = ytdl.extract_info(target, download=False)
            
        info["_url"] = target
        _CACHE[target] = (time.time(), info)
        return info
    except Exception as e:
        err_msg = str(e)
        if "Sign in" in err_msg:
            raise RuntimeError("YouTube blocked this datacenter IP. Try providing cookies.txt.")
        raise RuntimeError(f"Extraction failed: {err_msg[:200]}")

def get_video_qualities(info):
    """Extracts all video resolutions: 4K, 2K, 1080p, 720p, 480p, 360p."""
    fm = info.get("formats") or []
    heights = sorted({f["height"] for f in fm if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)

    opts = []
    for h in heights:
        if h >= 2160: opts.append(f"4K Ultra HD ({h}p)")
        elif h >= 1440: opts.append(f"2K Quad HD ({h}p)")
        elif h >= 1080: opts.append("1080p Full HD")
        elif h >= 720: opts.append("720p HD")
        elif h >= 480: opts.append("480p SD")
        elif h >= 360: opts.append("360p")
        else: opts.append(f"{h}p")

    seen = set()
    cleaned = [x for x in opts if not (x in seen or seen.add(x))]
    return cleaned if cleaned else ["Best Available MP4"]

def download_thumbnail(info):
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    urls = []
    vid = info.get("id")
    if vid and ("youtube" in info.get("extractor", "") or "youtu" in info.get("_url", "")):
        urls += [f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg", f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"]

    th = sorted(info.get("thumbnails") or [], key=lambda t: (t.get("preference") or 0, t.get("width") or 0), reverse=True)
    urls += [t["url"] for t in th if t.get("url")] + ([info.get("thumbnail")] if info.get("thumbnail") else [])

    for u in urls:
        try:
            r = requests.get(u, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
            if r.ok and len(r.content) > 1500:
                p = os.path.join(job, f"{vid or 'thumb'}_maxres.jpg")
                with open(p, "wb") as f:
                    f.write(r.content)
                return p
        except Exception:
            continue
    raise RuntimeError("High quality thumbnail not found.")

def _run_download(info, **extra):
    url = info.get("_url") or info.get("webpage_url")
    try:
        with yt_dlp.YoutubeDL(_opts(fast=False, **extra)) as y:
            y.process_ie_result(copy.deepcopy(info), download=True)
    except Exception:
        with yt_dlp.YoutubeDL(_opts(fast=False, **extra)) as y:
            y.download([url])

def _pick_output(job):
    files = [f for f in glob.glob(os.path.join(job, "*")) if not f.endswith((".part", ".ytdl"))]
    return max(files, key=os.path.getsize) if files else None

def download_audio(info):
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    extra = {"outtmpl": os.path.join(job, "%(title).60B_audio.%(ext)s"), "format": "bestaudio/best"}
    if HAS_FFMPEG:
        extra["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "320"}]

    _run_download(info, **extra)
    out = _pick_output(job)
    if out: return out
    raise RuntimeError("Audio download failed.")

def download_video(info, quality_str):
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    m = re.search(r"(\d+)p", quality_str)
    h = m.group(1) if m else None
    cap = f"[height<={h}]" if h else ""

    extra = {"outtmpl": os.path.join(job, "%(title).60B_%(resolution)s.%(ext)s")}
    if HAS_FFMPEG:
        extra["format"] = f"bv*{cap}[ext=mp4]+ba[ext=m4a]/bv*{cap}+ba/b{cap}/best"
        extra["merge_output_format"] = "mp4"
    else:
        extra["format"] = f"b{cap}[ext=mp4]/b{cap}/best"

    _run_download(info, **extra)
    out = _pick_output(job)
    if out: return out
    raise RuntimeError("Video download failed.")

AUDIO_LABEL = "Audio Only (MP3 320kbps)"
THUMB_LABEL = "HD Thumbnail (JPG)"

def quality_options(info):
    return get_video_qualities(info) + [AUDIO_LABEL, THUMB_LABEL]

def download(info, quality_str):
    if quality_str == AUDIO_LABEL: return download_audio(info)
    if quality_str == THUMB_LABEL: return download_thumbnail(info)
    return download_video(info, quality_str)

def cleanup(max_age=1200):
    now = time.time()
    for d in glob.glob(os.path.join(DOWNLOAD_DIR, "*")):
        if os.path.isdir(d) and now - os.path.getmtime(d) > max_age:
            shutil.rmtree(d, ignore_errors=True)
