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

# Custom Modern Styling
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
# DIVERSE NEURAL VOICES: BALANCED TONALITIES, UNIQUE MODELS & PRESETS
# =========================================================================
VOICE_CATALOG = {
    "🇮🇳 Hindi (हिन्दी) & Hinglish": [
        {"id": "hi-IN-MadhurNeural", "name": "Madhur", "gender": "Male", "pitch": "-1Hz", "rate": "+0%", "desc": "Deep Narrator", "tag": "Shorts / Story"},
        {"id": "hi-IN-SwaraNeural", "name": "Swara", "gender": "Female", "pitch": "+0Hz", "rate": "+0%", "desc": "Warm & Natural", "tag": "Conversational"},
        {"id": "hi-IN-MadhurNeural", "name": "Aarav (Energetic)", "gender": "Male", "pitch": "+4Hz", "rate": "+10%", "desc": "Balanced Fast-Paced", "tag": "YouTube Shorts"},
        {"id": "hi-IN-SwaraNeural", "name": "Kavya (Soft)", "gender": "Female", "pitch": "-2Hz", "rate": "-6%", "desc": "Calm & Gentle", "tag": "Audiobook / Meditation"},
        {"id": "en-IN-PrabhatNeural", "name": "Prabhat (Hinglish)", "gender": "Male", "pitch": "-2Hz", "rate": "+3%", "desc": "Indian English Conversational", "tag": "Tech / Explainer"},
        {"id": "en-IN-NeerjaExpressiveNeural", "name": "Neerja (Expressive)", "gender": "Female", "pitch": "+0Hz", "rate": "+2%", "desc": "Clear Indian Accent", "tag": "Professional / Podcast"},
    ],
    "🇮🇳 Telugu (తెలుగు) & South Indian": [
        {"id": "te-IN-MohanNeural", "name": "Mohan", "gender": "Male", "pitch": "-2Hz", "rate": "+0%", "desc": "Balanced Regional Male", "tag": "Story / News"},
        {"id": "te-IN-ShrutiNeural", "name": "Shruti", "gender": "Female", "pitch": "+0Hz", "rate": "+0%", "desc": "Expressive Telugu Female", "tag": "Shorts / Reels"},
        {"id": "te-IN-MohanNeural", "name": "Charan (Warm)", "gender": "Male", "pitch": "+2Hz", "rate": "+8%", "desc": "Energetic Young Tone", "tag": "Social Media"},
        {"id": "te-IN-ShrutiNeural", "name": "Deepa (Serene)", "gender": "Female", "pitch": "-3Hz", "rate": "-5%", "desc": "Soft & Relaxed", "tag": "Audiobook / Story"},
        {"id": "ta-IN-ValluvarNeural", "name": "Valluvar (Tamil Cross-Accent)", "gender": "Male", "pitch": "-4Hz", "rate": "+0%", "desc": "Deep South Indian Narrator", "tag": "Documentary"},
        {"id": "ta-IN-PallaviNeural", "name": "Pallavi (Tamil Cross-Accent)", "gender": "Female", "pitch": "+1Hz", "rate": "+0%", "desc": "Melodic Female Tone", "tag": "Storytelling"},
    ],
    "🇵🇰 Urdu (اردو) Classic & Modern": [
        {"id": "ur-PK-SalmanNeural", "name": "Salman", "gender": "Male", "pitch": "-3Hz", "rate": "+0%", "desc": "Grounded Urdu Baritone", "tag": "Poetic / Narrative"},
        {"id": "ur-PK-UzmaNeural", "name": "Uzma", "gender": "Female", "pitch": "+0Hz", "rate": "+0%", "desc": "Balanced Melodic Host", "tag": "Story / Audiobooks"},
        {"id": "ur-IN-GulNeural", "name": "Gul", "gender": "Female", "pitch": "+2Hz", "rate": "+5%", "desc": "Indian Urdu Conversational", "tag": "Podcast / Radio"},
        {"id": "ur-PK-SalmanNeural", "name": "Hamza (Paced)", "gender": "Male", "pitch": "+3Hz", "rate": "+9%", "desc": "Energetic Fast Speaker", "tag": "Shorts / Social"},
        {"id": "ur-PK-UzmaNeural", "name": "Mehak (Soft)", "gender": "Female", "pitch": "-2Hz", "rate": "-7%", "desc": "Gentle & Emotive", "tag": "Sad / Emotional"},
        {"id": "ur-IN-GulNeural", "name": "Zeeshan (Natural)", "gender": "Female", "pitch": "-1Hz", "rate": "+0%", "desc": "Formal Clear Host", "tag": "News / Educational"},
    ],
    "🇺🇸 English (US, UK, Indian & Global)": [
        {"id": "en-US-AndrewMultilingualNeural", "name": "Andrew", "gender": "Male", "pitch": "+0Hz", "rate": "+4%", "desc": "Dynamic Modern Storyteller", "tag": "Viral Shorts"},
        {"id": "en-US-AvaMultilingualNeural", "name": "Ava", "gender": "Female", "pitch": "+0Hz", "rate": "+2%", "desc": "Expressive & Natural", "tag": "Commercial / Ads"},
        {"id": "en-US-BrianMultilingualNeural", "name": "Brian", "gender": "Male", "pitch": "-2Hz", "rate": "+0%", "desc": "Smooth Conversational", "tag": "Podcast / Casual"},
        {"id": "en-US-EmmaMultilingualNeural", "name": "Emma", "gender": "Female", "pitch": "+2Hz", "rate": "+6%", "desc": "Vibrant Youth Tone", "tag": "Social / Lifestyle"},
        {"id": "en-US-ChristopherNeural", "name": "Christopher", "gender": "Male", "pitch": "-5Hz", "rate": "-2%", "desc": "Deep Cinematic Baritone", "tag": "Trailers / Drama"},
        {"id": "en-GB-RyanNeural", "name": "Ryan (British)", "gender": "Male", "pitch": "-1Hz", "rate": "+0%", "desc": "Refined British Host", "tag": "Documentary"},
        {"id": "en-GB-SoniaNeural", "name": "Sonia (British)", "gender": "Female", "pitch": "+1Hz", "rate": "-3%", "desc": "Gentle British Warmth", "tag": "Audiobook"},
        {"id": "en-AU-WilliamNeural", "name": "William (Aussie)", "gender": "Male", "pitch": "+0Hz", "rate": "+3%", "desc": "Friendly Australian", "tag": "Travel / Casual"},
        {"id": "en-IN-PrabhatNeural", "name": "Prabhat (Indian)", "gender": "Male", "pitch": "-1Hz", "rate": "+2%", "desc": "Indian English Standard", "tag": "Explainer"},
        {"id": "en-IN-NeerjaExpressiveNeural", "name": "Neerja (Indian)", "gender": "Female", "pitch": "+0Hz", "rate": "+0%", "desc": "Indian English Professional", "tag": "Corporate"},
    ],
    "🇯🇵 Japanese (日本語) Anime & Modern": [
        {"id": "ja-JP-KeitaNeural", "name": "Keita", "gender": "Male", "pitch": "+0Hz", "rate": "+5%", "desc": "Modern Youth Narrator", "tag": "Anime / Shorts"},
        {"id": "ja-JP-NanamiNeural", "name": "Nanami", "gender": "Female", "pitch": "+2Hz", "rate": "+3%", "desc": "Natural Cheerful Host", "tag": "Casual / Friendly"},
        {"id": "ja-JP-DaichiNeural", "name": "Daichi", "gender": "Male", "pitch": "-2Hz", "rate": "+7%", "desc": "Energetic Commercial Tone", "tag": "Promotion / Ads"},
        {"id": "ja-JP-AoiNeural", "name": "Aoi", "gender": "Female", "pitch": "+0Hz", "rate": "-2%", "desc": "Expressive Story Voice", "tag": "Storytelling"},
        {"id": "ja-JP-MayuNeural", "name": "Mayu", "gender": "Female", "pitch": "-3Hz", "rate": "-6%", "desc": "Calm & Relaxing", "tag": "Meditation"},
        {"id": "ja-JP-NaokiNeural", "name": "Naoki", "gender": "Male", "pitch": "-4Hz", "rate": "-1%", "desc": "Deep Resonant Baritone", "tag": "Documentary"},
    ],
    "🇮🇶 Arabic & Iraqi (العربية والعراقية)": [
        {"id": "ar-IQ-BasselNeural", "name": "Bassel (Iraqi)", "gender": "Male", "pitch": "-2Hz", "rate": "+2%", "desc": "Authentic Iraqi Accent", "tag": "Mesopotamian / Story"},
        {"id": "ar-IQ-RanaNeural", "name": "Rana (Iraqi)", "gender": "Female", "pitch": "+1Hz", "rate": "+0%", "desc": "Natural Iraqi Host", "tag": "Conversational"},
        {"id": "ar-SA-HamedNeural", "name": "Hamed (Gulf/Standard)", "gender": "Male", "pitch": "-1Hz", "rate": "+0%", "desc": "Balanced Formal Arabic", "tag": "Documentary"},
        {"id": "ar-SA-ZariyahNeural", "name": "Zariyah (Gulf)", "gender": "Female", "pitch": "+0Hz", "rate": "-3%", "desc": "Expressive Warm Female", "tag": "Audiobook"},
        {"id": "ar-EG-ShakirNeural", "name": "Shakir (Egyptian)", "gender": "Male", "pitch": "-3Hz", "rate": "+4%", "desc": "Resonant Warm Baritone", "tag": "Narrative / Cinema"},
        {"id": "ar-AE-FatimaNeural", "name": "Fatima (Emirati)", "gender": "Female", "pitch": "+2Hz", "rate": "+3%", "desc": "Modern Youth Arabic", "tag": "Social / Podcast"},
    ],
    "🇪🇸 Spanish & Latin America": [
        {"id": "es-ES-AlvaroNeural", "name": "Alvaro (Castilian)", "gender": "Male", "pitch": "-1Hz", "rate": "+3%", "desc": "Spain Expressive Narrator", "tag": "Dynamic"},
        {"id": "es-ES-ElviraNeural", "name": "Elvira (Castilian)", "gender": "Female", "pitch": "+0Hz", "rate": "+0%", "desc": "Spain Natural Female", "tag": "Storytelling"},
        {"id": "es-MX-DaliaNeural", "name": "Dalia (Mexican)", "gender": "Female", "pitch": "+2Hz", "rate": "+5%", "desc": "Latin Conversational", "tag": "Reels / Shorts"},
        {"id": "es-MX-JorgeNeural", "name": "Jorge (Mexican)", "gender": "Male", "pitch": "-2Hz", "rate": "+2%", "desc": "Classic Latin Male", "tag": "Commercial"},
        {"id": "es-AR-TomasNeural", "name": "Tomas (Argentine)", "gender": "Male", "pitch": "-3Hz", "rate": "+0%", "desc": "Warm Argentine Tone", "tag": "Podcast"},
        {"id": "es-CO-GonzaloNeural", "name": "Gonzalo (Colombian)", "gender": "Male", "pitch": "+0Hz", "rate": "+4%", "desc": "Friendly Colombian", "tag": "Casual"},
    ],
    "🇩🇪 German & French European": [
        {"id": "de-DE-ConradNeural", "name": "Conrad (German)", "gender": "Male", "pitch": "-3Hz", "rate": "+0%", "desc": "Deep German Baritone", "tag": "Audiobook"},
        {"id": "de-DE-KatjaNeural", "name": "Katja (German)", "gender": "Female", "pitch": "+0Hz", "rate": "+0%", "desc": "Natural German Female", "tag": "Narrative"},
        {"id": "de-DE-KillianNeural", "name": "Killian (German)", "gender": "Male", "pitch": "+1Hz", "rate": "+5%", "desc": "Modern German Host", "tag": "Podcast"},
        {"id": "fr-FR-HenriNeural", "name": "Henri (French)", "gender": "Male", "pitch": "-2Hz", "rate": "+0%", "desc": "Cinematic French Baritone", "tag": "Narrative"},
        {"id": "fr-FR-DeniseNeural", "name": "Denise (French)", "gender": "Female", "pitch": "+0Hz", "rate": "-2%", "desc": "Elegant French Female", "tag": "Audiobook"},
        {"id": "fr-FR-EloiseNeural", "name": "Eloise (French)", "gender": "Female", "pitch": "+2Hz", "rate": "+4%", "desc": "Young French Host", "tag": "Social / Shorts"},
    ]
}

