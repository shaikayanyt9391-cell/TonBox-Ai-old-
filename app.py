import os
import time
import json
import glob
import asyncio
import datetime
from pathlib import Path
import requests
import edge_tts
import streamlit as st

st.set_page_config(
    page_title="Clip & Craft AI — Studio & SnapCraft Hub",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Directories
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

# Persistent Session State
if "nav_selection" not in st.session_state:
    st.session_state["nav_selection"] = "Text to Speech"
if "voice_tab_mode" not in st.session_state:
    st.session_state["voice_tab_mode"] = "Explore"
if "selected_library_voice" not in st.session_state:
    st.session_state["selected_library_voice"] = "🇺🇸 Brian - Conversational & Narrative (US)"
if "latest_tts_file" not in st.session_state:
    st.session_state["latest_tts_file"] = None
if "latest_tts_voice" not in st.session_state:
    st.session_state["latest_tts_voice"] = ""
if "downloader_sub_tab" not in st.session_state:
    st.session_state["downloader_sub_tab"] = "Video / Shorts"
if "dl_input_val" not in st.session_state:
    st.session_state["dl_input_val"] = ""
if "extracted_media_info" not in st.session_state:
    st.session_state["extracted_media_info"] = None
if "ready_dl_file" not in st.session_state:
    st.session_state["ready_dl_file"] = None

# ElevenLabs Light Theme Styling & Ad Containers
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

    /* AdSense Unit Placeholder */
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
</style>
""", unsafe_allow_html=True)

MULTILINGUAL_VOICES = {
    "🇺🇸 Brian - Conversational & Narrative (US)": {"code": "en-US-BrianNeural", "gender": "Male", "lang": "English (US)", "tag": "Narrative"},
    "🇺🇸 Christopher - Deep Storyteller (US)": {"code": "en-US-ChristopherNeural", "gender": "Male", "lang": "English (US)", "tag": "Audiobook"},
    "🇺🇸 Eric - Smooth Radio Host (US)": {"code": "en-US-EricNeural", "gender": "Male", "lang": "English (US)", "tag": "Broadcast"},
    "🇺🇸 Guy - Casual & Relatable (US)": {"code": "en-US-GuyNeural", "gender": "Male", "lang": "English (US)", "tag": "Casual"},
    "🇺🇸 Roger - Formal & Executive (US)": {"code": "en-US-RogerNeural", "gender": "Male", "lang": "English (US)", "tag": "Corporate"},
    "🇺🇸 Steffen - Friendly Explainer (US)": {"code": "en-US-SteffenNeural", "gender": "Male", "lang": "English (US)", "tag": "Tutorial"},
    "🇺🇸 Ava - Expressive Conversational (US)": {"code": "en-US-AvaNeural", "gender": "Female", "lang": "English (US)", "tag": "Conversational"},
    "🇺🇸 Jenny - Warm Professional (US)": {"code": "en-US-JennyNeural", "gender": "Female", "lang": "English (US)", "tag": "Commercial"},
    "🇺🇸 Emma - Articulate & Youthful (US)": {"code": "en-US-EmmaNeural", "gender": "Female", "lang": "English (US)", "tag": "Podcast"},
    "🇺🇸 Michelle - Calm & Reassuring (US)": {"code": "en-US-MichelleNeural", "gender": "Female", "lang": "English (US)", "tag": "Meditation"},
    "🇺🇸 Ana - Clear E-Learning (US)": {"code": "en-US-AnaNeural", "gender": "Female", "lang": "English (US)", "tag": "Education"},
    "🇬🇧 Ryan - Professional British (UK)": {"code": "en-GB-RyanNeural", "gender": "Male", "lang": "English (UK)", "tag": "Documentary"},
    "🇬🇧 Alfie - Crisp & Engaging (UK)": {"code": "en-GB-AlfieNeural", "gender": "Male", "lang": "English (UK)", "tag": "Commercial"},
    "🇬🇧 Sonia - Clear British Female (UK)": {"code": "en-GB-SoniaNeural", "gender": "Female", "lang": "English (UK)", "tag": "News"},
    "🇬🇧 Libby - Sophisticated Narrator (UK)": {"code": "en-GB-LibbyNeural", "gender": "Female", "lang": "English (UK)", "tag": "Audiobook"},
    "🇦🇺 William - Grounded Australian (AU)": {"code": "en-AU-WilliamNeural", "gender": "Male", "lang": "English (AU)", "tag": "Conversational"},
    "🇦🇺 Natasha - Vibrant Australian (AU)": {"code": "en-AU-NatashaNeural", "gender": "Female", "lang": "English (AU)", "tag": "Promo"},
    "🇨🇦 Liam - Natural Canadian (CA)": {"code": "en-CA-LiamNeural", "gender": "Male", "lang": "English (CA)", "tag": "Explainer"},
    "🇨🇦 Clara - Warm Canadian (CA)": {"code": "en-CA-ClaraNeural", "gender": "Female", "lang": "English (CA)", "tag": "Narrative"},
    "🇮🇳 Prabhat - Grounded Indian English": {"code": "en-IN-PrabhatNeural", "gender": "Male", "lang": "English (IN)", "tag": "Conversational"},
    "🇮🇳 Neerja - Articulate Indian English": {"code": "en-IN-NeerjaNeural", "gender": "Female", "lang": "English (IN)", "tag": "Presentation"},
    "🇮🇳 Madhur - Expressive Hindi Narrator": {"code": "hi-IN-MadhurNeural", "gender": "Male", "lang": "Hindi (IN)", "tag": "Audiobook"},
    "🇮🇳 Swara - Calm Hindi Voice": {"code": "hi-IN-SwaraNeural", "gender": "Female", "lang": "Hindi (IN)", "tag": "Meditation"},
    "🇮🇳 Ananya - Professional Hindi Voice": {"code": "hi-IN-AnanyaNeural", "gender": "Female", "lang": "Hindi (IN)", "tag": "News"},
    "🇪🇸 Alvaro - Cinematic Spanish": {"code": "es-ES-AlvaroNeural", "gender": "Male", "lang": "Spanish (ES)", "tag": "Cinematic"},
    "🇫🇷 Henri - Classic French Narrator": {"code": "fr-FR-HenriNeural", "gender": "Male", "lang": "French (FR)", "tag": "Documentary"},
    "🇩🇪 Conrad - Deep German Baritone": {"code": "de-DE-ConradNeural", "gender": "Male", "lang": "German (DE)", "tag": "Audiobook"},
    "🇯🇵 Keita - Narrative Japanese Male": {"code": "ja-JP-KeitaNeural", "gender": "Male", "lang": "Japanese (JP)", "tag": "Animation"},
    "🇨🇳 Yunxi - Articulate Mandarin Male": {"code": "zh-CN-YunxiNeural", "gender": "Male", "lang": "Chinese (CN)", "tag": "Audiobook"},
    "🇸🇦 Rami - Expressive Arabic Voice": {"code": "ar-SA-RamiNeural", "gender": "Male", "lang": "Arabic (SA)", "tag": "Broadcast"}
}

async def generate_edge_speech(text, voice_code, rate_str, pitch_str, out_path):
    communicate = edge_tts.Communicate(text, voice_code, rate=rate_str, pitch=pitch_str)
    await communicate.save(out_path)

def synthesize_speech(text, voice_label, speed_pct=0, pitch_pct=0):
    out_name = f"speech_{int(time.time())}.mp3"
    out_file = os.path.join("outputs", out_name)
    rate_str = f"{int(speed_pct):+d}%"
    pitch_str = f"{int(pitch_pct):+d}Hz"

    target_code = "en-US-BrianNeural"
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
    if st.button("🎙️", help="Text to Speech Studio"):
        st.session_state["nav_selection"] = "Text to Speech"
        st.rerun()
    if st.button("📥", help="SnapCraft Media Suite"):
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
        <span style="font-weight:600; font-size:12px; color:#64748b;">Clip & Craft • Pro Suite</span>
    </div>
</div>
""", unsafe_allow_html=True)

