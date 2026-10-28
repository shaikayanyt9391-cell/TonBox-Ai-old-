#!/usr/bin/env python3
"""Add a TonBox AI loading screen to Streamlit's own index.html.

Streamlit shows a blank page until its JavaScript starts and the Python script has run.
This puts a splash in the HTML itself, so it is visible immediately. It goes away as soon
as the app has drawn content, and in any case after 3.5 seconds.

Safe to run many times. If Streamlit's index.html looks different from what we expect,
it does nothing and the app works as before.
"""
import os
import sys

MARK = "tb-splash-v1"

CSS = """<style id="tb-splash-css">
#tb-splash{position:fixed;inset:0;z-index:2147483647;display:flex;align-items:center;justify-content:center;background:#f2f2f7;transition:opacity .4s ease,visibility .4s}
#tb-splash.out{opacity:0;visibility:hidden}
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
</style>"""

HTML = """<div id="tb-splash" role="status" aria-label="Loading TonBox AI"><div class="in">
<div class="lg"><img src="/text-to-speech/app/static/tb-logo.png" alt="" width="72" height="72" onerror="this.style.display='none'"></div>
<div class="nm">TonBox AI</div><div class="wv" aria-hidden="true"><b></b><b></b><b></b><b></b><b></b></div>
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
})();</script>"""


def find_index():
    try:
        import streamlit
    except Exception as e:  # pragma: no cover
        print("streamlit not importable:", e)
        return None
    return os.path.join(os.path.dirname(streamlit.__file__), "static", "index.html")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else find_index()
    if not path or not os.path.exists(path):
        print("index.html not found, skipping splash")
        return 0
    src = open(path, encoding="utf-8").read()
    if MARK in src or "tb-splash" in src:
        print("splash already present")
        return 0
    if "</head>" not in src or '<div id="root">' not in src:
        print("unexpected index.html layout, skipping splash")
        return 0
    src = src.replace("</head>", f"<!-- {MARK} -->{CSS}</head>", 1)
    src = src.replace('<div id="root">', HTML + '<div id="root">', 1)
    open(path, "w", encoding="utf-8").write(src)
    print("splash added to", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
