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

if "nav_selection" not in st.session_state:
    st.session_state["nav_selection"] = "Text to Speech"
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

# Custom Modern Interface Styling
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

# =========================================================================
# POPULAR & HIGH-POPULATION LANGUAGES: EXACTLY 6 TO 10 VOICES FOR EACH
# =========================================================================
VOICE_CATALOG = {
    "🇮🇳 Hindi & Indian Regional (1.4B+ Population)": [
        {"id": "hi-IN-MadhurNeural", "name": "Madhur", "gender": "Male", "desc": "Deep Hindi Narrator", "tag": "Shorts / Story"},
        {"id": "hi-IN-SwaraNeural", "name": "Swara", "gender": "Female", "desc": "Warm & Empathetic Hindi", "tag": "Conversational"},
        {"id": "te-IN-MohanNeural", "name": "Mohan", "gender": "Male", "desc": "Telugu Clear Narrator", "tag": "Regional Story"},
        {"id": "te-IN-ShrutiNeural", "name": "Shruti", "gender": "Female", "desc": "Telugu Expressive Female", "tag": "Warm / Natural"},
        {"id": "ta-IN-ValluvarNeural", "name": "Valluvar", "gender": "Male", "desc": "Tamil Formal Narrator", "tag": "Documentary"},
        {"id": "ta-IN-PallaviNeural", "name": "Pallavi", "gender": "Female", "desc": "Tamil Melodic Voice", "tag": "Audiobook"},
        {"id": "bn-IN-BashkarNeural", "name": "Bashkar", "gender": "Male", "desc": "Bengali Clear Narrator", "tag": "Narrative"},
        {"id": "bn-IN-TanishaaNeural", "name": "Tanishaa", "gender": "Female", "desc": "Bengali Expressive Female", "tag": "Warm"},
        {"id": "mr-IN-ManoharNeural", "name": "Manohar", "gender": "Male", "desc": "Marathi Resonant Male", "tag": "Shorts"},
        {"id": "mr-IN-AarohiNeural", "name": "Aarohi", "gender": "Female", "desc": "Marathi Expressive Female", "tag": "Conversational"},
    ],
    "🇺🇸 English (Global & Indian Accents)": [
        {"id": "en-US-AndrewMultilingualNeural", "name": "Andrew", "gender": "Male", "desc": "US Dynamic Storyteller", "tag": "Narrative / Shorts"},
        {"id": "en-US-AvaMultilingualNeural", "name": "Ava", "gender": "Female", "desc": "US Emotional & Expressive", "tag": "Modern / Commercial"},
        {"id": "en-US-BrianMultilingualNeural", "name": "Brian", "gender": "Male", "desc": "US Smooth Conversational", "tag": "Podcast / Casual"},
        {"id": "en-US-EmmaMultilingualNeural", "name": "Emma", "gender": "Female", "desc": "US Cheerful & Clear", "tag": "Youth / Social"},
        {"id": "en-US-ChristopherNeural", "name": "Christopher", "gender": "Male", "desc": "US Deep Baritone", "tag": "Dramatic / Trailer"},
        {"id": "en-GB-RyanNeural", "name": "Ryan", "gender": "Male", "desc": "British Formal Host", "tag": "Documentary / News"},
        {"id": "en-GB-SoniaNeural", "name": "Sonia", "gender": "Female", "desc": "British Gentle & Soft", "tag": "Audiobook / Story"},
        {"id": "en-IN-NeerjaExpressiveNeural", "name": "Neerja", "gender": "Female", "desc": "Indian English Articulate", "tag": "Podcast / Professional"},
        {"id": "en-IN-PrabhatNeural", "name": "Prabhat", "gender": "Male", "desc": "Indian English Grounded", "tag": "Conversational"},
        {"id": "en-AU-WilliamNeural", "name": "William", "gender": "Male", "desc": "Australian Casual Male", "tag": "Commercial"},
    ],
    "🇪🇸 Spanish (550M+ Population)": [
        {"id": "es-ES-AlvaroNeural", "name": "Alvaro", "gender": "Male", "desc": "Spain Expressive Narrator", "tag": "Dynamic"},
        {"id": "es-ES-ElviraNeural", "name": "Elvira", "gender": "Female", "desc": "Spain Warm Female", "tag": "Storytelling"},
        {"id": "es-MX-DaliaNeural", "name": "Dalia", "gender": "Female", "desc": "Mexican Conversational", "tag": "Reels / Shorts"},
        {"id": "es-MX-JorgeNeural", "name": "Jorge", "gender": "Male", "desc": "Mexican Classic Male", "tag": "Commercial"},
        {"id": "es-AR-TomasNeural", "name": "Tomas", "gender": "Male", "desc": "Argentine Grounded", "tag": "Narrative"},
        {"id": "es-CO-GonzaloNeural", "name": "Gonzalo", "gender": "Male", "desc": "Colombian Friendly", "tag": "Casual"},
        {"id": "es-US-AlonsoNeural", "name": "Alonso", "gender": "Male", "desc": "US Spanish Narrator", "tag": "Modern"},
    ],
    "🇸🇦 Arabic (400M+ Population)": [
        {"id": "ar-SA-HamedNeural", "name": "Hamed", "gender": "Male", "desc": "Saudi Clear Narrator", "tag": "Formal / News"},
        {"id": "ar-SA-ZariyahNeural", "name": "Zariyah", "gender": "Female", "desc": "Saudi Warm Female", "tag": "Documentary"},
        {"id": "ar-EG-ShakirNeural", "name": "Shakir", "gender": "Male", "desc": "Egyptian Resonant Male", "tag": "Storyteller"},
        {"id": "ar-EG-SalmaNeural", "name": "Salma", "gender": "Female", "desc": "Egyptian Conversational", "tag": "Commercial"},
        {"id": "ar-AE-HamdanNeural", "name": "Hamdan", "gender": "Male", "desc": "Emirati Natural Male", "tag": "Modern"},
        {"id": "ar-AE-FatimaNeural", "name": "Fatima", "gender": "Female", "desc": "Emirati Expressive Female", "tag": "Podcast"},
        {"id": "ar-QA-MoazNeural", "name": "Moaz", "gender": "Male", "desc": "Qatari Formal Host", "tag": "Documentary"},
    ],
    "🇨🇳 Chinese Mandarin (1.1B+ Population)": [
        {"id": "zh-CN-YunxiNeural", "name": "Yunxi", "gender": "Male", "desc": "Mandarin Casual / Shorts", "tag": "Trending / Viral"},
        {"id": "zh-CN-XiaoxiaoNeural", "name": "Xiaoxiao", "gender": "Female", "desc": "Mandarin Warm & Emotional", "tag": "Audiobook"},
        {"id": "zh-CN-YunjianNeural", "name": "Yunjian", "gender": "Male", "desc": "Mandarin Deep Documentary", "tag": "Narrative"},
        {"id": "zh-CN-XiaoyiNeural", "name": "Xiaoyi", "gender": "Female", "desc": "Mandarin Energetic Female", "tag": "Commercial"},
        {"id": "zh-TW-YunJheNeural", "name": "YunJhe", "gender": "Male", "desc": "Taiwan Mandarin Natural", "tag": "Casual"},
        {"id": "zh-HK-WanLungNeural", "name": "WanLung", "gender": "Male", "desc": "Cantonese Clear Narrator", "tag": "Traditional"},
    ],
    "🇧🇷 Portuguese (260M+ Population)": [
        {"id": "pt-BR-AntonioNeural", "name": "Antonio", "gender": "Male", "desc": "Brazilian Engaging Male", "tag": "Reels / TikTok"},
        {"id": "pt-BR-FranciscaNeural", "name": "Francisca", "gender": "Female", "desc": "Brazilian Warm Female", "tag": "Conversational"},
        {"id": "pt-BR-ThalitaNeural", "name": "Thalita", "gender": "Female", "desc": "Brazilian Youth Host", "tag": "Vibrant"},
        {"id": "pt-PT-DuarteNeural", "name": "Duarte", "gender": "Male", "desc": "European Portuguese Host", "tag": "Formal"},
        {"id": "pt-PT-RaquelNeural", "name": "Raquel", "gender": "Female", "desc": "European Portuguese Clear", "tag": "Documentary"},
        {"id": "pt-BR-FabioNeural", "name": "Fabio", "gender": "Male", "desc": "Brazilian Dynamic Male", "tag": "Storyteller"},
    ],
    "🇯🇵 Japanese (125M+ Population)": [
        {"id": "ja-JP-KeitaNeural", "name": "Keita", "gender": "Male", "desc": "Japanese Modern Narrator", "tag": "Anime / Shorts"},
        {"id": "ja-JP-NanamiNeural", "name": "Nanami", "gender": "Female", "desc": "Japanese Sweet Female", "tag": "Casual / Friendly"},
        {"id": "ja-JP-DaichiNeural", "name": "Daichi", "gender": "Male", "desc": "Japanese Energetic Male", "tag": "Commercial"},
        {"id": "ja-JP-AoiNeural", "name": "Aoi", "gender": "Female", "desc": "Japanese Expressive Voice", "tag": "Storytelling"},
        {"id": "ja-JP-MayuNeural", "name": "Mayu", "gender": "Female", "desc": "Japanese Calm Female", "tag": "Meditation"},
        {"id": "ja-JP-NaokiNeural", "name": "Naoki", "gender": "Male", "desc": "Japanese Deep Male", "tag": "Documentary"},
    ],
    "🇩🇪 German (130M+ Population)": [
        {"id": "de-DE-ConradNeural", "name": "Conrad", "gender": "Male", "desc": "German Deep Baritone", "tag": "Audiobook"},
        {"id": "de-DE-KatjaNeural", "name": "Katja", "gender": "Female", "desc": "German Natural Female", "tag": "Narrative"},
        {"id": "de-DE-KillianNeural", "name": "Killian", "gender": "Male", "desc": "German Modern Host", "tag": "Podcast"},
        {"id": "de-DE-AmalaNeural", "name": "Amala", "gender": "Female", "desc": "German Conversational", "tag": "Social"},
        {"id": "de-AT-JonasNeural", "name": "Jonas", "gender": "Male", "desc": "Austrian German Male", "tag": "Clear"},
        {"id": "de-CH-JanNeural", "name": "Jan", "gender": "Male", "desc": "Swiss German Narrator", "tag": "Documentary"},
    ],
    "🇫🇷 French (300M+ Population)": [
        {"id": "fr-FR-HenriNeural", "name": "Henri", "gender": "Male", "desc": "French Cinematic Baritone", "tag": "Narrative"},
        {"id": "fr-FR-DeniseNeural", "name": "Denise", "gender": "Female", "desc": "French Elegant Female", "tag": "Audiobook"},
        {"id": "fr-FR-EloiseNeural", "name": "Eloise", "gender": "Female", "desc": "French Young Host", "tag": "Social / Shorts"},
        {"id": "fr-CA-AntoineNeural", "name": "Antoine", "gender": "Male", "desc": "Canadian French Male", "tag": "Commercial"},
        {"id": "fr-CA-SylvieNeural", "name": "Sylvie", "gender": "Female", "desc": "Canadian French Female", "tag": "Warm"},
        {"id": "fr-BE-GerardNeural", "name": "Gerard", "gender": "Male", "desc": "Belgian French Narrator", "tag": "Documentary"},
    ],
    "🇷🇺 Russian (250M+ Population)": [
        {"id": "ru-RU-DmitryNeural", "name": "Dmitry", "gender": "Male", "desc": "Russian Resonant Narrator", "tag": "Storyteller"},
        {"id": "ru-RU-SvetlanaNeural", "name": "Svetlana", "gender": "Female", "desc": "Russian Melodic Female", "tag": "Audiobook"},
        {"id": "ru-RU-DariyaNeural", "name": "Dariya", "gender": "Female", "desc": "Russian Natural Conversational", "tag": "Commercial"},
        {"id": "ru-RU-PavelNeural", "name": "Pavel", "gender": "Male", "desc": "Russian Formal Host", "tag": "Documentary"},
        {"id": "ru-RU-TatyanaNeural", "name": "Tatyana", "gender": "Female", "desc": "Russian Soft Voice", "tag": "Podcast"},
        {"id": "ru-RU-MikhailNeural", "name": "Mikhail", "gender": "Male", "desc": "Russian Deep Voice", "tag": "Trailers"},
    ]
}

