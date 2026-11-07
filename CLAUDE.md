# TonBox AI Streamlit app (tonboxai.online/text-to-speech/)
Free TTS studio: edge-tts (30+ languages). Optional free local engine (Piper) via engines.json, disabled by default.
Script-language menu: lang_menu.py (Voice settings) forces english|hinglish|native and swaps to a same-gender voice of that language; tts_engine._SCRIPTS/_SCRIPT_FAMILY keep every language on its own voice.
Script language: tts_engine.script_language() decides per script (english | hinglish | native). English scripts get no Hindi conversion and an English voice; Hinglish/Hindi keep the Hindi voice + conversion.
English numbers: tts_engine.normalize_numbers_en reads codes/phones/IDs digit by digit; years, prices, % are left natural.
Language routing: plain-English scripts never use Hindi voices (they get en-IN) and Multilingual en-US voices use their plain twin; Latin-script languages keep their own voice (tts_engine.pick_voice). URLs are spoken as "x dot y".
Auto emotion: autotag.py reads the whole script (feelings follow the story, questions are local, tags you type win); tts_engine merges sentences on big scripts, has per-request timeouts, progress callback; enhanced copy is made in a background thread.
Emotion tags: hinglish._EMO_ALIAS + tts_engine.EMOTIONS (prosody), [sighs]/[gasps] = synthetic breath (tts_engine._SFX_FILTERS), [laughs] = spoken text; chips UI in app.py.
Each generation makes 2 files: normal + enhanced (enhancer.natural: random +15..25 Hz pitch lift + cleanup; normal is never modified). Enhance tab: no type= filter (Android greys out MP3), limit ENHANCE_MAX_MB=500. Voice Enhancer tab: enhancer.py (ffmpeg + RNNoise model in models/), UI in enhance_ui.py, 1 job at a time.
Hosted on Render (free, 512 MB RAM -> no big models in-process).
## Rules
- Secrets only via env vars (see .env.example). Never commit .env.
- Any failing engine must fall back to edge-tts; users never see raw errors.
- Keep rate limiting (rate_limiter.py) on generation; keep 5,000 char cap.
- Do not log script text or personal data.
- Wording stays global (no "Hindi/Telugu only" copy).
- Ask before adding dependencies (RAM is tight).
## Check before push
`python -m py_compile *.py` and validate engines.json (CI does both).
