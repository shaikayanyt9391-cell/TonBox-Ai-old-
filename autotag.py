"""Script analyser: decides which feeling every sentence needs and where a pause or sound helps.

Rule based (no model), instant, works on Render free. Signals: feeling words, punctuation (! ? ... CAPS),
emoji, position in the script (hook / call to action), and context (a feeling carries over, then fades).
Manual tags always win; this only fills the gaps.
"""
import re

try:
    import hinglish as _H
except Exception:  # pragma: no cover
    _H = None

# emotion -> [(regex, weight)]; words are matched on lower-case text
_RX = lambda p: re.compile(p, re.I)
LEX = {
    "excited": [(_RX(r"\b(amazing|awesome|incredible|fantastic|fabulous|epic|insane|unbelievable|mind-?blowing|brilliant|superb|"
                     r"congrat\w*|celebrat\w*|win(?:ner|ning)?|wow|yay|boom|game-?changer|introducing|brand new|let'?s go|"
                     r"can'?t wait|so good|love it|best ever|you'?ll love)\b"), 2.0)],
    "happy": [(_RX(r"\b(happy|glad|joy\w*|delight\w*|smile\w*|thank\w*|welcome|enjoy\w*|beautiful|wonderful|lovely|great news|"
                    r"good news|cheer\w*|fun|laugh\w*)\b"), 1.6)],
    "sad": [(_RX(r"\b(sad\w*|sorry|miss(?:ed|ing)?|lost|lonely|alone|cry\w*|tears?|died|death|grief|heartbr\w+|unfortunately|"
                  r"regret\w*|failed|failure|goodbye|farewell|painful|hurt\w*|empty|never again|too late)\b"), 2.0)],
    "angry": [(_RX(r"\b(angry|furious|hate[sd]?|stupid|idiot\w*|worst|terrible|awful|disgust\w*|unacceptable|outrage\w*|"
                    r"sick of|fed up|enough is enough|rage|liar|scam|cheat\w*|betray\w*)\b"), 2.2)],
    "nervous": [(_RX(r"\b(scared|afraid|fear\w*|nervous|worried|worry|anxious|panic\w*|danger\w*|risk\w*|threat\w*|"
                      r"what if|trembl\w+|shaking|hesitat\w+)\b"), 1.8)],
    "mysterious": [(_RX(r"\b(mystery|mysterious|secret\w*|hidden|unknown|shadow\w*|dark|legend|nobody knows|ancient|"
                         r"vanish\w*|strange|eerie|whisper\w*|forbidden|once upon)\b"), 1.9)],
    "thoughtful": [(_RX(r"\b(think|thought|wonder\w*|imagine|picture this|remember|perhaps|maybe|consider|reflect\w*|"
                         r"memories|memory|nostalg\w+|ponder\w*|deep down|sometimes|in the end|years ago|long ago)\b"), 1.6)],
    "confident": [(_RX(r"\b(guarantee\w*|proven|always|definitely|absolutely|trust me|certain|no doubt|simple|easy|"
                        r"powerful|the best|number one|we will|you can|you will|let me show|here'?s how|that'?s it)\b"), 1.2)],
    "urgent": [(_RX(r"\b(hurry|now|immediately|right away|urgent\w*|limited time|last chance|don'?t miss|today only|"
                     r"act fast|before it'?s too late|asap|quick(?:ly)?)\b"), 1.6)],
    "serious": [(_RX(r"\b(breaking|report(?:s|ed)?|according to|official\w*|government|statistics|study|research|warning|"
                      r"announce\w*|investigat\w+|confirmed|data shows|percent|million|billion)\b"), 1.4)],
    "calm": [(_RX(r"\b(relax\w*|calm\w*|breathe|breath|peace\w*|gentle|gently|slowly|meditat\w+|sleep|rest|quiet|"
                   r"soothing|ease|let go|take your time)\b"), 1.8)],
    "playful": [(_RX(r"\b(haha+|hehe+|lol|lmao|just kidding|jokes?|funny|silly|oops|guess what|spoiler)\b"), 1.8)],
    "sarcastic": [(_RX(r"\b(oh really|yeah right|sure,? sure|oh great|how nice|wow,? thanks|as if|big surprise|obviously)\b"), 2.2)],
    "tired": [(_RX(r"\b(tired|exhaust\w*|bored|boring|sleepy|yawn\w*|drained|burn(?:ed|t) out|long day|overwork\w*)\b"), 1.8)],
    "surprised": [(_RX(r"\b(suddenly|shocked|shocking|can'?t believe|unexpected|out of nowhere|whoa|oh my|no way|"
                        r"you won'?t believe|jaw-?dropping|plot twist|surprise\w*)\b"), 2.0)],
    "gentle": [(_RX(r"\b(darling|sweetheart|my dear|it'?s okay|it'?s ok|you'?re safe|don'?t worry|take care|goodnight|good night|"
                     r"lullaby|bedtime)\b"), 2.0)],
    "hopeful": [(_RX(r"\b(hope\w*|dream\w*|believe|someday|future|tomorrow|bright|new beginning|possible|inspire\w*|"
                      r"never give up|keep going)\b"), 1.6)],
}
_NEG = re.compile(r"\b(not|no|never|isn'?t|aren'?t|wasn'?t|don'?t|doesn'?t|can'?t|won'?t|hardly|barely)\s+(?:\w+\s+){0,1}$", re.I)
_WH = re.compile(r"^\s*(who|what|why|how|when|where|which|ever|have you|do you|did you|are you|is it|can you|could you|would you|"
                 r"ready|want|need|tired of|sick of)\b", re.I)
