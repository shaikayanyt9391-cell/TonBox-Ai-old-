import os
import re
import time
import json
import asyncio
import datetime
import requests
import edge_tts
import tts_engine
import theme
import streamlit as st
import streamlit.components.v1 as components

# ==========================================
# 1. CORE STREAMLIT CONFIGURATION (MUST BE FIRST)
# ==========================================
st.set_page_config(
    page_title="TonBox AI: Free Text to Speech, YouTube & Instagram Downloader",
    page_icon=(theme.LOGO_PATH if os.path.exists(theme.LOGO_PATH) else "🎙️"),
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply CSS theme
theme.inject()

from rate_limiter import check_rate_limit

# Modular voice catalog
from voices_catalog import build_voice_catalog, EMOTION_STYLES, compose_prosody, sample_for
VOICE_CATALOG = build_voice_catalog()

try:
    import azure_tts
except Exception:
    azure_tts = None
if azure_tts and azure_tts.enabled():
    @st.cache_data(ttl=86400, show_spinner=False)
    def _azure_catalog():
        return azure_tts.build_catalog()
    try:
        VOICE_CATALOG = _azure_catalog()
    except Exception:
        pass

import voices_real
try:
    ALL_VOICES = voices_real.build_voices()
except Exception:
    ALL_VOICES = []
if not ALL_VOICES:  # fallback: flatten whatever catalog loaded
    ALL_VOICES = [dict(v, lang=g, real=True) for g, vs in VOICE_CATALOG.items() for v in vs]
# nicer descriptions from the old catalog where we have them
_OLD_DESC = {}
for _g, _vs in VOICE_CATALOG.items():
    for _v in _vs:
        _OLD_DESC.setdefault(_v.get("id"), _v.get("desc"))
for _v in ALL_VOICES:
    if _OLD_DESC.get(_v["id"]):
        _v["desc"] = _OLD_DESC[_v["id"]]

# Cookie loader
if os.environ.get("YT_COOKIES"):
    try:
        raw_cookies = os.environ["YT_COOKIES"].strip()
        if "\\n" in raw_cookies and "\n" not in raw_cookies:
            raw_cookies = raw_cookies.replace("\\n", "\n")
        with open("cookies.txt", "w", encoding="utf-8") as f:
            f.write(raw_cookies)
    except Exception:
        pass

# Downloader core
from snapcraft_core import (
    extract,
    get_video_qualities,
    download_video,
    download_audio,
    download_thumbnail,
    cleanup,
    is_cookie_active,
    friendly_error,
)

LOGO_URL = "https://raw.githubusercontent.com/shaikayant9391-cell/clip-and-craft-ai/main/assets/logo.png"

# SEO, Meta and JSON-LD structured data injection
components.html(
    f"""
    <script>
        (function() {{
            var head = window.parent.document.getElementsByTagName('head')[0];
            
            var pageTitle = "TonBox AI: Free Text to Speech, YouTube 1080p & Instagram Reels Downloader";
            window.parent.document.title = pageTitle;

            var vp = window.parent.document.querySelector('meta[name="viewport"]');
            if (!vp) {{
                vp = window.parent.document.createElement('meta');
                vp.setAttribute('name', 'viewport');
                head.appendChild(vp);
            }}
            vp.setAttribute('content', 'width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover');

            function setMeta(nameAttr, nameVal, content) {{
                var el = window.parent.document.querySelector('meta[' + nameAttr + '="' + nameVal + '"]');
                if (!el) {{
                    el = window.parent.document.createElement('meta');
                    el.setAttribute(nameAttr, nameVal);
                    head.appendChild(el);
                }}
                el.setAttribute('content', content);
            }}

            setMeta('name', 'description', 'Free unlimited Hindi & English AI Text to Speech. Download YouTube 1080p/4K Videos, Shorts, Ultra HD Thumbnails, and Instagram Reels & DP fast without watermark or login.');
            
            var allKeywords = [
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

            var logoPngUrl = "{LOGO_URL}";
            setMeta('property', 'og:title', 'TonBox AI: Free Text to Speech & Media Downloader');
            setMeta('property', 'og:description', 'Convert scripts into natural voices in Hindi/English & download YouTube 1080p videos, thumbnails, and Instagram Reels.');
            setMeta('property', 'og:url', 'https://tonboxai.online/');
            setMeta('property', 'og:type', 'website');
            setMeta('property', 'og:image', logoPngUrl);

            function setFavicon(rel, href, type, sizes) {{
                var link = window.parent.document.querySelector('link[rel="' + rel + '"]');
                if (!link) {{
                    link = window.parent.document.createElement('link');
                    link.setAttribute('rel', rel);
                    head.appendChild(link);
                }}
                link.setAttribute('href', href);
                if (type) link.setAttribute('type', type);
                if (sizes) link.setAttribute('sizes', sizes);
            }}

            setFavicon('icon', logoPngUrl, 'image/png', '192x192');
            setFavicon('shortcut icon', logoPngUrl, 'image/png', '192x192');
            setFavicon('apple-touch-icon', logoPngUrl, 'image/png', '180x180');

            if (!window.parent.document.querySelector('script[src*="pagead2.googlesyndication.com"]')) {{
                var script = window.parent.document.createElement('script');
                script.async = true;
                script.src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9661156632839522';
                script.crossOrigin = 'anonymous';
                head.appendChild(script);
            }}

            if (!window.parent.document.querySelector('#seo-schema-jsonld')) {{
                var schemaScript = window.parent.document.createElement('script');
                schemaScript.id = 'seo-schema-jsonld';
                schemaScript.type = 'application/ld+json';
                schemaScript.text = JSON.stringify({{
                    "@context": "https://schema.org",
                    "@type": "WebApplication",
                    "name": "TonBox AI Studio",
                    "url": "https://tonboxai.online",
                    "logo": logoPngUrl,
                    "description": "Free unlimited AI text to speech converter, YouTube video, thumbnail & Instagram Reels downloader.",
                    "applicationCategory": "MultimediaApplication",
                    "operatingSystem": "All",
                    "offers": {{
                        "@type": "Offer",
                        "price": "0",
                        "priceCurrency": "USD"
                    }}
                }});
                head.appendChild(schemaScript);
            }}
        }})();
    </script>
    """,
    height=0,
    width=0,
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
# Deep links from the landing page: app.tonboxai.online/?page=tts or ?page=downloader
if not st.session_state.get("_deeplink_done"):
    _pages = {"tts": "Text to Speech", "downloader": "SnapCraft Downloader",
              "history": "History", "about": "About"}
    _qp = st.query_params.get("page")
    if _qp in _pages:
        st.session_state["nav_selection"] = _pages[_qp]
    st.session_state["_deeplink_done"] = True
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

def sanitize_speech_text(text: str) -> str:
    return tts_engine.clean_text(text)

async def generate_fast_parallel_speech(clean_text, voice_code, rate_str, pitch_str, out_path, volume_str="+0%", voice_meta=None):
    await tts_engine.render_async(
        clean_text, voice_code, out_path,
        rate=tts_engine.parse_int(rate_str), pitch=tts_engine.parse_int(pitch_str),
        volume=tts_engine.parse_int(volume_str), voice_meta=voice_meta,
    )

def _avatar(name):
    h = sum(ord(c) for c in name) % 360
    return (f"<div style='width:32px;height:32px;border-radius:50%;flex-shrink:0;"
            f"background:linear-gradient(135deg,hsl({h},70%,78%),hsl({(h + 70) % 360},70%,58%));'></div>")

if "fav_voices" not in st.session_state:
    st.session_state["fav_voices"] = []
if "selected_voice_obj" not in st.session_state or "lang" not in st.session_state["selected_voice_obj"]:
    _default = next((v for v in ALL_VOICES if v["id"] == "en-US-AvaMultilingualNeural"), ALL_VOICES[0] if ALL_VOICES else
                    {"id": "en-US-AvaMultilingualNeural", "name": "Ava Multilingual", "gender": "Female", "lang": "English (United States)", "desc": "Recommended"})
    st.session_state["selected_voice_obj"] = _default

def _pick_voice(v):
    st.session_state["selected_voice_obj"] = v

def _toggle_fav(vid):
    favs = st.session_state["fav_voices"]
    if vid in favs:
        favs.remove(vid)
    else:
        favs.append(vid)

def _set_preview(v):
    st.session_state["active_preview_path"] = None
    st.session_state["preview_error"] = None
    try:
        os.makedirs("previews", exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", f"v3_{v['id']}")
        prev_file = os.path.join("previews", f"{safe}.mp3")
        if not os.path.exists(prev_file):
            tts_engine.render(voices_real.sample_text(v["id"]), v["id"], prev_file,
                              voice_meta=v, mixed="smart")
        st.session_state["active_preview_path"] = prev_file
    except Exception as e:
        st.session_state["preview_error"] = str(e)[:160]

def _voice_row(v, scope):
    sel = st.session_state["selected_voice_obj"]
    is_sel = sel.get("id") == v["id"]
    is_fav = v["id"] in st.session_state["fav_voices"]
    c = st.columns([0.9, 3.6, 0.9, 0.9, 1.7], vertical_alignment="center")
    c[0].markdown(_avatar(v["name"]), unsafe_allow_html=True)
    meta = f"{v.get('lang', '')} · {v.get('gender', '')} · {v.get('desc', '')}"
    c[1].markdown(f"**{v['name']}**<br/><small style='color:#64748b;'>{meta}</small>", unsafe_allow_html=True)
    if c[2].button("\u200b", key=f"{scope}_pv_{v['id']}", icon=":material/play_arrow:", help="Preview voice"):
        _set_preview(v)
    if c[3].button("\u200b", key=f"{scope}_fv_{v['id']}",
                   icon=":material/favorite:" if is_fav else ":material/favorite_border:",
                   help="Remove from My Voices" if is_fav else "Add to My Voices"):
        _toggle_fav(v["id"])
        st.rerun(scope="fragment")
    if c[4].button("Selected" if is_sel else "Select", key=f"{scope}_pk_{v['id']}",
                   type="primary" if is_sel else "secondary"):
        _pick_voice(v)
        st.rerun()

@st.dialog("Select a voice", width="large")
def voice_dialog():
    audio_slot = st.container()
    tab_explore, tab_my = st.tabs(["Explore", "My Voices"])

    with tab_explore:
        q = st.text_input("Search", placeholder="Search by name or language, e.g. Telugu, Swara, Urdu...",
                          label_visibility="collapsed", key="vd_q")
        langs = ["All languages"]
        for v in ALL_VOICES:
            if v["lang"] not in langs:
                langs.append(v["lang"])
        f1, f2 = st.columns(2)
        lang = f1.selectbox("Language", langs, key="vd_lang", label_visibility="collapsed")
        gender = f2.selectbox("Gender", ["Any gender", "Female", "Male"], key="vd_gender", label_visibility="collapsed")

        ql = q.strip().lower()
        shown = [
            v for v in ALL_VOICES
            if (lang == "All languages" or v["lang"] == lang)
            and (gender == "Any gender" or v["gender"] == gender)
            and (not ql or ql in f"{v['name']} {v['lang']} {v.get('desc', '')} {v['id']} {v.get('country', '')}".lower())
        ]
        sig = (ql, lang, gender)
        if st.session_state.get("vd_sig") != sig:
            st.session_state["vd_sig"] = sig
            st.session_state["vd_limit"] = 20
        limit = st.session_state.get("vd_limit", 20)
        st.caption(f"{len(shown)} voices" + (" · all languages" if lang == "All languages" else ""))
        for v in shown[:limit]:
            _voice_row(v, "ex")
        if len(shown) > limit:
            if st.button("Show more voices", key="vd_more"):
                st.session_state["vd_limit"] = limit + 20
                st.rerun(scope="fragment")

    with tab_my:
        favs = [v for v in ALL_VOICES if v["id"] in st.session_state["fav_voices"]]
        if not favs:
            st.info("Tap the heart on any voice in Explore to keep it here.")
        for v in favs:
            _voice_row(v, "my")

    with audio_slot:
        pp = st.session_state.get("active_preview_path")
        if pp and os.path.exists(pp):
            with open(pp, "rb") as pf:
                st.audio(pf.read(), format="audio/mp3", autoplay=True)
        elif st.session_state.get("preview_error"):
            st.warning("Preview failed: " + st.session_state["preview_error"])

def synthesize_speech(text, voice, speed_pct=0, pitch_pct=0, emotion="😐 Neutral (Natural)",
                      style_rate=0, style_pitch=0, mixed="smart"):
    clean_text = sanitize_speech_text(text)
    out_name = f"speech_{int(time.time())}.mp3"
    os.makedirs("outputs", exist_ok=True)
    out_file = os.path.join("outputs", out_name)

    tts_engine.render(
        clean_text, voice["id"], out_file,
        rate=speed_pct + style_rate, pitch=pitch_pct + style_pitch,
        emotion=emotion, voice_meta=voice, mixed=mixed,
    )

    save_history({
        "text": clean_text[:90] + ("..." if len(clean_text) > 90 else ""),
        "voice": voice["name"],
        "date": datetime.datetime.now().strftime("%B %d, %Y - %I:%M %p"),
        "file": out_file,
        "filename": out_name
    })
    return out_file

def _nav_btn(key, icon_name, page, tip):
    active = st.session_state["nav_selection"] == page
    if st.button("\u200b", key=key, icon=icon_name, help=tip, type="primary" if active else "secondary"):
        st.session_state["nav_selection"] = page
        st.rerun()

with st.sidebar:
    st.markdown(f'<div class="side-logo">{theme.logo_html(40)}</div>', unsafe_allow_html=True)
    _nav_btn("nav_home", ":material/home:", "Home", "Studio Home")
    _nav_btn("nav_tts", ":material/mic:", "Text to Speech", "Text to Speech Studio")
    _nav_btn("nav_dl", ":material/download:", "SnapCraft Downloader", "SnapCraft Media Downloader")
    _nav_btn("nav_hist", ":material/history:", "History", "Generation History")
    _nav_btn("nav_about", ":material/info:", "About", "About & Legal Policies")

st.markdown(theme.header_html(st.session_state["nav_selection"], is_cookie_active()), unsafe_allow_html=True)

def switch_page(pname):
    st.session_state["nav_selection"] = pname
    st.rerun()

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
    st.markdown(theme.hero_badge("Free creator studio"), unsafe_allow_html=True)
    st.markdown("# Free Text to Speech & YouTube / Instagram Reels Downloader")
    st.write("Convert your scripts into natural, emotional voiceovers in Hindi, Telugu, and English with zero character limits. Download YouTube 1080p Videos, Shorts, Thumbnails, and Instagram Reels & DP directly online without watermark.")

    st.markdown("""
    <div class="notice-box">
        <b>Official Notice:</b> TonBox AI (<code>tonboxai.online</code>) is an independent browser-based creator tool specialized in neural voice synthesis and media tools. <i>TonBox AI is not associated with TON (The Open Network) blockchain, Telegram crypto bots, or Web3 NFT tokens.</i>
    </div>
    """, unsafe_allow_html=True)

    # TWO HIGH CONTRAST CTAS SIDE-BY-SIDE (MOBILE RESPONSIVE)
    btn_col1, btn_col2 = st.columns(2)
    with btn_col1:
        if st.button("🎙️ Voice Studio", key="btn_launch_tts", use_container_width=True):
            switch_page("Text to Speech")

    with btn_col2:
        if st.button("📥 Video Downloader", key="btn_launch_dl", use_container_width=True):
            switch_page("SnapCraft Downloader")

    st.markdown(theme.feature_cards(), unsafe_allow_html=True)
    st.write("")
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
    st.markdown(theme.section_title("mic", "Text to Speech", "Pick a voice, write your script, generate. Hindi, Telugu, Tamil, Urdu, English and Hinglish."), unsafe_allow_html=True)
    tab_create, tab_hist = st.tabs(["Create", "History"])

    with tab_create:
        active_voice = st.session_state["selected_voice_obj"]
        chip = f"{active_voice['name']}  ·  {active_voice.get('lang', '')}"
        if st.button(chip, key="voice_chip", icon=":material/graphic_eq:", use_container_width=True):
            voice_dialog()
        st.caption(f"{active_voice.get('gender', '')} · {active_voice.get('desc', '')}  —  tap to change voice")

        script_input = st.text_area(
            "Script",
            placeholder="Type or paste your script here. Hindi, Telugu, English or Hinglish all work...",
            height=220, max_chars=5000, key="tts_script_box", label_visibility="collapsed",
        )
        st.caption(f"{len(script_input):,} / 5,000 characters")

        with st.expander("Voice settings", icon=":material/tune:"):
            emotion_choice = st.selectbox("Emotion", list(EMOTION_STYLES.keys()), key="tts_emotion")
            style_names = [x[2] or "Natural" for x in voices_real.STYLES]
            style_choice = st.selectbox("Voice style (same voice, different delivery)", style_names, key="tts_style")
            _st = voices_real.STYLES[style_names.index(style_choice)]
            mixed_label = st.selectbox(
                "Mixed languages",
                ["Smart mix (recommended)", "Always use this voice"], key="tts_mixed",
                help="Smart mix reads each sentence in the right language, so any voice can speak English and its own language. For Hinglish (Hindi in English letters) pick a Hindi voice.",
            )
            c_speed, c_pitch = st.columns(2)
            with c_speed:
                speed_val = st.slider("Speech Rate / Pace", -50, 50, 0, 5, format="%d%%")
            with c_pitch:
                pitch_val = st.slider("Vocal Pitch Adjust", -30, 30, 0, 5, format="%dHz")

        if st.button("✨ GENERATE VOCAL AUDIO (FREE)", key="btn_gen_main", use_container_width=True):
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
                        gen_file = synthesize_speech(
                            script_input, active_voice, speed_val, pitch_val, emotion_choice,
                            style_rate=_st[0], style_pitch=_st[1],
                            mixed="smart" if mixed_label.startswith("Smart") else "off",
                        )
                        st.session_state["latest_tts_file"] = gen_file
                        st.session_state["latest_tts_voice"] = active_voice["name"]
                    except Exception as e:
                        st.error(f"Generation error: {e}")

        if st.session_state.get("latest_tts_file") and os.path.exists(st.session_state["latest_tts_file"]):
            with open(st.session_state["latest_tts_file"], "rb") as f:
                audio_bytes = f.read()
            st.audio(audio_bytes, format="audio/mp3")
            st.download_button(
                label="⬇ Download Voiceover (MP3)",
                data=audio_bytes,
                file_name=os.path.basename(st.session_state["latest_tts_file"]),
                mime="audio/mp3",
                use_container_width=True,
            )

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

    render_compliance_footer()

# ==========================================
# PAGE 3: SNAPCRAFT MEDIA SUITE
# ==========================================
elif st.session_state["nav_selection"] == "SnapCraft Downloader":
    st.markdown(theme.section_title("download", "SnapCraft Media Downloader", "Sub-second analysis for YouTube Shorts, 4K/2K/1080p/720p Videos, and Instagram Reels."), unsafe_allow_html=True)

    if is_cookie_active():
        st.markdown('<span class="status-badge status-active">🍪 Authenticated Cookie Active</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="status-badge status-idle">🌐 Running in Anonymous Cloud Mode</span>', unsafe_allow_html=True)

    media_url = st.text_input(
        "Paste URL:",
        placeholder="Paste YouTube or Instagram link here...",
        key="media_url_input",
        label_visibility="collapsed"
    )

    c_search, c_clear = st.columns([3, 1])
    with c_search:
        search_clicked = st.button("⚡ Extract Media", key="btn_extract_media")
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
                    st.error(friendly_error(e))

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

        # VIDEO DOWNLOADER
        st.markdown('<div class="action-box">', unsafe_allow_html=True)
        st.markdown("#### 🎬 Video Options (All Qualities)")
        vid_qualities = get_video_qualities(info)
        selected_vid = st.selectbox("Select Resolution:", vid_qualities, key="sel_video_q")
        
        if st.button(f"Prepare Video ({selected_vid})", key="btn_prep_video"):
            with st.spinner(f"Downloading {selected_vid}..."):
                try:
                    st.session_state["dl_video_file"] = download_video(info, selected_vid)
                except Exception as e:
                    st.error(f"Download error: {str(e)}")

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

        # AUDIO EXTRACTOR
        st.markdown('<div class="action-box">', unsafe_allow_html=True)
        st.markdown("#### 🎵 Audio Extractor")
        st.caption("320kbps High-Quality Direct MP3")
        
        if st.button("Prepare MP3 Audio", key="btn_prep_audio"):
            with st.spinner("Extracting audio..."):
                try:
                    st.session_state["dl_audio_file"] = download_audio(info)
                except Exception as e:
                    st.error(f"Audio extract error: {str(e)}")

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

        # THUMBNAIL DOWNLOADER
        st.markdown('<div class="action-box">', unsafe_allow_html=True)
        st.markdown("#### 🖼️ Thumbnail Saver")
        if st.button("Prepare Ultra HD Thumbnail", key="btn_prep_thumb"):
            with st.spinner("Fetching thumbnail..."):
                try:
                    st.session_state["dl_thumb_file"] = download_thumbnail(info)
                except Exception as e:
                    st.error(f"Thumbnail error: {str(e)}")

        if st.session_state.get("dl_thumb_file") and os.path.exists(st.session_state["dl_thumb_file"]):
            with open(st.session_state["dl_thumb_file"], "rb") as f_t:
                t_bytes = f_t.read()
            st.download_button(
                label=f"⬇ Save MaxRes Thumbnail (JPG)",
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

    with st.container(border=True):
        st.markdown("### Terms of Service & Usage")
        st.write("All vocal tracks synthesized via TonBox AI are intended for video production, social broadcasts, audiobooks, and general content creation. Users are strictly prohibited from generating unlawful, infringing, or harmful vocal materials.")

    with st.container(border=True):
        st.markdown("### Privacy Policy")
        st.write("TonBox AI does not sell, retain, or commercially distribute submitted text transcripts or media URLs. All processing takes place ephemerally in active container instances.")
    
    render_compliance_footer()
