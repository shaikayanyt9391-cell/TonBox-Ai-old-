"""
voices_catalog.py -- Voice catalog manager for TonBox AI
Handles curated voices, live Edge-TTS dynamic catalogs, prosody composition, and language-specific samples.
"""
import asyncio
import edge_tts
import streamlit as st

def _v(vid, name, gender, desc, tag, pitch="+0Hz", rate="+0%"):
    return {"id": vid, "name": name, "gender": gender, "pitch": pitch, "rate": rate, "desc": desc, "tag": tag}

CURATED = {
    "🇮🇳 Hindi (हिन्दी) & Hinglish": [
        _v("hi-IN-MadhurNeural", "Madhur", "Male", "Deep Narrator", "Shorts / Story", "-1Hz", "+0%"),
        _v("hi-IN-SwaraNeural", "Swara", "Female", "Warm & Natural", "Conversational"),
        _v("hi-IN-MadhurNeural", "Aarav (Energetic)", "Male", "Balanced Fast-Paced", "YouTube Shorts", "+4Hz", "+10%"),
        _v("hi-IN-SwaraNeural", "Kavya (Soft)", "Female", "Calm & Gentle", "Audiobook / Meditation", "-2Hz", "-6%"),
        _v("en-IN-PrabhatNeural", "Prabhat (Hinglish)", "Male", "Indian English Conversational", "Tech / Explainer", "-2Hz", "+3%"),
        _v("en-IN-NeerjaExpressiveNeural", "Neerja (Expressive)", "Female", "Clear Indian Accent", "Professional / Podcast", "+0Hz", "+2%"),
        _v("hi-IN-MadhurNeural", "Madhur (Dramatic Storyteller)", "Male", "Slow, heavy, cinematic", "Horror / Drama", "-4Hz", "-8%"),
        _v("hi-IN-SwaraNeural", "Swara (Cheerful Host)", "Female", "Bright & smiling", "Reels / Ads", "+3Hz", "+8%"),
        _v("hi-IN-MadhurNeural", "Madhur (News Anchor)", "Male", "Firm & authoritative", "News / Facts", "-2Hz", "+4%"),
        _v("hi-IN-SwaraNeural", "Swara (Emotional)", "Female", "Slow & heartfelt", "Sad / Love Story", "-3Hz", "-12%"),
    ],
    "🇮🇳 Telugu (తెలుగు) & South Indian": [
        _v("te-IN-MohanNeural", "Mohan", "Male", "Balanced Regional Male", "Story / News", "-2Hz", "+0%"),
        _v("te-IN-ShrutiNeural", "Shruti", "Female", "Expressive Telugu Female", "Shorts / Reels"),
        _v("te-IN-MohanNeural", "Charan (Warm)", "Male", "Energetic Young Tone", "Social Media", "+2Hz", "+8%"),
        _v("te-IN-ShrutiNeural", "Deepa (Serene)", "Female", "Soft & Relaxed", "Audiobook / Story", "-3Hz", "-5%"),
        _v("ta-IN-ValluvarNeural", "Valluvar (Tamil Cross-Accent)", "Male", "Deep South Indian Narrator", "Documentary", "-4Hz", "+0%"),
        _v("ta-IN-PallaviNeural", "Pallavi (Tamil Cross-Accent)", "Female", "Melodic Female Tone", "Storytelling", "+1Hz", "+0%"),
    ],
    "🇵🇰 Urdu (اردو) Classic & Modern": [
        _v("ur-PK-SalmanNeural", "Salman", "Male", "Grounded Urdu Baritone", "Poetic / Narrative", "-3Hz", "+0%"),
        _v("ur-PK-UzmaNeural", "Uzma", "Female", "Balanced Melodic Host", "Story / Audiobooks"),
        _v("ur-IN-GulNeural", "Gul", "Female", "Indian Urdu Conversational", "Podcast / Radio", "+2Hz", "+5%"),
        _v("ur-PK-SalmanNeural", "Hamza (Paced)", "Male", "Energetic Fast Speaker", "Shorts / Social", "+3Hz", "+9%"),
        _v("ur-PK-UzmaNeural", "Mehak (Soft)", "Female", "Gentle & Emotive", "Sad / Emotional", "-2Hz", "-7%"),
        _v("ur-IN-SalmanNeural", "Zeeshan (Natural)", "Male", "Formal Clear Host", "News / Educational", "-1Hz", "+0%"),
    ],
    "🇺🇸 English (US, UK, Indian & Global)": [
        _v("en-US-AndrewMultilingualNeural", "Andrew", "Male", "Dynamic Modern Storyteller", "Viral Shorts", "+0Hz", "+4%"),
        _v("en-US-AvaMultilingualNeural", "Ava", "Female", "Expressive & Natural", "Commercial / Ads", "+0Hz", "+2%"),
        _v("en-US-BrianMultilingualNeural", "Brian", "Male", "Smooth Conversational", "Podcast / Casual", "-2Hz", "+0%"),
        _v("en-US-EmmaMultilingualNeural", "Emma", "Female", "Vibrant Youth Tone", "Social / Lifestyle", "+2Hz", "+6%"),
        _v("en-US-ChristopherNeural", "Christopher", "Male", "Deep Cinematic Baritone", "Trailers / Drama", "-5Hz", "-2%"),
        _v("en-GB-RyanNeural", "Ryan (British)", "Male", "Refined British Host", "Documentary", "-1Hz", "+0%"),
        _v("en-GB-SoniaNeural", "Sonia (British)", "Female", "Gentle British Warmth", "Audiobook", "+1Hz", "-3%"),
        _v("en-AU-WilliamMultilingualNeural", "William (Aussie)", "Male", "Friendly Australian", "Travel / Casual", "+0Hz", "+3%"),
        _v("en-IN-PrabhatNeural", "Prabhat (Indian)", "Male", "Indian English Standard", "Explainer", "-1Hz", "+2%"),
        _v("en-IN-NeerjaExpressiveNeural", "Neerja (Indian)", "Female", "Indian English Professional", "Corporate"),
    ],
    "🇯🇵 Japanese (日本語) Anime & Modern": [
        _v("ja-JP-KeitaNeural", "Keita", "Male", "Modern Youth Narrator", "Anime / Shorts", "+0Hz", "+5%"),
        _v("ja-JP-NanamiNeural", "Nanami", "Female", "Natural Cheerful Host", "Casual / Friendly", "+2Hz", "+3%"),
        _v("ja-JP-DaichiNeural", "Daichi", "Male", "Energetic Commercial Tone", "Promotion / Ads", "-2Hz", "+7%"),
        _v("ja-JP-AoiNeural", "Aoi", "Female", "Expressive Story Voice", "Storytelling", "+0Hz", "-2%"),
        _v("ja-JP-MayuNeural", "Mayu", "Female", "Calm & Relaxing", "Meditation", "-3Hz", "-6%"),
        _v("ja-JP-NaokiNeural", "Naoki", "Male", "Deep Resonant Baritone", "Documentary", "-4Hz", "-1%"),
        _v("ja-JP-NanamiNeural", "Nanami (Soft Whisper-Like)", "Female", "Slow & gentle", "ASMR-style / Relax", "-3Hz", "-10%"),
        _v("ja-JP-KeitaNeural", "Keita (Deep Narrator)", "Male", "Low & serious", "Documentary", "-5Hz", "-3%"),
    ],
    "🇮🇶 Arabic & Iraqi (العربية والعراقية)": [
        _v("ar-IQ-BasselNeural", "Bassel (Iraqi)", "Male", "Authentic Iraqi Accent", "Mesopotamian / Story", "-2Hz", "+2%"),
        _v("ar-IQ-RanaNeural", "Rana (Iraqi)", "Female", "Natural Iraqi Host", "Conversational", "+1Hz", "+0%"),
        _v("ar-SA-HamedNeural", "Hamed (Gulf/Standard)", "Male", "Balanced Formal Arabic", "Documentary", "-1Hz", "+0%"),
        _v("ar-SA-ZariyahNeural", "Zariyah (Gulf)", "Female", "Expressive Warm Female", "Audiobook", "+0Hz", "-3%"),
        _v("ar-EG-ShakirNeural", "Shakir (Egyptian)", "Male", "Resonant Warm Baritone", "Narrative / Cinema", "-3Hz", "+4%"),
        _v("ar-AE-FatimaNeural", "Fatima (Emirati)", "Female", "Modern Youth Arabic", "Social / Podcast", "+2Hz", "+3%"),
        _v("ar-EG-SalmaNeural", "Salma (Egyptian)", "Female", "Lively & Friendly", "Reels / Ads", "+2Hz", "+6%"),
    ],
    "🇪🇸 Spanish & Latin America": [
        _v("es-ES-AlvaroNeural", "Alvaro (Castilian)", "Male", "Spain Expressive Narrator", "Dynamic", "-1Hz", "+3%"),
        _v("es-ES-ElviraNeural", "Elvira (Castilian)", "Female", "Spain Natural Female", "Storytelling"),
        _v("es-MX-DaliaNeural", "Dalia (Mexican)", "Female", "Latin Conversational", "Reels / Shorts", "+2Hz", "+5%"),
        _v("es-MX-JorgeNeural", "Jorge (Mexican)", "Male", "Classic Latin Male", "Commercial", "-2Hz", "+2%"),
        _v("es-AR-TomasNeural", "Tomas (Argentine)", "Male", "Warm Argentine Tone", "Podcast", "-3Hz", "+0%"),
        _v("es-CO-GonzaloNeural", "Gonzalo (Colombian)", "Male", "Friendly Colombian", "Casual", "+0Hz", "+4%"),
        _v("es-CO-SalomeNeural", "Salome (Colombian)", "Female", "Bright & Warm", "Social / Lifestyle", "+1Hz", "+3%"),
    ],
    "🇩🇪 German & French European": [
        _v("de-DE-ConradNeural", "Conrad (German)", "Male", "Deep German Baritone", "Audiobook", "-3Hz", "+0%"),
        _v("de-DE-KatjaNeural", "Katja (German)", "Female", "Natural German Female", "Narrative"),
        _v("de-DE-KillianNeural", "Killian (German)", "Male", "Modern German Host", "Podcast", "+1Hz", "+5%"),
        _v("fr-FR-HenriNeural", "Henri (French)", "Male", "Cinematic French Baritone", "Narrative", "-2Hz", "+0%"),
        _v("fr-FR-DeniseNeural", "Denise (French)", "Female", "Elegant French Female", "Audiobook", "+0Hz", "-2%"),
        _v("fr-FR-EloiseNeural", "Eloise (French)", "Female", "Young French Host", "Social / Shorts", "+2Hz", "+4%"),
        _v("fr-CA-SylvieNeural", "Sylvie (Canadian French)", "Female", "Warm Quebec Tone", "Conversational"),
        _v("fr-CA-AntoineNeural", "Antoine (Canadian French)", "Male", "Friendly Quebec Tone", "Casual"),
    ],
    "🎭 Emotional Characters (English)": [
        _v("en-US-AvaMultilingualNeural", "Ava · Heartfelt Storyteller", "Female", "Slow, warm, emotional", "Love / Sad Story", "-1Hz", "-6%"),
        _v("en-US-AndrewMultilingualNeural", "Andrew · Epic Trailer", "Male", "Big, deep, dramatic", "Trailer / Hype", "-5Hz", "-4%"),
        _v("en-US-EmmaMultilingualNeural", "Emma · Excited Creator", "Female", "Fast, bright, energetic", "Viral Shorts", "+3Hz", "+12%"),
        _v("en-US-BrianMultilingualNeural", "Brian · Calm Podcast Host", "Male", "Relaxed & friendly", "Podcast", "-2Hz", "-3%"),
        _v("en-US-ChristopherNeural", "Christopher · Villain Whisper", "Male", "Low, slow, menacing", "Horror / Thriller", "-6Hz", "-10%"),
        _v("en-US-JennyNeural", "Jenny · Cheerful Friend", "Female", "Smiling & upbeat", "Ads / Lifestyle", "+2Hz", "+8%"),
        _v("en-US-AriaNeural", "Aria · Confident Presenter", "Female", "Clear & assured", "Explainer", "+0Hz", "+4%"),
        _v("en-US-GuyNeural", "Guy · Sports Commentator", "Male", "Fast & pumped", "Sports / Hype", "+2Hz", "+14%"),
        _v("en-US-MichelleNeural", "Michelle · Soft Narrator", "Female", "Gentle & intimate", "Meditation / ASMR", "-2Hz", "-8%"),
        _v("en-US-EricNeural", "Eric · News Anchor", "Male", "Crisp & serious", "News", "-2Hz", "+2%"),
        _v("en-US-RogerNeural", "Roger · Wise Elder", "Male", "Slow, rich, wise", "Fantasy / Wisdom", "-4Hz", "-8%"),
        _v("en-US-SteffanNeural", "Steffan · Documentary", "Male", "Calm authority", "Documentary", "-3Hz", "-2%"),
    ],
    "🌐 Multilingual Expressive (one voice, many languages)": [
        _v("en-US-AvaMultilingualNeural", "Ava Multilingual", "Female", "Most natural female, speaks many languages", "Expressive"),
        _v("en-US-AndrewMultilingualNeural", "Andrew Multilingual", "Male", "Warm male, speaks many languages", "Storytelling"),
        _v("en-US-EmmaMultilingualNeural", "Emma Multilingual", "Female", "Bright female, many languages", "Youthful"),
        _v("en-US-BrianMultilingualNeural", "Brian Multilingual", "Male", "Casual male, many languages", "Conversational"),
        _v("fr-FR-VivienneMultilingualNeural", "Vivienne Multilingual", "Female", "Elegant, expressive", "Narrative"),
        _v("fr-FR-RemyMultilingualNeural", "Remy Multilingual", "Male", "Smooth, expressive", "Narrative"),
        _v("de-DE-SeraphinaMultilingualNeural", "Seraphina Multilingual", "Female", "Clear, warm", "Audiobook"),
        _v("de-DE-FlorianMultilingualNeural", "Florian Multilingual", "Male", "Confident, warm", "Audiobook"),
        _v("it-IT-GiuseppeMultilingualNeural", "Giuseppe Multilingual", "Male", "Rich Italian-accent expressive", "Storytelling"),
        _v("ko-KR-HyunsuMultilingualNeural", "Hyunsu Multilingual", "Male", "Smooth Korean-accent expressive", "Storytelling"),
        _v("en-AU-WilliamMultilingualNeural", "William Multilingual", "Male", "Friendly Aussie, many languages", "Casual"),
    ],
    "🇮🇳 Indian Regional (Tamil, Malayalam, Kannada, Marathi, Gujarati, Bengali)": [
        _v("ta-IN-PallaviNeural", "Pallavi (Tamil)", "Female", "Melodic & warm", "Storytelling"),
        _v("ta-IN-ValluvarNeural", "Valluvar (Tamil)", "Male", "Deep narrator", "Documentary", "-3Hz", "+0%"),
        _v("ml-IN-SobhanaNeural", "Sobhana (Malayalam)", "Female", "Soft & clear", "Narration"),
        _v("ml-IN-MidhunNeural", "Midhun (Malayalam)", "Male", "Friendly & steady", "Conversational"),
        _v("kn-IN-SapnaNeural", "Sapna (Kannada)", "Female", "Bright & clear", "Reels / Shorts"),
        _v("kn-IN-GaganNeural", "Gagan (Kannada)", "Male", "Calm narrator", "Story / News"),
        _v("mr-IN-AarohiNeural", "Aarohi (Marathi)", "Female", "Natural & warm", "Storytelling"),
        _v("mr-IN-ManoharNeural", "Manohar (Marathi)", "Male", "Grounded narrator", "News / Story"),
        _v("gu-IN-DhwaniNeural", "Dhwani (Gujarati)", "Female", "Friendly host", "Conversational"),
        _v("gu-IN-NiranjanNeural", "Niranjan (Gujarati)", "Male", "Clear narrator", "Explainer"),
        _v("bn-IN-TanishaaNeural", "Tanishaa (Bengali)", "Female", "Expressive & sweet", "Story / Reels"),
        _v("bn-IN-BashkarNeural", "Bashkar (Bengali)", "Male", "Warm narrator", "Documentary", "-2Hz", "+0%"),
        _v("bn-BD-NabanitaNeural", "Nabanita (Bangladesh Bengali)", "Female", "Natural host", "Podcast"),
        _v("bn-BD-PradeepNeural", "Pradeep (Bangladesh Bengali)", "Male", "Steady narrator", "News"),
    ],
    "🇨🇳 Chinese & 🇰🇷 Korean": [
        _v("zh-CN-XiaoxiaoNeural", "Xiaoxiao (Mandarin)", "Female", "Warm & very expressive", "Story / Emotion"),
        _v("zh-CN-XiaoyiNeural", "Xiaoyi (Mandarin)", "Female", "Lively & cheerful", "Shorts / Ads", "+2Hz", "+5%"),
        _v("zh-CN-YunxiNeural", "Yunxi (Mandarin)", "Male", "Young & lively", "Social / Story"),
        _v("zh-CN-YunjianNeural", "Yunjian (Mandarin)", "Male", "Passionate & strong", "Sports / Trailer", "-2Hz", "+6%"),
        _v("zh-CN-YunyangNeural", "Yunyang (Mandarin)", "Male", "Professional newsreader", "News"),
        _v("zh-TW-HsiaoChenNeural", "HsiaoChen (Taiwan)", "Female", "Friendly Taiwanese", "Conversational"),
        _v("zh-TW-YunJheNeural", "YunJhe (Taiwan)", "Male", "Calm Taiwanese", "Narration"),
        _v("zh-HK-HiuGaaiNeural", "HiuGaai (Cantonese)", "Female", "Natural Cantonese", "Conversational"),
        _v("ko-KR-SunHiNeural", "SunHi (Korean)", "Female", "Clear & friendly", "Explainer / Reels"),
        _v("ko-KR-InJoonNeural", "InJoon (Korean)", "Male", "Warm & steady", "Narration"),
    ],
    "🇧🇷 Portuguese & 🇮🇹 Italian": [
        _v("pt-BR-FranciscaNeural", "Francisca (Brazil)", "Female", "Warm & natural", "Conversational"),
        _v("pt-BR-AntonioNeural", "Antonio (Brazil)", "Male", "Friendly narrator", "Podcast / Ads", "-1Hz", "+3%"),
        _v("pt-PT-RaquelNeural", "Raquel (Portugal)", "Female", "Soft European Portuguese", "Audiobook"),
        _v("pt-PT-DuarteNeural", "Duarte (Portugal)", "Male", "Steady European Portuguese", "News"),
        _v("it-IT-ElsaNeural", "Elsa (Italian)", "Female", "Elegant & clear", "Storytelling"),
        _v("it-IT-IsabellaNeural", "Isabella (Italian)", "Female", "Warm & expressive", "Reels / Ads", "+1Hz", "+3%"),
        _v("it-IT-DiegoNeural", "Diego (Italian)", "Male", "Rich male narrator", "Documentary", "-2Hz", "+0%"),
    ],
    "🇷🇺 Russian & Slavic": [
        _v("ru-RU-SvetlanaNeural", "Svetlana (Russian)", "Female", "Clear & warm", "Narration"),
        _v("ru-RU-DmitryNeural", "Dmitry (Russian)", "Male", "Deep & steady", "Documentary", "-2Hz", "+0%"),
        _v("uk-UA-PolinaNeural", "Polina (Ukrainian)", "Female", "Natural & bright", "Conversational"),
        _v("uk-UA-OstapNeural", "Ostap (Ukrainian)", "Male", "Calm narrator", "Story"),
        _v("pl-PL-ZofiaNeural", "Zofia (Polish)", "Female", "Soft & clear", "Audiobook"),
        _v("pl-PL-MarekNeural", "Marek (Polish)", "Male", "Friendly narrator", "Explainer"),
        _v("cs-CZ-VlastaNeural", "Vlasta (Czech)", "Female", "Natural host", "Conversational"),
        _v("cs-CZ-AntoninNeural", "Antonin (Czech)", "Male", "Steady narrator", "News"),
    ],
    "🌏 Southeast Asia (Indonesian, Vietnamese, Thai, Malay, Filipino)": [
        _v("id-ID-GadisNeural", "Gadis (Indonesian)", "Female", "Friendly & clear", "Reels / Shorts"),
        _v("id-ID-ArdiNeural", "Ardi (Indonesian)", "Male", "Warm narrator", "Narration"),
        _v("vi-VN-HoaiMyNeural", "HoaiMy (Vietnamese)", "Female", "Soft & natural", "Storytelling"),
        _v("vi-VN-NamMinhNeural", "NamMinh (Vietnamese)", "Male", "Clear narrator", "Explainer"),
        _v("th-TH-PremwadeeNeural", "Premwadee (Thai)", "Female", "Bright & friendly", "Social"),
        _v("th-TH-NiwatNeural", "Niwat (Thai)", "Male", "Calm narrator", "Narration"),
        _v("ms-MY-YasminNeural", "Yasmin (Malay)", "Female", "Warm host", "Conversational"),
        _v("ms-MY-OsmanNeural", "Osman (Malay)", "Male", "Steady narrator", "News"),
        _v("fil-PH-BlessicaNeural", "Blessica (Filipino)", "Female", "Friendly & upbeat", "Social / Ads"),
        _v("fil-PH-AngeloNeural", "Angelo (Filipino)", "Male", "Warm narrator", "Narration"),
    ],
    "🇹🇷 Turkish, Persian & Hebrew": [
        _v("tr-TR-EmelNeural", "Emel (Turkish)", "Female", "Natural & warm", "Conversational"),
        _v("tr-TR-AhmetNeural", "Ahmet (Turkish)", "Male", "Deep narrator", "Documentary", "-2Hz", "+0%"),
        _v("fa-IR-DilaraNeural", "Dilara (Persian)", "Female", "Soft & clear", "Storytelling"),
        _v("fa-IR-FaridNeural", "Farid (Persian)", "Male", "Steady narrator", "News"),
        _v("he-IL-HilaNeural", "Hila (Hebrew)", "Female", "Friendly host", "Conversational"),
        _v("he-IL-AvriNeural", "Avri (Hebrew)", "Male", "Clear narrator", "Explainer"),
    ],
    "🌍 English Accents (Canada, Ireland, S. Africa, NZ, UK, Australia)": [
        _v("en-CA-ClaraNeural", "Clara (Canadian)", "Female", "Friendly & clear", "Conversational"),
        _v("en-CA-LiamNeural", "Liam (Canadian)", "Male", "Relaxed & warm", "Podcast"),
        _v("en-IE-EmilyNeural", "Emily (Irish)", "Female", "Lilting Irish warmth", "Storytelling"),
        _v("en-IE-ConnorNeural", "Connor (Irish)", "Male", "Friendly Irish", "Casual"),
        _v("en-ZA-LeahNeural", "Leah (South African)", "Female", "Bright & clear", "Explainer"),
        _v("en-ZA-LukeNeural", "Luke (South African)", "Male", "Steady narrator", "Documentary"),
        _v("en-NZ-MollyNeural", "Molly (New Zealand)", "Female", "Soft & friendly", "Conversational"),
        _v("en-NZ-MitchellNeural", "Mitchell (New Zealand)", "Male", "Relaxed narrator", "Casual"),
        _v("en-GB-LibbyNeural", "Libby (British)", "Female", "Clear & youthful", "Social / Ads"),
        _v("en-GB-ThomasNeural", "Thomas (British)", "Male", "Calm British narrator", "Audiobook"),
        _v("en-AU-NatashaNeural", "Natasha (Australian)", "Female", "Friendly & positive", "Travel / Casual"),
    ],
}

