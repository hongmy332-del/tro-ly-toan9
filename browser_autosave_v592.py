"""Browser-local opt-in autosave bridge (Streamlit Components v2).

No network persistence. JavaScript is trusted static source; student text is
passed only as component data, never embedded into source code or HTML.
"""
from pathlib import Path
from functools import lru_cache

import streamlit as st

from session_resume_v591 import save_session, load_session, ResumeError

JS = Path(__file__).with_name("browser_autosave_v592.js").read_text(encoding="utf-8")
@lru_cache(maxsize=1)
def _get_autosave_component():
    # Register after Streamlit page setup, not during module import.
    return st.components.v2.component(
        "toan9_v592_local_recovery",
        html='<small data-autosave-status aria-live="polite">Kiểm tra bản lưu trên thiết bị…</small>',
        js=JS,
    )


def mount_browser_autosave(session, *, enabled=False, clear_id=None, replace_id=None):
    """Returns (restored_session_or_none, error, cleared_id, replaced_id)."""
    encoded = None
    encode_error = None
    if isinstance(session, dict) and enabled:
        try:
            encoded = save_session(session).decode("utf-8")
        except (ResumeError, TypeError, ValueError):
            encode_error = "Không tự lưu được phiên học hiện tại; hãy kiểm tra dữ liệu và tải JSON dự phòng."
    result = _get_autosave_component()(
        key="toan9_v592_autosave",
        data={"snapshot": encoded, "enabled": bool(enabled), "clear_id": clear_id, "replace_id": replace_id},
        on_recovery_change=lambda: None,
        on_error_change=lambda: None,
        on_cleared_id_change=lambda: None,
        on_replaced_id_change=lambda: None,
    )
    raw = getattr(result, "recovery", None)
    status_error = encode_error or getattr(result, "error", None)
    if not isinstance(raw, str) or not raw:
        return None, status_error, getattr(result, "cleared_id", None), getattr(result, "replaced_id", None)
    try:
        restored = load_session(raw.encode("utf-8"))
    except ResumeError:
        return None, "Bản tự lưu bị hỏng hoặc không tương thích. Có thể xóa và dùng JSON.", getattr(result, "cleared_id", None), getattr(result, "replaced_id", None)
    return restored, status_error, getattr(result, "cleared_id", None), getattr(result, "replaced_id", None)
