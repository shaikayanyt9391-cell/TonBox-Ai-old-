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
[ -f "static/og-image.png" ] && cp static/og-image.png "$STATIC_DIR/og-image.png"

# Patch SEO, meta tags, and loading screen
python patch_streamlit_index.py || true

# Run Streamlit Application
streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
