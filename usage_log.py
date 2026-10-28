"""Privacy-friendly usage log for the admin dashboard.

Stores one line per generation: time, voice, language, number of characters, ok/failed, duration.
It never stores the text people type and never stores IP addresses.
Files live in DATA_DIR (default "outputs"). On Render, mount a Disk there if you want it to survive redeploys.
"""
import json
import os
import threading
import time

DATA_DIR = os.environ.get("DATA_DIR", "outputs")
LOG_FILE = os.path.join(DATA_DIR, "usage_log.jsonl")
_lock = threading.Lock()
_MAX_BYTES = 5_000_000  # keep the file small; the oldest half is dropped when it gets bigger


def record(voice, chars, ok, seconds):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        v = voice or {}
        loc = v.get("locale") or str(v.get("id", ""))[:5]
        row = {
            "t": int(time.time()),
            "voice": str(v.get("name", "?"))[:60],
            "lang": str(loc)[:10],
            "chars": int(chars),
            "ok": bool(ok),
            "ms": int(seconds * 1000),
        }
        with _lock:
            if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > _MAX_BYTES:
                with open(LOG_FILE, "r", encoding="utf-8") as f:
                    lines = f.readlines()
                with open(LOG_FILE, "w", encoding="utf-8") as f:
                    f.writelines(lines[len(lines) // 2:])
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(json.dumps(row) + "\n")
    except Exception:
        pass  # logging must never break the Studio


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
