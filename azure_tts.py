"""
Azure AI Speech backend (much more natural than the free Edge voices).

Set two environment variables on Render:
    AZURE_SPEECH_KEY     = your key
    AZURE_SPEECH_REGION  = e.g. centralindia, eastus, southeastasia

Gives you: every real voice per language (not 2 voices re-named), emotion
styles on voices that support them, and HD voices where your region has them.
If the variables are missing, the app falls back to edge-tts automatically.
"""
import os
import re
import time
from xml.sax.saxutils import escape

import requests

KEY = os.environ.get("AZURE_SPEECH_KEY", "").strip()
REGION = os.environ.get("AZURE_SPEECH_REGION", "").strip()


def enabled() -> bool:
    return bool(KEY and REGION)


def _base():
    return f"https://{REGION}.tts.speech.microsoft.com/cognitiveservices"


# emotion-label keyword -> Azure express-as style
STYLE_MAP = {
    "happy": "cheerful", "cheer": "cheerful", "excit": "excited", "sad": "sad",
    "angry": "angry", "calm": "calm", "story": "narration-relaxed",
    "narrat": "narration-relaxed", "news": "newscast", "serious": "serious",
    "whisper": "whispering", "friendly": "friendly", "empath": "empathetic",
}


def style_for(label: str, available):
    low = (label or "").lower()
    for k, style in STYLE_MAP.items():
        if k in low and style in (available or []):
            return style
    return None


def fetch_voices():
    """Raw voice list from Azure (cached by the caller)."""
    r = requests.get(
        f"{_base()}/voices/list",
        headers={"Ocp-Apim-Subscription-Key": KEY},
        timeout=20,
    )
    r.raise_for_status()
    return r.json()


def build_catalog(raw=None):
    """{ 'Hindi (India)': [ {id,name,gender,desc,locale,styles,hd,provider}, ... ] }"""
    raw = raw if raw is not None else fetch_voices()
    cat = {}

    def add(group, v, locale, multi=False):
        short = v["ShortName"]
        name = v.get("DisplayName") or v.get("LocalName") or short
        styles = v.get("StyleList") or []
        hd = "DragonHD" in short
        desc = "HD · most natural" if hd else ("Multilingual" if multi else "Neural")
        if styles and not hd:
            desc += " · " + ", ".join(styles[:3])
        cat.setdefault(group, []).append({
            "id": short,
            "name": name + (" (Multilingual)" if multi and not hd else ""),
            "gender": v.get("Gender", ""),
            "desc": desc,
            "tag": "Azure",
            "locale": locale,
            "styles": styles,
            "hd": hd,
            "provider": "azure",
            "rate": "+0%",
            "pitch": "+0Hz",
        })

    for v in raw:
        if "Neural" not in v.get("VoiceType", "Neural") and "DragonHD" not in v["ShortName"]:
            continue
        loc = v["Locale"]
        group = f"{v.get('LocaleName', loc)}"
        add(group, v, loc)
        # multilingual voices can also speak other locales -> list them there too
        for sec in v.get("SecondaryLocaleList") or []:
            sec_name = next((x.get("LocaleName") for x in raw if x["Locale"] == sec), sec)
            add(sec_name, v, sec, multi=True)

    # Indian languages + English first, rest alphabetical
    priority = ["Hindi", "Telugu", "English (India)", "English (United States)", "Tamil", "Bengali"]

    def rank(k):
        for i, p in enumerate(priority):
            if k.startswith(p):
                return (0, i, k)
        return (1, 0, k)

    out = {}
    for k in sorted(cat, key=rank):
        seen, lst = set(), []
        for v in sorted(cat[k], key=lambda x: (not x["hd"], x["gender"], x["name"])):
            key = (v["id"], v["locale"])
            if key not in seen:
                seen.add(key)
                lst.append(v)
        out[k] = lst
    return out


def _ssml(text, voice_id, locale, rate=0, pitch=0, volume=0, style=None, hd=False):
    body = escape(text)
    if not hd:
        sign = lambda n, u: f"{'+' if n >= 0 else '-'}{abs(int(n))}{u}"
        body = (f'<prosody rate="{sign(rate, "%")}" pitch="{sign(pitch, "Hz")}" '
                f'volume="{sign(volume, "%")}">{body}</prosody>')
        if style:
            body = f'<mstts:express-as style="{style}" styledegree="1.4">{body}</mstts:express-as>'
    return (
        '<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" '
        'xmlns:mstts="http://www.w3.org/2001/mstts" '
        f'xml:lang="{locale}"><voice name="{voice_id}">{body}</voice></speak>'
    )


def synth_to_file(text, voice_meta, path, rate=0, pitch=0, volume=0, emotion=""):
    style = style_for(emotion, voice_meta.get("styles"))
    hd = voice_meta.get("hd", False)
    ssml = _ssml(text, voice_meta["id"], voice_meta.get("locale") or voice_meta["id"][:5],
                 rate, pitch, volume, style, hd)
    headers = {
        "Ocp-Apim-Subscription-Key": KEY,
        "Content-Type": "application/ssml+xml",
        "X-Microsoft-OutputFormat": "audio-24khz-96kbitrate-mono-mp3",
        "User-Agent": "tonboxai",
    }
    last = None
    for attempt in range(3):
        r = requests.post(f"{_base()}/v1", headers=headers, data=ssml.encode("utf-8"), timeout=60)
        if r.status_code == 200 and r.content:
            with open(path, "wb") as f:
                f.write(r.content)
            return
        last = f"{r.status_code} {r.text[:200]}"
        if r.status_code in (429, 500, 502, 503):
            time.sleep(1.0 + attempt)
            continue
        break
    raise RuntimeError(f"Azure TTS failed: {last}")
