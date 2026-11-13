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
#tb-splash{position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;background:#f2f2f7;transition:opacity .4s ease,visibility .4s}
#tb-splash.out{opacity:0;visibility:hidden;pointer-events:none}
#tb-splash .in{display:flex;flex-direction:column;align-items:center;gap:16px;transform:translateY(-4vh);font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif}
#tb-splash .lg{position:relative;width:72px;height:72px;border-radius:50%;background:#2b2a7a}
#tb-splash .lg::before{content:"";position:absolute;inset:-7px;border-radius:50%;background:conic-gradient(from 0deg,#6a3df0,#22d3ee,#ff6bd6,#6a3df0);-webkit-mask:radial-gradient(farthest-side,transparent calc(100% - 4px),#000 calc(100% - 3px));mask:radial-gradient(farthest-side,transparent calc(100% - 4px),#000 calc(100% - 3px));animation:tbs-spin 1.4s linear infinite}
#tb-splash .lg img{position:relative;display:block;width:100%;height:100%;border-radius:50%}
#tb-splash .nm{font-weight:800;font-size:19px;letter-spacing:-.02em;color:#111113}
#tb-splash .wv{display:flex;align-items:center;gap:5px;height:24px}
#tb-splash .wv b{display:block;width:4px;height:100%;border-radius:4px;background:#6a3df0;animation:tbs-wave 1s ease-in-out infinite}
#tb-splash .wv b:nth-child(2){animation-delay:.12s}#tb-splash .wv b:nth-child(3){animation-delay:.24s}#tb-splash .wv b:nth-child(4){animation-delay:.36s}#tb-splash .wv b:nth-child(5){animation-delay:.48s}
#tb-splash .br{width:150px;height:4px;border-radius:4px;background:rgba(17,17,19,.1);overflow:hidden}
#tb-splash .br span{display:block;height:100%;width:6%;border-radius:4px;background:#111113;animation:tbs-fill 3.2s cubic-bezier(.1,.7,.2,1) forwards;transition:width .25s ease}
@keyframes tbs-spin{to{transform:rotate(360deg)}}
@keyframes tbs-wave{0%,100%{transform:scaleY(.25)}50%{transform:scaleY(1)}}
@keyframes tbs-fill{from{width:6%}to{width:92%}}
@media (prefers-reduced-motion:reduce){#tb-splash .lg::before,#tb-splash .wv b{animation:none}}

/* Semantic SEO fallback styling */
.tb-seo-crawler{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0,0,0,0);white-space:nowrap;border:0}
noscript .tb-seo-noscript{display:block;max-width:800px;margin:30px auto;padding:24px;background:#fff;border-radius:12px;font-family:sans-serif;color:#111113;line-height:1.6}
noscript .tb-seo-noscript h1{font-size:26px;color:#2b2a7a;margin-top:0}
noscript .tb-seo-noscript a{color:#6a3df0;text-decoration:none;font-weight:bold}
</style>
"""

BODY_PREPEND = """<!-- Loading splash -->
<div id="tb-splash" role="status" aria-label="Loading TonBox AI Voice Studio"><div class="in">
<div class="lg"><img src="/text-to-speech/app/static/tb-logo.png" alt="TonBox AI logo" width="72" height="72" onerror="this.style.display=\'none\'"></div>
<div class="nm">TonBox AI Voice Studio</div><div class="wv" aria-hidden="true"><b></b><b></b><b></b><b></b><b></b></div>
<div class="br" aria-hidden="true"><span></span></div></div></div>

<script>(function(){
var s=document.getElementById('tb-splash');if(!s)return;
var t0=Date.now(),done=false,bar=s.querySelector('.br span');
function hide(){if(done)return;done=true;
  setTimeout(function(){bar.style.animation='none';bar.style.width='100%';
    setTimeout(function(){s.className='out';setTimeout(function(){s.parentNode&&s.parentNode.removeChild(s)},500)},160)},Math.max(0,500-(Date.now()-t0)));}
var iv=setInterval(function(){
  var c=document.querySelector('[data-testid="stMainBlockContainer"], .block-container');
  if(c&&c.children.length&&c.innerText&&c.innerText.length>20){clearInterval(iv);hide();}
},120);
setTimeout(function(){clearInterval(iv);hide();},3500);
})();</script>

<!-- Semantic content for search crawlers -->
<div class="tb-seo-crawler" role="region" aria-label="About TonBox AI Voice Studio">
  <h1>Free AI Text to Speech Online Studio</h1>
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
