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

# Core Downloader Engine Import
from snapcraft_core import extract, quality_options, download, cleanup

# ==========================================
# 0. ADVANCED SEO INJECTION, ADSENSE & ADS.TXT
# ==========================================
components.html(
    """
    <script>
        (function() {
            var head = window.parent.document.getElementsByTagName('head')[0];
            
            // Document Title
            window.parent.document.title = "TonBox AI — Free Unlimited Text to Speech Online & HD Video Downloader";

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
if "selected_library_voice" not in st.session_state:
    st.session_state["selected_library_voice"] = "🇺🇸 Ava - Expressive & Emotional (US)"
if "latest_tts_file" not in st.session_state:
    st.session_state["latest_tts_file"] = None
if "latest_tts_voice" not in st.session_state:
    st.session_state["latest_tts_voice"] = ""
if "snapcraft_tab" not in st.session_state:
    st.session_state["snapcraft_tab"] = "Video"
if "extracted_media_info" not in st.session_state:
    st.session_state["extracted_media_info"] = None
if "ready_dl_file" not in st.session_state:
    st.session_state["ready_dl_file"] = None
if "dl_url_input" not in st.session_state:
    st.session_state["dl_url_input"] = ""

# Unified Styling (11Labs Studio + SnapCraft Purple Theme)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
    
    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, sans-serif !important;
        background-color: #fcfcfd !important;
        color: #0f172a !important;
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

    /* SnapCraft Purple Downloader Button Theme */
    .snapcraft-search-btn div.stButton > button {
        background: #4f46e5 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        font-weight: 800 !important;
        font-size: 16px !important;
        padding: 12px 24px !important;
        letter-spacing: 0.05em !important;
        box-shadow: 0 4px 14px rgba(79, 70, 229, 0.3) !important;
    }
    .snapcraft-search-btn div.stButton > button:hover {
        background: #4338ca !important;
    }

    .snapcraft-action-btn div.stButton > button {
        background: #4f46e5 !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 700 !important;
        padding: 10px 18px !important;
    }
    .snapcraft-action-btn div.stButton > button:hover {
        background: #4338ca !important;
    }

    .snapcraft-box {
        background: #f8fafc;
        border: 1px solid #e2e8f0;
        border-radius: 18px;
        padding: 24px;
        margin-top: 10px;
    }

    .result-audio-box {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 16px;
        padding: 18px;
        margin-top: 20px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.03);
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

async def generate_edge_speech(text, voice_code, rate_str, pitch_str, out_path):
    clean_text = sanitize_speech_text(text)
    communicate = edge_tts.Communicate(clean_text, voice_code, rate=rate_str, pitch=pitch_str)
    await communicate.save(out_path)

def synthesize_speech(text, voice_label, speed_pct=0, pitch_pct=0):
    out_name = f"speech_{int(time.time())}.mp3"
    out_file = os.path.join("outputs", out_name)
    rate_str = f"{int(speed_pct):+d}%"
    pitch_str = f"{int(pitch_pct):+d}Hz"

    target_code = "en-US-AvaMultilingualNeural"
    if voice_label in MULTILINGUAL_VOICES:
        target_code = MULTILINGUAL_VOICES[voice_label]["code"]

    asyncio.run(generate_edge_speech(text, target_code, rate_str, pitch_str, out_file))

    save_history({
        "text": text[:90] + ("..." if len(text) > 90 else ""),
        "voice": voice_label,
        "date": datetime.datetime.now().strftime("%B %d, %Y - %I:%M %p"),
        "file": out_file,
        "filename": out_name
    })
    return out_file

cloned_files = [os.path.splitext(os.path.basename(f))[0] for f in glob.glob("cloned_voices/*.wav")]

# Sidebar Dock
with st.sidebar:
    st.markdown("""<div style="text-align:center;margin-bottom:16px;"><span style="display:inline-block;width:10px;height:10px;background:#0f172a;border-radius:50%;"></span></div>""", unsafe_allow_html=True)
    if st.button("🏠", help="Studio Home"):
        st.session_state["nav_selection"] = "Home"
        st.rerun()
    if st.button("🎙️", help="Free Unlimited Text to Speech Studio"):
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
    if st.button("ℹ️", help="About & Legal Policies"):
        st.session_state["nav_selection"] = "About"
        st.rerun()

# Top Header
clone_status_str = "🚀 Upcoming: Neural Cloud Clone"

st.markdown(f"""
<div class="top-header">
    <div style="font-size:22px; font-weight:800; color:#0f172a;">{st.session_state["nav_selection"]}</div>
    <div style="display:flex; gap:12px; align-items:center;">
        <span class="badge-pill">{clone_status_str}</span>
        <span style="font-weight:600; font-size:12px; color:#64748b;">TonBox AI • Free Unlimited Studio</span>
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
        <p style="margin-bottom: 8px; font-weight: 600; color: #1e293b;">© 2026 TonBox AI (tonboxai.online). All rights reserved.</p>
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
            st.write("Download YouTube Shorts, full videos, Instagram Reels, stories, and photos in HD 1080p MP4. Fast direct stream extraction without third-party app installations.")
            if st.button("Open Video Downloader", key="h_dl"):
                switch_page("SnapCraft Downloader")

    st.write("")
    with st.container(border=True):
        st.markdown("### Best ElevenLabs Alternative for Creators")
        st.markdown("""
        * **No Character Limits:** Generate lengthy scripts, podcasts, and audiobooks freely without hitting monthly quotas.
        * **No Sign Up Required:** Instant browser-based text-to-speech converter and video saver without registration barriers.
        * **Clean Natural Speech:** Built-in punctuation parser prevents symbols and quotes from sounding unnatural.
        * **1080p HD Media Extraction:** Fast YouTube Shorts and Reels extraction with high audio bitrate and zero quality loss.
        * **Full Commercial License:** All generated MP3 voiceovers belong to you for monetization on YouTube, Instagram, and TikTok.
        """)
    render_compliance_footer()

# ==========================================
# PAGE 2: TEXT TO SPEECH (EXPRESSIVE EMOTIONS)
# ==========================================
elif st.session_state["nav_selection"] == "Text to Speech":
    render_adsense_slot("Studio Leaderboard")

    col_left, col_right = st.columns([3, 2])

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
                cur_v = st.session_state["selected_library_voice"]
                if cur_v not in MULTILINGUAL_VOICES:
                    cur_v = "🇺🇸 Ava - Expressive & Emotional (US)"
                    st.session_state["selected_library_voice"] = cur_v
                sel_meta = MULTILINGUAL_VOICES[cur_v]

                st.markdown(f"""
                <div class="voice-card">
                    <div style="display:flex; align-items:center;">
                        <div class="voice-avatar">{sel_meta['gender'][0]}</div>
                        <div>
                            <div style="font-weight:700; font-size:13px; color:#0f172a;">{cur_v.split(' - ')[0]}</div>
                            <div style="display:flex; gap:6px; margin-top:4px;">
                                <span class="voice-tag">{sel_meta['lang']}</span>
                                <span class="voice-tag">{sel_meta['tag']}</span>
                            </div>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)

                if st.button("▶ Listen Sample Voice", key="btn_sample_preview"):
                    try:
                        clean_fname = "".join(c for c in cur_v if c.isalnum() or c == "_")
                        prev_file = os.path.join("previews", f"{clean_fname}.mp3")
                        if not os.path.exists(prev_file):
                            asyncio.run(generate_edge_speech("Hello! This is a natural demonstration of my speech synthesis profile.", sel_meta["code"], "+0%", "+0Hz", prev_file))
                        st.session_state["active_preview_path"] = prev_file
                    except Exception as e:
                        st.warning(f"Preview error: {e}")

                if st.session_state.get("active_preview_path") and os.path.exists(st.session_state["active_preview_path"]):
                    st.audio(st.session_state["active_preview_path"])

                search_v = st.text_input("🔍 Search Voice Library", "", placeholder="Search accent, language, style...")
                filtered_k = [k for k in MULTILINGUAL_VOICES.keys() if search_v.lower() in k.lower() or search_v.lower() in MULTILINGUAL_VOICES[k]["lang"].lower() or search_v.lower() in MULTILINGUAL_VOICES[k]["tag"].lower()]

                st.markdown("#### Choose From Library:")
                for v_name in filtered_k[:8]:
                    v_info = MULTILINGUAL_VOICES[v_name]
                    with st.container(border=True):
                        c_card_info, c_card_act = st.columns([3, 1])
                        with c_card_info:
                            st.markdown(f"**{v_name.split(' - ')[0]}**")
                            st.caption(f"{v_info['lang']} • {v_info['tag']}")
                        with c_card_act:
                            if st.button("Select", key=f"sel_{v_name}"):
                                st.session_state["selected_library_voice"] = v_name
                                st.rerun()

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
                                    st.session_state["selected_library_voice"] = f"Clone: {cf}"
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
        active_voice = st.session_state["selected_library_voice"]
        st.markdown(f'<div class="active-badge-indicator">Active Voice Profile: {active_voice}</div>', unsafe_allow_html=True)
        
        script_input = st.text_area(
            "Script / Text (Unlimited Characters):",
            placeholder="Type or paste your narrative script here to produce clean, realistic neural voice synthesis without limits...",
            height=260
        )

        c_speed, c_pitch = st.columns(2)
        with c_speed:
            speed_val = st.slider("Speech Rate / Pace", -50, 50, 0, 5, format="%d%%")
        with c_pitch:
            pitch_val = st.slider("Vocal Pitch Adjust", -30, 30, 0, 5, format="%dHz")

        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        if st.button("✨ GENERATE VOCAL AUDIO (FREE)", key="btn_gen_main"):
            if not script_input.strip():
                st.warning("Please enter some text before generating.")
            else:
                with st.spinner("Synthesizing neural audio track..."):
                    try:
                        gen_file = synthesize_speech(script_input, active_voice, speed_val, pitch_val)
                        st.session_state["latest_tts_file"] = gen_file
                        st.session_state["latest_tts_voice"] = active_voice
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

# ==========================================
# PAGE 3: SNAPCRAFT MEDIA SUITE (ORIGINAL PURPLE THEMED DOWNLOADER)
# ==========================================
elif st.session_state["nav_selection"] == "SnapCraft Downloader":
    render_adsense_slot("Downloader Top Leaderboard")
    
    # 1. Category Tab Bar (Original SnapCraft Icon Selector)
    snap_tabs = [
        ("Video", "▶ Video"),
        ("Reels", "▷ Reels"),
        ("Photo", "🖼 Photo"),
        ("DP", "👤 DP"),
        ("Stories", "🔖 Stories"),
        ("Highlights", "🎯 Highlights")
    ]

    pill_cols = st.columns(len(snap_tabs))
    for i, (tab_id, tab_label) in enumerate(snap_tabs):
        with pill_cols[i]:
            is_active = (st.session_state["snapcraft_tab"] == tab_id)
            btn_type = "primary" if is_active else "secondary"
            if st.button(tab_label, key=f"pill_{tab_id}", type=btn_type):
                st.session_state["snapcraft_tab"] = tab_id
                st.session_state["extracted_media_info"] = None
                st.session_state["ready_dl_file"] = None
                st.rerun()

    active_tab = st.session_state["snapcraft_tab"]

    # 2. Main Action Card Container
    with st.container():
        st.markdown('<div class="snapcraft-box">', unsafe_allow_html=True)

        if active_tab == "DP":
            st.markdown("<h2 style='text-align:center; font-weight:800; color:#1e1b4b; margin-bottom:4px;'>Instagram DP Download</h2>", unsafe_allow_html=True)
            st.markdown("<p style='text-align:center; font-weight:700; color:#4f46e5; margin-bottom:20px;'>Please enter only Profile URL. Not Username !</p>", unsafe_allow_html=True)
            placeholder_text = "https://www.instagram.com/username/"
        elif active_tab == "Reels":
            st.markdown("<h2 style='text-align:center; font-weight:800; color:#1e1b4b; margin-bottom:4px;'>Instagram Reel Download</h2>", unsafe_allow_html=True)
            st.markdown("<p style='text-align:center; font-weight:700; color:#4f46e5; margin-bottom:20px;'>Paste public Instagram Reel link below</p>", unsafe_allow_html=True)
            placeholder_text = "https://www.instagram.com/reel/..."
        else:
            st.markdown(f"<h2 style='text-align:center; font-weight:800; color:#1e1b4b; margin-bottom:4px;'>Online {active_tab} Download</h2>", unsafe_allow_html=True)
            st.markdown("<p style='text-align:center; font-weight:700; color:#4f46e5; margin-bottom:20px;'>Paste valid YouTube / Instagram link below</p>", unsafe_allow_html=True)
            placeholder_text = "Paste valid link here..."

        # Input and Clear Controls
        c_input, c_clear = st.columns([5, 1])
        with c_input:
            input_val = st.text_input(
                "Link",
                value=st.session_state["dl_url_input"],
                placeholder=placeholder_text,
                label_visibility="collapsed",
                key="input_target_url"
            )
        with c_clear:
            if st.button("✖ Clear", key="btn_clear_url"):
                st.session_state["dl_url_input"] = ""
                st.session_state["extracted_media_info"] = None
                st.session_state["ready_dl_file"] = None
                st.rerun()

        # Search / Extract Action Button (Original Purple Full-Width Style)
        st.markdown('<div class="snapcraft-search-btn">', unsafe_allow_html=True)
        if st.button("🔄 SEARCH", key="btn_snapcraft_search"):
            if not input_val.strip():
                st.warning("Please enter a valid link first.")
            else:
                with st.spinner("Extracting media stream details..."):
                    try:
                        st.session_state["dl_url_input"] = input_val.strip()
                        st.session_state["ready_dl_file"] = None
                        st.session_state["extracted_media_info"] = extract(input_val.strip())
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))
        st.markdown('</div>', unsafe_allow_html=True)
        st.markdown('</div>', unsafe_allow_html=True)

    # 3. Dynamic Quality & Media Delivery Card
    info = st.session_state.get("extracted_media_info")
    if info:
        st.write("")
        with st.container(border=True):
            col_preview, col_actions = st.columns([1, 2])
            
            with col_preview:
                thumb = info.get("thumbnail")
                if thumb:
                    st.image(thumb, use_container_width=True)

            with col_actions:
                st.markdown(f"### {info.get('title', 'Extracted Media')}")
                if info.get("duration"):
                    st.caption(f"⏱ Duration: {int(info['duration'])} seconds")

                # Dynamic Quality Selector (1080p, 720p, 480p, MP3 Audio, etc.)
                available_qualities = quality_options(info)
                selected_quality = st.selectbox(
                    "Choose Quality / Format:",
                    available_qualities,
                    key="select_detected_quality"
                )

                st.markdown('<div class="snapcraft-action-btn">', unsafe_allow_html=True)
                if st.button(f"⚡ Generate {selected_quality}", key="btn_generate_target"):
                    with st.spinner(f"Processing and converting {selected_quality}..."):
                        try:
                            dl_path = download(info, selected_quality)
                            st.session_state["ready_dl_file"] = dl_path
                            st.rerun()
                        except Exception as e:
                            st.error(f"Download processing failed: {str(e)}")
                st.markdown('</div>', unsafe_allow_html=True)

                # Direct Download Action
                ready_file = st.session_state.get("ready_dl_file")
                if ready_file and os.path.exists(ready_file):
                    with open(ready_file, "rb") as f_data:
                        file_bytes = f_data.read()
                    
                    filename = os.path.basename(ready_file)
                    st.success(f"✓ Ready: {filename} ({len(file_bytes) // 1024} KB)")
                    st.download_button(
                        label=f"⬇ Download {filename}",
                        data=file_bytes,
                        file_name=filename,
                        mime="application/octet-stream",
                        key="btn_save_downloaded_file"
                    )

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
                c_hist_details, c_hist_player = st.columns([3, 2])
                with c_hist_details:
                    st.markdown(f"**Voice:** {item['voice']}")
                    st.caption(f"Created: {item['date']}")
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
