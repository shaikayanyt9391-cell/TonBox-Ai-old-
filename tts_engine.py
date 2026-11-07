"""
Natural-pace TTS on top of edge-tts.

Why this exists: edge-tts only exposes rate / pitch / volume (no SSML emotion
styles), so "emotion" has to be built by synthesising sentence-by-sentence,
varying prosody per sentence, and inserting real silences between them.
"""
import asyncio
import os
import re
import shutil
import subprocess
import tempfile

import edge_tts

try:
    import engines  # optional extra engines (engines.json); no config = no effect
except Exception:  # never let an optional module break the site
    engines = None
try:
    import azure_tts
except Exception:  # file missing or broken -> free voices only
    azure_tts = None
try:
    import lang_menu  # script-language menu
except Exception:  # pragma: no cover
    lang_menu = None
try:
    import autotag  # script analyser: automatic emotions / pauses
except Exception:  # pragma: no cover
    autotag = None
try:
    import hinglish as hinglish_mod  # Hinglish text front-end, emotion tags, auto emotion
except Exception:  # never let an optional module break the site
    hinglish_mod = None

# Engine default is fast for Hindi/Telugu. Slow everything down a bit.
BASE_RATE = -12  # percent

# keyword in the emotion label -> (rate %, pitch Hz, volume %, pause multiplier)
EMOTIONS = {
    "neutral": (0, 0, 0, 1.0),
    "natural": (0, 0, 0, 1.0),
    "happy":   (2, 6, 4, 0.9),
    "cheer":   (2, 6, 4, 0.9),
    "excit":   (6, 8, 8, 0.8),
    "energ":   (6, 6, 8, 0.8),
    "sad":     (-12, -8, -8, 1.5),
    "sorrow":  (-12, -8, -8, 1.5),
    "angry":   (4, 3, 10, 0.8),
    "calm":    (-8, -3, -4, 1.3),
    "soft":    (-8, -3, -8, 1.3),
    "story":   (-6, 2, 0, 1.3),
    "narrat":  (-6, 2, 0, 1.3),
    "serious": (-6, -4, 2, 1.1),
    "news":    (2, 0, 4, 0.9),
    "warm":    (1, 3, 2, 0.95),
    "friend":  (1, 3, 2, 0.95),
    # ElevenLabs-style expressive tags (rate %, pitch Hz, volume %, pause multiplier)
    "thought": (-10, -2, -4, 1.5),
    "curious": (0, 5, 0, 1.0),
    "confid":  (-2, -2, 6, 1.0),
    "nervous": (7, 4, -6, 0.8),
    "sarcas":  (-8, -3, 0, 1.2),
    "tired":   (-16, -6, -10, 1.6),
    "sleep":   (-18, -8, -14, 1.7),
    "surpris": (6, 10, 8, 0.9),
    "shout":   (8, 6, 22, 0.8),
    "whisper": (-10, -3, -26, 1.4),
    "gentle":  (-8, -2, -8, 1.3),
    "playful": (4, 6, 4, 0.9),
    "myster":  (-12, -5, -6, 1.5),
    "urgent":  (12, 5, 12, 0.7),
    "disappoint": (-10, -6, -6, 1.4),
    "annoy":   (6, -2, 10, 0.9),
    "relieve": (-4, 2, -2, 1.2),
    "hopeful": (0, 4, 2, 1.1),
    "proud":   (-2, 3, 8, 1.1),
    "cry":     (-14, -4, -10, 1.6),
    "laugh":   (6, 8, 8, 0.8),
}


def _emotion_params(label: str):
    label = (label or "").lower()
    for key, vals in EMOTIONS.items():
        if key in label:
            return vals
    return EMOTIONS["neutral"]


def parse_int(s, default=0):
    m = re.search(r"-?\d+", str(s or ""))
    return int(m.group()) if m else default


def _fmt(v, unit):
    v = int(round(v))
    return f"{'+' if v >= 0 else '-'}{abs(v)}{unit}"


def clean_text(text: str) -> str:
    """Remove junk symbols but KEEP line breaks and sentence punctuation."""
    t = re.sub(r"[<>{}\[\]\\/]", " ", text or "")
    t = re.sub(r"[@#$%^*+=~|]", " ", t)
    t = re.sub(r"[\"“”`‘’]", "", t)
    t = re.sub(r"[ \t]*-[ \t]*", ", ", t)
    t = re.sub(r"\.{3,}|…", "...", t)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n\s*\n+", "\n\n", t)
    return t.strip()


