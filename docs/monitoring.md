# Monitoring (free)
Uptime (UptimeRobot or Better Stack free, 5-min checks, email alert):
- https://tonboxai.online/            (site)
- https://tonboxai.online/text-to-speech/   (app; keyword check: "GENERATE")
- https://tonboxai.online/sitemap.xml
Weekly (10 min): Search Console -> Pages (indexing errors), Performance (queries), Cloudflare Web Analytics.
Alert only when a human must act: site down >5 min, indexing errors spike.
If the app is down: Render dashboard -> Logs -> Manual deploy; Edge-tts is the fallback engine.
Billing: set alerts on Render and Cloudflare (if any paid plan).
