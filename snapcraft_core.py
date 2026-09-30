"""SnapCraft core: Universal Downloader Engine with Auto-Sanitizing Links & Cloud Bypass."""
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

# Diverse client fallbacks to bypass datacenter IP restrictions
YT_FALLBACK_CLIENTS = [
    ["android"],
    ["web_safari"],
    ["tv"],
    ["ios"],
    ["mweb"]
]


def is_youtube(url: str) -> bool:
    return bool(re.search(r"(youtube\.com|youtu\.be)", url, re.I))


def is_instagram(url: str) -> bool:
    return bool(re.search(r"instagram\.com", url, re.I))


def clean_url(url: str) -> str:
    """Normalizes any YouTube share link, Short, or Instagram URL into canonical form."""
    if not url:
        return ""
    url = url.strip()

    # 1. YouTube share / short / watch links
    if is_youtube(url):
        # Extract the exact 11-character video ID
        m = re.search(r"(?:youtu\.be\/|shorts\/|watch\?v=|embed\/|v\/|live\/)([\w-]{11})", url)
        if m:
            return f"https://www.youtube.com/watch?v={m.group(1)}"
        # Clean generic query parameters
        return url.split("&si=")[0].split("?si=")[0]

    # 2. Instagram Reels, Posts, and Stories
    if is_instagram(url):
        # Strip all share trackers (?igsh=..., ?utm_source=...)
        return url.split("?")[0].rstrip("/") + "/"

    return url


def _get_cookies_path():
    for c in ("cookies.txt", "static/cookies.txt"):
        if os.path.exists(c) and os.path.getsize(c) > 0:
            return c
    return None


def _opts(client=None, use_cookies=True, fast_extract=False, **extra):
    o = {
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
        "socket_timeout": 10 if fast_extract else 20,
        "retries": 3,
        "fragment_retries": 5,
        "concurrent_fragment_downloads": 16,
        "buffersize": 1024 * 1024,
        "geo_bypass": True,
        "restrictfilenames": True,
        "remote_components": ["ejs:github"],
    }

    if fast_extract:
        o.update({
            "extract_flat": False,
            "skip_download": True,
            "youtube_include_dash_manifest": True,
            "youtube_include_hls_manifest": False,
        })

    # Pick JS runtime if present on Render
    for rt in ("deno", "node", "bun"):
        if shutil.which(rt):
            o["js_runtimes"] = {rt: {}}
            break

    if client:
        o["extractor_args"] = {"youtube": {"player_client": client}}

    if os.environ.get("SNAP_PROXY"):
        o["proxy"] = os.environ["SNAP_PROXY"]

    # Cookie injection
    c_path = _get_cookies_path()
    if use_cookies and c_path:
        o["cookiefile"] = c_path

    o.update(extra)
    return o


def _friendly(e):
    s = str(e)
    if "Video unavailable" in s:
        return "Video unavailable. The link may be private, age-restricted, or blocked by YouTube in this cloud region."
    if re.search(r"Sign in|confirm you.re not a bot", s, re.I):
        return "YouTube verification requested. Please try again or verify cookies."
    if re.search(r"login|rate-limit|Restricted|private", s, re.I):
        return "This media requires login or is private/region-restricted."
    if "Unsupported URL" in s:
        return "Unsupported link. Please paste a valid YouTube or Instagram URL."
    return s.replace("ERROR: ", "")[:250]


def extract(url: str):
    """Flash extraction with automatic fallback for shared, normal, and restricted links."""
    clean_target = clean_url(url)
    last_err = None

    # --- INSTAGRAM WORKFLOW ---
    if is_instagram(clean_target):
        # Instagram always performs best with cookies attached
        for use_ck in [True, False]:
            try:
                with yt_dlp.YoutubeDL(_opts(use_cookies=use_ck, fast_extract=True)) as y:
                    info = y.extract_info(clean_target, download=False)
                info["_url"] = clean_target
                info["_use_cookies"] = use_ck
                info["_client"] = None
                return info
            except Exception as e:
                last_err = e
        raise RuntimeError(_friendly(last_err))

    # --- YOUTUBE WORKFLOW ---
    # Attempt 1: Anonymous mobile & TV extraction (bypasses account cookie blocks on cloud servers)
    for client in [["android"], ["web_safari"], ["tv"]]:
        try:
            with yt_dlp.YoutubeDL(_opts(client=client, use_cookies=False, fast_extract=True)) as y:
                info = y.extract_info(clean_target, download=False)
            info["_url"] = clean_target
            info["_use_cookies"] = False
            info["_client"] = client
            return info
        except Exception as e:
            last_err = e

    # Attempt 2: Extraction with authenticated cookies if anonymous mode is blocked
    if _get_cookies_path():
        for client in [["android"], ["tv"], None]:
            try:
                with yt_dlp.YoutubeDL(_opts(client=client, use_cookies=True, fast_extract=True)) as y:
                    info = y.extract_info(clean_target, download=False)
                info["_url"] = clean_target
                info["_use_cookies"] = True
                info["_client"] = client
                return info
            except Exception as e:
                last_err = e

    raise RuntimeError(_friendly(last_err))


