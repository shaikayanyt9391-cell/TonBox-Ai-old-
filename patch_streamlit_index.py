#!/usr/bin/env python3
"""Patch Streamlit\'s static index.html with complete SEO metadata, structured data,
loading splash screen, and search-crawler fallback content.

Safe to run during docker build and on container startup.
"""
import os
import sys
import re

MARK = "tb-seo-v2"

SEO_HEAD = """<!-- tb-seo-v2 -->
<title>Free AI Text to Speech in 30+ Languages | TonBox AI Voice Studio</title>
<meta name="description" content="Free online text to speech studio with neural voices in 30+ languages. Turn scripts into natural voiceovers, fine-tune speed and pitch, and download MP3 audio. Free with no signup.">
<meta name="keywords" content="free text to speech, ai voice generator, text to speech online, free tts, hindi text to speech, ai voiceover, text to speech mp3">
<meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1, max-video-preview:-1">
<link rel="canonical" href="https://tonboxai.online/text-to-speech/">

<!-- Verification & Ads -->
<meta name="google-site-verification" content="UTDo-VJnacbTDuICW4_xP--LEEY03OB2OIW64Hiw5uk">
<meta name="google-adsense-account" content="ca-pub-9661156632839522">

<!-- Open Graph / Facebook -->
<meta property="og:site_name" content="TonBox AI">
<meta property="og:type" content="website">
<meta property="og:url" content="https://tonboxai.online/text-to-speech/">
<meta property="og:title" content="Free AI Text to Speech in 30+ Languages | TonBox AI Voice Studio">
<meta property="og:description" content="Free online text to speech studio with neural voices in 30+ languages. Convert scripts into natural voiceovers, fine-tune speed and pitch, and download MP3 audio.">
<meta property="og:image" content="https://tonboxai.online/assets/og-image.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">

<!-- Twitter Cards -->
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="Free AI Text to Speech in 30+ Languages | TonBox AI Voice Studio">
<meta name="twitter:description" content="Free online text to speech studio with neural voices in 30+ languages. Convert scripts into natural voiceovers, fine-tune speed and pitch, and download MP3 audio.">
<meta name="twitter:image" content="https://tonboxai.online/assets/og-image.png">

<!-- Structured Data -->
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "WebApplication",
      "name": "TonBox AI Text to Speech Studio",
      "url": "https://tonboxai.online/text-to-speech/",
      "applicationCategory": "MultimediaApplication",
      "operatingSystem": "Any (web browser)",
      "description": "Free online text to speech studio with neural voices in 30+ languages. Paste your script, choose a voice, adjust speed and pitch, and download an MP3. No account needed.",
      "offers": {
        "@type": "Offer",
        "price": "0",
        "priceCurrency": "USD"
      },
      "publisher": {
        "@type": "Organization",
        "name": "TonBox AI",
        "url": "https://tonboxai.online/"
      }
    },
    {
      "@type": "BreadcrumbList",
      "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Home", "item": "https://tonboxai.online/"},
        {"@type": "ListItem", "position": 2, "name": "Text to Speech Studio", "item": "https://tonboxai.online/text-to-speech/"}
      ]
    },
    {
      "@type": "FAQPage",
      "mainEntity": [
        {
          "@type": "Question",
          "name": "Is TonBox AI Text to Speech free to use?",
          "acceptedAnswer": {"@type": "Answer", "text": "Yes, TonBox AI voice studio is 100% free with no subscription and no account needed. You can convert scripts up to 5,000 characters and download direct MP3 files."}
        },
        {
          "@type": "Question",
          "name": "Which languages and voices are supported in the studio?",
          "acceptedAnswer": {"@type": "Answer", "text": "The studio supports over 30 languages including English (US, UK, Indian, Australian), Hindi, Spanish, French, German, Japanese, Arabic, Bengali, Tamil, Telugu, and more."}
        },
        {
          "@type": "Question",
          "name": "Can I use generated MP3 audio for YouTube Shorts and commercial projects?",
          "acceptedAnswer": {"@type": "Answer", "text": "Yes, you can freely use your generated voiceovers in YouTube Shorts, Instagram Reels, audiobooks, educational lessons, and commercial videos."}
        }
      ]
    }
  ]
}
</script>

<style id="tb-splash-css">
#tb-splash{position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;background:radial-gradient(circle at 50% 45%, #141624 0%, #090a0f 75%);color:#fff;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;transition:opacity .45s cubic-bezier(.16,1,.3,1),visibility .45s ease}
#tb-splash.out{opacity:0;visibility:hidden;pointer-events:none;transform:scale(0.985)}
.tbs-box{display:flex;flex-direction:column;align-items:center;text-align:center;padding:40px;max-width:380px}
.tbs-badge{position:relative;width:76px;height:76px;border-radius:20px;background:linear-gradient(145deg, #181a24, #0f1017);border:1px solid rgba(255,255,255,0.08);box-shadow:0 16px 40px -10px rgba(0,0,0,0.6),0 0 24px rgba(99,102,241,0.15);display:flex;align-items:center;justify-content:center;margin-bottom:22px}
.tbs-badge::after{content:"";position:absolute;inset:-2px;border-radius:22px;background:linear-gradient(135deg, rgba(99,102,241,0.4), transparent 60%);z-index:-1;opacity:0.6}
.tbs-badge svg{width:40px;height:40px;display:block}
.tbs-title{font-size:20px;font-weight:700;letter-spacing:-0.02em;color:#ffffff;margin-bottom:6px;display:flex;align-items:center;gap:6px}
.tbs-title .tbs-tag{font-size:11px;font-weight:600;letter-spacing:0.04em;text-transform:uppercase;color:#a5b4fc;background:rgba(99,102,241,0.15);border:1px solid rgba(99,102,241,0.3);padding:2px 7px;border-radius:6px}
.tbs-sub{font-size:13px;color:#81889c;margin-bottom:24px;font-weight:400;min-height:18px;transition:opacity .25s ease}
.tbs-eq{display:flex;align-items:center;gap:4px;height:28px;margin-bottom:22px}
.tbs-eq span{display:block;width:3.5px;height:100%;border-radius:3px;background:linear-gradient(to top, #6366f1, #a5b4fc);animation:tbs-wave 1.1s ease-in-out infinite alternate;transform-origin:center}
.tbs-eq span:nth-child(1){animation-delay:0.05s;height:35%}
.tbs-eq span:nth-child(2){animation-delay:0.25s;height:70%}
.tbs-eq span:nth-child(3){animation-delay:0.45s;height:45%}
.tbs-eq span:nth-child(4){animation-delay:0.15s;height:90%}
.tbs-eq span:nth-child(5){animation-delay:0.35s;height:100%}
.tbs-eq span:nth-child(6){animation-delay:0.55s;height:80%}
.tbs-eq span:nth-child(7){animation-delay:0.20s;height:55%}
.tbs-eq span:nth-child(8){animation-delay:0.40s;height:75%}
.tbs-eq span:nth-child(9){animation-delay:0.10s;height:40%}
@keyframes tbs-wave{0%{transform:scaleY(0.3);opacity:0.5}100%{transform:scaleY(1);opacity:1}}
.tbs-track{width:200px;height:4px;border-radius:99px;background:rgba(255,255,255,0.08);overflow:hidden;position:relative}
.tbs-bar{position:absolute;left:0;top:0;height:100%;width:8%;background:linear-gradient(90deg, #6366f1, #818cf8, #38bdf8);border-radius:99px;box-shadow:0 0 10px rgba(99,102,241,0.6);animation:tbs-progress 3.6s cubic-bezier(0.12,0.7,0.2,1) forwards;transition:width .25s ease}
@keyframes tbs-progress{0%{width:8%}30%{width:45%}60%{width:78%}100%{width:94%}}
@media (prefers-reduced-motion:reduce){.tbs-eq span{animation:none;transform:scaleY(0.7)}}

/* Semantic SEO fallback styling */
.tb-seo-crawler{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
noscript .tb-seo-noscript{display:block;max-width:800px;margin:30px auto;padding:24px;background:#fff;border-radius:12px;font-family:sans-serif;color:#111113;line-height:1.6}
noscript .tb-seo-noscript h1{font-size:26px;color:#2b2a7a;margin-top:0}
noscript .tb-seo-noscript a{color:#6a3df0;text-decoration:none;font-weight:bold}
</style>
"""

