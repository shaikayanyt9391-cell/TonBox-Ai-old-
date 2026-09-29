#!/bin/bash
# 1. Locate Streamlit core directories
INDEX_FILE=$(python -c "import streamlit, os; print(os.path.join(os.path.dirname(streamlit.__file__), 'static', 'index.html'))")
STATIC_DIR=$(python -c "import streamlit, os; print(os.path.join(os.path.dirname(streamlit.__file__), 'static'))")

# 2. Copy static crawler files directly into Streamlit's public asset directory
if [ -f "sitemap.xml" ]; then
    cp sitemap.xml "$STATIC_DIR/sitemap.xml"
fi

if [ -f "ads.txt" ]; then
    cp ads.txt "$STATIC_DIR/ads.txt"
fi

# 3. Inject Search Console and AdSense tags into the HTML template <head>
if [ -f "$INDEX_FILE" ]; then
    sed -i 's|<head>|<head><meta name="google-site-verification" content="UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk"><meta name="google-adsense-account" content="ca-pub-9661156632839522"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9661156632839522" crossorigin="anonymous"></script>|g' "$INDEX_FILE"
fi

# 4. Launch Streamlit
streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
