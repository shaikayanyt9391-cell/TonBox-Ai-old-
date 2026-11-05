"""Voice enhancer (free, CPU only, ffmpeg + numpy).

natural(): makes a clearly different "enhanced" copy of a generated (TTS) voiceover:
  random pitch lift of +15..+25 Hz, hiss cleanup, warmth, softened metallic highs,
  de-essing, harmonic "air", gentle saturation, compression and -16 LUFS loudness. No echo / reverb.
enhance(): cleans a user's own recording (RNNoise + FFT denoise, clarity EQ, two-pass loudness).
Neither tool can turn a synthetic voice into a real human; they remove the dry/robotic edge and noise.
"""
import json
import os
import random
import re
import subprocess
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "bd.rnnn")          # RNNoise model for voice
MAX_MB = int(os.environ.get("ENHANCE_MAX_MB", "500"))
MAX_BYTES = MAX_MB * 1024 * 1024
MAX_SECONDS = int(os.environ.get("ENHANCE_MAX_MINUTES", "60")) * 60
TARGET_LUFS = -16.0
PITCH_HZ_RANGE = (15.0, 25.0)                              # random lift applied to the enhanced copy
LEVELS = {"light": (0.6, 8, 1.0), "medium": (0.85, 12, 2.0), "strong": (1.0, 18, 3.0)}


class EnhanceError(Exception):
    pass


def _run(cmd, timeout=240):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise EnhanceError("Processing took too long. Try a shorter file.")
    if p.returncode != 0:
        raise EnhanceError((p.stderr or "ffmpeg failed").strip().splitlines()[-1][:200])
    return p.stderr


def _timeout(dur):
    return int(min(3600, max(240, dur * 3)))


def duration(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
                       capture_output=True, text=True, timeout=60)
    try:
        return float(p.stdout.strip())
    except ValueError:
        raise EnhanceError("This file could not be read as audio or video.")


def loudness(path, timeout=600):
    err = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vn", "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], timeout)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        raise EnhanceError("Could not measure loudness.")
    return json.loads(m.group(0))


# ---------------------------------------------------------------- pitch
def estimate_f0(path, seconds=40):
    """Median fundamental frequency (Hz) of the voiced parts, by autocorrelation. None if not found."""
    try:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-t", str(seconds), "-i", path, "-vn", "-ac", "1",
                              "-ar", "16000", "-f", "s16le", "-"], capture_output=True, timeout=120).stdout
        x = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
        if len(x) < 8000:
            return None
        sr, n, hop = 16000, 1024, 512
        lo, hi = int(sr / 400), int(sr / 70)
        gate = 0.15 * np.percentile(np.abs(x), 99)
        f0s = []
        win = np.hanning(n)
        for i in range(0, len(x) - n, hop):
            fr = x[i:i + n]
            if np.sqrt(np.mean(fr ** 2)) < gate * 0.5:
                continue
            fr = (fr - fr.mean()) * win
            ac = np.fft.irfft(np.abs(np.fft.rfft(fr, 2 * n)) ** 2)[:n]
            if ac[0] <= 0:
                continue
            ac = ac / ac[0]
            seg = ac[lo:hi]
            m = float(seg.max())
            if m < 0.6:
                continue
            # first strong local peak = fundamental (avoids octave-down errors)
            cand = [j for j in range(1, len(seg) - 1) if seg[j] >= seg[j - 1] and seg[j] >= seg[j + 1] and seg[j] >= 0.85 * m]
            lag = lo + (cand[0] if cand else int(np.argmax(seg)))
            lagf = float(lag)
            if lo < lag < hi - 1:                                  # sub-sample precision (parabolic peak)
                y0, y1, y2 = ac[lag - 1], ac[lag], ac[lag + 1]
                den = y0 - 2 * y1 + y2
                if den != 0:
                    lagf += 0.5 * (y0 - y2) / den
            f0s.append(sr / lagf)
        return float(np.median(f0s)) if len(f0s) >= 8 else None
    except Exception:
        return None


def pitch_plan(path, hz=None):
    """Pick a random +15..+25 Hz lift and convert it to a pitch ratio for this voice."""
    hz = hz if hz is not None else random.uniform(*PITCH_HZ_RANGE)
    f0 = estimate_f0(path) or 150.0
    ratio = max(1.03, min(1.25, (f0 + hz) / f0))
    return {"hz": round(hz, 1), "f0": round(f0, 1), "ratio": ratio}


def _pitch_filter(ratio):
    """Exact pitch lift without changing speed (resample up, then tempo back). Exact in Hz, unlike ffmpeg's rubberband."""
    return f"asetrate=48000*{ratio:.5f},aresample=48000,atempo={1 / ratio:.5f}"


