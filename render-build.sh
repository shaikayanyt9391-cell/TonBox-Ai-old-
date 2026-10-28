#!/usr/bin/env bash
# Render (Python runtime) build script. Build Command in Render: bash render-build.sh
set -o errexit

pip install --upgrade pip
pip install -r requirements.txt
pip install -U yt-dlp yt-dlp-ejs

mkdir -p bin

# Deno: JavaScript runtime yt-dlp needs for YouTube
if [ ! -x bin/deno ]; then
  curl -fsSL https://github.com/denoland/deno/releases/latest/download/deno-x86_64-unknown-linux-gnu.zip -o /tmp/deno.zip
  python3 -c "import zipfile; zipfile.ZipFile('/tmp/deno.zip').extractall('bin')"
  chmod +x bin/deno
fi

# ffmpeg: static build, only if the system has none
if ! command -v ffmpeg >/dev/null 2>&1 && [ ! -x bin/ffmpeg ]; then
  curl -fsSL https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz -o /tmp/ffmpeg.tar.xz
  tar -xJf /tmp/ffmpeg.tar.xz -C /tmp
  cp /tmp/ffmpeg-*-static/ffmpeg /tmp/ffmpeg-*-static/ffprobe bin/
  chmod +x bin/ffmpeg bin/ffprobe
fi

echo "deno: $(bin/deno --version | head -1)"
echo "ffmpeg: $( (command -v ffmpeg >/dev/null && ffmpeg -version | head -1) || bin/ffmpeg -version | head -1 )"

# Loading screen for the Studio
python3 patch_streamlit_index.py || true
