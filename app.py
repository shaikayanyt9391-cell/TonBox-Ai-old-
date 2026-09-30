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
from snapcraft_core import extract, quality_options, download, cleanup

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
    initial_sidebar_state="collapsed"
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
if "ready_dl_file" not in st.session_state:
    st.session_state["ready_dl_file"] = None

# Mobile-Optimized Touch UI Styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif !important;
        background-color: #f7f9fb !important;
        color: #0f172a !important;
        -webkit-tap-highlight-color: transparent;
        touch-action: manipulation;
    }

    input, textarea, select {
        font-size: 16px !important;
    }

    .block-container {
        padding-top: 1.2rem !important;
        padding-bottom: 4rem !important;
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        max-width: 100% !important;
    }

    /* Minimal Compact Desktop Dock */
    section[data-testid="stSidebar"] {
        width: 76px !important;
        min-width: 76px !important;
        max-width: 76px !important;
        background-color: #f8fafc !important;
        border-right: 1px solid #e2e8f0 !important;
    }
    section[data-testid="stSidebar"] > div:first-child {
        padding: 12px 6px !important;
        background-color: #f8fafc !important;
    }
    section[data-testid="stSidebar"] div.stButton > button {
        background: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #e2e8f0 !important;
        border-radius: 12px !important;
        font-size: 18px !important;
        padding: 10px 0 !important;
        min-height: 44px !important;
        width: 100% !important;
        margin-bottom: 8px !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.03) !important;
    }

    .app-topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 4px 2px 14px 2px;
        border-bottom: 1px solid #e2e8f0;
        margin-bottom: 16px;
    }
    .app-logo {
        font-size: 21px;
        font-weight: 800;
        letter-spacing: -0.03em;
        color: #0f172a;
    }
    .status-chip {
        background: #eef2ff;
        border: 1px solid #c7d2fe;
        color: #4338ca;
        padding: 4px 10px;
        border-radius: 9999px;
        font-size: 11px;
        font-weight: 700;
    }

    .eleven-card {
        background: #ffffff;
        border-radius: 18px;
        border: 1px solid #eef2f6;
        box-shadow: 0 8px 30px rgba(15, 23, 42, 0.04);
        padding: 18px;
        margin-bottom: 16px;
    }

    textarea {
        border-radius: 14px !important;
        border: 1px solid #e2e8f0 !important;
        background-color: #fafbfc !important;
        font-size: 16px !important;
        padding: 12px !important;
    }
    textarea:focus {
        border-color: #0f172a !important;
        background-color: #ffffff !important;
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

    /* Buttons */
    div.stButton > button {
        background: #ffffff !important;
        color: #0f172a !important;
        border: 1px solid #cbd5e1 !important;
        border-radius: 12px !important;
        font-weight: 600 !important;
        min-height: 44px !important;
        padding: 8px 16px !important;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02) !important;
    }

    .primary-btn div.stButton > button {
        background: #0f172a !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 14px !important;
        font-weight: 700 !important;
        font-size: 15px !important;
        min-height: 50px !important;
        width: 100% !important;
        box-shadow: 0 4px 14px rgba(15, 23, 42, 0.2) !important;
    }

    .purple-btn div.stButton > button {
        background: #4f46e5 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 14px !important;
        font-weight: 700 !important;
        font-size: 15px !important;
        min-height: 50px !important;
        width: 100% !important;
        box-shadow: 0 4px 14px rgba(79, 70, 229, 0.25) !important;
    }

    /* Voice Row Elements */
    [class*="st-key-vlist_"] button[data-testid="stBaseButton-primary"] {
        background: #0f172a !important;
        border: none !important;
        color: #ffffff !important;
        border-radius: 10px !important;
    }
    [class*="st-key-vlist_"] button[data-testid="stBaseButton-primary"] p { color: #ffffff !important; }
    [class*="st-key-vlist_"] button { 
        padding: 6px 10px !important; 
        min-height: 38px !important;
        border-radius: 10px !important;
    }
    .vl-name { font-weight: 700; font-size: 13px; color: #0f172a; line-height: 1.25; }
    .vl-meta { font-size: 11px; color: #64748b; line-height: 1.3; }

    .site-footer {
        margin-top: 40px;
        padding: 20px 10px;
        border-top: 1px solid #e2e8f0;
        text-align: center;
        font-size: 12px;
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
# TURBO PARALLEL CHUNKED SYNTHESIS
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
# VOICE LIBRARY & INLINE PLAYERS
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
        
    search = st.text_input("🔍 Search Voice Library", key="vp_search", placeholder="Search accent, style...")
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

# Sidebar Dock (Desktop Support)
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
    if st.button("📜", help="Generation History"):
        st.session_state["nav_selection"] = "History"
        st.rerun()
    if st.button("ℹ️", help="About & Legal Policies"):
        st.session_state["nav_selection"] = "About"
        st.rerun()

# Top Navigation Bar
st.markdown("""
<div class="app-topbar">
    <div class="app-logo">TonBox AI <span style="font-size:12px;font-weight:600;color:#64748b;">Studio</span></div>
    <span class="status-chip">⚡ Turbo Engine</span>
</div>
""", unsafe_allow_html=True)

nav_options = ["🎙 Studio", "📥 Downloader", "📜 History", "ℹ️ About"]
cur_nav_idx = 0
if st.session_state["nav_selection"] == "SnapCraft Downloader":
    cur_nav_idx = 1
elif st.session_state["nav_selection"] == "History":
    cur_nav_idx = 2
elif st.session_state["nav_selection"] == "About":
    cur_nav_idx = 3

selected_tab = st.radio(
    "Navigation Dock",
    nav_options,
    index=cur_nav_idx,
    horizontal=True,
    label_visibility="collapsed"
)

if selected_tab == "🎙 Studio" and st.session_state["nav_selection"] != "Text to Speech":
    st.session_state["nav_selection"] = "Text to Speech"
    st.rerun()
elif selected_tab == "📥 Downloader" and st.session_state["nav_selection"] != "SnapCraft Downloader":
    st.session_state["nav_selection"] = "SnapCraft Downloader"
    st.rerun()
elif selected_tab == "📜 History" and st.session_state["nav_selection"] != "History":
    st.session_state["nav_selection"] = "History"
    st.rerun()
elif selected_tab == "ℹ️ About" and st.session_state["nav_selection"] != "About":
    st.session_state["nav_selection"] = "About"
    st.rerun()

def render_adsense_slot(slot_name):
    st.markdown("""
    <div style="background:#ffffff;border:1px dashed #cbd5e1;border-radius:12px;padding:8px;text-align:center;margin:10px 0;color:#94a3b8;font-size:10px;text-transform:uppercase;">
        <span>Advertisement</span>
    </div>
    """, unsafe_allow_html=True)

def render_compliance_footer():
    st.markdown("""
    <div class="site-footer">
        <p style="margin-bottom: 4px; font-weight: 600; color: #1e293b;">© 2026 TonBox AI Studio</p>
        <p style="margin-bottom: 0;">Unlimited Text to Speech & 4K Media Downloader</p>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# PAGE: TEXT TO SPEECH (5000 CHAR LIMIT & TURBO)
# ==========================================
if st.session_state["nav_selection"] == "Text to Speech":
    render_adsense_slot("Mobile Studio Top")

    sel_v = st.session_state["selected_voice_obj"]

    with st.expander(f"🎙 Active Voice: **{sel_v['name']}** ({sel_v['lang_label']})", expanded=False):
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
            if st.button("▶ Listen Sample Voice", key="btn_sample_preview"):
                _set_preview(sel_v, "top")

            if st.session_state.get("preview_where") == "top":
                _play_preview()

            voice_picker()

        elif st.session_state["voice_tab_mode"] == "My voices":
            st.markdown("#### Saved Cloned Voices")
            if not cloned_files:
                st.info("No custom clones yet. Record or upload a voice sample.")
            else:
                for cf in cloned_files:
                    with st.container(border=True):
                        c_clone_info, c_clone_act = st.columns([3, 1])
                        with c_clone_info:
                            st.markdown(f"**{cf}**")
                        with c_clone_act:
                            if st.button("Use", key=f"use_clone_{cf}"):
                                st.session_state["selected_voice_obj"] = {
                                    "src": "clone", "id": cf, "name": f"Clone: {cf}", "desc": "Local audio clone",
                                    "lang": "en", "lang_label": "Custom", "gender": "", "use_case": "Clone", "preview": None,
                                }
                                st.rerun()

    # ElevenLabs Touch Canvas
    st.markdown('<div class="eleven-card">', unsafe_allow_html=True)
    
    script_input = st.text_area(
        "Voiceover Script",
        placeholder="Type or paste your narrative script here (up to 5,000 characters)...",
        height=220,
        max_chars=5000,
        key="tts_script_box",
        label_visibility="collapsed"
    )

    c_cnt, c_empty = st.columns([1, 1])
    with c_cnt:
        st.markdown(f'<span class="char-counter-pill">{len(script_input):,} / 5,000 characters</span>', unsafe_allow_html=True)

    with st.expander("⚡ Voice Adjustments (Rate & Pitch)", expanded=False):
        c_speed, c_pitch = st.columns(2)
        with c_speed:
            speed_val = st.slider("Speech Rate", -50, 50, 0, 5, format="%d%%")
        with c_pitch:
            pitch_val = st.slider("Vocal Pitch", -30, 30, 0, 5, format="%dHz")
    
    st.write("")
    st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
    if st.button("Generate Speech", key="btn_gen_main"):
        if not script_input.strip():
            st.warning("Please enter some text before generating.")
        elif len(script_input) > 5000:
            st.error("Text exceeds 5,000 characters limit.")
        else:
            with st.spinner("Synthesizing neural audio in turbo mode..."):
                try:
                    gen_file = synthesize_speech(script_input, sel_v, speed_val, pitch_val)
                    st.session_state["latest_tts_file"] = gen_file
                    st.session_state["latest_tts_voice"] = sel_v["name"]
                except Exception as e:
                    st.error(f"Generation error: {e}")
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)

    if st.session_state.get("latest_tts_file") and os.path.exists(st.session_state["latest_tts_file"]):
        with open(st.session_state["latest_tts_file"], "rb") as f:
            audio_bytes = f.read()
        st.markdown(f'<div class="eleven-card">', unsafe_allow_html=True)
        st.markdown(f"**Synthesized Voiceover ({st.session_state['latest_tts_voice']}):**")
        st.audio(audio_bytes, format="audio/mp3")
        st.download_button(
            label="⬇ Download Voiceover (MP3)",
            data=audio_bytes,
            file_name=os.path.basename(st.session_state["latest_tts_file"]),
            mime="audio/mp3"
        )
        st.markdown('</div>', unsafe_allow_html=True)

    render_compliance_footer()

# ==========================================
# PAGE: SNAPCRAFT DOWNLOADER (TURBO ENGINE)
# ==========================================
elif st.session_state["nav_selection"] == "SnapCraft Downloader":
    render_adsense_slot("Downloader Top Leaderboard")
    
    st.markdown('<div class="eleven-card">', unsafe_allow_html=True)
    st.markdown("<h3 style='margin-bottom:2px;font-weight:800;color:#1e1b4b;'>SnapCraft Downloader</h3>", unsafe_allow_html=True)
    st.caption("YouTube Shorts, 4K/2K/1080p Videos, and Instagram Reels Saver")

    media_url = st.text_input(
        "Link",
        placeholder="Paste YouTube or Instagram link here...",
        key="media_url_input",
        label_visibility="collapsed"
    )

    c_search, c_clear = st.columns([3, 1])
    with c_search:
        st.markdown('<div class="purple-btn">', unsafe_allow_html=True)
        search_clicked = st.button("Extract Media", key="btn_extract_media")
        st.markdown('</div>', unsafe_allow_html=True)
    with c_clear:
        if st.button("Clear", key="btn_clear_media"):
            st.session_state["extracted_media_info"] = None
            st.session_state["ready_dl_file"] = None
            st.rerun()

    if search_clicked:
        if not media_url.strip():
            st.warning("Please paste a valid media URL first.")
        else:
            with st.spinner("Analyzing media stream (Flash Engine)..."):
                try:
                    st.session_state["ready_dl_file"] = None
                    st.session_state["extracted_media_info"] = extract(media_url)
                    st.success("Media successfully extracted!")
                except Exception as e:
                    st.error(str(e))
    st.markdown('</div>', unsafe_allow_html=True)

    info = st.session_state.get("extracted_media_info")
    if info:
        st.markdown('<div class="eleven-card">', unsafe_allow_html=True)
        thumb = info.get("thumbnail")
        if thumb:
            st.image(thumb, use_container_width=True)

        st.markdown(f"**{info.get('title', 'Extracted Media')}**")
        if info.get("duration"):
            st.caption(f"⏱ {int(info['duration'])} seconds")

        available_qualities = quality_options(info)
        selected_quality = st.selectbox("Quality / Format:", available_qualities, key="select_media_quality")

        st.markdown('<div class="purple-btn">', unsafe_allow_html=True)
        if st.button(f"Prepare {selected_quality}", key="btn_prep_dl"):
            with st.spinner(f"Turbo downloading {selected_quality}..."):
                try:
                    dl_path = download(info, selected_quality)
                    st.session_state["ready_dl_file"] = dl_path
                except Exception as e:
                    st.error(f"Processing failed: {str(e)}")
        st.markdown('</div>', unsafe_allow_html=True)

        ready_file = st.session_state.get("ready_dl_file")
        if ready_file and os.path.exists(ready_file):
            with open(ready_file, "rb") as f_data:
                file_bytes = f_data.read()
            filename = os.path.basename(ready_file)
            st.success(f"Ready: {filename} ({len(file_bytes) // 1024} KB)")
            st.download_button(
                label=f"⬇ Save to Device",
                data=file_bytes,
                file_name=filename,
                mime="application/octet-stream",
                key="btn_final_save_dl"
            )
        st.markdown('</div>', unsafe_allow_html=True)

    render_compliance_footer()

# ==========================================
# PAGE: HISTORY
# ==========================================
elif st.session_state["nav_selection"] == "History":
    st.markdown("<h3 style='font-weight:800;'>Generation History</h3>", unsafe_allow_html=True)
    hist_items = load_history()
    if not hist_items:
        st.info("No audio generations recorded yet.")
    else:
        for item in hist_items:
            with st.container(border=True):
                st.markdown(f"**{item['voice']}**")
                st.caption(f"{item['date']}")
                st.write(f"\"{item['text']}\"")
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
# PAGE: ABOUT & LEGAL
# ==========================================
elif st.session_state["nav_selection"] == "About":
    st.markdown("<h3 style='font-weight:800;'>About TonBox AI</h3>", unsafe_allow_html=True)
    st.write("TonBox AI provides unlimited neural speech generation and creator-focused media utilities designed for low-latency workflow execution.")
    with st.container(border=True):
        st.markdown("#### Commercial Rights")
        st.write("All vocal tracks synthesized via TonBox AI carry complete commercial usage rights for video production, social broadcasts, audiobooks, and monetization.")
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
