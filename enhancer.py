"""Voice enhancer (free, runs on CPU with ffmpeg only).

Pipeline: rumble filter -> RNNoise neural denoise -> FFT denoise (steady hiss/hum) -> de-click
-> clarity EQ -> gentle compression -> loudness normalisation (two-pass EBU R128, -16 LUFS).
This cleans and balances a recording. It does not re-create a studio voice the way generative
tools do, so very bad recordings improve less.
"""
import json
import os
import re
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "models", "bd.rnnn")      # RNNoise model for voice
MAX_BYTES = 25 * 1024 * 1024
MAX_SECONDS = 10 * 60
TARGET_LUFS = -16.0

# strength -> (rnnoise mix, afftdn reduction dB, clarity gain dB)
LEVELS = {"light": (0.6, 8, 1.0), "medium": (0.85, 12, 2.0), "strong": (1.0, 18, 3.0)}


class EnhanceError(Exception):
    pass


def _run(cmd, timeout=240):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise EnhanceError((p.stderr or "ffmpeg failed").strip().splitlines()[-1][:200])
    return p.stderr


def duration(path):
    p = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
                       capture_output=True, text=True, timeout=30)
    try:
        return float(p.stdout.strip())
    except ValueError:
        raise EnhanceError("This file could not be read as audio.")


def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBTP) of a file."""
    err = _run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af",
                "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        raise EnhanceError("Could not measure loudness.")
    j = json.loads(m.group(0))
    return j


def _chain(strength, denoise, clarity):
    mix, nr, gain = LEVELS.get(strength, LEVELS["medium"])
    f = ["highpass=f=70", "aresample=48000"]
    if denoise:
        if os.path.exists(MODEL):
            f.append(f"arnndn=m={MODEL}:mix={mix}")
        f.append(f"afftdn=nr={nr}:nf=-40:tn=1")
        f.append("adeclick")
    if clarity:
        f += ["equalizer=f=220:t=q:w=1.2:g=-2",              # less mud / boxiness
              f"equalizer=f=3200:t=q:w=1:g={gain}",          # presence
              f"highshelf=f=9000:g={gain * 0.6:.1f}",        # air
              "acompressor=threshold=-21dB:ratio=2.5:attack=15:release=180:makeup=2"]
    return ",".join(f)


def enhance(src, dst_mp3, dst_wav=None, strength="medium", denoise=True, clarity=True, normalize=True):
    """Enhance `src` (any audio/video file) -> `dst_mp3` (and optional WAV). Returns before/after stats."""
    if os.path.getsize(src) > MAX_BYTES:
        raise EnhanceError("File is too large (limit 25 MB).")
    dur = duration(src)
    if dur > MAX_SECONDS:
        raise EnhanceError("Audio is too long (limit 10 minutes).")
    if dur < 0.5:
        raise EnhanceError("Audio is too short.")
    before = loudness(src)
    with tempfile.TemporaryDirectory() as td:
        mid = os.path.join(td, "mid.wav")
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src, "-vn", "-ac", "1",
              "-af", _chain(strength, denoise, clarity), "-ar", "48000", mid])
        if normalize:
            m = loudness(mid)
            ln = (f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}"
                  f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
            final = os.path.join(td, "final.wav")
            _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", mid, "-af", ln + ",alimiter=limit=0.89", "-ar", "48000", final])
        else:
            final = mid
        _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", final, "-codec:a", "libmp3lame", "-b:a", "192k", dst_mp3])
        if dst_wav:
            _run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", final, dst_wav])
    after = loudness(dst_mp3)
    return {"seconds": round(dur, 1), "lufs_before": float(before["input_i"]), "lufs_after": float(after["input_i"]),
            "peak_before": float(before["input_tp"]), "peak_after": float(after["input_tp"])}


def natural(src, dst, timeout=90):
    """Make a second, enhanced copy of a generated voiceover (the original is never touched).
    Cleans codec hiss, softens harsh/metallic highs, adds body and a tiny room feel so synthetic voices
    sound less dry and less robotic, then evens loudness (-16 LUFS). One fast ffmpeg pass.
    Returns True on success; never raises (on any problem the caller just keeps the original)."""
    try:
        chain = ",".join([
            "highpass=f=70",
            "afftdn=nr=6:nf=-50",                                  # light hiss / codec-noise cleanup
            "lowshelf=f=140:g=2",                                  # body / warmth
            "equalizer=f=6000:t=q:w=1.5:g=-2.5",                   # soften metallic, buzzy highs
            "equalizer=f=3000:t=q:w=1:g=1.2",                      # presence
            "deesser=i=0.3:m=0.5:f=0.5",                           # tame harsh 's'
            "aecho=0.9:0.9:28|53:0.10|0.06",                       # tiny room reflections (less dry)
            "acompressor=threshold=-21dB:ratio=2:attack=15:release=180:makeup=1.5",
            f"loudnorm=I={TARGET_LUFS}:TP=-1.5:LRA=11",
            "alimiter=limit=0.89"])
        subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", src, "-af", chain,
                        "-ar", "44100", "-codec:a", "libmp3lame", "-b:a", "160k", dst],
                       capture_output=True, timeout=timeout, check=True)
        d0, d1 = duration(src), duration(dst)
        ok = os.path.getsize(dst) > 1000 and abs(d1 - d0) <= max(0.4, d0 * 0.05)
        if not ok and os.path.exists(dst):
            os.remove(dst)
        return ok
    except Exception:
        try:
            if os.path.exists(dst):
                os.remove(dst)
        except OSError:
            pass
        return False
