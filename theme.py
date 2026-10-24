"""TonBox AI visual theme: premium glass UI, animated background, inline SVG icons.

Usage in app.py:
    import theme
    theme.inject()                      # once, after st.set_page_config
    theme.logo_html(size=40)            # animated logo (served from assets/logo.png)
    theme.icon("mic")                   # inline SVG icon
"""
import base64
import os

import streamlit as st

_HERE = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(_HERE, "assets", "logo.png")

# fallback monogram if assets/logo.png is missing
_FALLBACK = (
    "data:image/svg+xml;base64,"
    + base64.b64encode(
        b"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'>"
        b"<defs><linearGradient id='g' x1='0' y1='0' x2='1' y2='1'>"
        b"<stop offset='0' stop-color='#6d5efc'/><stop offset='1' stop-color='#22d3ee'/></linearGradient></defs>"
        b"<rect width='64' height='64' rx='18' fill='url(#g)'/>"
        b"<text x='32' y='42' font-size='30' font-weight='800' text-anchor='middle' fill='white' "
        b"font-family='Arial'>T</text></svg>"
    ).decode()
)


@st.cache_data(show_spinner=False)
def logo_src() -> str:
    try:
        try:
            import io
            from PIL import Image
            im = Image.open(LOGO_PATH).convert("RGBA")
            im.thumbnail((128, 128))
            buf = io.BytesIO()
            im.save(buf, format="PNG", optimize=True)
            data = buf.getvalue()
        except Exception:
            with open(LOGO_PATH, "rb") as f:
                data = f.read()
        return "data:image/png;base64," + base64.b64encode(data).decode()
    except Exception:
        return _FALLBACK


_ICONS = {
    "home": '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h5v-6h4v6h5V10"/>',
    "mic": '<rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v4M8 22h8"/>',
    "download": '<path d="M12 3v12M7 10l5 5 5-5M4 20h16"/>',
    "history": '<path d="M3 12a9 9 0 1 0 3-6.7L3 8M3 3v5h5"/><path d="M12 7v5l3 2"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6M12 7.5v.01"/>',
    "zap": '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    "cookie": '<circle cx="12" cy="12" r="9"/><path d="M8.5 9h.01M15 8h.01M9 15h.01M14 14.5h.01M12 12h.01"/>',
    "globe": '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>',
    "music": '<path d="M9 18V5l11-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="17" cy="16" r="3"/>',
    "image": '<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.5"/><path d="M21 16l-5-5-8 9"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
    "sparkles": '<path d="M12 3l1.8 4.7L18.5 9.5l-4.7 1.8L12 16l-1.8-4.7L5.5 9.5l4.7-1.8z"/><path d="M19 15l.8 2 2 .8-2 .8-.8 2-.8-2-2-.8 2-.8z"/>',
    "video": '<rect x="3" y="5" width="18" height="14" rx="3"/><path d="M10 9l5 3-5 3z"/>',
}


def icon(name: str, size: int = 20, stroke: str = "currentColor", width: float = 1.9) -> str:
    body = _ICONS.get(name, _ICONS["sparkles"])
    return (
        f'<svg class="ic" width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round" '
        f'aria-hidden="true">{body}</svg>'
    )


def logo_html(size: int = 40) -> str:
    return (
        f'<span class="logo-ring" style="width:{size + 8}px;height:{size + 8}px;">'
        f'<img src="{logo_src()}" width="{size}" height="{size}" alt="TonBox AI logo"/></span>'
    )


def section_title(icon_name: str, text: str, sub: str = "") -> str:
    sub_html = f'<div class="sec-sub">{sub}</div>' if sub else ""
    return (
        f'<div class="sec-title"><span class="sec-ic">{icon(icon_name, 22)}</span>'
        f'<div><div class="sec-h">{text}</div>{sub_html}</div></div>'
    )