def split_units(text: str):
    """Yield (sentence, is_paragraph_end)."""
    units = []
    paragraphs = [p.strip() for p in re.split(r"\n+", text) if p.strip()]
    for p in paragraphs:
        parts = re.split(r"(?<=[.!?।॥])\s+", p)
        parts = [s.strip() for s in parts if s.strip()]
        for i, s in enumerate(parts):
            # break very long sentences at commas so intonation stays natural
            while len(s) > 220:
                cut = s.rfind(",", 0, 220)
                if cut < 60:
                    cut = s.rfind(" ", 0, 220)
                units.append((s[:cut + 1].strip(), False))
                s = s[cut + 1:].strip()
            units.append((s, i == len(parts) - 1))
    return units


def _sentence_prosody(sentence, idx, rate, pitch, volume, emo):
    e_rate, e_pitch, e_vol, _ = emo
    r = BASE_RATE + rate + e_rate
    p = pitch + e_pitch
    v = volume + e_vol
    s = sentence.rstrip()
    if s.endswith("?"):
        p += 4
        r -= 2
    elif s.endswith("!"):
        p += 3
        v += 3
        r += 3
    elif s.endswith("..."):
        r -= 6
        p -= 2
    # tiny deterministic variation so it doesn't sound robotic
    p += (-2, 0, 2, 0)[idx % 4]
    r += (0, 2, -1, 1)[idx % 4]
    r = max(-50, min(50, r))
    p = max(-40, min(40, p))
    v = max(-30, min(30, v))
    return _fmt(r, "%"), _fmt(p, "Hz"), _fmt(v, "%")


def _pause_ms(sentence, para_end, mult):
    s = sentence.rstrip()
    if para_end:
        base = 700
    elif s.endswith("?"):
        base = 380
    elif s.endswith("..."):
        base = 550
    elif s.endswith("!"):
        base = 320
    elif s.endswith((".", "।", "॥")):
        base = 280
    else:
        base = 140  # comma-split chunk
    return int(base * mult)


async def _synth_azure(text, meta, rate, pitch, vol, emotion, path, sem):
    async with sem:
        await asyncio.to_thread(azure_tts.synth_to_file, text, meta, path, rate, pitch, vol, emotion)


CONCURRENCY = int(os.environ.get("TTS_CONCURRENCY", "8"))        # parallel Edge requests
REQUEST_TIMEOUT = float(os.environ.get("TTS_REQUEST_TIMEOUT", "25"))   # seconds per request
TOTAL_TIMEOUT = float(os.environ.get("TTS_TOTAL_TIMEOUT", "240"))      # whole script
MERGE_MIN_UNITS = 16        # scripts with more sentences than this get neighbouring sentences merged ...
MERGE_MAX_CHARS = 420       # ... into chunks of at most this many characters (far fewer requests)


def _merge_units(units):
    """Big scripts: join neighbouring sentences that share a feeling into one request (3-5x fewer calls)."""
    if len(units) <= MERGE_MIN_UNITS:
        return units
    mark = hinglish_mod.SFX_MARK if hinglish_mod else "\ue000"
    out = []
    for u in units:
        p = out[-1] if out else None
        if (p and not u[0].startswith(mark) and not p[0].startswith(mark) and p[4] == u[4] and not p[1] and not p[3]
                and len(p[0]) + 1 + len(u[0]) <= MERGE_MAX_CHARS):
            out[-1] = (p[0] + " " + u[0], u[1], u[2], u[3], u[4])
        else:
            out.append(u)
    return out


async def _synth_one(text, voice, rate_s, pitch_s, vol_s, path, sem, fallback=None):
    async with sem:
        last = None
        for v in ([voice] + ([fallback] if fallback and fallback != voice else [])):
            if v != voice:
                print(f"[tts] {voice} failed, using fallback {v}. Error: {last}", flush=True)
            for attempt in range(2):
                try:
                    comm = edge_tts.Communicate(text, v, rate=rate_s, pitch=pitch_s, volume=vol_s)
                    # a stuck websocket used to hang the whole generation forever -> hard timeout per request
                    await asyncio.wait_for(comm.save(path), timeout=REQUEST_TIMEOUT)
                    if os.path.exists(path) and os.path.getsize(path) > 0:
                        return
                except Exception as ex:  # retry transient websocket errors / timeouts
                    last = ex
                    await asyncio.sleep(0.25 * (attempt + 1))
        raise RuntimeError("The voice server did not respond in time. Please try again in a moment.")


