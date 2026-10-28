"""Private admin dashboard for TonBox AI, served at /text-to-speech/admin.

Needs these environment variables (set them in the Render dashboard, never in files):
  ADMIN_PASSWORD   the login password (use a long one)
  CF_API_TOKEN     Cloudflare API token with  Zone > Analytics > Read   (for the Traffic tab)
  CF_ZONE_ID       Zone ID of tonboxai.online (Cloudflare dashboard, Overview, right column)
Optional: DATA_DIR  folder for logs and settings (default "outputs")
"""
import datetime
import hmac
import os
import time

import requests
import streamlit as st

import site_settings
import traffic_log
import usage_log

_FAIL = {"n": 0, "until": 0.0}  # one admin, so one global lockout counter
_MAX_FAILS, _LOCK_SECONDS = 5, 300

CF_QUERY = """query($zone:string!,$since:Date!){viewer{zones(filter:{zoneTag:$zone}){
 httpRequests1dGroups(limit:100,filter:{date_geq:$since},orderBy:[date_ASC]){
  dimensions{date}
  sum{requests pageViews bytes threats cachedRequests
      countryMap{clientCountryName requests} responseStatusMap{edgeResponseStatus requests}}
  uniq{uniques}}}}}"""


def parse_cf(groups):
    """Turn Cloudflare daily groups into simple python structures (kept separate so it is easy to test)."""
    days, countries, statuses = [], {}, {}
    for g in groups:
        s, u = g.get("sum", {}), g.get("uniq", {})
        days.append({
            "date": g["dimensions"]["date"],
            "Visitors": u.get("uniques", 0),
            "Page views": s.get("pageViews", 0),
            "Requests": s.get("requests", 0),
            "Threats blocked": s.get("threats", 0),
            "MB": round(s.get("bytes", 0) / 1_000_000, 1),
        })
        for c in s.get("countryMap", []):
            countries[c["clientCountryName"]] = countries.get(c["clientCountryName"], 0) + c["requests"]
        for c in s.get("responseStatusMap", []):
            k = str(c["edgeResponseStatus"])
            statuses[k] = statuses.get(k, 0) + c["requests"]
    return days, countries, statuses