# ---------------------------------------------------------------- user recordings
def _chain(strength, denoise, clarity):
    mix, nr, gain = LEVELS.get(strength, LEVELS["medium"])
    f = ["highpass=f=70", "aresample=48000"]
    if denoise:
        if os.path.exists(MODEL):
            f.append(f"arnndn=m={MODEL}:mix={mix}")
        f.append(f"afftdn=nr={nr}:nf=-40:tn=1")
        f.append("adeclick")
    if clarity:
        f += ["equalizer=f=220:t=q:w=1.2:g=-2", f"equalizer=f=3200:t=q:w=1:g={gain}", f"highshelf=f=9000:g={gain * 0.6:.1f}",
              "acompressor=threshold=-21dB:ratio=2.5:attack=15:release=180:makeup=2"]
    return ",".join(f)


def enhance(src, dst_mp3, dst_wav=None, strength="medium", denoise=True, clarity=True, normalize=True, pitch=False):
    """Clean a user's recording (any audio/video) -> MP3 (+ optional WAV). Returns before/after stats."""
    if os.path.getsize(src) > MAX_BYTES:
        raise EnhanceError(f"File is too large (limit {MAX_MB} MB).")
    dur = duration(src)
    if dur > MAX_SECONDS:
        raise EnhanceError(f"Audio is too long (limit {MAX_SECONDS // 60} minutes).")
    if dur < 0.5:
        raise EnhanceError("Audio is too short.")
    to = _timeout(dur)
    before = loudness(src, to)
    plan = pitch_plan(src) if pitch else None
    chain = _chain(strength, denoise, clarity)
    if plan:
        chain += "," + _pitch_filter(plan["ratio"])
    with tempfile.TemporaryDirectory() as td:
        mid = os.path.join(td, "mid.wav")
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src, "-vn", "-ac", "1", "-af", chain, "-ar", "48000", mid], to)
        final = mid
        if normalize:
            m = loudness(mid, to)
            ln = (f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                  f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
            final = os.path.join(td, "final.wav")
            _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mid, "-af", ln + ",alimiter=limit=0.89:level=disabled", "-ar", "48000", final], to)
        br = "192k" if dur <= 1200 else "128k"
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", final, "-codec:a", "libmp3lame", "-b:a", br, dst_mp3], to)
        if dst_wav:
            _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", final, dst_wav], to)
    after = loudness(dst_mp3, to)
    out = {"seconds": round(dur, 1), "lufs_before": float(before["input_i"]), "lufs_after": float(after["input_i"]),
           "peak_before": float(before["input_tp"]), "peak_after": float(after["input_tp"])}
    if plan:
        out["pitch_hz"] = plan["hz"]
    return out


# ---------------------------------------------------------------- generated voiceovers
import threading
_NAT_LOCK = threading.Semaphore(1)     # one enhancement at a time (Render free has a tiny CPU)


def natural(src, dst, timeout=300, hz=None):
    """Create the enhanced copy of a generated voiceover (original untouched).
    Returns {"pitch_hz": ...} on success, None on any problem (caller keeps only the normal file)."""
    part = dst + ".part.mp3"
    try:
        _NAT_LOCK.acquire()
        plan = pitch_plan(src, hz)
        chain = ",".join([
            "highpass=f=75",
            "aresample=48000",
            "afftdn=nr=12:nf=-48:tn=1",                            # hiss / codec-noise cleanup
            _pitch_filter(plan["ratio"]),                          # random +15..25 Hz lift (speed unchanged)
            "lowshelf=f=130:g=3",                                  # body / warmth
            "equalizer=f=300:t=q:w=1.2:g=-2",                      # remove boxy mud
            "equalizer=f=3000:t=q:w=1:g=2.5",                      # presence / intelligibility
            "equalizer=f=6000:t=q:w=1.5:g=-3.5",                   # soften metallic, buzzy highs
            "deesser=i=0.4:m=0.5:f=0.5",                           # tame harsh 's'
            "aexciter=level_in=1:level_out=1:amount=1.5:drive=6:blend=0:freq=5000:ceil=15000:listen=0",  # natural harmonic air
            "equalizer=f=4500:t=q:w=2:g=-1.5",                     # extra de-harsh (synthetic edge)
            "highshelf=f=11000:g=1.5",                             # open, airy top end
            "asoftclip=type=tanh:threshold=0.85",                  # gentle tape-like warmth (adds smooth harmonics)
            "acompressor=threshold=-24dB:ratio=3:attack=8:release=140:makeup=3",
            f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11",
            "alimiter=limit=0.84:level=disabled"])
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src, "-af", chain,
                        "-ar", "44100", "-codec:a", "libmp3lame", "-b:a", "160k", part],
                       capture_output=True, timeout=timeout, check=True)
        d0, d1 = duration(src), duration(part)
        ok = os.path.getsize(part) > 1000 and abs(d1 - d0) <= max(0.5, d0 * 0.05)
        if not ok:
            return None
        with open(dst + ".json", "w") as f:
            json.dump({"pitch_hz": plan["hz"]}, f)
        os.replace(part, dst)               # the file only appears when it is complete
        return {"pitch_hz": plan["hz"]}
    except Exception:
        return None
    finally:
        try:
            if os.path.exists(part):
                os.remove(part)
        except OSError:
            pass
        try:
            _NAT_LOCK.release()
        except ValueError:
            pass
