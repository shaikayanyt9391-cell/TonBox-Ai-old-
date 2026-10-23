"""
Thin client for a remote OmniVoice Space (Gradio). Runs NO model locally,
so it adds ~0 MB RAM on Render free. Set OMNIVOICE_SPACE to your own Space
(duplicate k2-fsa/OmniVoice) for higher limits; default is the public one.
"""
import os

DEFAULT_SPACE = "k2-fsa/OmniVoice"

# Order must match omnivoice/cli/demo.py _CATEGORIES (Voice Design dropdowns)
DESIGN_OPTIONS = {
    "Gender": ["Male / 男", "Female / 女"],
    "Age": ["Child / 儿童", "Teenager / 少年", "Young Adult / 青年",
            "Middle-aged / 中年", "Elderly / 老年"],
    "Pitch": ["Very Low Pitch / 极低音调", "Low Pitch / 低音调", "Moderate Pitch / 中音调",
              "High Pitch / 高音调", "Very High Pitch / 极高音调"],
    "Style": ["Whisper / 耳语"],
    "English Accent": ["American Accent / 美式口音", "Australian Accent / 澳大利亚口音",
                       "British Accent / 英国口音", "Chinese Accent / 中国口音",
                       "Canadian Accent / 加拿大口音", "Indian Accent / 印度口音",
                       "Korean Accent / 韩国口音", "Portuguese Accent / 葡萄牙口音",
                       "Russian Accent / 俄罗斯口音", "Japanese Accent / 日本口音"],
}
TAGS = ["[laughter]", "[sigh]"]  # check docs of your Space version for the full tag list


def space_name():
    return os.environ.get("OMNIVOICE_SPACE", DEFAULT_SPACE)


def available():
    try:
        import gradio_client  # noqa: F401
        return True
    except Exception:
        return False


def _client():
    from gradio_client import Client
    tok = os.environ.get("HF_TOKEN") or None
    try:
        return Client(space_name(), token=tok) if tok else Client(space_name())
    except TypeError:  # older gradio_client uses hf_token
        return Client(space_name(), hf_token=tok)


def _find_endpoint(client, keyword):
    """Find api_name containing keyword (e.g. 'design' / 'clone') and its param count."""
    info = client.view_api(return_format="dict")
    for name, spec in info.get("named_endpoints", {}).items():
        if keyword in name.lower():
            return name, len(spec.get("parameters", []))
    raise RuntimeError(f"OmniVoice Space has no '{keyword}' endpoint (Space may have changed).")


def _result_path(res):
    audio = res[0] if isinstance(res, (list, tuple)) else res
    status = res[1] if isinstance(res, (list, tuple)) and len(res) > 1 else ""
    if isinstance(audio, dict):
        audio = audio.get("path") or audio.get("value")
    if not audio:
        raise RuntimeError(str(status) or "OmniVoice returned no audio.")
    return audio, status


def design(text, choices, speed=1.0, steps=32, language="Auto"):
    """choices: list of selected dropdown values in DESIGN_OPTIONS order ('Auto' = unset)."""
    c = _client()
    api, n = _find_endpoint(c, "design")
    fixed = [text, language, steps, 2.0, True, speed, None, True, True]
    groups = list(choices) + ["Auto"] * max(0, n - len(fixed) - len(choices))
    res = c.predict(*fixed, *groups[: max(0, n - len(fixed))], api_name=api)
    return _result_path(res)[0]


def clone(text, ref_audio_path, ref_text="", instruct="", speed=1.0, steps=32, language="Auto"):
    from gradio_client import handle_file
    c = _client()
    api, _ = _find_endpoint(c, "clone")
    res = c.predict(text, language, handle_file(ref_audio_path), ref_text or "",
                    instruct or "", steps, 2.0, True, speed, None, True, True, api_name=api)
    return _result_path(res)[0]