@st.cache_data(ttl=300, show_spinner="Loading Cloudflare data...")
def fetch_cf(token, zone, days):
    since = (datetime.date.today() - datetime.timedelta(days=days)).isoformat()
    r = requests.post(
        "https://api.cloudflare.com/client/v4/graphql",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        json={"query": CF_QUERY, "variables": {"zone": zone, "since": since}},
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    if data.get("errors"):
        raise RuntimeError(data["errors"][0].get("message", "Cloudflare error"))
    zones = (data.get("data") or {}).get("viewer", {}).get("zones", [])
    if not zones:
        raise RuntimeError("Zone not found. Check CF_ZONE_ID and that the token has Zone > Analytics > Read.")
    return parse_cf(zones[0]["httpRequests1dGroups"])


def _login():
    pw = os.environ.get("ADMIN_PASSWORD", "")
    st.markdown("### Admin")
    if not pw:
        st.error("Admin is switched off. Set the ADMIN_PASSWORD environment variable on Render.")
        return False
    if time.time() < _FAIL["until"]:
        st.error("Too many wrong tries. Please wait a few minutes.")
        return False
    with st.form("admin_login"):
        entered = st.text_input("Password", type="password")
        go = st.form_submit_button("Sign in", use_container_width=True)
    if go:
        if hmac.compare_digest(entered.encode(), pw.encode()):
            _FAIL["n"] = 0
            st.session_state["_admin_ok"] = True
            st.rerun()
        _FAIL["n"] += 1
        if _FAIL["n"] >= _MAX_FAILS:
            _FAIL.update(n=0, until=time.time() + _LOCK_SECONDS)
        st.error("Wrong password.")
    return False


def _traffic():
    token, zone = os.environ.get("CF_API_TOKEN", ""), os.environ.get("CF_ZONE_ID", "")
    if not (token and zone):
        st.info("To see traffic, add CF_API_TOKEN (permission: Zone > Analytics > Read) and CF_ZONE_ID in Render, then redeploy.")
        return
    span = st.segmented_control("Period", [7, 14, 30], default=7, format_func=lambda d: f"{d} days") if hasattr(st, "segmented_control") else 7
    span = span or 7
    try:
        days, countries, statuses = fetch_cf(token, zone, span)
    except Exception as e:
        st.error(f"Could not load Cloudflare data: {e}")
        return
    if not days:
        st.write("No data yet.")
        return
    import pandas as pd
    df = pd.DataFrame(days).set_index("date")
    c1, c2 = st.columns(2)
    c1.metric("Visitors", f"{df['Visitors'].sum():,}", help="Sum of daily unique visitors, so one person on two days counts twice.")
    c2.metric("Page views", f"{df['Page views'].sum():,}")
    c3, c4 = st.columns(2)
    c3.metric("Requests", f"{df['Requests'].sum():,}")
    c4.metric("Threats blocked", f"{df['Threats blocked'].sum():,}")
    st.caption("Visitors per day")
    st.bar_chart(df["Visitors"])
    st.caption("Page views per day")
    st.line_chart(df["Page views"])
    left, right = st.columns(2)
    with left:
        st.caption("Top countries (requests)")
        top = sorted(countries.items(), key=lambda x: -x[1])[:10]
        st.dataframe(pd.DataFrame(top, columns=["Country", "Requests"]), hide_index=True, use_container_width=True)
    with right:
        st.caption("Response codes (4xx and 5xx mean problems)")
        st.dataframe(pd.DataFrame(sorted(statuses.items()), columns=["Code", "Requests"]), hide_index=True, use_container_width=True)


def _live_body():
    import pandas as pd
    live = traffic_log.live_now()
    c1, c2 = st.columns(2)
    c1.metric("Live now (last 5 min)", len(live), help="Real browsers only. Bots are filtered out.")
    c2.metric("Right now on Studio", sum(1 for v in live if v["page"] == "/text-to-speech/"))
    if live:
        df = pd.DataFrame(live).sort_values("ago")
        df = df.rename(columns={"page": "Page", "country": "Country", "device": "Device", "ago": "Seconds ago"})
        st.dataframe(df[["Page", "Country", "Device", "Seconds ago"]], hide_index=True, use_container_width=True)
    else:
        st.caption("Nobody on the site right now.")


if hasattr(st, "fragment"):
    _live_body = st.fragment(run_every=10)(_live_body)  # refreshes itself every 10 seconds


def _pages():
    import pandas as pd
    st.markdown("**Live visitors**")
    _live_body()
    st.markdown("**Page traffic (real visitors only)**")
    span = st.segmented_control("Range", [1, 7, 30], default=7, format_func=lambda d: "Today" if d == 1 else f"{d} days", key="pg_span") if hasattr(st, "segmented_control") else 7
    span = span or 7
    rows = traffic_log.read(span)
    if not rows:
        st.info("No visits recorded yet. They appear here after people open the site.")
        return
    df = pd.DataFrame(rows)
    human, bots = df[~df["bot"]], df[df["bot"]]
    c1, c2 = st.columns(2)
    c1.metric("Visitors", f"{human['vid'].nunique():,}", help="Distinct browser visits. Not IP based.")
    c2.metric("Page views", f"{len(human):,}")
    st.caption(f"{len(bots):,} bot hits in this period were filtered out and are not counted above.")
    pages = human.groupby("page").agg(Views=("vid", "size"), Visitors=("vid", "nunique")).sort_values("Views", ascending=False).reset_index().rename(columns={"page": "Page"})
    st.caption("Views by page")
    st.dataframe(pages, hide_index=True, use_container_width=True)
    human = human.assign(day=pd.to_datetime(human["t"], unit="s").dt.date)
    st.caption("Page views per day")
    st.bar_chart(human.groupby("day").size())
    left, right = st.columns(2)
    with left:
        st.caption("Countries")
        st.dataframe(human.groupby("country").size().sort_values(ascending=False).head(10).reset_index(name="Views"), hide_index=True, use_container_width=True)
    with right:
        st.caption("Devices")
        st.dataframe(human.groupby("device").size().sort_values(ascending=False).reset_index(name="Views"), hide_index=True, use_container_width=True)


def _usage():
    import pandas as pd
    rows = usage_log.read(30)
    if not rows:
        st.info("No generations logged yet. They appear here after people use the Studio.")
        return
    df = pd.DataFrame(rows)
    df["day"] = pd.to_datetime(df["t"], unit="s").dt.date
    ok = df[df["ok"]]
    c1, c2 = st.columns(2)
    c1.metric("Generations (30 days)", f"{len(df):,}")
    c2.metric("Failed", f"{(~df['ok']).sum():,}", help="Generations where the voice engine returned an error.")
    c3, c4 = st.columns(2)
    c3.metric("Avg characters", f"{int(df['chars'].mean()):,}")
    c4.metric("Avg time", f"{df['ms'].mean() / 1000:.1f}s")
    st.caption("Generations per day")
    st.bar_chart(df.groupby("day").size())
    left, right = st.columns(2)
    with left:
        st.caption("By language")
        st.dataframe(ok.groupby("lang").size().sort_values(ascending=False).reset_index(name="Count"), hide_index=True, use_container_width=True)
    with right:
        st.caption("Top voices")
        st.dataframe(ok.groupby("voice").size().sort_values(ascending=False).head(10).reset_index(name="Count"), hide_index=True, use_container_width=True)
    st.caption("Texts are never stored here. Only voice, language, length, result and time.")


def _settings():
    s = site_settings.load()
    with st.form("settings"):
        st.markdown("**Announcement banner** (shown at the top of the Studio)")
        banner_on = st.toggle("Show banner", value=s["banner_on"])
        banner_text = st.text_area("Banner text", value=s["banner_text"], max_chars=300, height=80)
        kinds = list(site_settings._COLORS)
        banner_kind = st.selectbox("Style", kinds, index=kinds.index(s["banner_kind"]) if s["banner_kind"] in kinds else 0)
        st.markdown("**Maintenance mode** (visitors see a notice, you can still open /admin)")
        maint_on = st.toggle("Maintenance mode on", value=s["maintenance_on"])
        maint_text = st.text_area("Maintenance message", value=s["maintenance_text"], max_chars=300, height=80)
        if st.form_submit_button("Save", use_container_width=True, type="primary"):
            site_settings.save({
                "banner_on": banner_on, "banner_text": banner_text, "banner_kind": banner_kind,
                "maintenance_on": maint_on, "maintenance_text": maint_text,
            })
            st.success("Saved. Visitors see it on their next page load.")
    st.caption("Changes are stored on the server. Without a Render Disk on the data folder they reset when the app is redeployed.")


def render():
    if not st.session_state.get("_admin_ok"):
        _login()
        return
    top = st.columns([4, 1])
    top[0].markdown("### TonBox admin")
    if top[1].button("Sign out"):
        st.session_state["_admin_ok"] = False
        st.rerun()
    t0, t1, t2, t3 = st.tabs(["Live & pages", "Cloudflare", "Studio usage", "Settings"])
    with t0:
        _pages()
    with t1:
        st.caption("Cloudflare counts every request, including bots and crawlers. Use the Live & pages tab for real visitors.")
        _traffic()
    with t2:
        _usage()
    with t3:
        _settings()
