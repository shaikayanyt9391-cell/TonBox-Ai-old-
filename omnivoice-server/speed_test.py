"""Pehle ye chalao: is machine par 1 sentence kitni der me banta hai?  python speed_test.py"""
import time, torch
from omnivoice import OmniVoice
t0 = time.time()
m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu")
print(f"model load: {time.time()-t0:.1f}s")
tests = [("Hindi", "नमस्ते दोस्तों, ये टेक्स्ट टू स्पीच का एक छोटा टेस्ट है।"),
         ("Japanese", "こんにちは、これは音声合成のテストです。"),
         ("Indonesian", "Halo semuanya, ini adalah tes suara singkat.")]
for lang, text in tests:
    t0 = time.time()
    a = m.generate(text=text, language=lang, instruct="female, moderate pitch", num_step=16)
    dt = time.time() - t0
    sec = len(a[0]) / 24000
    print(f"{lang}: audio {sec:.1f}s in {dt:.1f}s  (RTF {dt/sec:.2f}; 1.0 se kam = real-time se tez)")