# ==========================================
# NATURAL HUMAN CADENCE & EXPRESSION PREPROCESSOR
# ==========================================
def sanitize_speech_text(text: str) -> str:
    if not text:
        return ""
    cleaned = re.sub(r'[<>{}\[\]\\\/]', ' ', text)
    cleaned = re.sub(r'[@#$%^*+=~|]', ' ', cleaned)
    cleaned = re.sub(r'["“”\'`‘’]', '', cleaned)
    cleaned = re.sub(r'\s*-\s*', ', ', cleaned)
    cleaned = re.sub(r'\.{3,}', '...', cleaned)
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

# ==========================================
# STUDIO BITRATE SYNTHESIS ENGINE
# ==========================================
async def generate_fast_parallel_speech(clean_text, voice_code, rate_str, pitch_str, out_path):
    paragraphs = [p.strip() for p in clean_text.split("\n") if p.strip()]
    if not paragraphs:
        paragraphs = [clean_text]

    combined_audio = bytearray()
    for para in paragraphs:
        comm = edge_tts.Communicate(
            para, 
            voice_code, 
            rate=rate_str, 
            pitch=pitch_str
        )
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                combined_audio.extend(chunk["data"])

    with open(out_path, "wb") as f:
        f.write(combined_audio)

def _avatar(name):
    h = sum(ord(c) for c in name) % 360
    return (f"<div style='width:32px;height:32px;border-radius:50%;flex-shrink:0;"
            f"background:linear-gradient(135deg,hsl({h},70%,78%),hsl({(h + 70) % 360},70%,58%));'></div>")