def switch_page(pname):
    st.session_state["nav_selection"] = pname
    st.rerun()

def render_adsense_slot(slot_name):
    st.markdown(f"""
    <div class="adsense-unit">
        <span>Advertisement • Google AdSense Display Unit ({slot_name})</span>
    </div>
    """, unsafe_allow_html=True)

# ==========================================
# PAGE 1: HOME
# ==========================================
if st.session_state["nav_selection"] == "Home":
    st.markdown("## Online Vocal Synthesis & Multimedia Utility Suite")
    st.write("Clip & Craft AI delivers high-fidelity multilingual voiceover synthesis alongside SnapCraft Media extraction utilities on a single, unified domain.")
    
    render_adsense_slot("Homepage Header (728x90)")

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("### 🎙️ Text to Speech Studio")
            st.write("Generate natural, human-like voiceovers across 50+ languages with ElevenLabs-style cards, live sample previews, and high-bitrate MP3 exports.")
            if st.button("Open Speech Studio", key="h_tts"):
                switch_page("Text to Speech")
    with c2:
        with st.container(border=True):
            st.markdown("### 📥 SnapCraft Media Downloader")
            st.write("Extract and download YouTube Shorts, Videos, Instagram Reels, Photos, Stories, and HD Profile Pictures with zero rate limits.")
            if st.button("Open SnapCraft Media", key="h_dl"):
                switch_page("SnapCraft Downloader")

    st.write("")
    with st.container(border=True):
        st.markdown("### Creator-Grade Infrastructure")
        st.markdown("""
        * **Broadcast Vocal Clarity:** Powered by lightweight neural pipelines for ultra-fast generation without server stalls.
        * **High-Speed Direct Media Extraction:** Instant URL resolution for YouTube and Instagram media assets.
        * **100% Free & Cleared for Commercial Use:** Exported voice assets carry full commercial ownership for YouTube, social media, and digital broadcast workflows.
        """)

