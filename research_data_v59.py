"""Privacy-first, opt-in KHKT research records for Chapter V tutoring.

Only allowlisted *categorical metadata* is exported. No problem, chat text,
image, voice, raw time, full platform ID or personal identifiers leave this
module. Files are generated in memory for local download, not automatically
sent to GitHub, the tutoring API, or the demo server's SQLite database.

The five teacher rubric scores are manually assessed, not predicted by AI.
"""
from __future__ import annotations

import csv
import io
import re
from collections import defaultdict
from statistics import mean

LEGACY_EVENT_SCHEMA = "khkt_events_v1"
EVENT_SCHEMA = "khkt_events_v2"
REVISION_PATTERN = re.compile(r"(?:[0-9a-f]{7,40}|unknown)\Z")
RUBRIC_SCHEMA = "khkt_rubric_v1"
STUDY_CODE_PATTERN = re.compile(r"HS[0-9]{2,3}\Z")
SESSION_PATTERN = re.compile(r"[0-9a-f]{12}\Z")
LESSONS = frozenset(("b13", "b14", "b15", "b16", "b17"))
STAGES = frozenset(("exploring", "concluded", "writing", "unknown"))
CHANNELS = frozenset(("gemini", "verifier", "fallback", "other"))
PHASES = ("Trước", "Sau")
TASK_FORMS = ("A", "B")
RUBRIC_KEYS = (
    "understand_problem",
    "select_method",
    "math_reasoning",
    "self_correction",
    "presentation",
)
RUBRIC_LABELS = {
    "understand_problem": "Hiểu đề và xác định dữ kiện",
    "select_method": "Lựa chọn kiến thức và hướng giải",
    "math_reasoning": "Lập luận toán học có căn cứ",
    "self_correction": "Nhận ra và tự sửa sai",
    "presentation": "Trình bày lời giải",
}
EVENT_COLUMNS = (
    "schema", "study_code", "session_key", "lesson", "turn", "stage",
    "channel", "gemini_requested", "guard_applied", "hint_level",
    "completed", "closed", "revision",
)
LEGACY_EVENT_COLUMNS = EVENT_COLUMNS[:-1]
RUBRIC_COLUMNS = (
    "schema", "study_code", "phase", "form", *RUBRIC_KEYS,
)
CSV_FILE_LIMIT = 1024 * 1024
MAX_ROWS = 3000
MAX_EVENTS_SESSION = 150


def valid_study_code(code: str) -> bool:
    return bool(isinstance(code, str) and STUDY_CODE_PATTERN.fullmatch(code))


def _as_bool(value) -> str:
    if value is True or value in (1, "1"):
        return "1"
    if value is False or value in (0, "0"):
        return "0"
    raise ValueError("Trường boolean chỉ được là 0 hoặc 1.")


