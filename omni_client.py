"""
Thin client for a remote OmniVoice Space (Gradio). Runs NO model locally.
Parameters are matched by the Space's own labels (not by position), so it keeps
working if the Space layout changes. Set OMNIVOICE_SPACE and HF_TOKEN in Render.
"""
import os
import re
import subprocess
import shutil

# Render: static ffmpeg/ffprobe live in ./bin (not on PATH) -> add it, or trimming/checks silently get skipped.
_BIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bin")
if os.path.isdir(_BIN):
    os.environ["PATH"] = _BIN + os.pathsep + os.environ.get("PATH", "")

DEFAULT_SPACE = "k2-fsa/OmniVoice"

DESIGN_OPTIONS = {
    "Gender": ["Male / 男", "Female / 女"],
    "Age": ["Child / 儿童", "Teenager / 少年", "Young Adult / 青年",
            "Middle-aged / 中年", "Elderly / 老年"],
    "Pitch": ["Very Low Pitch / 极低音调", "Low Pitch / 低音调", "Moderate Pitch / 中音调",
              "High Pitch / 高音调", "Very High Pitch / 极高音调"],
    "Style": ["Whisper / 耳语"],
    "English Accent": ["American Accent / 美式口音", "Australian Accent / 澳大利亚口音",
                       "British Accent / 英国口音", "Chinese Accent / 中国口音",
                       "Canadian Accent / 加拿大口音", "Indian Accent / 印度口音",
                       "Korean Accent / 韩国口音", "Portuguese Accent / 葡萄牙口音",
                       "Russian Accent / 俄罗斯口音", "Japanese Accent / 日本口音"],
}
# keyword in Space label -> our category
_CAT_KEYS = {"gender": "Gender", "age": "Age", "pitch": "Pitch", "style": "Style",
             "accent": "English Accent", "dialect": "Chinese Dialect"}


def space_name():
    return os.environ.get("OMNIVOICE_SPACE", DEFAULT_SPACE)


def available():
    try:
        import gradio_client  # noqa: F401
        return True
    except Exception:
        return False


def _client():
    from gradio_client import Client
    tok = os.environ.get("HF_TOKEN") or None
    try:
        return Client(space_name(), token=tok) if tok else Client(space_name())
    except TypeError:
        return Client(space_name(), hf_token=tok)


def _endpoints(client):
    info = client.view_api(return_format="dict")
    return info.get("named_endpoints", {})


def describe():
    """Human-readable list of endpoints + parameter labels (for debugging)."""
    try:
        eps = _endpoints(_client())
    except Exception as e:  # noqa: BLE001
        return f"Could not read Space API: {e}"
    lines = []
    for name, spec in eps.items():
        labels = [str(p.get("label") or p.get("parameter_name")) for p in spec.get("parameters", [])]
        lines.append(f"{name}: " + " | ".join(labels))
    return "\n".join(lines)


def _find(eps, keyword):
    for name, spec in eps.items():
        if keyword in name.lower():
            return name, spec.get("parameters", [])
    raise RuntimeError(f"OmniVoice Space has no '{keyword}' endpoint. Open 'Debug' and send me the list.")


def _norm(p):
    return (str(p.get("label") or "") + " " + str(p.get("parameter_name") or "")).lower()


def _lang_value(p, wanted):
    """Map 'Hindi' etc. to the exact option text the Space uses (e.g. 'Hindi / हिन्दी')."""
    if not wanted or wanted == "Auto":
        return "Auto"
    blob = str(p.get("python_type") or "") + str(p.get("type") or "")
    items = re.findall(r"'([^']+)'", blob) or re.findall(r'"([^"]+)"', blob)
    w = wanted.lower()
    for it in items:
        if it.lower() == w:
            return it
    for it in items:
        if it.lower().startswith(w):
            return it
    for it in items:
        if w in it.lower():
            return it
    return wanted


def _build(params, v):
    """Pick a value for each Space parameter by its label."""
    args = []
    for p in params:
        n = _norm(p)
        default = p.get("parameter_default")
        if "reference" in n or "ref_" in n or "prompt_audio" in n:
            if "audio" in n:
                val = v.get("ref_audio", default)
            else:
                val = v.get("ref_text", "")
        elif "instruct" in n:
            val = v.get("instruct", "")
        elif "language" in n or "lang" in n:
            val = _lang_value(p, v.get("language", "Auto"))
        elif "step" in n:
            val = v.get("steps", 32)
        elif "guidance" in n or "cfg" in n:
            val = v.get("guidance", 2.0)
        elif "denois" in n:
            val = True
        elif "speed" in n:
            val = v.get("speed", 1.0)
        elif "duration" in n:
            val = None
        elif "preprocess" in n or "pre-process" in n:
            val = True
        elif "postprocess" in n or "post-process" in n:
            val = True
        elif any(k in n for k in _CAT_KEYS):
            cat = next(c for k, c in _CAT_KEYS.items() if k in n)
            val = v.get("choices", {}).get(cat, "Auto") or "Auto"
        elif "text" in n:
            val = v["text"]
        else:
            val = default
        args.append(val)
    return args


