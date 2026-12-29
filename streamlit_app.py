"""Trợ lý gợi mở Toán 9 – ứng dụng Streamlit đa phân hệ.
Giai đoạn: bản thử nghiệm sư phạm, không chấm điểm trước–sau tự động.
"""
from __future__ import annotations

import hmac
import hashlib
import html
import json
import re
import uuid
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from ui_v73 import apply_visual_theme, sidebar_navigation, render_home, render_library, navigate
from ui_v74 import apply_inner_theme, page_header, panel_title, stage_strip, tutor_jump_links

from math_tasks import TASKS
from circle_curriculum import TOPIC_NAME, LESSONS, EXERCISES, guess_lesson, lesson_exercises
from interlesson_router_v56 import detect_linked_lessons
from tutor_runtime import ask_tutor, next_self_practice
from release_info import deployed_revision
from telemetry_v55 import event_from_turn, upload_event, VIEW_URL
from research_data_v59 import make_event, append_event
from research_ui_v59 import (student_research_opt_in, student_research_download, teacher_research_panel)
from research_sync_v76 import new_state as v76_new_state, scope_valid as v76_scope_valid
from lesson_handoff_v761 import handoff_mode, fallback_backup, backup_confirmed
from research_sync_ui_v76 import configured_sync, student_choice, student_status, sync_turn, teacher_panel as v76_teacher_panel
from pedagogy_audit_v55 import audit_turn
from session_resume_v591 import save_session, load_session, ResumeError
from browser_autosave_v592 import mount_browser_autosave
from image_reader import (
    read_math_image, read_student_work_image, read_student_diagram_image,
    ImageReadingError, MAX_IMAGE_BYTES,
)
from geometry_diagram_v57 import match_diagram, render_diagram
from geometry_image_input import normalize_diagram_description, strip_empty_image_description
from math_tools import MODEL_LABELS, LESSON_DEFAULT, geometry_html
try:
    from math_tools import circle_observation_html
except ImportError:
    # Compatibility during Streamlit Cloud's incremental module reload:
    # avoid a full-app startup failure if math_tools.py is cached at V5.3.
    def circle_observation_html(R: int, r: int, d: int) -> str:
        from math_tools import classify_two_circles
        classify_two_circles(R, r, d)
        if any(type(v) is not int for v in (R, r, d)):
            raise ValueError("Thông số phải là số nguyên.")
        if not (1 <= R <= 7 and 1 <= r <= 7 and 0 <= d <= 14):
            raise ValueError("Thông số ngoài phạm vi mô phỏng.")
        low, high = min(-R, d-r), max(R, d+r)
        scale = min(26.0, 560.0 / max(1, high-low), 115.0 / max(R, r))
        ox, oy = 350 - scale * (low+high) / 2, 142
        ex = ox + d * scale
        return f"""<!doctype html><html lang="vi"><meta charset="utf-8">
<style>body{{margin:0;background:#fbfdff}}svg{{width:100%;display:block}}</style>
<svg viewBox="0 0 700 285" role="img" aria-label="Hai đường tròn bán kính {R}, {r}, khoảng cách tâm {d}">
<line x1="50" y1="{oy}" x2="650" y2="{oy}" stroke="#d5dfe9"/>
<circle cx="{ox}" cy="{oy}" r="{R*scale}" stroke="#2377c2" fill="none" stroke-width="3"/>
<circle cx="{ex}" cy="{oy}" r="{r*scale}" stroke="#0a9b9a" fill="none" stroke-width="3"/>
<circle cx="{ox}" cy="{oy}" r="4" fill="#183653"/>
<circle cx="{ex}" cy="{oy}" r="4" fill="#183653"/>
<text x="{ox+7}" y="{oy-8}" font-size="14">O</text>
<text x="{ex+7}" y="{oy-8}" font-size="14">O′</text>
</svg>"""
from geometry_evidence import check_circle_prediction, geometry_insight, geometry_next_prompt
from voice_reader import transcribe_math_audio, AudioReadingError, MAX_AUDIO_BYTES
import streamlit.components.v1 as components
from tutor_engine import feedback_on_attempt, generate_hint, secret_value, is_substantive_attempt, chat_response, ai_is_enabled, review_reasoning, gemini_connection_test
from storage import (all_assessments, all_sessions, assessment_summary,
                     save_assessment, to_csv_bytes, upsert_session)

st.set_page_config(
    page_title="Trợ lý gợi mở Toán 9", page_icon="📘", layout="wide",
    initial_sidebar_state="auto"
)
st.markdown("""
<style>
:root{--ink:#19345c;--muted:#67819c;--blue:#1558c0;--cyan:#12a5b5;--purple:#7561cd;--soft:#f6f9ff}
html,body,[class*="css"],.stApp{font-family:'Be Vietnam Pro',system-ui,-apple-system,sans-serif!important}
.stApp{background:linear-gradient(135deg,#f8fbff 0%,#fff 54%,#f7fcfc 100%);color:#21344e}
.block-container{max-width:1440px;padding-top:.85rem;padding-bottom:2rem}
[data-testid="stSidebar"]{background:linear-gradient(175deg,#e9f3ff 0%,#f1f8ff 70%,#effaf8 100%);border-right:1px solid #dce8f5}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2{color:#11396f}
[data-testid="stSidebar"] label{font-weight:600}
h1,h2,h3{letter-spacing:-.03em;color:#12396b}
.stButton>button[kind="primary"],.stFormSubmitButton>button[kind="primary"]{background:linear-gradient(110deg,#1363d6,#119db4)!important;border:0!important;color:#fff!important;box-shadow:0 8px 18px rgba(20,90,180,.17);border-radius:12px!important;font-weight:700}
.stButton>button,.stDownloadButton>button,.stFormSubmitButton>button{border-radius:12px!important;min-height:2.6rem;transition:transform .15s ease,box-shadow .15s ease}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-1px);box-shadow:0 7px 16px rgba(30,80,145,.10)}
[data-testid="stTextArea"] textarea,[data-testid="stTextInput"] input{border-radius:12px!important;border-color:#cfddec!important}
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px!important;background:#fff}
[data-testid="stChatMessage"]{border-radius:15px;padding:10px 14px;margin:8px 0;border:1px solid #e3eaf7}
[data-testid="stProgress"]{margin-top:12px}
.hero{position:relative;overflow:hidden;border-radius:24px;padding:32px 36px;margin:0 0 20px;
background:radial-gradient(circle at 86% 18%,rgba(114,231,224,.24) 0,transparent 30%),linear-gradient(115deg,#113775,#155ec8 63%,#1595ae);color:#fff;box-shadow:0 14px 30px rgba(16,76,153,.16)}
.hero:after{content:'∑  π  √  x²';position:absolute;right:15px;bottom:-30px;color:#d5fbff;opacity:.16;transform:rotate(-13deg);font-size:72px;letter-spacing:12px;white-space:nowrap}
.hero h1{color:white;font-size:clamp(1.65rem,3.6vw,2.5rem);font-weight:800;margin:7px 0 9px;letter-spacing:-.035em}
.hero p{color:#eefaff;font-size:clamp(.85rem,1.2vw,1.02rem);line-height:1.75;margin:0}
.eyebrow{display:inline-block;background:rgba(255,255,255,.18);color:white;border:1px solid rgba(255,255,255,.24);padding:6px 11px;border-radius:100px;font-size:.78rem;font-weight:700}
.phase-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:18px 0 28px}
.phase-card{min-width:0;min-height:118px;border-radius:17px;padding:17px 14px;background:white;border:1px solid #e2ebf7;box-shadow:0 5px 16px rgba(49,95,163,.05)}
.phase-card .tag{display:block;font-weight:800;letter-spacing:.05em;font-size:.71rem;color:#506c96;margin-bottom:7px}
.phase-card .title{color:#173963;font-size:1rem;font-weight:800;line-height:1.5}
.phase-card .desc{font-size:.78rem;color:#687f9c;line-height:1.55;margin-top:5px}
.task{background:#fff;border:1px solid #cfdff2;border-left:5px solid #159eb6;border-radius:16px;padding:20px 23px;margin:12px 0 20px;font-size:1.06rem;line-height:1.85;box-shadow:0 4px 14px rgba(35,90,145,.05)}
.notice{padding:14px 17px;background:#f3f8ff;border-radius:14px;border:1px solid #d6e4f6}
.stage-tag{display:inline-block;padding:6px 12px;border-radius:9px;color:#13539c;background:#e5f2ff;font-size:.78rem;font-weight:800;margin-right:8px}
.stage-title{font-size:1.3rem;font-weight:800;color:#163c70;line-height:1.4}
.stage-steps{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:12px 0 22px}
.stage-step{padding:10px 6px;text-align:center;border-radius:10px;color:#68819a;background:#edf4fa;font-size:.76rem;font-weight:700;line-height:1.45}
.stage-step.done{background:#e5f8f4;color:#0d8378}
.stage-step.active{background:#155fbe;color:#fff;box-shadow:0 5px 13px rgba(20,83,170,.16)}
.section-kicker{font-size:.85rem;color:#527194;text-transform:uppercase;letter-spacing:.06em;font-weight:800}
.lesson-card{padding:5px 2px 6px}
.lesson-title{font-weight:800;font-size:1.07rem;color:#15396a;min-height:3.1em}
.lesson-meta{color:#7188a0;font-size:.84rem}
.foot{font-size:.8rem;color:#7a8ea3;text-align:center;margin-top:45px;padding:14px;border-top:1px solid #edf1f7}
@media(max-width:740px){.block-container{padding:1.0rem .75rem 2rem}.hero{padding:24px 20px;border-radius:20px}.hero:after{font-size:38px;right:5px;bottom:-10px}.phase-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.phase-card{padding:12px;min-height:111px}.stage-steps{grid-template-columns:repeat(2,1fr)}.task{padding:14px 17px;font-size:1rem}}
@media(prefers-reduced-motion:reduce){.stButton>button{transition:none!important}}
.topic-intro{margin:20px 0 10px;padding:24px;border:1px solid #d9e7ff;border-radius:18px;background:linear-gradient(125deg,#f2f7ff,#f0fcff)}
.topic-intro h3{margin:8px 0;font-size:1.25rem}.topic-intro p{color:#516c88;margin-bottom:0}
.topic-eyebrow{font-size:.77rem;letter-spacing:.05em;font-weight:800;color:#006b91}
.topic-hero{padding:26px 30px;border-radius:22px;margin-bottom:22px;background:linear-gradient(110deg,#194183,#206dd9 55%,#12a4b9);color:white;box-shadow:0 12px 22px rgba(21,90,156,.15)}
.topic-hero h2{color:white;margin:7px 0;font-size:clamp(1.45rem,3vw,2.15rem)}
.topic-hero p{color:#ebfcff;line-height:1.65}.topic-hero span{font-size:.75rem;font-weight:800;letter-spacing:.06em;color:#d5eafc}
.topic-step-row{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:16px 0}
.topic-step-row span{background:#eef6ff;border:1px solid #dbe9f8;padding:10px 8px;border-radius:12px;text-align:center;color:#254d7d;font-size:.78rem;font-weight:700}
@media(max-width:740px){.topic-hero{padding:20px}.topic-step-row{grid-template-columns:repeat(2,1fr)}}

/* V4.2 – hai khu vực học tập: hội thoại và gợi mở */
.tutor-pane-heading{font-size:1.1rem;font-weight:800;color:#103965;margin:0 0 .4rem}
.tutor-pane-note{font-size:.82rem;color:#627b96;line-height:1.55;margin-bottom:.8rem}
.tutor-focus{padding:13px 15px;border-radius:13px;border:1px solid #c9e8ee;background:#eefbfa;margin:10px 0;color:#164c58;line-height:1.65}
.tutor-focus strong{color:#087789}
.tutor-progress{padding:12px 14px;border-radius:12px;background:#f3f7fd;color:#284d7a;border:1px solid #dfe8f7;font-size:.86rem;margin-bottom:12px}
.tutor-divider{height:1px;background:#e2eaf5;margin:14px 0}
/* Trong khung chat, tập trung vào cuộc trao đổi; không biến mỗi tin thành một thẻ cao */
[data-testid="stChatMessage"]{margin:6px 0;padding:9px 11px;border-radius:12px}
@media(max-width:740px){.tutor-pane-heading{font-size:1rem}.tutor-progress{font-size:.78rem}}
</style>
""", unsafe_allow_html=True)

# V5.0: không gian học sinh ưu tiên hội thoại; sidebar được thu gọn thủ công.
st.markdown("""
<style>
[data-testid="stSidebar"]{min-width:240px!important;max-width:260px!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label{font-size:.91rem}
[data-testid="stAppViewContainer"] .block-container{max-width:1450px;padding-top:.65rem}
.v5-topbar{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:13px 20px;margin:0 0 12px;border-radius:14px;background:linear-gradient(105deg,#173d7d,#1d70b7 75%,#159cab);color:white}
.v5-brand{font-weight:800;letter-spacing:-.025em;font-size:1.05rem;color:#fff}
.v5-subbrand{font-weight:500;font-size:.78rem;color:#e7f5fc;text-align:right}
.v5-phases{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;margin:9px 0 17px}
.v5-phase{background:#f1f5fa;border:1px solid #e2eaf3;color:#6b829a;text-align:center;border-radius:10px;padding:10px 6px;font-size:.78rem;font-weight:700}
.v5-phase.is-active{background:#dcefff;border-color:#8bbbe4;color:#0c4e88;box-shadow:inset 0 0 0 1px #8bbbe4}
.v5-phase.is-done{background:#eaf8f1;border-color:#c8e6d6;color:#18805a}
.v5-pane-label{font-weight:800;font-size:1.08rem;color:#17426c;padding:1px 0 12px}
[data-testid="stChatMessage"]{padding:10px 12px;margin:6px 0;background:transparent;border:0;border-radius:11px}
[data-testid="stChatMessage"] [data-testid="stChatMessageContent"] p{line-height:1.65}
[data-testid="stChatInput"]{border-radius:13px}
@media (max-width:850px){.v5-topbar{display:block;padding:13px 15px}.v5-subbrand{text-align:left;margin-top:3px}.v5-phases{grid-template-columns:repeat(2,minmax(0,1fr))}.v5-phase{font-size:.76rem}.v5-pane-label{font-size:1rem}}
</style>
""", unsafe_allow_html=True)


apply_visual_theme()
apply_inner_theme()

