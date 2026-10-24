"""iPhone / macOS-style audio player for Streamlit (self-contained HTML, no external files)."""
import base64
import html as _html
import hashlib

import streamlit as st

try:
    import streamlit.components.v1 as components
except Exception:  # pragma: no cover
    components = None

_PLAYER = r"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{--blue:#007AFF;--ink:#1c1c1e;--sub:#8e8e93;--track:rgba(120,120,128,.20)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;background:transparent;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','SF Pro Display','Inter','Segoe UI',Roboto,sans-serif;color:var(--ink);-webkit-font-smoothing:antialiased}
.card{margin:2px;padding:14px 16px 12px;border-radius:22px;background:rgba(255,255,255,.82);-webkit-backdrop-filter:saturate(180%) blur(20px);backdrop-filter:saturate(180%) blur(20px);
 box-shadow:0 0 0 .5px rgba(0,0,0,.06),0 8px 28px rgba(0,0,0,.08)}
.top{display:flex;align-items:center;gap:10px;margin-bottom:10px}
.art{width:44px;height:44px;border-radius:11px;flex:none;display:flex;align-items:center;justify-content:center;
 background:linear-gradient(135deg,#ff9f0a,#ff375f 55%,#bf5af2);box-shadow:0 4px 12px rgba(255,55,95,.35)}
.art svg{width:22px;height:22px;fill:#fff}
.meta{min-width:0;flex:1}.t{font-size:15px;font-weight:600;letter-spacing:-.2px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.s{font-size:12.5px;color:var(--sub);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin-top:1px}
.speed{border:0;background:rgba(120,120,128,.16);color:var(--ink);font:600 12.5px -apple-system,'SF Pro Text','Inter',sans-serif;padding:6px 11px;border-radius:999px;cursor:pointer;min-width:46px}
.speed:active{transform:scale(.95)}
.scrub{position:relative;height:22px;display:flex;align-items:center;cursor:pointer;touch-action:none}
.rail{position:relative;width:100%;height:5px;border-radius:99px;background:var(--track);transition:height .18s ease}
.fill{position:absolute;left:0;top:0;bottom:0;width:0;border-radius:99px;background:var(--ink)}
.knob{position:absolute;top:50%;width:0;height:0;border-radius:50%;background:#fff;left:0;transform:translate(-50%,-50%);
 box-shadow:0 1px 4px rgba(0,0,0,.35),0 0 0 .5px rgba(0,0,0,.08);transition:width .18s ease,height .18s ease}
.scrub:hover .rail,.scrub.drag .rail{height:9px}
.scrub:hover .knob,.scrub.drag .knob{width:20px;height:20px}
.scrub.drag .knob{width:24px;height:24px}
.time{display:flex;justify-content:space-between;font-size:11.5px;color:var(--sub);font-variant-numeric:tabular-nums;margin-top:2px;padding:0 1px}
.ctl{display:flex;align-items:center;justify-content:center;gap:30px;margin-top:6px}
.b{border:0;background:none;padding:0;cursor:pointer;color:var(--ink);display:flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:50%;transition:transform .12s ease,opacity .12s}
.b:active{transform:scale(.88);opacity:.6}.b svg{width:30px;height:30px;fill:currentColor}
.play{width:62px;height:62px;background:var(--ink);color:#fff;box-shadow:0 6px 16px rgba(0,0,0,.25)}
.play svg{width:28px;height:28px}
.sk{position:relative}.sk span{position:absolute;font:700 9px -apple-system,'Inter',sans-serif;top:50%;left:50%;transform:translate(-50%,-38%)}
/* compact (voice preview inside the sheet) */
.compact .card{padding:10px 12px;border-radius:16px;display:flex;align-items:center;gap:10px}
.compact .top,.compact .ctl .sk,.compact .speed,.compact .time{display:none}
.compact .ctl{margin:0;order:-1}.compact .play{width:38px;height:38px;box-shadow:none}.compact .play svg{width:16px;height:16px}
.compact .scrub{flex:1}.compact .ctime{display:block}
.ctime{display:none;font-size:11.5px;color:var(--sub);font-variant-numeric:tabular-nums;min-width:34px;text-align:right}
@media(prefers-color-scheme:dark){:root{--ink:#f2f2f7}.card{background:rgba(44,44,46,.86)}.play{background:#f2f2f7;color:#1c1c1e}}
</style></head><body class="__MODE__"><div class="card">
<div class="top"><div class="art"><svg viewBox="0 0 24 24"><path d="M12 14a3 3 0 0 0 3-3V6a3 3 0 0 0-6 0v5a3 3 0 0 0 3 3zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.92V21h2v-3.08A7 7 0 0 0 19 11z"/></svg></div>
<div class="meta"><div class="t">__TITLE__</div><div class="s">__SUB__</div></div><button class="speed" id="sp" aria-label="Playback speed">1×</button></div>
<div class="scrub" id="sc"><div class="rail"><div class="fill" id="fl"></div><div class="knob" id="kn"></div></div></div>
<div class="time"><span id="cu">0:00</span><span id="rm">-0:00</span></div>
<div class="ctl">
<button class="b sk" id="bk" aria-label="Back 15 seconds"><svg viewBox="0 0 24 24"><path d="M12 5V2L7 6l5 4V7a6 6 0 1 1-6 6H4a8 8 0 1 0 8-8z"/></svg><span>15</span></button>
<button class="b play" id="pl" aria-label="Play"><svg id="ic" viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg></button>
<button class="b sk" id="fw" aria-label="Forward 15 seconds"><svg viewBox="0 0 24 24"><path d="M12 5V2l5 4-5 4V7a6 6 0 1 0 6 6h2a8 8 0 1 1-8-8z"/></svg><span>15</span></button>
</div><span class="ctime" id="ct">0:00</span></div>
<audio id="au" preload="auto" src="data:__MIME__;base64,__B64__"></audio>
<script>
const au=document.getElementById('au'),pl=document.getElementById('pl'),ic=document.getElementById('ic'),fl=document.getElementById('fl'),kn=document.getElementById('kn'),
sc=document.getElementById('sc'),cu=document.getElementById('cu'),rm=document.getElementById('rm'),ct=document.getElementById('ct'),sp=document.getElementById('sp');
const PLAY='M8 5v14l11-7z',PAUSE='M6 5h4v14H6zm8 0h4v14h-4z';
const f=s=>{s=Math.max(0,s|0);return (s/60|0)+':'+String(s%60).padStart(2,'0')};
let drag=false;
function ui(){const d=au.duration||0,t=au.currentTime||0,p=d?t/d*100:0;fl.style.width=p+'%';kn.style.left=p+'%';
 cu.textContent=f(t);rm.textContent='-'+f(d-t);ct.textContent=f(d-t);}
function setPlaying(on){ic.innerHTML='<path d="'+(on?PAUSE:PLAY)+'"/>';pl.setAttribute('aria-label',on?'Pause':'Play')}
pl.onclick=()=>{au.paused?au.play().catch(()=>{}):au.pause()};
au.onplay=()=>setPlaying(true);au.onpause=()=>setPlaying(false);au.onended=()=>{setPlaying(false);au.currentTime=0;ui()};
au.ontimeupdate=()=>{if(!drag)ui()};au.onloadedmetadata=ui;au.ondurationchange=ui;
document.getElementById('bk').onclick=()=>{au.currentTime=Math.max(0,au.currentTime-15)};
document.getElementById('fw').onclick=()=>{au.currentTime=Math.min(au.duration||0,au.currentTime+15)};
const rates=[1,1.25,1.5,2,0.75];let ri=0;
sp.onclick=()=>{ri=(ri+1)%rates.length;au.playbackRate=rates[ri];sp.textContent=rates[ri]+'×'};
function seek(e){const r=sc.getBoundingClientRect(),x=(e.touches?e.touches[0].clientX:e.clientX),p=Math.min(1,Math.max(0,(x-r.left)/r.width));
 if(au.duration)au.currentTime=p*au.duration;fl.style.width=p*100+'%';kn.style.left=p*100+'%';}
sc.addEventListener('pointerdown',e=>{drag=true;sc.classList.add('drag');sc.setPointerCapture(e.pointerId);seek(e)});
sc.addEventListener('pointermove',e=>{if(drag)seek(e)});
const end=()=>{drag=false;sc.classList.remove('drag')};sc.addEventListener('pointerup',end);sc.addEventListener('pointercancel',end);
document.addEventListener('keydown',e=>{if(e.code==='Space'){e.preventDefault();pl.click()}});
if(__AUTOPLAY__){au.play().catch(()=>{})}
</script></body></html>"""


def _fallback(audio_bytes, fmt, autoplay):
    st.audio(audio_bytes, format=fmt, autoplay=autoplay)


def player(audio_bytes, title="Voiceover", subtitle="", fmt="audio/mp3", autoplay=False, compact=False):
    """Render an iOS-style player. Falls back to the normal Streamlit player if anything goes wrong."""
    if not audio_bytes:
        return
    if components is None:
        return _fallback(audio_bytes, fmt, autoplay)
    try:
        mime = "audio/mpeg" if fmt in ("audio/mp3", "audio/mpeg") else fmt
        doc = (_PLAYER.replace("__MODE__", "compact" if compact else "full")
               .replace("__TITLE__", _html.escape(str(title))[:80])
               .replace("__SUB__", _html.escape(str(subtitle))[:90])
               .replace("__MIME__", mime)
               .replace("__AUTOPLAY__", "true" if autoplay else "false")
               .replace("__B64__", base64.b64encode(audio_bytes).decode("ascii")))
        components.html(doc, height=70 if compact else 214, scrolling=False)
    except Exception:
        _fallback(audio_bytes, fmt, autoplay)
