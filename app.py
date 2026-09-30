import os
import re
import time
import json
import glob
import asyncio
import datetime
from pathlib import Path
import tempfile
import requests
import edge_tts
import streamlit as st
import streamlit.components.v1 as components

# ==========================================
# AUTO-LOAD COOKIES FROM RENDER SECRETS / ENV
# ==========================================
if os.environ.get("YT_COOKIES") and not os.path.exists("cookies.txt"):
    try:
        with open("cookies.txt", "w", encoding="utf-8") as f:
            f.write(os.environ["YT_COOKIES"].strip())
    except Exception:
        pass

# Core Downloader Engine Import
from snapcraft_core import (
    extract,
    get_video_qualities,
    download_video,
    download_audio,
    download_thumbnail,
    cleanup,
)

# ==========================================
# 0. ADVANCED SEO INJECTION, VIEWPORT & ADSENSE
# ==========================================
components.html(
    """
    <script>
        (function() {
            var head = window.parent.document.getElementsByTagName('head')[0];
            window.parent.document.title = "TonBox AI — Free Unlimited Text to Speech Online & HD Video Downloader";

            var vp = window.parent.document.querySelector('meta[name="viewport"]');
            if (!vp) {
                vp = window.parent.document.createElement('meta');
                vp.setAttribute('name', 'viewport');
                head.appendChild(vp);
            }
            vp.setAttribute('content', 'width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover');

            function setMeta(nameAttr, nameVal, content) {
                var el = window.parent.document.querySelector('meta[' + nameAttr + '="' + nameVal + '"]');
                if (!el) {
                    el = window.parent.document.createElement('meta');
                    el.setAttribute(nameAttr, nameVal);
                    head.appendChild(el);
                }
                el.setAttribute('content', content);
            }

            setMeta('name', 'description', 'Free unlimited text to speech online with realistic AI voices and no character limits. Fast free YouTube Shorts downloader and Instagram Reels saver with zero watermark.');
            setMeta('name', 'keywords', 'free unlimited text to speech, text to speech without character limit free, free ai voice generator no sign up, realistic text to speech mp3 download free, elevenlabs free alternative unlimited, best free text to speech for youtube shorts, natural text to speech converter free unlimited, youtube video download for free online, free youtube shorts downloader no watermark, yt video download 1080p free online, instagram reels downloader free without login, download shorts video to mp4 free unlimited, online video downloader free without app, extract audio from youtube video free mp3, snapcraft media downloader, tonbox ai');
            setMeta('name', 'robots', 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1');
            setMeta('name', 'google-site-verification', 'UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk');
            setMeta('name', 'google-adsense-account', 'ca-pub-9661156632839522');

            setMeta('property', 'og:title', 'TonBox AI — Free Unlimited AI Voice Generator & Video Downloader');
            setMeta('property', 'og:description', 'Generate realistic neural text-to-speech voiceovers with no limits and download YouTube & Instagram videos for free.');
            setMeta('property', 'og:url', 'https://tonboxai.online/');
            setMeta('property', 'og:type', 'website');

            if (!window.parent.document.querySelector('script[src*="pagead2.googlesyndication.com"]')) {
                var script = window.parent.document.createElement('script');
                script.async = true;
                script.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9661156632839522';
                script.crossOrigin = 'anonymous';
                head.appendChild(script);
            }

            if (!window.parent.document.querySelector('#seo-schema-jsonld')) {
                var schemaScript = window.parent.document.createElement('script');
                schemaScript.id = 'seo-schema-jsonld';
                schemaScript.type = 'application/ld+json';
                schemaScript.text = JSON.stringify({
                    "@context": "https://schema.org",
                    "@type": "WebApplication",
                    "name": "TonBox AI Studio",
                    "url": "https://tonboxai.online",
                    "description": "Free unlimited text to speech online and high-speed YouTube and Instagram media downloader studio.",
                    "applicationCategory": "MultimediaApplication",
                    "operatingSystem": "All",
                    "offers": {
                        "@type": "Offer",
                        "price": "0",
                        "priceCurrency": "USD"
                    }
                });
                head.appendChild(schemaScript);
            }
        })();
    </script>
    """,
    height=0,
    width=0,
)

query_params = st.query_params
if query_params.get("raw") == "ads.txt":
    st.text("google.com, pub-9661156632839522, DIRECT, f08c47fec0942fa0")
    st.stop()

# ==========================================
# 1. CORE CONFIG & DIRECTORIES
# ==========================================
st.set_page_config(
    page_title="TonBox AI — Free Unlimited Text to Speech & Media Suite",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

os.makedirs("cloned_voices", exist_ok=True)
os.makedirs("outputs", exist_ok=True)
os.makedirs("previews", exist_ok=True)
os.makedirs("downloads", exist_ok=True)

HISTORY_FILE = "outputs/generation_history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_history(entry):
    history = load_history()
    history.insert(0, entry)
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f, indent=2)

# Session State Initializers
if "nav_selection" not in st.session_state:
    st.session_state["nav_selection"] = "Text to Speech"
if "voice_tab_mode" not in st.session_state:
    st.session_state["voice_tab_mode"] = "Explore"
if "latest_tts_file" not in st.session_state:
    st.session_state["latest_tts_file"] = None
if "latest_tts_voice" not in st.session_state:
    st.session_state["latest_tts_voice"] = ""
if "extracted_media_info" not in st.session_state:
    st.session_state["extracted_media_info"] = None
if "dl_video_file" not in st.session_state:
    st.session_state["dl_video_file"] = None
if "dl_audio_file" not in st.session_state:
    st.session_state["dl_audio_file"] = None
if "dl_thumb_file" not in st.session_state:
    st.session_state["dl_thumb_file"] = None

