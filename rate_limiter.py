"""
In-memory sliding-window rate limiter with automated memory eviction.
Uses native st.session_state UUID tracking (no private internal scriptrunner imports).
"""
import time
import uuid
import streamlit as st

# Application-level tracker stored in globals (shared across all threads/sessions)
if "_TONBOX_GLOBAL_RATE_LIMITS" not in globals():
    globals()["_TONBOX_GLOBAL_RATE_LIMITS"] = {}

# Timestamp of last garbage collection
if "_TONBOX_LAST_CLEANUP_TS" not in globals():
    globals()["_TONBOX_LAST_CLEANUP_TS"] = time.time()


def get_client_id() -> str:
    """Returns a stable, session-scoped unique ID for the current browser visitor."""
    if "client_session_uuid" not in st.session_state:
        st.session_state["client_session_uuid"] = str(uuid.uuid4())
    return st.session_state["client_session_uuid"]


def _purge_stale_sessions(max_idle_seconds: int = 300):
    """
    Evicts inactive sessions from memory every 5 minutes.
    Keeps dictionary size near zero bytes even across months of continuous uptime.
    """
    now = time.time()
    store = globals()["_TONBOX_GLOBAL_RATE_LIMITS"]
    dead_keys = []

    for sid, timestamps in store.items():
        if not timestamps or (now - timestamps[-1] > max_idle_seconds):
            dead_keys.append(sid)

    for k in dead_keys:
        store.pop(k, None)

    globals()["_TONBOX_LAST_CLEANUP_TS"] = now


def check_rate_limit(window_seconds: int = 60, max_requests: int = 5) -> tuple[bool, int]:
    """
    Checks whether the current user has exceeded their request quota.
    Returns: (is_limited: bool, wait_seconds: int)
    """
    now = time.time()

    # Run auto-purge every 5 minutes
    if now - globals()["_TONBOX_LAST_CLEANUP_TS"] > 300:
        _purge_stale_sessions()

    store = globals()["_TONBOX_GLOBAL_RATE_LIMITS"]
    user_id = get_client_id()

    # Get and prune previous request timestamps for this user
    user_history = [t for t in store.get(user_id, []) if now - t < window_seconds]

    if len(user_history) >= max_requests:
        wait_time = int(window_seconds - (now - user_history[0]))
        return True, max(wait_time, 1)

    # Record current valid request
    user_history.append(now)
    store[user_id] = user_history
    return False, 0
