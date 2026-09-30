"""SnapCraft core: 1-Second Analysis + Full 4K/2K/1080p Resolution Unlock."""
import os
import re
import copy
import time
import glob
import shutil
import requests
import yt_dlp

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
HAS_FFMPEG = shutil.which("ffmpeg") is not None

JS_RUNTIME = next((rt for rt in ("deno", "node", "bun") if shutil.which(rt)), None)

# In-memory result cache for instant reloading
_CACHE = {}
_CACHE_TTL = 600
_CACHE_MAX = 60

def _cache_get(key):
    hit = _CACHE.get(key)
    if hit and time.time() - hit[0] < _CACHE_TTL:
        return hit[1]
    _CACHE.pop(key, None)
    return None

def _cache_put(key, info):
    if len(_CACHE) >= _CACHE_MAX:
        _CACHE.pop(min(_CACHE, key=lambda k: _CACHE[k][0]), None)
    _CACHE[key] = (time.time(), info)

def is_youtube(url: str) -> bool:
    return bool(re.search(r"(youtube\.com|youtu\.be)", url, re.I))

def is_instagram(url: str) -> bool:
    return bool(re.search(r"instagram\.com", url, re.I))

def clean_url(url: str) -> str:
    """Strips tracker tags (?si=) to prevent 'Video Unavailable' on share links."""
    if not url:
        return ""
    url = url.strip()
    if is_youtube(url):
        m = re.search(r"(?:youtu\.be\/|shorts\/|watch\?v=|embed\/|v\/|live\/)([\w-]{11})", url)
        if m:
            return f"https://www.youtube.com/watch?v={m.group(1)}"
        return url.split("&si=")[0].split("?si=")[0]
    if is_instagram(url):
        return url.split("?")[0].rstrip("/") + "/"
    return url

def _get_cookies():
    for c in ("cookies.txt", "static/cookies.txt"):
        if os.path.exists(c) and os.path.getsize(c) > 0:
            return c
    return None

def _needs_js(client):
    return (not client) or any(c in ("web", "tv", "mweb", "web_safari") for c in client)

def _opts(client=None, use_cookies=True, fast=False, **extra):
    o = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 8 if fast else 15,
        "retries": 1 if fast else 3,
        "extractor_retries": 1 if fast else 3,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 16,
        "buffersize": 1024 * 1024,
        "geo_bypass": True,
        "restrictfilenames": True,
    }

    if fast:
        o.update({
            "extract_flat": False,
            "skip_download": True,
            # CRITICAL SPEED FIX: Stops yt-dlp from verifying 30+ URLs one by one (cuts 40+ seconds of lag)
            "check_formats": False,
            # CRITICAL QUALITY FIX: Forces YouTube to send 720p, 1080p, 2K, and 4K streams
            "youtube_include_dash_manifest": True,
        })

    if client:
        o["extractor_args"] = {"youtube": {"player_client": client}}

    if _needs_js(client):
        o["remote_components"] = ["ejs:github"]
        if JS_RUNTIME:
            o["js_runtimes"] = {JS_RUNTIME: {}}

    if os.environ.get("SNAP_PROXY"):
        o["proxy"] = os.environ["SNAP_PROXY"]

    ck = _get_cookies()
    if use_cookies and ck:
        o["cookiefile"] = ck

    o.update(extra)
    return o

def extract(url: str):
    """Sub-3 second extractor fetching all qualities without format pinging."""
    t0 = time.time()
    target = clean_url(url)

    cached = _cache_get(target)
    if cached is not None:
        return cached

    last_err = None
    
    # Internal fallback array: Android fetches formats fastest, falling back to iOS/TV if blocked
    fast_clients = ["android", "ios", "tv", "web"]

    # PASS 1: Anonymous fetch (Fastest, avoids cookie bot-checks)
    try:
        with yt_dlp.YoutubeDL(_opts(client=fast_clients, use_cookies=False, fast=True)) as y:
            info = y.extract_info(target, download=False)
        info["_url"] = target
        info["_use_cookies"] = False
        info["_client"] = fast_clients
        info["_took"] = round(time.time() - t0, 2)
        _cache_put(target, info)
        return info
    except Exception as e:
        last_err = e

    # PASS 2: Cookie fetch (Only triggered if video is age-restricted or private)
    if _get_cookies():
        try:
            with yt_dlp.YoutubeDL(_opts(client=fast_clients, use_cookies=True, fast=True)) as y:
                info = y.extract_info(target, download=False)
            info["_url"] = target
            info["_use_cookies"] = True
            info["_client"] = fast_clients
            info["_took"] = round(time.time() - t0, 2)
            _cache_put(target, info)
            return info
        except Exception as e:
            last_err = e

    raise RuntimeError(str(last_err)[:250] if last_err else "Extraction failed. Invalid link or IP blocked.")

