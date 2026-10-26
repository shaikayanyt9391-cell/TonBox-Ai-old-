#!/bin/bash
INDEX_FILE=$(python -c "import streamlit, os; print(os.path.join(os.path.dirname(streamlit.__file__), 'static', 'index.html'))")
STATIC_DIR=$(python -c "import streamlit, os; print(os.path.join(os.path.dirname(streamlit.__file__), 'static'))")

# Copy static assets to Streamlit's served static folder
[ -f "sitemap.xml" ] && cp sitemap.xml "$STATIC_DIR/sitemap.xml"
[ -f "static/sitemap.xml" ] && cp static/sitemap.xml "$STATIC_DIR/sitemap.xml"
[ -f "robots.txt" ] && cp robots.txt "$STATIC_DIR/robots.txt"
[ -f "static/robots.txt" ] && cp static/robots.txt "$STATIC_DIR/robots.txt"
[ -f "ads.txt" ] && cp ads.txt "$STATIC_DIR/ads.txt"
[ -f "static/ads.txt" ] && cp static/ads.txt "$STATIC_DIR/ads.txt"
[ -f "text-to-speech.html" ] && cp text-to-speech.html "$STATIC_DIR/text-to-speech.html"
[ -f "static/text-to-speech.html" ] && cp static/text-to-speech.html "$STATIC_DIR/text-to-speech.html"

# Inject SEO meta tags, Google Verification, and AdSense into the Streamlit index.html template
if [ -f "$INDEX_FILE" ]; then
    sed -i 's|<head>|<head><title>TonBox AI — Free Unlimited Text to Speech Online \& HD Video Downloader</title><meta name="description" content="Free unlimited text to speech online with realistic AI voices and no character limits. Fast free YouTube Shorts downloader and Instagram Reels saver with zero watermark."><meta name="keywords" content="free unlimited text to speech, text to speech without character limit free, free ai voice generator no sign up, realistic text to speech mp3 download free, elevenlabs free alternative unlimited, best free text to speech for youtube shorts, natural text to speech converter free unlimited, youtube video download for free online, free youtube shorts downloader no watermark, yt video download 1080p free online, instagram reels downloader free without login, download shorts video to mp4 free unlimited, online video downloader free without app, extract audio from youtube video free mp3, snapcraft media downloader, tonbox ai"><meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1"><meta name="google-site-verification" content="UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk"><meta name="google-adsense-account" content="ca-pub-9661156632839522"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9661156632839522" crossorigin="anonymous"></script>|g' "$INDEX_FILE"
fi

# Run Streamlit Application
streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