def _pick_voice(v):
    st.session_state["selected_voice_obj"] = v

def _set_preview(v):
    st.session_state["active_preview_path"] = None
    try:
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", f"{v['id']}_{v['name']}")
        prev_file = os.path.join("previews", f"{safe}.mp3")
        if not os.path.exists(prev_file):
            sample_phrase = "Hello! This is a natural human demonstration of my voice profile."
            if "hi-IN" in v["id"]: sample_phrase = "नमस्ते! यह मेरी आवाज़ का एक बहुत ही सहज और प्राकृतिक नमूना है।"
            elif "te-IN" in v["id"]: sample_phrase = "నమస్కారం! ఇది నా గొంతు యొక్క సహజమైన ఆడియో నమూనా."
            elif "ur-" in v["id"]: sample_phrase = "ہیلو! یہ میری آواز کا ایک نہایت خوبصورت اور قدرتی نمونہ ہے۔"
            elif "ja-JP" in v["id"]: sample_phrase = "こんにちは！これは私の音声サンプルの自然なデモです。"
            elif "ar-" in v["id"]: sample_phrase = "مرحبا بكم! هذا نموذج صوتي طبيعي وعالي الدقة."
            elif "es-" in v["id"]: sample_phrase = "¡Hola! Esta es una muestra natural de mi voz."
            elif "de-" in v["id"]: sample_phrase = "Hallo! Das ist eine Hörprobe meiner Stimme."
            elif "fr-" in v["id"]: sample_phrase = "Bonjour ! Ceci est un aperçu naturel de ma voix."

            rate_preset = v.get("rate", "+0%")
            pitch_preset = v.get("pitch", "+0Hz")
            asyncio.run(generate_fast_parallel_speech(sample_phrase, v["id"], rate_preset, pitch_preset, prev_file))
        st.session_state["active_preview_path"] = prev_file
    except Exception:
        st.session_state["active_preview_path"] = None

