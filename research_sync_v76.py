"""V7.6 centralized research indicators. No raw conversation or image storage.

The web server is the only database client. Opt-in, authorized cohort scope,
fixed column schema, transaction acknowledgement and immutable conflict checks.
"""
from __future__ import annotations

import csv
import hashlib
import hmac
import io
import json
import re
import ssl
import tempfile
from collections import defaultdict
from dataclasses import dataclass, field

TASKS = ("DE1", "DE2")
KINDS = ("synthetic", "study")
FIELDS = (
    "batch", "kind", "student_code", "task", "session_key", "turn",
    "lesson", "stage", "channel", "gemini_requested", "guard_applied",
    "hint_level", "completed", "closed", "revision",
)
KEY = ("batch", "kind", "session_key", "turn")
LESSONS = {"b13", "b14", "b15", "b16", "b17", "unknown"}
STAGES = {"exploring", "concluded", "writing", "unknown"}
CHANNELS = {"gemini", "verifier", "fallback", "other"}
BOOL_FIELDS = ("gemini_requested", "guard_applied", "completed", "closed")
MAX_TURNS = 150
MAX_PENDING = 600
MAX_QUERY_ROWS = 50000
TABLE = "toan9_khkt.events_v76"


class SyncError(RuntimeError):
    """Safe message: no DSN, database errors, credentials or pupil content."""


@dataclass(frozen=True)
class Config:
    batch: str
    kind: str
    n: int
    dsn: str = field(repr=False)
    token_secret: str = field(repr=False)
    ca_pem: str = field(default="", repr=False)

    @property
    def codes(self):
        return tuple(f"HS{i:02d}" for i in range(1, self.n + 1))


def config_from_secrets(read):
    """Disabled by default. Never silently substitute a temporary database."""
    if str(read("RESEARCH_SYNC_ENABLED") or "").lower().strip() != "true":
        return None
    batch = str(read("RESEARCH_SYNC_BATCH") or "").strip().upper()
    kind = str(read("RESEARCH_SYNC_KIND") or "").strip().lower()
    try:
        n = int(read("RESEARCH_SYNC_N") or 0)
    except (ValueError, TypeError):
        raise SyncError("Số mã HS trong cấu hình chưa hợp lệ.") from None
    dsn = str(read("RESEARCH_SYNC_DSN") or "").strip()
    key = str(read("RESEARCH_SYNC_TOKEN_SECRET") or "")
    if not (re.fullmatch(r"[A-Z][A-Z0-9-]{2,19}", batch)
            and kind in KINDS and 1 <= n <= 100 and dsn and len(key) >= 32):
        raise SyncError("Chưa đủ cấu hình đồng bộ V7.6.")
    if kind == "study" and str(read("RESEARCH_SYNC_STUDY_APPROVED") or "").lower().strip() != "true":
        raise SyncError("Đợt học sinh thật chưa được giáo viên xác nhận đủ điều kiện triển khai.")
    # Production requires authenticated TLS and a dedicated database role.
    # CI uses Config directly on its disposable synthetic local server.
    try:
        from psycopg.conninfo import conninfo_to_dict
        conninfo = conninfo_to_dict(dsn)
    except Exception:
        raise SyncError("Kết nối PostgreSQL chưa được cấu hình đúng.") from None
    if conninfo.get("sslmode") != "verify-full":
        raise SyncError("Máy chủ phải dùng kết nối PostgreSQL xác thực TLS (sslmode=verify-full).")
    # Optional CA contents for hosted services where the teacher cannot upload a file.
    # Keep the existing sslrootcert path configuration compatible.
    ca_pem = str(read("RESEARCH_SYNC_CA_PEM") or "").strip()
    if ca_pem:
        try:
            if len(ca_pem) > 65536 or not ca_pem.isascii():
                raise ValueError()
            ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).load_verify_locations(cadata=ca_pem)
        except (ValueError, ssl.SSLError):
            raise SyncError("Chứng chỉ CA PostgreSQL không hợp lệ.") from None
        ca_pem += "\n"
    return Config(batch, kind, n, dsn, key, ca_pem)