_CTA = re.compile(r"\b(subscribe|follow|like and|share|visit|try|download|click|join|sign ?up|comment|link in (?:the )?bio|"
                  r"check out|get started|learn more|see you|thank you for)\b|\.(?:com|online|in|app|io|org|net)\b", re.I)
_IMPER = re.compile(r"^\s*(imagine|picture|think about|remember|consider|close your eyes)\b", re.I)
_LAUGH = re.compile(r"\b(ha(?:ha)+h?|hehe+|lol|lmao)\b|😂|🤣", re.I)
_SIGH = re.compile(r"^\s*(unfortunately|sadly|honestly|sorry|i miss|alas|to be honest|truth is)\b", re.I)
_GASP = re.compile(r"^\s*(wow|whoa|oh no|oh my|no way|what\?!|seriously\?)\b", re.I)
_PRIO = ["angry", "shout", "surprised", "excited", "sad", "nervous", "mysterious", "urgent", "sarcastic", "playful", "thoughtful",
         "confident", "serious", "gentle", "calm", "hopeful", "tired", "happy"]
_POS = {"excited", "happy", "hopeful", "confident", "playful"}
_NEGV = {"sad", "angry", "nervous", "tired"}
_THRESH = 1.6   # minimum score to call a feeling
_HOLD = 3       # quiet sentences a feeling carries before it fades back to neutral


def _score(s, first=False, last=False):
    """-> (best_label or None, best_score, reason)"""
    sc, why = {}, {}
    low = s.lower()

    def add(k, v, r):
        sc[k] = sc.get(k, 0) + v
        why.setdefault(k, r)

    for emo, pats in LEX.items():
        for rx, w in pats:
            for m in rx.finditer(low):
                pre = low[max(0, m.start() - 14):m.start()]
                if emo in _POS and _NEG.search(pre):          # "not happy" -> disappointed, not happy
                    add("sad", 1.2, f'negated "{m.group(0)}"')
                    continue
                add(emo, w, f'word "{m.group(0)}"')
    ex = s.count("!")
    if ex:
        add("excited", min(ex, 3) * 0.9, "exclamation")
    if re.search(r"[?]!|!\?", s):
        add("surprised", 2.0, "?! surprise")
    if s.rstrip().endswith("?"):
        add("curious", 1.7 + (0.8 if _WH.search(s) else 0) + (0.6 if first else 0), "question")
    if "..." in s or "…" in s:
        add("thoughtful", 1.7, "ellipsis")
    caps = re.findall(r"\b[A-Z]{3,}\b", s)
    if len(caps) >= 2 or (len(caps) == 1 and ex):
        add("shout", 2.4, "CAPS")
    if _IMPER.search(s):
        add("thoughtful", 2.2, "invitation to imagine/remember")
    if last and _CTA.search(s):
        add("confident", 3.0, "call to action")
    if first and not s.rstrip().endswith("?") and not sc:
        add("confident", 0.6, "opening line")
    if _H:
        g = _H.auto_emotion(s)                              # Hinglish/Hindi words and emoji
        if g:
            add({"energetic": "excited", "warm": "happy", "news": "serious"}.get(g, g), 2.0, "Hinglish word / emoji")
    if not sc:
        return None, 0.0, ""
    best = max(sc, key=lambda k: (round(sc[k], 2), -(_PRIO.index(k) if k in _PRIO else 99)))
    if best == "curious":                                    # EMOTIONS table has no 'curious' alias issue; keep as is
        pass
    return best, sc[best], why.get(best, "")