def voice_picker():
    lang_choice = st.selectbox("Select Language Family:", list(VOICE_CATALOG.keys()), key="vp_lang_cat")
    gender_choice = st.selectbox("Filter Voice Tone", ["Any", "Female", "Male"], key="vp_gender_cat")
    
    voices = VOICE_CATALOG[lang_choice]
    if gender_choice != "Any":
        voices = [v for v in voices if v["gender"].lower() == gender_choice.lower()]

    st.caption(f"{len(voices)} realistic neural voices in this section")
    
    # Global audio player container placed outside the iteration loop to prevent duplicate key collisions
    if st.session_state.get("active_preview_path") and os.path.exists(st.session_state["active_preview_path"]):
        with open(st.session_state["active_preview_path"], "rb") as pf:
            st.audio(pf.read(), format="audio/mp3", autoplay=True)

    try:
        box = st.container(height=340, border=True)
    except TypeError:
        box = st.container(border=True)
        
    with box:
        sel = st.session_state.get("selected_voice_obj", VOICE_CATALOG["🇮🇳 Hindi (हिन्दी) & Hinglish"][0])
        for i, v in enumerate(voices):
            cols = st.columns([0.8, 3.4, 0.9, 1.8])
            cols[0].markdown(_avatar(v["name"]), unsafe_allow_html=True)
            meta = f"{v['desc']} · {v['gender']} · {v['tag']}"
            cols[1].markdown(f"<div class='vl-name'>{v['name']}</div><div class='vl-meta'>{meta}</div>", unsafe_allow_html=True)
            
            # Safe per-button unique keys
            if cols[2].button("▶", key=f"vlist_btn_pv_{v['id']}_{i}"):
                _set_preview(v)
                st.rerun()
            
            is_sel = sel.get("name") == v["name"] and sel.get("id") == v["id"]
            if cols[3].button(
                "✓ Active" if is_sel else "Select", 
                key=f"vlist_btn_pick_{v['id']}_{i}",
                type="primary" if is_sel else "secondary"
            ):
                _pick_voice(v)
                st.rerun()