@st.cache_data(show_spinner=False, ttl=86400)
def _live_voices():
    return asyncio.run(edge_tts.list_voices())

def _flag(locale: str) -> str:
    parts = locale.split("-")
    if len(parts) > 1 and len(parts[1]) == 2 and parts[1].isalpha():
        return "".join(chr(0x1F1E6 + ord(c) - 65) for c in parts[1].upper())
    return "🌐"

def build_voice_catalog():
    try:
        live = _live_voices()
    except Exception:
        live = []
    live_ids = {v["ShortName"] for v in live}

    catalog = {}
    for cat, items in CURATED.items():
        kept = [v for v in items if (not live_ids) or v["id"] in live_ids]
        if kept:
            catalog[cat] = kept

    groups = {}
    for v in live:
        groups.setdefault(v["Locale"], []).append(v)

    def _label(locale):
        return groups[locale][0].get("FriendlyName", "").split(" - ")[-1] or locale

    for locale in sorted(groups, key=_label):
        entries = []
        for v in sorted(groups[locale], key=lambda x: (not any(k in x["ShortName"] for k in ("Multilingual", "Expressive")), x["ShortName"])):
            nm = v["ShortName"].split("-", 2)[-1].replace("Neural", "")
            pers = ", ".join(v.get("VoiceTag", {}).get("VoicePersonalities", []))
            special = ("Multilingual" in nm) or ("Expressive" in nm)
            entries.append({
                "id": v["ShortName"], "name": nm, "gender": v.get("Gender", "Female"),
                "pitch": "+0Hz", "rate": "+0%",
                "desc": "Expressive neural voice" if special else "Natural neural voice",
                "tag": pers or _label(locale),
            })
        key = f"🌍 {_flag(locale)} {_label(locale)} — all voices"
        if key in catalog:
            key = f"{key} [{locale}]"
        catalog[key] = entries
    return catalog