def quality_options(info):
    """Identifies all video resolutions (4K down to 360p) and audio options."""
    fm = info.get("formats") or []
    hs = sorted({f["height"] for f in fm if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)

    opts = []
    for h in hs:
        if h >= 2160:
            opts.append(f"Video 4K ({h}p Ultra HD)")
        elif h >= 1440:
            opts.append(f"Video 2K ({h}p QHD)")
        elif h >= 1080:
            opts.append(f"Video 1080p Full HD")
        elif h >= 720:
            opts.append(f"Video 720p HD")
        elif h >= 480:
            opts.append(f"Video {h}p SD")
        else:
            opts.append(f"Video {h}p")

    seen = set()
    cleaned_opts = [x for x in opts if not (x in seen or seen.add(x))]

    if not cleaned_opts and fm:
        cleaned_opts = ["Video Best Available"]

    cleaned_opts += ["Audio MP3 (320kbps High Quality)", "Thumbnail (HD Image)"]
    if not fm:
        cleaned_opts = ["Photo (Original Quality)", "Thumbnail (HD Image)"]

    return cleaned_opts


def _thumb(info, job):
    urls = []
    if is_youtube(info.get("webpage_url", "")) or info.get("extractor", "").startswith("youtube"):
        vid = info.get("id")
        if vid:
            urls += [f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg", f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"]
    
    th = sorted(info.get("thumbnails") or [], key=lambda t: (t.get("preference") or 0, t.get("width") or 0), reverse=True)
    urls += [t["url"] for t in th if t.get("url")] + ([info["thumbnail"]] if info.get("thumbnail") else [])

    for u in urls:
        try:
            r = requests.get(u, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
            if r.ok and len(r.content) > 1500:
                ext = "png" if "png" in r.headers.get("content-type", "") else "jpg"
                p = os.path.join(job, f"thumbnail.{ext}")
                with open(p, "wb") as f:
                    f.write(r.content)
                return p
        except Exception:
            continue
    raise RuntimeError("Thumbnail unavailable.")


def download(info, choice, hook=None):
    """Executes high-speed multi-threaded download."""
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job, exist_ok=True)

    if "Thumbnail" in choice:
        return _thumb(info, job)

    url = info.get("_url") or info.get("webpage_url")
    tmpl = os.path.join(job, "%(title).70B_%(id)s.%(ext)s")
    extra = {"outtmpl": tmpl}

    if hook:
        extra["progress_hooks"] = [hook]

    if "Audio" in choice:
        extra["format"] = "bestaudio/best"
        if HAS_FFMPEG:
            extra["postprocessors"] = [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "320"
            }]
    elif "Photo" in choice:
        extra["format"] = "best"
    else:
        m = re.search(r"(\d+)p", choice)
        h = m.group(1) if m else None
        cap = f"[height<={h}]" if h else ""

        if HAS_FFMPEG:
            extra["format"] = f"bv*{cap}[ext=mp4]+ba[ext=m4a]/bv*{cap}+ba/b{cap}/best"
            extra["merge_output_format"] = "mp4"
            extra["postprocessor_args"] = ["-preset", "ultrafast"]
        else:
            extra["format"] = f"b{cap}[ext=mp4]/b{cap}/best"

    client = info.get("_client")
    use_cookies = info.get("_use_cookies", True)

    try:
        with yt_dlp.YoutubeDL(_opts(client=client, use_cookies=use_cookies, fast_extract=False, **extra)) as y:
            y.download([url])
        files = [f for f in glob.glob(os.path.join(job, "*")) if not f.endswith((".part", ".ytdl"))]
        if files:
            return max(files, key=os.path.getsize)
    except Exception as e:
        raise RuntimeError(_friendly(e))


def cleanup(max_age=1200):
    now = time.time()
    for d in glob.glob(os.path.join(DOWNLOAD_DIR, "*")):
        if os.path.isdir(d) and now - os.path.getmtime(d) > max_age:
            shutil.rmtree(d, ignore_errors=True)