def access_token(cfg, code):
    if code not in cfg.codes:
        raise SyncError("Mã HS không thuộc đợt hiện tại.")
    data = f"toan9-v76|{cfg.kind}|{cfg.batch}|{code}".encode("ascii")
    return hmac.new(cfg.token_secret.encode("utf-8"), data, hashlib.sha256).hexdigest()[:20].upper()


def authorized(cfg, code, token):
    return (code in cfg.codes and isinstance(token, str)
            and bool(re.fullmatch(r"[0-9A-Fa-f]{20}", token.strip()))
            and hmac.compare_digest(access_token(cfg, code), token.strip().upper()))


def scope_valid(cfg, scope):
    return (cfg is not None and isinstance(scope, dict)
            and scope.get("batch") == cfg.batch and scope.get("kind") == cfg.kind
            and scope.get("student_code") in cfg.codes and scope.get("task") in TASKS)


def validate_row(cfg, row, code=None):
    """Every persisted/read row has exactly the closed, categorical schema."""
    if not isinstance(row, dict) or set(row) != set(FIELDS):
        raise SyncError("Bản ghi chỉ số không hợp lệ.")
    if row["batch"] != cfg.batch or row["kind"] != cfg.kind:
        raise SyncError("Bản ghi không thuộc đợt hoặc loại dữ liệu hiện tại.")
    if row["student_code"] not in cfg.codes or (code is not None and row["student_code"] != code):
        raise SyncError("Mã HS không thuộc phạm vi đồng bộ.")
    if (any(not isinstance(row[k], str) for k in ("task", "lesson", "stage", "channel"))
            or row["task"] not in TASKS or row["lesson"] not in LESSONS
            or row["stage"] not in STAGES or row["channel"] not in CHANNELS):
        raise SyncError("Chỉ số phân loại không hợp lệ.")
    if not isinstance(row["session_key"], str) or not re.fullmatch(r"[0-9a-f]{12}", row["session_key"]):
        raise SyncError("Mã phiên không hợp lệ.")
    if (type(row["turn"]) is not int or not 1 <= row["turn"] <= MAX_TURNS
            or type(row["hint_level"]) is not int or not 0 <= row["hint_level"] <= 3):
        raise SyncError("Số lượt hoặc mức hỗ trợ không hợp lệ.")
    if any(type(row[k]) is not bool for k in BOOL_FIELDS) or (row["completed"] and not row["closed"]):
        raise SyncError("Trạng thái kết thúc không hợp lệ.")
    if not isinstance(row["revision"], str) or not re.fullmatch(r"(?:[0-9a-f]{7,40}|unknown)", row["revision"]):
        raise SyncError("Mã phiên bản không hợp lệ.")
    return {k: row[k] for k in FIELDS}


def event_row(cfg, scope, session_key, turn, lesson, stage, source, meta, gemini_requested, revision):
    if not scope_valid(cfg, scope):
        raise SyncError("Chưa xác thực đợt thực nghiệm.")
    meta = meta if isinstance(meta, dict) else {}
    source = str(source).lower()
    reason = str(meta.get("fallback_reason", ""))
    channel = ("gemini" if meta.get("ai_used") else "fallback" if "dự phòng" in source
               else "verifier" if any(x in source for x in ("kiểm chứng", "kiểm soát", "đánh giá", "t3 ·"))
               else "other")
    row = {
        "batch": cfg.batch, "kind": cfg.kind, "student_code": scope["student_code"],
        "task": scope["task"], "session_key": session_key, "turn": turn,
        "lesson": lesson if lesson in LESSONS else "unknown",
        "stage": stage if stage in STAGES else "unknown",
        "channel": channel, "gemini_requested": bool(gemini_requested),
        "guard_applied": bool("kiểm soát" in source or "chống suy luận" in source
                              or reason.startswith(("v58_", "v56_interlesson_", "v57_"))),
        "hint_level": max(0, min(3, int(meta.get("hint_level") or 0))),
        "completed": bool(meta.get("lesson_completed", False)),
        "closed": bool(meta.get("session_closed", False)),
        "revision": revision if isinstance(revision, str)
            and re.fullmatch(r"[0-9a-f]{7,40}", revision) else "unknown",
    }
    return validate_row(cfg, row, scope["student_code"])


def row_key(row):
    return tuple(row[k] for k in KEY)