async def _synth_ext(sent, voice, gender, rs, ps, vs, path, sem, mixed):
    """External engine for one sentence; Edge fallback on mismatch script or any failure."""
    g = 0 if str(gender).lower().startswith("f") else 1
    loc = engines.locale_of(voice)
    edge_voice = _DEFAULTS.get(loc, _DEFAULTS["hi-IN"])[g]
    edge_voice = pick_voice(sent, edge_voice, gender, mixed)  # keeps English/Hinglish/other scripts correct
    if not (engines.accepts(voice, _dominant_script(sent)) and engines.available(voice)):
        return await _synth_one(sent, edge_voice, rs, ps, vs, path, sem)
    try:
        async with sem:
            await asyncio.to_thread(engines.synth, sent, voice, path, parse_int(rs))
        return
    except Exception as ex:
        print(f"[tts] external voice {voice} failed, using Edge {edge_voice}: {ex}", flush=True)
    return await _synth_one(sent, edge_voice, rs, ps, vs, path, sem)


# ---- mixed-language routing (native script + English + Hinglish) ----
_SCRIPTS = [
    ("hi-IN", 0x0900, 0x097F), ("bn-IN", 0x0980, 0x09FF), ("gu-IN", 0x0A80, 0x0AFF),
    ("ta-IN", 0x0B80, 0x0BFF), ("te-IN", 0x0C00, 0x0C7F), ("kn-IN", 0x0C80, 0x0CFF),
    ("ml-IN", 0x0D00, 0x0D7F), ("ur-PK", 0x0600, 0x06FF),
    ("ja-JP", 0x3040, 0x30FF), ("zh-CN", 0x4E00, 0x9FFF), ("ko-KR", 0xAC00, 0xD7AF), ("th-TH", 0x0E00, 0x0E7F),
    ("he-IL", 0x0590, 0x05FF), ("ru-RU", 0x0400, 0x04FF), ("el-GR", 0x0370, 0x03FF), ("hy-AM", 0x0530, 0x058F),
    ("ka-GE", 0x10A0, 0x10FF),
]
# which voice languages can read a script as their own (so their text is never sent to another voice)
_SCRIPT_FAMILY = {"ur-PK": {"ur", "ar", "fa", "ps", "sd"}, "hi-IN": {"hi", "mr", "ne"}, "zh-CN": {"zh", "ja"}, "ja-JP": {"ja"},
                  "ko-KR": {"ko"}, "th-TH": {"th"}, "he-IL": {"he"}, "ru-RU": {"ru", "uk", "bg", "sr", "be", "mk"},
                  "el-GR": {"el"}, "hy-AM": {"hy"}, "ka-GE": {"ka"}}
# (female, male)
_DEFAULTS = {
    "hi-IN": ("hi-IN-SwaraNeural", "hi-IN-MadhurNeural"),
    "ar-SA": ("ar-SA-ZariyahNeural", "ar-SA-HamedNeural"),
    "ja-JP": ("ja-JP-NanamiNeural", "ja-JP-KeitaNeural"), "zh-CN": ("zh-CN-XiaoxiaoNeural", "zh-CN-YunxiNeural"),
    "ko-KR": ("ko-KR-SunHiNeural", "ko-KR-InJoonNeural"), "th-TH": ("th-TH-PremwadeeNeural", "th-TH-NiwatNeural"),
    "he-IL": ("he-IL-HilaNeural", "he-IL-AvriNeural"), "ru-RU": ("ru-RU-SvetlanaNeural", "ru-RU-DmitryNeural"),
    "el-GR": ("el-GR-AthinaNeural", "el-GR-NestorasNeural"), "hy-AM": ("hy-AM-AnahitNeural", "hy-AM-HaykNeural"),
    "ka-GE": ("ka-GE-EkaNeural", "ka-GE-GiorgiNeural"),
    "te-IN": ("te-IN-ShrutiNeural", "te-IN-MohanNeural"),
    "ta-IN": ("ta-IN-PallaviNeural", "ta-IN-ValluvarNeural"),
    "kn-IN": ("kn-IN-SapnaNeural", "kn-IN-GaganNeural"),
    "ml-IN": ("ml-IN-SobhanaNeural", "ml-IN-MidhunNeural"),
    "bn-IN": ("bn-IN-TanishaaNeural", "bn-IN-BashkarNeural"),
    "gu-IN": ("gu-IN-DhwaniNeural", "gu-IN-NiranjanNeural"),
    "ur-PK": ("ur-PK-UzmaNeural", "ur-PK-AsadNeural"),
    "en-IN": ("en-IN-NeerjaNeural", "en-IN-PrabhatNeural"),
}