BODY_PREPEND = """<!-- Premium Studio Loading Splash -->
<div id="tb-splash" role="status" aria-label="Loading TonBox AI Studio">
  <div class="tbs-box">
    <div class="tbs-badge">
      <svg viewBox="0 0 48 48" fill="none" xmlns="http://www.w3.org/2000/svg">
        <rect x="4" y="16" width="5" height="16" rx="2.5" fill="#ffffff" fill-opacity="0.5"/>
        <rect x="13" y="10" width="5" height="28" rx="2.5" fill="#ffffff" fill-opacity="0.8"/>
        <rect x="22" y="5" width="5" height="38" rx="2.5" fill="#ffffff"/>
        <rect x="31" y="11" width="5" height="26" rx="2.5" fill="#ffffff" fill-opacity="0.8"/>
        <rect x="40" y="18" width="5" height="12" rx="2.5" fill="#ffffff" fill-opacity="0.5"/>
      </svg>
    </div>
    <div class="tbs-title">
      TonBox AI <span class="tbs-tag">Studio</span>
    </div>
    <div class="tbs-sub" id="tbs-status">Connecting neural speech engine...</div>
    <div class="tbs-eq" aria-hidden="true">
      <span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span>
    </div>
    <div class="tbs-track" aria-hidden="true">
      <div class="tbs-bar" id="tbs-bar"></div>
    </div>
  </div>
</div>

<script>(function(){
var s=document.getElementById('tb-splash');if(!s)return;
var msgs=["Connecting neural speech engine...","Loading 30+ language voices...","Calibrating audio workspace..."];
var idx=0,el=document.getElementById('tbs-status');
var msgIv=setInterval(function(){
  idx=(idx+1)%msgs.length;
  if(el){el.style.opacity='0';setTimeout(function(){el.textContent=msgs[idx];el.style.opacity='1';},140);}
},1100);

var t0=Date.now(),done=false,bar=document.getElementById('tbs-bar');
function hide(){
  if(done)return;done=true;clearInterval(msgIv);
  if(el)el.textContent="Ready";
  setTimeout(function(){
    if(bar){bar.style.animation='none';bar.style.width='100%';}
    setTimeout(function(){
      s.className='out';
      setTimeout(function(){s.parentNode&&s.parentNode.removeChild(s)},500);
    },160);
  },Math.max(0,400-(Date.now()-t0)));
}
var iv=setInterval(function(){
  var c=document.querySelector('[data-testid="stMainBlockContainer"], .block-container');
  if(c&&c.children.length&&c.innerText&&c.innerText.length>20){clearInterval(iv);hide();}
},120);
setTimeout(function(){clearInterval(iv);hide();},3800);
})();</script>


<!-- Semantic content for search crawlers -->
<div class="tb-seo-crawler" role="region" aria-label="About TonBox AI Voice Studio">
  <h1>Free AI Text to Speech & Free Text to Voice Studio (ElevenLabs Alternative)</h1>
  <p>TonBox AI is a free online voice studio that converts text into natural, lifelike speech in 30+ languages without registration.</p>
  <h2>Key Features</h2>
  <ul>
    <li>Free neural voice synthesis in 30+ languages including English, Hindi, Spanish, French, German, and Japanese.</li>
    <li>Dedicated Indian voices: Madhur, Swara, Neerja, and Prabhat.</li>
    <li>Fine-tune audio with customizable speed and pitch adjustments.</li>
    <li>Up to 5,000 characters per conversion with direct MP3 audio download.</li>
  </ul>
  <nav>
    <a href="https://tonboxai.online/">TonBox AI Home</a>
    <a href="https://tonboxai.online/languages/">Supported Languages</a>
    <a href="https://tonboxai.online/free-hindi-text-to-speech/">Free Hindi Text to Speech</a>
    <a href="https://tonboxai.online/free-elevenlabs-alternative/">Free ElevenLabs Alternative (Text to Voice)</a>
    <a href="https://tonboxai.online/blog/">Voiceover Tutorials and Guides</a>
  </nav>
</div>
"""

