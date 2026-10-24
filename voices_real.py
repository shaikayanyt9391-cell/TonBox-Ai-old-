"""
Real Edge neural voices, grouped by language, plus honest "delivery styles".

Edge only has a few REAL voices per Indian language (e.g. Hindi = Swara + Madhur).
We list every real voice, and for Indian/Urdu languages also offer delivery
styles (Deep, Bright, Storyteller, News, Energetic) of each real voice.
Styles are labelled as styles of the same voice - not as different people.
"""
import asyncio

import edge_tts
import streamlit as st

# language code -> display name (these get merged across countries, e.g. Tamil IN/LK/SG/MY)
INDIAN = {
    "hi": "Hindi", "te": "Telugu", "ta": "Tamil", "kn": "Kannada", "ml": "Malayalam",
    "ur": "Urdu", "bn": "Bengali", "mr": "Marathi", "gu": "Gujarati",
}
ORDER = list(INDIAN.values())

# (rate %, pitch Hz, label, description)
STYLES = [
    (0, 0, "", "Natural"),
    (-6, -10, "Deep", "Same voice, deeper & warmer"),
    (2, 9, "Bright", "Same voice, brighter & younger"),
    (-10, 2, "Storyteller", "Same voice, slow narration pace"),
    (3, -3, "News", "Same voice, news-anchor delivery"),
    (8, 6, "Energetic", "Same voice, energetic for Reels"),
]

# used only if the live Edge voice list cannot be fetched
STATIC = [
    ("hi-IN-SwaraNeural", "Female"), ("hi-IN-MadhurNeural", "Male"),
    ("te-IN-ShrutiNeural", "Female"), ("te-IN-MohanNeural", "Male"),
    ("ta-IN-PallaviNeural", "Female"), ("ta-IN-ValluvarNeural", "Male"),
    ("ta-LK-SaranyaNeural", "Female"), ("ta-LK-KumarNeural", "Male"),
    ("ta-SG-VenbaNeural", "Female"), ("ta-SG-AnbuNeural", "Male"),
    ("ta-MY-KaniNeural", "Female"), ("ta-MY-SuryaNeural", "Male"),
    ("kn-IN-SapnaNeural", "Female"), ("kn-IN-GaganNeural", "Male"),
    ("ml-IN-SobhanaNeural", "Female"), ("ml-IN-MidhunNeural", "Male"),
    ("ur-IN-GulNeural", "Female"), ("ur-IN-SalmanNeural", "Male"),
    ("ur-PK-UzmaNeural", "Female"), ("ur-PK-AsadNeural", "Male"),
    ("bn-IN-TanishaaNeural", "Female"), ("bn-IN-BashkarNeural", "Male"),
    ("bn-BD-NabanitaNeural", "Female"), ("bn-BD-PradeepNeural", "Male"),
    ("mr-IN-AarohiNeural", "Female"), ("mr-IN-ManoharNeural", "Male"),
    ("gu-IN-DhwaniNeural", "Female"), ("gu-IN-NiranjanNeural", "Male"),
]
COUNTRY = {"IN": "India", "LK": "Sri Lanka", "SG": "Singapore", "MY": "Malaysia", "PK": "Pakistan", "BD": "Bangladesh"}


def _fetch():
    try:
        return asyncio.run(edge_tts.list_voices())
    except Exception:
        return None


def _short_name(short):
    # "hi-IN-SwaraNeural" -> "Swara"
    return short.split("-", 2)[-1].replace("Neural", "").replace("Multilingual", " Multilingual")


def _lang_label(v):
    fn = v.get("FriendlyName", "")
    return fn.split(" - ", 1)[1].strip() if " - " in fn else v.get("Locale", "")


@st.cache_data(ttl=86400, show_spinner=False)
def build_catalog():
    raw = _fetch()
    if not raw:
        raw = [{"ShortName": s, "Gender": g, "Locale": s[:5]} for s, g in STATIC]

    groups = {}
    for v in raw:
        short, locale = v["ShortName"], v["Locale"]
        lang, country = locale.split("-")[0], locale.split("-")[-1]
        gender = v.get("Gender", "")
        base = _short_name(short)

        if lang in INDIAN:
            where = COUNTRY.get(country, country)
            group = INDIAN[lang]
            for i, (rate, pitch, label, desc) in enumerate(STYLES):
                groups.setdefault(group, []).append({
                    "id": short,
                    "name": base if not label else f"{base} · {label}",
                    "gender": gender,
                    "desc": desc,
                    "tag": f"{where}" if i else f"Real voice · {where}",
                    "rate": f"{rate:+d}%",
                    "pitch": f"{pitch:+d}Hz",
                    "real": i == 0,
                    "preset": True,
                })
        else:
            group = _lang_label(v) if v.get("FriendlyName") else locale
            groups.setdefault(group, []).append({
                "id": short, "name": base, "gender": gender, "desc": "Neural",
                "tag": "Real voice", "rate": "+0%", "pitch": "+0Hz", "real": True, "preset": True,
            })

    # Indian languages first, then English (India / US), then the rest A-Z
    def rank(k):
        if k in ORDER:
            return (0, ORDER.index(k), k)
        if k.startswith("English (India"):
            return (1, 0, k)
        if k.startswith("English (United States"):
            return (1, 1, k)
        return (2, 0, k)

    out = {}
    for k in sorted(groups, key=rank):
        lst = groups[k]
        # real voices of each person first, then their styles
        out[k] = sorted(lst, key=lambda x: (x["gender"] != "Female", x["id"], not x["real"]))
    return out