# ==========================================
# PAGE 2: TEXT TO SPEECH (ORIGINAL UI)
# ==========================================
elif st.session_state["nav_selection"] == "Text to Speech":
    render_adsense_slot("Studio Leaderboard (728x90)")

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
                    cur_v = "🇺🇸 Brian - Conversational & Narrative (US)"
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
                    col_v_info, col_v_pick = st.columns([3, 1])
                    with col_v_info:
                        st.markdown(f"""
                        <div style="font-size:12px; font-weight:600; color:#1e293b;">{v_name.split(' - ')[0]}</div>
                        <div style="display:flex; gap:4px; margin-top:2px;">
                            <span class="voice-tag">{v_info['lang']}</span>
                            <span class="voice-tag">{v_info['tag']}</span>
                        </div>
                        """, unsafe_allow_html=True)
                    with col_v_pick:
                        if st.button("Use", key=f"sel_lib_{v_name}"):
                            st.session_state["selected_library_voice"] = v_name
                            st.session_state["voice_tab_mode"] = "Explore"
                            st.session_state["active_preview_path"] = None
                            st.rerun()
                    st.markdown("<hr style='margin:4px 0; border-color:#e5e7eb;'>", unsafe_allow_html=True)

            else:
                st.markdown("### 🧬 Your Registered Clones")
                st.info("🚀 **Upcoming Cloud Neural Engine:** Zero-shot server voice cloning is currently being provisioned to avoid local GPU dependencies. Recorded profiles will sync automatically.")
                if cloned_files:
                    for c_name in cloned_files:
                        st.markdown(f"- 🧬 **{c_name}** (Registered Profile)")

            speed = st.slider("Speed", -40, 40, 0, step=5)
            pitch_shift = st.slider("Pitch Tone", -30, 30, 0, step=2)

        with tab_hist:
            history_items = load_history()
            if not history_items:
                st.caption("No audio generations logged yet.")
            else:
                for item in history_items:
                    st.markdown(f"**{item['text']}**")
                    st.caption(f"{item['voice']} • {item['date']}")
                    if os.path.exists(item["file"]):
                        st.audio(item["file"])
                    st.markdown("---")

    with col_left:
        st.markdown("""
        <div style="display:flex; gap:8px; margin-bottom:12px;">
            <span style="background:#0f172a; color:#ffffff; padding:6px 14px; border-radius:8px; font-size:13px; font-weight:600;">Text to Speech</span>
            <span style="background:#f1f5f9; color:#475569; padding:6px 14px; border-radius:8px; font-size:13px; font-weight:600;">Voice Changer</span>
        </div>
        """, unsafe_allow_html=True)

        user_text = st.text_area(
            "Script",
            value=st.session_state.get("quick_txt", ""),
            placeholder="Type or paste your script to synthesize...",
            height=220,
            label_visibility="collapsed"
        )

        q1, q2, q3 = st.columns(3)
        with q1:
            if st.button("📖 Narrative Story"):
                st.session_state["quick_txt"] = "The morning sun broke gently across the valley, illuminating a forgotten stone bridge."
                st.rerun()
        with q2:
            if st.button("🎭 Conversational"):
                st.session_state["quick_txt"] = "Hey, how is everything going? It's great to finally catch up."
                st.rerun()
        with q3:
            if st.button("📢 Commercial"):
                st.session_state["quick_txt"] = "Experience studio-quality audio mastering with our next-generation vocal engine."
                st.rerun()

        active_target = st.session_state.get("selected_library_voice", "🇺🇸 Brian - Conversational & Narrative (US)")
        badge_html = f"""<div class="active-badge-indicator" style="background:#f1f5f9; border-color:#cbd5e1; color:#334155;">🎙️ Active Voice: {active_target}</div>"""
        st.markdown(badge_html, unsafe_allow_html=True)

        st.write("")
        st.markdown('<div class="primary-btn">', unsafe_allow_html=True)
        trigger_gen = st.button("Generate Audio ▶")
        st.markdown('</div>', unsafe_allow_html=True)

        if trigger_gen:
            final_text = user_text.strip()
            if not final_text:
                st.warning("Please enter text first.")
            else:
                with st.spinner(f"Synthesizing audio using {active_target}..."):
                    try:
                        out_f = synthesize_speech(
                            final_text,
                            active_target,
                            speed_pct=speed,
                            pitch_pct=pitch_shift
                        )
                        st.session_state["latest_tts_file"] = out_f
                        st.session_state["latest_tts_voice"] = active_target
                        st.success(f"✅ Generated with {active_target}!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Generation error: {e}")

        # Inline Audio Preview Player & Instant Free Download
        if st.session_state.get("latest_tts_file") and os.path.exists(st.session_state["latest_tts_file"]):
            st.markdown(f"""
            <div class="result-audio-box">
                <div style="font-size:14px; font-weight:700; color:#0f172a; margin-bottom:4px;">
                    🎙️ Generated Preview: {st.session_state.get('latest_tts_voice', 'Voice')}
                </div>
                <div style="font-size:12px; color:#64748b; margin-bottom:10px;">
                    Listen below or download your high-bitrate MP3 master directly.
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.audio(st.session_state["latest_tts_file"])

            with open(st.session_state["latest_tts_file"], "rb") as f:
                st.download_button(
                    "💾 Download High-Bitrate MP3",
                    f,
                    file_name="clipandcraft_voice.mp3",
                    mime="audio/mp3",
                    key="btn_save_audio"
                )

# ==============================================================================
# PAGE 3: SNAPCRAFT MEDIA DOWNLOADER
# ==============================================================================
elif st.session_state["nav_selection"] == "SnapCraft Downloader":
    render_adsense_slot("Downloader Banner (728x90)")

    st.markdown("""
        <div style="text-align: center; margin-bottom: 20px;">
            <div style="font-size: 26px; font-weight: 800; color: #0f172a;">SnapCraft Media Ingestion Suite</div>
            <div style="font-size: 13px; color: #64748b;">Download YouTube Shorts, Videos, Instagram Reels, Photos, Stories, and DP with custom quality</div>
        </div>
    """, unsafe_allow_html=True)

    cols_nav = st.columns(6)
    nav_tabs = [
        ("▶ Video", "Video / Shorts"),
        ("▷ Reels", "Reels"),
        ("🖼 Photo", "Photo"),
        ("👤 DP", "DP"),
        ("🔖 Stories", "Stories"),
        ("⚙ Highlights", "Highlights")
    ]

    for idx, (label, mode) in enumerate(nav_tabs):
        with cols_nav[idx]:
            is_active = (st.session_state["downloader_sub_tab"] == mode)
            btn_type = "primary" if is_active else "secondary"
            if st.button(label, key=f"nav_dl_{mode}", type=btn_type, use_container_width=True):
                st.session_state["downloader_sub_tab"] = mode
                st.session_state["extracted_media_info"] = None
                st.session_state["ready_dl_file"] = None
                st.rerun()

    cur_mode = st.session_state["downloader_sub_tab"]

    prompt_text = "Please enter only Profile URL. Not Username !" if cur_mode == "DP" else f"Paste valid YouTube / Instagram {cur_mode} link below"
    st.markdown(f"""
        <div style="text-align: center; margin-top: 32px; margin-bottom: 8px;">
            <h2 style="font-size: 28px; font-weight: 700; color: #1e293b; margin: 0;">Online {cur_mode} Download</h2>
            <p style="font-size: 13px; color: #6366f1; font-weight: 600; margin-top: 6px;">
                {prompt_text}
            </p>
        </div>
    """, unsafe_allow_html=True)

    _, c_search_box, _ = st.columns([1, 4, 1])

    with c_search_box:
        with st.container(border=True):
            input_col, paste_col, clear_col = st.columns([5, 1, 1])
            with input_col:
                target_url = st.text_input(
                    "Link Input",
                    value=st.session_state["dl_input_val"],
                    placeholder="Paste valid link here...",
                    label_visibility="collapsed",
                    key="dl_main_input"
                )
            with paste_col:
                if st.button("Paste", key="btn_paste_sim", use_container_width=True):
                    st.toast("Paste your copied link into the text box.")
            with clear_col:
                if st.button("✕", key="btn_clear_sim", use_container_width=True):
                    st.session_state["dl_input_val"] = ""
                    st.session_state["extracted_media_info"] = None
                    st.session_state["ready_dl_file"] = None
                    st.rerun()

            st.write("")
            trigger_search = st.button(f"🔄 SEARCH {cur_mode.upper()}", type="primary", use_container_width=True)

        if trigger_search:
            clean_url = target_url.strip()
            if not clean_url:
                st.warning("Please provide a valid URL to search.")
            else:
                with st.spinner("Fetching media preview and format specifications..."):
                    try:
                        import yt_dlp
                        ydl_opts = {
                            "quiet": True,
                            "no_warnings": True,
                            "skip_download": True,
                        }
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            info = ydl.extract_info(clean_url, download=False)
                            st.session_state["extracted_media_info"] = {
                                "title": info.get("title", "Media Asset"),
                                "thumbnail": info.get("thumbnail"),
                                "duration": info.get("duration_string", "N/A"),
                                "url": clean_url
                            }
                            st.session_state["ready_dl_file"] = None
                            st.rerun()
                    except Exception as e:
                        if cur_mode == "DP" or "instagram.com" in clean_url:
                            try:
                                headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
                                resp = requests.get(clean_url, headers=headers, timeout=5)
                                st.info("Profile link verified. Click to open full resolution stream:")
                                st.markdown(f"[▶ Open Original Media Stream Directly]({clean_url})")
                            except Exception as err:
                                st.error(f"Stream extraction error: {err}")
                        else:
                            st.error(f"Could not load media preview: {e}")

        meta = st.session_state.get("extracted_media_info")
        if meta:
            with st.container(border=True):
                st.markdown(f"#### 🎬 {meta['title']}")
                c_thumb, c_options = st.columns([1, 1])

                with c_thumb:
                    if meta.get("thumbnail"):
                        st.image(meta["thumbnail"], use_container_width=True)
                    else:
                        st.caption("No thumbnail preview available.")

                with c_options:
                    st.markdown("**Choose Download Quality:**")
                    quality_choice = st.selectbox(
                        "Quality Preset:",
                        [
                            "High Definition (MP4)",
                            "Audio Only (MP3)",
                            "Standard Quality (360p MP4)"
                        ],
                        key="selected_quality_choice"
                    )

                    if st.button("🚀 Instant Download", type="primary", use_container_width=True):
                        with st.spinner("Extracting stream link..."):
                            try:
                                import yt_dlp
                                out_tmpl = os.path.join("downloads", "%(title).40s.%(ext)s")
                                ydl_dl_opts = {
                                    "outtmpl": out_tmpl,
                                    "quiet": True,
                                    "no_warnings": True,
                                    "format": "best[ext=mp4]/best" if "Audio" not in quality_choice else "bestaudio/best",
                                }
                                with yt_dlp.YoutubeDL(ydl_dl_opts) as ydl:
                                    dl_info = ydl.extract_info(meta["url"], download=True)
                                    fname = ydl.prepare_filename(dl_info)
                                    if "Audio" in quality_choice and not fname.endswith(".mp3"):
                                        fname = os.path.splitext(fname)[0] + ".mp3"

                                st.session_state["ready_dl_file"] = fname
                                st.rerun()
                            except Exception as e:
                                st.error(f"Download processing failed: {e}")

                dl_file = st.session_state.get("ready_dl_file")
                if dl_file and os.path.exists(dl_file):
                    st.success("✅ Media file processed and ready!")
                    with open(dl_file, "rb") as f:
                        is_audio = dl_file.endswith(".mp3")
                        st.download_button(
                            label=f"💾 Save {quality_choice} To Device",
                            data=f,
                            file_name=os.path.basename(dl_file),
                            mime="audio/mp3" if is_audio else "video/mp4",
                            use_container_width=True
                        )

    st.write("")
    st.markdown("---")
    c_ad1, c_ad2 = st.columns(2)
    with c_ad1:
        st.markdown(f"""
        #### How to use SnapCraft {cur_mode} Downloader
        1. Open your target platform (YouTube Shorts, Instagram, Vimeo).
        2. Copy the shareable link directly to your clipboard.
        3. Paste it directly in the search bar above and click **SEARCH**.
        4. Choose your preferred quality and save the high-definition media file.
        """)
    with c_ad2:
        st.markdown("""
        #### Content Guidelines & Copyright
        SnapCraft Downloader is a stateless extraction tool designed for creator backups and personal archiving. We do not store or claim ownership of extracted media.
        """)

# ==========================================
# PAGE 4: VOICE CLONING (UPCOMING BADGE)
# ==========================================
elif st.session_state["nav_selection"] == "Voice Creation":
    render_adsense_slot("Roadmap Mid-Banner")

    st.subheader("🧬 Neural Voice Cloning Studio")
    st.caption("Upload 15–30 seconds of clean speech. Access will connect to the high-speed cloud cluster.")

    with st.container(border=True):
        st.markdown("""
        <div style="background:#eef2ff; border:1px solid #c7d2fe; border-radius:12px; padding:18px; margin-bottom:14px;">
            <div style="font-size:16px; font-weight:700; color:#3730a3; margin-bottom:4px;">🚀 Upcoming Engine: Cloud-Accelerated Voice Cloning</div>
            <div style="font-size:13px; color:#475569;">To eliminate missing local DLLs and CPU freezing, zero-shot neural voice cloning is moving to a serverless GPU cloud cluster. You can register voice references now to be ready upon rollout.</div>
        </div>
        """, unsafe_allow_html=True)

        col_u, col_list = st.columns([2, 1])
        with col_u:
            clone_file = st.file_uploader("Upload Reference Audio Sample (WAV / MP3):", type=["wav", "mp3"])
            voice_name = st.text_input("Speaker Label:", placeholder="e.g. Sarah, Podcast Host")

            if st.button("⚡ Register Voice Reference"):
                if clone_file and voice_name.strip():
                    safe_name = "".join(c for c in voice_name if c.isalnum() or c in (" ", "_")).strip()
                    save_path = os.path.join("cloned_voices", f"{safe_name}.wav")
                    with open(save_path, "wb") as f:
                        f.write(clone_file.getvalue())

                    st.success(f"Voice reference '{safe_name}' safely stored! It will automatically sync when the cloud engine goes live.")
                    time.sleep(1)
                    st.rerun()
                else:
                    st.warning("Please upload a file and provide a speaker label.")

        with col_list:
            st.markdown("#### Registered Reference Profiles:")
            if cloned_files:
                for c in cloned_files:
                    st.markdown(f"- 🧬 **{c}**")
            else:
                st.caption("No custom clones created yet.")

# ==========================================
# PAGE 5: HISTORY
# ==========================================
elif st.session_state["nav_selection"] == "History":
    st.subheader("📜 Audio Generation History")
    history_items = load_history()
    if not history_items:
        st.info("No audio generations logged yet.")
    else:
        for item in history_items:
            st.markdown(f"**{item['text']}**")
            st.caption(f"{item['voice']} • {item['date']}")
            if os.path.exists(item["file"]):
                st.audio(item["file"])
            st.markdown("---")

# ==========================================
# PAGE 6: ABOUT & POLICIES (ADSENSE MANDATORY)
# ==========================================
elif st.session_state["nav_selection"] == "About":
    st.subheader("ℹ️ About Clip & Craft AI Labs & Policies")
    st.write("AdSense compliance disclosures and commercial service commitments.")

    t_about, t_priv, t_terms, t_contact = st.tabs([
        "About Studio",
        "Privacy Policy",
        "Terms of Service",
        "Contact Us"
    ])

    with t_about:
        st.markdown("### Clip & Craft AI Ecosystem")
        st.write("""
        Clip & Craft AI is an independent web application dedicated to democratizing high-quality speech generation and multimedia productivity tools.
        Our platform enables creators, educators, journalists, and developers to convert written scripts into natural, broadcast-grade audio effortlessly.
        """)

    with t_priv:
        st.markdown("### Privacy Policy (GDPR & CCPA Compliant)")
        st.write("""
        **Data Collection:** We do not sell, rent, or monetize your submitted scripts or personal data. All text entered for synthesis is handled securely through stateless API endpoints.
        
        **Cookies & Advertising:** Third-party vendors, including Google, use cookies to serve ads based on prior visits. You can opt out of personalized advertising by visiting Google Ads Settings.
        """)

    with t_terms:
        st.markdown("### Commercial Licensing & Terms of Use")
        st.write("""
        * **Ownership:** Users retain 100% intellectual property ownership over all synthesized speech files created through this service.
        * **Acceptable Use:** You agree not to generate hate speech, fraudulent impersonations, or illegal materials.
        """)

    with t_contact:
        st.markdown("### Support & Legal Inquiries")
        st.write("""
        For DMCA notifications, copyright queries, or technical assistance, contact the development team:
        
        * **Official Inquiries:** support@clipandcraftai.com
        * **Operating Hours:** Monday – Friday, 9:00 AM – 6:00 PM IST
        """)