def header_html(title: str, cookie_active: bool) -> str:
    cookie = (
        f'<span class="pill"><span class="dot"></span>{icon("cookie", 14)} Cookie mode</span>'
        if cookie_active
        else f'<span class="pill">{icon("globe", 14)} Guest mode</span>'
    )
    return (
        '<div class="top-header">'
        f'<div class="th-left">{logo_html(38)}<div class="th-title">{title}</div></div>'
        f'<div class="th-right"><span class="pill">{icon("zap", 14)} Neural core</span>{cookie}</div>'
        '</div>'
    )


def feature_cards() -> str:
    cards = [
        ("mic", "Voice Studio", "Hindi, Telugu and English neural voices with pace, pitch and emotion control."),
        ("video", "HD Video Downloader", "YouTube videos and Shorts, plus Instagram Reels, as MP4 when available."),
        ("music", "MP3 Extractor", "Pull clean audio from a video link in one tap."),
        ("image", "Thumbnails & DP", "Save thumbnails and profile pictures in full size."),
    ]
    items = "".join(
        f'<div class="fcard" style="animation-delay:{i * 0.08:.2f}s">'
        f'<div class="fcard-ic">{icon(n, 24)}</div><div class="fcard-h">{h}</div><div class="fcard-p">{p}</div></div>'
        for i, (n, h, p) in enumerate(cards)
    )
    return f'<div class="fgrid">{items}</div>'