# Scripts a Multilingual voice may read itself. Add "te-IN" etc. only after
# listening to a sample and confirming it sounds right.
MULTILINGUAL_NATIVE = {"hi-IN", "te-IN", "ta-IN", "kn-IN", "ml-IN", "bn-IN", "gu-IN", "ur-PK"}


def _dominant_script(text):
    counts = {}
    latin = 0
    for ch in text:
        o = ord(ch)
        if (65 <= o <= 90) or (97 <= o <= 122):
            latin += 1
            continue
        for loc, lo, hi in _SCRIPTS:
            if lo <= o <= hi:
                counts[loc] = counts.get(loc, 0) + 1
                break
    native = max(counts.items(), key=lambda kv: kv[1]) if counts else (None, 0)
    return native[0] if native[1] >= latin else None


# languages whose own script is Latin: Roman text is *their* text, so it must stay on the chosen voice
_LATIN_LANGS = {"es", "fr", "de", "it", "pt", "nl", "pl", "tr", "id", "ms", "vi", "sv", "da", "nb", "fi", "cs", "ro", "hu",
                "ca", "hr", "sk", "sl", "lt", "lv", "et", "af", "sw", "fil", "ga", "cy", "mt", "sq", "uz", "az"}
_AMBIG_HINGLISH = {"do", "hi", "is", "me", "oh", "the", "to", "us", "ya", "main", "in", "so", "ok", "ye", "ho", "na", "aa", "he", "be", "so"}


_DW = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
_CODE_CTX = r"(?:code|otp|pin|passcode|password|number|no\.|id|ref|reference|ticket|order|account|tracking|serial|plate)"


def _spell_digits(s):
    return " ".join(_DW[int(c)] for c in s if c.isdigit())


_CUR = {"$": ("dollar", "dollars", "cent", "cents"), "£": ("pound", "pounds", "penny", "pence"),
        "€": ("euro", "euros", "cent", "cents"), "₹": ("rupee", "rupees", "paisa", "paise")}


def say_symbols_en(text):
    """$9.99 -> "9 dollars and 99 cents", 17% -> "17 percent". The text cleaner strips these symbols, which used to
    make the voice read "9.99" and "17" with no unit."""
    def money(m):
        one, many, c1, cm = _CUR[m.group(1)]
        whole = m.group(2).replace(",", "")
        out = f"{whole} {one if whole == '1' else many}"
        if m.group(3) and int(m.group(3)):
            out += f" and {int(m.group(3))} {c1 if int(m.group(3)) == 1 else cm}"
        return out
    text = re.sub(r"([$£€₹])\s?(\d[\d,]*)(?:\.(\d{2}))?(?!\d)", money, text)
    return re.sub(r"(\d)\s?%", r"\1 percent", text)


def normalize_numbers_en(text):
    """English: say codes, phone numbers and IDs digit by digit ("223 769" -> "two two three, seven six nine").
    Years, prices, percentages, times and ordinary quantities are left for the voice to read naturally."""
    # spaced / dashed digit groups: 223 769 | 800 555 0199 | 98765 43210
    text = re.sub(r"(?<![\d.,$])\b\d{3,5}(?:[ \-]\d{3,5}){1,3}\b(?![.,]?\d)",
                  lambda m: ", ".join(_spell_digits(g) for g in re.split(r"[ \-]+", m.group(0))), text)
    # an ID/code/number right after a word like "code", "order number", "OTP"
    text = re.sub(rf"(\b{_CODE_CTX}\b[^.\d]{{0,14}}?)(\d{{4,}})\b(?![.,]\d)",
                  lambda m: m.group(1) + _spell_digits(m.group(2)), text, flags=re.I)
    # long plain numbers (7+ digits, no commas) are account/phone style
    return re.sub(r"(?<![\d,.])\d{7,}(?![\d,])", lambda m: _spell_digits(m.group(0)), text)


