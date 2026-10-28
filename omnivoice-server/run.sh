#!/usr/bin/env bash
# OmniVoice Gradio server (sirf localhost; public URL Cloudflare Tunnel dega)
source ~/ov/bin/activate
exec omnivoice-demo --ip 127.0.0.1 --port 8001 --no-asr