def analyze(sentences, para_ends=None, manual=None, sounds=False):
    """sentences: list[str]; para_ends: list[bool]; manual: list[label|None] (tagged by the user).
    -> list of dicts: label, pause_after (ms), sfx_before (None|'sigh'|'gasp'|'laugh'), reason, score"""
    n = len(sentences)
    para_ends = para_ends or [False] * n
    manual = manual or [None] * n
    out, cur, since, quiet, sounds_used, last_sound = [], "neutral", 99, 0, 0, -9
    local = None
    new_para = True
    for i, s in enumerate(sentences):
        local = None
        row = {"label": cur, "pause_after": 0, "sfx_before": None, "reason": "", "score": 0.0}
        if manual[i]:
            cur, since, quiet = manual[i], 0, 0
            row.update(label=cur, reason="your tag")
        else:
            if new_para and i:                              # new paragraph = new topic
                cur, quiet = "neutral", 0
            best, scv, why = _score(s, first=(i == 0), last=(i >= n - 2))
            if best == "curious" and scv >= _THRESH:           # a question colours only its own sentence
                local = "curious"
                row["reason"], row["score"] = why, round(scv, 1)
                quiet += 1
            elif best and scv >= _THRESH:
                strong = scv >= 2.8 or (best in _NEGV and cur in _POS) or (best in _POS and cur in _NEGV)
                if best != cur and (strong or since >= 2 or cur == "neutral"):
                    cur, since, quiet = best, 0, 0
                    row["reason"], row["score"] = why, round(scv, 1)
                else:
                    quiet = 0
            else:
                quiet += 1
                if cur != "neutral" and quiet >= _HOLD:
                    cur, since, quiet = "neutral", 0, 0
                    row["reason"] = "feeling faded"
            row["label"] = local or cur
        since += 1
        # a short beat after a hook question and after big mood swings reads more naturally
        nxt = sentences[i + 1] if i + 1 < n else ""
        if s.rstrip().endswith("?") and nxt and not nxt.rstrip().endswith("?") and not para_ends[i]:
            row["pause_after"] = 350
        if i and out[-1]["label"] != row["label"] and {out[-1]["label"], row["label"]} & _POS and {out[-1]["label"], row["label"]} & _NEGV:
            out[-1]["pause_after"] = max(out[-1]["pause_after"], 450)
        if sounds and not manual[i] and i - last_sound >= 6:
            if _SIGH.search(s) and row["label"] in ("sad", "tired", "disappointed", "thoughtful"):
                row["sfx_before"] = "sigh"
            elif _GASP.search(s) and row["label"] in ("surprised", "nervous", "excited"):
                row["sfx_before"] = "gasp"
            if row["sfx_before"]:
                last_sound = i
        out.append(row)
        new_para = para_ends[i]
    return out


def tag_script(text, sounds=False):
    """Return (script with [tags] added, plan rows) for the preview / 'apply to my script' button.
    A script that already has emotion tags is returned unchanged."""
    if _H and any(m.group(1).lower().strip() for m in _H._TAG.finditer(text or "")):
        return text, []
    paras = [p for p in re.split(r"\n+", (text or "").strip()) if p.strip()]
    sents, ends, tmap = [], [], []
    for p in paras:
        parts = [x.strip() for x in re.split(r"(?<=[.!?।॥])\s+", p) if x.strip()]
        for j, x in enumerate(parts):
            sents.append(x); ends.append(j == len(parts) - 1); tmap.append(p)
    plan = analyze(sents, ends, None, sounds)
    lines, buf, cur = [], [], "neutral"
    for i, (s, pe, row) in enumerate(zip(sents, ends, plan)):
        if row["sfx_before"]:
            buf.append("[sighs]" if row["sfx_before"] == "sigh" else "[gasps]" if row["sfx_before"] == "gasp" else "[laughs]")
        if row["label"] != cur:
            buf.append(f"[{row['label']}]")
            cur = row["label"]
        buf.append(s)
        if row["pause_after"]:
            buf.append("[short pause]")
        if pe:
            lines.append(" ".join(buf)); buf = []
    if buf:
        lines.append(" ".join(buf))
    if sounds:
        lines = [re.sub(r"(\[laughs\])\s*[,.!]*", r"\1 ", _LAUGH.sub("[laughs]", l)).strip() for l in lines]
    return "\n".join(lines), [dict(sentence=s, **r) for s, r in zip(sents, plan)]