EMOTION_STYLES = {
    "😐 Neutral (Natural)": (0, 0, 0),
    "🧠 Auto Emotion (from your text)": (0, 0, 0),
    "😊 Warm & Friendly": (2, 2, 0),
    "🤩 Excited / Energetic": (12, 4, 10),
    "😌 Calm & Soothing": (-10, -3, -5),
    "😢 Sad / Emotional": (-14, -5, -10),
    "🎙️ Serious News Anchor": (0, -3, 5),
    "🎭 Dramatic Storyteller": (-6, -4, 8),
    "🤫 Soft / Intimate": (-8, -2, -25),
    "😠 Intense / Angry": (8, -2, 15),
}

def compose_prosody(voice, speed_pct=0, pitch_pct=0, emotion="😐 Neutral (Natural)"):
    d_rate, d_pitch, d_vol = EMOTION_STYLES.get(emotion, (0, 0, 0))
    base_rate = int(str(voice.get("rate", "+0%")).replace("%", ""))
    base_pitch = int(str(voice.get("pitch", "+0Hz")).replace("Hz", ""))
    rate = max(-60, min(60, base_rate + int(speed_pct) + d_rate))
    pitch = max(-50, min(50, base_pitch + int(pitch_pct) + d_pitch))
    vol = max(-60, min(40, d_vol))
    return f"{rate:+d}%", f"{pitch:+d}Hz", f"{vol:+d}%"