def append_math_symbol(key: str, symbol: str):
    """Callback chạy trước khi widget tạo nên có thể sửa nội dung ô nháp an toàn."""
    st.session_state[key] = (str(st.session_state.get(key, "")) + symbol)[:1400]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_state():
    defaults = {
        "screen": "Trang chủ", "student_code": "", "session": None,
        "messages": [], "awaiting_attempt": False, "last_attempt": "",
        "teacher_authorized": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def student_code_valid(code):
    return bool(re.fullmatch(r"HS\d{2,3}", code.upper().strip()))


def save_current():
    if st.session_state.session:
        upsert_session(st.session_state.session)


def make_session(code, task_id, support_mode):
    return {
        "session_id": str(uuid.uuid4()), "student_code": code.upper(),
        "task_id": task_id, "started_at": now(), "s0": "", "s0_type": "A",
        "hints": [], "attempts": [], "s2": "", "s3": "", "highest_hint": 0,
        "status": "S0", "support_mode": support_mode, "ai_enabled": False,
    }


def task_box(task_text):
    st.markdown(f'<div class="task">{html.escape(task_text)}</div>', unsafe_allow_html=True)


def stage_header(stage_id, title, subtitle=""):
    st.markdown(f'<span class="stage-tag">{html.escape(stage_id)}</span><span class="stage-title">{html.escape(title)}</span>', unsafe_allow_html=True)
    if subtitle:
        st.caption(subtitle)


def stage_navigation(status):
    names = [("S0", "Tự tư duy"), ("S1", "Gợi mở"), ("S2", "Phản biện"), ("S3", "Vận dụng")]
    order = ["S0", "S1", "S2", "S3", "Hoàn tất"]
    index = order.index(status) if status in order else 0
    items = []
    for i, (key, label) in enumerate(names):
        css = "active" if i == index else "done" if i < index else ""
        items.append(f'<div class="stage-step {css}">{key} · {label}</div>')
    st.markdown('<div class="stage-steps">' + ''.join(items) + '</div>', unsafe_allow_html=True)


def home():
    render_home(LESSONS, EXERCISES)


def library_page():
    render_library(LESSONS, lesson_exercises)


def start_or_continue():
    s = st.session_state.session
    if s is not None:
        task = TASKS[s["task_id"]]
        head = st.columns([4, 1])
        with head[0]:
            st.title(f"📖 {task['title']}")
            st.caption(f"Mã: {s['student_code']} · ID lượt học: {s['session_id'][:8]} · Phương thức: {s['support_mode']}")
        with head[1]:
            if st.button("↺ Đổi bài", type="secondary", help="Bắt đầu lượt học mới; lượt trước giữ trong cơ sở dữ liệu thử nghiệm"):
                st.session_state.session = None
                st.session_state.messages = []
                st.session_state.awaiting_attempt = False
                st.session_state.pop("s0_data", None)
                st.session_state.pop("s0_try", None)
                st.rerun()
        stages = ["S0", "S1", "S2", "S3", "Hoàn tất"]
        curr = stages.index(s["status"]) if s["status"] in stages else 0
        st.progress(curr / 4, text=f"Tiến trình của em: {s['status']}")
        stage_navigation(s['status'])
        if s["status"] == "S0": stage_s0(s, task)
        elif s["status"] == "S1": stage_s1(s, task)
        elif s["status"] == "S2": stage_s2(s, task)
        elif s["status"] == "S3": stage_s3(s, task)
        else: stage_complete(s, task)
        return
    st.title("📖 Bắt đầu lượt học")
    st.write("Học sinh dùng mã do giáo viên cấp (HS01, HS02, …); không nhập họ tên hoặc dữ liệu cá nhân.")
    with st.form("new_student"):
        code = st.text_input("Mã học sinh", value=st.session_state.student_code or "HS01", max_chars=5)
        labels = {k: v["title"] for k, v in TASKS.items()}
        options = list(TASKS)
        default_id = st.session_state.get("pref_task", "circles")
        idx = options.index(default_id) if default_id in options else 0
        task_id = st.selectbox("Chủ đề", options, index=idx, format_func=lambda k: labels[k])
        support = st.selectbox("Hình thức sử dụng", ["Chatbot cá nhân", "Chatbot nhóm", "Máy chiếu chung", "Thẻ giấy đối chiếu"])
        st.caption("Giáo viên cần thực hiện quy trình xin phép phù hợp trước khi dùng với học sinh. Mã học sinh không thay thế cơ chế xác thực người dùng.")
        can_ai = bool(secret_value("GEMINI_API_KEY")) and secret_value("ENABLE_GEMINI_FOR_STUDENTS").lower() in ("true", "1", "yes")
        choose_ai = st.checkbox("Dùng Gemini để điều chỉnh câu hỏi gợi mở (có gửi nội dung S0/S1 đến nhà cung cấp AI)", disabled=not can_ai)
        if not can_ai:
            st.caption("Chế độ Gemini chưa được giáo viên bật; hiện ứng dụng chỉ dùng bộ gợi ý đã biên soạn.")
        accept = st.checkbox("Tôi đã được giáo viên hướng dẫn và sẽ chỉ nhập nội dung học tập, không nhập thông tin riêng tư")
        go = st.form_submit_button("Bắt đầu S0", type="primary", use_container_width=True)
    if go:
        if not student_code_valid(code):
            st.error("Mã phải theo dạng HS01, HS02,… (2–3 chữ số).")
        elif not accept:
            st.warning("Cần xác nhận đã đọc hướng dẫn sử dụng an toàn.")
        else:
            st.session_state.student_code = ""
            st.session_state.session = make_session(code.upper().strip(), task_id, support)
            st.session_state.session["ai_enabled"] = bool(choose_ai)
            st.session_state.pop("s0_data", None)
            st.session_state.pop("s0_try", None)
            st.session_state.messages = []
            st.session_state.awaiting_attempt = False
            st.session_state.last_attempt = ""
            st.rerun()


def stage_s0(s, task):
    stage_header("S0", "Tự phân tích và đề xuất hướng giải", "Chưa có gợi ý chatbot. Em hãy viết những gì đã thử, kể cả khi chưa giải được.")
    task_box(task["s0"])
    with st.form("s0_form"):
        st.text_area("1. Dữ kiện và yêu cầu bài toán", key="s0_data", height=100,
                     placeholder="Ví dụ: R = ...; r = ...; d = ...; cần xác định ...")
        st.text_area("2. Hướng giải đã thử hoặc điểm em đang vướng", key="s0_try", height=135,
                     placeholder="Em nghĩ... vì... / Em chưa biết dùng điều kiện nào...")
        received_help = st.checkbox("Em đã được giáo viên hỗ trợ đọc hiểu/kiến thức nền trước khi viết S0")
        save = st.form_submit_button("Lưu S0 và sang S1", type="primary")
    if save:
        data = st.session_state.s0_data.strip()
        attempt = st.session_state.s0_try.strip()
        if len(data) < 8 or len(attempt) < 10:
            st.warning("Em hãy ghi đủ dữ kiện, yêu cầu và ít nhất một bước đã thử hoặc một khó khăn cụ thể.")
        else:
            s["s0"] = "Dữ kiện/yêu cầu: " + data + "\nHướng giải/điểm vướng: " + attempt
            s["s0_type"] = "B" if received_help else "A"
            s["status"] = "S1"
            st.session_state.last_attempt = attempt
            save_current()
            st.rerun()


def stage_s1(s, task):
    stage_header("S1", "Trò chuyện cùng trợ lý gợi mở",
                 "Trợ lý không đưa đáp án. Em hãy chia sẻ bước làm, nhận câu hỏi hỗ trợ và thử tự điều chỉnh.")
    with st.expander("📖 Xem lại bài toán và suy nghĩ ban đầu"):
        st.write(task["s0"])
        st.write("**Bài làm S0 của em:**", s["s0"])

    highest = s["highest_hint"]
    ai_on = bool(s.get("ai_enabled")) and ai_is_enabled()
    if not ai_on and ai_is_enabled():
        st.info("Gemini đã được giáo viên cấu hình, nhưng lượt học này chưa chọn dùng AI. Em có thể bật tại đây để trợ lý đọc bước giải vừa viết.")
        consent_ai = st.checkbox("Tôi đồng ý dùng câu trả lời học tập ẩn danh để Gemini đặt câu hỏi (không nhập thông tin cá nhân)", key="consent_ai_mid_session")
        if st.button("🤖 Bật Gemini cho lượt học hiện tại", disabled=not consent_ai):
            s["ai_enabled"] = True
            save_current()
            st.rerun()
    elif not ai_is_enabled():
        st.caption("Hiện Gemini chưa bật trong Settings → Secrets. Bộ câu hỏi thích ứng theo lỗi phổ biến vẫn hoạt động; đây không phải AI ngôn ngữ tự nhiên.")
    status_cols = st.columns([1.2, 2, 1.8])
    with status_cols[0]:
        st.metric("Mức gợi ý", f"{highest}/3")
    with status_cols[1]:
        st.caption("Chế độ hỗ trợ")
        st.markdown("🤖 **AI Gemini + câu hỏi dự phòng**" if ai_on else "📘 **Ngân hàng câu hỏi giáo viên**")
    with status_cols[2]:
        st.caption("Quyền tự lựa chọn")
        st.markdown("**Không cần gợi ý → sang S2**")

    if s["highest_hint"] >= 3:
        st.info("Em đã nhận tối đa ba mức gợi ý. Hãy viết cách làm của mình và chuyển sang S2 khi sẵn sàng.")
    elif st.session_state.awaiting_attempt:
        st.warning("📝 Sau gợi ý vừa nhận, em hãy viết một bước suy nghĩ của riêng mình trong khung hội thoại để mở mức tiếp theo.")
    cols = st.columns([1.2, 1.0])
    with cols[0]:
        next_level = highest + 1
        if st.button(f"✨ Nhận gợi ý mức {next_level}" if highest < 3 else "Đã đủ 3 mức gợi ý",
                     type="primary", use_container_width=True,
                     disabled=(highest >= 3 or st.session_state.awaiting_attempt)):
            task_for_engine = dict(task, id=s["task_id"])
            with st.spinner("Đang tìm câu hỏi đúng chỗ em vướng...") if ai_on else st.empty():
                hint, src, error_type = generate_hint(
                    task_for_engine, next_level,
                    st.session_state.last_attempt or s["s0"], use_ai=ai_on
                )
            s["highest_hint"] = next_level
            s["hints"].append({"level": next_level, "text": hint, "source": src,
                               "error_hint": error_type, "time": now()})
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"**🧭 Gợi ý mức {next_level}:** {hint}\n\n_{src}_"
            })
            st.session_state.awaiting_attempt = True
            save_current()
            st.rerun()
    with cols[1]:
        if st.button("Tiếp tục sang S2 →", use_container_width=True):
            s["status"] = "S2"
            save_current()
            st.rerun()

    st.markdown("### 💬 Cuộc trao đổi")
    if not st.session_state.messages:
        st.info("Em có thể bấm nhận gợi ý hoặc viết một ý tưởng mới để trợ lý hỏi lại theo suy nghĩ của em.")
    for message in st.session_state.messages:
        with st.chat_message(message["role"], avatar="🧑‍🎓" if message["role"] == "user" else "🤖"):
            st.markdown(message["content"])
    st.caption("Ví dụ: ‘Em nghĩ hai đường tròn cắt nhau vì d < R + r’, hoặc ‘Em chưa biết điều kiện nào còn thiếu’. Không cần viết quá dài.")
    prompt = st.chat_input("Nhắn bước em đã thử hoặc điều chưa hiểu...")
    if prompt:
        prompt = prompt.strip()[:1200]
        if prompt:
            s["attempts"].append({"time": now(), "text": prompt})
            st.session_state.messages.append({"role": "user", "content": prompt})
            task_for_engine = dict(task, id=s["task_id"])
            with st.spinner("Trợ lý đang đọc suy nghĩ của em...") if ai_on else st.empty():
                reply, source = chat_response(task_for_engine, prompt, use_ai=ai_on,
                                              level=max(1, s["highest_hint"]))
            st.session_state.messages.append({"role": "assistant", "content": reply + "\n\n_" + source + "_"})
            # Trợ lý đối thoại theo lời học sinh cũng là một hình thức gợi ý.
            # Nếu trước đó chưa mở gợi ý, gán mức 1 để nhật ký không đánh giá thiếu hỗ trợ.
            given_hint = is_substantive_attempt(prompt)
            if given_hint and s["highest_hint"] == 0:
                s["highest_hint"] = 1
                s["hints"].append({"level": 1, "text": reply, "source": source,
                                   "error_hint": "qua_hội_thoại", "time": now()})
                st.session_state.awaiting_attempt = True
            elif given_hint:
                s["hints"].append({"level": s["highest_hint"], "text": reply, "source": source,
                                   "error_hint": "qua_hội_thoại", "time": now()})
                st.session_state.awaiting_attempt = False
            st.session_state.last_attempt = prompt
            save_current()
            st.rerun()


def stage_s2(s, task):
    stage_header("S2", "Kiểm chứng và phản biện cùng trợ lý",
                 "Em viết lập luận của mình, rồi có thể xin một câu hỏi phản biện để tự kiểm tra trước khi nộp. Không chấm điểm tự động.")
    task_box(task["s0"])
    with st.expander("📋 Các câu hỏi tự kiểm tra của giáo viên", expanded=False):
        for c in task["s2_check"]:
            st.write("• " + c)

    ai_on = bool(s.get("ai_enabled")) and ai_is_enabled()
    if ai_on:
        st.caption("🤖 Phản biện bằng Gemini nếu kết nối thành công; nếu không, dùng câu hỏi dự phòng.")
    elif ai_is_enabled():
        st.info("Gemini đã cấu hình nhưng lượt học chưa bật AI. Bạn có thể bật tại S2 mà không cần làm lại S0.")
        agree = st.checkbox("Tôi đồng ý gửi chỉ nội dung bài Toán 9 không có thông tin cá nhân cho Gemini", key="s2_ai_consent")
        if st.button("🤖 Bật Gemini để phản biện S2", disabled=not agree):
            s["ai_enabled"] = True
            save_current()
            st.rerun()
    else:
        st.caption("📘 Phản biện bằng câu hỏi thích ứng dự phòng. Để dùng Gemini, giáo viên cần bật ENABLE_GEMINI_FOR_STUDENTS trong Secrets trước.")
    sid = s["session_id"][:10]
    draft = st.text_area(
        "Lời giải / lập luận em muốn kiểm tra", key=f"s2_draft_{sid}",
        height=210, value=s.get("s2", ""),
        placeholder="Ví dụ: Em kết luận hai đường tròn cắt nhau vì d < R + r..."
    )
    reviews = [item for item in s["hints"] if item.get("phase") == "S2"]
    if reviews:
        st.markdown("**Những câu hỏi phản biện đã nhận:**")
        for i, item in enumerate(reviews, 1):
            st.info(f"**Câu hỏi {i}:** {item['text']}\n\n_{item.get('source', 'Câu hỏi tự kiểm tra')}_")
        st.caption("Hãy bổ sung lập luận của em vào ô bên trên trước khi hoàn tất.")
    a, b = st.columns(2)
    with a:
        ask = st.button(
            f"🔎 Hỏi phản biện ({len(reviews)}/2)",
            disabled=len(reviews) >= 2, use_container_width=True
        )
    with b:
        submitted = st.button("✅ Lưu S2 và sang S3", type="primary", use_container_width=True)
    if ask:
        if len(draft.strip()) < 18:
            st.warning("Em hãy viết một bước suy luận cụ thể trước khi yêu cầu trợ lý phản biện.")
        else:
            task_for_engine = dict(task, id=s["task_id"])
            with st.spinner("Đang lựa chọn câu hỏi phản biện theo lập luận của em...") if ai_on else st.empty():
                q, source, diagnosed = review_reasoning(
                    task_for_engine, draft.strip(), ai_on, review_turn=len(reviews) + 1)
            s["s2"] = draft.strip()
            s["attempts"].append({"phase": "S2", "time": now(), "text": draft.strip()})
            s["hints"].append({"phase": "S2", "level": max(1, s["highest_hint"]),
                               "text": q, "source": source, "error_hint": diagnosed, "time": now()})
            s["highest_hint"] = max(1, s["highest_hint"])
            save_current()
            st.rerun()
    if submitted:
        if len(draft.strip()) < 30:
            st.warning("Em cần trình bày rõ lý do và điều kiện đã kiểm chứng (ít nhất 30 ký tự).")
        else:
            s["s2"] = draft.strip()
            s["status"] = "S3"
            save_current()
            st.rerun()


def stage_s3(s, task):
    stage_header("S3", "Vận dụng độc lập – không gợi ý", "Trong giai đoạn này chatbot KHÔNG phản hồi lời giải, không đưa gợi ý hoặc đáp án.")
    task_box(task["s3"])
    st.warning("Để đánh giá năng lực thực chất, giáo viên cần giám sát bài làm; việc tắt gợi ý trong ứng dụng không ngăn được học sinh mở một công cụ khác.")
    with st.form("s3_form"):
        attempt = st.text_area("Bài làm độc lập S3", height=250,
                               placeholder="Trình bày từng bước em tự thực hiện...", value=s.get("s3", ""))
        done = st.form_submit_button("Nộp bài S3 và hoàn tất", type="primary")
    if done:
        if len(attempt.strip()) < 15:
            st.warning("Em hãy trình bày bài làm trước khi nộp.")
        else:
            s["s3"] = attempt.strip()
            s["status"] = "Hoàn tất"
            save_current()
            st.rerun()