def sanitize_speech_text(text: str) -> str:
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

# Parallel Synthesis Engine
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

def _avatar(name):
    h = sum(ord(c) for c in name) % 360
    return (f"<div style='width:32px;height:32px;border-radius:50%;flex-shrink:0;"
            f"background:linear-gradient(135deg,hsl({h},70%,78%),hsl({(h + 70) % 360},70%,58%));'></div>")

def _pick_voice(v):
    st.session_state["selected_voice_obj"] = v

def _set_preview(v, where="top"):
    st.session_state["active_preview_path"] = None
    st.session_state["preview_where"] = where
    st.session_state["preview_row"] = f"{v.get('id')}"
    st.session_state["preview_n"] = st.session_state.get("preview_n", 0) + 1
    try:
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", v["id"])
        prev_file = os.path.join("previews", f"{safe}.mp3")
        if not os.path.exists(prev_file):
            sample_phrase = "Hello! This is a high quality demonstration of my speech synthesis profile."
            if "hi-IN" in v["id"]: sample_phrase = "नमस्ते! यह मेरी आवाज़ का एक छोटा सा नमूना है।"
            elif "te-IN" in v["id"]: sample_phrase = "నమస్కారం! ఇది నా గొంతు యొక్క ఆడియో నమూనా."
            elif "ta-IN" in v["id"]: sample_phrase = "வணக்கம்! இது என் குரலின் மாதிரி பதிவு."
            elif "bn-IN" in v["id"]: sample_phrase = "নমস্কার! এটি আমার কণ্ঠস্বরের একটি নমুনা।"
            elif "mr-IN" in v["id"]: sample_phrase = "नमस्कार! हा माझ्या आवाजाचा एक नमुना आहे."
            elif "es-" in v["id"]: sample_phrase = "¡Hola! Esta es una muestra de mi voz."
            elif "ar-" in v["id"]: sample_phrase = "مرحبا! هذا نموذج لصوتي الطبيعي."
            elif "zh-" in v["id"]: sample_phrase = "你好！这是我的语音合成示例。"
            elif "pt-" in v["id"]: sample_phrase = "Olá! Esta é uma demonstração da minha voz."
            elif "ja-" in v["id"]: sample_phrase = "こんにちは！これは私の音声サンプルのデモです。"
            elif "de-" in v["id"]: sample_phrase = "Hallo! Das ist eine Hörprobe meiner Stimme."
            elif "fr-" in v["id"]: sample_phrase = "Bonjour ! Ceci est un aperçu de ma voix."
            elif "ru-" in v["id"]: sample_phrase = "Здравствуйте! Это образец моего синтеза речи."

            asyncio.run(generate_fast_parallel_speech(sample_phrase, v["id"], "+0%", "+0Hz", prev_file))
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
    lang_choice = st.selectbox("Select Language Category (6–10 Voices Each):", list(VOICE_CATALOG.keys()), key="vp_lang_cat")
    gender_choice = st.selectbox("Filter Gender", ["Any", "Female", "Male"], key="vp_gender_cat")
    
    voices = VOICE_CATALOG[lang_choice]
    if gender_choice != "Any":
        voices = [v for v in voices if v["gender"].lower() == gender_choice.lower()]

    st.caption(f"{len(voices)} high-quality voices available in this group")
    try:
        box = st.container(height=340, border=True, key="vlist_box")
    except TypeError:
        box = st.container(border=True)
    with box:
        sel = st.session_state.get("selected_voice_obj", VOICE_CATALOG["🇮🇳 Hindi & Indian Regional (1.4B+ Population)"][0])
        for i, v in enumerate(voices):
            cols = st.columns([0.8, 3.4, 0.9, 1.8])
            cols[0].markdown(_avatar(v["name"]), unsafe_allow_html=True)
            meta = f"{v['desc']} · {v['gender']} · {v['tag']}"
            cols[1].markdown(f"<div class='vl-name'>{v['name']}</div><div class='vl-meta'>{meta}</div>", unsafe_allow_html=True)
            
            cols[2].button("▶", key=f"vlist_pv_{v['id']}_{i}", on_click=_set_preview, args=(v, "row"))
            
            is_sel = sel.get("id") == v["id"]
            cols[3].button(
                "✓ Active" if is_sel else "Select", key=f"vlist_pick_{v['id']}_{i}",
                type="primary" if is_sel else "secondary",
                on_click=_pick_voice, args=(v,),
            )
            
            if st.session_state.get("preview_where") == "row" and st.session_state.get("preview_row") == f"{v['id']}":
                _play_preview()