def hero_badge(text: str) -> str:
    return f'<span class="hero-badge">{icon("sparkles", 14)} {text}</span>'


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root{
  --brand:#6a3df0; --brand2:#6a3df0; --brand3:#6a3df0;
  --ink:#111113; --muted:#6e6e78; --line:rgba(17,17,19,.09);
  --glass:#ffffff; --shadow:0 24px 60px rgba(17,17,19,.08);
  --grad:linear-gradient(135deg,#111113 0%,#111113 100%);
}

html, body, [class*="css"], .stApp{
  font-family:'Plus Jakarta Sans',-apple-system,sans-serif !important;
  color:var(--ink) !important;
}
.stApp{
  background:#e9e9ed !important;
  background-attachment:fixed !important;
}

/* Hide Streamlit Status / Stop / Running Button */
[data-testid="stStatusWidget"],
button[title="Stop running"],
[data-testid="stHeader"] .stStatusWidget,
.stStatusWidget {
  display: none !important;
  visibility: hidden !important;
}

[data-testid="stHeader"]{ background:transparent !important; }
#MainMenu, footer{ visibility:hidden; }
[data-testid="stMainBlockContainer"], .block-container{ padding-top:2.2rem !important; max-width:1180px; }

[data-testid="stElementContainer"]{ opacity: 1 !important; }

.ic{ vertical-align:-0.18em; flex-shrink:0; }

/* ---------- sidebar ---------- */
section[data-testid="stSidebar"]{
  width:84px !important; min-width:84px !important; max-width:84px !important;
  background:rgba(255,255,255,.78) !important; backdrop-filter:blur(14px);
  border-right:1px solid var(--line) !important;
}
section[data-testid="stSidebar"] > div:first-child{ padding:18px 10px !important; background:transparent !important; }
.side-logo{ display:flex; justify-content:center; margin-bottom:18px; }

section[data-testid="stSidebar"] div.stButton > button{
  width:100% !important; height:50px; padding:0 !important; margin-bottom:6px !important;
  border-radius:15px !important; background:#fff !important; color:#475569 !important;
  border:1px solid var(--line) !important; box-shadow:0 2px 6px rgba(15,23,42,.04) !important;
  transition:transform .2s ease, box-shadow .2s ease, background .2s ease, color .2s ease !important;
}
/* ONLY hide paragraph inside sidebar icon buttons */
section[data-testid="stSidebar"] div.stButton > button p{ display:none !important; }
section[data-testid="stSidebar"] div.stButton > button span[data-testid="stIconMaterial"],
section[data-testid="stSidebar"] div.stButton > button [data-testid="stIconMaterial"]{ font-size:24px !important; margin:0 !important; }
section[data-testid="stSidebar"] div.stButton > button:hover{
  transform:translateY(-2px) scale(1.04); color:var(--brand) !important;
  box-shadow:0 8px 18px rgba(109,94,252,.25) !important;
}
section[data-testid="stSidebar"] button[kind="primary"],
section[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]{
  background:var(--grad) !important; color:#fff !important; border-color:transparent !important;
  box-shadow:0 8px 20px rgba(109,94,252,.38) !important;
}

/* ---------- logo ---------- */
.logo-ring{
  position:relative; display:inline-flex; align-items:center; justify-content:center; border-radius:50%;
  background:conic-gradient(from 0deg,#6d5efc,#22d3ee,#ff6bd6,#6d5efc); padding:3px; animation:spin 8s linear infinite;
}
.logo-ring img{ border-radius:50%; background:#fff; display:block; animation:spinBack 8s linear infinite; object-fit:cover; }
@keyframes spin{ to{transform:rotate(360deg)} }
@keyframes spinBack{ to{transform:rotate(-360deg)} }

/* ---------- header ---------- */
.top-header{
  display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:12px;
  padding:14px 18px; margin-bottom:26px; border-radius:20px;
  background:var(--glass); backdrop-filter:blur(14px); border:1px solid var(--line); box-shadow:var(--shadow);
}
.th-left{ display:flex; align-items:center; gap:12px; }
.th-title{ font-size:20px; font-weight:800; letter-spacing:-.3px; }
.th-right{ display:flex; gap:8px; align-items:center; flex-wrap:wrap; }
.pill, .badge-pill{
  display:inline-flex; align-items:center; gap:6px; background:#fff; border:1px solid var(--line);
  padding:6px 12px; border-radius:999px; font-size:11.5px; font-weight:700; color:#475569;
  box-shadow:0 1px 3px rgba(15,23,42,.04);
}
.pill .dot{ width:7px; height:7px; border-radius:50%; background:#22c55e; box-shadow:0 0 0 0 rgba(34,197,94,.6); animation:pulse 1.8s infinite; }
@keyframes pulse{ 70%{box-shadow:0 0 0 8px rgba(34,197,94,0)} 100%{box-shadow:0 0 0 0 rgba(34,197,94,0)} }

/* ---------- headings ---------- */
h1{
  font-weight:800 !important; letter-spacing:-1px !important; line-height:1.12 !important;
  background:linear-gradient(110deg,#0b1020 20%,#6d5efc 50%,#22b8d3 80%); background-size:220% auto;
  -webkit-background-clip:text; background-clip:text; -webkit-text-fill-color:transparent;
}
h2,h3,h4{ font-weight:800 !important; letter-spacing:-.4px !important; }
.hero-badge{
  display:inline-flex; align-items:center; gap:6px; padding:6px 14px; border-radius:999px; font-size:12px; font-weight:700;
  color:#5b4bf0; background:rgba(109,94,252,.10); border:1px solid rgba(109,94,252,.25); margin-bottom:10px;
}
.sec-title{ display:flex; align-items:center; gap:12px; margin:4px 0 6px; }
.sec-ic{ width:42px; height:42px; display:inline-flex; align-items:center; justify-content:center; border-radius:13px;
  color:#fff; background:var(--grad); box-shadow:0 8px 18px rgba(109,94,252,.35); }
.sec-h{ font-size:22px; font-weight:800; letter-spacing:-.4px; }
.sec-sub{ font-size:13px; color:var(--muted); font-weight:500; }

/* ---------- main page buttons (ALWAYS VISIBLE TEXT) ---------- */
.main div.stButton > button {
  border-radius:14px !important;
  font-weight:700 !important;
  border:1px solid var(--line) !important;
  background:#fff !important;
  color:var(--ink) !important;
  padding:0.6rem 1.2rem !important;
  box-shadow:0 2px 8px rgba(15,23,42,.05) !important;
  transition:all 0.2s ease !important;
}
.main div.stButton > button p {
  display: inline-block !important;
  visibility: visible !important;
  opacity: 1 !important;
  font-size: 15px !important;
  font-weight: 700 !important;
  margin: 0 !important;
  color: inherit !important;
}

/* Home CTA 1: Launch Voice Studio */
.st-key-btn_launch_tts button {
  background: var(--grad) !important;
  border: none !important;
  box-shadow: 0 10px 24px rgba(17,17,19,.22) !important;
}
.st-key-btn_launch_tts button p,
.st-key-btn_launch_tts button span {
  color: #ffffff !important;
  font-weight: 800 !important;
  font-size: 16px !important;
}

/* Home CTA 2: Launch Video Downloader */
.st-key-btn_launch_dl button {
  background: #0f172a !important;
  border: none !important;
  box-shadow: 0 8px 20px rgba(15,23,42,.25) !important;
}
.st-key-btn_launch_dl button p,
.st-key-btn_launch_dl button span {
  color: #ffffff !important;
  font-weight: 800 !important;
  font-size: 16px !important;
}

.st-key-btn_gen_main button {
  background: var(--grad) !important;
  border: none !important;
  border-radius: 999px !important;
}
@media (max-width:720px){
  .stApp{ background:#f2f2f7 !important; font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Plus Jakarta Sans',sans-serif !important; }
  [data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div{ border-radius:16px !important; }
  .st-key-btn_gen_main button{ border-radius:16px !important; }
}
.st-key-btn_gen_main button p {
  color: #ffffff !important;
  font-weight: 700 !important;
}

/* ---------- inputs ---------- */
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div{
  border-radius:14px !important; background:#fff !important; border:1px solid var(--line) !important;
  transition:box-shadow .2s ease, border-color .2s ease;
}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within, [data-baseweb="select"] > div:focus-within{
  border-color:var(--brand) !important; box-shadow:0 0 0 4px rgba(106,61,240,.18) !important;
}
[data-testid="stTextInput"] input, textarea{ background:transparent !important; font-weight:500; }

/* tabs */
[data-baseweb="tab-list"]{ gap:6px; background:rgba(255,255,255,.7); padding:5px; border-radius:14px; border:1px solid var(--line); }
[data-baseweb="tab"]{ border-radius:10px !important; font-weight:700 !important; }
[data-baseweb="tab-highlight"]{ background:var(--grad) !important; border-radius:10px !important; opacity:.14; }
[data-baseweb="tab-border"]{ display:none !important; }

/* alerts, expanders, images */
[data-testid="stAlert"]{ border-radius:16px !important; border:1px solid var(--line) !important; box-shadow:var(--shadow); }
[data-testid="stExpander"]{ border-radius:16px !important; border:1px solid var(--line) !important; background:var(--glass); }
[data-testid="stImage"] img{ border-radius:16px; box-shadow:var(--shadow); }
[data-testid="stAudio"] audio, audio{ border-radius:14px; width:100%; }
[data-testid="stVerticalBlockBorderWrapper"]{ border-radius:18px !important; border-color:var(--line) !important; background:var(--glass); }

/* ---------- cards & boxes ---------- */
.fgrid{ display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:14px; margin:22px 0 8px; }
.fcard{
  position:relative; padding:20px 18px; border-radius:20px; background:var(--glass); backdrop-filter:blur(12px);
  border:1px solid var(--line); box-shadow:var(--shadow);
  transition:transform .25s ease, box-shadow .25s ease, border-color .25s ease;
}
.fcard:hover{ transform:translateY(-6px); border-color:rgba(109,94,252,.45); box-shadow:0 18px 38px rgba(109,94,252,.22); }
.fcard-ic{ width:48px; height:48px; border-radius:15px; display:flex; align-items:center; justify-content:center; color:#fff;
  background:var(--grad); box-shadow:0 8px 18px rgba(109,94,252,.35); margin-bottom:12px; }
.fcard:nth-child(2) .fcard-ic{ background:linear-gradient(135deg,#0ea5e9,#22d3ee); }
.fcard:nth-child(3) .fcard-ic{ background:linear-gradient(135deg,#ec4899,#ff6bd6); }
.fcard:nth-child(4) .fcard-ic{ background:linear-gradient(135deg,#f59e0b,#fb7185); }
.fcard-h{ font-size:15.5px; font-weight:800; margin-bottom:4px; }
.fcard-p{ font-size:13px; color:var(--muted); line-height:1.55; font-weight:500; }

.notice-box{
  background:var(--glass); border:1px solid var(--line); border-left:4px solid var(--brand); border-radius:16px;
  padding:16px 20px; margin:20px 0; font-size:13.5px; color:#334155; line-height:1.65; box-shadow:var(--shadow);
}
.action-box{ background:var(--glass); border:1px solid var(--line); border-radius:20px; padding:18px; margin-bottom:16px; box-shadow:var(--shadow); }
.status-badge{ display:inline-flex; align-items:center; gap:6px; padding:6px 14px; border-radius:999px; font-size:11.5px; font-weight:800; margin-bottom:12px; }
.status-active{ background:#dcfce7; color:#15803d; border:1px solid #86efac; }
.status-idle{ background:#f1f5f9; color:#64748b; border:1px solid #cbd5e1; }
.seo-keyword-grid{ background:var(--glass); border:1px solid var(--line); border-radius:18px; padding:20px; margin-top:30px; font-size:12px; color:var(--muted); line-height:1.9; }
.seo-keyword-tag{ display:inline-block; background:#fff; border:1px solid var(--line); border-radius:8px; padding:2px 9px; margin:3px; font-size:11px; color:#334155; transition:transform .15s ease, border-color .15s ease; }
.seo-keyword-tag:hover{ transform:translateY(-2px); border-color:var(--brand); color:var(--brand); }
.site-footer{ margin-top:44px; padding:26px 14px; border-top:1px solid var(--line); text-align:center; font-size:13px; color:var(--muted); }

@media (max-width:640px){
  .top-header{ padding:12px 14px; } .th-title{ font-size:17px; } .fgrid{ grid-template-columns:1fr 1fr; gap:10px; }
  .fcard{ padding:15px 13px; } .fcard-p{ font-size:12px; }
}

/* ---------- ElevenLabs-style voice chip + picker dialog ---------- */
.st-key-voice_chip button{
  justify-content:flex-start !important; text-align:left !important; gap:10px !important;
  height:56px; border-radius:18px !important; background:#fff !important;
  border:1px solid var(--line) !important; box-shadow:var(--shadow) !important;
}
.st-key-voice_chip button p{ font-size:16px !important; font-weight:800 !important; flex:1; text-align:left !important; }
.st-key-voice_chip button::after{ content:"\\25BE"; margin-left:auto; font-size:16px; color:var(--muted); }
.st-key-voice_chip button:hover{ border-color:rgba(109,94,252,.55) !important; transform:translateY(-1px); }

div[data-testid="stDialog"] div[role="dialog"]{ border-radius:24px !important; }
/* keep voice rows on ONE line on phones (Streamlit stacks columns by default) */
div[data-testid="stDialog"] [data-testid="stHorizontalBlock"]{ flex-wrap:nowrap !important; gap:.4rem !important; align-items:center; }
div[data-testid="stDialog"] [data-testid="stColumn"]{ min-width:0 !important; }
div[data-testid="stDialog"] div.stButton > button{
  border-radius:12px !important; font-weight:700 !important; padding:.35rem .55rem !important; min-height:38px;
  border:1px solid var(--line) !important;
}
div[data-testid="stDialog"] button[kind="primary"]{ background:var(--grad) !important; color:#fff !important; border:none !important; }
div[data-testid="stDialog"] [data-baseweb="tab-list"]{ position:sticky; top:0; z-index:2; }
</style>
"""


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
    
