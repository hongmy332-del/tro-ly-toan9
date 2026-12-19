"""Explicit local-only save and restore of a Chapter V tutoring session.

The JSON contains raw pupil text. No automatic server persistence, GitHub
upload, credentials, or personally identifiable account information.
"""
from __future__ import annotations

import json
import re

FORMAT = "tro-ly-toan9-session"
VERSION = 1
MAX_BYTES = 250_000
MAX_MESSAGES = 200
MAX_TEXT = 4000
LESSONS = frozenset({"b13", "b14", "b15", "b16", "b17"})
PHASES = frozenset({"S0", "S1", "S2", "S3"})
FIELDS = (
    "id", "student_code", "problem", "selected_lesson", "related_lessons",
    "relation_status", "problem_from_image", "messages", "phase", "turns",
    "highest_hint", "s0", "s2", "s3_problem", "s3_answer", "started_at",
    "answered_practice_id", "learner_model", "style", "last_source",
    "support_log", "lesson_completed", "session_closed",
    "geometry_observations", "geometry_pending",
)


class ResumeError(ValueError):
    pass


def _json_safe(value):
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def save_session(active: dict) -> bytes:
    if not isinstance(active, dict):
        raise ResumeError("Chưa có lượt học hợp lệ để lưu.")
    # Never export top-level API credentials, telemetry tokens, opt-ins,
    # raw images, or automated research status in this portable backup.
    try:
        payload = {
            "format": FORMAT,
            "version": VERSION,
            "session": {k: _json_safe(active[k]) for k in FIELDS if k in active},
        }
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise ResumeError("Dữ liệu phiên học không hợp lệ.") from exc
    if len(raw) > MAX_BYTES:
        raise ResumeError("Lượt học quá dài để lưu bằng tệp này.")
    return raw


def load_session(raw: bytes) -> dict:
    if not isinstance(raw, bytes) or len(raw) > MAX_BYTES:
        raise ResumeError("Tệp phiên học không hợp lệ hoặc vượt quá 250 KB.")
    def reject_constant(value):
        raise ValueError("Non-finite JSON")
    def unique_keys(pairs):
        out = {}
        for k,v in pairs:
            if k in out:
                raise ValueError("Duplicate JSON key")
            out[k] = v
        return out
    try:
        payload = json.loads(raw.decode("utf-8"), parse_constant=reject_constant, object_pairs_hook=unique_keys)
    except (ValueError, UnicodeError, RecursionError):
        raise ResumeError("Không đọc được tệp JSON phiên học.") from None
    if not isinstance(payload, dict) or payload.get("format") != FORMAT or payload.get("version") != VERSION:
        raise ResumeError("Đây không phải tệp lưu phiên học đúng định dạng.")
    data = payload.get("session")
    if not isinstance(data, dict):
        raise ResumeError("Thiếu thông tin lượt học.")
    code = data.get("student_code")
    if not isinstance(code, str) or not re.fullmatch(r"[A-Za-z0-9_-]{3,10}", code):
        raise ResumeError("Mã học sinh trong tệp không hợp lệ.")
    problem = data.get("problem")
    if not isinstance(problem, str) or not (15 <= len(problem) <= 2500):
        raise ResumeError("Đề toán trong tệp không hợp lệ.")
    lesson = data.get("selected_lesson")
    if lesson is not None and (not isinstance(lesson,str) or lesson not in LESSONS):
        raise ResumeError("Bài học trong tệp không hợp lệ.")
    messages = data.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= MAX_MESSAGES:
        raise ResumeError("Lịch sử hội thoại không hợp lệ.")
    for m in messages:
        if not isinstance(m, dict) or m.get("role") not in ("assistant", "student"):
            raise ResumeError("Tin nhắn trong tệp không hợp lệ.")
        if not isinstance(m.get("text"), str) or len(m["text"]) > MAX_TEXT:
            raise ResumeError("Nội dung tin nhắn không hợp lệ.")
    if not isinstance(data.get("phase"),str) or data["phase"] not in PHASES:
        raise ResumeError("Giai đoạn học không hợp lệ.")
    turns = data.get("turns")
    if type(turns) is not int or turns < 0 or turns > MAX_MESSAGES:
        raise ResumeError("Số lượt trao đổi không hợp lệ.")
    if type(data.get("lesson_completed")) is not bool or type(data.get("session_closed")) is not bool:
        raise ResumeError("Trạng thái hoàn thành không hợp lệ.")
    if data["lesson_completed"] and not data["session_closed"]:
        raise ResumeError("Trạng thái hoàn thành mâu thuẫn.")
    model = data.get("learner_model")
    if not isinstance(model, dict):
        raise ResumeError("Dữ liệu tiến trình học không hợp lệ.")
    stage = (model.get("pedagogy_state") or {})
    if not isinstance(stage, dict) or stage.get("stage", "exploring") not in ("exploring", "concluded", "writing"):
        raise ResumeError("Trạng thái T1–T3 không hợp lệ.")
    if not isinstance(data.get("support_log", []), list) or not isinstance(data.get("geometry_observations", []), list):
        raise ResumeError("Nhật ký hỗ trợ không hợp lệ.")
    if not isinstance(data.get("related_lessons", []), list) or any(not isinstance(x,str) or x not in LESSONS for x in data.get("related_lessons", [])):
        raise ResumeError("Danh sách bài học không hợp lệ.")
    try:
        cleaned = {k: _json_safe(data[k]) for k in FIELDS if k in data}
    except (TypeError, ValueError, RecursionError) as exc:
        raise ResumeError("Dữ liệu phiên học không hợp lệ.") from exc
    # Never reactivate opt-ins or previous uploads after importing untrusted
    # local JSON. Gemini remains off until the pupil opts in again.
    cleaned.update({
        "use_ai": False, "research_enabled": False, "research_events": [],
        "research_error": False, "research_session_key": "",
        "test_sync": False, "test_last_event": None, "test_last_upload": None,
        "chosen_exercise": None, "geometry_pending": False,
    })
    defaults = {
        "id": "restored", "related_lessons": [], "relation_status": "",
        "problem_from_image": False, "highest_hint": None,
        "s0": "", "s2": "", "s3_problem": "", "s3_answer": "",
        "started_at": "", "answered_practice_id": None,
        "style": "Gợi mở vừa sức", "last_source": "Khôi phục tệp học tập",
        "support_log": [], "geometry_observations": [],
    }
    for key, default in defaults.items():
        cleaned.setdefault(key, default)
    return cleaned
