# -*- coding: utf-8 -*-
"""
hinglish.py -- TonBox AI text front-end for Hindi / Hinglish voices.

Sits in front of every engine (Edge, Piper, VoiceStudio), so all of them benefit.
Pure Python, no extra packages, no network. Anything it does not understand is left untouched,
so the worst case is "same as before".

What it does
  1. Numbers, money, %, time  ->  Hindi words      (2026 -> दो हज़ार छब्बीस, ₹500 -> पाँच सौ रुपये)
  2. Roman Hindi -> Devanagari                      (kya haal hai -> क्या हाल है)
     Only inside sentences that really look like Hinglish; plain English sentences stay English.
  3. Emotion / pause tags typed by the user         ([excited] ... [sad] ... [pause 1s])
  4. Auto emotion: guesses the feeling of each sentence from its words, emoji and punctuation.

Public API
  plan(text, convert=True) -> [(segment_text, emotion_key_or_None, pause_after_ms), ...]
  auto_emotion(sentence)   -> "excited" | "happy" | "sad" | "angry" | "serious" | None
  convert_text(text)       -> text with numbers and Hinglish converted
  preview(text)            -> human readable version of plan(), for the UI
"""
import re

# ───────────────────────── numbers ─────────────────────────
_ONES = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ दस "
    "ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
    "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस "
    "इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस "
    "इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास "
    "इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ "
    "इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर "
    "इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी अस्सी "
    "इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे "
    "इक्यानवे बानवे तिरानवे चौरानवे पंचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
).split()
assert len(_ONES) == 100


def num_to_hindi(n):
    """0 .. any size, Indian system (सौ, हज़ार, लाख, करोड़)."""
    if n < 0:
        return "माइनस " + num_to_hindi(-n)
    if n < 100:
        return _ONES[n]
    parts = []
    for div, word in ((10 ** 7, "करोड़"), (10 ** 5, "लाख"), (1000, "हज़ार"), (100, "सौ")):
        q, n = divmod(n, div)
        if q:
            parts.append(num_to_hindi(q) + " " + word)
    if n:
        parts.append(_ONES[n])
    return " ".join(parts)


def _digits(s):
    return " ".join(_ONES[int(c)] for c in s if c.isdigit())


_NUM = r"\d+(?:,\d{2,3})*(?:\.\d+)?"


def _say_number(tok):
    tok = tok.replace(",", "")
    if "." in tok:
        whole, frac = tok.split(".", 1)
        return num_to_hindi(int(whole)) + " दशमलव " + _digits(frac)
    if len(tok) >= 7:  # phone / account style numbers: digit by digit
        return _digits(tok)
    if len(tok) > 1 and tok.startswith("0"):
        return _digits(tok)
    return num_to_hindi(int(tok))


def normalize_numbers(text):
    t = text
    t = re.sub(r"\+91[\s-]?", "", t)
    t = re.sub(r"(\d{1,2}):(\d{2})\b(?:\s*(?:baje|bje))?", _time_words, t)
    t = re.sub(r"(" + _NUM + r")\s*%", r"\1 प्रतिशत", t)
    t = re.sub(r"(?:₹|\bRs\.?|\bINR)\s*(" + _NUM + r")", r"\1 रुपये", t, flags=re.I)
    t = re.sub(r"\$\s*(" + _NUM + r")", r"\1 डॉलर", t)
    t = re.sub(r"\s*&\s*", " और ", t)
    t = re.sub(_NUM, lambda m: _say_number(m.group()), t)
    return t


def _time_words(m):
    h, mi = int(m.group(1)), int(m.group(2))
    if h > 24 or mi > 59:
        return m.group(0)
    if mi == 0:
        return num_to_hindi(h) + " बजे"
    return num_to_hindi(h) + " बजकर " + num_to_hindi(mi) + " मिनट"


# ───────────────────────── Roman Hindi -> Devanagari ─────────────────────────
def _pairs(raw):
    return dict(p.split("=", 1) for p in raw.split())