def get_video_qualities(info):
    """Parses and formats available resolutions from highest to lowest."""
    fm = info.get("formats") or []
    heights = sorted({f["height"] for f in fm if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)

    opts = []
    for h in heights:
        if h >= 2160:
            opts.append(f"4K Ultra HD ({h}p)")
        elif h >= 1440:
            opts.append(f"2K Quad HD ({h}p)")
        elif h >= 1080:
            opts.append("1080p Full HD")
        elif h >= 720:
            opts.append("720p HD")
        elif h >= 480:
            opts.append("480p SD")
        elif h >= 360:
            opts.append("360p")
        else:
            opts.append(f"{h}p")

    seen = set()
    cleaned = [x for x in opts if not (x in seen or seen.add(x))]
    return cleaned if cleaned else ["Best Available MP4"]

def download_thumbnail(info):
    """Fetches the highest possible Ultra-HD/MaxRes thumbnail directly."""
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    urls = []
    if is_youtube(info.get("_url", "")) or is_youtube(info.get("webpage_url", "")):
        vid = info.get("id")
        if vid:
            urls += [
                f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg",
                f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
            ]

    th = sorted(info.get("thumbnails") or [], key=lambda t: (t.get("preference") or 0, t.get("width") or 0), reverse=True)
    urls += [t["url"] for t in th if t.get("url")] + ([info["thumbnail"]] if info.get("thumbnail") else [])

    for u in urls:
        try:
            r = requests.get(u, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
            if r.ok and len(r.content) > 1500:
                p = os.path.join(job, f"{info.get('id', 'thumb')}_maxres.jpg")
                with open(p, "wb") as f:
                    f.write(r.content)
                return p
        except Exception:
            continue
    raise RuntimeError("High quality thumbnail not found.")

def _run_download(info, **extra):
    url = info.get("_url") or info.get("webpage_url")
    client = info.get("_client")
    use_ck = info.get("_use_cookies", True)
    try:
        with yt_dlp.YoutubeDL(_opts(client=client, use_cookies=use_ck, **extra)) as y:
            y.process_ie_result(copy.deepcopy(info), download=True)
    except Exception:
        with yt_dlp.YoutubeDL(_opts(client=client, use_cookies=use_ck, **extra)) as y:
            y.download([url])

def _pick_output(job):
    files = [f for f in glob.glob(os.path.join(job, "*")) if not f.endswith((".part", ".ytdl"))]
    return max(files, key=os.path.getsize) if files else None

def download_audio(info):
    """Direct 320kbps MP3 extraction."""
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    extra = {
        "outtmpl": os.path.join(job, "%(title).60B_audio.%(ext)s"),
        "format": "bestaudio/best"
    }
    if HAS_FFMPEG:
        extra["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "320"
        }]

    _run_download(info, **extra)
    out = _pick_output(job)
    if out:
        return out
    raise RuntimeError("Audio download failed.")

def download_video(info, quality_str):
    """Merges best video of requested height (4K/2K/1080p/720p) with highest bitrate audio."""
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
    if out:
        return out
    raise RuntimeError("Video download failed.")

AUDIO_LABEL = "Audio Only (MP3 320kbps)"
THUMB_LABEL = "HD Thumbnail (JPG)"

def quality_options(info):
    return get_video_qualities(info) + [AUDIO_LABEL, THUMB_LABEL]

def download(info, quality_str):
    if quality_str == AUDIO_LABEL:
        return download_audio(info)
    if quality_str == THUMB_LABEL:
        return download_thumbnail(info)
    return download_video(info, quality_str)

def cleanup(max_age=1200):
    now = time.time()
    for d in glob.glob(os.path.join(DOWNLOAD_DIR, "*")):
        if os.path.isdir(d) and now - os.path.getmtime(d) > max_age:
            shutil.rmtree(d, ignore_errors=True)
