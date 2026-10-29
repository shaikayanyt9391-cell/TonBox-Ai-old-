#!/usr/bin/env python3
"""Site sanity check (CI + local): python tools/check_site.py  -> exit 1 on problems."""
import re, json, sys, glob, os
from urllib.parse import urlparse
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "site")
BASE = "https://tonboxai.online"
errs = []
pages = {}
for p in glob.glob(f"{ROOT}/**/index.html", recursive=True):
    rel = os.path.relpath(p, ROOT).replace("index.html", "").replace(os.sep, "/")
    pages["/" + rel.rstrip("/") + ("/" if rel.rstrip("/") else "")] = open(p, encoding="utf-8").read()
pages["/"] = pages.get("/", pages.get("//", ""))
sm = open(f"{ROOT}/sitemap.xml", encoding="utf-8").read()
sm_urls = {urlparse(u).path for u in re.findall(r"<loc>([^<]+)</loc>", sm)}
for path, h in pages.items():
    if path in ("//",): continue
    t = re.search(r"<title>(.*?)</title>", h, re.S); d = re.search(r'name="description" content="([^"]*)"', h)
    c = re.search(r'rel="canonical" href="([^"]*)"', h)
    if not t or not t.group(1).strip(): errs.append(f"{path}: no <title>")
    elif len(t.group(1)) > 65: errs.append(f"{path}: title {len(t.group(1))} chars (>65)")
    if not d: errs.append(f"{path}: no meta description")
    elif len(d.group(1)) > 170: errs.append(f"{path}: description {len(d.group(1))} chars (>170)")
    if not c: errs.append(f"{path}: no canonical")
    elif urlparse(c.group(1)).path != path: errs.append(f"{path}: canonical mismatch -> {c.group(1)}")
    if h.count("<h1") != 1: errs.append(f"{path}: {h.count('<h1')} <h1> tags (want 1)")
    if 'name="viewport"' not in h: errs.append(f"{path}: no viewport meta")
    for m in re.findall(r'<script type="application/ld\+json">(.*?)</script>', h, re.S):
        try: json.loads(m)
        except Exception as e: errs.append(f"{path}: bad JSON-LD ({e})")
    for href in re.findall(r'href="(/[^"#?]*)"', h):
        if href.startswith("//"): continue
        tgt = href if href.endswith("/") or "." in href.rsplit("/", 1)[-1] else href + "/"
        fs = os.path.join(ROOT, tgt.lstrip("/"))
        if not (os.path.exists(fs) or os.path.exists(os.path.join(fs, "index.html"))) and tgt not in ("/text-to-speech/",):
            errs.append(f"{path}: broken link {href}")
    if "localhost" in h or "127.0.0.1" in h: errs.append(f"{path}: localhost reference")
    if path not in sm_urls and path != "/text-to-speech/": errs.append(f"{path}: not in sitemap.xml")
for u in sm_urls:
    if u not in pages and u != "/text-to-speech/": errs.append(f"sitemap lists missing page {u}")
print(f"checked {len(pages)} pages, {len(sm_urls)} sitemap URLs")
print("\n".join(errs) if errs else "OK: no problems")
sys.exit(1 if errs else 0)