_LEX = _pairs("""
main=मैं mai=मैं mein=में me=में mujhe=मुझे mujhko=मुझको mera=मेरा meri=मेरी mere=मेरे hum=हम hume=हमें humein=हमें
hamara=हमारा hamari=हमारी hamare=हमारे tum=तुम tumhe=तुम्हें tumhara=तुम्हारा tumhari=तुम्हारी tumhare=तुम्हारे
aap=आप aapko=आपको aapka=आपका aapki=आपकी aapke=आपके aapse=आपसे tu=तू tera=तेरा teri=तेरी tere=तेरे
wo=वो woh=वो vo=वो ye=ये yeh=ये is=इस us=उस isko=इसको usko=उसको unko=उनको inko=इनको ismein=इसमें usmein=उसमें
isme=इसमें usme=उसमें isse=इससे usse=उससे unhe=उन्हें unhein=उन्हें inhe=इन्हें inhein=इन्हें apna=अपना apni=अपनी
apne=अपने khud=खुद sabko=सबको sabse=सबसे sabka=सबका
jo=जो jab=जब tab=तब kab=कब kaun=कौन kya=क्या kyaa=क्या kyun=क्यों kyu=क्यों kyon=क्यों kaise=कैसे kaisa=कैसा kaisi=कैसी
kahan=कहाँ kidhar=किधर kitna=कितना kitni=कितनी kitne=कितने kuch=कुछ koi=कोई sab=सब sabhi=सभी sirf=सिर्फ़ bas=बस
bahut=बहुत bohot=बहुत bohut=बहुत bhot=बहुत zyada=ज़्यादा jyada=ज़्यादा kam=कम thoda=थोड़ा thodi=थोड़ी thode=थोड़े
kaafi=काफ़ी kafi=काफ़ी bhi=भी hi=ही to=तो toh=तो ki=की ka=का ke=के ko=को se=से par=पर pe=पे tak=तक liye=लिए lie=लिए
saath=साथ sath=साथ baad=बाद pehle=पहले pahle=पहले phir=फिर fir=फिर aur=और ya=या lekin=लेकिन magar=मगर
kyunki=क्योंकि kyuki=क्योंकि isliye=इसलिए agar=अगर warna=वरना matlab=मतलब bilkul=बिल्कुल sach=सच jhooth=झूठ
abhi=अभी ab=अब aaj=आज kal=कल parso=परसों roz=रोज़ hamesha=हमेशा kabhi=कभी nahi=नहीं nahin=नहीं nhi=नहीं na=ना
mat=मत haan=हाँ han=हाँ ji=जी theek=ठीक thik=ठीक accha=अच्छा acha=अच्छा achha=अच्छा achchha=अच्छा bura=बुरा
sahi=सही galat=ग़लत naya=नया nayi=नई naye=नए purana=पुराना bada=बड़ा badi=बड़ी bade=बड़े chhota=छोटा chhoti=छोटी
chhote=छोटे yahan=यहाँ yaha=यहाँ wahan=वहाँ waha=वहाँ idhar=इधर udhar=उधर aise=ऐसे aisa=ऐसा aisi=ऐसी waise=वैसे
waisa=वैसा jaise=जैसे jaisa=जैसा tarah=तरह tarika=तरीका tarike=तरीके shuru=शुरू khatam=ख़त्म poora=पूरा pura=पूरा
aadha=आधा pehla=पहला doosra=दूसरा teesra=तीसरा har=हर
hai=है hain=हैं ho=हो hoon=हूँ hu=हूँ hoga=होगा hogi=होगी honge=होंगे hota=होता hoti=होती hote=होते hua=हुआ
hui=हुई hue=हुए tha=था thi=थी the=थे raha=रहा rahi=रही rahe=रहे rahega=रहेगा rahenge=रहेंगे rehta=रहता
rehti=रहती rehte=रहते rehna=रहना rahiye=रहिए
karna=करना karo=करो karke=करके karta=करता karti=करती karte=करते kiya=किया kiye=किए kare=करे karenge=करेंगे
karunga=करूँगा karungi=करूँगी karega=करेगा karegi=करेगी
dekho=देखो dekhna=देखना dekha=देखा dekhiye=देखिए jao=जाओ jana=जाना gaya=गया gayi=गई gaye=गए jaa=जा jata=जाता
jaata=जाता jati=जाती jaati=जाती jaate=जाते jayega=जाएगा jayenge=जाएँगे aao=आओ aana=आना aaya=आया aayi=आई
aaye=आए aata=आता aati=आती aate=आते bolo=बोलो bolna=बोलना bola=बोला kehna=कहना kehte=कहते kaho=कहो keh=कह
kaha=कहा kehta=कहता kehti=कहती bataiye=बताइए batao=बताओ batana=बताना bata=बता bataya=बताया batata=बताता
batati=बताती suno=सुनो sunna=सुनना suna=सुना sunte=सुनते suniye=सुनिए samajh=समझ samjho=समझो samajhna=समझना
samjha=समझा samjhe=समझे samajhte=समझते chahiye=चाहिए chahte=चाहते chahta=चाहता chahti=चाहती milega=मिलेगा
milegi=मिलेगी milta=मिलता mila=मिला milte=मिलते milo=मिलो lena=लेना lo=लो le=ले liya=लिया lete=लेते
lekar=लेकर dena=देना do=दो diya=दिया dete=देते dekar=देकर de=दे rakho=रखो rakhna=रखना rakha=रखा
banao=बनाओ banana=बनाना bana=बना banaya=बनाया banta=बनता banane=बनाने banate=बनाते lagta=लगता lagti=लगती
lagega=लगेगा laga=लगा sakta=सकता sakti=सकती sakte=सकते sakenge=सकेंगे wala=वाला wali=वाली wale=वाले
paisa=पैसा paise=पैसे rupaye=रुपये rupay=रुपये rupees=रुपये kaam=काम log=लोग dost=दोस्त dosto=दोस्तो
doston=दोस्तों yaar=यार bhai=भाई behen=बहन didi=दीदी ghar=घर desh=देश duniya=दुनिया zindagi=ज़िंदगी pyaar=प्यार
pyar=प्यार dil=दिल mann=मन khushi=खुशी khush=खुश dukh=दुख gussa=गुस्सा maza=मज़ा mazaa=मज़ा mazedaar=मज़ेदार
kamaal=कमाल kamal=कमाल zabardast=ज़बरदस्त jabardast=ज़बरदस्त shandaar=शानदार badhiya=बढ़िया mast=मस्त
bindaas=बिंदास jaldi=जल्दी dheere=धीरे saaf=साफ़ naam=नाम din=दिन raat=रात subah=सुबह shaam=शाम samay=समय
waqt=वक़्त saal=साल mahina=महीना hafta=हफ़्ता ghanta=घंटा kahani=कहानी baat=बात baatein=बातें sawal=सवाल
jawab=जवाब madad=मदद zaroor=ज़रूर zaroorat=ज़रूरत mushkil=मुश्किल aasan=आसान pata=पता maloom=मालूम
khayal=ख़याल yaad=याद bhool=भूल wah=वाह arre=अरे arey=अरे oh=ओह uff=उफ़ haye=हाय namaste=नमस्ते
shukriya=शुक्रिया dhanyavaad=धन्यवाद dhanyawad=धन्यवाद swagat=स्वागत kripya=कृपया badhai=बधाई akela=अकेला
akeli=अकेली udaas=उदास afsos=अफ़सोस rona=रोना alvida=अलविदा bakwaas=बकवास nafrat=नफ़रत chup=चुप
ek=एक teen=तीन char=चार paanch=पाँच saat=सात aath=आठ nau=नौ das=दस sau=सौ hazaar=हज़ार hazar=हज़ार
lakh=लाख crore=करोड़
haal=हाल baare=बारे baje=बजे maine=मैंने humne=हमने tumne=तुमने aapne=आपने usne=उसने isne=इसने unhone=उन्होंने
aayega=आएगा aayegi=आएगी aayenge=आएँगे jaunga=जाऊँगा jaungi=जाऊँगी banaunga=बनाऊँगा banaungi=बनाऊँगी
dikhaunga=दिखाऊँगा bataunga=बताऊँगा bataungi=बताऊँगी batayenge=बताएँगे batayega=बताएगा
kaisa=कैसा kyaa=क्या bolta=बोलता bolti=बोलती chalo=चलो chaliye=चलिए ruko=रुको aao=आओ
sabse=सबसे jyaada=ज़्यादा kuchh=कुछ koshish=कोशिश mehnat=मेहनत sapna=सपना sapne=सपने
""")