def stage_complete(s, task):
    if st.session_state.get('celebrated_session') != s['session_id']:
        st.session_state['celebrated_session'] = s['session_id']
        st.balloons()
    st.success("🎉 Đã hoàn thành lượt học S0–S3. Bài S3 được lưu để giáo viên xem xét; đây không phải điểm chấm tự động.")
    st.metric("Mức gợi ý cao nhất", s["highest_hint"])
    with st.expander("Xem lại chuỗi minh chứng S0–S3", expanded=True):
        st.write("**S0 – Tự tư duy**")
        st.code(s["s0"], language="text")
        st.write("**S1 – Gợi ý và phản hồi**")
        for x in s["hints"]:
            st.write(f"Mức {x['level']} ({x['source']}): {x['text']}")
        for x in s["attempts"]:
            st.write(f"Học sinh: {x['text']}")
        st.write("**S2 – Kiểm chứng**")
        st.code(s["s2"], language="text")
        st.write("**S3 – Vận dụng độc lập**")
        st.code(s["s3"], language="text")
    payload = json.dumps(s, ensure_ascii=False, indent=2).encode("utf-8")
    st.download_button("⬇️ Tải hồ sơ học tập (JSON)", data=payload,
        file_name=f"{s['student_code']}_{s['task_id']}_{s['session_id'][:8]}.json",
        mime="application/json", use_container_width=True)
    st.caption("Dữ liệu chỉ chứa mã học sinh và nội dung học tập. Giáo viên phải có quy trình lưu giữ, sao lưu và hủy dữ liệu phù hợp.")
    with st.expander("Đáp án để tự đối chiếu SAU KHI NỘP (không dùng để tính điểm)"):
        st.write(task["teacher_key"])
    if st.button("Bắt đầu bài mới"):
        st.session_state.session = None
        st.session_state.messages = []
        st.session_state.awaiting_attempt = False
        st.session_state.pop("s0_data", None)
        st.session_state.pop("s0_try", None)
        st.rerun()


def personal_log():
    page_header("Nhật ký cá nhân", "Xem tiến trình và tải nhật ký của lượt học hiện tại.", "journal")
    active = st.session_state.get("circle_chat")
    if isinstance(active, dict):
        st.caption("Hồ sơ lượt học gia sư Đường tròn hiện tại; không phải chấm điểm tự động.")
        with st.container(key="v74_journal_card"):
            st.write("**Mã học sinh:**", active.get("student_code", "Chưa rõ"))
            a, b, c = st.columns(3)
            a.metric("Lượt trao đổi", active.get("turns", 0))
            b.metric("Hướng dẫn", "Đã dừng" if active.get("session_closed") else "Đang học")
            c.metric("Hoàn thành bài", "Có" if active.get("lesson_completed") else "Chưa")
            panel_title("Đề đang học")
            st.write(active.get("problem", "Chưa có"))
            st.button("Quay lại gia sư", key="v74_journal_resume", type="primary", icon=":material/arrow_forward:",
                      on_click=navigate, args=("Gia sư Đường tròn",))
        panel_title("Tải nhật ký và minh chứng", tone="teal")
        report = {
            "student_code": active.get("student_code"),
            "problem": active.get("problem"),
            "messages": active.get("messages", []),
            "support_log": active.get("support_log", []),
            "lesson_completed": active.get("lesson_completed", False),
            "session_closed": active.get("session_closed", False),
        }
        st.download_button(
            "⬇️ Tải nhật ký lượt học (JSON)",
            json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8"),
            file_name="nhat_ky_gia_su_duong_tron.json",
            mime="application/json",
        )
        st.caption("Bản JSON có nguyên văn hội thoại; KHÔNG nộp làm CSV nghiên cứu ẩn danh.")
        st.caption("Muốn học tiếp sau khi đóng trình duyệt: vào Gia sư Đường tròn và tải tệp từ mục Lưu phiên học để tiếp tục. Tệp nhật ký nghiên cứu ở đây không phải tệp khôi phục.")
        with st.expander("📊 Nhật ký chỉ số T1–T3", expanded=False):
            student_research_download(active)
        return
    if not st.session_state.session:
        with st.container(key="v74_journal_card"):
            st.info("Hãy chọn Gia sư Đường tròn để bắt đầu. Nhật ký tại đây thuộc phiên trình duyệt hiện tại.")
            st.button("Bắt đầu lượt học", key="v74_journal_start", type="primary", icon=":material/arrow_forward:",
                      on_click=navigate, args=("Gia sư Đường tròn",))
        return
    s = st.session_state.session
    st.write(f"**Học sinh:** {s['student_code']}   |   **Chủ đề:** {TASKS[s['task_id']]['title']}")
    a, b, c = st.columns(3)
    a.metric("Giai đoạn", s["status"])
    b.metric("Mức gợi ý", s["highest_hint"])
    c.metric("Lượt phản hồi", len(s["attempts"]))
    st.write("**S0:**", s["s0"] or "Chưa hoàn thành")
    st.write("**S2:**", s["s2"] or "Chưa hoàn thành")
    st.write("**S3:**", s["s3"] or "Chưa hoàn thành")
    st.download_button("Tải nhật ký lượt học hiện tại", json.dumps(s, indent=2, ensure_ascii=False).encode("utf-8"),
                        file_name=f"nhat_ky_{s['student_code']}.json", mime="application/json")


def access_teacher():
    page_header("Góc giáo viên", "Quản lý học liệu, đánh giá độc lập và minh chứng KHKT.", "teacher")
    expected = secret_value("ADMIN_PASSWORD")
    if not expected or expected == "THAY_BANG_MAT_KHAU_MANH_CUA_GIAO_VIEN":
        st.error("Chưa cài mật khẩu giáo viên. Hãy cấu hình ADMIN_PASSWORD trong Secrets của ứng dụng để mở khu vực quản trị.")
        return False
    if not st.session_state.teacher_authorized:
        with st.form("teacher_signin"):
            panel_title("Đăng nhập khu vực giáo viên")
            password = st.text_input("Mật khẩu giáo viên", type="password")
            ok = st.form_submit_button("Đăng nhập", type="primary")
        if ok:
            if hmac.compare_digest(password, expected):
                st.session_state.teacher_authorized = True
                st.rerun()
            else:
                st.error("Mật khẩu không đúng.")
        return False
    if st.button("Đăng xuất khu vực giáo viên"):
        st.session_state.teacher_authorized = False
        st.rerun()
    st.warning("**Lưu ý lưu trữ:** CSDL SQLite mặc định chỉ phù hợp thử nghiệm. Trên Streamlit Community Cloud, dữ liệu có thể mất khi ứng dụng khởi động lại. Hãy xuất CSV thường xuyên; muốn triển khai chính thức cần chuyển sang kho dữ liệu bền vững, quyền truy cập phù hợp và quy trình đồng ý/bảo vệ dữ liệu học sinh.")
    return True


def show_admin_sessions():
    st.subheader("Dữ liệu lưu trữ từ chế độ luyện bài mẫu cũ")
    records = all_sessions()
    st.metric("Số lượt học lưu trong bản thử nghiệm", len(records))
    if not records:
        st.info("Chưa có lượt học. Hãy hoàn thành một bài ở trang Học với chatbot để kiểm tra việc ghi nhật ký.")
        return
    grid = pd.DataFrame(records)
    slim = grid[["student_code", "task_id", "started_at", "status", "highest_hint", "s0_type", "support_mode"]].rename(columns={
        "student_code": "Mã HS", "task_id": "Chủ đề", "started_at": "Thời điểm",
        "status": "Tiến trình", "highest_hint": "Mức gợi ý", "s0_type": "Loại S0", "support_mode": "Hình thức"
    })
    st.dataframe(slim, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Xuất toàn bộ nhật ký S0–S3 (CSV)", to_csv_bytes(records),
        "nhat_ky_S0_S3_thu_nghiem.csv", mime="text/csv")
    choices = list(range(len(records)))
    ix = st.selectbox("Xem chi tiết lượt học", choices,
        format_func=lambda i: f"{records[i]['student_code']} | {TASKS.get(records[i]['task_id'], LESSONS.get(records[i]['task_id'], {})).get('title',records[i]['task_id'])} | {records[i]['started_at'][:16]}")
    rec = records[ix]
    with st.expander("Bản ghi chi tiết", expanded=False):
        st.write("**S0**", rec["s0"])
        st.write("**S1 – Gợi ý**", json.loads(rec["hints_json"]))
        st.write("**S1 – Phản hồi**", json.loads(rec["attempts_json"]))
        st.write("**S2**", rec["s2"])
        st.write("**S3**", rec["s3"])


def show_assessment_form():
    st.subheader("Nhập điểm đánh giá trước / sau")
    st.caption("Chỉ nhập điểm thực tế do giáo viên chấm, có bài làm và rubric đối chiếu. Không tự tạo số liệu hoặc suy ra điểm từ số lượt gợi ý.")
    with st.form("assessment_entry"):
        col1, col2, col3 = st.columns(3)
        with col1:
            code = st.text_input("Mã học sinh", value="HS01", max_chars=5)
            phase = st.radio("Thời điểm đánh giá", ["Trước", "Sau"], horizontal=True)
        with col2:
            selfstudy = st.number_input("Năng lực tự học (/12)", min_value=0., max_value=12., value=5., step=0.5)
            problem = st.number_input("Giải quyết vấn đề (/12)", min_value=0., max_value=12., value=5., step=0.5)
            exam = st.number_input("Bài kiểm tra độc lập (/10)", min_value=0., max_value=10., value=5., step=0.5)
        with col3:
            correct = st.selectbox("Tự nêu đúng hướng giải", ["Không", "Có"])
            detect = st.selectbox("Phát hiện đúng sai lầm", ["Không", "Có"])
            level = st.selectbox("Mức gợi ý cá nhân được xác định", ["Không xác định", "0", "1", "2", "3"])
        source = st.text_input("Tham chiếu bài làm / mã phiếu / lưu ý", placeholder="Ví dụ: Phiếu KT-A-21, đã chấm theo rubric")
        confirm = st.checkbox("Tôi xác nhận điểm vừa nhập được lấy từ minh chứng thật, không phải số liệu dựng")
        save = st.form_submit_button("Lưu điểm", type="primary")
    if save:
        if not student_code_valid(code):
            st.error("Mã học sinh phải theo dạng HS01, HS02,…")
        elif not confirm:
            st.warning("Cần xác nhận nguồn điểm trước khi lưu.")
        else:
            save_assessment({"student_code": code.upper().strip(), "phase": phase,
                "selfstudy": float(selfstudy), "problem_solving": float(problem),
                "independent": float(exam), "correct_plan": int(correct == "Có"),
                "detected_error": int(detect == "Có"),
                "highest_hint": None if level == "Không xác định" else int(level),
                "source_note": source.strip()})
            st.success(f"Đã lưu {phase.lower()} can thiệp cho {code.upper().strip()}.")


def show_results():
    st.subheader("Bốn biểu đồ so sánh – chỉ từ dữ liệu có cặp trước/sau")
    records = all_assessments()
    st.write(f"Hiện có **{len(records)} bản ghi đánh giá**. Đối chiếu theo mã học sinh ở hai thời điểm.")
    if records:
        st.download_button("⬇️ Xuất dữ liệu đánh giá (CSV)", to_csv_bytes(records),
                           "diem_danh_gia_THUC_TE.csv", mime="text/csv")
    summary = assessment_summary(records)
    if summary is None:
        st.info("Chưa có mã học sinh nào có đủ cả điểm Trước và Sau. Hãy nhập dữ liệu thực tế để ứng dụng tự vẽ biểu đồ.")
        return
    n = summary["n"]
    st.success(f"Có {n} học sinh có đủ hai lần đo. Tất cả biểu đồ dưới đây chỉ tính trên {n} cặp hợp lệ.")
    avg = summary["averages"]
    st.write("**Biểu đồ 1 – Điểm trung bình ba thước đo**")
    df = pd.DataFrame({"Tự học /12": avg["selfstudy"], "GQVĐ toán học /12": avg["problem_solving"],
                       "Bài độc lập /10": avg["independent"]}).T
    st.bar_chart(df)
    st.write("**Biểu đồ 2 – Phân bố điểm bài kiểm tra độc lập**")
    st.bar_chart(pd.DataFrame(summary["bands"]).T)
    st.write("**Biểu đồ 3 – Số học sinh tự nêu đúng hướng giải / phát hiện đúng sai lầm**")
    df3 = pd.DataFrame({"Nêu hướng giải đúng": avg["correct_plan"],
                        "Phát hiện sai lầm": avg["detected_error"]}).T * n
    st.bar_chart(df3)
    st.write("**Biểu đồ 4 – Phân bố mức gợi ý cao nhất (cá nhân có dữ liệu xác định)**")
    st.bar_chart(pd.DataFrame({f"Mức {k}": v for k, v in summary["hints"].items()}).T)
    st.caption(f"Mẫu hợp lệ mức gợi ý: Trước {summary['valid_hint']['Trước']}, Sau {summary['valid_hint']['Sau']}. Không quy đổi tự động hỗ trợ theo nhóm thành dữ liệu cá nhân.")
    st.info("Tăng điểm là mô tả thay đổi, chưa đủ kết luận quan hệ nhân quả. Cần đối chiếu bài làm, điều kiện tổ chức và thẩm định độ tương đương đề trước/sau.")


def teacher_dashboard():
    if not access_teacher():
        return
    with st.expander("🔌 Kiểm tra kết nối Gemini (chỉ giáo viên)"):
        st.caption("Bấm để kiểm tra API và mô hình bằng câu hỏi thử, không gửi bài học sinh.")
        if st.button("Kiểm tra Gemini ngay", key="probe_gemini"):
            connected, message = gemini_connection_test()
            if connected:
                st.success(message)
            else:
                st.warning(message)

    panel_title("Quản lý và đánh giá")
    tabs = st.tabs(["Dữ liệu luyện tập cũ", "Nhập kết quả thật", "Biểu đồ trước–sau", "Đáp án bài mẫu cũ", "📚 Kho học liệu Đường tròn", "📈 KHKT: minh chứng ẩn danh"])
    with tabs[0]: show_admin_sessions()
    with tabs[1]: show_assessment_form()
    with tabs[2]: show_results()
    with tabs[3]:
        st.subheader("Đáp án gốc để giáo viên duyệt")
        for task in TASKS.values():
            with st.expander(task["title"]):
                st.write("**S0:**", task["s0"])
                st.write("**Sai lầm dự kiến:**", task["misconception"])
                st.write("**Gợi ý:**")
                for i, h in enumerate(task["hints"], 1):
                    st.write(f"Mức {i}. {h}")
                st.write("**S3:**", task["s3"])
                st.write("**Đáp án GV:**", task["teacher_key"])


    with tabs[4]:
        st.subheader("Ngân hàng học liệu Chương V – Đường tròn")
        st.info("Kho do giáo viên biên soạn: 5 bài học, 40 bài luyện; giao diện chỉ hiển thị đáp án trong Góc giáo viên. Lưu ý: nếu GitHub công khai thì mã nguồn có chứa đáp án; không dùng các bài này làm bài kiểm tra kín.")
        st.metric("Bài mẫu luyện tập (không giới hạn đề tự nhập)", len(EXERCISES))
        lids = list(LESSONS)
        chosen = st.selectbox("Bài học", lids, format_func=lambda k: LESSONS[k]["title"], key="teacher_lesson")
        for name, value in LESSONS[chosen]["concepts"]:
            st.markdown(f"**{name}:** {value}")
        st.write("**Sai lầm thường gặp:**", "; ".join(LESSONS[chosen]["misconceptions"]))
        for ex in lesson_exercises(chosen):
            with st.expander(f"{ex['id']} · {ex['title']} · Mức {ex['level']}"):
                st.write("**Đề tự biên soạn:**", ex["problem"])
                st.write("**Ba mức gợi ý tham chiếu:**")
                for i, q in enumerate(ex["hints"],1): st.write(f"{i}. {q}")
                st.write("**Đáp án giáo viên:**", ex["teacher_answer"])
        export = {"topic": TOPIC_NAME, "lessons": LESSONS, "exercises": EXERCISES,
                  "note": "Học liệu tự biên soạn để giáo viên thẩm định; không dùng như dữ liệu kết quả thực nghiệm"}
        st.download_button("⬇️ Tải toàn bộ học liệu và đáp án (JSON – chỉ giáo viên)",
                           json.dumps(export, ensure_ascii=False, indent=2).encode("utf-8"),
                           "hoc_lieu_chu_de_duong_tron_Toan9_GV.json", mime="application/json")


    with tabs[5]:
        v76_teacher_panel(secret_value)
    with tabs[5]:
        teacher_research_panel()


