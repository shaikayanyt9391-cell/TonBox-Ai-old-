import os
import re
import tempfile
import streamlit as st
import yt_dlp

# --- Page Configuration ---
st.set_page_config(
    page_title="TonBox AI — Media Ingestion Suite",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Custom Styling
st.markdown("""
<style>
    .main-title { font-size: 2.2rem; font-weight: 800; text-align: center; margin-bottom: 0.2rem; }
    .sub-title { font-size: 1rem; color: #888; text-align: center; margin-bottom: 2rem; }
    .stButton>button { width: 100%; border-radius: 8px; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">SnapCraft Media Ingestion Suite</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Download YouTube Shorts, Videos, Instagram Reels, Photos, Stories, and DP with custom quality</div>', unsafe_allow_html=True)

# Navigation tabs
tabs = st.tabs(["▶ Video / Shorts", "▷ Reels", "📷 Photo", "👤 DP", "🔖 Stories", "⚙ Highlights"])

def get_base_ydl_opts():
    """Generates options that bypass datacenter bot detection."""
    opts = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'noplaylist': True,
        # Force Android client which bypasses web-client bot detection challenges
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
    
    # Use cookies.txt if provided in repo root
    if os.path.exists("cookies.txt"):
        opts['cookiefile'] = "cookies.txt"
    elif os.path.exists("static/cookies.txt"):
        opts['cookiefile'] = "static/cookies.txt"
        
    return opts

# --- TAB 1: YouTube Video / Shorts ---
with tabs[0]:
    st.subheader("Online Video / Shorts Download")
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
                            
                            # Stream direct download button if progressive URL is present
                            if stream_url:
                                st.markdown(f'<a href="{stream_url}" target="_blank" download="{title}.mp4"><button style="background-color:#4CAF50;color:white;padding:10px 24px;border:none;border-radius:4px;cursor:pointer;width:100%;font-weight:bold;">⬇ Direct Download (MP4)</button></a>', unsafe_allow_html=True)
                            else:
                                st.info("Processing temporary server link...")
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
                    err_msg = str(e)
                    st.error(f"Could not load media preview: {err_msg}")
                    if "Sign in to confirm" in err_msg:
                        st.info("Tip: YouTube requires cookies for this video on datacenter servers. Add a cookies.txt file to your repository to bypass this permanently.")

# --- TAB 2: Instagram Reels ---
with tabs[1]:
    st.subheader("Instagram Reels Download")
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

# --- Remaining Placeholder Tabs ---
for idx, tab_name in enumerate(["Photo", "DP", "Stories", "Highlights"], start=2):
    with tabs[idx]:
        st.subheader(f"Download Instagram {tab_name}")
        st.text_input(f"Enter target profile username or {tab_name} URL:", key=f"input_{tab_name}")
        st.button(f"🔍 EXTRACT {tab_name.upper()}", key=f"btn_{tab_name}")

st.divider()

# --- SEO Visible Body Copy (Indexed by Google) ---
st.markdown("""
### About TonBox AI Media Studio
**TonBox AI** provides neural text-to-speech audio synthesis and high-speed digital media processing utilities.

#### Core Capabilities:
- **Multilingual Neural Text-to-Speech:** Convert scripts into lifelike voice tracks for YouTube Shorts, Reels, presentations, and tutorials across global languages.
- **Fast Media Processing:** Download and convert audio and video assets quickly with zero watermarks.
- **Low Latency & High Fidelity:** Direct synthesis built for content creators and video editors.

#### How to Use:
1. Select your target tool or format above.
2. Input your text script or media link.
3. Preview the output and download your high-quality MP3 or MP4 file instantly.
""")
