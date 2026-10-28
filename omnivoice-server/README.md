# OmniVoice server (13 Asian languages)

App pehle se `engines.json` me OmniVoice engine rakhti hai. Bas ek server chahiye jo `omnivoice-demo` chalaye.

## Steps (Oracle free VM ya koi bhi Linux)
1. `bash setup.sh`
2. `python speed_test.py`  -> RTF dekho. **RTF > 3** ho to CPU par live use ke layye bahut dheema hai (GPU/Colab worker lo).
3. `bash run.sh` (background me: `nohup bash run.sh &`)
4. Public URL do:
   - Jaldi test: `cloudflared tunnel --url http://127.0.0.1:8001`  (random https URL milega)
   - Permanent: Cloudflare Zero Trust -> Tunnels -> hostname `omni.tonboxai.online` -> service `http://localhost:8001`
5. Render (app) me env var: `OMNIVOICE_SPACE=https://omni.tonboxai.online`
   (kai servers ho to comma se alag karo. Server band hua to app khud Edge voice par fallback karti hai.)

## Dhyan do
- Model pehli baar chalne par HuggingFace se download hota hai (kai GB).
- Voice Design sirf Chinese + English par train hai; baaki languages me kabhi unstable ho sakta hai. Har language ka sample sunke quality check karo.
- Public URL ko private rakho (koi bhi use kar sakta hai). Cloudflare Access ya rate limit lagao.
- Model weights ka license HuggingFace page par check karo (code Apache-2.0 hai).
