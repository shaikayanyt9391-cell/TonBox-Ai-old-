"""SnapCraft core: robust yt-dlp backend for YouTube / Instagram (UI-free).

Usage in app.py:
    from snapcraft_core import extract, quality_options, download
"""
import os, re, time, glob, shutil, requests
import yt_dlp

DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
HAS_FFMPEG = shutil.which("ffmpeg") is not None

# YouTube clients tried in order until one works (fixes "Failed to extract any player response")
YT_CLIENTS = [None, ["tv", "web_safari"], ["android_vr"], ["mweb"], ["ios"], ["web_embedded"]]


def is_youtube(url):
    return bool(re.search(r"(youtube\.com|youtu\.be)", url, re.I))


def clean_url(url):
    url = url.strip()
    m = re.search(r"(?:youtu\.be/|shorts/|v=)([\w-]{11})", url)
    if m and is_youtube(url):
        return f"https://www.youtube.com/watch?v={m.group(1)}"
    return url.split("&si=")[0]


def _opts(client=None, **extra):
    o = {
        "quiet": True, "no_warnings": True, "noplaylist": True,
        "socket_timeout": 20, "retries": 5, "fragment_retries": 5,
        "concurrent_fragment_downloads": 8, "geo_bypass": True,
        "restrictfilenames": True, "remote_components": ["ejs:github"],
    }
    for rt in ("deno", "node", "bun"):          # JS runtime needed by YouTube signatures
        if shutil.which(rt):
            o["js_runtimes"] = {rt: {}}
            break
    if client:
        o["extractor_args"] = {"youtube": {"player_client": client}}
    if os.environ.get("SNAP_PROXY"):            # optional residential proxy
        o["proxy"] = os.environ["SNAP_PROXY"]
    for c in ("cookies.txt", "static/cookies.txt"):
        if os.path.exists(c):
            o["cookiefile"] = c
            break
    o.update(extra)
    return o


def _friendly(e):
    s = str(e)
    if re.search(r"Sign in|confirm you.re not a bot|cookies", s, re.I):
        return "YouTube is blocking this server. Add a fresh cookies.txt (or set SNAP_PROXY)."
    if re.search(r"login|rate-limit|Restricted|private", s, re.I):
        return "This post is private/login-only. Add Instagram cookies.txt, or use a public link."
    if "Unsupported URL" in s:
        return "Unsupported link. Paste a YouTube or Instagram URL."
    return s.replace("ERROR: ", "")[:300]


def extract(url):
    """Returns info dict (fallbacks across clients). Raises RuntimeError with a readable message."""
    url = clean_url(url)
    tries = YT_CLIENTS if is_youtube(url) else [None]
    last = None
    for c in tries:
        try:
            with yt_dlp.YoutubeDL(_opts(c)) as y:
                info = y.extract_info(url, download=False)
            info["_client"], info["_url"] = c, url
            return info
        except Exception as e:
            last = e
    raise RuntimeError(_friendly(last))


def items(info):
    """Carousels / multi-item posts -> list of entries; single -> [info]."""
    return [e for e in info["entries"] if e] if info.get("entries") else [info]


def quality_options(info):
    """Labels for the quality dropdown."""
    fm = info.get("formats") or []
    hs = sorted({f["height"] for f in fm if f.get("height") and f.get("vcodec") not in (None, "none")}, reverse=True)
    opts = [f"Video {h}p" for h in hs] or (["Video Best"] if fm else [])
    opts += ["Audio MP3", "Thumbnail"]
    if not fm:  # image-only post
        opts = ["Photo (original)", "Thumbnail"]
    return opts


def _thumb(info, job):
    urls = []
    if is_youtube(info.get("webpage_url", "")) or info.get("extractor", "").startswith("youtube"):
        vid = info["id"]
        urls += [f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg", f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"]
    th = sorted(info.get("thumbnails") or [], key=lambda t: (t.get("preference") or 0, t.get("width") or 0), reverse=True)
    urls += [t["url"] for t in th if t.get("url")] + ([info["thumbnail"]] if info.get("thumbnail") else [])
    for u in urls:
        try:
            r = requests.get(u, timeout=15, headers={"User-Agent": "Mozilla/5.0"})
            if r.ok and len(r.content) > 2000:
                ext = "png" if "png" in r.headers.get("content-type", "") else "jpg"
                p = os.path.join(job, f"thumbnail.{ext}")
                open(p, "wb").write(r.content)
                return p
        except Exception:
            continue
    raise RuntimeError("Thumbnail not available.")


def download(info, choice, hook=None):
    """Download `choice` (a label from quality_options). Returns local file path."""
    cleanup()
    job = os.path.join(DOWNLOAD_DIR, str(int(time.time() * 1000)))
    os.makedirs(job)
    if choice.startswith("Thumbnail"):
        return _thumb(info, job)
    url = info.get("webpage_url") or info["_url"]
    tmpl = os.path.join(job, "%(title).70B_%(id)s.%(ext)s")
    extra = {"outtmpl": tmpl}
    if hook:
        extra["progress_hooks"] = [hook]
    if choice.startswith("Audio"):
        extra["format"] = "bestaudio/best"
        if HAS_FFMPEG:
            extra["postprocessors"] = [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}]
    elif choice.startswith("Photo"):
        extra["format"] = "best"
    else:
        m = re.search(r"(\d+)p", choice)
        h = m.group(1) if m else None
        cap = f"[height<={h}]" if h else ""
        if HAS_FFMPEG:
            extra["format"] = (f"bv*{cap}[ext=mp4]+ba[ext=m4a]/bv*{cap}+ba/b{cap}/b")
            extra["merge_output_format"] = "mp4"
        else:
            extra["format"] = f"b{cap}[ext=mp4]/b{cap}/b"
    tries = YT_CLIENTS if is_youtube(url) else [None]
    tries = [info.get("_client")] + [c for c in tries if c != info.get("_client")] if is_youtube(url) else [None]
    last = None
    for c in tries:
        try:
            with yt_dlp.YoutubeDL(_opts(c, **extra)) as y:
                y.download([url])
            files = [f for f in glob.glob(os.path.join(job, "*")) if not f.endswith((".part", ".ytdl"))]
            if files:
                return max(files, key=os.path.getsize)
        except Exception as e:
            last = e
    raise RuntimeError(_friendly(last) if last else "Download failed.")


def cleanup(max_age=1800):
    now = time.time()
    for d in glob.glob(os.path.join(DOWNLOAD_DIR, "*")):
        if os.path.isdir(d) and now - os.path.getmtime(d) > max_age:
            shutil.rmtree(d, ignore_errors=True)
          
