"""
engines.py -- optional extra TTS engines for TonBox AI (Edge stays the default).

Engines are declared in `engines.json` (or the TTS_ENGINES env var, same JSON).
With no config this module does nothing and the site behaves exactly as before.
See engines.example.json. Voice ids look like  ext:<engine_id>:<voice_key>.

Safety built in:
  * any failure -> caller falls back to an Edge voice for that sentence
  * circuit breaker: after 3 failures in a row an engine is skipped for 5 minutes,
    so visitors never wait on a dead server
  * sentences in a script the voice cannot read (e.g. English inside a Hindi-only
    model) are sent to Edge, keeping the "smart mix" behaviour
"""
import base64
import json
import os
import shutil
import subprocess
import threading
import time
import urllib.request

_HERE = os.path.dirname(os.path.abspath(__file__))
_lock = threading.Lock()
_clients = {}
_state = {}  # engine_id -> {"fails": int, "until": float}


def _load():
    raw = os.environ.get("TTS_ENGINES", "").strip()
    path = os.path.join(_HERE, "engines.json")
    try:
        if raw:
            data = json.loads(raw)
        elif os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        else:
            return []
    except Exception as ex:
        print(f"[engines] bad config ignored: {ex}", flush=True)
        return []
    if isinstance(data, dict):
        data = data.get("engines", [])
    return [e for e in data if e.get("enabled", True) and e.get("id") and e.get("voices")]


ENGINES = _load()
_BY_ID = {e["id"]: e for e in ENGINES}


def enabled():
    return bool(ENGINES)


def is_ext(voice_id):
    return isinstance(voice_id, str) and voice_id.startswith("ext:")


def _find(voice_id):
    try:
        _, eid, key = voice_id.split(":", 2)
        eng = _BY_ID[eid]
        voice = next(v for v in eng["voices"] if v["key"] == key)
        return eng, voice
    except Exception:
        return None, None


def catalog():
    """Voice dicts in the same shape voices_real.build_voices() returns."""
    out = []
    for eng in ENGINES:
        for v in eng["voices"]:
            out.append({
                "id": f"ext:{eng['id']}:{v['key']}",
                "name": v["name"],
                "gender": v.get("gender", ""),
                "lang": v.get("lang", "Hindi"),
                "locale": v.get("locale", "hi-IN"),
                "country": "India",
                "desc": v.get("desc") or f"{eng.get('label', eng['id'])} · AI voice",
                "tag": eng.get("label", "Premium"),
                "rate": "+0%", "pitch": "+0Hz", "real": True,
            })
    return out


def locale_of(voice_id):
    _, v = _find(voice_id)
    return (v or {}).get("locale", "hi-IN")


def accepts(voice_id, script):
    """Can this voice read a sentence of this dominant script? (None = Roman letters)"""
    eng, v = _find(voice_id)
    if not v:
        return False
    if script is None:
        return bool(v.get("roman", False))
    return script in v.get("scripts", [v.get("locale", "hi-IN")])


def available(voice_id):
    eng, _ = _find(voice_id)
    if not eng:
        return False
    st = _state.get(eng["id"])
    return not (st and st["until"] > time.time())


def _fill(obj, params):
    if isinstance(obj, str):
        for k, val in params.items():
            obj = obj.replace("{" + k + "}", str(val))
        return os.path.expandvars(obj)
    if isinstance(obj, list):
        return [_fill(x, params) for x in obj]
    if isinstance(obj, dict):
        return {k: _fill(x, params) for k, x in obj.items()}
    return obj


def _gradio(eng, params):
    from gradio_client import Client  # lazy: only needed when a gradio engine is used
    with _lock:
        cl = _clients.get(eng["id"])
        if cl is None:
            cl = Client(eng["space"], verbose=False)
            _clients[eng["id"]] = cl
    res = cl.predict(*_fill(eng.get("args", ["{text}"]), params), api_name=eng.get("api_name", "/predict"))

    def pick(x):
        if isinstance(x, str) and os.path.exists(x):
            return x
        if isinstance(x, dict):
            return pick(x.get("path") or x.get("value") or x.get("name"))
        if isinstance(x, (list, tuple)):
            for i in x:
                p = pick(i)
                if p:
                    return p
        return None

    p = pick(res)
    if not p:
        raise RuntimeError(f"gradio returned no audio file: {str(res)[:120]}")
    with open(p, "rb") as f:
        return f.read()


def _http(eng, params):
    body = json.dumps(_fill(eng.get("body", {"text": "{text}"}), params)).encode()
    headers = {"Content-Type": "application/json"}
    headers.update(_fill(eng.get("headers", {}), params))
    req = urllib.request.Request(_fill(eng["url"], params), data=body, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=eng.get("timeout", 60)) as r:
        raw = r.read()
        ctype = r.headers.get("Content-Type", "")
    if "json" in ctype:
        field = eng.get("audio_field", "audio")
        return base64.b64decode(json.loads(raw)[field])
    return raw


def synth(text, voice_id, out_mp3, rate_pct=0):
    """Blocking. Writes an mp3 to out_mp3. Raises on any failure (caller falls back to Edge)."""
    eng, v = _find(voice_id)
    if not eng:
        raise RuntimeError("unknown external voice")
    if not available(voice_id):
        raise RuntimeError("engine temporarily disabled after repeated failures")
    params = dict(v.get("params", {}))
    params.update({"text": text, "voice": v["key"], "gender": v.get("gender", "")})
    try:
        audio = _gradio(eng, params) if eng.get("kind", "gradio") == "gradio" else _http(eng, params)
        if not audio or len(audio) < 800:
            raise RuntimeError("engine returned empty/very short audio")
        raw_path = out_mp3 + ".raw"
        with open(raw_path, "wb") as f:
            f.write(audio)
        if shutil.which("ffmpeg"):
            cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", raw_path]
            if rate_pct:
                tempo = max(0.5, min(2.0, 1 + rate_pct / 100.0))
                cmd += ["-filter:a", f"atempo={tempo:.3f}"]
            cmd += ["-c:a", "libmp3lame", "-b:a", "128k", "-ar", "24000", out_mp3]
            subprocess.run(cmd, check=True, timeout=60)
            os.remove(raw_path)
        else:
            os.replace(raw_path, out_mp3)
        if not os.path.exists(out_mp3) or os.path.getsize(out_mp3) == 0:
            raise RuntimeError("conversion produced no audio")
        _state[eng["id"]] = {"fails": 0, "until": 0}
    except Exception:
        st = _state.setdefault(eng["id"], {"fails": 0, "until": 0})
        st["fails"] += 1
        if st["fails"] >= 3:
            st["until"] = time.time() + 300
            st["fails"] = 0
        raise