if "selected_voice_obj" not in st.session_state:
    st.session_state["selected_voice_obj"] = VOICE_CATALOG["🇮🇳 Hindi (हिन्दी) & Hinglish"][0]

def synthesize_speech(text, voice, speed_pct=0, pitch_pct=0):
    clean_text = sanitize_speech_text(text)
    out_name = f"speech_{int(time.time())}.mp3"
    out_file = os.path.join("outputs", out_name)
    
    base_rate = int(voice.get("rate", "+0%").replace("%", ""))
    base_pitch = int(voice.get("pitch", "+0Hz").replace("Hz", ""))
    total_rate = base_rate + int(speed_pct)
    total_pitch = base_pitch + int(pitch_pct)
    
    rate_str = f"{total_rate:+d}%"
    pitch_str = f"{total_pitch:+d}Hz"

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
st.markdown(f"""
<div class="top-header">
    <div style="font-size:20px; font-weight:800; color:#0f172a;">{st.session_state["nav_selection"]}</div>
    <div style="display:flex; gap:10px; align-items:center;">
        <span class="badge-pill">⚡ High-Speed Neural Core</span>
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
            st.write("Convert scripts to realistic, emotional AI voiceovers across major languages including Hindi, Telugu, Urdu, English, Japanese, and Arabic (Iraq). Enjoy unlimited generations with no sign-up required.")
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
        * **Hyper-Realistic Neural Intonation:** Human breath pauses and expressive punctuation cadence for YouTube Shorts and audiobooks.
        * **Balanced Tone Portfolios:** Diverse narrator voices across Hindi, Telugu, Urdu, Japanese, Arabic, and English.
        * **No Monthly Quotas:** Generate lengthy scripts freely up to 5,000 characters per block.
        * **No Sign Up Required:** Instant browser-based text-to-speech converter and video saver without registration barriers.
        """)
    render_compliance_footer()

# ==========================================
# PAGE 2: TEXT TO SPEECH STUDIO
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

            if st.button("▶ Listen Active Sample", key="btn_sample_preview_top"):
                _set_preview(sel_v)
                st.rerun()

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
            placeholder="Type or paste your narrative script here to produce clean, natural human voice synthesis...",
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
                with st.spinner("Synthesizing neural audio track with natural human tone..."):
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
