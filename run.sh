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
    sed -i 's|<head>|<head><title>Free Text to Speech Studio | TonBox AI</title><meta name="description" content="Free text to speech studio. Paste your script, pick a voice, adjust speed and pitch, and download an MP3. No sign-up."><meta name="google-site-verification" content="UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk"><meta name="google-adsense-account" content="ca-pub-9661156632839522">|g' "$INDEX_FILE"
fi

# Loading screen
python patch_streamlit_index.py || true

# Run Streamlit Application
streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