# very common English words that are also Hindi spellings: only converted when the sentence is clearly Hindi
_AMBIG_HARD = {"me", "is", "us", "hi", "to", "do", "the", "tab", "mat", "log", "din", "are", "oh", "han", "na", "de", "le"}
_AMBIG_SOFT = {"main"}  # needs just one other Hindi word in the sentence

# English words Hinglish speakers say in Devanagari-friendly form
_LOAN = _pairs("""
video=वीडियो videos=वीडियोज़ channel=चैनल subscribe=सब्सक्राइब like=लाइक share=शेयर comment=कमेंट follow=फॉलो
phone=फ़ोन mobile=मोबाइल internet=इंटरनेट app=ऐप website=वेबसाइट free=फ्री online=ऑनलाइन offline=ऑफ़लाइन link=लिंक
click=क्लिक download=डाउनलोड upload=अपलोड voice=वॉइस audio=ऑडियो text=टेक्स्ट speech=स्पीच google=गूगल
youtube=यूट्यूब instagram=इंस्टाग्राम facebook=फेसबुक whatsapp=व्हाट्सऐप reels=रील्स reel=रील shorts=शॉर्ट्स
creator=क्रिएटर content=कंटेंट tips=टिप्स tip=टिप trick=ट्रिक tricks=ट्रिक्स tutorial=ट्यूटोरियल update=अपडेट
please=प्लीज़ sorry=सॉरी thanks=थैंक्स thank=थैंक welcome=वेलकम hello=हैलो ok=ओके okay=ओके time=टाइम
friend=फ्रेंड friends=फ्रेंड्स family=फैमिली office=ऑफ़िस school=स्कूल college=कॉलेज class=क्लास exam=एग्ज़ाम
result=रिज़ल्ट job=जॉब business=बिज़नेस money=मनी plan=प्लान problem=प्रॉब्लम solution=सॉल्यूशन support=सपोर्ट
team=टीम game=गेम movie=मूवी love=लव life=लाइफ़ best=बेस्ट super=सुपर special=स्पेशल simple=सिंपल easy=ईज़ी
important=इम्पॉर्टेंट call=कॉल message=मैसेज email=ईमेल photo=फ़ोटो cute=क्यूट
""")

