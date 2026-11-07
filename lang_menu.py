"""Script-language menu: pick the language of your text and any voice will read it properly.

Auto-detect is the default. Choosing a language switches to a good voice of that language (same gender)
unless the selected voice already speaks it (or is a Multilingual voice).
"""
try:
    import engines
except Exception:  # pragma: no cover
    engines = None

LANGS = [("auto", "Auto-detect (recommended)"), ("en", "English"), ("hinglish", "Hinglish (Hindi in English letters)"),
         ("hi", "Hindi"), ("ur", "Urdu"), ("bn", "Bengali"), ("ta", "Tamil"), ("te", "Telugu"), ("kn", "Kannada"),
         ("ml", "Malayalam"), ("mr", "Marathi"), ("gu", "Gujarati"), ("es", "Spanish"), ("fr", "French"), ("de", "German"),
         ("pt", "Portuguese"), ("it", "Italian"), ("ru", "Russian"), ("uk", "Ukrainian"), ("pl", "Polish"), ("cs", "Czech"),
         ("tr", "Turkish"), ("ar", "Arabic"), ("he", "Hebrew"), ("fa", "Persian"), ("zh", "Chinese"), ("ja", "Japanese"),
         ("ko", "Korean"), ("th", "Thai"), ("vi", "Vietnamese"), ("id", "Indonesian"), ("ms", "Malay"), ("fil", "Filipino")]
LABELS = [l for _, l in LANGS]
VOICES = {  # code: (female, male)
    "en": ("en-US-JennyNeural", "en-US-GuyNeural"), "hi": ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural"),
    "ur": ("ur-PK-UzmaNeural", "ur-PK-AsadNeural"), "bn": ("bn-IN-TanishaaNeural", "bn-IN-BashkarNeural"),
    "ta": ("ta-IN-PallaviNeural", "ta-IN-ValluvarNeural"), "te": ("te-IN-ShrutiNeural", "te-IN-MohanNeural"),
    "kn": ("kn-IN-SapnaNeural", "kn-IN-GaganNeural"), "ml": ("ml-IN-SobhanaNeural", "ml-IN-MidhunNeural"),
    "mr": ("mr-IN-AarohiNeural", "mr-IN-ManoharNeural"), "gu": ("gu-IN-DhwaniNeural", "gu-IN-NiranjanNeural"),
    "es": ("es-ES-ElviraNeural", "es-ES-AlvaroNeural"), "fr": ("fr-FR-DeniseNeural", "fr-FR-HenriNeural"),
    "de": ("de-DE-KatjaNeural", "de-DE-ConradNeural"), "pt": ("pt-BR-FranciscaNeural", "pt-BR-AntonioNeural"),
    "it": ("it-IT-ElsaNeural", "it-IT-DiegoNeural"), "ru": ("ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
    "uk": ("uk-UA-PolinaNeural", "uk-UA-OstapNeural"), "pl": ("pl-PL-ZofiaNeural", "pl-PL-MarekNeural"),
    "cs": ("cs-CZ-VlastaNeural", "cs-CZ-AntoninNeural"), "tr": ("tr-TR-EmelNeural", "tr-TR-AhmetNeural"),
    "ar": ("ar-SA-ZariyahNeural", "ar-SA-HamedNeural"), "he": ("he-IL-HilaNeural", "he-IL-AvriNeural"),
    "fa": ("fa-IR-DilaraNeural", "fa-IR-FaridNeural"), "zh": ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural"),
    "ja": ("ja-JP-NanamiNeural", "ja-JP-KeitaNeural"), "ko": ("ko-KR-SunHiNeural", "ko-KR-InJoonNeural"),
    "th": ("th-TH-PremwadeeNeural", "th-TH-NiwatNeural"), "vi": ("vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"),
    "id": ("id-ID-GadisNeural", "id-ID-ArdiNeural"), "ms": ("ms-MY-YasminNeural", "ms-MY-OsmanNeural"),
    "fil": ("fil-PH-BlessicaNeural", "fil-PH-AngeloNeural"),
}


def code_of(label):
    return next((c for c, l in LANGS if l == label), "auto")


def _voice_lang(v):
    v = str(v)
    if engines and engines.is_ext(v):
        return engines.locale_of(v).split("-")[0].lower()
    return v.split("-")[0].lower()


def _name(v):
    v = str(v)
    if "-" in v:
        v = v.split("-")[-1]
    return v.replace("MultilingualNeural", "").replace("Neural", "") or v


def resolve(code, voice_id, female=True):
    """-> (voice_to_use, forced_kind or None, note).   forced_kind: 'english' | 'hinglish' | 'native'."""
    if not code or code == "auto":
        return voice_id, None, ""
    cur, multi = _voice_lang(voice_id), "Multilingual" in str(voice_id)
    g = 0 if female else 1
    label = dict(LANGS).get(code, code)
    if code == "en":
        note = "" if cur == "en" else f"English text: read in English instead of {_name(voice_id)}'s language."
        return voice_id, "english", note
    if code == "hinglish":
        if cur in ("hi", "ur") or multi:
            return voice_id, "hinglish", ""
        v = VOICES["hi"][g]
        return v, "hinglish", f"Hinglish is read by a Hindi voice, so {_name(v)} will speak it."
    kind = "hinglish" if code == "hi" else "native"
    if cur == code or multi:
        return voice_id, kind, ""
    v = VOICES.get(code, (voice_id, voice_id))[g]
    return v, kind, f"{label} will be read by {_name(v)} (your selected voice speaks another language)."
