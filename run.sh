#!/bin/bash
INDEX_FILE=$(python -c "import streamlit, os; print(os.path.join(os.path.dirname(streamlit.__file__), 'static', 'index.html'))")
STATIC_DIR=$(python -c "import streamlit, os; print(os.path.join(os.path.dirname(streamlit.__file__), 'static'))")

# Copy static assets to the core server path
[ -f "sitemap.xml" ] && cp sitemap.xml "$STATIC_DIR/sitemap.xml"
[ -f "ads.txt" ] && cp ads.txt "$STATIC_DIR/ads.txt"
[ -f "text-to-speech.html" ] && cp text-to-speech.html "$STATIC_DIR/text-to-speech.html"

# Inject full SEO meta tags and AdSense verification into Streamlit head
if [ -f "$INDEX_FILE" ]; then
    sed -i 's|<head>|<head><title>TonBox AI — Free AI Voice Generator & Media Studio</title><meta name="description" content="Generate realistic neural text-to-speech voiceovers and process social media content instantly. Free online audio tool by TonBox AI."><meta name="keywords" content="text to speech, AI voice generator, download youtube shorts, reels downloader, online tts"><meta name="google-site-verification" content="UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk"><meta name="google-adsense-account" content="ca-pub-9661156632839522"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9661156632839522" crossorigin="anonymous"></script>|g' "$INDEX_FILE"
fi

streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
