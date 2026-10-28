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

_BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin")
if os.path.isdir(_BIN):  # Render: static ffmpeg lives in ./bin
    os.environ["PATH"] = _BIN + os.pathsep + os.environ.get("PATH", "")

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
    out = []
    for e in data:
        if not (e.get("enabled", True) and e.get("id") and e.get("voices")):
            continue
        if e.get("kind", "gradio") in ("gradio", "omnivoice", "omnivoice_clone"):
            e["space"] = os.path.expandvars(e.get("space", ""))
            if not e["space"] or "$" in e["space"]:
                if os.environ.get("GIST_ID", "").strip():
                    e["space"] = ""  # worker links come from the gist at request time
                else:
                    print(f"[engines] '{e['id']}' skipped: space not set (env var missing?)", flush=True)
                    continue
        if e.get("kind") == "voicestudio":
            e["url"] = os.path.expandvars(e.get("url", ""))
            if not e["url"] or "$" in e["url"]:
                print(f"[engines] '{e['id']}' skipped: VOICESTUDIO_URL not set", flush=True)
                continue
        out.append(e)
    return out


ENGINES = _load()
_BY_ID = {e["id"]: e for e in ENGINES}


_gist_cache = {"t": 0.0, "urls": []}
_GIST_TTL = 120      # seconds between GitHub reads (keeps us far under the 60/hour anonymous limit)
_GIST_MAX_AGE = 300  # ignore workers that have not reported for 5 minutes


def _gist_spaces():
    """Live OmniVoice worker links (newest first), read from the private gist in GIST_ID.
    Each worker writes <name>.json = {"url": ..., "ts": ...} about once a minute."""
    gid = os.environ.get("GIST_ID", "").strip()
    if not gid:
        return []
    now = time.time()
    with _lock:
        if now - _gist_cache["t"] < _GIST_TTL:
            return list(_gist_cache["urls"])
        _gist_cache["t"] = now  # also throttles retries after a failure
    try:
        req = urllib.request.Request(
            "https://api.github.com/gists/" + gid,
            headers={"Accept": "application/vnd.github+json", "User-Agent": "tonboxai"})
        with urllib.request.urlopen(req, timeout=8) as r:
            data = json.loads(r.read().decode("utf-8"))
        found = []
        for name, f in (data.get("files") or {}).items():
            if not name.endswith(".json") or name == "placeholder.json":
                continue
            try:
                d = json.loads(f.get("content") or "{}")
                url, ts = str(d.get("url", "")).strip(), float(d.get("ts", 0))
            except Exception:
                continue
            if url.startswith("https://") and now - ts <= _GIST_MAX_AGE:
                found.append((ts, url))
        urls = [u for _, u in sorted(found, reverse=True)]
        with _lock:
            _gist_cache["urls"] = urls
        return list(urls)
    except Exception as ex:  # noqa: BLE001
        print(f"[engines] gist read failed: {ex}", flush=True)
        with _lock:
            return list(_gist_cache["urls"])  # keep the last good list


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
                "country": v.get("country", "India"),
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


def _gradio_client(eng, holder):
    from gradio_client import Client  # lazy: only needed when a gradio engine is used
    with _lock:
        cl = _clients.get(eng["id"])
        if cl is None:
            tok = os.environ.get(eng.get("token_env", "HF_TOKEN")) or None
            sp = str(eng.get("space", ""))
            if sp.startswith("http") and "hf.space" not in sp and "huggingface.co" not in sp:
                tok = None  # do not send the Hugging Face token to a non-HF server (e.g. gradio.live)
            try:
                cl = Client(eng["space"], token=tok, verbose=False) if tok else Client(eng["space"], verbose=False)
            except TypeError:
                cl = Client(eng["space"], hf_token=tok, verbose=False) if tok else Client(eng["space"], verbose=False)
            _clients[eng["id"]] = cl
    holder["c"] = cl


def _gradio(eng, params):
    h = {}
    _gradio_client(eng, h)
    cl = h["c"]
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


def _lang_value(p, wanted):
    import re
    if not wanted or wanted == "Auto":
        return "Auto"
    blob = str(p.get("python_type") or "") + str(p.get("type") or "")
    items = re.findall(r"'([^']+)'", blob) or re.findall(r'"([^"]+)"', blob)
    w = wanted.lower()
    for test in (lambda i: i.lower() == w, lambda i: i.lower().startswith(w), lambda i: w in i.lower()):
        for it in items:
            if test(it):
                return it
    return wanted


_CAT = {"gender": "Gender", "age": "Age", "pitch": "Pitch", "style": "Style", "accent": "English Accent"}