def _result_path(res):
    audio = res[0] if isinstance(res, (list, tuple)) else res
    status = res[1] if isinstance(res, (list, tuple)) and len(res) > 1 else ""
    if isinstance(audio, dict):
        audio = audio.get("path") or audio.get("value")
    if str(status).strip().lower().startswith("error"):
        raise RuntimeError(str(status)[:300])
    if not audio:
        raise RuntimeError(str(status) or "OmniVoice returned no audio.")
    return audio


def _check_has_voice(path, text=""):
    """Reject silent / DC-only / far-too-short audio (no real speech)."""
    if not shutil.which("ffmpeg"):
        return
    if text:
        d = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                            "default=nw=1:nk=1", path], capture_output=True, text=True)
        try:
            if float(d.stdout.strip()) < 0.03 * len(text.strip()):
                raise RuntimeError("Audio bahut chhoti/kharab aayi (speech nahi bani). "
                                   "Language select karke dobara try karo.")
        except ValueError:
            pass
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "highpass=f=100,volumedetect",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r"mean_volume:\s*(-?[\d.]+|-inf)", r.stderr)
    if m and (m.group(1) == "-inf" or float(m.group(1)) < -50):
        raise RuntimeError("Space ne bina awaaz ki audio di (no speech). Dobara try karo ya Debug list bhejo.")


_DEFAULT_DESIGN = {"Gender": "Female / 女", "Age": "Young Adult / 青年", "Pitch": "Moderate Pitch / 中音调"}


def _retry(fn, tries=2):
    """Free Spaces are flaky (cold start / quota). Retry once before failing."""
    last = None
    for _ in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            last = e
    raise last


def design(text, choices, speed=1.0, steps=32, language="Auto"):
    """choices: dict like {'Gender': 'Female / 女', ...}; 'Auto' means unset."""
    if not isinstance(choices, dict):  # backward compat with old list form
        choices = dict(zip(DESIGN_OPTIONS.keys(), choices))
    choices = {k: v for k, v in choices.items() if v and v != "Auto"}
    # All-Auto gives the model nothing to design from -> flat/silent output. Always give a base voice.
    for k, v in _DEFAULT_DESIGN.items():
        choices.setdefault(k, v)
    # English accents only work on English text; they break other languages.
    if language not in ("English", "Auto"):
        choices.pop("English Accent", None)

    def run():
        c = _client()
        api, params = _find(_endpoints(c), "design")
        args = _build(params, {"text": text, "choices": choices, "speed": speed,
                               "steps": steps, "language": language})
        path = _result_path(c.predict(*args, api_name=api))
        _check_has_voice(path, text)
        return path
    return _retry(run)


def clone(text, ref_audio_path, ref_text="", instruct="", speed=1.0, steps=32, language="Auto"):
    from gradio_client import handle_file

    def run():
        c = _client()
        api, params = _find(_endpoints(c), "clone")
        args = _build(params, {"text": text, "ref_audio": handle_file(ref_audio_path),
                               "ref_text": ref_text or "", "instruct": instruct or "",
                               "speed": speed, "steps": steps, "language": language})
        path = _result_path(c.predict(*args, api_name=api))
        _check_has_voice(path, text)
        return path
    return _retry(run)


def trim_reference(src, max_seconds=10):
    """Clean reference: mono 24 kHz wav, silence stripped, max ~10s. Returns (path, was_trimmed)."""
    if not shutil.which("ffmpeg"):
        return src, False
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", src], capture_output=True, text=True)
    try:
        dur = float(r.stdout.strip())
    except ValueError:
        return src, False
    out = src.rsplit(".", 1)[0] + "_ref.wav"
    af = "silenceremove=start_periods=1:start_threshold=-45dB,areverse,silenceremove=start_periods=1:start_threshold=-45dB,areverse"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", af, "-t", str(max_seconds),
                    "-ac", "1", "-ar", "24000", out], check=True)
    return out, dur > max_seconds + 0.5
