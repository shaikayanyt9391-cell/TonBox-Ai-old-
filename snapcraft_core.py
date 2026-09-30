"""SnapCraft core: High-speed engine with full DASH format unlocking (4K/2K/1080p/720p)."""
import os
import re
import time
import glob
import shutil
import requests
import yt_dlp

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
HAS_FFMPEG = shutil.which("ffmpeg") is not None


def is_youtube(url: str) -> bool:
    return bool(re.search(r"(youtube\.com|youtu\.be)", url, re.I))


def is_instagram(url: str) -> bool:
    return bool(re.search(r"instagram\.com", url, re.I))


def clean_url(url: str) -> str:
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


def _opts(client=None, use_cookies=True, fast=False, **extra):
    o = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 8 if fast else 18,
        "retries": 3,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 16,
        "buffersize": 1024 * 1024,
        "geo_bypass": True,
        "restrictfilenames": True,
        "remote_components": ["ejs:github"],
    }

    if fast:
        o.update({
            "extract_flat": False,
            "skip_download": True,
            # CRITICAL: Do NOT disable check_formats or DASH manifests, otherwise only 360p loads
            "youtube_include_dash_manifest": True,
            "youtube_include_hls_manifest": True,
        })

    for rt in ("deno", "node", "bun"):
        if shutil.which(rt):
            o["js_runtimes"] = {rt: {}}
            break

    if client:
        o["extractor_args"] = {"youtube": {"player_client": client}}

    if os.environ.get("SNAP_PROXY"):
        o["proxy"] = os.environ["SNAP_PROXY"]

    ck = _get_cookies()
    if use_cookies and ck:
        o["cookiefile"] = ck

    o.update(extra)
    return o


def extract(url: str):
    """Sub-second extractor unlocking all video qualities (2K, 1080p, 720p)."""
    target = clean_url(url)
    last_err = None

    if is_instagram(target):
        for use_ck in [True, False]:
            try:
                with yt_dlp.YoutubeDL(_opts(use_cookies=use_ck, fast=True)) as y:
                    info = y.extract_info(target, download=False)
                info["_url"] = target
                info["_use_cookies"] = use_ck
                info["_client"] = None
                return info
            except Exception as e:
                last_err = e
        raise RuntimeError(str(last_err))

    # Fast client priority for YouTube
    clients_to_try = [["android_vr"], ["web"], ["tv"]]
    for c in clients_to_try:
        try:
            with yt_dlp.YoutubeDL(_opts(client=c, use_cookies=False, fast=True)) as y:
                info = y.extract_info(target, download=False)
            info["_url"] = target
            info["_use_cookies"] = False
            info["_client"] = c
            return info
        except Exception as e:
            last_err = e

    # Fallback to cookies if client requires sign-in
    if _get_cookies():
        try:
            with yt_dlp.YoutubeDL(_opts(client=["web"], use_cookies=True, fast=True)) as y:
                info = y.extract_info(target, download=False)
            info["_url"] = target
            info["_use_cookies"] = True
            info["_client"] = ["web"]
            return info
        except Exception as e:
            last_err = e

    raise RuntimeError(str(last_err)[:250] if last_err else "Extraction failed.")


def get_video_qualities(info):
    """Extracts only video resolutions: 4K, 2K, 1080p, 720p, 480p, 360p."""
    fm = info.get("formats") or []
    # Grab all heights from streams with video codec
    heights = sorted({f["height"] for f in fm if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)

    opts = []
    for h in heights:
        if h >= 2160:
            opts.append(f"4K Ultra HD ({h}p)")
        elif h >= 1440:
            opts.append(f"2K Quad HD ({h}p)")
        elif h >= 1080:
            opts.append(f"1080p Full HD")
        elif h >= 720:
            opts.append(f"720p HD")
        elif h >= 480:
            opts.append(f"480p SD")
        elif h >= 360:
            opts.append(f"360p")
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

    # Include yt-dlp thumbnails sorted by width/preference
    th = sorted(info.get("thumbnails") or [], key=lambda t: (t.get("preference") or 0, t.get("width") or 0), reverse=True)
    urls += [t["url"] for t in th if t.get("url")] + ([info["thumbnail"]] if info.get("thumbnail") else [])

    for u in urls:
        try:
            r = requests.get(u, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            if r.ok and len(r.content) > 1500:
                p = os.path.join(job, f"{info.get('id', 'thumb')}_maxres.jpg")
                with open(p, "wb") as f:
                    f.write(r.content)
                return p
        except Exception:
            continue
    raise RuntimeError("High quality thumbnail not found.")


def download_audio(info):
    """Direct 320kbps MP3 extraction."""
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    url = info.get("_url") or info.get("webpage_url")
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

    with yt_dlp.YoutubeDL(_opts(client=info.get("_client"), use_cookies=info.get("_use_cookies", True), **extra)) as y:
        y.download([url])

    files = [f for f in glob.glob(os.path.join(job, "*")) if not f.endswith((".part", ".ytdl"))]
    if files:
        return max(files, key=os.path.getsize)
    raise RuntimeError("Audio download failed.")


def download_video(info, quality_str):
    """Merges best video of requested height (2K/1080p/720p) with highest bitrate audio."""
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    url = info.get("_url") or info.get("webpage_url")
    m = re.search(r"(\d+)p", quality_str)
    h = m.group(1) if m else None
    cap = f"[height<={h}]" if h else ""

    extra = {"outtmpl": os.path.join(job, "%(title).60B_%(resolution)s.%(ext)s")}
    if HAS_FFMPEG:
        extra["format"] = f"bv*{cap}[ext=mp4]+ba[ext=m4a]/bv*{cap}+ba/b{cap}/best"
        extra["merge_output_format"] = "mp4"
        extra["postprocessor_args"] = ["-preset", "ultrafast"]
    else:
        extra["format"] = f"b{cap}[ext=mp4]/b{cap}/best"

    with yt_dlp.YoutubeDL(_opts(client=info.get("_client"), use_cookies=info.get("_use_cookies", True), **extra)) as y:
        y.download([url])

    files = [f for f in glob.glob(os.path.join(job, "*")) if not f.endswith((".part", ".ytdl"))]
    if files:
        return max(files, key=os.path.getsize)
    raise RuntimeError("Video download failed.")


def cleanup(max_age=1200):
    now = time.time()
    for d in glob.glob(os.path.join(DOWNLOAD_DIR, "*")):
        if os.path.isdir(d) and now - os.path.getmtime(d) > max_age:
            shutil.rmtree(d, ignore_errors=True)
