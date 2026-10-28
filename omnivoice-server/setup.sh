#!/usr/bin/env bash
# Ubuntu (Oracle ARM ya x86). Ek baar chalao.
set -e
sudo apt-get update && sudo apt-get install -y python3-venv python3-pip ffmpeg git curl
# 8 GB swap (RAM kam padne par crash se bachata hai)
if [ ! -f /swapfile ]; then sudo fallocate -l 8G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile; fi
python3 -m venv ~/ov && source ~/ov/bin/activate
pip install --upgrade pip
pip install torch==2.8.0 torchaudio==2.8.0      # CPU build (GPU ho to OmniVoice README dekho)
pip install omnivoice                            # ya: pip install git+https://github.com/k2-fsa/OmniVoice.git
# Cloudflare Tunnel
ARCH=$(dpkg --print-architecture); curl -L -o /tmp/cf.deb https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-$ARCH.deb && sudo dpkg -i /tmp/cf.deb
echo "Done. Ab: ./speed_test.py chalao, phir ./run.sh"