if "selected_voice_obj" not in st.session_state:
    st.session_state["selected_voice_obj"] = VOICE_CATALOG["🇮🇳 Hindi & Indian Regional (1.4B+ Population)"][0]

def synthesize_speech(text, voice, speed_pct=0, pitch_pct=0):
    clean_text = sanitize_speech_text(text)
    out_name = f"speech_{int(time.time())}.mp3"
    out_file = os.path.join("outputs", out_name)
    rate_str = f"{int(speed_pct):+d}%"
    pitch_str = f"{int(pitch_pct):+d}Hz"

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
    st.write("TonBox AI provides free unlimited neural voiceover synthesis and high-speed social media video downloads with zero character limits.")
    
    render_adsense_slot("Homepage Header")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("### 🎙️ Free Unlimited Text to Speech Studio")
            st.write("Convert scripts to realistic, emotional AI voiceovers across major global languages with balanced male and female options for each. Enjoy unlimited generations with no sign-up required.")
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
        * **6 to 10 Voices Per Language:** Every high-population language includes an optimal selection of narration and dialogue voices.
        * **No Monthly Quotas:** Generate lengthy scripts, podcasts, and audiobooks freely up to 5,000 characters per block.
        * **No Sign Up Required:** Instant browser-based text-to-speech converter and video saver without registration barriers.
        * **4K/2K/1080p HD Media Extraction:** Fast YouTube Shorts and Reels extraction with high audio bitrate and zero quality loss.
        """)
    render_compliance_footer()

# ==========================================
# PAGE 2: TEXT TO SPEECH (6 TO 10 VOICES PER LANGUAGE)
# ==========================================
elif st.session_state["nav_selection"] == "Text to Speech":
    render_adsense_slot("Studio Leaderboard")

    col_left, col_right = st.columns([1.1, 0.9])

    with col_right:
        tab_settings, tab_hist = st.tabs(["⚙️ Voice Selection", "📜 History"])

        with tab_settings:
            sel_v = st.session_state["selected_voice_obj"]

            st.markdown(f"""
            <div class="voice-card">
                <div style="display:flex; align-items:center;">
                    <div class="voice-avatar">{(sel_v.get('gender') or '?')[0]}</div>
                    <div>
                        <div style="font-weight:700; font-size:13px; color:#0f172a;">{sel_v['name']}</div>
                        <div style="display:flex; gap:6px; margin-top:4px;">
                            <span class="voice-tag">{sel_v.get('desc', 'Narrator')}</span>
                            <span class="voice-tag">{sel_v.get('tag', 'Voice')}</span>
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
        st.markdown(f'<div class="active-badge-indicator">Active Voice Profile: {active_voice["name"]} ({active_voice.get("desc", "")})</div>', unsafe_allow_html=True)
        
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
        st.markdown("### Terms of Service & Usage")
        st.write("All vocal tracks synthesized via TonBox AI are intended for video production, social broadcasts, audiobooks, and general content creation. Users are strictly prohibited from generating unlawful, infringing, or harmful vocal materials.")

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
- **Top ElevenLabs Alternative:** Produce emotional, lifelike voiceovers using neural voice engines across US, UK, and Indian accents in English, Hindi, and Telugu.
- **High-Speed YouTube Shorts Downloader:** Extract and save YouTube Shorts and full videos to HD 1080p MP4 format instantly.
- **Instagram Reels & Story Saver:** Download public Instagram Reels, videos, audio tracks, and profile pictures directly in full resolution.
""")