def _prep_ref(path):
    """Mono 24 kHz wav, silence trimmed, max 10 s (best reference for cloning)."""
    src = path if os.path.isabs(path) else os.path.join(_HERE, path)
    if not os.path.exists(src):
        raise RuntimeError(f"reference clip not found: {path}")
    out = src.rsplit(".", 1)[0] + "_ref.wav"
    if not os.path.exists(out) and shutil.which("ffmpeg"):
        af = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
              "silenceremove=start_periods=1:start_threshold=-45dB,areverse")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-t", "10",
                        "-ac", "1", "-ar", "24000", out], check=True, timeout=60)
    return out if os.path.exists(out) else src


def _omni_args(plist, v):
    args = []
    for p in plist:
        n = (str(p.get("label") or "") + " " + str(p.get("parameter_name") or "")).lower()
        d = p.get("parameter_default")
        if "reference" in n or "ref_" in n or "prompt_audio" in n:
            val = v.get("ref_audio", d) if "audio" in n else v.get("ref_text", "")
        elif "instruct" in n:
            val = v.get("instruct", "")
        elif "language" in n or "lang" in n:
            val = _lang_value(p, v.get("language", "Auto"))
        elif "step" in n:
            val = v.get("steps", 32)
        elif "guidance" in n or "cfg" in n:
            val = 2.0
        elif "denois" in n or "preprocess" in n or "pre-process" in n or "postprocess" in n or "post-process" in n:
            val = True
        elif "speed" in n:
            val = 1.0
        elif "duration" in n:
            val = None
        elif any(k in n for k in _CAT):
            cat = next(c for k, c in _CAT.items() if k in n)
            val = v.get("choices", {}).get(cat, "Auto") or "Auto"
        elif "text" in n:
            val = v["text"]
        else:
            val = d
        args.append(val)
    return args


def _omnivoice_one(eng, params, mode="design"):
    cl_holder = {}
    _gradio_client(eng, cl_holder)
    cl = cl_holder["c"]
    if mode == "clone":
        from gradio_client import handle_file
        params = dict(params, ref_audio=handle_file(_prep_ref(params["ref_audio"])))
    eps = cl.view_api(return_format="dict").get("named_endpoints", {})
    api, spec = next(((k, x) for k, x in eps.items() if mode in k.lower()), (None, None))
    if not api:
        raise RuntimeError(f"OmniVoice Space has no '{mode}' endpoint")
    res = cl.predict(*_omni_args(spec.get("parameters", []), params), api_name=api)
    audio = res[0] if isinstance(res, (list, tuple)) else res
    status = res[1] if isinstance(res, (list, tuple)) and len(res) > 1 else ""
    if isinstance(audio, dict):
        audio = audio.get("path") or audio.get("value")
    if str(status).strip().lower().startswith("error") or not audio:
        raise RuntimeError(str(status)[:200] or "no audio")
    with open(audio, "rb") as f:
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



# ---------- Piper: free open-source CPU voices, run inside this server (no GPU, no external service) ----------
_PIPER_DIR = os.environ.get("PIPER_DIR", "/tmp/piper_voices")
_PIPER_BASE = "https://huggingface.co/rhasspy/piper-voices/resolve/main"


def _piper_files(voice):
    """hi_IN-rohan-medium -> (url_prefix, onnx_path)"""
    loc, name, quality = voice.split("-", 2)
    lang = loc.split("_")[0]
    prefix = f"{_PIPER_BASE}/{lang}/{loc}/{name}/{quality}/{voice}.onnx"
    return prefix, os.path.join(_PIPER_DIR, voice + ".onnx")


def _piper_get(voice):
    url, path = _piper_files(voice)
    if not (os.path.exists(path) and os.path.exists(path + ".json")):
        os.makedirs(_PIPER_DIR, exist_ok=True)
        for u, p in ((url, path), (url + ".json", path + ".json")):
            tmp = p + ".part"
            urllib.request.urlretrieve(u, tmp)
            os.replace(tmp, p)
    return path


def _piper(eng, params):
    import sys
    voice = params["voice"]
    with _lock:  # one download at a time
        model = _piper_get(voice)
    out = os.path.join(_PIPER_DIR, f"out_{os.getpid()}_{threading.get_ident()}_{int(time.time()*1000)}.wav")
    try:
        subprocess.run([sys.executable, "-m", "piper", "-m", model, "-f", out],
                       input=params["text"].encode("utf-8"), check=True, timeout=eng.get("timeout", 90),
                       capture_output=True)
        with open(out, "rb") as f:
            return f.read()
    finally:
        if os.path.exists(out):
            os.remove(out)