_ACRO = {
    "AI": "ए आई", "UPI": "यू पी आई", "OK": "ओके", "TV": "टी वी", "CEO": "सी ई ओ", "PM": "पी एम", "CM": "सी एम",
    "IT": "आई टी", "SIP": "एस आई पी", "GST": "जी एस टी", "PDF": "पी डी एफ", "USA": "यू एस ए", "UK": "यू के",
    "IPL": "आई पी एल", "SMS": "एस एम एस", "OTP": "ओ टी पी", "ATM": "ए टी एम",
}

# verb stems + endings: dekh + ta -> देखता   (only consonant-final stems, so the glue is always correct)
_ROOTS = _pairs("""
kar=कर dekh=देख sun=सुन bol=बोल samajh=समझ chal=चल ruk=रुक likh=लिख padh=पढ़ sikh=सीख khel=खेल mil=मिल lag=लग
rakh=रख soch=सोच pooch=पूछ puch=पूछ bhej=भेज pakad=पकड़ khol=खोल bhar=भर jeet=जीत gir=गिर uth=उठ baith=बैठ
dikh=दिख badh=बढ़ ban=बन nikal=निकल pahunch=पहुँच
""")
_SUF = {
    "ta": "ता", "ti": "ती", "te": "ते", "na": "ना", "ne": "ने", "ega": "ेगा", "egi": "ेगी", "enge": "ेंगे",
    "unga": "ूँगा", "ungi": "ूँगी", "o": "ो", "iye": "िए", "iyega": "िएगा", "ke": "के", "kar": "कर",
    "wala": "वाला", "wale": "वाले", "wali": "वाली", "ein": "ें", "a": "ा", "i": "ी", "e": "े",
}

_WORD = re.compile(r"[A-Za-z]+")


def _keys(w):
    w = w.lower()
    yield w
    c = re.sub(r"(.)\1{2,}", r"\1", w)  # nahiiii -> nahi
    if c != w:
        yield c