SAMPLES = {
    "en": "Hello! This is a natural human demonstration of my voice profile.",
    "hi": "नमस्ते! यह मेरी आवाज़ का एक बहुत ही सहज और प्राकृतिक नमूना है।",
    "te": "నమస్కారం! ఇది నా గొంతు యొక్క సహజమైన ఆడియో నమూనా.",
    "ur": "ہیلو! یہ میری آواز کا ایک نہایت خوبصورت اور قدرتی نمونہ ہے۔",
    "ja": "こんにちは！これは私の音声サンプルの自然なデモです。",
    "ar": "مرحبا بكم! هذا نموذج صوتي طبيعي وعالي الدقة.",
    "es": "¡Hola! Esta es una muestra natural de mi voz.",
    "de": "Hallo! Das ist eine Hörprobe meiner Stimme.",
    "fr": "Bonjour ! Ceci est un aperçu naturel de ma voix.",
    "ko": "안녕하세요! 이것은 제 목소리의 자연스러운 샘플입니다.",
    "zh": "你好！这是我声音的自然示范。",
    "ru": "Привет! Это естественный образец моего голоса.",
    "pt": "Olá! Esta é uma amostra natural da minha voz.",
    "it": "Ciao! Questo è un esempio naturale della mia voce.",
    "tr": "Merhaba! Bu benim sesimin doğal bir örneğidir.",
    "id": "Halo! Ini adalah contoh alami dari suara saya.",
    "vi": "Xin chào! Đây là mẫu giọng nói tự nhiên của tôi.",
    "th": "สวัสดี! นี่คือตัวอย่างเสียงที่เป็นธรรมชาติของฉัน",
    "bn": "হ্যালো! এটি আমার কণ্ঠের একটি স্বাভাবিক নমুনা।",
    "ta": "வணக்கம்! ఇది என் குரலின் இயல்பான மாதிரி.",
    "ml": "ഹലോ! ഇത് എന്റെ ശബ്ദത്തിന്റെ സ്വാഭാവിക സാമ്പിളാണ്.",
    "kn": "ನಮಸ್ಕಾರ! ಇದು ನನ್ನ ಧ್ವನಿಯ ಸಹಜ ಮಾದರಿ.",
    "mr": "नमस्कार! हा माझ्या आवाजाचा नैसर्गिक नमुना आहे.",
    "gu": "નમસ્તે! આ મારા અવાજનો કુદરતી નમૂનો છે.",
    "nl": "Hallo! Dit is een natuurlijk voorbeeld van mijn stem.",
    "pl": "Cześć! To jest naturalna próbka mojego głosu.",
    "sv": "Hej! Det här är ett naturligt prov på min röst.",
}

def sample_for(voice_id: str) -> str:
    return SAMPLES.get(voice_id.split("-")[0], SAMPLES["en"])

# Assign global catalog
VOICE_CATALOG = build_voice_catalog()