def circle_topic_tutor():
    """Gia sư hội thoại theo tiến trình, giữ mạch điều khiển ở nền."""
    # Technical diagnostics remain in session state; pupils see the reply source.
    page_header("Gia sư Đường tròn", "Chương V · Tự tìm hướng giải, kiểm chứng và trình bày.", "tutor", navy=True)
    if "circle_chat" not in st.session_state:
        st.session_state.circle_chat = None
    ss = st.session_state.circle_chat
    sync_cfg = configured_sync(secret_value)
    if st.session_state.pop("v592_reset_optin", False):
        st.session_state["v592_autosave_optin"] = False
    v76_real_session = bool(ss and (ss.get("v76_sync") or {}).get("scope", {}).get("kind") == "study")
    if ss and not v76_real_session:
        st.checkbox(
            "💾 Tự lưu phiên học sau mỗi lượt trao đổi trên thiết bị này (tùy chọn)",
            value=False,
            key="v592_autosave_optin",
            help="Chỉ bật với bài và mã HS giả. Hội thoại được lưu trong trình duyệt hiện tại, không chuyển lên GitHub. Máy dùng chung: hãy xóa bản lưu sau khi học.",
        )
        if st.session_state.get("v592_autosave_optin"):
            st.caption("Tự lưu đang bật. Dữ liệu chỉ lưu trên thiết bị và trình duyệt này; nếu xóa dữ liệu trang hoặc dùng chế độ ẩn danh có thể mất. Vẫn nên tải JSON định kỳ.")
    recovered, autosave_error, cleared_id, replaced_id = mount_browser_autosave(
        ss,
        enabled=bool(ss and not v76_real_session and st.session_state.get("v592_autosave_optin", False)),
        clear_id=st.session_state.get("v592_clear_autosave_id"),
        replace_id=st.session_state.get("v592_replace_autosave_id"),
    )
    if (replaced_id and
            replaced_id == st.session_state.get("v592_replace_autosave_id")):
        st.session_state.pop("v592_replace_autosave_id", None)
        st.success("Đã thay bản tự lưu cũ bằng bài hiện tại.")
        st.rerun()
    if (cleared_id and
            cleared_id == st.session_state.get("v592_clear_autosave_id")):
        st.session_state.pop("v592_clear_autosave_id", None)
        st.rerun()
    if autosave_error:
        st.warning("Trình duyệt không tự lưu/khôi phục được: " + str(autosave_error) + ". Hãy dùng tệp JSON thủ công.")
    if (isinstance(ss, dict) and recovered is not None and
            recovered.get("id") != ss.get("id") and
            st.session_state.get("v592_autosave_optin")):
        st.error("Đang có bản tự lưu của BÀI KHÁC. Bài hiện tại chưa được tự lưu; bản cũ được giữ an toàn.")
        if st.button("Thay bản tự lưu cũ bằng bài hiện tại", key="v592_replace_old_backup"):
            st.session_state["v592_replace_autosave_id"] = uuid.uuid4().hex
            st.rerun()
    if not ss:
        if recovered is not None and not st.session_state.get("v592_clear_autosave_id"):
            with st.container(border=True):
                st.success("Đã tìm thấy bản tự lưu trên thiết bị. Bạn có thể tiếp tục bài học cũ.")
                st.caption(f"Mã thử: {recovered['student_code']} · {recovered['turns']} lượt · không gửi hội thoại lên GitHub.")
                if st.button("▶️ Khôi phục bài đang học", key="v592_restore_local"):
                    st.session_state.circle_chat = recovered
                    st.session_state["v592_autosave_optin"] = False
                    st.rerun()
                if st.button("🗑️ Xóa bản tự lưu trên thiết bị", key="v592_remove_local"):
                    st.session_state["v592_clear_autosave_id"] = uuid.uuid4().hex
                    st.rerun()
        elif st.session_state.get("v592_clear_autosave_id"):
            st.info("Đang xóa bản tự lưu. Có thể tạo bài mới; nếu vẫn hiện bản cũ, tải lại trang để kiểm tra.")
        with st.expander("📂 Tiếp tục lượt học đã lưu (JSON)", expanded=False):
            st.caption("Chọn tệp phiên học đã tải về trước đó. Tệp ở trên máy của em, không lưu lên GitHub. Không tải tệp có dữ liệu cá nhân lên ứng dụng thử nghiệm.")
            restore_file = st.file_uploader(
                "Chọn tệp phiên học để khôi phục", type=["json"],
                key="v591_restore_json",
            )
            if restore_file is not None and st.button(
                "Khôi phục và tiếp tục lượt học", key="v591_restore_btn",
                type="primary",
            ):
                try:
                    restored = load_session(restore_file.getvalue())
                except ResumeError as exc:
                    st.error(str(exc))
                else:
                    st.session_state.circle_chat = restored
                    st.session_state.pop("v59_local_metadata_optin", None)
                    st.success("Đã khôi phục lượt học. Gemini và đồng bộ nghiên cứu mặc định tắt; chỉ bật lại khi có đồng ý mới.")
                    st.rerun()
        st.subheader("Chọn đề toán để bắt đầu")
        st.caption("Học liệu mở Chương V: nhập/chụp đề bất kỳ trong phạm vi Bài 13–17. 40 bài trong ngân hàng chỉ là bài mẫu luyện tập, không phải giới hạn số đề; gợi mở và kiểm chứng vẫn có phạm vi.")
        carry = st.session_state.get("v76_next_scope")
        code = st.text_input("Mã học sinh (không dùng tên thật)", value=carry["student_code"] if v76_scope_valid(sync_cfg, carry) else st.session_state.get("v761_next_code", "HS01"), key="topic_code", max_chars=6)
        with st.expander("⚙️ Tùy chọn giáo viên · Chọn bài thủ công (không bắt buộc)", expanded=False):
            mode = st.selectbox("Bài học để hiệu chỉnh (mặc định: tự nhận diện)",
                ["auto"] + list(LESSONS),
                format_func=lambda x: "Tự nhận diện liên bài (khuyến nghị)" if x == "auto" else LESSONS[x]["title"],
                key="topic_lesson_choice")
        choose = st.radio(
            "Cách gửi đề toán",
            ["Nhập đề bằng chữ", "📷 Tải ảnh đề toán", "📸 Chụp ảnh đề toán", "Chọn bài trong ngân hàng"],
            horizontal=True, key="topic_input_mode")
        chosen = None
        if choose == "Chọn bài trong ngân hàng":
            pool = EXERCISES if mode == "auto" else lesson_exercises(mode)
            options = {e["id"]: e for e in pool}
            eid = st.selectbox("Chọn bài để học", list(options), format_func=lambda k: f"{k} · {options[k]['title']}")
            chosen = options[eid]
            problem = chosen["problem"]
            st.info(problem)
        elif choose == "Nhập đề bằng chữ":
            problem = st.text_area("Nhập nguyên văn đề toán em chưa biết làm", height=145,
                placeholder="Ví dụ: Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), OO' = 2 cm. Hai đường tròn có mấy điểm chung? Vì sao?",
                key="topic_problem")
        else:
            st.markdown("#### 📷 Gửi ảnh đề toán")
            st.caption("Ảnh rõ nét, đủ cả đề và hình vẽ; che tên, lớp, trường và thông tin cá nhân. Hỗ trợ JPG, PNG, WebP; tối đa 8 MB.")
            if choose == "📷 Tải ảnh đề toán":
                photo = st.file_uploader("Chọn ảnh trong máy hoặc điện thoại", type=["jpg", "jpeg", "png", "webp"],
                                         accept_multiple_files=False, key="circle_image_file")
            else:
                photo = st.camera_input("Chụp ảnh đề toán bằng camera", key="circle_image_camera")
            problem = ""
            if photo is not None:
                data = photo.getvalue()
                fingerprint = hashlib.sha256(data).hexdigest()
                if st.session_state.get("circle_vision_fingerprint") != fingerprint:
                    # Đổi ảnh: bỏ bản nhận dạng cũ và bắt buộc người dùng đọc/kiểm tra lại.
                    for item in ("circle_vision_draft", "circle_vision_verified_text", "circle_vision_verified_diagram", "circle_vision_verified"):
                        st.session_state.pop(item, None)
                    st.session_state["circle_vision_fingerprint"] = fingerprint
                st.image(data, caption="Ảnh đề vừa chọn — kiểm tra đề và hình có rõ hay chưa", use_container_width=True)
                if len(data) > MAX_IMAGE_BYTES:
                    st.error("Ảnh lớn hơn 8 MB. Hãy cắt ảnh hoặc chụp lại.")
                else:
                    st.info("Khi bấm **Đọc đề từ ảnh**, ảnh sẽ gửi đến Gemini để nhận dạng. Sau đó em PHẢI đọc lại, sửa những chỗ AI đọc nhầm trước khi học.")
                    permitted = st.checkbox(
                        "Ảnh đã che thông tin cá nhân; em đồng ý gửi ảnh đề đến Gemini để đọc nội dung.",
                        key="circle_image_read_consent")
                    if not ai_is_enabled():
                        st.warning("Gemini chưa sẵn sàng nên chưa thể đọc ảnh tự động. Em có thể chuyển sang Nhập đề bằng chữ.")
                    elif st.button("🔎 Đọc đề từ ảnh bằng Gemini", key="circle_read_image_btn", type="primary", disabled=not permitted):
                        with st.spinner("Đang đọc đề, công thức và hình vẽ (chưa giải toán)…"):
                            try:
                                parsed = read_math_image(data, secret_value("GEMINI_API_KEY"),
                                                         secret_value("GEMINI_MODEL") or "gemini-2.5-flash")
                            except ImageReadingError as err:
                                st.error(str(err))
                            else:
                                # Không giữ ảnh trong nhật ký. Chỉ lưu bản chép để học sinh kiểm tra.
                                st.session_state["circle_vision_draft"] = parsed
                                st.session_state["circle_vision_verified_text"] = parsed["problem_text"]
                                st.session_state["circle_vision_verified_diagram"] = parsed.get("diagram_description", "")
                                st.session_state["circle_vision_verified"] = False
                                st.rerun()
            if photo is None:
                for item in ("circle_vision_draft", "circle_vision_fingerprint", "circle_vision_verified_text", "circle_vision_verified_diagram", "circle_vision_verified"):
                    st.session_state.pop(item, None)
            saved = st.session_state.get("circle_vision_draft")
            if saved:
                st.success("Đã nhận dạng sơ bộ. **Em cần đối chiếu với ảnh gốc và sửa chỗ đọc sai.**")
                st.caption("Lượt gia sư sẽ dùng bản đề được em xác nhận, không dùng ảnh gốc; hệ thống không lưu ảnh vào nhật ký.")
                st.caption("Gemini có thể đọc sai chỉ số, dấu căn, góc, tiếp tuyến hoặc nhãn hình vẽ.")
                problem = st.text_area("✍️ Đề bài đã nhận dạng — em đọc lại và sửa cho đúng", value=saved["problem_text"],
                                       height=180, key="circle_vision_verified_text")
                diagram = st.text_area("🧭 Mô tả hình vẽ (nếu có) — em kiểm tra và bổ sung", value=saved.get("diagram_description", ""),
                                       height=100, key="circle_vision_verified_diagram")
                if saved.get("uncertain_details"):
                    st.warning("**Những chỗ AI chưa chắc:** " + "; ".join(saved["uncertain_details"]))
                problem = problem.strip()
                diagram = normalize_diagram_description(diagram)
                if diagram:
                    problem += "\n[Mô tả hình vẽ đã được học sinh đối chiếu: " + diagram[:1500] + "]"
                if len(problem) > 4500:
                    st.warning("Đề hơi dài; bạn hãy chỉ giữ một bài toán và hình vẽ liên quan.")
                verified = st.checkbox("Em xác nhận đã đối chiếu toàn bộ đề, số liệu và hình với ảnh gốc.",
                                       key="circle_vision_verified")
            else:
                st.info("Hãy tải/chụp ảnh rồi nhấn **Đọc đề từ ảnh bằng Gemini**. Nếu không đọc được, em có thể chọn Nhập đề bằng chữ.")
                verified = False
        # Preview candidates from text/image before starting. Never assert that
        # all candidate lessons must occur in a correct mathematical solution.
        routed_preview = detect_linked_lessons(problem or "", mode)
        if (problem or "").strip() and len(problem.strip()) >= 15:
            candidates = routed_preview["lessons"]
            if candidates:
                st.info("📚 Kiến thức có thể liên quan: " +
                        " · ".join(LESSONS[lid]["title"] for lid in candidates) +
                        ". Đây là gợi ý; hệ thống vẫn cần kiểm tra điều kiện áp dụng.")
            else:
                st.warning("Chưa xác định chắc chắn kiến thức. Em có thể bổ sung đề/hình; "
                           "giáo viên có thể chọn bài trong phần Tùy chọn.")
        allow_ai = ai_is_enabled()
        use_ai = st.checkbox("🤖 Thử gia sư AI Gemini (hội thoại thích ứng)", value=False, disabled=not allow_ai,
                             help="Khi bật, đề, tin nhắn và lịch sử gần đây (đã giảm thông tin cá nhân) được gửi cho Google Gemini. Chỉ dùng dữ liệu thử nghiệm đã được phép.")
        if not allow_ai:
            st.caption("Gemini chưa sẵn sàng trong cấu hình này; trợ lý vẫn dùng ngân hàng câu hỏi do giáo viên biên soạn.")
        if sync_cfg and sync_cfg.kind == "study":
            st.warning("Dùng mã HS do giáo viên cấp, không nhập tên, lớp, số điện thoại hoặc dữ liệu riêng tư. Nếu chưa được hướng dẫn và đồng ý, không bật lưu chỉ số.")
        else:
            st.warning("Chỉ dùng mã học sinh giả và đề thử ở giai đoạn này; không nhập tên, số điện thoại hoặc dữ liệu riêng tư. Mã HS không phải tài khoản đăng nhập có bảo mật.")
        sync_requested, sync_scope = student_choice(code, sync_cfg, carry)
        research_opt_in = student_research_opt_in(code) if not sync_requested else False
        report_configured = bool(secret_value("GITHUB_TEST_REPORT_TOKEN"))
        with st.expander("📡 Báo cáo kiểm thử tự động (giáo viên)", expanded=False):
            st.caption("Chỉ dùng dữ liệu thử nghiệm giả định. Báo cáo GitHub công khai "
                       "chỉ gồm phiên bản, bài học, nguồn trả lời, mã lỗi và trạng thái. "
                       "Không gửi đề, lời học sinh, ảnh hay mã học sinh.")
            if report_configured:
                test_consent = st.checkbox(
                    "Tôi thử bằng dữ liệu giả và đồng ý đồng bộ chỉ thông tin kỹ thuật lên GitHub",
                    value=False, key="v55_test_sync_consent"
                )
            else:
                test_consent = False
                st.info("Chưa có GITHUB_TEST_REPORT_TOKEN trong Secrets V5.5. "
                        "Sau lượt học, có thể sao chép báo cáo kỹ thuật thay cho ảnh.")
            st.markdown(f"[Nhật ký GitHub]({VIEW_URL})")
        if st.button("🚀 Bắt đầu trao đổi với gia sư", type="primary", use_container_width=True):
            if not re.fullmatch(r"[A-Za-z0-9_-]{3,10}", code.strip()):
                st.error("Mã học sinh gồm 3–10 ký tự, chỉ chữ, số, dấu gạch dưới hoặc gạch ngang.")
            elif sync_requested and not sync_scope:
                st.warning("Chưa xác thực mã truy cập đợt thực nghiệm.")
            elif choose in ("📷 Tải ảnh đề toán", "📸 Chụp ảnh đề toán") and not verified:
                st.warning("Em cần xác nhận đã đọc và sửa đúng đề/hình trước khi bắt đầu. Nếu AI nhận sai, hãy sửa nội dung trong hai ô phía trên.")
            elif len(problem.strip()) < 15:
                st.warning("Em nhập đề bài đầy đủ hơn một chút nhé.")
            else:
                linked_route = detect_linked_lessons(
                    problem, chosen["lesson"] if chosen else mode)
                lid = linked_route["primary_lesson"]
                st.session_state.circle_chat = {
                    "id": str(uuid.uuid4()), "student_code": code.strip().upper(), "problem": problem.strip()[:2500],
                    "selected_lesson": lid, "related_lessons": linked_route["lessons"],
                    "relation_status": linked_route["status"],
                    "chosen_exercise": chosen,
                    "problem_from_image": bool(choose in ("📷 Tải ảnh đề toán", "📸 Chụp ảnh đề toán")),
                    "messages": [{"role":"assistant", "text":"Mình đã nhận đề của em. Trước khi gợi ý, em đã thử cách nào? Em có thể viết một bước, kể cả khi chưa đúng nhé.", "source":"Khởi động S0"}],
                    "phase": "S0", "turns": 0, "highest_hint":None, "s0":"", "s2":"", "s3_problem":"", "s3_answer":"", "use_ai": bool(use_ai and allow_ai),
                    "started_at":now(), "answered_practice_id":None, "learner_model":{}, "style":"Gợi mở vừa sức", "last_source":"Khởi động S0", "support_log":[],
                    "lesson_completed":False, "session_closed":False,
                    "test_sync": bool(test_consent and report_configured and not research_opt_in and not sync_scope),
                    "test_last_event": None, "test_last_upload": None,
                    "research_enabled": bool(research_opt_in),
                    "research_session_key": uuid.uuid4().hex[:12],
                    "research_events": [], "research_error": False,
                    "geometry_observations":[], "geometry_pending":False,
                }
                if sync_scope:
                    st.session_state.circle_chat["v76_sync"] = v76_new_state(sync_scope)
                st.session_state.pop("v76_next_scope", None)
                st.session_state.pop("v761_next_code", None)
                st.rerun()
        with st.expander("📚 Xem kiến thức được chuẩn bị trong Chương V"):
            for lid, content in LESSONS.items():
                st.write(f"**{content['title']}** — {content['summary']}")
        return

    # Kết thúc lượt hướng dẫn là cờ riêng, không thêm trạng thái T4 hay tự chuyển S3.
    if ss.get("session_closed"):
        if ss.get("lesson_completed"):
            st.success("✅ Bài học đã hoàn thành sau khi đối chiếu dữ kiện và lời giải.")
        else:
            st.info("Đã dừng hướng dẫn theo yêu cầu. Bài giải chưa được xác nhận hoàn chỉnh.")

    sync_state = ss.get("v76_sync")
    sync_ready = student_status(sync_cfg, ss) if sync_state else False
    handoff = handoff_mode(ss, sync_cfg)
    sync_reset_blocked = handoff == "blocked"

    def leave_current(next_scope=None):
        # Acknowledge the old lesson before separating it from the new one.
        # Never clear a local recovery belonging to a different lesson/tab.
        st.session_state["v761_next_code"] = ss["student_code"]
        if next_scope:
            st.session_state["v76_next_scope"] = dict(next_scope)
        else:
            st.session_state.pop("v76_next_scope", None)
        st.session_state.circle_chat = None
        st.session_state["v592_confirm_reset"] = False
        st.session_state["v592_reset_optin"] = True
        if isinstance(recovered, dict) and recovered.get("id") == ss.get("id"):
            st.session_state["v592_clear_autosave_id"] = uuid.uuid4().hex
        for key in ("topic_problem", "v59_local_metadata_optin", "topic_code", "v76_token", "v76_consent",
                    "v76_task", "v76_decline_next", "v761_requested_backup", "circle_vision_fingerprint",
                    "circle_vision_draft", "circle_vision_verified_text", "circle_vision_verified_diagram",
                    "circle_vision_verified"):
            st.session_state.pop(key, None)
        # Preserve the legacy opt-in reset contract.
        st.session_state.pop("v59_local_metadata_optin", None)
        st.rerun()

    if sync_state and sync_ready and handoff == "central":
        if sync_state["scope"]["task"] == "DE1":
            if st.button("Chuyển bài tiếp theo", type="primary", key="v76_next", use_container_width=True):
                leave_current({**sync_state["scope"], "task": "DE2"})
        else:
            st.success("Đề 2 đã hoàn thành và lưu về máy chủ. Giáo viên có thể kiểm tra thống kê.")
    elif handoff == "backup":
        st.warning("Bài này chưa có xác nhận lưu về kho dữ liệu giáo viên. Trước khi đổi đề, em cần tải tệp dự phòng và xác nhận đã giữ tệp.")

    # V5.1: tiếp tục giao diện V5.0; hồ sơ hỗ trợ được mở khi cần, không tạo thêm cột.
    lid = ss.get("selected_lesson")
    linked = [x for x in ss.get("related_lessons", []) if x in LESSONS]
    title = ("Liên bài: " + ", ".join(LESSONS[x]["title"].split(" · ")[0] for x in linked)
             if len(linked) > 1 else
             LESSONS[lid]["title"] if lid in LESSONS
             else "Chưa xác định chính xác mạch kiến thức")
    top = st.columns([6, 1.4], gap="small", vertical_alignment="center")
    with top[0]:
        st.caption(f"Mã thử {ss['student_code']} · {title} · {ss.get('turns', 0)} lượt trao đổi")
    with top[1]:
        # When a completed central DE1 already has a next-task action,
        # do not show a second destructive/reset route.
        if not (sync_ready and handoff == "central"):
            if st.button("↩ Đổi đề", key="topic_reset", use_container_width=True, disabled=sync_reset_blocked):
                st.session_state["v592_confirm_reset"] = True
                st.rerun()
    if st.session_state.get("v592_confirm_reset") and not sync_reset_blocked and not (sync_ready and handoff == "central"):
        if handoff == "central":
            st.info("Các chỉ số đã được máy chủ xác nhận lưu. Bài chưa hoàn thành; đổi đề sẽ mở một phiên mới cùng mã HS và mã đề, không xóa chỉ số cũ.")
        elif handoff == "empty":
            st.info("Chưa có lượt trao đổi để lưu. Có thể chọn đề mới.")
        else:
            st.warning("Chưa lưu về máy chủ. Hãy tải tệp dự phòng trước khi đổi đề. Không gửi tệp hội thoại nguyên văn vào bảng nghiên cứu.")
        reset_left, reset_right = st.columns(2)
        with reset_left:
            if st.button("Hủy · Tiếp tục bài", key="v592_cancel_reset", use_container_width=True):
                st.session_state["v592_confirm_reset"] = False
                st.rerun()
        with reset_right:
            if handoff == "central":
                if st.button("Đổi đề · Giữ chỉ số đã lưu", key="v592_do_reset", use_container_width=True):
                    leave_current(sync_state["scope"])
            elif handoff == "empty":
                if st.button("Đổi đề mới (chưa có dữ liệu)", key="v592_do_reset", use_container_width=True):
                    leave_current()
            else:
                try:
                    backup_data, backup_name, backup_mime = fallback_backup(ss)
                except (ResumeError, ValueError, TypeError, KeyError):
                    st.error("Chưa tạo được tệp an toàn. Hãy giữ phiên hiện tại và báo giáo viên.")
                else:
                    backup_token = ss["id"] + ":" + hashlib.sha256(backup_data).hexdigest()
                    if backup_mime == "text/csv":
                        st.caption("Tệp CSV chỉ số ẩn danh; giáo viên có thể thu về máy. Muốn giữ nguyên hội thoại, tải thêm JSON ở mục cuối bài.")
                    else:
                        st.caption("Tệp JSON dùng khôi phục riêng tư; chứa đề/hội thoại. Chưa có CSV chỉ số đầy đủ. Không nộp JSON làm dữ liệu nghiên cứu.")
                    def record_backup_request():
                        st.session_state["v761_requested_backup"] = backup_token
                    st.download_button("Tải tệp dự phòng", backup_data, backup_name, backup_mime,
                        key=f"v761_dl_{ss['id']}", on_click=record_backup_request, use_container_width=True)
                    requested = st.session_state.get("v761_requested_backup") == backup_token
                    confirmed = st.checkbox("Em đã kiểm tra và giữ tệp tải xuống.",
                        key=f"v761_confirm_{backup_token}", disabled=not requested)
                    if st.button("Đã giữ tệp · Đổi đề mới", key="v592_do_reset", use_container_width=True,
                                 disabled=not backup_confirmed(backup_token, st.session_state.get("v761_requested_backup"), confirmed)):
                        leave_current()
    # Hiển thị trạng thái T1–T3 thay vì thanh S0–S3 cũ.
    pedagogy = (ss.get("learner_model") or {}).get("pedagogy_state") or {}
    pedagogy_stage = pedagogy.get("stage", "exploring")
    stage_label = {
        "exploring": "T1 – Tìm hướng giải",
        "concluded": "T2 – Kiểm chứng kết luận",
        "writing": "T3 – Hỗ trợ trình bày",
    }.get(pedagogy_stage, "Gia sư gợi mở")
    stage_strip(pedagogy_stage, independent=ss["phase"] in ("S3", "Done"), closed=bool(ss.get("session_closed")))
    if ss["phase"] in ("S3", "Done"):
        st.caption("Bài vận dụng độc lập · Gia sư không gợi ý trong giai đoạn này.")
    elif ss.get("session_closed"):
        st.caption("Lượt hướng dẫn đã kết thúc. Đây không phải điểm đánh giá.")
    else:
        st.caption(f"🧭 Gia sư đang hỗ trợ: **{stage_label}**. Đây là trạng thái hỗ trợ, không phải điểm đánh giá.")
    tutor_jump_links()

    # Trên màn hình nhỏ, đề bài + hình cần xuất hiện trước hội thoại.
    support_col, chat_col = st.columns([1.25, 1.85], gap="medium")
    incoming_from_chat = None
    quick_message = None
    with chat_col:
        with st.container(key="v74_chat_panel"):
            panel_title("Hội thoại với gia sư", anchor="v74-chat", tone="teal")
            if ss["phase"] in ("S0", "S1", "S2"):
                with st.container(height=555, border=True, key="v74_chat_history"):
                    for m in ss["messages"]:
                        with st.chat_message("assistant" if m["role"] == "assistant" else "user",
                                             avatar="🤖" if m["role"] == "assistant" else "🧑‍🎓"):
                            st.write(m["text"])
                            if m.get("source") and m["role"] == "assistant":
                                st.caption("Khởi động gia sư" if m["source"].startswith("Khởi động S0") else m["source"])
                if ss.get("pending_image"):
                    st.info("Ảnh đã được đọc sơ bộ. Hãy kiểm tra nội dung ở **Góc hỗ trợ** trước khi tiếp tục.")
                incoming_from_chat = st.chat_input(
                    "Hỏi gia sư hoặc đính kèm ảnh đề / ảnh bài làm…",
                    key=f"v5_chat_input_{ss['id']}",
                    accept_file=True, file_type=["jpg", "jpeg", "png", "webp"],
                    max_chars=1400, disabled=bool(ss.get("pending_image")) or bool(ss.get("session_closed")),
                )
                st.caption("Hướng dẫn đã kết thúc; chọn Đổi đề để bắt đầu lượt học mới." if ss.get("session_closed")
                           else "Enter để gửi · Gia sư nhớ bước em đã làm · Ảnh đề hoặc bài giải phải được xác nhận · Không nhập thông tin cá nhân")
            elif ss["phase"] == "S3":
                st.info("**Bài vận dụng độc lập:** Gia sư tạm dừng để em tự làm.")
                with st.container(border=True):
                    st.markdown("**Bài toán vận dụng**")
                    st.write(ss["s3_problem"])
                answer = st.text_area("Trình bày cách giải của em", value=ss.get("s3_answer", ""),
                                      key=f"tutor_s3_{ss['id']}", height=260)
                if st.button("✅ Nộp bài vận dụng", type="primary", key=f"submit_s3_{ss['id']}"):
                    if len(answer.strip()) < 15:
                        st.warning("Em cần viết thêm những bước lập luận trước khi nộp.")
                    else:
                        ss["s3_answer"] = answer
                        ss["phase"] = "Done"
                        st.rerun()
            else:
                st.success("Em đã nộp bài tự làm. Giáo viên sẽ kiểm tra; ứng dụng không tự chấm điểm.")

    with support_col:
        with st.container(key="v74_support_panel"):
            # V5.7: hiển thị đề NGAY TRÊN hình, không giấu trong expander.
            panel_title("📄 Đề bài đang học", anchor="v74-problem")
            with st.container(key="v74_problem_panel"):
                st.write(ss["problem"])
            panel_title("Hình vẽ hỗ trợ", tone="purple")
            with st.container(key="v74_geometry_panel"):
                geometry_problem = strip_empty_image_description(ss.get("problem", ""))
                diagram=match_diagram(geometry_problem, ss.get("related_lessons",[]))
                # V6 research: opt-in external renderer; legacy drawing remains available.
                from geometry_geogebra_v60 import construction_options, render_geogebra, render_manual_geogebra
                from geometry_extended_v61 import geometry_for_part
                # A warm Streamlit worker may still have the pre-update
                # relation parser. Only refresh that module on a missed match.
                ggb_options = construction_options(geometry_problem, diagram)
                if not ggb_options:
                    import geometry_chapter_v_relations as relations
                    if not hasattr(relations, "altitude_circle"):
                        from importlib import reload
                        reload(relations)
                        ggb_options = construction_options(geometry_problem, diagram)
                natural_static_spec = next((spec for spec in ggb_options.values()
                                            if spec.get("natural_family")), None)
                with st.expander("📐 GeoGebra – hình học thử nghiệm", expanded=True):
                    ggb_enabled = st.checkbox(
                        "Bật GeoGebra (tải từ geogebra.org)",
                        value=bool(st.session_state.get("v61_ggb_opt_in", False)),
                        key=f"v60_ggb_{ss['id']}")
                    # Remember only the user's explicit choice during this browser session.
                    st.session_state["v61_ggb_opt_in"] = bool(ggb_enabled)
                    if ggb_enabled:
                        manual = "Em tự dựng hình (GeoGebra)"
                        from geometry_plan_v61 import verified_local_geometry, analyze_problem, GeometryPlanError
                        problem_text = geometry_problem
                        digest = hashlib.sha256(problem_text.encode("utf-8")).hexdigest()[:20]
                        plan_key = f"ggb083_plan_{ss['id']}_{digest}_v64"
                        auto_name = "Hình theo giả thiết"
                        if not ggb_options:
                            try:
                                local_spec = verified_local_geometry(problem_text)
                                ggb_options[auto_name] = local_spec
                            except GeometryPlanError:
                                pass
                        # The local complete grammar requires no AI request or checkbox.
                        # Unrecognized problems retain an explicit AI request and review.
                        if not ggb_options and ss.get("use_ai") and ai_is_enabled():
                            proposed = st.session_state.get(plan_key)
                            if not proposed:
                                if st.button("🤖 Thử dựng hình bằng AI", key=f"{plan_key}_run"):
                                    st.session_state.pop(f"{plan_key}_agree", None)
                                    try:
                                        with st.spinner("Đang phân tích hình học…"):
                                            st.session_state[plan_key] = analyze_problem(
                                                problem_text, secret_value("GEMINI_API_KEY"),
                                                secret_value("GEMINI_MODEL") or "gemini-3.5-flash-lite")
                                    except GeometryPlanError as exc:
                                        reasons = {
                                            "unsupported": "Đề có quan hệ hình học chưa được hỗ trợ.",
                                            "missing_measure": "Chưa nhận đủ số đo đã cho.",
                                            "inconsistent_measure": "Dữ kiện dựng hình chưa tương thích.",
                                            "invalid_plan": "Kế hoạch AI chưa qua kiểm tra.",
                                            "invalid_json": "Gemini chưa trả dữ liệu đúng định dạng.",
                                            "gemini_request": "Chưa nhận được phản hồi Gemini."
                                        }
                                        st.warning(reasons.get(exc.code, reasons["invalid_plan"]))
                                    except Exception:
                                        st.warning("Chưa xử lý được yêu cầu dựng hình.")
                            proposed = st.session_state.get(plan_key)
                            if proposed:
                                if proposed.get("review_required", True):
                                    st.caption("AI đã đề xuất hình; cần đối chiếu trước khi sử dụng.")
                                    for item in proposed["evidence"]:
                                        st.write(item["relation"])
                                    verified = st.checkbox(
                                        "Giả thiết và số đo đúng, đầy đủ theo đề.",
                                        key=f"{plan_key}_agree")
                                    if verified:
                                        ggb_options[auto_name] = proposed
                                else:
                                    ggb_options[auto_name] = proposed
                        if not ggb_options:
                            st.info("Chưa nhận diện được đầy đủ các quan hệ hình học trong đề. Em có thể tự dựng hình hoặc gửi hình đã vẽ để đối chiếu.")
                        choice_key = f"v60_ggb_choice_{ss['id']}"
                        focus = ss.pop("v60_pending_geometry_part", None)
                        if focus in ("a","b"):
                            kind = "two_circles" if focus == "a" else "annulus"
                            target = next((name for name, spec in ggb_options.items() if spec["kind"] == kind), None)
                            if target and st.session_state.get(choice_key) != manual:
                                st.session_state[choice_key] = target
                        if len(ggb_options) == 1:
                            only_name = next(iter(ggb_options))
                            # Keep manual drawing available without requiring a selection.
                            manual_requested = st.checkbox("Tự dựng hình", key=f"{plan_key}_manual")
                            ggb_choice = manual if manual_requested else only_name
                        elif ggb_options:
                            if st.session_state.get(choice_key) not in [*ggb_options, manual]:
                                st.session_state.pop(choice_key, None)
                            ggb_choice = st.radio("Chọn hình theo yêu cầu", [*ggb_options, manual], key=choice_key)
                        else:
                            ggb_choice = manual
                        if ggb_choice == manual:
                            st.caption("Hình tự dựng chưa được kiểm chứng.")
                            components.html(render_manual_geogebra(), height=440, scrolling=True)
                        else:
                            spec = ggb_options[ggb_choice]
                            view_state=ss.get("v61_geometry_view",{})
                            active_view=view_state.get("part") if view_state.get("digest")==digest else None
                            spec=geometry_for_part(problem_text,spec,active_view)
                            if spec.get("practice_family")=="P1":
                                st.caption("Chỉ dựng điểm và đoạn theo giả thiết; em tự xác định đường tròn cần tìm.")
                            elif spec.get("practice_family")=="P2":
                                st.caption("Bán kính minh họa vì đề không cho bán kính; chỉ ghi số đo hai cung đã cho.")
                            elif spec.get("natural_family"):
                                st.caption(spec["natural_caption"])
                            components.html(render_geogebra(spec), height=410 if spec["kind"] in ("double_tangent", "double_tangent_param", "structured") else 390, scrolling=True)
                            if spec["kind"] == "structured":
                                if st.checkbox("Xem chi tiết phân tích (tùy chọn)", key=f"{plan_key}_details"):
                                    st.caption("Nguồn: " + spec.get("analysis_source", "Quy tắc hình học"))
                                    for item in spec.get("evidence", []):
                                        st.write(item["relation"])
                                        st.caption(("Dữ kiện diễn giải: " if spec.get("natural_family") or spec.get("normalized_wording") else "Căn cứ: ") + item["evidence"])

                if natural_static_spec:
                    # The new local symbolic renderer also works without
                    # enabling an external service or transmitting the problem.
                    from geometry_natural_v763 import render_natural_static
                    if not ggb_enabled:
                        st.caption("Hình theo giả thiết; kích thước chưa cho chỉ minh họa.")
                        components.html(render_natural_static(natural_static_spec), height=310, scrolling=False)
                        st.caption(natural_static_spec["natural_caption"])
                    else:
                        with st.expander("Hình tĩnh dự phòng (không cần GeoGebra)"):
                            components.html(render_natural_static(natural_static_spec), height=310, scrolling=False)
                            st.caption(natural_static_spec["natural_caption"])
                elif diagram:
                    if not ggb_enabled:
                        st.caption("Hình biểu diễn dữ kiện theo mẫu đã kiểm tra; "
                                   "KHÔNG dùng hình thay cho chứng minh.")
                        if not diagram["exact_given"]:
                            st.warning("Đây là hình minh họa dạng toán, chưa phải hình chuẩn "
                                       "chính xác của mọi đề. Em cần đối chiếu dữ kiện.")
                        mode_v57=st.radio(
                            "Cách sử dụng hình",
                            ["Xem hình theo đề","Tập tự vẽ từng bước"],
                            horizontal=True, key=f"v57_mode_{ss['id']}")
                        if mode_v57=="Tập tự vẽ từng bước":
                            stage_v57=st.slider(
                                "Bước dựng hình",0,len(diagram["steps"])-1,0,
                                key=f"v57_stage_{ss['id']}")
                            st.info(f"Bước {stage_v57+1}: {diagram['steps'][stage_v57]}")
                        else:
                            stage_v57=len(diagram["steps"])-1
                            st.caption("Chỉ thể hiện điều đã cho; không vẽ sẵn các dấu hiệu cần chứng minh.")
                        auxiliary_v57=st.checkbox(
                            "Hiện thêm OP, OQ (đường phụ)",
                            value=False, key=f"v57_aux_{ss['id']}",
                            disabled=diagram["kind"]!="pq")
                        components.html(render_diagram(
                            diagram,stage_v57,auxiliary=auxiliary_v57),
                            height=295,scrolling=False)
                        if diagram["kind"]=="pq":
                            st.caption("Nét đứt MQ: đường đang cần chứng minh là tiếp tuyến. "
                                       "Chưa đánh dấu MQ vuông góc OQ.")
                    with st.expander("🪜 Hướng dẫn em tự dựng hình"):
                        for k,instruction in enumerate(diagram["steps"],1):
                            st.write(str(k)+". "+instruction)
                    with st.expander("📷 Kiểm tra hình em tự vẽ"):
                        st.caption("Ảnh được Gemini mô tả và so sánh dữ kiện khi em chủ động đồng ý. "
                                   "Không tự chấm hình đúng hoặc xác nhận lời giải.")
                        pic=st.file_uploader(
                            "Chọn ảnh hình vẽ (JPG/PNG/WebP)",
                            type=["jpg","jpeg","png","webp"],
                            accept_multiple_files=False,
                            key=f"v57_pic_{ss['id']}")
                        # Clear stale commentary whenever a different drawing is
                        # uploaded; one AI observation must never attach to a new image.
                        if pic is None:
                            ss.pop("v57_diagram_review",None)
                            ss.pop("v57_diagram_image_hash",None)
                        else:
                            new_hash=hashlib.sha256(pic.getvalue()).hexdigest()[:16]
                            if ss.get("v57_diagram_image_hash")!=new_hash:
                                ss["v57_diagram_image_hash"]=new_hash
                                ss.pop("v57_diagram_review",None)
                        consent=st.checkbox(
                            "Em đã che tên, lớp và đồng ý gửi ảnh cho Gemini",
                            key=f"v57_pic_consent_{ss['id']}")
                        if st.button(
                            "🔍 So sánh hình với dữ kiện đề",
                            disabled=not (pic is not None and consent and ai_is_enabled()),
                            key=f"v57_pic_check_{ss['id']}",
                            use_container_width=True):
                            with st.spinner("Đang kiểm tra nhãn và nét hình, chưa chấm đúng sai…"):
                                try:
                                    diagnosis=read_student_diagram_image(
                                        pic.getvalue(),ss["problem"],
                                        secret_value("GEMINI_API_KEY"),
                                        secret_value("GEMINI_MODEL") or "gemini-2.5-flash")
                                except ImageReadingError as error:
                                    st.error(str(error))
                                else:
                                    ss["v57_diagram_review"]=diagnosis
                                    st.rerun()
                        review=ss.get("v57_diagram_review")
                        if isinstance(review,dict):
                            st.warning("Kết quả quan sát AI còn cần em hoặc giáo viên xác nhận.")
                            for caption,key in (
                                ("Chi tiết nhìn thấy","observed"),
                                ("Điểm có thể thiếu/sai","possible_mismatches"),
                                ("Điểm chưa chắc chắn","uncertain"),
                            ):
                                if review.get(key):
                                    st.write("**"+caption+":**")
                                    for entry in review[key]:
                                        st.write("• "+entry)
                            st.caption("Độ rõ ảnh: "+review.get("image_quality","cần kiểm tra"))
                        if not ai_is_enabled():
                            st.caption("Gemini chưa sẵn sàng, em có thể tự đối chiếu từng bước dựng hình.")
                elif not ggb_enabled and ggb_options:
                    st.info("Đã nhận diện được hình theo giả thiết. Bật GeoGebra ở trên để xem hình.")
                elif not ggb_enabled:
                    st.info("Chưa có mẫu hình được kiểm chứng phù hợp hoàn toàn với đề này. "
                            "Trợ lý không tự vẽ hình có thể sai giả thiết. "
                            "Em có thể gửi ảnh hình vẽ qua khung chat để cùng đối chiếu.")
            st.divider()
            panel_title("Góc hỗ trợ", anchor="v74-support", tone="teal")
            # Đề đã đặt trên hình; không lặp lại phía dưới.
            if ss.get("pending_image") and ss["phase"] in ("S0", "S1", "S2"):
                draft = ss["pending_image"]
                kind = draft.get("kind", "problem")
                st.warning("**Bắt buộc kiểm tra ảnh:** AI có thể đọc nhầm ký hiệu, số liệu hoặc nét chữ viết tay.")
                with st.container(border=True):
                    if kind == "work":
                        st.markdown("**✍️ Xác nhận bài làm của em**")
                        corrected = st.text_area(
                            "Những bước em đã viết (em có thể sửa)",
                            value=draft.get("work_text", ""),
                            key=f"v52_work_review_{ss['id']}_{draft['token']}", height=200)
                        question = st.text_input("Em muốn gia sư giúp ở đâu?",
                            value=draft.get("note", "") or "Em muốn biết bước nào cần kiểm tra lại.",
                            key=f"v52_work_question_{ss['id']}_{draft['token']}")
                        if draft.get("uncertain_details"):
                            st.caption("Chữ/ký hiệu cần kiểm tra: " + "; ".join(draft["uncertain_details"]))
                        confirmed = st.checkbox("Em đã đối chiếu từng dòng với bài viết thật; em hiểu AI chưa chấm đúng/sai.",
                            key=f"v52_work_confirm_{ss['id']}_{draft['token']}")
                        if st.button("✅ Gửi bài làm đã kiểm tra để gia sư gợi mở", disabled=not confirmed,
                                     key=f"v52_work_accept_{ss['id']}", type="primary", use_container_width=True):
                            if len(corrected.strip()) < 2:
                                st.warning("Em cần nhập các bước em đã viết.")
                            else:
                                ss["pending_work_message"] = (
                                    "Đây là bài làm của em được em đối chiếu từ ảnh (chưa được xác nhận đúng sai):\n"
                                    + corrected.strip()[:1100] + "\nĐiều em muốn hỏi: " + question.strip()[:180]
                                    + "\nHãy hỏi em một câu để tự kiểm tra bước cần xem lại, đừng giải thay.")
                                ss.pop("pending_image", None)
                                st.rerun()
                    else:
                        corrected = st.text_area(
                            "Đề trong ảnh (sửa nếu có chỗ sai)",
                            value=draft.get("problem_text", ""),
                            key=f"v52_image_review_text_{ss['id']}_{draft['token']}", height=155)
                        sketch = st.text_area("Mô tả hình vẽ/nhãn điểm",
                            value=draft.get("diagram_description", ""),
                            key=f"v52_image_review_diagram_{ss['id']}_{draft['token']}", height=95)
                        if draft.get("uncertain_details"):
                            st.caption("Chỗ cần kiểm tra: " + "; ".join(draft["uncertain_details"]))
                        how = st.radio("Dùng ảnh vào đâu?", ["Bổ sung vào đề đang học", "Bắt đầu đề mới"],
                            key=f"v52_image_import_{ss['id']}_{draft['token']}")
                        checked = st.checkbox("Em đã đối chiếu đề và hình với ảnh gốc.",
                            key=f"v52_image_confirm_{ss['id']}_{draft['token']}")
                        if st.button("✅ Dùng đề đã xác nhận", disabled=not checked,
                            key=f"v52_image_accept_{ss['id']}", type="primary", use_container_width=True):
                            verified_text = corrected.strip()
                            if len(verified_text) < 12:
                                st.warning("Em cần ghi rõ đề toán đã kiểm tra.")
                            else:
                                diagram_text = normalize_diagram_description(sketch)
                                if diagram_text:
                                    verified_text += "\n[Mô tả hình đã được đối chiếu: " + diagram_text[:900] + "]"
                                if how == "Bắt đầu đề mới":
                                    ss.pop("v60_pending_geometry_part", None)
                                    ss["problem"] = verified_text[:2500]
                                    fresh_route=detect_linked_lessons(ss["problem"])
                                    ss["selected_lesson"] = fresh_route["primary_lesson"]
                                    ss["related_lessons"] = fresh_route["lessons"]
                                    ss.pop("v57_diagram_review",None)
                                    ss["chosen_exercise"] = None
                                    ss["messages"] = [{"role":"assistant", "text":
                                        "Mình đã nhận đề mới sau khi em kiểm tra ảnh. Em hãy thử nêu một dữ kiện trước nhé?",
                                        "source":"Khởi động S0 · ảnh đã xác nhận"}]
                                    ss.update({"phase":"S0", "turns":0,"highest_hint":None,"s0":"","s2":"",
                                        "s3_problem":"","s3_answer":"","learner_model":{},"support_log":[],
                                        "geometry_observations":[], "geometry_pending":False,
                                        "lesson_completed":False, "session_closed":False})
                                else:
                                    ss["problem"] = (ss["problem"] + "\n[Dữ kiện bổ sung từ ảnh đã xác nhận: "
                                        + verified_text[:1100] + "]")[:3500]
                                    ss["messages"].append({"role":"assistant", "text":
                                        "Mình đã bổ sung thông tin từ ảnh. Em muốn thử bước nào tiếp theo?",
                                        "source":"Ảnh đã được đối chiếu"})
                                ss.pop("v57_diagram_review",None)
                                ss["problem_from_image"] = True
                                ss.pop("pending_image", None)
                                st.rerun()
                    if st.button("✕ Hủy ảnh", key=f"v52_image_cancel_{ss['id']}", use_container_width=True):
                        ss.pop("pending_image", None)
                        st.rerun()
            if ss["phase"] in ("S0", "S1", "S2"):
                ready_ai = ai_is_enabled()
                ss["use_ai"] = st.toggle("🤖 Gia sư Gemini", value=bool(ss.get("use_ai", False)),
                                          disabled=not ready_ai, key=f"topic_use_ai_{ss['id']}",
                                          help="Khi bật, đề và tin nhắn học tập có thể được gửi đến Gemini.")
                if ss["use_ai"] and ready_ai:
                    st.caption("● Gemini được bật · xem nguồn ngay dưới câu trả lời.")
                elif ready_ai:
                    st.caption("● Học liệu giáo viên · có thể bật Gemini.")
                else:
                    st.caption("● Học liệu dự phòng · Gemini chưa sẵn sàng.")
                ss["image_kind"] = st.radio("Ảnh gửi trong ô chat là:",
                    ["Đề toán", "Bài làm của em"], horizontal=True,
                    key=f"v52_image_kind_{ss['id']}",
                    help="Chọn trước khi đính kèm ảnh. Với bài làm, gia sư chỉ đọc các bước em viết, không tự chấm điểm.")
                st.checkbox("Tôi đã che thông tin cá nhân và đồng ý gửi ảnh đính kèm đến Gemini",
                            key=f"v5_image_consent_{ss['id']}",
                            help="Chỉ áp dụng khi em đính kèm ảnh trong ô chat. Nội dung ảnh có thể gửi tới nhà cung cấp AI.")
                # V5.1 – minh bạch mức gợi ý, chỉ là dấu hiệu tạm, không phải chấm điểm.
                model = ss.get('learner_model') or {}
                if model.get('hint_level'):
                    level = int(model['hint_level'])
                    st.caption(f"💡 Mức gợi mở hiện tại: **{level}/3** · "
                               + {1:'Định hướng', 2:'Chia bước nhỏ', 3:'Ví dụ / hình dung'}.get(level,'Định hướng'))
                with st.expander('🧭 Gia sư đang theo dõi điều gì?', expanded=False):
                    st.caption('Đây là ghi nhận tạm từ hội thoại, **không phải kết quả chấm đúng/sai**. Em có thể sửa nếu gia sư hiểu nhầm.')
                    if model.get('observed'):
                        st.markdown('**Điều em đã trình bày**')
                        st.caption(str(model['observed'][-1])[:195])
                    if model.get('needs_work'):
                        st.markdown('**Điểm cần làm rõ**')
                        st.write(str(model['needs_work'])[:160])
                    if model.get('misconception'):
                        st.markdown('**Khả năng có nhầm lẫn cần kiểm tra**')
                        st.write(str(model['misconception'])[:165])
                    if not model:
                        st.caption('Sau lượt trả lời đầu tiên, gia sư sẽ ghi nhận lời em đã viết.')
                st.markdown('**Khi cần gợi ý thêm**')
                can_request = ss["phase"] != "S0" and not ss.get("pending_image") and not ss.get("session_closed")
                if st.button("💡 Hỏi dễ hơn", key=f"easier_{ss['id']}",
                             use_container_width=True, disabled=not can_request):
                    quick_message = "Em vẫn chưa hiểu. Hãy hỏi một bước nhỏ hơn, không lặp lại điều em đã làm đúng."
                if st.button("🖍️ Gợi bằng hình dung", key=f"visual_{ss['id']}",
                             use_container_width=True, disabled=not can_request):
                    quick_message = "Em muốn hình dung bằng hình vẽ hoặc ví dụ trực quan, chưa cần lời giải."
                if st.button("📘 Nhắc một kiến thức nền", key=f"foundation_{ss['id']}",
                             use_container_width=True, disabled=not can_request):
                    quick_message = "Em đang quên một kiến thức nền. Hãy nhắc một ý ngắn rồi hỏi em tự vận dụng."
                if st.button('✅ Em nghĩ mình đã hiểu', key=f"ready_{ss['id']}",
                             use_container_width=True, disabled=not can_request):
                    quick_message = ('Em nghĩ mình đã hiểu bước này. Hãy yêu cầu em giải thích căn cứ, '
                                     'không kết luận thay em; nếu em giải thích ổn mới chuyển sang tự kiểm chứng.')
                if ss["phase"] == "S0":
                    st.caption("Em hãy thử viết suy nghĩ đầu tiên trong khung chat để mở gợi ý.")
                with st.expander("⚙️ Tùy chọn cách hướng dẫn", expanded=False):
                    ss["style"] = st.selectbox("Phong cách", ["Gợi mở vừa sức", "Giải thích dễ hiểu", "Gợi hình trực quan"],
                        index=["Gợi mở vừa sức", "Giải thích dễ hiểu", "Gợi hình trực quan"].index(
                            ss.get("style", "Gợi mở vừa sức")), key=f"topic_style_{ss['id']}")
                with st.expander("📚 Kiến thức nền theo bài", expanded=False):
                    lesson = LESSONS.get(ss.get("selected_lesson"))
                    if lesson:
                        concepts = lesson.get("concepts", [])
                        if concepts:
                            selected_concept = st.selectbox("Chọn một nội dung để nhắc lại",
                                list(range(len(concepts))), format_func=lambda i: concepts[i][0],
                                key=f"concept_{ss['id']}")
                            st.write(concepts[selected_concept][1])
                    else:
                        st.caption("Chưa nhận diện chắc mạch kiến thức. Em có thể hỏi giáo viên.")
                st.markdown('**🧰 Công cụ bổ trợ khác**')
                with st.expander("📐 Hình học động – tự kéo để quan sát", expanded=False):
                    default_model = LESSON_DEFAULT.get(ss.get("selected_lesson"), "circle_circle")
                    st.caption("Di chuyển thanh trượt và dự đoán trước khi mở nhận xét. Mô hình là ví dụ kiến thức nền, không tự vẽ hình riêng của đề.")
                    if default_model == "circle_circle":
                        st.caption("B17: dự đoán được ghi nhận chỉ sau khi em chọn đáp án và bấm Kiểm chứng.")
                        gR = st.slider("Bán kính R", min_value=1, max_value=7, value=5,
                                       key=f"v54_R_{ss['id']}")
                        gr = st.slider("Bán kính r", min_value=1, max_value=7, value=3,
                                       key=f"v54_r_{ss['id']}")
                        gd = st.slider("Khoảng cách d", min_value=0, max_value=14, value=2,
                                       key=f"v54_d_{ss['id']}")
                        components.html(circle_observation_html(gR, gr, gd), height=220)
                        gpred = st.radio(
                            "Em dự đoán hai đường tròn có bao nhiêu điểm chung?",
                            ["0", "1", "2", "Vô số"], index=None, horizontal=True,
                            key=f"v54_prediction_{ss['id']}",
                        )
                        gcurrent = (gR, gr, gd, gpred)
                        grecord = ss.get("geometry_last_checked")
                        if st.button(
                            "🔍 Kiểm chứng dự đoán", type="primary",
                            key=f"v54_verify_{ss['id']}",
                            disabled=(gpred is None or ss.get("session_closed", False)),
                            use_container_width=True,
                        ):
                            latest_key = (gR, gr, gd, gpred)
                            if ss.get("geometry_last_key") == latest_key:
                                st.info("Dự đoán này đã được ghi nhận. Hãy đổi thông số hoặc đáp án để thử tiếp.")
                            else:
                                checked_record = check_circle_prediction(gR, gr, gd, gpred)
                                ss.setdefault("geometry_observations", []).append(checked_record)
                                ss["geometry_observations"] = ss["geometry_observations"][-30:]
                                ss["geometry_last_checked"] = checked_record
                                ss["geometry_last_key"] = latest_key
                                ss["geometry_pending"] = True
                                ss.setdefault("learner_model", {})["geometry_observations"] = ss["geometry_observations"]
                                st.rerun()
                        if grecord and gcurrent == (
                            grecord["R"], grecord["r"], grecord["d"], grecord["predicted"]
                        ):
                            if grecord["correct"]:
                                st.success(grecord["feedback"])
                            else:
                                st.warning(grecord["feedback"])
                            state = geometry_insight(ss.get("geometry_observations", []))
                            st.caption(f"Đã kiểm chứng {state.get('checked_predictions', 0)} dự đoán. "
                                       "Dự đoán đúng chưa có nghĩa đã hiểu hoặc giải đúng cả bài.")
                            if ss.get("geometry_pending") and ss.get("phase") in ("S0", "S1", "S2"):
                                if st.button(
                                    "💬 Gửi kết quả quan sát cho gia sư",
                                    key=f"v54_send_{ss['id']}", use_container_width=True,
                                    disabled=bool(ss.get("session_closed")),
                                ):
                                    observation = (
                                        f"Em đã kiểm chứng dự đoán trên hình học động B17: "
                                        f"R = {gR}, r = {gr}, d = {gd}; em chọn "
                                        f"{gpred} điểm chung. Em muốn hiểu và tự giải thích "
                                        f"căn cứ toán học, thầy/cô hãy gợi mở một bước."
                                    )
                                    quick_message = observation
                        else:
                            st.info("Em hãy chọn số điểm chung và bấm Kiểm chứng để ghi nhận.")
                    else:
                        components.html(geometry_html(default_model), height=640, scrolling=True)
                with st.expander("⌨️ Bàn phím ký hiệu Toán 9", expanded=False):
                    math_key = f"v52_math_text_{ss['id']}"
                    math_symbols = ["√", "²", "³", "π", "∠", "°", "≤", "≥", "⊥", "∥", "Δ", "|R−r|", "(O; R)", "≈", "≠"]
                    for start_idx in range(0, len(math_symbols), 5):
                        cols = st.columns(5, gap="small")
                        for j, token in enumerate(math_symbols[start_idx:start_idx+5]):
                            with cols[j]:
                                st.button(token, key=f"v52_math_token_{ss['id']}_{start_idx+j}",
                                    use_container_width=True, on_click=append_math_symbol, args=(math_key, token))
                    draft_math = st.text_area("Viết bước em đã làm, có thể bấm ký hiệu ở trên",
                        key=math_key, height=95, placeholder="Ví dụ: |R−r| = |5−3| = 2")
                    if st.button("💬 Gửi bước Toán này vào hội thoại", key=f"v52_math_send_{ss['id']}",
                                 use_container_width=True, disabled=not draft_math.strip() or bool(ss.get("pending_image"))):
                        quick_message = draft_math.strip()[:1100]
                with st.expander("🎙️ Nói để hỏi gia sư", expanded=False):
                    st.caption("Ghi âm ngắn bằng tiếng Việt. Chỉ gửi âm thanh đến Gemini sau khi em đồng ý. Em sẽ được sửa bản chép lời trước khi hỏi.")
                    voice_ready = bool(ss.get("use_ai") and ai_is_enabled())
                    audio = st.audio_input("Thu lời em hỏi", key=f"v52_audio_{ss['id']}")
                    consent_audio = st.checkbox("Âm thanh không chứa dữ liệu cá nhân; em đồng ý gửi đến Gemini để chép lời.",
                        key=f"v52_audio_consent_{ss['id']}")
                    if st.button("🔎 Chuyển giọng nói thành chữ", key=f"v52_audio_read_{ss['id']}",
                                 disabled=not (audio and consent_audio and voice_ready), use_container_width=True):
                        with st.spinner("Đang chép lời, chưa gửi câu hỏi cho gia sư…"):
                            try:
                                speech = transcribe_math_audio(audio.getvalue(), secret_value("GEMINI_API_KEY"),
                                    secret_value("GEMINI_MODEL") or "gemini-2.5-flash",
                                    mime_type="audio/wav")
                            except AudioReadingError as error:
                                st.error(str(error))
                            else:
                                ss["pending_voice"] = {"text":speech, "token":uuid.uuid4().hex[:8]}
                                st.rerun()
                    if not voice_ready:
                        st.caption("Cần bật Gia sư Gemini để chép lời. Nếu không, hãy dùng bàn phím.")
                    if ss.get("pending_voice"):
                        speech = ss["pending_voice"]
                        verified_speech = st.text_area("Em nghe lại và sửa lời AI đã chép",
                            value=speech["text"], key=f"v52_speech_verify_{ss['id']}_{speech['token']}", height=110)
                        st.warning("Kiểm tra đặc biệt các số, dấu căn, dấu mũ, nhãn điểm và thuật ngữ Toán.")
                        confirm_speech = st.checkbox("Em đã kiểm tra nội dung trước khi gửi cho gia sư",
                            key=f"v52_speech_confirm_{ss['id']}_{speech['token']}")
                        if st.button("💬 Gửi lời đã xác nhận", key=f"v52_speech_send_{ss['id']}",
                            use_container_width=True, disabled=not confirm_speech or len(verified_speech.strip())<3):
                            quick_message = verified_speech.strip()[:1100]
                            ss.pop("pending_voice",None)
                        if st.button("✕ Hủy bản ghi", key=f"v52_speech_cancel_{ss['id']}", use_container_width=True):
                            ss.pop("pending_voice",None)
                            st.rerun()
                if ss["phase"] != "S0":
                    with st.expander("✅ Khi em đã sẵn sàng", expanded=False):
                        if st.button("🔍 Tự kiểm chứng", key=f"goto_s2_{ss['id']}",
                                     use_container_width=True, disabled=ss["phase"] == "S2"):
                            ss["phase"] = "S2"
                            st.rerun()
                        if st.button("🚀 Bài vận dụng độc lập", key=f"goto_s3_{ss['id']}",
                                     use_container_width=True):
                            target = ss.get("selected_lesson")
                            skip = {ss["chosen_exercise"]["id"]} if ss.get("chosen_exercise") else set()
                            nxt = next_self_practice(target, forbidden_ids=skip)
                            if nxt:
                                ss["s3_problem"] = nxt["problem"]
                                ss["answered_practice_id"] = nxt["id"]
                                ss["phase"] = "S3"
                                st.rerun()
                            else:
                                st.warning("Chưa chọn được bài độc lập phù hợp. Em chọn bài học cụ thể hoặc hỏi giáo viên nhé.")
                        if ss["phase"] == "S2":
                            ss["s2"] = st.text_area("Phiếu tự kiểm chứng: em viết lập luận bằng lời của mình",
                                value=ss.get("s2", ""), key=f"tutor_s2_{ss['id']}", height=150)
            else:
                st.success("Bài độc lập · gia sư tạm khóa gợi ý" if ss["phase"] == "S3" else "Đã hoàn tất lượt học")
                st.caption("Không hiển thị gợi ý trong giai đoạn vận dụng độc lập.")

    incoming = quick_message
    if ss.get("pending_work_message") and ss["phase"] in ("S0", "S1", "S2"):
        incoming = ss.pop("pending_work_message")
    if incoming_from_chat and ss["phase"] in ("S0", "S1", "S2"):
        files = list(getattr(incoming_from_chat, "files", []) or [])
        typed = str(getattr(incoming_from_chat, "text", "") or "").strip()
        if files:
            if not (ss.get("use_ai") and ai_is_enabled()):
                st.warning("Để đọc ảnh, em cần bật Gemini ở Góc hỗ trợ. Hoặc em có thể nhập đề bằng chữ.")
            elif not st.session_state.get(f"v5_image_consent_{ss['id']}", False):
                st.warning("Trước khi gửi ảnh, em cần che thông tin cá nhân và đánh dấu đồng ý gửi ảnh đến Gemini.")
            else:
                data = files[0].getvalue()
                if len(data) > MAX_IMAGE_BYTES:
                    st.error("Ảnh lớn hơn 8 MB; hãy chụp hoặc cắt ảnh nhỏ lại.")
                else:
                    kind = "work" if ss.get("image_kind") == "Bài làm của em" else "problem"
                    with st.spinner("Đang đọc " + ("bài làm" if kind == "work" else "đề toán") + ", chưa giải bài…"):
                        try:
                            reader = read_student_work_image if kind == "work" else read_math_image
                            parsed = reader(data, secret_value("GEMINI_API_KEY"),
                                secret_value("GEMINI_MODEL") or "gemini-2.5-flash")
                        except ImageReadingError as err:
                            st.error(str(err))
                        else:
                            ss["pending_image"] = {**parsed, "kind":kind, "note":typed[:300],
                                                   "token": uuid.uuid4().hex[:10]}
                            st.rerun()
        else:
            incoming = typed
    elif isinstance(incoming_from_chat, str):
        incoming = incoming_from_chat
    if incoming and ss.get("session_closed"):
        st.info("Phiên hướng dẫn đã kết thúc. Chọn Đổi đề để bắt đầu lượt mới.")
    elif incoming and ss["phase"] in ("S0", "S1", "S2"):
        if len(incoming.strip()) < 3:
            st.warning("Em hãy viết rõ hơn một chút nhé.")
        else:
            user_step = incoming.strip()[:1400]
            ss["messages"].append({"role": "student", "text": user_step})
            ss["geometry_pending"] = False if "hình học động B17" in user_step else ss.get("geometry_pending", False)
            if ss["phase"] == "S0":
                ss["s0"] = user_step
                ss["phase"] = "S1"
            ss["turns"] += 1
            with st.spinner("Gia sư đang tìm chỗ em cần hỗ trợ…"):
                reply, source, meta = ask_tutor(
                    ss["problem"], user_step, lid, ss["messages"], ss["turns"],
                    ss["use_ai"], chosen_exercise=ss.get("chosen_exercise"),
                    learner_model={**ss.get("learner_model", {}),
                                   "geometry_observations":ss.get("geometry_observations", [])},
                    style=ss["style"], phase=ss["phase"]) 
            
            from geometry_extended_v61 import requested_geometry_part
            explicit_view=requested_geometry_part(user_step)
            if explicit_view:
                ss["v61_geometry_view"]={"digest":hashlib.sha256(ss["problem"].encode("utf-8")).hexdigest()[:20],"part":explicit_view}
            if meta.get("v60_focus_changed") and meta.get("v60_active_part") in ("a","b"):
                ss["v60_pending_geometry_part"] = meta["v60_active_part"]
            ped = (meta.get("learning") or {}).get("pedagogy_state", {})
            
            # A mathematically verified completion must not retain a stale
            # "exploring" indicator from the earlier pedagogical classifier.
            st.session_state["t1t3_stage"] = (
                "concluded" if bool(meta.get("lesson_completed")) else
                (ped.get("stage", "missing") if isinstance(ped, dict) else "missing")
            )

            st.session_state["v53_debug"] = (
                f"use_ai={ss.get('use_ai')} | "
                f"ready={ai_is_enabled()} | "
                f"source={source} | "
                f"ai_used={meta.get('ai_used', False)} | "
                f"api_error={meta.get('api_error', False)} | "
                f"reason={meta.get('fallback_reason', 'none')}"
            )

            ss["lesson_completed"] = bool(meta.get("lesson_completed", False))
            ss["session_closed"] = bool(meta.get("session_closed", False))
            if meta.get("learning"):
                # V5.1: bộ xử lý đã xây dựng hồ sơ tạm tích lũy bằng chứng từ các lượt.
                ss["learner_model"] = meta["learning"]
            if meta.get('hint_level') and ss["phase"] == 'S1':
                ss["highest_hint"] = max(int(ss.get('highest_hint') or 0), int(meta['hint_level']))
            ss["last_source"] = source
            ss.setdefault("support_log", []).append({
                "turn": ss["turns"], "source": source, "ai_used": meta.get("ai_used", False),
                "reported_support": meta.get("support_level", "Không xác định"),
                "hint_level": meta.get("hint_level", 0),
                "diagnosis": meta.get("diagnostic", ""),
                "possible_misconception": meta.get("learning", {}).get("misconception", ""),
                "phase": ss["phase"]})
            ss["messages"].append({"role": "assistant", "text": reply,
                                    "source": source, "meta": meta})
            try:
                audit_result = audit_turn(
                    lesson=lid, problem=ss["problem"], student_step=user_step,
                    reply=reply, messages=ss["messages"], meta=meta,
                )
            except Exception:
                # Audit must never prevent the learner from continuing.
                audit_result = {"status": "not_evaluated", "flags": [],
                                "scope": "limited_rules"}
            revision_now = deployed_revision()
            report = event_from_turn(
                revision=revision_now, lesson=lid, phase=ss["phase"],
                turn=ss["turns"], source=source, meta=meta,
                use_ai=ss.get("use_ai", False), audit=audit_result,
            )
            ss["test_last_event"] = report
            if sync_state:
                sync_turn(sync_cfg, ss, meta.get("lesson") if meta.get("lesson") in LESSONS else lid,
                          ped.get("stage", "unknown") if isinstance(ped, dict) else "unknown",
                          source, meta, revision_now)
            if ss.get("research_enabled"):
                try:
                    event = make_event(
                        study_code=ss["student_code"],
                        session_key=ss["research_session_key"],
                        lesson=meta.get("lesson") if meta.get("lesson") in LESSONS else lid, turn=ss["turns"],
                        revision=revision_now if re.fullmatch(r"[0-9a-f]{7,40}",revision_now) else "unknown",
                        stage=ped.get("stage", "unknown") if isinstance(ped, dict) else "unknown",
                        source=source, meta=meta,
                        gemini_requested=ss.get("use_ai", False),
                    )
                    ss["research_events"] = append_event(
                        ss.get("research_events", []), event
                    )
                except (ValueError, TypeError, KeyError):
                    ss["research_error"] = True
            if ss.get("test_sync") and not ss.get("research_enabled"):
                ss["test_last_upload"] = upload_event(
                    report, secret_value("GITHUB_TEST_REPORT_TOKEN")
                )
            st.rerun()
    export = {"name":"TRỢ LÝ GỢI MỞ TOÁN 9", "topic":TOPIC_NAME,
              "student_code":ss["student_code"], "session_id":ss["id"], "started_at":ss["started_at"],
              "lesson":title,"problem":ss["problem"],"problem_from_image":ss.get("problem_from_image",False),"s0":ss["s0"],"conversation":ss["messages"],
              "s2":ss.get("s2",""),"s3_problem":ss["s3_problem"],"s3_answer":ss["s3_answer"],
              "highest_hint_level":ss["highest_hint"], "number_of_tutor_questions":ss["turns"], "learner_model_tentative":ss.get("learner_model", {}), "support_log":ss.get("support_log",[]), "record_status":ss["phase"],
              "lesson_completed":bool(ss.get("lesson_completed", False)), "session_closed":bool(ss.get("session_closed", False)),
              "geometry_predictions_checked":ss.get("geometry_observations", []),
              "notes":"Dữ liệu lượt thử lưu trong phiên trình duyệt; không thay cho minh chứng có xác thực."}
    with st.expander("📡 Kiểm tra kỹ thuật ẩn danh (không cần chụp ảnh)", expanded=False):
        if ss.get("test_sync"):
            if ss.get("test_last_upload") is True:
                st.success("Đã đồng bộ lượt kiểm thử lên GitHub.")
            elif ss.get("test_last_upload") is False:
                st.warning("Chưa đồng bộ được; có thể sao chép báo cáo dưới đây.")
        st.caption("Chất lượng: chỉ phát hiện một số quy tắc hình thức và lỗi "
                   "suy luận B14 đã biết. Không có cảnh báo KHÔNG đồng nghĩa "
                   "câu trả lời đúng hoàn toàn về toán học.")
        if ss.get("test_last_event"):
            st.code(json.dumps(ss["test_last_event"], ensure_ascii=False, indent=2),
                    language="json")
            st.caption("Dùng biểu tượng sao chép để gửi báo cáo mà không cần ảnh.")
        else:
            st.info("Chưa có lượt trao đổi để lập báo cáo.")
        st.markdown(f"[Nhật ký GitHub]({VIEW_URL})")
    with st.expander("📊 Nhật ký chỉ số KHKT T1–T3 (không chứa lời chat)", expanded=False):
        if ss.get("research_error"):
            st.warning("Một lượt chỉ số không hợp lệ. Không sử dụng bản CSV này làm minh chứng.")
        student_research_download(ss)
    with st.expander("💾 Lưu phiên học để tiếp tục sau (trên máy của em)", expanded=True):
        st.caption("Nếu đã bật tự lưu, trình duyệt lưu bản gần nhất sau mỗi lượt. Tệp JSON vẫn là phương án dự phòng thủ công khi đổi máy hoặc dữ liệu trình duyệt bị xóa.")
        st.warning("Tệp chứa nguyên văn đề và hội thoại. Không chia sẻ công khai, không đưa vào CSV nghiên cứu ẩn danh và không sử dụng tên thật.")
        try:
            portable = save_session(ss)
        except ResumeError as exc:
            st.warning(str(exc))
        else:
            st.download_button(
                "⬇️ Lưu lượt học để tiếp tục (JSON)",
                portable,
                file_name=f"tiep_tuc_toan9_{ss['student_code']}_{ss['id'][:8]}.json",
                mime="application/json",
                key=f"v591_save_session_{ss['id']}",
            )
    with st.expander("💾 Nhật ký hội thoại đầy đủ (chứa nội dung gốc)", expanded=False):
        st.warning("Bản JSON có nguyên văn đề và lời hội thoại; KHÔNG nộp vào bộ dữ liệu nghiên cứu ẩn danh.")
        st.download_button("📥 Tải nhật ký hỏi gia sư (JSON)",
            json.dumps(export,ensure_ascii=False,indent=2).encode("utf-8"),
            f"nhat_ky_{ss['student_code']}_{ss['id'][:8]}.json", mime="application/json")
        # Legacy server-side SQLite contains raw text; disabled by default.
        if sync_state:
            st.caption("Đợt V7.6 chỉ đồng bộ chỉ số đã giới hạn, không lưu lời chat vào SQLite.")
        elif str(secret_value("ALLOW_LEGACY_RAW_PILOT_STORAGE") or "").strip().lower() == "true":
            if ss.get("research_enabled"):
                st.info("Phiên nghiên cứu chỉ xuất CSV chỉ số; không lưu lời chat vào SQLite.")
            with st.container(border=True):
                st.markdown("**Lưu lên nhật ký thử nghiệm của Góc giáo viên (tùy chọn)**")
                st.caption("Lưu vào SQLite trên máy chủ thử nghiệm và CÓ THỂ MẤT khi ứng dụng khởi động lại. Chưa dùng cho hồ sơ chính thức hoặc dữ liệu cá nhân học sinh.")
                consent = st.checkbox("Tôi chỉ dùng mã giả và nội dung thử nghiệm, đồng ý lưu lượt học lên máy chủ thử", key=f"topic_store_ok_{ss['id']}")
                if st.button("Lưu nhật ký thử nghiệm", disabled=not consent or ss.get("research_enabled", False), key=f"topic_store_{ss['id']}") and not ss.get("research_enabled"):
                    saved = {
                        "session_id":ss["id"], "student_code":ss["student_code"],
                        "task_id":ss.get("selected_lesson") or "b17", "started_at":ss["started_at"],
                        "s0":ss.get("s0", ""), "s0_type":"A",
                        "hints":[{"text":m["text"],"source":m.get("source", "")}
                                 for m in ss["messages"] if m["role"]=="assistant" and m.get("source") != "Khởi động S0"],
                        "attempts":[{"text":m["text"],"phase":ss["phase"]}
                                    for m in ss["messages"] if m["role"]=="student"],
                        "s2":ss.get("s2",""), "s3":ss.get("s3_answer",""),
                        "highest_hint":ss["highest_hint"], "status":ss["phase"],
                        "support_mode":"Gia sư chủ đề Đường tròn", "ai_enabled":ss["use_ai"],
                    }
                    try:
                        upsert_session(saved)
                        st.success("Đã lưu nhật ký thử nghiệm. Giáo viên có thể xem trong Góc giáo viên; nhớ xuất CSV để sao lưu.")
                    except Exception:
                        st.error("Máy chủ chưa lưu được. Em vẫn có thể tải nhật ký JSON về máy.")
        else:
            st.caption("Lưu nguyên văn trên máy chủ thử đã tắt mặc định để bảo vệ học sinh. Chỉ bật khi dùng dữ liệu giả được cho phép.")