def _compose(w):
    for k in _keys(w):
        for root, dev in _ROOTS.items():
            if k.startswith(root) and len(k) > len(root):
                suf = _SUF.get(k[len(root):])
                if suf:
                    return dev + suf
    return None


def _lookup(w):
    """-> (kind, devanagari) ; kind in lex / amb_hard / amb_soft / comp / loan / acro / None"""
    if w.isupper() and len(w) >= 2 and w in _ACRO:
        return "acro", _ACRO[w]
    for k in _keys(w):
        if k in _LEX:
            kind = "amb_hard" if k in _AMBIG_HARD else "amb_soft" if k in _AMBIG_SOFT else "lex"
            return kind, _LEX[k]
    for k in _keys(w):
        if k in _LOAN:
            return "loan", _LOAN[k]
    c = _compose(w)
    if c:
        return "comp", c
    return None, None


def _convert_sentence(s):
    toks = []
    lex = comp = 0
    for m in _WORD.finditer(s):
        kind, dev = _lookup(m.group())
        toks.append((m, kind, dev))
        if kind in ("lex",):
            lex += 1
        elif kind == "comp":
            comp += 1
    if not toks or not (lex >= 1 or comp >= 2):
        return s  # not Hinglish -> leave it alone (plain English stays English)
    n = len(toks)
    out, pos = [], 0
    for m, kind, dev in toks:
        use = False
        if kind in ("lex", "comp", "loan", "acro"):
            use = True
        elif kind == "amb_soft":
            use = lex >= 1
        elif kind == "amb_hard":
            use = lex >= 2 or lex / n >= 0.4
        out.append(s[pos:m.start()])
        out.append(dev if use else m.group())
        pos = m.end()
    out.append(s[pos:])
    return "".join(out)


_SENT_SPLIT = re.compile(r"([.!?।॥\n]+)")
_KI = re.compile(r"(कहा|बोला|बताया|सोचा|पता है|लगता है) की(?=\s|$|[,.!?।])")
_LEAD = re.compile(r"(^|[.!?।\n]\s*)(अरे|वैसे|देखो|सुनो|दोस्तो|दोस्तों|लेकिन|मगर|मतलब|अच्छा|हाँ)\s+(?=[^\s,.!?])")


def convert_text(text):
    """Numbers -> Hindi words, Roman Hindi -> Devanagari. Safe on any input."""
    if not text:
        return text
    t = normalize_numbers(text)
    parts = _SENT_SPLIT.split(t)
    parts = [(_convert_sentence(p) if i % 2 == 0 else p) for i, p in enumerate(parts)]
    t = "".join(parts)
    t = _KI.sub(r"\1 कि", t)
    t = _LEAD.sub(r"\1\2, ", t)
    return t


# ───────────────────────── tags: [excited] ... [pause 1s] ─────────────────────────
_TAG = re.compile(r"\[\s*(/|[A-Za-z]+(?:\s+[A-Za-z]+)?)\s*(?:[:=\s]\s*(\d+(?:\.\d+)?)\s*(ms|sec|s)?)?\s*\]")