def merge_pending(cfg, code, *groups):
    out = {}
    for rows in groups:
        if not isinstance(rows, list) or len(rows) > MAX_PENDING:
            raise SyncError("Hàng đợi chỉ số vượt giới hạn.")
        for row in rows:
            checked = validate_row(cfg, row, code)
            key = row_key(checked)
            if key in out and out[key] != checked:
                raise SyncError("Trùng mã lượt nhưng chỉ số khác nhau; cần giáo viên kiểm tra.")
            out[key] = checked
            if len(out) > MAX_PENDING:
                raise SyncError("Hàng đợi chỉ số vượt giới hạn.")
    return list(out.values())


def new_state(scope):
    return {"scope": dict(scope), "pending": [], "acked_turn": 0, "invalid": False,
            "status": "waiting", "last_ack_keys": []}


def ready_to_advance(state, turns, completed):
    return bool(completed and turns > 0 and isinstance(state, dict)
                and not state.get("invalid") and not state.get("pending")
                and state.get("acked_turn") == turns and state.get("status") == "saved")


def _connect(cfg):
    import psycopg
    kw = dict(connect_timeout=5,
              options="-c statement_timeout=7000 -c lock_timeout=4000")
    if not cfg.ca_pem:
        return psycopg.connect(cfg.dsn, **kw)
    # libpq completes TLS authentication during connect. Only the public CA
    # certificate is written into a temporary file, which is always removed.
    with tempfile.NamedTemporaryFile(mode="w", encoding="ascii", prefix="toan9-ca-") as ca:
        ca.write(cfg.ca_pem)
        ca.flush()
        return psycopg.connect(cfg.dsn, sslrootcert=ca.name, **kw)


def save_rows(cfg, code, rows, connect=None):
    """Commit exact rows atomically. A retry never duplicates or overwrites."""
    checked = merge_pending(cfg, code, rows)
    if not checked:
        return []
    columns = ", ".join(FIELDS)
    placeholders = ", ".join(["%s"] * len(FIELDS))
    pred = " AND ".join(f"{k} = %s" for k in KEY)
    sql = (f"INSERT INTO {TABLE} ({columns}) VALUES ({placeholders}) "
           f"ON CONFLICT ({', '.join(KEY)}) DO NOTHING RETURNING 1")
    try:
        with (connect or _connect)(cfg) as conn:
            with conn.cursor() as cur:
                for row in checked:
                    cur.execute(sql, tuple(row[k] for k in FIELDS))
                    if cur.fetchone() is None:
                        cur.execute(f"SELECT {columns} FROM {TABLE} WHERE {pred}", row_key(row))
                        found = cur.fetchone()
                        if found is None or dict(zip(FIELDS, found)) != row:
                            raise SyncError("Trùng mã lượt nhưng nội dung khác; không ghi đè dữ liệu.")
        # The connection context has committed successfully before returning.
        return [row_key(r) for r in checked]
    except SyncError:
        raise
    except Exception:
        raise SyncError("Chưa nhận được xác nhận lưu từ máy chủ; hãy thử đồng bộ lại.") from None


def flush_state(cfg, state, session_key, save=save_rows):
    """Keep all unsent rows on failure; only acknowledge a confirmed commit."""
    if not scope_valid(cfg, state.get("scope")) or state.get("invalid"):
        state["status"] = "error"
        return False
    rows = state.get("pending", [])
    if not rows:
        return state.get("status") == "saved"
    try:
        sent = save(cfg, state["scope"]["student_code"], rows)
        if set(sent) != {row_key(row) for row in rows}:
            raise SyncError("Thiếu xác nhận lưu của một hoặc nhiều lượt.")
    except SyncError:
        state["status"] = "pending"
        return False
    state["last_ack_keys"] = [list(key) for key in sent]
    current_turns = [r["turn"] for r in rows if r["session_key"] == session_key]
    if current_turns:
        previous = state.get("acked_turn", 0)
        if set(range(previous + 1, max(current_turns) + 1)) - set(current_turns):
            state["invalid"] = True
            state["status"] = "error"
            return False
        state["acked_turn"] = max(previous, max(current_turns))
    state["pending"] = []
    state["status"] = "saved"
    return True