def guide():
    page_header("Hướng dẫn sử dụng", "Cách học chủ động, sử dụng công cụ an toàn và giới hạn của trợ lý.", "guide")
    with st.container(key="v74_guide_group_0"):
        st.subheader("Hỏi gia sư cho toàn bộ chủ đề Đường tròn")
        st.write("Chọn **Gia sư Đường tròn**, nhập/chụp đề hoặc chọn một bài trong kho 40 bài. Trên máy tính, đề bài và góc hỗ trợ ở bên trái, hội thoại ở bên phải; trên điện thoại, dùng các liên kết để chuyển nhanh giữa hai khu vực. Em hãy tự viết bước đầu, xin gợi ý khi cần, rồi kiểm chứng và làm bài mới độc lập. Có học liệu Bài 13 đến Bài 17.")
    with st.container(key="v74_guide_group_1"):
        st.subheader("Công cụ học Toán")
        st.write("- **Hình học động:** ở Góc hỗ trợ, mở mô hình và kéo thanh trượt; dự đoán trước khi nhấn xem nhận xét. Mô hình minh họa, không tự phân tích riêng hình trong đề.\n"
                 "- **Ảnh bài làm:** chọn 'Bài làm của em' trước khi đính kèm ảnh trong ô chat; AI chỉ chép bước viết tay, em bắt buộc đối chiếu, sửa rồi gửi cho gia sư gợi mở.\n"
                 "- **Bàn phím Toán:** chọn ký hiệu, nhập bước làm và nhấn gửi vào hội thoại.\n"
                 "- **Giọng nói:** thu âm tiếng Việt, cho phép gửi đến Gemini để chép lời, kiểm tra rồi nhấn gửi bản chữ; không dùng khi chưa có đồng ý phù hợp.")
    with st.container(key="v74_guide_group_2"):
        st.subheader("Dành cho học sinh")
        st.write("1. Vào Gia sư Đường tròn, chọn đề hoặc chụp ảnh. 2. Nói điều em đã thử; gia sư hỗ trợ theo T1–T3. 3. Khi chưa hiểu, chọn Hỏi dễ hơn / Gợi bằng hình dung / Nhắc kiến thức nền. 4. Đối chiếu nhận định tạm của gia sư và tự sửa lập luận. 5. Có thể chọn Tự kiểm chứng hoặc Bài vận dụng độc lập khi cần, rồi tải nhật ký về máy.")
    with st.container(key="v74_guide_group_3"):
        st.subheader("Dành cho giáo viên")
        st.write("Cấu hình ADMIN_PASSWORD trong Streamlit Secrets, mở Góc giáo viên để xem nhật ký và nhập dữ liệu đánh giá thực tế. Có thể xuất CSV và bốn biểu đồ khi có cặp điểm trước/sau.")
    with st.container(key="v74_guide_group_4"):
        st.subheader("Khác biệt giữa chatbot theo kịch bản và chatbot AI")
        st.write("**Dự phòng:** Trợ lý dùng học liệu giáo viên và các quy tắc theo mạch kiến thức. Chế độ này chưa thể hiểu linh hoạt như Gemini; nhãn nguồn hiện rõ dưới mỗi phản hồi.")
        st.write("**Gia sư AI:** Khi có GEMINI_API_KEY và ENABLE_GEMINI_FOR_STUDENTS=true, bật tùy chọn Gemini trong lượt học. Hệ thống gửi đề, lời em nhập và hội thoại gần nhất đến Gemini để trợ lý tiếp nối dựa trên tiến trình của em. Chỉ thử bằng nội dung giả định khi chưa có phê duyệt bảo vệ dữ liệu học sinh.")
    with st.container(key="v74_guide_group_5"):
        st.subheader("Lưu ý đạo đức và kỹ thuật")
        st.write("- Không nhập họ tên, địa chỉ, số điện thoại, thông tin sức khỏe hoặc dữ liệu riêng tư.\n"
                 "- Bản thử nghiệm dùng SQLite trên máy chủ. Khi triển khai trên Streamlit Community Cloud, dữ liệu có thể mất do hệ thống khởi động lại; cần sao lưu CSV và nâng cấp lưu trữ có kiểm soát trước khi triển khai chính thức.\n"
                 "- Mã HSxx không phải phương thức xác thực. Chỉ dùng cho thử nghiệm được nhà trường đồng ý; muốn áp dụng quy mô lớp cần xác thực và quy tắc truy cập dữ liệu.\n"
                 "- AI không được dùng để chấm điểm chính thức. Điểm trước/sau chỉ lấy từ bài kiểm tra độc lập có giám sát và rubric do giáo viên đánh giá.\n"
                 "- Ở bài vận dụng độc lập, gia sư tạm khóa gợi ý; để bảo đảm học sinh không dùng AI ngoài ứng dụng cần có giám sát lớp học.")