def is_hinglish_sentence(s):
    """True when a Roman-letter sentence contains romanised Hindi (kya, hai, bahut ...). Plain English -> False."""
    if not hinglish_mod:
        return False
    toks = re.findall(r"[a-z']+", (s or "").lower())
    hits = [w for w in toks if w in hinglish_mod._LEX and w not in _AMBIG_HINGLISH]
    return len(hits) >= 2 or (len(hits) == 1 and len(hits) / max(len(toks), 1) >= 0.2)


_INDIC_LANGS = {"hi", "ur", "te", "ta", "kn", "ml", "bn", "gu", "mr", "pa", "ne", "si"}


def script_language(text):
    """What is this script written in?  'english' | 'hinglish' | 'native' (Devanagari, Tamil, Arabic ...).
    English wins when most sentences are plain English (or it starts in English and mostly stays there), so numbers,
    money and names are never turned into Hindi words inside an English script."""
    plain = re.sub(r"\[[^\]]*\]", " ", text or "")
    sents = [x for x in re.split(r"(?<=[.!?\u0964\u0965])\s+|\n+", plain) if re.search(r"[^\W\d_]", x)]
    if not sents:
        return "english"
    en = hi = na = 0
    first_en = False
    for k, x in enumerate(sents):
        if _dominant_script(x) is not None:
            na += 1
        elif is_hinglish_sentence(x):
            hi += 1
        else:
            en += 1
            first_en = first_en or k == 0
    tot = en + hi + na
    if na == 0 and hi == 0:
        return "english"
    if na == 0 and (en / tot >= 0.75 or (first_en and en / tot >= 0.6)):
        return "english"
    return "native" if na >= hi else "hinglish"


def is_english_script(sentences):
    """The whole script is plain English: no native-script sentences and no romanised Hindi."""
    sents = [s for s in sentences if re.search(r"[A-Za-z]", s)]
    return bool(sents) and all(_dominant_script(s) is None and not is_hinglish_sentence(s) for s in sentences if re.search(r"\w", s))


def pick_voice(sentence, voice_id, gender, mode="smart", english_script=False):
    """Choose the best voice for one sentence so every voice can read English too."""
    if mode != "smart" or str(voice_id).startswith("ext:"):
        return voice_id
    sel_lang = voice_id[:2]
    g = 0 if str(gender).lower().startswith("f") else 1
    script = _dominant_script(sentence)
    # Multilingual voices (Ava, Andrew, Emma, Brian...) can read native script in
    # their own voice. Only for scripts listed in MULTILINGUAL_NATIVE; others
    # still switch to the native voice. Roman text (Hinglish) is unchanged.
    if "Multilingual" in voice_id and script in MULTILINGUAL_NATIVE:
        return voice_id
    if script is None:  # Roman letters: English, Hinglish, or a Latin-script language
        if english_script:
            if sel_lang == "en":
                if str(voice_id).startswith("en-US-") and str(voice_id).endswith("MultilingualNeural"):
                    return str(voice_id).replace("MultilingualNeural", "Neural")   # plain English twin: no language guessing
                return voice_id
            if sel_lang in _INDIC_LANGS:   # e.g. a Hindi voice would read plain English with a Hindi accent ("Hinglish")
                return _DEFAULTS["en-IN"][g]
            return ("en-US-JennyNeural", "en-US-GuyNeural")[g]
        if sel_lang in ("en", "hi", "ur") or sel_lang in _LATIN_LANGS:
            return voice_id  # Hindi/Urdu voices read Hinglish & English with an Indian accent
        return _DEFAULTS["en-IN"][g]
    if script[:2] == sel_lang or sel_lang in _SCRIPT_FAMILY.get(script, ()):
        return voice_id
    if script == "ur-PK" and not re.search("[\u0679\u0688\u0691\u06BA\u06D2\u06BE]", sentence):
        return _DEFAULTS["ar-SA"][g]   # Arabic-script text with no Urdu-only letters is Arabic, not Urdu
    return _DEFAULTS[script][g]


def _is_hindi_voice(voice):
    """Hinglish conversion only for voices that can read Devanagari (Hindi voices, Multilingual voices, Hindi ext voices)."""
    v = str(voice)
    if engines and engines.is_ext(v):
        return engines.locale_of(v).startswith("hi")
    return v.startswith("hi-") or "Multilingual" in v