def fetch_rows(cfg, connect=None):
    columns = ", ".join(FIELDS)
    try:
        with (connect or _connect)(cfg) as conn:
            with conn.cursor() as cur:
                cur.execute(f"SELECT {columns} FROM {TABLE} WHERE batch=%s AND kind=%s "
                            "ORDER BY student_code, task, session_key, turn LIMIT %s",
                            (cfg.batch, cfg.kind, MAX_QUERY_ROWS + 1))
                rows = cur.fetchall()
        if len(rows) > MAX_QUERY_ROWS:
            raise SyncError("Đợt dữ liệu vượt giới hạn tải; cần giáo viên quản trị xuất theo lô.")
        return [validate_row(cfg, dict(zip(FIELDS, values))) for values in rows]
    except SyncError:
        raise
    except Exception:
        raise SyncError("Chưa đọc được dữ liệu máy chủ. Không hiển thị số 0 thay cho lỗi.") from None


def csv_bytes(cfg, rows, code=None):
    output = io.StringIO(newline="")
    w = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
    w.writeheader()
    for r in rows:
        w.writerow(validate_row(cfg, r, code))
    return output.getvalue().encode("utf-8-sig")


def summarize(cfg, rows):
    attempts = defaultdict(list)
    for row in rows:
        r = validate_row(cfg, row)
        attempts[(r["student_code"], r["task"], r["session_key"])].append(r)
    by_pair = defaultdict(list)
    detail = []
    for (code, task, session), events in sorted(attempts.items()):
        events.sort(key=lambda r: r["turn"])
        last = events[-1]
        result = {"Mã HS": code, "Mã đề": task, "Mã phiên": session,
                  "Số lượt đã lưu": len(events), "Lượt cuối": last["turn"],
                  "T1": sum(r["stage"] == "exploring" for r in events),
                  "T2": sum(r["stage"] == "concluded" for r in events),
                  "T3": sum(r["stage"] == "writing" for r in events),
                  "Mức gợi ý cao nhất": max(r["hint_level"] for r in events),
                  "Hoàn thành": last["completed"], "Đã dừng": last["closed"],
                  "Mã phiên bản": last["revision"]}
        detail.append(result)
        by_pair[(code, task)].append(result)
    grid = []
    complete_pairs = both = duplicate_pairs = 0
    for code in cfg.codes:
        row = {"Mã HS": code}
        complete = 0
        for task in TASKS:
            sessions = by_pair[(code, task)]
            done = any(r["Hoàn thành"] for r in sessions)
            complete += int(done)
            complete_pairs += int(done)
            if len(sessions) > 1:
                duplicate_pairs += 1
            label = ("Hoàn thành" if done else "Đang làm/chưa hoàn thành" if sessions else "Chưa có dữ liệu")
            row[task] = label + (f" ({len(sessions)} lượt học)" if sessions else "")
        both += complete == len(TASKS)
        grid.append(row)
    return {"grid": grid, "detail": detail, "completed_pairs": complete_pairs,
            "both": both, "started": sum(any(by_pair[(code, t)] for t in TASKS) for code in cfg.codes),
            "duplicate_pairs": duplicate_pairs, "event_count": len(rows)}


def signed_backup(cfg, code, rows):
    checked = merge_pending(cfg, code, rows)
    payload = json.dumps(checked, sort_keys=True, separators=(",", ":"))
    mac = hmac.new(cfg.token_secret.encode(), ("toan9-v76-backup|" + payload).encode(), hashlib.sha256).hexdigest()
    return json.dumps({"payload": payload, "mac": mac}, separators=(",", ":")).encode()


def load_signed_backup(cfg, code, data):
    try:
        if len(data) > 1000000:
            raise ValueError()
        obj = json.loads(data)
        payload, mac = obj["payload"], obj["mac"]
        if not isinstance(payload, str) or not isinstance(mac, str) or not re.fullmatch(r"[0-9a-f]{64}", mac):
            raise ValueError()
        expected = hmac.new(cfg.token_secret.encode(), ("toan9-v76-backup|" + payload).encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(mac, expected):
            raise ValueError()
        return merge_pending(cfg, code, json.loads(payload))
    except Exception:
        raise SyncError("Tệp chỉ số dự phòng không hợp lệ hoặc không thuộc đợt này.") from None
