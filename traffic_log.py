"""Live visitors and per-page traffic, with bots filtered out.

Privacy: stores only time, page, a random per-visit id, country, device type and a bot flag.
It never stores IP addresses or the raw user-agent.

Why this is separate from the Cloudflare tab: Cloudflare counts every request, bots included.
This log counts a visit only when a real browser opens the page and runs the app, then drops
anything whose user-agent looks like a bot, crawler, monitor or script.
"""
import json
import os
import re
import threading
import time
import uuid

import streamlit as st

DATA_DIR = os.environ.get("DATA_DIR", "outputs")
LOG_FILE = os.path.join(DATA_DIR, "traffic_log.jsonl")
_MAX_BYTES = 5_000_000
_lock = threading.Lock()
_LIVE = {}  # visit id -> {"t": last seen, "page": path, "country": "IN", "device": "mobile"}
LIVE_WINDOW = 300  # seconds: "live now" = active in the last 5 minutes

_BOT = re.compile(
    r"bot|crawl|spider|slurp|scrape|scrapy|headless|phantom|puppeteer|playwright|selenium|"
    r"curl|wget|python|requests|httpclient|okhttp|java/|go-http|libwww|axios|node-fetch|"
    r"monitor|uptime|pingdom|statuscake|gtmetrix|lighthouse|pagespeed|preview|facebookexternalhit|"
    r"whatsapp|telegram|discord|ahrefs|semrush|mj12|dotbot|bytespider|petalbot|yandex|baidu|"
    r"duckduckgo|bing|google|render|vercel|cloudflare|site24x7|datadog|newrelic", re.I)


def _headers():
    try:
        return {k.lower(): v for k, v in st.context.headers.items()}
    except Exception:
        return {}


def classify(ua):
    """Return (is_bot, device) from a user-agent string."""
    ua = ua or ""
    if len(ua) < 20 or _BOT.search(ua):
        return True, "bot"
    if re.search(r"ipad|tablet", ua, re.I):
        return False, "tablet"
    if re.search(r"mobi|android|iphone", ua, re.I):
        return False, "mobile"
    return False, "desktop"


def track(page):
    """Call once per script run for public pages. Cheap: writes to disk only on a new visit or page change."""
    try:
        h = _headers()
        is_bot, device = classify(h.get("user-agent", ""))
        country = (h.get("cf-ipcountry") or "??")[:2].upper()
        ss = st.session_state
        if "_vid" not in ss:
            ss["_vid"] = uuid.uuid4().hex[:12]
            ss["_vpage"] = None
        now = time.time()
        if not is_bot:
            _LIVE[ss["_vid"]] = {"t": now, "page": page, "country": country, "device": device}
            for k in [k for k, v in _LIVE.items() if now - v["t"] > 3600]:
                _LIVE.pop(k, None)
        if ss["_vpage"] != page:  # new visit, or the visitor moved to another page
            ss["_vpage"] = page
            row = {"t": int(now), "vid": ss["_vid"], "page": page, "country": country,
                   "device": device, "bot": is_bot}
            os.makedirs(DATA_DIR, exist_ok=True)
            with _lock:
                if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > _MAX_BYTES:
                    with open(LOG_FILE, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                    with open(LOG_FILE, "w", encoding="utf-8") as f:
                        f.writelines(lines[len(lines) // 2:])
                with open(LOG_FILE, "a", encoding="utf-8") as f:
                    f.write(json.dumps(row) + "\n")
    except Exception:
        pass  # tracking must never break the Studio


def live_now():
    now = time.time()
    return [dict(v, ago=int(now - v["t"])) for v in _LIVE.values() if now - v["t"] <= LIVE_WINDOW]


def read(days=30):
    since = time.time() - days * 86400
    rows = []
    try:
        with open(LOG_FILE, "r", encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                    if r.get("t", 0) >= since:
                        rows.append(r)
                except Exception:
                    continue
    except FileNotFoundError:
        pass
    return rows