# ---------------------------------------------------------------------------
# Flat list of REAL voices (no renamed copies) for the ElevenLabs-style picker
# ---------------------------------------------------------------------------
SAMPLES = {
    "hi": "नमस्ते दोस्तों! Welcome to TonBox AI. आज हम कुछ नया बनाएँगे।",
    "te": "నమస్కారం! Welcome to TonBox AI. ఈ రోజు మనం కొత్తగా ఏదైనా చేద్దాం.",
    "ta": "வணக்கம்! Welcome to TonBox AI. இன்று புதியதாக ஏதாவது உருவாக்குவோம்.",
    "kn": "ನಮಸ್ಕಾರ! Welcome to TonBox AI. ಇಂದು ಹೊಸದನ್ನು ಮಾಡೋಣ.",
    "ml": "നമസ്കാരം! Welcome to TonBox AI. ഇന്ന് നമുക്ക് പുതിയതായി എന്തെങ്കിലും ചെയ്യാം.",
    "ur": "السلام علیکم! Welcome to TonBox AI. آج ہم کچھ نیا بناتے ہیں۔",
    "bn": "নমস্কার! Welcome to TonBox AI. আজ আমরা নতুন কিছু বানাবো।",
    "mr": "नमस्कार! Welcome to TonBox AI. आज आपण काहीतरी नवीन करूया.",
    "gu": "નમસ્તે! Welcome to TonBox AI. આજે આપણે કંઈક નવું બનાવીએ.",
    "en": "Hello! Welcome to TonBox AI. Let's create something amazing today.",
}


def sample_text(voice_id: str) -> str:
    if voice_id.startswith("ext:"):
        try:
            import engines
            return SAMPLES.get(engines.locale_of(voice_id)[:2], SAMPLES["en"])
        except Exception:
            return SAMPLES["en"]
    return SAMPLES.get(voice_id[:2], SAMPLES["en"])


@st.cache_data(ttl=86400, show_spinner=False)
def build_voices():
    """[{id,name,gender,lang,locale,desc,tag}] - every real Edge voice, all languages mixed."""
    raw = _fetch()
    if not raw:
        raw = [{"ShortName": s_, "Gender": g, "Locale": s_[:5]} for s_, g in STATIC]
    out, seen = [], set()
    for v in raw:
        short = v["ShortName"]
        if short in seen:
            continue
        seen.add(short)
        locale = v["Locale"]
        lang_code, country = locale.split("-")[0], locale.split("-")[-1]
        if lang_code in INDIAN:
            lang = INDIAN[lang_code]
        else:
            lang = _lang_label(v) if v.get("FriendlyName") else locale
        tags = v.get("VoiceTag") or {}
        pers = ", ".join(tags.get("VoicePersonalities", [])[:3])
        cats = ", ".join(tags.get("ContentCategories", [])[:2])
        desc = pers or cats or "Neural voice"
        if "Multilingual" in short:
            desc = "Multilingual · " + desc
        if short in ("en-US-AvaMultilingualNeural", "en-US-AndrewMultilingualNeural",
                     "en-US-EmmaMultilingualNeural", "en-US-BrianMultilingualNeural"):
            desc = "Recommended · " + desc
        out.append({
            "id": short, "name": _short_name(short), "gender": v.get("Gender", ""),
            "lang": lang, "locale": locale, "country": COUNTRY.get(country, country),
            "desc": desc, "tag": "Real voice", "rate": "+0%", "pitch": "+0Hz", "real": True,
        })

    # optional extra engines from engines.json (empty when not configured)
    try:
        import engines
        out.extend(engines.catalog())
    except Exception:
        pass

    # English first (most recommended), then Indian languages, then everything else
    top_english = [
        "en-US-AvaMultilingualNeural", "en-US-AndrewMultilingualNeural",
        "en-US-EmmaMultilingualNeural", "en-US-BrianMultilingualNeural",
        "en-US-AriaNeural", "en-US-GuyNeural", "en-US-JennyNeural",
        "en-IN-NeerjaNeural", "en-IN-PrabhatNeural",
    ]
    en_region = ["English (United States)", "English (India)", "English (United Kingdom)",
                 "English (Australia)", "English (Canada)"]

    def rank(x):
        if x["lang"].startswith("English"):
            if x["id"] in top_english:
                return (0, 0, top_english.index(x["id"]), "")
            reg = next((i for i, r in enumerate(en_region) if x["lang"].startswith(r)), 99)
            return (0, 1, reg, x["gender"] != "Female", x["id"])
        if x["lang"] in ORDER:
            return (1, ORDER.index(x["lang"]), x["gender"] != "Female", x["id"])
        return (2, 0, x["lang"], x["gender"] != "Female", x["id"])

    return sorted(out, key=rank)
