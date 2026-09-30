#!/usr/bin/env bash
# Exit on errors
set -o errexit

echo "1. Installing Python dependencies..."
pip install -r requirements.txt

echo "2. Checking for Node.js (JS Runtime)..."
# Render's Python environment actually hides a pre-installed version of Node.js.
# This command forces Render to wake it up and logs the version to prove it works.
node -v

echo "3. Installing FFmpeg locally for 1080p/4K audio merging..."
# Downloads the static FFmpeg binary directly into your app's folder
wget -q https://johnvansickle.com/ffmpeg/releases/ffmpeg-release-amd64-static.tar.xz
tar -xf ffmpeg-release-amd64-static.tar.xz
mv ffmpeg-*-static/ffmpeg .
mv ffmpeg-*-static/ffprobe .
rm -rf ffmpeg-*-static*

echo "Build complete! Node.js and FFmpeg are ready."
