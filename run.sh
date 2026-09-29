#!/bin/bash
# Find Streamlit's core template index.html and inject Google AdSense meta tag
INDEX_FILE=$(python -c "import streamlit, os; print(os.path.join(os.path.dirname(streamlit.__file__), 'static', 'index.html'))")

if [ -f "$INDEX_FILE" ]; then
    echo "Injecting AdSense tag into $INDEX_FILE"
    sed -i 's|<head>|<head><meta name="google-adsense-account" content="ca-pub-9661156632839522"><script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9661156632839522" crossorigin="anonymous"></script>|g' "$INDEX_FILE"
fi

# Start the Streamlit application
streamlit run app.py --server.port $PORT --server.address 0.0.0.0 --server.headless true