def _bounded_integer(value, minimum: int, maximum: int) -> int:
    if isinstance(value, bool):
        raise ValueError("Không được dùng boolean thay điểm hoặc số lượt.")
    try:
        num = int(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("Dữ liệu số nguyên không hợp lệ.") from exc
    if str(num) != str(value).strip() and not isinstance(value, int):
        raise ValueError("Trường số nguyên chứa nội dung không hợp lệ.")
    if not minimum <= num <= maximum:
        raise ValueError("Dữ liệu nằm ngoài giới hạn.")
    return num


def _event_dict(row: dict) -> dict:
    # Migrate legacy files without inventing their deployment version.
    if isinstance(row, dict) and set(row) == set(LEGACY_EVENT_COLUMNS) and row.get("schema") == LEGACY_EVENT_SCHEMA:
        row = {**row, "schema": EVENT_SCHEMA, "revision": "unknown"}
    if not isinstance(row, dict) or set(row) != set(EVENT_COLUMNS):
        raise ValueError("Sai định dạng bảng nhật ký ẩn danh.")
    if row["schema"] != EVENT_SCHEMA:
        raise ValueError("Sai phiên bản nhật ký.")
    if any(row[k] is None for k in EVENT_COLUMNS):
        raise ValueError("Thiếu dữ liệu nhật ký.")
    if not isinstance(row["revision"], str) or not REVISION_PATTERN.fullmatch(row["revision"]):
        raise ValueError("Mã bản triển khai không hợp lệ.")
    if not valid_study_code(row["study_code"]):
        raise ValueError("Mã nghiên cứu phải có dạng HS01 hoặc HS001.")
    if not SESSION_PATTERN.fullmatch(str(row["session_key"])):
        raise ValueError("Mã phiên nghiên cứu không hợp lệ.")
    if row["lesson"] not in LESSONS or row["stage"] not in STAGES:
        raise ValueError("Bài học hoặc trạng thái không được hỗ trợ.")
    if row["channel"] not in CHANNELS:
        raise ValueError("Nguồn phản hồi không hợp lệ.")
    result = dict(row)
    result["turn"] = str(_bounded_integer(row["turn"], 1, MAX_EVENTS_SESSION))
    result["hint_level"] = str(_bounded_integer(row["hint_level"], 0, 3))
    for k in ("gemini_requested", "guard_applied", "completed", "closed"):
        result[k] = _as_bool(row[k])
    if result["completed"] == "1" and result["closed"] != "1":
        raise ValueError("Trạng thái hoàn thành mâu thuẫn.")
    return {k: result[k] for k in EVENT_COLUMNS}


def make_event(*, study_code, session_key, lesson, turn, stage, source,
               meta, gemini_requested, revision="unknown") -> dict:
    """Build a closed-schema row: arbitrary text is never stored."""
    meta = meta if isinstance(meta, dict) else {}
    src = str(source).lower()
    channel = (
        "gemini" if bool(meta.get("ai_used"))
        else "fallback" if "dự phòng" in src
        else "verifier" if any(x in src for x in
                               ("kiểm chứng", "kiểm soát", "đánh giá", "t3 ·"))
        else "other"
    )
    reason = str(meta.get("fallback_reason", ""))
    guard = bool(
        "kiểm soát" in src or "chống suy luận" in src
        or reason.startswith(("v58_", "v56_interlesson_", "v57_"))
    )
    raw = {
        "schema": EVENT_SCHEMA,
        "revision": revision,
        "study_code": study_code,
        "session_key": session_key,
        "lesson": lesson,
        "turn": turn,
        "stage": stage if stage in STAGES else "unknown",
        "channel": channel,
        "gemini_requested": bool(gemini_requested),
        "guard_applied": guard,
        "hint_level": max(0, min(3, int(meta.get("hint_level") or 0))),
        "completed": bool(meta.get("lesson_completed", False)),
        "closed": bool(meta.get("session_closed", False)),
    }
    return _event_dict(raw)


def append_event(rows: list[dict], event: dict) -> list[dict]:
    """Copy-on-write, deduplicate reruns. No mutation of Streamlit history."""
    checked = _event_dict(event)
    old = [_event_dict(x) for x in rows]
    for x in old:
        if x["session_key"] == checked["session_key"] and x["turn"] == checked["turn"]:
            if x != checked:
                raise ValueError("Bản ghi trùng lượt nhưng khác nội dung.")
            return old
    if len(old) >= MAX_EVENTS_SESSION:
        raise ValueError("Đã đạt giới hạn ghi nhật ký; hãy tải dữ liệu hiện có.")
    return old + [checked]


def _export_csv(rows: list[dict], columns: tuple[str, ...], validator) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow(validator(row))
    return output.getvalue().encode("utf-8-sig")


def events_csv(rows: list[dict]) -> bytes:
    return _export_csv(rows, EVENT_COLUMNS, _event_dict)


def _read_csv_bytes(data: bytes, columns: tuple[str, ...], validator, alternate_columns=None) -> list[dict]:
    if not isinstance(data, bytes) or len(data) > CSV_FILE_LIMIT:
        raise ValueError("Tệp CSV không hợp lệ hoặc vượt 1 MB.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("CSV cần dùng UTF-8.") from exc
    inp = io.StringIO(text, newline="")
    reader = csv.DictReader(inp)
    if reader.fieldnames is None or tuple(reader.fieldnames) not in (columns, alternate_columns):
        raise ValueError("Tiêu đề CSV không đúng mẫu nghiên cứu.")
    rows = []
    for row in reader:
        if len(rows) >= MAX_ROWS:
            raise ValueError("Tệp có quá nhiều dòng.")
        rows.append(validator(row))
    return rows


def parse_events_csv(data: bytes) -> list[dict]:
    return _read_csv_bytes(data, EVENT_COLUMNS, _event_dict, LEGACY_EVENT_COLUMNS)


def summarize_events(rows: list[dict]) -> dict:
    """Descriptive use-only metrics; never infer learning effectiveness."""
    checked = [_event_dict(r) for r in rows]
    unique: dict[tuple[str, str, str], dict] = {}
    for r in checked:
        key = (r["study_code"], r["session_key"], r["turn"])
        if key in unique and unique[key] != r:
            raise ValueError("Có bản ghi lượt học trùng mã nhưng khác nội dung.")
        unique[key] = r
    sessions = defaultdict(list)
    for row in unique.values():
        sessions[(row["study_code"], row["session_key"])].append(row)
    completed = sum(
        any(r["completed"] == "1" for r in values)
        for values in sessions.values()
    )
    guards = sum(r["guard_applied"] == "1" for r in unique.values())
    stages = {stage: sum(r["stage"] == stage for r in unique.values())
              for stage in ("exploring", "concluded", "writing")}
    return {
        "sessions": len(sessions),
        "turns": len(unique),
        "sessions_completed": completed,
        "guard_turns": guards,
        "stage_counts": stages,
        "codes": len({k[0] for k in sessions}),
        "revision_counts": {rev: sum(r["revision"] == rev for r in unique.values()) for rev in sorted({r["revision"] for r in unique.values()})},
        "mixed_revision_sessions": sum(len({r["revision"] for r in values}) > 1 for values in sessions.values()),
    }


def _rubric_dict(row: dict) -> dict:
    if not isinstance(row, dict) or set(row) != set(RUBRIC_COLUMNS):
        raise ValueError("Sai định dạng bảng đánh giá.")
    if row["schema"] != RUBRIC_SCHEMA or not valid_study_code(row["study_code"]):
        raise ValueError("Sai phiên bản hoặc mã học sinh ẩn danh.")
    if row["phase"] not in PHASES or row["form"] not in TASK_FORMS:
        raise ValueError("Thời điểm hoặc mẫu đề không hợp lệ.")
    result = {k: row[k] for k in RUBRIC_COLUMNS}
    for k in RUBRIC_KEYS:
        result[k] = str(_bounded_integer(row[k], 0, 3))
    return result


def new_rubric_row(code: str, phase: str, form: str, scores: dict) -> dict:
    return _rubric_dict({
        "schema": RUBRIC_SCHEMA, "study_code": code,
        "phase": phase, "form": form,
        **{k: scores[k] for k in RUBRIC_KEYS},
    })


def rubric_csv(rows: list[dict]) -> bytes:
    return _export_csv(rows, RUBRIC_COLUMNS, _rubric_dict)


def parse_rubric_csv(data: bytes) -> list[dict]:
    return _read_csv_bytes(data, RUBRIC_COLUMNS, _rubric_dict)


def combine_rubrics(*groups: list[dict]) -> list[dict]:
    """Exact duplicate allowed; conflicting scores require teacher resolution."""
    seen = {}
    for group in groups:
        for candidate in group:
            r = _rubric_dict(candidate)
            key = (r["study_code"], r["phase"])
            if key in seen and seen[key] != r:
                raise ValueError(
                    f"Mã {r['study_code']} có hai kết quả {r['phase']} khác nhau. "
                    "Hãy kiểm tra và giữ một bản chính xác."
                )
            seen[key] = r
    return sorted(
        seen.values(), key=lambda r: (r["study_code"], PHASES.index(r["phase"]))
    )


def paired_rubric_summary(rows: list[dict]) -> dict:
    """Teacher-scored matched pre/post descriptives only (no causal claims)."""
    clean = combine_rubrics(rows)
    by_code = defaultdict(dict)
    for r in clean:
        by_code[r["study_code"]][r["phase"]] = r
    pairs = [(d["Trước"], d["Sau"]) for d in by_code.values()
             if all(p in d for p in PHASES)]
    stats = {}
    for k in RUBRIC_KEYS:
        if pairs:
            pre = mean(int(a[k]) for a, b in pairs)
            post = mean(int(b[k]) for a, b in pairs)
            stats[k] = {
                "Trước": round(pre, 3), "Sau": round(post, 3),
                "Chênh lệch": round(post - pre, 3),
            }
    return {
        "matched_count": len(pairs),
        "unpaired_count": len(by_code) - len(pairs),
        "metrics": stats,
        "total_before": mean(sum(int(a[k]) for k in RUBRIC_KEYS) for a,b in pairs) if pairs else None,
        "total_after": mean(sum(int(b[k]) for k in RUBRIC_KEYS) for a,b in pairs) if pairs else None,
        "same_form_pairs": sum(a["form"] == b["form"] for a,b in pairs),
    }


def paired_summary_csv(summary: dict) -> bytes:
    """Aggregated 0–3 means with cohort n; no individual scores or codes."""
    keys = ("criterion", "n_pairs", "mean_before", "mean_after", "observed_delta")
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=keys, lineterminator="\n")
    writer.writeheader()
    if not isinstance(summary, dict):
        raise ValueError("Thiếu bảng tổng hợp.")
    n = _bounded_integer(summary.get("matched_count"), 0, MAX_ROWS)
    if n:
        metrics = summary.get("metrics")
        if not isinstance(metrics, dict):
            raise ValueError("Bảng tổng hợp thiếu số liệu.")
        for rubric_key in RUBRIC_KEYS:
            row = metrics.get(rubric_key)
            if not isinstance(row, dict):
                raise ValueError("Thiếu tiêu chí đánh giá.")
            writer.writerow({
                "criterion": rubric_key, "n_pairs": n,
                "mean_before": row["Trước"],
                "mean_after": row["Sau"],
                "observed_delta": row["Chênh lệch"],
            })
    return buffer.getvalue().encode("utf-8-sig")
