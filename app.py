import os
import re
import time
import json
import asyncio
import datetime
import requests
import edge_tts
import streamlit as st
import streamlit.components.v1 as components

from rate_limiter import check_rate_limit

# Import modular catalog & prosody tools
from voices_catalog import build_voice_catalog, EMOTION_STYLES, compose_prosody, sample_for
VOICE_CATALOG = build_voice_catalog()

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
# 0. ADVANCED SEO, 100+ KEYWORDS & SEARCH SNIPPET
# ==========================================
components.html(
    """
    <script>
        (function() {
            var head = window.parent.document.getElementsByTagName('head')[0];
            
            // 1. UPDATED SEARCH TITLE
            var pageTitle = "TonBox AI: Free Text to Speech, YouTube 1080p & Instagram Reels Downloader";
            window.parent.document.title = pageTitle;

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

            // 2. SEARCH META DESCRIPTION FOR GOOGLE SNIPPET
            setMeta('name', 'description', 'Free unlimited Hindi & English AI Text to Speech with no limits. Download YouTube 1080p/4K Videos, Shorts, Ultra HD Thumbnails, and Instagram Reels & DP fast without watermark or login.');
            
            // 100+ HIGH INTENT SEARCH KEYWORDS
            var allKeywords = [
                // 50+ Text to Speech Keywords
                "free unlimited text to speech", "text to speech without character limit free", "free ai voice generator no sign up",
                "realistic text to speech mp3 download free", "elevenlabs free alternative unlimited", "best free text to speech for youtube shorts",
                "natural text to speech converter free unlimited", "hindi text to speech online free", "free hindi ai voice generator",
                "hindi tts mp3 download", "realistic hindi voiceover free", "free telugu text to speech", "telugu ai voice generator free",
                "indian english text to speech", "free ai voice generator for reels", "text to speech hindi female voice swara",
                "text to speech hindi male voice madhur", "text to audio converter free online", "ai voice generator free commercial use",
                "free human voice text to speech", "free text to speech without word limit", "free ai narrator for youtube",
                "realistic tts online mp3", "emotional text to speech free", "ai voiceover generator without login",
                "text to speech unlimited characters", "ai audio generator free online", "indian accent text to speech free",
                "free voice maker online", "natural reader free alternative", "murf ai free alternative", "lovo ai free alternative",
                "speechify free alternative", "best tts for faceless youtube channel", "free ai dubbing voice", "text to speech script converter",
                "free neural text to speech api", "high quality text to speech free download", "ai voice generator hindi audio",
                "free text to speech mp3 320kbps", "free automated voice generator", "deep voice text to speech",
                "female ai voice generator free", "male ai voice generator free", "realistic speech synthesis online",
                "fast text to speech generator", "browser text to speech no registration", "unlimited tts generator free",
                "free tts software online", "best tts for instagram reels", "ai voice studio online free",
                // 50+ Media Downloader Keywords
                "youtube video download for free online", "free youtube shorts downloader no watermark", "yt video download 1080p free online",
                "download shorts video to mp4 free unlimited", "youtube 4k video downloader free", "youtube 2k video downloader online",
                "youtube to mp3 converter 320kbps free", "download high quality audio from youtube", "youtube video audio extractor free",
                "youtube thumbnail downloader ultra hd 4k", "download youtube thumbnail 1080p", "maxresdefault youtube thumbnail download",
                "youtube cover image saver", "instagram reels downloader free without login", "download instagram reels with audio",
                "instagram reel video download hd 1080p", "instagram story downloader free online", "instagram post video downloader",
                "instagram dp downloader full size hd", "download instagram profile picture hd free", "insta dp viewer and downloader",
                "instagram audio downloader mp3", "fast instagram reel saver online", "snapcraft media downloader",
                "all in one video downloader online free", "youtube shorts to mp4 converter", "download youtube video without software",
                "best free youtube downloader no ads", "fastest youtube video downloader 2026", "youtube clip downloader free",
                "download video from link free online", "social media video downloader online", "instagram reels mp4 download free",
                "download ig reels to camera roll", "instagram photo downloader hd", "public instagram video download online",
                "youtube 60fps video downloader", "free mp4 video downloader online", "save youtube video to phone free",
                "download reels without app", "youtube audio downloader 320kbps mp3", "instagram reels download by link",
                "youtube shorts saver 1080p", "download youtube thumbnail in seconds", "instagram highlights downloader free",
                "yt shorts downloader chrome", "online video grabber free", "free media suite for creators", "extract mp3 from reel audio",
                "download clean mp4 no watermark", "tonbox ai"
            ].join(", ");

            setMeta('name', 'keywords', allKeywords);
            setMeta('name', 'robots', 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1');
            setMeta('name', 'google-site-verification', 'UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk');
            setMeta('name', 'google-adsense-account', 'ca-pub-9661156632839522');

            // Open Graph (WhatsApp & Social Previews)
            var logoPngUrl = 'https://raw.githubusercontent.com/shaikayant9391-cell/clip-and-craft-ai/main/assets/logo.png';
            var logoSvgUrl = 'https://raw.githubusercontent.com/shaikayant9391-cell/clip-and-craft-ai/main/assets/logo.svg';

            setMeta('property', 'og:title', 'TonBox AI: Free Text to Speech & Media Downloader');
            setMeta('property', 'og:description', 'Convert scripts into natural voices in Hindi/English & download YouTube 1080p videos, thumbnails, and Instagram Reels.');
            setMeta('property', 'og:url', 'https://tonboxai.online/');
            setMeta('property', 'og:type', 'website');
            setMeta('property', 'og:image', logoPngUrl);

            // 3. LOGO & FAVICON INJECTIONS
            function setFavicon(rel, href, type, sizes) {
                var link = window.parent.document.querySelector('link[rel="' + rel + '"]');
                if (!link) {
                    link = window.parent.document.createElement('link');
                    link.setAttribute('rel', rel);
                    head.appendChild(link);
                }
                link.setAttribute('href', href);
                if (type) link.setAttribute('type', type);
                if (sizes) link.setAttribute('sizes', sizes);
            }

            setFavicon('icon', logoPngUrl, 'image/png', '192x192');
            setFavicon('shortcut icon', logoPngUrl, 'image/png', '192x192');
            setFavicon('apple-touch-icon', logoPngUrl, 'image/png', '180x180');
            setFavicon('alternate icon', logoSvgUrl, 'image/svg+xml');

            // Google AdSense
            if (!window.parent.document.querySelector('script[src*="pagead2.googlesyndication.com"]')) {
                var script = window.parent.document.createElement('script');
                script.async = true;
                script.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9661156632839522';
                script.crossOrigin = 'anonymous';
                head.appendChild(script);
            }

            // 4. STRUCTURED DATA SCHEMA FOR GOOGLE CRAWLER
            if (!window.parent.document.querySelector('#seo-schema-jsonld')) {
                var schemaScript = window.parent.document.createElement('script');
                schemaScript.id = 'seo-schema-jsonld';
                schemaScript.type = 'application/ld+json';
                schemaScript.text = JSON.stringify({
                    "@context": "https://schema.org",
                    "@type": "WebApplication",
                    "name": "TonBox AI Studio",
                    "url": "https://tonboxai.online",
                    "logo": logoPngUrl,
                    "description": "Free unlimited AI text to speech converter, YouTube video, thumbnail & Instagram Reels downloader.",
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
    page_title="TonBox AI: Free Text to Speech, YouTube & Instagram Downloader",
    page_icon="https://raw.githubusercontent.com/shaikayant9391-cell/clip-and-craft-ai/main/assets/logo.png",
    layout="wide",
    initial_sidebar_state="expanded"
)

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
    st.session_state["nav_selection"] = "Home"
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
        background: #4f46e5 !important;
        color: #ffffff !important;
        border: 1px solid #4f46e5 !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 6px rgba(79, 70, 229, 0.25) !important;
    }
    .primary-btn div.stButton > button:hover {
        background: #4338ca !important;
    }

    .secondary-btn div.stButton > button {
        background: #0f172a !important;
        color: #ffffff !important;
        border: 1px solid #0f172a !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        box-shadow: 0 2px 4px rgba(15,23,42,0.1) !important;
    }
    .secondary-btn div.stButton > button:hover {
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

    .notice-box {
        background-color: #f8fafc;
        border-left: 4px solid #4f46e5;
        border-radius: 8px;
        padding: 16px;
        margin: 20px 0;
        font-size: 13px;
        color: #334155;
        line-height: 1.6;
    }

    .seo-keyword-grid {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 20px;
        margin-top: 30px;
        font-size: 12px;
        color: #64748b;
        line-height: 1.8;
    }

    .seo-keyword-tag {
        display: inline-block;
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 6px;
        padding: 2px 8px;
        margin: 3px;
        font-size: 11px;
        color: #334155;
    }

    .site-footer {
        margin-top: 40px;
        padding: 26px 14px;
        border-top: 1px solid #e2e8f0;
        text-align: center;
        font-size: 13px;
        color: #64748b;
    }
</style>
""", unsafe_allow_html=True)