# Custom ElevenLabs Desktop & Mobile Styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, sans-serif !important;
        background-color: #fcfcfd !important;
        color: #0f172a !important;
        -webkit-tap-highlight-color: transparent;
        touch-action: manipulation;
    }

    input, textarea, select {
        font-size: 16px !important;
    }

    section[data-testid="stSidebar"] {
        width: 82px !important;
        min-width: 82px !important;
        max-width: 82px !important;
        background-color: #f8fafc !important;
        border-right: 1px solid #e2e8f0 !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding: 16px 8px !important;
        background-color: #f8fafc !important;
    }
    section[data-testid="stSidebar"] div.stButton > button {
        background: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 12px !important;
        font-size: 18px !important;
        padding: 10px 0 !important;
        width: 100% !important;
        margin-bottom: 8px !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03) !important;
        transition: all 0.2s ease !important;
    }
    section[data-testid="stSidebar"] div.stButton > button:hover {
        background: #0f172a !important;
        color: #ffffff !important;
        border-color: #0f172a !important;
    }

    .top-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding-bottom: 14px;
        border-bottom: 1px solid #e2e8f0;
        margin-bottom: 22px;
    }
    .badge-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        padding: 5px 14px;
        border-radius: 9999px;
        font-size: 11px;
        color: #475569;
        font-weight: 600;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03);
    }

    div.stButton > button {
        background: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        padding: 8px 16px !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02) !important;
        transition: all 0.2s ease !important;
    }
    div.stButton > button:hover {
        background: #f1f5f9 !important;
        border-color: #cbd5e1 !important;
    }

    .primary-btn div.stButton > button {
        background: #0f172a !important;
        color: #ffffff !important;
        border: 1px solid #0f172a !important;
        border-radius: 9999px !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 4px rgba(15,23,42,0.1) !important;
    }
    .primary-btn div.stButton > button:hover {
        background: #1e293b !important;
    }

    .purple-btn div.stButton > button {
        background: #4f46e5 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 6px rgba(79, 70, 229, 0.25) !important;
    }
    .purple-btn div.stButton > button:hover {
        background: #4338ca !important;
    }

    .green-btn div.stButton > button {
        background: #059669 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
    }
    .green-btn div.stButton > button:hover {
        background: #047857 !important;
    }

    .result-audio-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 18px;
        margin-top: 20px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.03);
    }

    .action-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 16px;
        margin-bottom: 14px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.02);
    }

    .active-badge-indicator {
        display: inline-block;
        background: #eef2ff;
        border: 1px solid #c7d2fe;
        color: #4338ca;
        padding: 6px 14px;
        border-radius: 8px;
        font-size: 12px;
        font-weight: 700;
        margin-bottom: 12px;
    }

    .voice-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 14px;
        padding: 12px 16px;
        margin-bottom: 10px;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
    }
    .voice-avatar {
        width: 32px;
        height: 32px;
        border-radius: 10px;
        background: #0f172a;
        color: #ffffff;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 700;
        font-size: 13px;
        margin-right: 12px;
    }
    .voice-tag {
        background: #f1f5f9;
        padding: 2px 8px;
        border-radius: 6px;
        font-size: 11px;
        color: #475569;
        font-weight: 600;
    }

    .char-counter-pill {
        display: inline-block;
        font-size: 11px;
        font-weight: 700;
        color: #64748b;
        background: #f1f5f9;
        padding: 3px 10px;
        border-radius: 9999px;
        float: right;
    }

    [class*="st-key-vlist_"] button[data-testid="stBaseButton-primary"] {
        background: #eef2ff !important;
        border: 1.5px solid #4f46e5 !important;
        color: #312e81 !important;
    }
    [class*="st-key-vlist_"] button[data-testid="stBaseButton-primary"] p { color: #312e81 !important; }
    [class*="st-key-vlist_"] button { padding: 6px 10px !important; }
    .vl-name { font-weight: 700; font-size: 13px; color: #0f172a; line-height: 1.25; }
    .vl-meta { font-size: 11px; color: #64748b; line-height: 1.3; }

    .adsense-unit {
        background: #ffffff;
        border: 1px dashed #cbd5e1;
        border-radius: 10px;
        padding: 12px;
        text-align: center;
        margin: 18px 0;
        color: #94a3b8;
        font-size: 11px;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }

    .site-footer {
        margin-top: 60px;
        padding: 26px 14px;
        border-top: 1px solid #e2e8f0;
        text-align: center;
        font-size: 13px;
        color: #64748b;
    }
</style>
""", unsafe_allow_html=True)

# Multilingual Neural Voices
MULTILINGUAL_VOICES = {
    "🇺🇸 Ava - Expressive & Emotional (US)": {"code": "en-US-AvaMultilingualNeural", "gender": "Female", "lang": "English (US)", "tag": "Expressive / Emotion"},
    "🇺🇸 Andrew - Dynamic Storyteller (US)": {"code": "en-US-AndrewMultilingualNeural", "gender": "Male", "lang": "English (US)", "tag": "Warm / Narrative"},
    "🇺🇸 Brian - Smooth Conversational (US)": {"code": "en-US-BrianMultilingualNeural", "gender": "Male", "lang": "English (US)", "tag": "Conversational"},
    "🇺🇸 Emma - Cheerful & Vibrant (US)": {"code": "en-US-EmmaMultilingualNeural", "gender": "Female", "lang": "English (US)", "tag": "Vibrant / Youth"},
    "🇺🇸 Christopher - Deep & Dramatic Narrator (US)": {"code": "en-US-ChristopherNeural", "gender": "Male", "lang": "English (US)", "tag": "Dramatic / Deep"},
    "🇺🇸 Jenny - Warm & Engaging (US)": {"code": "en-US-JennyNeural", "gender": "Female", "lang": "English (US)", "tag": "Warm / Host"},
    "🇺🇸 Guy - Casual & Friendly (US)": {"code": "en-US-GuyNeural", "gender": "Male", "lang": "English (US)", "tag": "Casual / Social"},
    "🇬🇧 Ryan - Professional British Host (UK)": {"code": "en-GB-RyanNeural", "gender": "Male", "lang": "English (UK)", "tag": "Documentary"},
    "🇬🇧 Sonia - Soft & Empathetic (UK)": {"code": "en-GB-SoniaNeural", "gender": "Female", "lang": "English (UK)", "tag": "Gentle / Caring"},
    "🇮🇳 Neerja - Articulate & Warm Indian English": {"code": "en-IN-NeerjaExpressiveNeural", "gender": "Female", "lang": "English (IN)", "tag": "Articulate / Warm"},
    "🇮🇳 Prabhat - Grounded Indian English": {"code": "en-IN-PrabhatNeural", "gender": "Male", "lang": "English (IN)", "tag": "Conversational"},
    "🇮🇳 Madhur - Deep Emotional Hindi Narrator": {"code": "hi-IN-MadhurNeural", "gender": "Male", "lang": "Hindi (IN)", "tag": "Storyteller / Deep"},
    "🇮🇳 Swara - Calm & Empathetic Hindi": {"code": "hi-IN-SwaraNeural", "gender": "Female", "lang": "Hindi (IN)", "tag": "Meditation / Soft"},
    "🇫🇷 Henri - Cinematic French Narrator": {"code": "fr-FR-HenriNeural", "gender": "Male", "lang": "French (FR)", "tag": "Cinematic"},
    "🇩🇪 Conrad - Powerful German Baritone": {"code": "de-DE-ConradNeural", "gender": "Male", "lang": "German (DE)", "tag": "Audiobook"},
    "🇪🇸 Alvaro - Passionate Spanish Narrator": {"code": "es-ES-AlvaroNeural", "gender": "Male", "lang": "Spanish (ES)", "tag": "Expressive"}
}

def sanitize_speech_text(text: str) -> str:
    """Strips brackets, symbols, and quotes so speech synthesis does not read them out loud."""
    if not text:
        return ""
    cleaned = re.sub(r'[<>{}\[\]\\\/]', ' ', text)
    cleaned = re.sub(r'[\'"`‘’“”]', '', cleaned)
    cleaned = re.sub(r'[@#$%^*+=~|]', ' ', cleaned)
    cleaned = re.sub(r'!+', '.', cleaned)
    cleaned = re.sub(r'\.{2,}', '.', cleaned)
    cleaned = re.sub(r'\?+', '?', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

# ==========================================
# TURBO PARALLEL CHUNKED SYNTHESIS (FAST MODE)
# ==========================================
def _split_text_chunks(text, max_chunk=1000):
    sentences = re.split(r'(?<=[.?!])\s+', text)
    chunks, curr = [], ""
    for s in sentences:
        if len(curr) + len(s) + 1 <= max_chunk:
            curr += (" " if curr else "") + s
        else:
            if curr:
                chunks.append(curr.strip())
            curr = s
    if curr:
        chunks.append(curr.strip())
    return chunks or [text]

async def _synth_one_chunk(chunk, voice_code, rate_str, pitch_str):
    comm = edge_tts.Communicate(chunk, voice_code, rate=rate_str, pitch=pitch_str)
    buf = bytearray()
    async for item in comm.stream():
        if item["type"] == "audio":
            buf.extend(item["data"])
    return bytes(buf)

async def generate_fast_parallel_speech(clean_text, voice_code, rate_str, pitch_str, out_path):
    chunks = _split_text_chunks(clean_text, max_chunk=1000)
    tasks = [_synth_one_chunk(c, voice_code, rate_str, pitch_str) for c in chunks]
    audio_parts = await asyncio.gather(*tasks)
    with open(out_path, "wb") as f:
        for part in audio_parts:
            f.write(part)

# ==========================================
# VOICE LIBRARY (ALL 70+ LANGUAGES & ELEVENLABS)
# ==========================================
EL_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
EL_BASE = "https://api.elevenlabs.io/v1"

LANG_CODES = {
    "Afrikaans": "af", "Arabic": "ar", "Armenian": "hy", "Assamese": "as", "Azerbaijani": "az",
    "Belarusian": "be", "Bengali": "bn", "Bosnian": "bs", "Bulgarian": "bg", "Catalan": "ca",
    "Cebuano": "ceb", "Chichewa": "ny", "Chinese": "zh", "Croatian": "hr", "Czech": "cs",
    "Danish": "da", "Dutch": "nl", "English": "en", "Estonian": "et", "Filipino": "fil",
    "Finnish": "fi", "French": "fr", "Galician": "gl", "Georgian": "ka", "German": "de",
    "Greek": "el", "Gujarati": "gu", "Hausa": "ha", "Hebrew": "he", "Hindi": "hi",
    "Hungarian": "hu", "Icelandic": "is", "Indonesian": "id", "Irish": "ga", "Italian": "it",
    "Japanese": "ja", "Javanese": "jv", "Kannada": "kn", "Kazakh": "kk", "Khmer": "km",
    "Korean": "ko", "Lao": "lo", "Latvian": "lv", "Lithuanian": "lt", "Macedonian": "mk",
    "Malay": "ms", "Malayalam": "ml", "Maltese": "mt", "Marathi": "mr", "Mongolian": "mn",
    "Myanmar (Burmese)": "my", "Nepali": "ne", "Norwegian": "no", "Pashto": "ps", "Persian": "fa",
    "Polish": "pl", "Portuguese": "pt", "Punjabi": "pa", "Romanian": "ro", "Russian": "ru",
    "Serbian": "sr", "Sinhala": "si", "Slovak": "sk", "Slovenian": "sl", "Somali": "so",
    "Spanish": "es", "Sundanese": "su", "Swahili": "sw", "Swedish": "sv", "Tagalog": "tl",
    "Tajik": "tg", "Tamil": "ta", "Telugu": "te", "Thai": "th", "Turkish": "tr",
    "Ukrainian": "uk", "Urdu": "ur", "Uzbek": "uz", "Vietnamese": "vi", "Welsh": "cy",
    "Xhosa": "xh", "Yiddish": "yi", "Yoruba": "yo", "Zulu": "zu",
}
LANG_NAMES = list(LANG_CODES.keys())
EDGE_LANG_ALIAS = {"no": "nb", "tl": "fil"}

SAMPLE_TEXT = {
    "en": "Hello! This is a natural demonstration of my speech synthesis profile.",
    "hi": "नमस्ते! यह मेरी आवाज़ का एक छोटा सा नमूना है।",
    "es": "¡Hola! Esta es una muestra de mi voz.",
    "fr": "Bonjour ! Ceci est un aperçu de ma voix.",
    "de": "Hallo! Das ist eine Hörprobe meiner Stimme.",
    "it": "Ciao! Questo è un esempio della mia voce.",
    "pt": "Olá! Esta é uma amostra da minha voz.",
}

def _featured_voices():
    out = []
    for label, m in MULTILINGUAL_VOICES.items():
        head, _, tail = label.partition(" - ")
        out.append({
            "src": "edge", "id": m["code"], "name": head, "desc": tail,
            "lang": m["code"].split("-")[0], "lang_label": m["lang"],
            "gender": m["gender"], "use_case": m["tag"], "preview": None,
        })
    return out

@st.cache_data(show_spinner=False)
def edge_voices_full():
    try:
        raw = asyncio.run(edge_tts.list_voices())
    except Exception:
        return []
    out = []
    for v in raw:
        short = v["ShortName"]
        out.append({
            "src": "edge", "id": short,
            "name": short.split("-", 2)[-1].replace("Neural", ""),
            "desc": "Free Microsoft neural voice",
            "lang": v["Locale"].split("-")[0],
            "lang_label": v.get("FriendlyName", "").split(" - ")[-1] or v["Locale"],
            "gender": v.get("Gender", ""),
            "use_case": ", ".join(v.get("VoiceTag", {}).get("VoicePersonalities", [])) or "General",
            "preview": None,
        })
    return sorted(out, key=lambda x: (x["lang_label"], x["name"]))

def _apply_filters(voices, lang, gender, search):
    if lang:
        want = EDGE_LANG_ALIAS.get(lang, lang)
        voices = [v for v in voices if v["lang"] == want]
    if gender != "Any":
        voices = [v for v in voices if v["gender"].lower() == gender.lower()]
    s = search.strip().lower()
    if s:
        voices = [v for v in voices if s in (v["name"] + " " + v["desc"] + " " + v["lang_label"] + " " + v["use_case"]).lower()]
    return voices

def _el_check(r):
    if not r.ok:
        raise RuntimeError(f"ElevenLabs error {r.status_code}: {r.text[:300]}")

@st.cache_data(ttl=600, show_spinner=False)
def eleven_fetch_library(key, lang, gender, search):
    params = {"page_size": 60, "language": lang}
    if gender != "Any":
        params["gender"] = gender.lower()
    if search.strip():
        params["search"] = search.strip()
    r = requests.get(f"{EL_BASE}/shared-voices", headers={"xi-api-key": key}, params=params, timeout=40)
    _el_check(r)
    out = []
    for v in r.json().get("voices", []):
        label = (v.get("language") or lang).upper()
        if v.get("accent"):
            label += f' · {v["accent"]}'
        out.append({
            "src": "lib", "id": v["voice_id"], "owner": v.get("public_owner_id"),
            "name": v.get("name", "Voice"), "desc": v.get("description") or "",
            "lang": lang, "lang_label": label,
            "gender": (v.get("gender") or "").title(),
            "use_case": (v.get("use_case") or "").replace("_", " ").title(),
            "preview": v.get("preview_url"),
        })
    return out

def eleven_add_library_voice(v, key):
    if not v.get("owner"):
        return v["id"]
    r = requests.post(
        f"{EL_BASE}/voices/add/{v['owner']}/{v['id']}",
        headers={"xi-api-key": key, "Content-Type": "application/json"},
        json={"new_name": v["name"]}, timeout=60,
    )
    if not r.ok and "already" not in r.text.lower():
        _el_check(r)
    return r.json().get("voice_id", v["id"]) if r.ok else v["id"]

def eleven_tts_bytes(text, voice_id, key):
    last = None
    for model in ("eleven_v3", "eleven_multilingual_v2"):
        r = requests.post(
            f"{EL_BASE}/text-to-speech/{voice_id}",
            headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"},
            json={"text": text, "model_id": model}, timeout=240,
        )
        if r.ok:
            return r.content
        last = r
    _el_check(last)

def _avatar(name):
    h = sum(ord(c) for c in name) % 360
    return (f"<div style='width:32px;height:32px;border-radius:50%;flex-shrink:0;"
            f"background:linear-gradient(135deg,hsl({h},70%,78%),hsl({(h + 70) % 360},70%,58%));'></div>")

def _pick_voice(v):
    st.session_state["selected_voice_obj"] = v

def _set_preview(v, where="top"):
    st.session_state["active_preview_path"] = None
    st.session_state["preview_where"] = where
    st.session_state["preview_row"] = f"{v.get('src')}_{v.get('id')}"
    st.session_state["preview_n"] = st.session_state.get("preview_n", 0) + 1
    if v.get("src") == "clone":
        return
    if v.get("preview"):
        st.session_state["active_preview_path"] = v["preview"]
        return
    try:
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", v["id"])
        prev_file = os.path.join("previews", f"{safe}.mp3")
        if not os.path.exists(prev_file):
            sample = SAMPLE_TEXT.get(v["lang"], SAMPLE_TEXT["en"])
            asyncio.run(generate_fast_parallel_speech(sample, v["id"], "+0%", "+0Hz", prev_file))
        st.session_state["active_preview_path"] = prev_file
    except Exception:
        st.session_state["active_preview_path"] = None

def _play_preview():
    prev = st.session_state.get("active_preview_path")
    if not prev or not (str(prev).startswith("http") or os.path.exists(prev)):
        return
    try:
        holder = st.container(key=f"vlist_play_{st.session_state.get('preview_n', 0)}")
    except TypeError:
        holder = st.container()
    with holder:
        try:
            st.audio(prev, autoplay=True)
        except TypeError:
            st.audio(prev)

def voice_picker():
    sources = ["⭐ Featured", "All free voices"] + (["ElevenLabs Library"] if EL_KEY else [])
    src = st.radio("Voice source", sources, horizontal=True, key="vp_src", label_visibility="collapsed")

    c1, c2 = st.columns([1, 1])
    with c1:
        lang_name = st.selectbox("Language", ["All languages"] + LANG_NAMES, key="vp_lang")
    with c2:
        gender = st.selectbox("Gender", ["Any", "Female", "Male"], key="vp_gender")
        
    search = st.text_input("🔍 Search Voice Library", key="vp_search", placeholder="Search name, accent, style...")
    lang = None if lang_name == "All languages" else LANG_CODES[lang_name]

    voices, err = [], None
    if src.startswith("⭐"):
        voices = _apply_filters(_featured_voices(), lang, gender, search)
    elif src.startswith("All free"):
        voices = _apply_filters(edge_voices_full(), lang, gender, search)
        if not voices and lang:
            err = f"No free Microsoft voices for {lang_name}."
    else:
        try:
            voices = eleven_fetch_library(EL_KEY, lang or "en", gender, search)
        except Exception as e:
            err = str(e)
    if not voices and not err:
        err = "No voices match this filter."

    if err:
        st.info(err)
        return

    st.caption(f"{len(voices)} voices available")
    try:
        box = st.container(height=340, border=True, key="vlist_box")
    except TypeError:
        box = st.container(border=True)
    with box:
        sel = st.session_state["selected_voice_obj"]
        for i, v in enumerate(voices[:80]):
            cols = st.columns([0.8, 3.4, 0.9, 1.8])
            cols[0].markdown(_avatar(v["name"]), unsafe_allow_html=True)
            meta = " · ".join(x for x in [v["lang_label"], v["gender"], v["use_case"]] if x)
            cols[1].markdown(f"<div class='vl-name'>{v['name']}</div><div class='vl-meta'>{meta}</div>", unsafe_allow_html=True)
            
            cols[2].button("▶", key=f"vlist_pv_{v['src']}_{i}", on_click=_set_preview, args=(v, "row"))
            
            is_sel = sel["src"] == v["src"] and sel["id"] == v["id"]
            cols[3].button(
                "✓ Selected" if is_sel else "Select", key=f"vlist_pick_{v['src']}_{i}",
                type="primary" if is_sel else "secondary",
                on_click=_pick_voice, args=(v,),
            )
            
            if st.session_state.get("preview_where") == "row" and st.session_state.get("preview_row") == f"{v['src']}_{v['id']}":
                _play_preview()

if "selected_voice_obj" not in st.session_state:
    st.session_state["selected_voice_obj"] = _featured_voices()[0]

def synthesize_speech(text, voice, speed_pct=0, pitch_pct=0):
    clean_text = sanitize_speech_text(text)
    out_name = f"speech_{int(time.time())}.mp3"
    out_file = os.path.join("outputs", out_name)
    rate_str = f"{int(speed_pct):+d}%"
    pitch_str = f"{int(pitch_pct):+d}Hz"

    if voice["src"] == "clone":
        raise RuntimeError("Voice cloning is not live yet. Please pick a library voice for now.")
    elif voice["src"] == "lib":
        if not EL_KEY:
            raise RuntimeError("ElevenLabs API key is not configured.")
        vid = eleven_add_library_voice(voice, EL_KEY)
        audio = eleven_tts_bytes(clean_text, vid, EL_KEY)
        with open(out_file, "wb") as f:
            f.write(audio)
    else:
        asyncio.run(generate_fast_parallel_speech(clean_text, voice["id"], rate_str, pitch_str, out_file))

    save_history({
        "text": clean_text[:90] + ("..." if len(clean_text) > 90 else ""),
        "voice": voice["name"],
        "date": datetime.datetime.now().strftime("%B %d, %Y - %I:%M %p"),
        "file": out_file,
        "filename": out_name
    })
    return out_file

cloned_files = [os.path.splitext(os.path.basename(f))[0] for f in glob.glob("cloned_voices/*.wav")]

# Sidebar Dock (Desktop & Navigation)
with st.sidebar:
    st.markdown("""<div style="text-align:center;margin-bottom:16px;"><span style="display:inline-block;width:10px;height:10px;background:#0f172a;border-radius:50%;"></span></div>""", unsafe_allow_html=True)
    if st.button("🏠", help="Studio Home"):
        st.session_state["nav_selection"] = "Home"
        st.rerun()
    if st.button("🎙", help="Text to Speech Studio"):
        st.session_state["nav_selection"] = "Text to Speech"
        st.rerun()
    if st.button("📥", help="SnapCraft Media Downloader"):
        st.session_state["nav_selection"] = "SnapCraft Downloader"
        st.rerun()
    if st.button("🧬", help="Voice Cloning (Upcoming)"):
        st.session_state["nav_selection"] = "Voice Creation"
        st.rerun()
    if st.button("📜", help="Generation History"):
        st.session_state["nav_selection"] = "History"
        st.rerun()
    if st.button("ℹ", help="About & Legal Policies"):
        st.session_state["nav_selection"] = "About"
        st.rerun()

# Top Header
clone_status_str = "🚀 Upcoming: Neural Cloud Clone"

st.markdown(f"""
<div class="top-header">
    <div style="font-size:20px; font-weight:800; color:#0f172a;">{st.session_state["nav_selection"]}</div>
    <div style="display:flex; gap:10px; align-items:center;">
        <span class="badge-pill">{clone_status_str}</span>
        <span style="font-weight:600; font-size:11px; color:#64748b;">TonBox AI Studio</span>
    </div>
</div>
""", unsafe_allow_html=True)

def switch_page(pname):
    st.session_state["nav_selection"] = pname
    st.rerun()

def render_adsense_slot(slot_name):
    st.markdown("""
    <div class="adsense-unit">
        <span>Advertisement • Google AdSense Unit</span>
    </div>
    """, unsafe_allow_html=True)

def render_compliance_footer():
    st.markdown("""
    <div class="site-footer">
        <p style="margin-bottom: 6px; font-weight: 600; color: #1e293b;">© 2026 TonBox AI (tonboxai.online). All rights reserved.</p>
        <p style="margin-bottom: 0;">
            Free Unlimited Text to Speech Online & SnapCraft Media Downloader • Engineered for YouTube Shorts & Reels Creators
        </p>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# PAGE 1: HOME
# ==========================================
if st.session_state["nav_selection"] == "Home":
    st.markdown("## Free Unlimited Text to Speech & SnapCraft Media Downloader Online")
    st.write("TonBox AI provides 100% free unlimited neural voiceover synthesis and high-speed social media video downloads with zero character limits and no watermark restrictions.")
    
    render_adsense_slot("Homepage Header")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("### 🎙️ Free Unlimited Text to Speech Studio")
            st.write("Convert scripts to realistic, emotional AI voiceovers across 50+ languages. Enjoy unlimited generations with no sign up required, customizable pitch, speed control, and instant MP3 download.")
            if st.button("Launch Voice Generator", key="h_tts"):
                switch_page("Text to Speech")
    with c2:
        with st.container(border=True):
            st.markdown("### 📥 SnapCraft Media Downloader Suite")
            st.write("Download YouTube Shorts, full videos, Instagram Reels, stories, and photos in 4K, 2K, and 1080p MP4. Fast direct stream extraction without third-party app installations.")
            if st.button("Open Video Downloader", key="h_dl"):
                switch_page("SnapCraft Downloader")

    st.write("")
    with st.container(border=True):
        st.markdown("### Best ElevenLabs Alternative for Creators")
        st.markdown("""
        * **No Monthly Quotas:** Generate lengthy scripts, podcasts, and audiobooks freely up to 5,000 characters per block.
        * **No Sign Up Required:** Instant browser-based text-to-speech converter and video saver without registration barriers.
        * **Clean Natural Speech:** Built-in punctuation parser prevents symbols and quotes from sounding unnatural.
        * **4K/2K/1080p HD Media Extraction:** Fast YouTube Shorts and Reels extraction with high audio bitrate and zero quality loss.
        * **Full Commercial License:** All generated MP3 voiceovers belong to you for monetization on YouTube, Instagram, and TikTok.
        """)
    render_compliance_footer()

# ==========================================
# PAGE 2: TEXT TO SPEECH (5000 CHAR LIMIT & FAST TURBO)
# ==========================================
elif st.session_state["nav_selection"] == "Text to Speech":
    render_adsense_slot("Studio Leaderboard")

    col_left, col_right = st.columns([1.1, 0.9])

    with col_right:
        tab_settings, tab_hist = st.tabs(["⚙️ Voice Selection", "📜 History"])

        with tab_settings:
            c_mode_exp, c_mode_my = st.columns(2)
            with c_mode_exp:
                if st.button("Explore Library", key="btn_switch_explore"):
                    st.session_state["voice_tab_mode"] = "Explore"
                    st.rerun()
            with c_mode_my:
                if st.button("My Voices (Clones)", key="btn_switch_clones"):
                    st.session_state["voice_tab_mode"] = "My voices"
                    st.rerun()

            st.write("")

            if st.session_state["voice_tab_mode"] == "Explore":
                sel_v = st.session_state["selected_voice_obj"]

                st.markdown(f"""
                <div class="voice-card">
                    <div style="display:flex; align-items:center;">
                        <div class="voice-avatar">{(sel_v['gender'] or '?')[0]}</div>
                        <div>
                            <div style="font-weight:700; font-size:13px; color:#0f172a;">{sel_v['name']}</div>
                            <div style="display:flex; gap:6px; margin-top:4px;">
                                <span class="voice-tag">{sel_v['lang_label']}</span>
                                <span class="voice-tag">{sel_v['use_case'] or 'Voice'}</span>
                            </div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                if st.button("▶ Listen Sample Voice", key="btn_sample_preview"):
                    _set_preview(sel_v, "top")

                if st.session_state.get("preview_where") == "top":
                    _play_preview()

                voice_picker()

            elif st.session_state["voice_tab_mode"] == "My voices":
                st.markdown("#### Saved Cloned Voices")
                if not cloned_files:
                    st.info("No customized clones found yet. Switch to 'Voice Creation' to record or upload a sample.")
                else:
                    for cf in cloned_files:
                        with st.container(border=True):
                            c_clone_info, c_clone_act = st.columns([3, 1])
                            with c_clone_info:
                                st.markdown(f"**{cf}**")
                                st.caption("Local Audio Clone")
                            with c_clone_act:
                                if st.button("Use Clone", key=f"use_clone_{cf}"):
                                    st.session_state["selected_voice_obj"] = {
                                        "src": "clone", "id": cf, "name": f"Clone: {cf}", "desc": "Local audio clone",
                                        "lang": "en", "lang_label": "Custom", "gender": "", "use_case": "Clone", "preview": None,
                                    }
                                    st.rerun()

        with tab_hist:
            hist_items = load_history()
            if not hist_items:
                st.info("No audio generated yet.")
            else:
                for idx, item in enumerate(hist_items[:10]):
                    with st.container(border=True):
                        st.markdown(f"**{item['voice']}**")
                        st.caption(f"{item['date']}")
                        st.write(f"*{item['text']}*")
                        if os.path.exists(item['file']):
                            with open(item['file'], "rb") as f:
                                st.audio(f.read(), format="audio/mp3")

    with col_left:
        active_voice = st.session_state["selected_voice_obj"]
        st.markdown(f'<div class="active-badge-indicator">Active Voice Profile: {active_voice["name"]}</div>', unsafe_allow_html=True)
        
        script_input = st.text_area(
            "Script / Text (Max 5,000 Characters):",
            placeholder="Type or paste your narrative script here to produce clean, realistic neural voice synthesis...",
            height=230,
            max_chars=5000,
            key="tts_script_box"
        )
        
        char_len = len(script_input)
        st.markdown(f'<div class="char-counter-pill">{char_len:,} / 5,000 characters</div>', unsafe_allow_html=True)
        st.write("")

        c_speed, c_pitch = st.columns(2)
        with c_speed:
            speed_val = st.slider("Speech Rate / Pace", -50, 50, 0, 5, format="%d%%")
        with c_pitch:
            pitch_val = st.slider("Vocal Pitch Adjust", -30, 30, 0, 5, format="%dHz")

        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        if st.button("✨ GENERATE VOCAL AUDIO (FREE)", key="btn_gen_main"):
            if not script_input.strip():
                st.warning("Please enter some text before generating.")
            elif len(script_input) > 5000:
                st.error("Character limit exceeded! Please keep your text within 5,000 characters.")
            else:
                with st.spinner("Synthesizing neural audio track in turbo mode..."):
                    try:
                        gen_file = synthesize_speech(script_input, active_voice, speed_val, pitch_val)
                        st.session_state["latest_tts_file"] = gen_file
                        st.session_state["latest_tts_voice"] = active_voice["name"]
                    except Exception as e:
                        st.error(f"Generation error: {e}")
        st.markdown('</div>', unsafe_allow_html=True)

        if st.session_state.get("latest_tts_file") and os.path.exists(st.session_state["latest_tts_file"]):
            with open(st.session_state["latest_tts_file"], "rb") as f:
                audio_bytes = f.read()
            st.markdown('<div class="result-audio-box">', unsafe_allow_html=True)
            st.markdown(f"**Output Voiceover Preview ({st.session_state['latest_tts_voice']}):**")
            st.audio(audio_bytes, format="audio/mp3")
            st.download_button(
                label="⬇ Download Voiceover (MP3)",
                data=audio_bytes,
                file_name=os.path.basename(st.session_state["latest_tts_file"]),
                mime="audio/mp3"
            )
            st.markdown('</div>', unsafe_allow_html=True)

    render_compliance_footer()

# =========================================================================
# PAGE 3: SNAPCRAFT MEDIA SUITE (DOWNLOADER - 4K/2K/1080P/720P + AUDIO + THUMB)
# =========================================================================
elif st.session_state["nav_selection"] == "SnapCraft Downloader":
    render_adsense_slot("Downloader Top Leaderboard")
    
    st.markdown("### 📥 SnapCraft Media Downloader")
    st.caption("Sub-second analysis for YouTube Shorts, 4K/2K/1080p/720p Videos, and Instagram Reels.")

    media_url = st.text_input(
        "Paste URL:",
        placeholder="Paste YouTube or Instagram link here...",
        key="media_url_input",
        label_visibility="collapsed"
    )

    c_search, c_clear = st.columns([3, 1])
    with c_search:
        st.markdown('<div class="purple-btn">', unsafe_allow_html=True)
        search_clicked = st.button("⚡ Extract Media", key="btn_extract_media")
        st.markdown('</div>', unsafe_allow_html=True)
    with c_clear:
        if st.button("✕ Clear", key="btn_clear_media"):
            st.session_state["extracted_media_info"] = None
            st.session_state["dl_video_file"] = None
            st.session_state["dl_audio_file"] = None
            st.session_state["dl_thumb_file"] = None
            st.rerun()

    if search_clicked:
        if not media_url.strip():
            st.warning("Please paste a valid media URL first.")
        else:
            with st.spinner("Analyzing media stream (~1s)..."):
                try:
                    st.session_state["dl_video_file"] = None
                    st.session_state["dl_audio_file"] = None
                    st.session_state["dl_thumb_file"] = None
                    st.session_state["extracted_media_info"] = extract(media_url)
                    st.success("Extracted all stream resolutions successfully!")
                except Exception as e:
                    st.error(str(e))

    info = st.session_state.get("extracted_media_info")
    if info:
        st.write("---")
        col_preview, col_actions = st.columns([1, 1.4])
        
        with col_preview:
            thumb = info.get("thumbnail")
            if thumb:
                st.image(thumb, use_container_width=True)

        with col_actions:
            st.markdown(f"**{info.get('title', 'Unknown Title')}**")
            if info.get("duration"):
                st.caption(f"⏱ Duration: {int(info['duration'])} seconds")

        st.write("")

        # --- SECTION 1: VIDEO DOWNLOADER (4K/2K/1080p/720p) ---
        st.markdown('<div class="action-box">', unsafe_allow_html=True)
        st.markdown("#### 🎬 Video Options (All Qualities)")
        vid_qualities = get_video_qualities(info)
        selected_vid = st.selectbox("Select Resolution:", vid_qualities, key="sel_video_q")
        
        st.markdown('<div class="purple-btn">', unsafe_allow_html=True)
        if st.button(f"Prepare Video ({selected_vid})", key="btn_prep_video"):
            with st.spinner(f"Turbo downloading {selected_vid}..."):
                try:
                    st.session_state["dl_video_file"] = download_video(info, selected_vid)
                except Exception as e:
                    st.error(f"Download error: {str(e)}")
        st.markdown('</div>', unsafe_allow_html=True)

        if st.session_state.get("dl_video_file") and os.path.exists(st.session_state["dl_video_file"]):
            with open(st.session_state["dl_video_file"], "rb") as f_v:
                v_bytes = f_v.read()
            st.download_button(
                label=f"⬇ Download MP4 Video ({len(v_bytes) // 1024} KB)",
                data=v_bytes,
                file_name=os.path.basename(st.session_state["dl_video_file"]),
                mime="video/mp4",
                key="btn_save_video"
            )
        st.markdown('</div>', unsafe_allow_html=True)

        # --- SECTION 2: AUDIO EXTRACTOR (320kbps MP3) ---
        st.markdown('<div class="action-box">', unsafe_allow_html=True)
        st.markdown("#### 🎵 Audio Extractor")
        st.caption("320kbps High-Quality Direct MP3")
        
        st.markdown('<div class="green-btn">', unsafe_allow_html=True)
        if st.button("Prepare MP3 Audio", key="btn_prep_audio"):
            with st.spinner("Extracting high-bitrate MP3 audio..."):
                try:
                    st.session_state["dl_audio_file"] = download_audio(info)
                except Exception as e:
                    st.error(f"Audio extract error: {str(e)}")
        st.markdown('</div>', unsafe_allow_html=True)

        if st.session_state.get("dl_audio_file") and os.path.exists(st.session_state["dl_audio_file"]):
            with open(st.session_state["dl_audio_file"], "rb") as f_a:
                a_bytes = f_a.read()
            st.download_button(
                label=f"⬇ Save MP3 Audio ({len(a_bytes) // 1024} KB)",
                data=a_bytes,
                file_name=os.path.basename(st.session_state["dl_audio_file"]),
                mime="audio/mp3",
                key="btn_save_audio"
            )
        st.markdown('</div>', unsafe_allow_html=True)

        # --- SECTION 3: THUMBNAIL DOWNLOADER (ULTRA HD) ---
        st.markdown('<div class="action-box">', unsafe_allow_html=True)
        st.markdown("#### 🖼️ Thumbnail Saver")
        st.caption("Ultra HD / 1080p Maximum Resolution Cover Image")
        
        if st.button("Prepare Ultra HD Thumbnail", key="btn_prep_thumb"):
            with st.spinner("Fetching MaxRes thumbnail..."):
                try:
                    st.session_state["dl_thumb_file"] = download_thumbnail(info)
                except Exception as e:
                    st.error(f"Thumbnail error: {str(e)}")

        if st.session_state.get("dl_thumb_file") and os.path.exists(st.session_state["dl_thumb_file"]):
            with open(st.session_state["dl_thumb_file"], "rb") as f_t:
                t_bytes = f_t.read()
            st.download_button(
                label="⬇ Save MaxRes Thumbnail (JPG)",
                data=t_bytes,
                file_name=os.path.basename(st.session_state["dl_thumb_file"]),
                mime="image/jpeg",
                key="btn_save_thumb"
            )
        st.markdown('</div>', unsafe_allow_html=True)

    render_compliance_footer()

# ==========================================
# PAGE 4: VOICE CLONING (COMING SOON)
# ==========================================
elif st.session_state["nav_selection"] == "Voice Creation":
    st.markdown("## 🧬 Free AI Voice Cloning Studio Online")
    st.info("Instant Voice Cloning models are currently undergoing cloud deployment. You will be able to record or upload a 1-minute audio sample to clone any voice profile for free.")
    
    st.markdown("### Upload Audio Sample")
    uploaded_audio = st.file_uploader("Upload clear voice audio (WAV, MP3)", type=["wav", "mp3"])
    clone_name = st.text_input("Name your voice profile:")
    if st.button("Save Cloned Sample Profile"):
        if uploaded_audio and clone_name:
            save_path = os.path.join("cloned_voices", f"{clone_name}.wav")
            with open(save_path, "wb") as f:
                f.write(uploaded_audio.read())
            st.success(f"Voice sample '{clone_name}' saved to your local library!")
        else:
            st.warning("Please provide both an audio file and a profile name.")
    render_compliance_footer()

# ==========================================
# PAGE 5: HISTORY
# ==========================================
elif st.session_state["nav_selection"] == "History":
    st.markdown("## 📜 Vocal Generation History & Downloads")
    hist_items = load_history()
    if not hist_items:
        st.info("No audio generations recorded yet.")
    else:
        for item in hist_items:
            with st.container(border=True):
                c_hist_details, c_hist_player = st.columns([2, 1])
                with c_hist_details:
                    st.markdown(f"**{item['voice']}**")
                    st.caption(f"{item['date']}")
                    st.write(f"\"{item['text']}\"")
                with c_hist_player:
                    if os.path.exists(item['file']):
                        with open(item['file'], "rb") as f:
                            audio_data = f.read()
                        st.audio(audio_data, format="audio/mp3")
                        st.download_button(
                            label="⬇ Download MP3",
                            data=audio_data,
                            file_name=item['filename'],
                            mime="audio/mp3",
                            key=f"dl_hist_{item['filename']}"
                        )
    render_compliance_footer()

# ==========================================
# PAGE 6: ABOUT & LEGAL POLICIES
# ==========================================
elif st.session_state["nav_selection"] == "About":
    st.markdown("## About TonBox AI Studio — Free Unlimited Speech & Media Tools")
    st.write("TonBox AI (`tonboxai.online`) provides multilingual neural speech generation and creator-focused media utilities designed for low-latency workflow execution.")

    render_adsense_slot("Policy Page Unit")

    with st.container(border=True):
        st.markdown("### Terms of Service & Commercial Usage")
        st.write("All vocal tracks synthesized via TonBox AI carry complete commercial usage rights for video production, social broadcasts, audiobooks, and advertising. Users are strictly prohibited from generating unlawful, infringing, or harmful vocal materials.")

    with st.container(border=True):
        st.markdown("### Privacy Policy")
        st.write("TonBox AI does not sell, retain, or commercially distribute submitted text transcripts or media URLs. All processing takes place ephemerally in active container instances.")
    
    render_compliance_footer()

# ==========================================
# FOOTER: HIGH-DENSITY SEO DOCUMENTATION (INDEXED BY GOOGLEBOT)
# ==========================================
st.divider()
st.markdown("""
### TonBox AI Studio — Free Unlimited Text to Speech Online & HD Video Downloader
**TonBox AI** is an all-in-one creator toolkit offering **free unlimited text to speech online**, a fast **free YouTube video downloader**, and an **Instagram Reels downloader** without watermark restrictions.

#### Core Platform Capabilities:
- **Free Unlimited AI Text to Speech:** Convert long scripts and audiobooks into natural human-like voiceovers with **no character limit**, **no sign-up required**, and zero hidden fees.
- **Top ElevenLabs Free Alternative:** Produce emotional, lifelike voiceovers using neural voice engines across US, UK, and Indian accents in English, Hindi, and Telugu.
- **High-Speed YouTube Shorts Downloader:** Extract and save YouTube Shorts and full videos to HD 1080p MP4 format instantly.
- **Instagram Reels & Story Saver:** Download public Instagram Reels, videos, audio tracks, and profile pictures directly in full resolution.
- **Full Commercial Rights:** Downloaded audio tracks (MP3) and media assets are 100% royalty-free and ready for monetization on YouTube Shorts, TikTok, and Instagram Reels.
""")
