import os
import re
import asyncio
import tempfile
import streamlit as st
import yt_dlp
import edge_tts

# --- Page Configuration ---
st.set_page_config(
    page_title="TonBox AI — Neural TTS & Media Studio",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom Styling
st.markdown("""
<style>
    .main-header { font-size: 2.2rem; font-weight: 800; text-align: center; margin-bottom: 0.2rem; }
    .sub-header { font-size: 1rem; color: #888; text-align: center; margin-bottom: 1.5rem; }
    .stButton>button { width: 100%; border-radius: 8px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-header">TonBox AI Studio</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Neural Text-to-Speech Generation & High-Speed Media Utilities</div>', unsafe_allow_html=True)

# Main Studio Navigation
main_mode = st.radio(
    "Select Utility:",
    ["🎙️ Neural Text to Speech", "🎬 SnapCraft Media Downloader"],
    horizontal=True,
    label_visibility="collapsed"
)

# ==========================================
# MODULE 1: NEURAL TEXT TO SPEECH
# ==========================================
if main_mode == "🎙️ Neural Text to Speech":
    st.subheader("Realistic AI Voice Generator")
    st.caption("Generate expressive, human-like voiceovers for YouTube Shorts, Reels, and audiobooks.")

    col_text, col_settings = st.columns([2, 1])

    VOICE_OPTIONS = {
        "English (US) - Christopher (Male)": "en-US-ChristopherNeural",
        "English (US) - Jenny (Female)": "en-US-JennyNeural",
        "English (US) - Guy (Male)": "en-US-GuyNeural",
        "English (India) - Neerja (Female)": "en-IN-NeerjaNeural",
        "English (India) - Prabhat (Male)": "en-IN-PrabhatNeural",
        "Hindi (India) - Swara (Female)": "hi-IN-SwaraNeural",
        "Hindi (India) - Madhur (Male)": "hi-IN-MadhurNeural",
        "Telugu (India) - Mohan (Male)": "te-IN-MohanNeural",
        "Telugu (India) - Shruti (Female)": "te-IN-ShrutiNeural",
        "English (UK) - Sonia (Female)": "en-GB-SoniaNeural",
        "English (UK) - Ryan (Male)": "en-GB-RyanNeural"
    }

    with col_settings:
        selected_voice_label = st.selectbox("Select Voice & Accent", list(VOICE_OPTIONS.keys()))
        selected_voice = VOICE_OPTIONS[selected_voice_label]
        
        rate = st.slider("Speech Rate", min_value=-50, max_value=50, value=0, step=5, format="%d%%")
        pitch = st.slider("Pitch Adjustment", min_value=-30, max_value=30, value=0, step=5, format="%dHz")
        
        rate_str = f"+{rate}%" if rate >= 0 else f"{rate}%"
        pitch_str = f"+{pitch}Hz" if pitch >= 0 else f"{pitch}Hz"

    with col_text:
        input_text = st.text_area(
            "Enter Script / Text to Synthesize:",
            placeholder="Type or paste your text here to generate natural AI speech...",
            height=200
        )
        generate_btn = st.button("✨ GENERATE AI VOICEOVER", type="primary")

    if generate_btn:
        if not input_text.strip():
            st.warning("Please enter some text before generating.")
        else:
            with st.spinner("Synthesizing neural voice track..."):
                try:
                    async def run_tts(text, voice, out_path, r, p):
                        communicate = edge_tts.Communicate(text=text, voice=voice, rate=r, pitch=p)
                        await communicate.save(out_path)

                    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp_audio:
                        output_filepath = tmp_audio.name

                    # Run asynchronous generation
                    asyncio.run(run_tts(input_text, selected_voice, output_filepath, rate_str, pitch_str))

                    if os.path.exists(output_filepath) and os.path.getsize(output_filepath) > 0:
                        st.success("Voiceover generated successfully!")
                        with open(output_filepath, "rb") as audio_file:
                            audio_bytes = audio_file.read()

                        st.audio(audio_bytes, format="audio/mp3")
                        st.download_button(
                            label="⬇ Download Voiceover (MP3)",
                            data=audio_bytes,
                            file_name="tonbox_voiceover.mp3",
                            mime="audio/mp3"
                        )
                        os.remove(output_filepath)
                    else:
                        st.error("Audio generation completed but file was empty.")
                except Exception as e:
                    st.error(f"Voice generation failed: {str(e)}")

# ==========================================
# MODULE 2: MEDIA INGESTION / DOWNLOADER
# ==========================================
else:
    st.subheader("SnapCraft Media Ingestion Suite")
    st.caption("Download YouTube Shorts, Videos, and Instagram Reels with direct stream extraction.")

    tabs = st.tabs(["▶ Video / Shorts", "▷ Reels", "📷 Photo", "👤 DP", "🔖 Stories", "⚙ Highlights"])

    def get_base_ydl_opts():
        """Bypasses datacenter IP blocks using official mobile client emulation."""
        opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'noplaylist': True,
            'extractor_args': {
                'youtube': {
                    'player_client': ['android', 'ios', 'web'],
                    'player_skip': ['webpage', 'configs']
                }
            },
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Linux; Android 13; SM-S908B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/112.0.0.0 Mobile Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
            }
        }
        if os.path.exists("cookies.txt"):
            opts['cookiefile'] = "cookies.txt"
        elif os.path.exists("static/cookies.txt"):
            opts['cookiefile'] = "static/cookies.txt"
        return opts

    # TAB 1: YouTube Video / Shorts
    with tabs[0]:
        st.write("#### Online Video / Shorts Download")
        yt_url = st.text_input("Paste valid YouTube Video / Shorts link below:", placeholder="https://www.youtube.com/watch?v=...")

        if st.button("🔍 SEARCH VIDEO / SHORTS", key="search_yt"):
            if not yt_url.strip():
                st.warning("Please enter a valid link.")
            else:
                with st.spinner("Extracting media stream..."):
                    try:
                        ydl_opts = get_base_ydl_opts()
                        ydl_opts['format'] = 'best[ext=mp4]/best'
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            info = ydl.extract_info(yt_url, download=False)
                            title = info.get('title', 'Downloaded_Video')
                            thumbnail = info.get('thumbnail', None)
                            duration = info.get('duration', 0)
                            stream_url = info.get('url', None)

                            col1, col2 = st.columns([1, 2])
                            with col1:
                                if thumbnail:
                                    st.image(thumbnail, use_container_width=True)
                            with col2:
                                st.write(f"**Title:** {title}")
                                if duration:
                                    st.write(f"**Duration:** {duration}s")
                                if stream_url:
                                    st.markdown(f'<a href="{stream_url}" target="_blank" download="{title}.mp4"><button style="background-color:#4CAF50;color:white;padding:10px 24px;border:none;border-radius:4px;cursor:pointer;width:100%;font-weight:bold;">⬇ Direct Download (MP4)</button></a>', unsafe_allow_html=True)
                                else:
                                    with tempfile.TemporaryDirectory() as tmp_dir:
                                        out_path = os.path.join(tmp_dir, "%(title)s.%(ext)s")
                                        dl_opts = get_base_ydl_opts()
                                        dl_opts['outtmpl'] = out_path
                                        with yt_dlp.YoutubeDL(dl_opts) as dl_runner:
                                            dl_runner.download([yt_url])
                                            files = os.listdir(tmp_dir)
                                            if files:
                                                filepath = os.path.join(tmp_dir, files[0])
                                                with open(filepath, "rb") as f:
                                                    st.download_button(
                                                        label="💾 Download File Now",
                                                        data=f.read(),
                                                        file_name=files[0],
                                                        mime="video/mp4"
                                                    )
                    except Exception as e:
                        st.error(f"Could not load media preview: {str(e)}")

    # TAB 2: Instagram Reels
    with tabs[1]:
        st.write("#### Instagram Reels Download")
        insta_url = st.text_input("Paste Instagram Reel URL:", placeholder="https://www.instagram.com/reel/...")

        if st.button("🔍 SEARCH REEL", key="search_insta"):
            if not insta_url.strip():
                st.warning("Please paste a valid Instagram link.")
            else:
                with st.spinner("Fetching Instagram reel..."):
                    try:
                        ydl_opts = get_base_ydl_opts()
                        ydl_opts['format'] = 'best'
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            info = ydl.extract_info(insta_url, download=False)
                            title = info.get('title', 'Instagram_Reel')
                            thumb = info.get('thumbnail', None)
                            stream_url = info.get('url', None)

                            col1, col2 = st.columns([1, 2])
                            with col1:
                                if thumb:
                                    st.image(thumb, use_container_width=True)
                            with col2:
                                st.write(f"**Title:** {title}")
                                if stream_url:
                                    st.markdown(f'<a href="{stream_url}" target="_blank" download="reel.mp4"><button style="background-color:#4CAF50;color:white;padding:10px 24px;border:none;border-radius:4px;cursor:pointer;width:100%;font-weight:bold;">⬇ Direct Download (MP4)</button></a>', unsafe_allow_html=True)
                    except Exception as e:
                        st.error(f"Failed to fetch Instagram Reel: {str(e)}")

    # Placeholders for Remaining Tabs
    for idx, tab_name in enumerate(["Photo", "DP", "Stories", "Highlights"], start=2):
        with tabs[idx]:
            st.write(f"#### Download Instagram {tab_name}")
            st.text_input(f"Enter target profile username or {tab_name} URL:", key=f"input_{tab_name}")
            st.button(f"🔍 EXTRACT {tab_name.upper()}", key=f"btn_{tab_name}")

# ==========================================
# FOOTER: SEO DOCUMENTATION (GOOGLE INDEXING)
# ==========================================
st.divider()
st.markdown("""
### About TonBox AI Studio
**TonBox AI** provides neural text-to-speech audio synthesis and high-speed digital media processing utilities.

#### Core Capabilities:
- **Multilingual Neural Text-to-Speech:** Convert scripts into lifelike voice tracks for YouTube Shorts, Reels, presentations, and tutorials across global accents (US, UK, India - Hindi/Telugu/English).
- **Fast Media Processing:** Download and convert audio and video assets quickly with zero watermarks.
- **Low Latency & High Fidelity:** Direct synthesis built for content creators and video editors.

#### How to Use:
1. Select your target tool above (**Text to Speech** or **Media Downloader**).
2. Input your script or media link.
3. Preview the output and download your high-quality MP3 or MP4 file instantly.
""")