NOSCRIPT_CONTENT = """<noscript>
  <div class="tb-seo-noscript">
    <h1>Free AI Text to Speech Online Studio | TonBox AI</h1>
    <p>TonBox AI is a 100% free online voice generator. Paste any script, pick a neural voice in your language, adjust pitch and speed, and download your MP3 voiceover instantly with zero sign-up required.</p>
    <h2>Supported Neural Languages & Accents</h2>
    <p>Explore over 30+ languages including English (US, UK, India, Australia), Hindi (Madhur and Swara), Spanish, French, German, Italian, Portuguese, Arabic, Japanese, Korean, Tamil, Telugu, and Bengali.</p>
    <h2>Navigation & Resources</h2>
    <ul>
      <li><a href="https://tonboxai.online/">TonBox AI Home</a></li>
      <li><a href="https://tonboxai.online/languages/">View 30+ Supported Languages</a></li>
      <li><a href="https://tonboxai.online/free-hindi-text-to-speech/">Hindi Text to Speech Studio</a></li>
      <li><a href="https://tonboxai.online/blog/">Read Script Writing & Voiceover Guides</a></li>
    </ul>
  </div>
</noscript>
"""

def find_index():
    try:
        import streamlit
        return os.path.join(os.path.dirname(streamlit.__file__), "static", "index.html")
    except Exception as e:
        print("streamlit not importable:", e)
        return None

def main():
    path = sys.argv[1] if len(sys.argv) > 1 else find_index()
    if not path or not os.path.exists(path):
        print("index.html not found, skipping patch")
        return 0

    with open(path, "r", encoding="utf-8") as f:
        src = f.read()

    if MARK in src:
        print("Index already patched with", MARK)
        return 0

    # 1. Clean out old splash mark or previous title
    src = re.sub(r"<title>[^<]*</title>", "", src)
    src = re.sub(r"<!-- tb-splash[^\>]*-->", "", src)
    src = re.sub(r'<style id="tb-splash-css">.*?</style>', '', src, flags=re.DOTALL)

    # 2. Inject SEO Head block
    if "</head>" in src:
        src = src.replace("</head>", SEO_HEAD + "</head>", 1)
    else:
        print("Could not find </head> in index.html")
        return 1

    # 3. Replace noscript tag
    if "<noscript>" in src:
        src = re.sub(r"<noscript>.*?</noscript>", NOSCRIPT_CONTENT, src, flags=re.DOTALL)
    else:
        src = src.replace("<body>", "<body>" + NOSCRIPT_CONTENT, 1)

    # 4. Inject Body Prepend before <div id="root">
    if '<div id="root">' in src:
        src = src.replace('<div id="root">', BODY_PREPEND + '<div id="root">', 1)
    else:
        print("Could not find <div id=\'root\'> in index.html")
        return 1

    with open(path, "w", encoding="utf-8") as f:
        f.write(src)

    print("Successfully patched", path, "with full SEO and splash screen.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