def _ffmpeg_ok():
    return shutil.which("ffmpeg") is not None


def _make_silence(ms, path):
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "anullsrc=r=24000:cl=mono", "-t", f"{ms / 1000:.3f}",
         "-c:a", "libmp3lame", "-b:a", "48k", path],
        check=True,
    )


_SFX_FILTERS = {  # (ffmpeg filter chain on pink noise, duration s) -- soft breaths, deliberately quiet
    "sigh": ("anoisesrc=color=pink:amplitude=0.7:d=1.0:r=24000,highpass=f=250,lowpass=f=2600,"
             "afade=t=in:st=0:d=0.30,afade=t=out:st=0.35:d=0.65,volume=0.95", 1.0),
    "gasp": ("anoisesrc=color=pink:amplitude=0.7:d=0.45:r=24000,highpass=f=500,lowpass=f=4200,"
             "afade=t=in:st=0:d=0.22,afade=t=out:st=0.25:d=0.20,volume=1.0", 0.45),
}


async def _synth_sfx(name, path):
    flt, _d = _SFX_FILTERS.get(name, _SFX_FILTERS["sigh"])
    await asyncio.to_thread(subprocess.run,
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", flt, "-c:a", "libmp3lame", "-b:a", "64k", path],
        check=True)


async def render_async(text, voice, out_path, rate=0, pitch=0, volume=0, emotion="neutral", voice_meta=None, mixed="smart", hinglish=False,
                       progress=None, auto_sounds=False, script_lang="auto"):
    # 1) tags ([excited], [pause 1s]) + optional Hinglish conversion, 2) per-sentence emotion (tag > auto > chosen)
    forced = None
    if script_lang and script_lang != "auto" and lang_menu:   # the user chose the language of the script
        voice, forced, _note = lang_menu.resolve(script_lang, voice, str((voice_meta or {}).get("gender", "")).lower() != "male")
    lang_kind = forced or script_language(text)
    segs = (hinglish_mod.plan(text, convert=bool(hinglish) and _is_hindi_voice(voice) and lang_kind != "english")
            if hinglish_mod else [(text, None, 0)])
    auto = "auto" in (emotion or "").lower()
    units = []  # (sentence, para_end, emotion_tuple, extra_pause_ms, emotion_label)
    man = []    # True when the feeling came from a tag the user typed (auto analysis never overrides those)
    en_voice = str(voice).lower().startswith("en-") or lang_kind == "english"
    for seg_text, seg_emo, seg_pause in segs:
        if en_voice and not seg_text.startswith(hinglish_mod.SFX_MARK if hinglish_mod else "\ue000"):
            seg_text = say_symbols_en(seg_text)
        if hinglish_mod and seg_text.startswith(hinglish_mod.SFX_MARK):   # [sighs] [gasps]: a sound, not words
            units.append((seg_text, False, _emotion_params("neutral"), seg_pause, "neutral"))
            man.append(True)
            continue
        t = clean_text(seg_text)
        if not t:
            if units and seg_pause:
                u = units[-1]
                units[-1] = u[:3] + (u[3] + seg_pause, u[4])
            continue
        us = split_units(t)
        if hinglish_mod:
            us = list(zip(hinglish_mod.shift_leading_emoji([x[0] for x in us]), [x[1] for x in us]))
        for j, (s, pe) in enumerate(us):
            last = j == len(us) - 1
            if hinglish_mod:
                s = hinglish_mod.strip_emoji(s).strip()
            if not re.search(r"\w", s):  # emoji/symbol-only chunk: colours the previous sentence, never sent to a voice
                if units:
                    u = units[-1]
                    lab = u[4]
                    units[-1] = (u[0], u[1] or pe, _emotion_params(lab), u[3] + (seg_pause if last else 0), lab)
                continue
            label = seg_emo or ("neutral" if auto else emotion)
            units.append((s, pe, _emotion_params(label), seg_pause if last else 0, label))
            man.append(bool(seg_emo))
    if not units:
        raise ValueError("Empty script.")
    if auto and autotag:   # read the whole script once, so feelings follow the story instead of single words
        mark = hinglish_mod.SFX_MARK if hinglish_mod else "\ue000"
        idx = [i for i, u in enumerate(units) if not u[0].startswith(mark)]
        rows = autotag.analyze([units[i][0] for i in idx], [units[i][1] for i in idx],
                               [units[i][4] if man[i] else None for i in idx], sounds=auto_sounds)
        new = list(units)
        sfx_before = {}
        for i, row in zip(idx, rows):
            u = units[i]
            if not man[i]:
                new[i] = (u[0], u[1], _emotion_params(row["label"]), u[3] + row["pause_after"], row["label"])
            if row["sfx_before"] in ("sigh", "gasp"):
                sfx_before[i] = mark + row["sfx_before"]
        units = []
        for i, u in enumerate(new):
            if i in sfx_before:
                units.append((sfx_before[i], False, _emotion_params("neutral"), 0, "neutral"))
            units.append(u)
    eng_script = lang_kind == "english"
    if eng_script:   # "tonboxai.online" -> "tonboxai dot online": reads clearly and keeps the language detector on English
        units = [u if (hinglish_mod and u[0].startswith(hinglish_mod.SFX_MARK)) else
                 (normalize_numbers_en(re.sub(r"\b([A-Za-z0-9-]+)\.(com|online|in|app|io|org|net|co|ai|xyz)\b", r"\1 dot \2", u[0])),) + u[1:]
                 for u in units]
    units = _merge_units(units)
    sem = asyncio.Semaphore(CONCURRENCY)

    with tempfile.TemporaryDirectory() as tmp:
        paths, tasks = [], []
        for i, (sent, _pe, emo, _extra, label) in enumerate(units):
            p = os.path.join(tmp, f"s{i:04d}.mp3")
            paths.append(p)
            if hinglish_mod and sent.startswith(hinglish_mod.SFX_MARK):
                tasks.append(_synth_sfx(sent[len(hinglish_mod.SFX_MARK):], p))
                continue
            rs, ps, vs = _sentence_prosody(sent, i, rate, pitch, volume, emo)
            gender = (voice_meta or {}).get("gender", "")
            v_for = voice if (voice_meta or {}).get("provider") == "azure" else pick_voice(sent, voice, gender, mixed, eng_script)
            if engines and engines.is_ext(voice):
                tasks.append(_synth_ext(sent, voice, gender, rs, ps, vs, p, sem, mixed))
            elif azure_tts and voice_meta and voice_meta.get("provider") == "azure" and azure_tts.enabled():
                tasks.append(_synth_azure(sent, voice_meta, parse_int(rs), parse_int(ps),
                                          parse_int(vs), label, p, sem))
            else:
                fb = _DEFAULTS[_dominant_script(sent)][0 if str(gender).lower().startswith("f") else 1] if (_dominant_script(sent) and "Multilingual" in v_for) else None
                tasks.append(_synth_one(sent, v_for, rs, ps, vs, p, sem, fb))
        total, done = len(tasks), 0

        async def _tracked(coro):
            nonlocal done
            await coro
            done += 1
            if progress:
                try:
                    progress(done, total)
                except Exception:
                    pass
        try:
            await asyncio.wait_for(asyncio.gather(*[_tracked(c) for c in tasks]), timeout=TOTAL_TIMEOUT)
        except asyncio.TimeoutError:
            raise RuntimeError("The voice server is too slow right now. Please try again or use a shorter script.")

        if not _ffmpeg_ok():
            # no ffmpeg: plain concatenation (pauses come from punctuation only)
            with open(out_path, "wb") as out:
                for p in paths:
                    with open(p, "rb") as f:
                        out.write(f.read())
            return out_path

        list_lines, sil_cache = [], {}
        for (sent, para_end, emo, extra, _lbl), p in zip(units, paths):
            list_lines.append(f"file '{p}'")
            ms = _pause_ms(sent, para_end, emo[3]) + extra
            ms = round(ms / 50) * 50
            if ms not in sil_cache:
                sp = os.path.join(tmp, f"sil{ms}.mp3")
                _make_silence(ms, sp)
                sil_cache[ms] = sp
            list_lines.append(f"file '{sil_cache[ms]}'")
        lst = os.path.join(tmp, "list.txt")
        with open(lst, "w") as f:
            f.write("\n".join(list_lines))
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
             "-i", lst, "-c:a", "libmp3lame", "-b:a", "128k", "-ar", "24000", out_path],
            check=True,
        )
    return out_path


def render(text, voice, out_path, **kw):
    return asyncio.run(render_async(text, voice, out_path, **kw))