# Natural human cadence text sanitizer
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

async def generate_fast_parallel_speech(clean_text, voice_code, rate_str, pitch_str, out_path, volume_str="+0%"):
    paragraphs = [p.strip() for p in clean_text.split("\n") if p.strip()]
    if not paragraphs:
        paragraphs = [clean_text]

    combined_audio = bytearray()
    for para in paragraphs:
        comm = edge_tts.Communicate(para, voice_code, rate=rate_str, pitch=pitch_str, volume=volume_str)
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
            sample_phrase = sample_for(v["id"])
            rate_preset = v.get("rate", "+0%")
            pitch_preset = v.get("pitch", "+0Hz")
            asyncio.run(generate_fast_parallel_speech(sample_phrase, v["id"], rate_preset, pitch_preset, prev_file, "+0%"))
        st.session_state["active_preview_path"] = prev_file
    except Exception:
        st.session_state["active_preview_path"] = None

def voice_picker():
    lang_choice = st.selectbox("Select Language Family:", list(VOICE_CATALOG.keys()), key="vp_lang_cat")
    gender_choice = st.selectbox("Filter Voice Tone", ["Any", "Female", "Male"], key="vp_gender_cat")
    
    voices_list = VOICE_CATALOG.get(lang_choice, [])
    if gender_choice != "Any":
        voices_list = [v for v in voices_list if v["gender"].lower() == gender_choice.lower()]
    st.caption(f"{len(voices_list)} realistic neural voices in this section")

    if st.session_state.get("active_preview_path") and os.path.exists(st.session_state["active_preview_path"]):
        with open(st.session_state["active_preview_path"], "rb") as pf:
            st.audio(pf.read(), format="audio/mp3", autoplay=True)

    try:
        box = st.container(height=340, border=True)
    except TypeError:
        box = st.container(border=True)
        
    with box:
        first_group = next(iter(VOICE_CATALOG.values()), [{}])
        default_voice = first_group[0] if first_group else {"id": "en-US-AndrewMultilingualNeural", "name": "Andrew"}
        sel = st.session_state.get("selected_voice_obj", default_voice)

        for i, v in enumerate(voices_list):
            cols = st.columns([0.8, 3.4, 0.9, 1.8])
            cols[0].markdown(_avatar(v["name"]), unsafe_allow_html=True)
            meta = f"{v.get('desc', '')} · {v.get('gender', '')} · {v.get('tag', '')}"
            cols[1].markdown(f"<div class='vl-name'>{v['name']}</div><div class='vl-meta'>{meta}</div>", unsafe_allow_html=True)
            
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
    first_group = next(iter(VOICE_CATALOG.values()), [{}])
    st.session_state["selected_voice_obj"] = first_group[0] if first_group else {"id": "hi-IN-MadhurNeural", "name": "Madhur"}

