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
    page_title="TonBox AI: Free Text to Speech & AI Voice Generator",
    page_icon=(theme.LOGO_PATH if os.path.exists(theme.LOGO_PATH) else "🎙️"),
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---- Real URL routes: /text-to-speech, /history, /about (root = Home) ----
_ROUTES = [("Home", ""), ("Text to Speech", "text-to-speech"), ("History", "history"), ("About", "about")]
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

LOGO_URL = "https://raw.githubusercontent.com/shaikayant9391-cell/clip-and-craft-ai/main/assets/logo.png"

# SEO, Meta and JSON-LD structured data injection
components.html(
    f"""
    <script>
        (function() {{
            var parentDoc = window.parent.document;
            var head = parentDoc.getElementsByTagName('head')[0];
            
            var cleanTitle = "TonBox AI — Free Unlimited Text to Speech & AI Voice Generator";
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

            setMeta('name', 'description', 'Free unlimited Hindi, Telugu & English AI Text to Speech. Generate realistic neural voices for YouTube Shorts, Reels, and audiobooks without sign-up or limits.');
            setMeta('name', 'robots', 'index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1');
            setMeta('name', 'google-site-verification', 'UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk');
            setMeta('name', 'google-adsense-account', 'ca-pub-9661156632839522');

            var logoPngUrl = "{LOGO_URL}";
            setMeta('property', 'og:title', cleanTitle);
            setMeta('property', 'og:description', 'Convert scripts into natural voices in Hindi, Telugu, and English with zero character limits.');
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
                    "description": "Free unlimited AI text to speech converter and neural voice generator.",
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

def save_history(entry):
    history = load_history()
    history.insert(0, entry)
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)
    except Exception:
        pass

st.session_state["nav_selection"] = _TITLE_BY_PATH.get(_pg.url_path, "Home")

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
    return (f"<div style='width:32px;height:32px;border-radius:50%;flex-shrink:0;"
            f"background:linear-gradient(135deg,hsl({h},70%,78%),hsl({(h + 70) % 360},70%,58%));'></div>")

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
    c = st.columns([0.9, 3.6, 0.9, 0.9, 1.7], vertical_alignment="center")
    c[0].markdown(_avatar(v["name"]), unsafe_allow_html=True)
    meta = f"{v.get('lang', '')} · {v.get('gender', '')} · {v.get('desc', '')}"
    c[1].markdown(f"**{v['name']}**<br/><small style='color:#64748b;'>{meta}</small>", unsafe_allow_html=True)
    if c[2].button("\u200b", key=f"{scope}_pv_{v['id']}", icon=":material/play_arrow:", help="Preview voice"):
        _set_preview(v)
        st.rerun()
    if c[3].button("\u200b", key=f"{scope}_fv_{v['id']}",
                   icon=":material/favorite:" if is_fav else ":material/favorite_border:",
                   help="Remove from My Voices" if is_fav else "Add to My Voices"):
        _toggle_fav(v["id"])
        st.rerun()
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
        for v in shown[:limit]:
            _voice_row(v, "ex")
            
        if len(shown) > limit:
            if st.button("Show more voices", key="vd_more"):
                st.session_state["vd_limit"] = limit + 20
                st.rerun()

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
            # Clear state after playing to prevent loop on rerun
            st.session_state["active_preview_path"] = None
        elif st.session_state.get("preview_error"):
            st.warning("Preview failed: " + st.session_state["preview_error"])
            st.session_state["preview_error"] = None

def synthesize_speech(text, voice, speed_pct=0, pitch_pct=0, emotion="😐 Neutral (Natural)",
                      style_rate=0, style_pitch=0, mixed="smart"):
    clean_text = sanitize_speech_text(text)
    out_name = f"speech_{int(time.time())}.mp3"
    try:
        os.makedirs("outputs", exist_ok=True)
    except Exception:
        pass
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
        if not active:
            st.switch_page(_PAGE_OBJS[page])

with st.sidebar:
    st.markdown(f'<div class="side-logo">{theme.logo_html(40)}</div>', unsafe_allow_html=True)
    _nav_btn("nav_home", ":material/home:", "Home", "Studio Home")
    _nav_btn("nav_tts", ":material/mic:", "Text to Speech", "Text to Speech Studio")
    _nav_btn("nav_hist", ":material/history:", "History", "Generation History")
    _nav_btn("nav_about", ":material/info:", "About", "About & Legal Policies")

st.markdown(theme.header_html(st.session_state["nav_selection"], False), unsafe_allow_html=True)

def switch_page(pname):
    st.switch_page(_PAGE_OBJS[pname])

def render_compliance_footer():
    st.markdown("""
    <div class="site-footer">
        <p style="margin-bottom: 6px; font-weight: 600; color: #1e293b;">© 2026 TonBox AI (tonboxai.online). All rights reserved.</p>
        <p style="margin-bottom: 0;">
            Free Unlimited Text to Speech Online • Engineered for YouTube Shorts & Reels Creators
        </p>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# PAGE 1: HOME
# ==========================================
if st.session_state["nav_selection"] == "Home":
    st.markdown(theme.hero_badge("Free AI Voice Studio"), unsafe_allow_html=True)
    st.markdown("# Free Text to Speech & Realistic AI Voice Generator")
    st.write("Convert your scripts into natural, emotional voiceovers in Hindi, Telugu, and English with zero character limits. High-speed neural speech synthesis built for YouTube Shorts, Reels, and content creators.")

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
    st.markdown("### Top Free ElevenLabs Alternative for Creators")
    st.write("TonBox AI provides high-bitrate neural text to speech with zero character limits and no account required.")

    st.markdown("#### Core Features:")
    st.markdown("""
    * **No Character Restrictions:** Synthesize up to 5,000 characters per block with unlimited repeat runs. Built for full scripts and long-form narrations.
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
    st.markdown(theme.section_title("mic", "Text to Speech", "Pick a voice, write your script, generate. Hindi, Telugu, Tamil, Urdu, English and Hinglish."), unsafe_allow_html=True)
    tab_create, tab_omni, tab_hist = st.tabs(["Create", "AI Studio", "History"])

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
                        st.success("Generated! Play or download below.")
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

    with tab_omni:
        import omni_client
        st.caption("AI Studio (OmniVoice): design a voice from a description, or clone a voice from a short sample. Runs on a free remote GPU Space, so it can be slow or busy.")
        if not omni_client.available():
            st.warning("Add `gradio_client` to requirements.txt to enable AI Studio.")
        else:
            mode = st.radio("Mode", ["Voice Design", "Voice Cloning"], horizontal=True, key="omni_mode")
            o_text = st.text_area("Script", height=160, max_chars=1000, key="omni_text",
                                  placeholder="Type your script. You can add tags like [laughter] inside the text.")
            o_speed = st.slider("Speed", 0.6, 1.4, 1.0, 0.05, key="omni_speed")
            o_lang = st.selectbox("Language of your script", ["English", "Hindi", "Telugu", "Tamil", "Urdu", "Auto"], key="omni_lang",
                                  help="Always choose the language. Hindi: write in Devanagari (हिन्दी). Indian Accent works only with English.")
            choices, ref_file, ref_text = {}, None, ""
            if mode == "Voice Design":
                cols = st.columns(2)
                for i, (cat, opts) in enumerate(omni_client.DESIGN_OPTIONS.items()):
                    with cols[i % 2]:
                        choices[cat] = st.selectbox(cat, ["Auto"] + opts, key=f"omni_{cat}")
            else:
                ref_file = st.file_uploader("Reference voice (3-15s clean audio)", type=["mp3", "wav", "m4a"], key="omni_ref")
                ref_text = st.text_input("What is said in the sample (optional, improves quality)", key="omni_ref_text")
            if st.button("Generate with AI Studio", key="btn_omni", use_container_width=True):
                limited, wait_s = check_rate_limit(window_seconds=60, max_requests=6)
                if limited:
                    st.warning(f"Please wait {wait_s} seconds.")
                elif not o_text.strip():
                    st.warning("Please enter some text.")
                elif mode == "Voice Cloning" and ref_file is None:
                    st.warning("Please upload a reference voice sample.")
                else:
                    with st.spinner("Generating on remote GPU (first call can take a minute)..."):
                        try:
                            import tempfile, shutil, subprocess
                            if mode == "Voice Design":
                                wav = omni_client.design(o_text.strip(), choices, speed=o_speed, language=o_lang)
                            else:
                                tf = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(ref_file.name)[1])
                                tf.write(ref_file.getvalue()); tf.close()
                                ref_path, trimmed = omni_client.trim_reference(tf.name, 10)
                                wav = omni_client.clone(o_text.strip(), ref_path, "" if trimmed else ref_text, speed=o_speed, language=o_lang)
                            os.makedirs("outputs", exist_ok=True)
                            out_name = f"omni_{int(time.time())}.mp3"
                            out_file = os.path.join("outputs", out_name)
                            if shutil.which("ffmpeg"):
                                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-b:a", "128k", out_file], check=True)
                            else:
                                out_file = out_file.replace(".mp3", ".wav"); out_name = os.path.basename(out_file)
                                shutil.copy(wav, out_file)
                            label = "AI Studio - " + mode
                            save_history({"text": o_text[:90], "voice": label,
                                          "date": datetime.datetime.now().strftime("%B %d, %Y - %I:%M %p"),
                                          "file": out_file, "filename": out_name})
                            st.session_state["omni_out"] = out_file
                        except Exception as e:
                            st.error(f"AI Studio error: {str(e)[:300]}")
            with st.expander("Debug (Space API)"):
                if st.button("Show Space API", key="omni_dbg"):
                    st.code(omni_client.describe())
            _of = st.session_state.get("omni_out")
            if _of and os.path.exists(_of):
                with open(_of, "rb") as f:
                    _b = f.read()
                st.audio(_b)
                st.download_button("Download", _b, file_name=os.path.basename(_of), use_container_width=True, key="omni_dl")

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
# PAGE 4: ABOUT & LEGAL POLICIES
# ==========================================
elif st.session_state["nav_selection"] == "About":
    st.markdown("## About TonBox AI Studio — Free Unlimited Speech Studio")
    st.write("TonBox AI (`tonboxai.online`) provides multilingual neural speech generation designed for fast creator workflows.")

    with st.container(border=True):
        st.markdown("### Terms of Service & Usage")
        st.write("All vocal tracks synthesized via TonBox AI are intended for video production, social broadcasts, audiobooks, and general content creation. Users are strictly prohibited from generating unlawful, infringing, or harmful vocal materials.")

    with st.container(border=True):
        st.markdown("### Privacy Policy")
        st.write("TonBox AI does not sell, retain, or commercially distribute submitted text transcripts. All audio processing is handled ephemerally.")
    
    render_compliance_footer()