_EMO_ALIAS = {
    # --- basics (unchanged) ---
    "excited": "excited", "excite": "excited", "energetic": "energetic", "hype": "excited",
    "happy": "happy", "khush": "happy", "cheerful": "happy", "warm": "warm", "friendly": "warm",
    "sad": "sad", "udaas": "sad", "emotional": "sad",
    "calm": "calm", "shant": "calm", "soothing": "calm",
    "angry": "angry", "gussa": "angry", "intense": "angry",
    "serious": "serious", "news": "news", "anchor": "news",
    "story": "story", "narrator": "story", "dramatic": "story",
    "soft": "soft", "intimate": "soft",
    "neutral": "neutral", "normal": "neutral", "reset": "neutral", "/": "neutral",
    # --- ElevenLabs-style expressive tags ---
    "whisper": "whisper", "whispering": "whisper", "quiet": "whisper",
    "shout": "shout", "shouting": "shout", "yelling": "shout", "yell": "shout", "loud": "shout",
    "thoughtful": "thoughtful", "reflective": "thoughtful", "pensive": "thoughtful", "thinking": "thoughtful",
    "curious": "curious", "interested": "curious", "intrigued": "curious",
    "confident": "confident", "assured": "confident", "bold": "confident",
    "nervous": "nervous", "anxious": "nervous", "worried": "nervous", "scared": "nervous",
    "sarcastic": "sarcastic", "sarcasm": "sarcastic", "dry": "sarcastic", "ironic": "sarcastic",
    "tired": "tired", "exhausted": "tired", "weary": "tired", "bored": "tired",
    "sleepy": "sleepy", "drowsy": "sleepy",
    "surprised": "surprised", "shocked": "surprised", "amazed": "surprised", "astonished": "surprised",
    "gentle": "gentle", "tender": "gentle", "kind": "gentle", "caring": "gentle",
    "playful": "playful", "mischievous": "playful", "teasing": "playful", "joking": "playful", "fun": "playful",
    "mysterious": "mysterious", "ominous": "mysterious", "eerie": "mysterious", "suspenseful": "mysterious",
    "urgent": "urgent", "hurried": "urgent", "rushed": "urgent", "fast": "urgent",
    "disappointed": "disappointed", "upset": "disappointed", "frustrated": "disappointed",
    "annoyed": "annoyed", "irritated": "annoyed", "impatient": "annoyed",
    "relieved": "relieved", "relief": "relieved",
    "hopeful": "hopeful", "optimistic": "hopeful", "inspired": "hopeful",
    "proud": "proud", "triumphant": "proud",
    "crying": "crying", "sobbing": "crying", "tearful": "crying",
    "slow": "calm", "gambhir": "serious",
}
# sounds that are not words. "breath" ones are synthesised noise; "spoken" ones are read out by the voice.
SFX_MARK = "\ue000"
_SFX_SOUND = {"sigh": "sigh", "exhale": "sigh", "gasp": "gasp", "inhale": "gasp", "breath": "gasp", "breathe": "gasp"}
_SFX_SPOKEN = {"laugh": ("Ha ha ha!", "laugh"), "laughing": ("Ha ha ha!", "laugh"), "chuckle": ("Heh heh.", "playful"),
               "giggle": ("Hee hee!", "playful"), "ahem": ("Ahem.", "neutral"), "clear": ("Ahem.", "neutral"),
               "hmm": ("Hmm.", "thoughtful"), "hm": ("Hmm.", "thoughtful"), "sniff": ("", "")}
_PAUSE_NAMES = ("pause", "break", "wait", "gap", "ruko")


def _norm(name):
    n = name.lower().strip()
    if n in _EMO_ALIAS or n in _SFX_SOUND or n in _SFX_SPOKEN:
        return n
    for cand in (n.split()[0], n.rstrip("s"), n.split()[0].rstrip("s")):
        if cand in _EMO_ALIAS or cand in _SFX_SOUND or cand in _SFX_SPOKEN:
            return cand
    return n


def split_tags(text):
    """-> [(chunk, emotion_key or None, pause_after_ms)].  Emotion stays until the next tag.
    Sound tags ([sighs] [gasps]) become a chunk starting with SFX_MARK; [laughs] etc. become spoken text.
    Unknown [brackets] are left in place (the engine strips them later, like before)."""
    segs, last, emo = [], 0, None

    def flush(chunk, pause=0):
        if chunk.strip():
            segs.append([chunk, emo, pause])
        elif pause and segs:
            segs[-1][2] += pause

    for m in _TAG.finditer(text or ""):
        raw = m.group(1).lower().strip()
        if any(p in raw for p in _PAUSE_NAMES):
            if m.group(2):
                v = float(m.group(2))
                ms = v if m.group(3) == "ms" else v * 1000
            else:
                ms = 1100 if "long" in raw else 350 if "short" in raw else 600
            flush(text[last:m.start()], int(min(ms, 5000)))
            last = m.end()
            continue
        key = _norm(raw)
        if key in _SFX_SOUND:
            flush(text[last:m.start()])
            segs.append([SFX_MARK + _SFX_SOUND[key], emo, 0])
            last = m.end()
        elif key in _SFX_SPOKEN:
            flush(text[last:m.start()])
            spoken, lab = _SFX_SPOKEN[key]
            if spoken:
                segs.append([spoken, lab if lab != "laugh" else "laugh", 0])
            last = m.end()
        elif key in _EMO_ALIAS:
            flush(text[last:m.start()])
            emo = _EMO_ALIAS[key]
            last = m.end()
    flush((text or "")[last:])
    return [tuple(s) for s in segs]