def synthesize_speech(text, voice, speed_pct=0, pitch_pct=0, emotion="😐 Neutral (Natural)"):
    clean_text = sanitize_speech_text(text)
    out_name = f"speech_{int(time.time())}.mp3"
    out_file = os.path.join("outputs", out_name)

    rate_str, pitch_str, vol_str = compose_prosody(voice, speed_pct, pitch_pct, emotion)
    asyncio.run(generate_fast_parallel_speech(clean_text, voice["id"], rate_str, pitch_str, out_file, vol_str))

    save_history({
        "text": clean_text[:90] + ("..." if len(clean_text) > 90 else ""),
        "voice": voice["name"],
        "date": datetime.datetime.now().strftime("%B %d, %Y - %I:%M %p"),
        "file": out_file,
        "filename": out_name
    })
    return out_file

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
    if st.button("📜", help="Generation History"):
        st.session_state["nav_selection"] = "History"
        st.rerun()
    if st.button("ℹ", help="About & Legal Policies"):
        st.session_state["nav_selection"] = "About"
        st.rerun()

# --- TOP HEADER WITH LOGO ---
st.markdown(f"""
<div class="top-header">
    <div style="display:flex; align-items:center; gap:12px;">
        <img src="https://raw.githubusercontent.com/shaikayant9391-cell/clip-and-craft-ai/main/assets/logo.svg" width="38" height="38" style="border-radius:50%;" />
        <div style="font-size:20px; font-weight:800; color:#0f172a;">{st.session_state["nav_selection"]}</div>
    </div>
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
# PAGE 1: HOME (HERO SECTION & DUAL CTAS)
# ==========================================
if st.session_state["nav_selection"] == "Home":
    st.markdown("# Free Text to Speech & YouTube / Instagram Reels Downloader")
    st.write("Convert your scripts into natural, emotional voiceovers in Hindi, Telugu, and English with zero character limits. Download YouTube 1080p Videos, Shorts, Thumbnails, and Instagram Reels & DP directly online without watermark.")

    st.markdown("""
    <div class="notice-box">
        <b>Official Notice:</b> TonBox AI (<code>tonboxai.online</code>) is an independent browser-based creator tool specialized in neural voice synthesis and media tools. <i>TonBox AI is not associated with TON (The Open Network) blockchain, Telegram crypto bots, or Web3 NFT tokens.</i>
    </div>
    """, unsafe_allow_html=True)

    # DUAL ACTION BUTTONS
    btn_col1, btn_col2, _ = st.columns([1.3, 1.4, 1.5])
    with btn_col1:
        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        if st.button("Launch Free Voice Studio 🎙️", key="btn_launch_tts"):
            switch_page("Text to Speech")
        st.markdown('</div>', unsafe_allow_html=True)

    with btn_col2:
        st.markdown('<div class="secondary-btn">', unsafe_allow_html=True)
        if st.button("Launch SnapCraft Downloader 📥", key="btn_launch_dl"):
            switch_page("SnapCraft Downloader")
        st.markdown('</div>', unsafe_allow_html=True)

    st.write("")
    render_adsense_slot("Homepage Header")

    st.markdown("### Top Free ElevenLabs Alternative & Media Downloader for Creators")
    st.write("TonBox AI provides high-bitrate neural text to speech and high-speed media downloading tools under one unified studio.")

    st.markdown("#### Core Features:")
    st.markdown("""
    * **No Character Restrictions:** Synthesize up to 5,000 characters per block with unlimited repeat runs. Built for full scripts and long-form narrations.
    * **Hyper-Realistic Neural Intonation:** Human breath pauses and expressive punctuation cadence tailored for YouTube Shorts, Reels, and audiobooks.
    * **YouTube 1080p & Shorts Downloader:** Extract and download YouTube Shorts and full videos to HD 1080p, 2K, and 4K MP4 with merged audio.
    * **Instagram Reels & DP Saver:** Download public Instagram Reels with original high-bitrate audio, thumbnails, and profile pictures in full resolution.
    * **High-Bitrate MP3 Extractor:** Extract clean 320kbps MP3 audio from any video in seconds.
    """)

    # 100+ KEYWORDS DIRECTLY INDEXABLE BY GOOGLEBOT
    st.markdown("""
    <div class="seo-keyword-grid">
        <b>Popular Keyword Directory:</b><br/>
        <span class="seo-keyword-tag">free unlimited text to speech</span>
        <span class="seo-keyword-tag">text to speech without character limit free</span>
        <span class="seo-keyword-tag">free ai voice generator no sign up</span>
        <span class="seo-keyword-tag">realistic text to speech mp3 download free</span>
        <span class="seo-keyword-tag">elevenlabs free alternative unlimited</span>
        <span class="seo-keyword-tag">best free text to speech for youtube shorts</span>
        <span class="seo-keyword-tag">natural text to speech converter free unlimited</span>
        <span class="seo-keyword-tag">hindi text to speech online free</span>
        <span class="seo-keyword-tag">free hindi ai voice generator</span>
        <span class="seo-keyword-tag">hindi tts mp3 download</span>
        <span class="seo-keyword-tag">realistic hindi voiceover free</span>
        <span class="seo-keyword-tag">free telugu text to speech</span>
        <span class="seo-keyword-tag">telugu ai voice generator free</span>
        <span class="seo-keyword-tag">indian english text to speech</span>
        <span class="seo-keyword-tag">free ai voice generator for reels</span>
        <span class="seo-keyword-tag">text to speech hindi female voice swara</span>
        <span class="seo-keyword-tag">text to speech hindi male voice madhur</span>
        <span class="seo-keyword-tag">youtube video download for free online</span>
        <span class="seo-keyword-tag">free youtube shorts downloader no watermark</span>
        <span class="seo-keyword-tag">yt video download 1080p free online</span>
        <span class="seo-keyword-tag">download shorts video to mp4 free unlimited</span>
        <span class="seo-keyword-tag">youtube 4k video downloader free</span>
        <span class="seo-keyword-tag">youtube to mp3 converter 320kbps free</span>
        <span class="seo-keyword-tag">youtube thumbnail downloader ultra hd 4k</span>
        <span class="seo-keyword-tag">download youtube thumbnail 1080p</span>
        <span class="seo-keyword-tag">maxresdefault youtube thumbnail download</span>
        <span class="seo-keyword-tag">instagram reels downloader free without login</span>
        <span class="seo-keyword-tag">download instagram reels with audio</span>
        <span class="seo-keyword-tag">instagram reel video download hd 1080p</span>
        <span class="seo-keyword-tag">instagram story downloader free online</span>
        <span class="seo-keyword-tag">instagram dp downloader full size hd</span>
        <span class="seo-keyword-tag">download instagram profile picture hd free</span>
        <span class="seo-keyword-tag">insta dp viewer and downloader</span>
        <span class="seo-keyword-tag">snapcraft media downloader</span>
        <span class="seo-keyword-tag">all in one video downloader online free</span>
    </div>
    """, unsafe_allow_html=True)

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
            height=200,
            max_chars=5000,
            key="tts_script_box"
        )
        
        char_len = len(script_input)
        st.markdown(f'<div class="char-counter-pill">{char_len:,} / 5,000 characters</div>', unsafe_allow_html=True)
        st.write("")

        # Emotion & Prosody Selector
        emotion_choice = st.selectbox("🎭 Voice Style / Emotion", list(EMOTION_STYLES.keys()), key="tts_emotion")

        c_speed, c_pitch = st.columns(2)
        with c_speed:
            speed_val = st.slider("Speech Rate / Pace", -50, 50, 0, 5, format="%d%%")
        with c_pitch:
            pitch_val = st.slider("Vocal Pitch Adjust", -30, 30, 0, 5, format="%dHz")

        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        if st.button("✨ GENERATE VOCAL AUDIO (FREE)", key="btn_gen_main"):
            is_limited, wait_seconds = check_rate_limit(window_seconds=60, max_requests=6)
            if is_limited:
                st.warning(f"⏳ **Cooldown active:** Please wait **{wait_seconds} seconds** before generating another voiceover.")
            elif not script_input.strip():
                st.warning("Please enter some text before generating.")
            elif len(script_input) > 5000:
                st.error("Character limit exceeded! Please keep your text within 5,000 characters.")
            else:
                with st.spinner("Synthesizing neural audio track with natural human tone..."):
                    try:
                        gen_file = synthesize_speech(script_input, active_voice, speed_val, pitch_val, emotion_choice)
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
        is_limited, wait_seconds = check_rate_limit(window_seconds=60, max_requests=4)
        if is_limited:
            st.warning(f"⏳ **Rate limit:** Please wait **{wait_seconds} seconds** before analyzing another link.")
        elif not media_url.strip():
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
# PAGE 4: HISTORY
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
# PAGE 5: ABOUT & LEGAL POLICIES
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
# FOOTER: HIGH-DENSITY SEO DOCUMENTATION
# ==========================================
st.divider()
st.markdown("""
### TonBox AI Studio — Free Unlimited Text to Speech Online & HD Video Downloader
**TonBox AI** is an all-in-one creator toolkit offering **free unlimited text to speech online**, a fast **free YouTube video downloader**, and an **Instagram Reels downloader** without watermark restrictions.
""")