init_state()
with st.sidebar:
    selected = sidebar_navigation()
    st.divider()
    s = st.session_state.session
    if s:
        st.write("**Mã HS:**", s["student_code"])
        st.caption("Giai đoạn hiện tại: " + s["status"])
    active = st.session_state.get("circle_chat")
    if active and active.get("use_ai") and ai_is_enabled():
        label = "Gemini được bật · xem nguồn dưới từng phản hồi"
    elif ai_is_enabled():
        label = "Gemini sẵn sàng · chưa bật cho lượt học"
    else:
        label = "Học liệu dự phòng · chưa dùng Gemini"
    with st.expander("Thông tin hệ thống", expanded=False):
        st.caption("Chế độ: " + label)
        # Chẩn đoán cấu hình mà không hiển thị hoặc ghi log API key.
        if not ai_is_enabled():
            if not secret_value("GEMINI_API_KEY"):
                st.caption("Chưa có GEMINI_API_KEY trong Secrets của ứng dụng này.")
            elif secret_value("ENABLE_GEMINI_FOR_STUDENTS").lower() not in ("true", "yes", "1"):
                st.caption("Cần đặt ENABLE_GEMINI_FOR_STUDENTS = true trong Secrets.")
        st.caption("Gợi mở T1–T3 · Nhật ký KHKT ẩn danh")
        st.caption("Mã bản triển khai: " + deployed_revision())
        if selected == "Trang chủ":
            st.caption("Gia sư gợi mở, không giải thay. Em hãy kiểm chứng gợi ý của AI và hỏi giáo viên khi cần.")
    st.caption("Em sử dụng mã học sinh, không nhập họ tên thật.")
    st.caption("Phiên bản 7.6.2")

    if selected == "Gia sư Đường tròn":
        # The sidebar must reflect the CURRENT exercise, not the last stage
        # cached globally from an earlier exercise or chat session.
        pedagogy_status = (
            ((active.get("learner_model") or {}).get("pedagogy_state") or {})
            if isinstance(active, dict) else {}
        )
        stage_now = pedagogy_status.get(
            "stage", "exploring" if isinstance(active, dict) else "chưa bắt đầu"
        )
        st.sidebar.info("Trạng thái T1–T3: " + stage_now)
        if isinstance(active, dict) and active.get("lesson_completed"):
            st.sidebar.success("✅ Bài học đã hoàn thành")
        elif isinstance(active, dict) and active.get("session_closed"):
            st.sidebar.caption("Hướng dẫn đã dừng · chưa xác nhận hoàn thành")

route_keys = {"Trang chủ": "home", "Gia sư Đường tròn": "tutor", "Học liệu": "library", "Nhật ký cá nhân": "journal", "Góc giáo viên": "teacher", "Hướng dẫn": "guide"}
with st.container(key="v74_" + route_keys.get(selected, "guide")):
    if selected == "Trang chủ": home()
    elif selected == "Gia sư Đường tròn": circle_topic_tutor()
    elif selected == "Học liệu": library_page()
    elif selected == "Nhật ký cá nhân": personal_log()
    elif selected == "Góc giáo viên": teacher_dashboard()
    else: guide()

if selected != "Trang chủ":
    st.markdown('<div class="foot">TRỢ LÝ GỢI MỞ TOÁN 9 • HỌC SINH TỰ TƯ DUY, GIÁO VIÊN GIỮ VAI TRÒ CHỦ ĐẠO<br/>Bản thử nghiệm sư phạm · Nội dung cần được giáo viên kiểm duyệt trước khi sử dụng chính thức.</div>', unsafe_allow_html=True)

