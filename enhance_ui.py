"""Voice Enhancer tab (Studio page). Free, no account. Files are processed in a temp folder and deleted."""
import os
import tempfile
import threading
import time

import streamlit as st

import enhancer

_BUSY = threading.Semaphore(1)       # one enhancement at a time on the free server
_LIMIT_N, _LIMIT_WINDOW = 5, 600     # per visitor: 5 enhancements per 10 minutes
_PREVIEW_MB = 30                     # bigger files are not previewed in the browser (download only)


def _limited():
    now = time.time()
    hist = [t for t in st.session_state.get("enh_hist", []) if now - t < _LIMIT_WINDOW]
    st.session_state["enh_hist"] = hist
    if len(hist) >= _LIMIT_N:
        return int(_LIMIT_WINDOW - (now - hist[0])) + 1
    return 0


def render(ios_ui):
    st.markdown("#### Voice Enhancer")
    st.caption(f"Remove background noise, tidy the sound and even out the volume of a recording. Free, no sign-up. "
               f"Up to {enhancer.MAX_MB} MB and {enhancer.MAX_SECONDS // 60} minutes. Big files take longer. "
               "Your file is deleted right after processing.")
    # No `type=` filter on purpose: it makes many Android phones grey out MP3 files. We check the file ourselves.
    up = st.file_uploader("Upload an audio or video file (MP3, WAV, M4A, MP4, ...)", key="enh_file")
    strength = st.radio("Strength", ["Light", "Medium", "Strong"], index=1, horizontal=True, key="enh_strength",
                        help="Strong removes more noise but can make a voice slightly thinner.")
    c1, c2, c3 = st.columns(3)
    denoise = c1.checkbox("Remove noise", True, key="enh_dn")
    clarity = c2.checkbox("Boost clarity", True, key="enh_cl")
    normalize = c3.checkbox("Even out volume", True, key="enh_nv")
    pitch = st.checkbox("Also lift the voice pitch by a random 15-25 Hz", False, key="enh_pitch",
                        help="Makes the voice sound clearly different from the original.")

    sig = (up.name, up.size) if up else None
    if st.session_state.get("enh_sig") != sig:
        st.session_state["enh_sig"] = sig
        st.session_state["enh_res"] = None

    if up is not None and up.size <= _PREVIEW_MB * 1024 * 1024:
        st.audio(up)
        st.caption("Original")

    if st.button("Enhance voice", type="primary", icon=":material/auto_fix_high:", disabled=up is None,
                 use_container_width=True, key="enh_go"):
        wait = _limited()
        if wait:
            st.warning(f"You have used the limit for now. Please try again in {wait // 60 + 1} min.")
        elif up.size > enhancer.MAX_BYTES:
            st.error(f"File is too large (limit {enhancer.MAX_MB} MB).")
        elif not _BUSY.acquire(blocking=False):
            st.info("The enhancer is busy with another file. Please try again in a few seconds.")
        else:
            try:
                st.session_state["enh_hist"].append(time.time())
                with tempfile.TemporaryDirectory() as td:
                    ext = os.path.splitext(up.name)[1].lower() or ".bin"
                    src = os.path.join(td, "in" + ext)
                    with open(src, "wb") as f:
                        f.write(up.getbuffer())
                    mp3, wav = os.path.join(td, "out.mp3"), os.path.join(td, "out.wav")
                    with st.spinner("Enhancing your audio... long files can take a few minutes."):
                        short = enhancer.duration(src) <= 120
                        stats = enhancer.enhance(src, mp3, wav if short else None, strength.lower(),
                                                 denoise, clarity, normalize, pitch=pitch)
                    with open(mp3, "rb") as f:
                        mp3_bytes = f.read()
                    wav_bytes = open(wav, "rb").read() if short and os.path.exists(wav) else None
                st.session_state["enh_res"] = {"mp3": mp3_bytes, "wav": wav_bytes, "stats": stats,
                                               "name": os.path.splitext(up.name)[0]}
            except enhancer.EnhanceError as e:
                st.error(str(e))
            except Exception:
                st.error("Something went wrong while enhancing this file. Try another file or format.")
            finally:
                _BUSY.release()

    res = st.session_state.get("enh_res")
    if res:
        s = res["stats"]
        st.success("Done. Compare it with the original above.")
        if len(res["mp3"]) <= _PREVIEW_MB * 1024 * 1024:
            ios_ui.player(res["mp3"], title="Enhanced voice", subtitle=f"{s['seconds']}s")
        else:
            st.info("This file is large, so there is no preview. Please download it.")
        if "pitch_hz" in s:
            st.caption(f"Pitch lifted by about +{s['pitch_hz']:.0f} Hz.")
        m1, m2 = st.columns(2)
        m1.metric("Loudness before", f"{s['lufs_before']:.0f} LUFS")
        m2.metric("Loudness after", f"{s['lufs_after']:.0f} LUFS", help="Around -16 LUFS is a good level for YouTube, podcasts and Reels.")
        d1, d2 = st.columns(2)
        d1.download_button("Download MP3", res["mp3"], file_name=f"{res['name']}-enhanced.mp3", mime="audio/mpeg",
                           use_container_width=True, key="enh_dl_mp3")
        if res["wav"]:
            d2.download_button("Download WAV", res["wav"], file_name=f"{res['name']}-enhanced.wav", mime="audio/wav",
                               use_container_width=True, key="enh_dl_wav")
        st.caption("Tip: if the voice sounds thin, use Light. If noise remains, use Strong.")