def plan(text, convert=True):
    out = []
    for chunk, emo, pause in split_tags(text):
        out.append((chunk if (chunk.startswith(SFX_MARK) or not convert) else convert_text(chunk), emo, pause))
    return out


_EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2764\uFE0F\u200D]+")


def strip_emoji(s):
    """Emoji are never sent to a voice (they get read oddly or fail); auto_emotion reads them first."""
    return _EMOJI_RE.sub("", s or "")


def shift_leading_emoji(sents):
    """An emoji that starts a sentence belongs to the sentence before it ("... 😢 Next one.")."""
    out = list(sents)
    lead = re.compile("^(?:" + _EMOJI_RE.pattern + r"\s*)+")
    for k in range(1, len(out)):
        m = lead.match(out[k])
        if m:
            out[k - 1] += " " + m.group().strip()
            out[k] = out[k][m.end():]
    return out


def preview(text, convert=True):
    lines = []
    for chunk, emo, pause in plan(text, convert):
        lines.append((f"[{emo}] " if emo else "") + chunk.strip() + (f"  [pause {pause / 1000:g}s]" if pause else ""))
    return "\n".join(lines)


# ───────────────────────── auto emotion ─────────────────────────
def _expand(words):
    s = set(words)
    for w in words:
        for table in (_LEX, _LOAN):
            if w in table:
                s.add(table[w])
    return s


_EXC = _expand({"wow", "kamaal", "kamal", "zabardast", "jabardast", "shandaar", "amazing", "mast", "badhiya", "superb",
                "awesome", "congratulations", "badhai", "bindaas", "wah", "vah", "वाह"})
_HAP = _expand({"khush", "khushi", "maza", "mazaa", "mazedaar", "shukriya", "dhanyavaad", "thanks", "thank", "welcome",
                "swagat", "pyaar", "pyar", "love", "haha", "hehe", "namaste"})
_SAD = _expand({"dukh", "udaas", "afsos", "rona", "roya", "royi", "akela", "akeli", "alvida", "yaad", "miss", "judai",
                "tanha", "sorry"})
_ANG = _expand({"gussa", "bakwaas", "nafrat", "chup", "bewakoof"})
_SER = _expand({"khabar", "sarkar", "breaking", "alert", "warning", "savdhan", "chetavani"}) | {"ख़बर", "सरकार", "सावधान", "चेतावनी"}
_EMOJI = {
    "excited": "🔥🤩🎉😍👏🚀💥",
    "happy": "😊😂😄😁🙏❤💖😀",
    "sad": "😢😭💔😞😔",
    "angry": "😡🤬😠",
}
_TOKEN = re.compile(r"[A-Za-z]+|[\u0900-\u097F]+")


def auto_emotion(sentence):
    """Guess the feeling of one sentence. Returns an emotion key understood by tts_engine, or None (= keep default)."""
    s = (sentence or "").strip()
    if not s:
        return None
    words = []
    for w in _TOKEN.findall(s.lower()):
        words.append(w)
        c = re.sub(r"(.)\1{2,}", r"\1", w)
        if c != w:
            words.append(c)
    score = {"excited": 0, "happy": 0, "sad": 0, "angry": 0, "serious": 0}
    for w in words:
        if w in _EXC:
            score["excited"] += 2
        if w in _HAP:
            score["happy"] += 2
        if w in _SAD:
            score["sad"] += 2
        if w in _ANG:
            score["angry"] += 2
        if w in _SER:
            score["serious"] += 2
    for emo, chars in _EMOJI.items():
        score[emo] += 3 * sum(s.count(c) for c in chars)
    bangs = s.count("!")
    if bangs:
        score["excited"] += min(bangs, 2) if score["excited"] or score["happy"] else 0
        score["angry"] += 1 if score["angry"] and bangs > 1 else 0
    if s.rstrip().endswith("...") and score["sad"]:
        score["sad"] += 1
    best = max(score, key=score.get)
    return best if score[best] >= 2 else None