def synth(text, voice_id, out_mp3, rate_pct=0):
    """Blocking. Writes an mp3 to out_mp3. Raises on any failure (caller falls back to Edge)."""
    eng, v = _find(voice_id)
    if not eng:
        raise RuntimeError("unknown external voice")
    if not available(voice_id):
        raise RuntimeError("engine temporarily disabled after repeated failures")
    params = dict(v.get("params", {}))
    for k in ("ref_audio", "ref_text", "instruct", "vs_voice", "extra"):
        if k in v:
            params[k] = v[k]
    params.setdefault("language", v.get("lang", "Auto"))
    params.update({"text": text, "voice": v["key"], "gender": v.get("gender", "")})
    try:
        kind = eng.get("kind", "gradio")
        audio = (_gradio(eng, params) if kind == "gradio"
                 else _omnivoice(eng, params) if kind == "omnivoice"
                 else _omnivoice(eng, params, "clone") if kind == "omnivoice_clone"
                 else _voicestudio(eng, params) if kind == "voicestudio"
                 else _piper(eng, params) if kind == "piper"
                 else _http(eng, params))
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


_srv_state = {}   # server -> {"fails": int, "until": float}   (per-GPU-server pause)
_SRV_FAILS = 2    # failures in a row before a server is skipped
_SRV_PAUSE = 240  # seconds a failing server is skipped


def _omnivoice(eng, params, mode="design"):
    """GPU servers are tried one by one: live workers from the gist first (GIST_ID), then the comma-separated
    OMNIVOICE_SPACE list. A server that fails twice in a row is skipped for a few minutes so visitors do not
    wait on a dead one. If every server is down the caller falls back to Edge."""
    spaces = list(_gist_spaces())
    for x in str(eng.get("space", "")).split(","):
        x = x.strip()
        if x and x not in spaces:
            spaces.append(x)
    if not spaces:
        raise RuntimeError("no OmniVoice server configured")
    now = time.time()
    live = [sp for sp in spaces if _srv_state.get(sp, {}).get("until", 0) <= now]
    if not live:
        raise RuntimeError("all GPU servers are paused after failures; using Edge")
    last = None
    for sp in live:
        e2 = dict(eng, space=sp, id=f"{eng['id']}@{sp}")
        try:
            out = _omnivoice_one(e2, params, mode)
            _srv_state[sp] = {"fails": 0, "until": 0}
            return out
        except Exception as ex:  # noqa: BLE001
            last = ex
            _clients.pop(e2["id"], None)  # drop dead client so it reconnects next time
            st = _srv_state.setdefault(sp, {"fails": 0, "until": 0})
            st["fails"] += 1
            print(f"[gpu] {sp} failed ({st['fails']}): {str(ex)[:140]}", flush=True)
            if st["fails"] >= _SRV_FAILS:
                st["until"] = time.time() + _SRV_PAUSE
                st["fails"] = 0
                print(f"[gpu] {sp} paused for {_SRV_PAUSE}s", flush=True)
    raise last or RuntimeError("no OmniVoice server worked")


def _voicestudio_one(base, eng, params):
    """One VoiceStudio server: OpenAI-compatible POST {base}/v1/audio/speech -> audio bytes."""
    key = os.environ.get(eng.get("key_env", "VOICESTUDIO_API_KEY"), "").strip()
    body = {
        "model": eng.get("model", "tts-1"),
        "voice": params.get("vs_voice") or params["voice"],
        "input": params["text"],
        "response_format": eng.get("response_format", "wav"),
    }
    body.update(params.get("extra", {}))  # per-voice extras, if the server supports them
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = urllib.request.Request(base.rstrip("/") + "/v1/audio/speech", data=json.dumps(body).encode(),
                                 headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=eng.get("timeout", 90)) as r:
        return r.read()


def _voicestudio(eng, params):
    """VoiceStudio (github.com/debpalash/VoiceStudio) self-hosted server(s). `url` may be a comma-separated
    list (VOICESTUDIO_URL=https://a,https://b). Same per-server pause logic as the OmniVoice GPU workers;
    if every server is down the caller falls back to Edge."""
    urls = [x.strip() for x in str(eng.get("url", "")).split(",") if x.strip()]
    now = time.time()
    live = [u for u in urls if _srv_state.get(u, {}).get("until", 0) <= now]
    if not live:
        raise RuntimeError("no VoiceStudio server available; using Edge")
    last = None
    for u in live:
        try:
            out = _voicestudio_one(u, eng, params)
            _srv_state[u] = {"fails": 0, "until": 0}
            return out
        except Exception as ex:  # noqa: BLE001
            last = ex
            st = _srv_state.setdefault(u, {"fails": 0, "until": 0})
            st["fails"] += 1
            print(f"[voicestudio] {u} failed ({st['fails']}): {str(ex)[:140]}", flush=True)
            if st["fails"] >= _SRV_FAILS:
                st["until"] = time.time() + _SRV_PAUSE
                st["fails"] = 0
    raise last or RuntimeError("no VoiceStudio server worked")
