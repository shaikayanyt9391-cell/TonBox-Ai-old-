"""Settings you can change from the admin dashboard: announcement banner and maintenance mode."""
import json
import os

import streamlit as st

DATA_DIR = os.environ.get("DATA_DIR", "outputs")
SETTINGS_FILE = os.path.join(DATA_DIR, "site_settings.json")
DEFAULTS = {
    "banner_on": False,
    "banner_text": "",
    "banner_kind": "info",
    "maintenance_on": False,
    "maintenance_text": "TonBox AI is being updated. Please try again in a few minutes.",
}
_COLORS = {
    "info": ("#eef2ff", "#3730a3"),
    "success": ("#ecfdf5", "#065f46"),
    "warning": ("#fffbeb", "#92400e"),
    "alert": ("#fef2f2", "#991b1b"),
}


def load():
    s = dict(DEFAULTS)
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            s.update({k: data[k] for k in DEFAULTS if k in data})
    except Exception:
        pass
    return s


def save(s):
    os.makedirs(DATA_DIR, exist_ok=True)
    clean = {k: s.get(k, DEFAULTS[k]) for k in DEFAULTS}
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(clean, f, indent=2)


def _esc(t):
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))[:300]


def render_banner():
    s = load()
    if s["banner_on"] and s["banner_text"].strip():
        bg, fg = _COLORS.get(s["banner_kind"], _COLORS["info"])
        st.markdown(
            f'<div style="background:{bg};color:{fg};padding:12px 16px;border-radius:14px;margin:0 0 12px;'
            f'font-weight:600;font-size:.95rem;line-height:1.45">{_esc(s["banner_text"])}</div>',
            unsafe_allow_html=True,
        )


def gate():
    """Maintenance mode: visitors see a notice instead of the Studio. The admin page is never blocked."""
    s = load()
    if s["maintenance_on"]:
        st.markdown(
            f'<div style="text-align:center;padding:60px 16px"><h2>We will be right back</h2>'
            f'<p style="color:#6b6b76">{_esc(s["maintenance_text"])}</p></div>',
            unsafe_allow_html=True,
        )
        st.stop()
