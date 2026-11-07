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
import ios_ui
import enhancer
import autotag
import lang_menu
import threading
import usage_log
import site_settings

# ==========================================
# 1. CORE STREAMLIT CONFIGURATION (MUST BE FIRST)
# ==========================================
st.set_page_config(
    page_title="TonBox AI: Free Text to Speech & AI Voice Generator",
    page_icon=(theme.LOGO_PATH if os.path.exists(theme.LOGO_PATH) else "🎙️"),
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---- Real URL routes: /text-to-speech, /history, /about (root = Home) ----
_ROUTES = [("Text to Speech", ""), ("Home", "home"), ("History", "history"), ("About", "about"), ("Admin", "admin")]
_PAGE_OBJS = {
    t: (st.Page(lambda: None, title=t, default=True) if u == "" else st.Page(lambda: None, title=t, url_path=u))
    for t, u in _ROUTES
}
_pg = st.navigation(list(_PAGE_OBJS.values()), position="hidden")
_pg.run()
_TITLE_BY_PATH = {u: t for t, u in _ROUTES}

# Apply CSS theme
theme.inject()

try:
    from rate_limiter import check_rate_limit
except ImportError:
    # Dummy check_rate_limit if module not found
    def check_rate_limit(window_seconds=60, max_requests=6):
        return False, 0

# Modular voice catalog
from voices_catalog import build_voice_catalog, EMOTION_STYLES, compose_prosody, sample_for
import hinglish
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
if not ALL_VOICES:
    ALL_VOICES = [dict(v, lang=g, real=True) for g, vs in VOICE_CATALOG.items() for v in vs]

_OLD_DESC = {}
for _g, _vs in VOICE_CATALOG.items():
    for _v in _vs:
        _OLD_DESC.setdefault(_v.get("id"), _v.get("desc"))
for _v in ALL_VOICES:
    if _OLD_DESC.get(_v["id"]):
        _v["desc"] = _OLD_DESC[_v["id"]]

# ---- Step 1: measure the real voice library (shown on the page + printed in Render logs) ----
_REAL_IDS = {v.get("id") for g in VOICE_CATALOG.values() for v in g}
_REAL_IDS |= {v["id"] for v in ALL_VOICES}
VOICE_COUNT = len(_REAL_IDS)
LANG_COUNT = len({str(i).split("-")[0] for i in _REAL_IDS if "-" in str(i) and not str(i).startswith("ext:")} | {str(v.get("locale", "")).split("-")[0] for v in ALL_VOICES if str(v.get("id", "")).startswith("ext:")})
print(f"[voices] {VOICE_COUNT} unique voices, {LANG_COUNT} languages", flush=True)

LOGO_URL = "https://tonboxai.online/assets/logo.png"

# SEO, Meta and JSON-LD structured data injection
components.html(
    f"""
    <script>
        (function() {{
            var parentDoc = window.parent.document;
            var head = parentDoc.getElementsByTagName('head')[0];
            
            var cleanTitle = "TonBox AI — Free Text to Speech & AI Voice Generator";
            parentDoc.title = cleanTitle;

            var vp = parentDoc.querySelector('meta[name="viewport"]');
            if (!vp) {{
                vp = parentDoc.createElement('meta');
                vp.setAttribute('name', 'viewport');
                head.appendChild(vp);
            }}
            vp.setAttribute('content', 'width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover');

            function setMeta(nameAttr, nameVal, content) {{
                var el = parentDoc.querySelector('meta[' + nameAttr + '="' + nameVal + '"]');
                if (!el) {{
                    el = parentDoc.createElement('meta');
                    el.setAttribute(nameAttr, nameVal);
                    head.appendChild(el);
                }}
                el.setAttribute('content', content);
            }}

            setMeta('name', 'description', 'Free AI text to speech in 30+ languages. Create natural neural voiceovers for YouTube Shorts, Reels and audiobooks without sign-up.');
            setMeta('name', 'robots', (location.hostname.indexOf('app.') === 0) ? 'noindex, nofollow' : 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1');
            setMeta('name', 'google-site-verification', 'UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk');
            setMeta('name', 'google-adsense-account', 'ca-pub-9661156632839522');

            var logoPngUrl = "{LOGO_URL}";
            setMeta('property', 'og:title', cleanTitle);
            setMeta('property', 'og:description', 'Convert scripts into natural voices in 30+ languages. Free, no sign-up.');
            setMeta('property', 'og:url', 'https://tonboxai.online/');
            setMeta('property', 'og:type', 'website');
            setMeta('property', 'og:image', logoPngUrl);

            function setFavicon(rel, href, type, sizes) {{
                var link = parentDoc.querySelector('link[rel="' + rel + '"]');
                if (!link) {{
                    link = parentDoc.createElement('link');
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

            if (!parentDoc.querySelector('#seo-schema-jsonld')) {{
                var schemaScript = parentDoc.createElement('script');
                schemaScript.id = 'seo-schema-jsonld';
                schemaScript.type = 'application/ld+json';
                schemaScript.text = JSON.stringify({{
                    "@context": "https://schema.org",
                    "@type": "WebApplication",
                    "name": "TonBox AI Studio",
                    "url": "https://tonboxai.online",
                    "logo": logoPngUrl,
                    "description": "Free AI text to speech converter and neural voice generator.",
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

HISTORY_FILE = "outputs/generation_history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def _enh_path(p):
    return p[:-4] + "_enhanced.mp3" if p.endswith(".mp3") else p + "_enhanced.mp3"


def save_history(entry):
    history = load_history()
    history.insert(0, entry)
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)
    except Exception:
        pass

st.session_state["nav_selection"] = _TITLE_BY_PATH.get(_pg.url_path, "Text to Speech")

# Private admin dashboard (password protected, not linked anywhere)
if st.session_state["nav_selection"] == "Admin":
    import admin_page
    admin_page.render()
    st.stop()

# Maintenance mode and announcement banner (set from the admin dashboard)
site_settings.gate()
site_settings.render_banner()

# Old links like /?page=tts still work -> forward to the clean URL
_legacy = {"tts": "Text to Speech", "history": "History", "about": "About"}
_qp = st.query_params.get("page")
if _qp in _legacy:
    st.query_params.clear()
    st.switch_page(_PAGE_OBJS[_legacy[_qp]])

if "latest_tts_file" not in st.session_state:
    st.session_state["latest_tts_file"] = None
if "latest_tts_voice" not in st.session_state:
    st.session_state["latest_tts_voice"] = ""

def sanitize_speech_text(text: str) -> str:
    return tts_engine.clean_text(text)

def _avatar(name):
    h = sum(ord(c) for c in name) % 360
    ch = (re.sub(r"[^A-Za-z\u0900-\u0DFF]", "", name) or "V")[0].upper()
    return (f"<div style='width:40px;height:40px;border-radius:50%;flex-shrink:0;display:flex;align-items:center;justify-content:center;"
            f"color:#fff;font-weight:600;font-size:17px;letter-spacing:-.3px;"
            f"background:linear-gradient(180deg,hsl({h},62%,66%),hsl({(h + 25) % 360},58%,48%));'>{ch}</div>")

if "fav_voices" not in st.session_state:
    st.session_state["fav_voices"] = []

if "selected_voice_obj" not in st.session_state or "lang" not in st.session_state["selected_voice_obj"]:
    _default = next((v for v in ALL_VOICES if v["id"] == "en-US-AvaMultilingualNeural"), None)
    if not _default and ALL_VOICES:
        _default = ALL_VOICES[0]
    if not _default:
        _default = {"id": "en-US-AvaMultilingualNeural", "name": "Ava Multilingual", "gender": "Female", "lang": "English (United States)", "desc": "Recommended"}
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

# Scope parameter to ensure unique keys in fragments
def _voice_row(v, scope):
    sel = st.session_state["selected_voice_obj"]
    is_sel = sel.get("id") == v["id"]
    is_fav = v["id"] in st.session_state["fav_voices"]
    rid = re.sub(r"[^A-Za-z0-9]", "_", v["id"])
    with st.container(key=f"row_{scope}_{rid}"):
        c = st.columns([0.9, 3.6, 0.8, 0.8, 1.6], vertical_alignment="center")
        c[0].markdown(_avatar(v["name"]), unsafe_allow_html=True)
        meta = f"{v.get('lang', '')} \u00b7 {v.get('gender', '')}"
        c[1].markdown(f"<div class='vn'>{v['name']}</div><div class='vm'>{meta}</div>", unsafe_allow_html=True)
        if c[2].button("\u200b", key=f"{scope}_pv_{v['id']}", icon=":material/play_arrow:", help="Preview voice"):
            with st.spinner("Loading preview..."):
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
        sorted_langs = list(sorted(list(set(v["lang"] for v in ALL_VOICES))))
        langs.extend(sorted_langs)
        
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
        
        # Limit voices display and add load more
        limit = st.session_state.get("vd_limit", 20)
        
        # Reset limit on search criteria change
        sig = (ql, lang, gender)
        if st.session_state.get("vd_sig") != sig:
            st.session_state["vd_sig"] = sig
            limit = 20
            st.session_state["vd_limit"] = limit

        st.caption(f"{len(shown)} voices" + (" · all languages" if lang == "All languages" else ""))
        with st.container(key="vlist_ex"):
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
        with st.container(key="vlist_my"):
            for v in favs:
                _voice_row(v, "my")

    with audio_slot:
        pp = st.session_state.get("active_preview_path")
        if pp and os.path.exists(pp):
            with open(pp, "rb") as pf:
                ios_ui.player(pf.read(), compact=True, autoplay=True)
            # Clear state after playing to prevent loop on rerun
            st.session_state["active_preview_path"] = None
        elif st.session_state.get("preview_error"):
            st.warning("Preview failed: " + st.session_state["preview_error"])
            st.session_state["preview_error"] = None

def synthesize_speech(text, voice, speed_pct=0, pitch_pct=0, emotion="😐 Neutral (Natural)",
                      style_rate=0, style_pitch=0, mixed="smart", hinglish=False, progress=None, auto_sounds=False, script_lang="auto"):
    clean_text = sanitize_speech_text(text)
    out_name = f"speech_{int(time.time())}.mp3"
    try:
        os.makedirs("outputs", exist_ok=True)
    except Exception:
        pass
    out_file = os.path.join("outputs", out_name)

    _t0 = time.time()
    try:
        tts_engine.render(
            text, voice["id"], out_file,  # raw text: tags like [excited] are read by tts_engine, which cleans it itself
            rate=speed_pct + style_rate, pitch=pitch_pct + style_pitch,
            emotion=emotion, voice_meta=voice, mixed=mixed, hinglish=hinglish,
            progress=progress, auto_sounds=auto_sounds, script_lang=script_lang,
        )
    except Exception:
        usage_log.record(voice, len(clean_text), False, time.time() - _t0)
        raise
    usage_log.record(voice, len(clean_text), True, time.time() - _t0)

    # Second, enhanced copy (cleaner, warmer, less robotic). The normal file stays untouched; on any error only the normal file exists.
    # (runs in the background so the normal voiceover is ready immediately; the page shows the enhanced one when it lands)
    threading.Thread(target=enhancer.natural, args=(out_file, _enh_path(out_file)), daemon=True).start()

    save_history({
        "text": clean_text[:90] + ("..." if len(clean_text) > 90 else ""),
        "voice": voice["name"],
        "date": datetime.datetime.now().strftime("%B %d, %Y - %I:%M %p"),
        "file": out_file,
        "filename": out_name
    })
    return out_file

def _nav_btn(key, icon_name, page, tip, label=""):
    active = st.session_state["nav_selection"] == page
    if st.button(label or "\u200b", key=key, icon=icon_name, help=tip, type="primary" if active else "secondary"):
        if not active:
            st.switch_page(_PAGE_OBJS[page])

# Desktop / MacBook: frosted sidebar with window dots + labelled icon tiles
with st.sidebar:
    st.markdown('<div class="mac-dots"><i style="background:#ff5f57"></i><i style="background:#febc2e"></i><i style="background:#28c840"></i></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="side-logo">{theme.logo_html(40)}</div>', unsafe_allow_html=True)
    st.link_button("Home", "https://tonboxai.online/", icon=":material/home:", help="TonBox AI Home")
    _nav_btn("nav_tts", ":material/mic:", "Text to Speech", "Text to Speech Studio", "Studio")
    _nav_btn("nav_hist", ":material/history:", "History", "Generation History", "History")
    _nav_btn("nav_about", ":material/info:", "About", "About & Legal Policies", "About")

# Phone / iPhone: floating glass tab bar at the bottom (the sidebar is hidden on small screens)
with st.container(key="tabbar_m"):
    st.link_button("Home", "https://tonboxai.online/", icon=":material/home:")
    _nav_btn("m_hist", ":material/history:", "History", "History", "History")
    _nav_btn("m_tts", ":material/mic:", "Text to Speech", "Studio", "Studio")
    st.link_button("Guides", "https://tonboxai.online/blog/", icon=":material/menu_book:")
    _nav_btn("m_about", ":material/info:", "About", "About", "About")

st.markdown(theme.header_html(st.session_state["nav_selection"], False), unsafe_allow_html=True)

def switch_page(pname):
    st.switch_page(_PAGE_OBJS[pname])

def render_compliance_footer():
    st.markdown("""
    <div class="site-footer">
        <p style="margin-bottom: 6px; font-weight: 600; color: #1e293b;">© 2026 TonBox AI (tonboxai.online). All rights reserved.</p>
        <p style="margin-bottom: 0;">
            Free Text to Speech Online • Made for YouTube Shorts & Reels Creators
        </p>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# PAGE 1: HOME
# ==========================================
if st.session_state["nav_selection"] == "Home":
    st.markdown(theme.hero_badge("Free AI Voice Studio"), unsafe_allow_html=True)
    st.markdown("# Free Text to Speech & Realistic AI Voice Generator")
    st.write("Convert your scripts into natural, emotional voiceovers in 30+ languages, including English, Hindi, Spanish, Arabic, Japanese and more. High-speed neural speech synthesis built for YouTube Shorts, Reels, and content creators.")

    st.markdown("""
    <div class="notice-box">
        <b>Official Notice:</b> TonBox AI (<code>tonboxai.online</code>) is an independent browser-based creator tool specialized in neural voice synthesis. <i>TonBox AI is not associated with TON (The Open Network) blockchain, Telegram crypto bots, or Web3 NFT tokens.</i>
    </div>
    """, unsafe_allow_html=True)

    c1, c2 = st.columns([1.5, 2])
    with c1:
        if st.button("🎙️ Launch Free Voice Studio", key="btn_launch_tts", use_container_width=True):
            switch_page("Text to Speech")

    st.write("")
    st.markdown("### Free Text to Speech for Creators")
    st.write("TonBox AI provides high-bitrate neural text to speech with zero character limits and no account required.")

    st.markdown("#### Core Features:")
    st.markdown("""
    * **Up to 5,000 characters per block:** Generate as many blocks as you need. Built for full scripts and long-form narrations.
    * **Hyper-Realistic Neural Intonation:** Human breath pauses and expressive punctuation cadence tailored for YouTube Shorts, Reels, and audiobooks.
    * **Multilingual Voices:** Expressive Hindi voices (Madhur, Swara), Telugu, Tamil, Kannada, Malayalam, and Indian English narrators.
    * **Delivery Styles & Emotion:** Deep, Bright, Storyteller, News, and Energetic variations of natural human voices.
    * **Instant MP3 Downloads:** Download studio-quality 128kbps/320kbps MP3 tracks ready for CapCut, Premiere Pro, and DaVinci Resolve.
    """)

    render_compliance_footer()

# ==========================================
# PAGE 2: TEXT TO SPEECH STUDIO
# ==========================================
elif st.session_state["nav_selection"] == "Text to Speech":
    st.markdown(theme.section_title("mic", "Text to Speech", f"{VOICE_COUNT}+ voices in {LANG_COUNT}+ languages. English, Hindi, Spanish, Arabic, Japanese and many more."), unsafe_allow_html=True)
    tab_create, tab_hist, tab_enh = st.tabs(["Create", "History", "Enhance"])

    with tab_create:
        active_voice = st.session_state["selected_voice_obj"]
        chip = f"{active_voice['name']}  ·  {active_voice.get('lang', '')}"
        if st.button(chip, key="voice_chip", icon=":material/graphic_eq:", use_container_width=True):
            st.session_state["active_preview_path"] = None
            st.session_state["preview_error"] = None
            voice_dialog()
        st.caption(f"{active_voice.get('gender', '')} · {active_voice.get('desc', '')}  —  tap to change voice")

        script_input = st.text_area(
            "Script",
            placeholder="Type or paste your script here. Any supported language works...",
            height=220, max_chars=5000, key="tts_script_box", label_visibility="collapsed",
        )
        st.caption(f"{len(script_input):,} / 5,000 characters")
        st.caption("💡 Add feeling and sounds: tap the tags below, or type [excited] [whisper] [thoughtful] [sighs] [laughs] "
                   "before a line, and [short pause] or [pause 1s] for a break. Or pick 🧠 Auto Emotion in Voice settings.")

        _EMO_TAGS = ["excited", "happy", "sad", "calm", "angry", "whisper", "thoughtful", "curious", "confident", "nervous",
                     "sarcastic", "tired", "surprised", "shouting", "gentle", "playful", "mysterious", "urgent"]
        _SND_TAGS = ["short pause", "pause", "long pause", "sighs", "gasps", "laughs", "clears throat"]

        def _apply_tags(t):
            st.session_state["tts_script_box"] = t[:5000]

        def _add_tag(group):
            tag = st.session_state.get(group)
            if tag:
                cur = st.session_state.get("tts_script_box", "")
                add = f"[{tag}] "
                if len(cur) + len(add) <= 5000:
                    st.session_state["tts_script_box"] = (cur.rstrip() + " " if cur.strip() else "") + add
                st.session_state[group] = None

        if hasattr(st, "pills"):
            with st.expander("Emotions and sounds (tap to add)", icon=":material/mood:"):
                st.caption("Tap a tag to add it to your script. A feeling stays until the next tag, so put it before the line it should colour.")
                st.pills("Feelings", _EMO_TAGS, selection_mode="single", key="tag_emo", on_change=_add_tag, args=("tag_emo",))
                st.pills("Sounds and pauses", _SND_TAGS, selection_mode="single", key="tag_snd", on_change=_add_tag, args=("tag_snd",))

        with st.expander("Voice settings", icon=":material/tune:"):
            _AUTO_IDX = next((i for i, k in enumerate(EMOTION_STYLES) if "Auto" in k), 0)
            emotion_choice = st.selectbox("Emotion", list(EMOTION_STYLES.keys()), index=_AUTO_IDX, key="tts_emotion",
                                          help="Auto reads your whole script and adds the right feeling and pauses where the story needs them. Tags you type always win.")
            auto_sounds = st.toggle("Auto sounds (sighs, gasps)", value=False, key="tts_auto_sounds",
                                    help="Adds soft synthetic sighs and gasps at sad or surprising lines. Off by default.")
            script_lang_label = st.selectbox("Script language", lang_menu.LABELS, index=0, key="tts_script_lang",
                                             help="Which language is your text in? Auto-detect works for most scripts. Pick one to force it: the right voice and number style are used for any voice.")
            script_lang = lang_menu.code_of(script_lang_label)
            _lv, _lk, _lnote = lang_menu.resolve(script_lang, active_voice["id"], str(active_voice.get("gender", "")).lower() != "male")
            if _lnote:
                st.caption("🌐 " + _lnote)
            hinglish_on = st.toggle(
                "Hinglish smart mode", value=True, key="tts_hinglish",
                help="Turns Roman Hindi (kya haal hai) into proper Hindi pronunciation and reads numbers, money and "
                     "time in Hindi. Works with Hindi and Multilingual voices; plain English is left alone.")
            style_names = [x[2] or "Natural" for x in voices_real.STYLES]
            style_choice = st.selectbox("Voice style (same voice, different delivery)", style_names, key="tts_style")
            _st = voices_real.STYLES[style_names.index(style_choice)]
            mixed_label = st.selectbox(
                "Mixed languages",
                ["Smart mix (recommended)", "Always use this voice"], key="tts_mixed",
                help="Smart mix reads each sentence in the right language, so any voice can speak English and its own language. For Hinglish (Hindi in English letters) pick a Hindi voice.",
            )
            with st.container(key="ios_sliders"):
                speed_val = st.slider("Speed", -50, 50, 0, 5, format="%d%%",
                                      help="Slower on the left, faster on the right. 0% is the natural pace.")
                pitch_val = st.slider("Pitch", -30, 30, 0, 5, format="%dHz",
                                      help="Lower on the left, higher on the right. 0 is the natural pitch.")

        _auto_sel = "Auto" in emotion_choice
        if script_input.strip() and (hinglish_on or "[" in script_input or _auto_sel):
            _lang = _lk or tts_engine.script_language(script_input)
            _conv = hinglish_on and tts_engine._is_hindi_voice(_lv) and _lang != "english"
            with st.expander("Preview: how your script will be read", icon=":material/visibility:"):
                if hinglish_on and _lang == "english" and tts_engine._is_hindi_voice(active_voice["id"]):
                    st.caption("English script detected: it is read in English and numbers stay English. (Hinglish or Hindi scripts are read in Hindi.)")
                elif hinglish_on and not _conv:
                    st.caption("Hinglish conversion is used with Hindi or Multilingual voices. This voice reads your text as typed.")
                if _auto_sel:
                    _tagged, _plan = autotag.tag_script(script_input, sounds=auto_sounds)
                    if _plan:
                        st.markdown("**Auto emotions** (added where your script needs them)")
                        st.text(_tagged)
                        st.button("Use this tagged script", key="btn_apply_tags", on_click=_apply_tags, args=(_tagged,))
                    else:
                        st.caption("Your script already has tags, so they are used exactly as written.")
                    st.markdown("**How it will be read**")
                st.text(hinglish.preview(script_input, convert=_conv))

        if st.button("✨ GENERATE VOCAL AUDIO (FREE)", key="btn_gen_main", use_container_width=True):
            is_limited, wait_seconds = check_rate_limit(window_seconds=60, max_requests=6)
            if is_limited:
                st.warning(f"⏳ **Cooldown active:** Please wait **{wait_seconds} seconds** before generating another voiceover.")
            elif not script_input.strip():
                st.warning("Please enter some text before generating.")
            elif len(script_input) > 5000:
                st.error("Character limit exceeded! Please keep your text within 5,000 characters.")
            else:
                with st.spinner("Reading your script and adding the right feeling..."):
                    _bar = st.progress(0.02, text="Starting...")
                    def _prog(d, t):
                        _bar.progress(min(1.0, d / max(t, 1)), text=f"Generating voice: part {d} of {t}")
                    try:
                        gen_file = synthesize_speech(
                            script_input, active_voice, speed_val, pitch_val, emotion_choice,
                            style_rate=_st[0], style_pitch=_st[1],
                            mixed="smart" if mixed_label.startswith("Smart") else "off",
                            hinglish=hinglish_on, progress=_prog, auto_sounds=auto_sounds, script_lang=script_lang,
                        )
                        _bar.empty()
                        st.session_state["latest_tts_ts"] = time.time()
                        st.session_state["latest_tts_file"] = gen_file
                        st.session_state["latest_tts_voice"] = active_voice["name"]
                        st.success("Generated! Play or download below.")
                    except Exception as e:
                        st.error(f"Generation error: {e}")

        if st.session_state.get("latest_tts_file") and os.path.exists(st.session_state["latest_tts_file"]):
            with open(st.session_state["latest_tts_file"], "rb") as f:
                audio_bytes = f.read()
            _enh_file = _enh_path(st.session_state["latest_tts_file"])
            _has_enh = os.path.exists(_enh_file)
            _enh_pending = (not _has_enh) and time.time() - st.session_state.get("latest_tts_ts", 0) < 300
            st.markdown("**1. Normal voiceover**" if (_has_enh or _enh_pending) else "**Your voiceover**")
            ios_ui.player(audio_bytes, title="Normal voiceover",
                          subtitle=st.session_state.get("latest_tts_voice", ""))
            st.download_button(
                label="⬇ Download Normal (MP3)",
                data=audio_bytes,
                file_name=os.path.basename(st.session_state["latest_tts_file"]),
                mime="audio/mp3",
                use_container_width=True,
                key="dl_normal",
            )
            if _enh_pending:
                @st.fragment(run_every=2)
                def _enh_wait():
                    if os.path.exists(_enh_file):
                        st.rerun()
                    st.caption("✨ Enhanced version is being prepared... it will appear here in a few seconds.")
                _enh_wait()
            if _has_enh:
                with open(_enh_file, "rb") as f:
                    enh_bytes = f.read()
                try:
                    with open(_enh_file + ".json") as _jf:
                        _ei = json.load(_jf)
                except Exception:
                    _ei = {}
                _pitch_txt = f"pitch +{_ei['pitch_hz']:.0f} Hz, " if _ei.get("pitch_hz") else ""
                st.markdown("**2. Enhanced voiceover**")
                st.caption(f"{_pitch_txt}cleaner, warmer, softer highs, smooth and natural, no echo, balanced volume")
                ios_ui.player(enh_bytes, title="Enhanced voiceover",
                              subtitle=st.session_state.get("latest_tts_voice", ""))
                st.download_button(
                    label="⬇ Download Enhanced (MP3)",
                    data=enh_bytes,
                    file_name=os.path.basename(_enh_file),
                    mime="audio/mp3",
                    use_container_width=True,
                    key="dl_enhanced",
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
                            ios_ui.player(f.read(), title=item['voice'], subtitle=item['date'])

    with tab_enh:
        import enhance_ui
        enhance_ui.render(ios_ui)

    render_compliance_footer()

# ==========================================
# PAGE 3: HISTORY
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
                        ios_ui.player(audio_data, title=item['voice'], subtitle=item['date'])
                        st.download_button(
                            label="⬇ Download MP3",
                            data=audio_data,
                            file_name=item['filename'],
                            mime="audio/mp3",
                            key=f"dl_hist_{item['filename']}"
                        )
                        _he = _enh_path(item['file'])
                        if os.path.exists(_he):
                            with open(_he, "rb") as f:
                                _he_bytes = f.read()
                            st.caption("Enhanced version")
                            ios_ui.player(_he_bytes, title="Enhanced", subtitle=item['date'])
                            st.download_button(
                                label="⬇ Download Enhanced MP3",
                                data=_he_bytes,
                                file_name=os.path.basename(_he),
                                mime="audio/mp3",
                                key=f"dl_hist_enh_{item['filename']}"
                            )
    render_compliance_footer()

# ==========================================
# PAGE 4: ABOUT & LEGAL POLICIES
# ==========================================
elif st.session_state["nav_selection"] == "About":
    st.markdown("## About TonBox AI Studio — Free Speech Studio")
    st.write("TonBox AI (`tonboxai.online`) provides multilingual neural speech generation designed for fast creator workflows.")

    with st.container(border=True):
        st.markdown("### Terms of Service & Usage")
        st.write("All vocal tracks synthesized via TonBox AI are intended for video production, social broadcasts, audiobooks, and general content creation. Users are strictly prohibited from generating unlawful, infringing, or harmful vocal materials.")

    with st.container(border=True):
        st.markdown("### Privacy Policy")
        st.write("TonBox AI does not sell, retain, or commercially distribute submitted text transcripts. All audio processing is handled ephemerally.")
    
    render_compliance_footer()
