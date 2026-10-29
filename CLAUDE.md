# TonBox AI static site
Free AI text-to-speech. This repo = marketing/SEO site (static HTML in `site/`) on Cloudflare Pages -> tonboxai.online.
The tool itself (`/text-to-speech/`) is a separate Streamlit app (repo: clip-and-craft-ai) on Render.

## Rules
- Plain HTML/CSS only, no build step, no new dependencies without asking.
- Every page: one <h1>, <title> <=65 chars, meta description <=170, canonical = its own URL, viewport meta.
- New page => add to site/sitemap.xml and link it from a hub page. Run `python3 tools/check_site.py` before commit (CI runs it too).
- No fake reviews, testimonials, stats, case studies or expert quotes. Only claims we can prove.
- Global audience: do not tie copy to one language/country.
- Must work at 375px wide and desktop. No horizontal scroll.
- Never commit secrets. AdSense stays; do not add a strict CSP (it breaks ads).
## Commands
- Check: `python3 tools/check_site.py`
## Deploy
Push to main -> Cloudflare Pages (output dir: `site`). Rollback: see docs/runbooks/rollback.md
