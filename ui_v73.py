"""V7.3 visual layer – approved light sidebar and navy geometry home.

No tutoring or research state is changed by navigation. The decorative
mathematical figures are local, exact vector constructions, not problem solutions.
"""
from __future__ import annotations

from base64 import b64encode
from html import escape
from pathlib import Path
import streamlit as st

NAV_ITEMS = (
    ("Trang chủ", "home", "home"),
    ("Gia sư Đường tròn", "tutor", "circle"),
    ("Học liệu", "library", "auto_stories"),
    ("Nhật ký cá nhân", "journal", "calendar_today"),
    ("Góc giáo viên", "teacher", "co_present"),
    ("Hướng dẫn", "guide", "help_outline"),
)
SECTIONS = tuple(item[0] for item in NAV_ITEMS)
PHASES = (
    ("T1", "Tìm hướng giải", "Em chưa biết bắt đầu từ đâu.", "lightbulb"),
    ("T2", "Kiểm chứng lập luận", "Em muốn kiểm tra cách giải của mình.", "task_alt"),
    ("T3", "Tự trình bày", "Em muốn tự hoàn thiện lời giải.", "edit_note"),
)

# Coordinates are fixed, not interpreted from a student's problem.
# Hero circle O=(126,92), R=70; tangent d at A=(126,162).
# Topic circle O=(91,70), R=55; all triangle vertices on the circle.
LOGO = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 104 88">
<circle cx="45" cy="40" r="32" fill="#eff6ff" stroke="#123c78" stroke-width="2.5"/>
<path d="M45 40 L45 72 M8 72 H91" fill="none" stroke="#2563eb" stroke-width="2.5" stroke-linecap="round"/>
<path d="M45 64 H53 V72" fill="none" stroke="#123c78" stroke-width="1.8"/>
<circle cx="45" cy="40" r="2.6" fill="#123c78"/><circle cx="45" cy="72" r="2.6" fill="#2563eb"/>
<text x="31" y="42" font-family="Georgia,serif" font-style="italic" font-size="12" fill="#123c78">O</text>
</svg>"""
HERO_ART = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 275 202">
<defs><pattern id="g" width="17" height="17" patternUnits="userSpaceOnUse"><path d="M17 0H0V17" fill="none" stroke="#69b8ed" stroke-opacity=".19" stroke-width=".7"/></pattern></defs>
<rect x="0" y="0" width="275" height="202" rx="12" fill="url(#g)"/>
<circle cx="126" cy="92" r="70" fill="#4abfff" fill-opacity=".04" stroke="#afe5ff" stroke-width="2.2"/>
<path d="M126 92V162 M26 162H246" stroke="#afe5ff" stroke-width="2.3" fill="none" stroke-linecap="round"/>
<path d="M126 148H140V162" stroke="#afe5ff" stroke-width="1.8" fill="none"/>
<circle cx="126" cy="92" r="2.9" fill="#eaf8ff"/><circle cx="126" cy="162" r="3" fill="#eaf8ff"/>
<g font-family="Georgia,serif" font-style="italic" fill="#edfaff" font-size="17"><text x="111" y="88">O</text><text x="119" y="183">A</text><text x="237" y="157">d</text></g>
</svg>"""
TOPIC_ART = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 185 142">
<circle cx="91" cy="70" r="55" fill="#eaf7fc" stroke="#123c78" stroke-width="1.7"/>
<path d="M124 26 L47 103 L124 114 Z" stroke="#2563eb" stroke-width="1.7" fill="none"/>
<g fill="#2563eb"><circle cx="124" cy="26" r="3"/><circle cx="47" cy="103" r="3"/><circle cx="124" cy="114" r="3"/></g>
<circle cx="91" cy="70" r="2.6" fill="#123c78"/>
<g font-family="Georgia,serif" font-style="italic" fill="#123c78" font-size="13"><text x="132" y="25">A</text><text x="33" y="115">B</text><text x="132" y="126">C</text><text x="96" y="82">O</text></g>
</svg>"""

def art(svg: str, css_class: str) -> str:
    uri = b64encode(svg.encode("utf-8")).decode("ascii")
    return f'<img class="{css_class}" src="data:image/svg+xml;base64,{uri}" alt="" aria-hidden="true">'

CSS = """
<style>
:root{--v73-navy:#123c78;--v73-ink:#10294b;--v73-blue:#2563eb;--v73-teal:#0d9488;--v73-muted:#49627d;--v73-border:#dbe5f0}
.stApp{background:#f5f8fc;color:var(--v73-ink)}
.v73-brand,.v73-topline,.v73-headline,.v73-lead,.v73-tag,.v73-topic-title,.v73-stats,.v73-phase-desc,.v73-small-note,.st-key-v73_nav button p,.st-key-v73_hero button p,.st-key-v73_phases button p,.st-key-v73_topic button p{font-family:"Be Vietnam Pro",system-ui,sans-serif!important}
[data-testid="stAppViewContainer"] .block-container{max-width:1440px;padding:1.15rem 2rem 1.4rem}
[data-testid="stSidebar"]{background:#fbfcfe;border-right:1px solid #d9e3ef;min-width:248px!important;max-width:272px!important}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:0}
[data-testid="stSidebar"] .stVerticalBlock{gap:.5rem}
.v73-brand{color:#10294b;padding:.1rem .4rem .5rem;text-align:left;font-weight:800;letter-spacing:-.025em;font-size:1.22rem;line-height:1.4}
.v73-logo{display:block;width:104px;height:88px;margin:0 0 .2rem}
.st-key-v73_nav [data-testid="stButton"] button{display:flex;width:100%;justify-content:flex-start;text-align:left;gap:.65rem;min-height:2.75rem;margin:0;border:1px solid transparent!important;border-radius:9px!important;background:transparent!important;color:#172c46!important;box-shadow:none!important;font-weight:550;padding:.55rem .7rem}
.st-key-v73_nav [data-testid="stButton"] button p{font-size:1rem;line-height:1.32}
.st-key-v73_nav [data-testid="stButton"] button:hover{background:#eaf2fc!important;transform:none!important}
.st-key-v73_nav [data-testid="stButton"] button[kind="primary"]{background:#dfecff!important;border-left:4px solid #2563eb!important;color:#123c78!important;font-weight:750}
.st-key-v73_nav [data-testid="stButton"] button[kind="primary"] p{font-weight:750}
/* Align native button content without depending on generated Emotion class names. */
.st-key-v73_nav button>div,.st-key-v73_nav button>div>span,
.st-key-v73_phases button>div,.st-key-v73_phases button>div>span,
.st-key-v73_topic button>div,.st-key-v73_topic button>div>span{justify-content:flex-start!important;width:100%}
.st-key-v73_nav [data-testid="stIconMaterial"]{font-size:1.12rem!important}
.st-key-v73_nav button [data-testid="stMarkdownContainer"] p{font-weight:600}
.st-key-v73_nav button[kind="primary"] [data-testid="stMarkdownContainer"] p{font-weight:750}
.st-key-v73_nav hr{margin:.45rem 0}
.v73-topline{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:.15rem 0 .38rem}
.v73-topline h1{font-size:1.5rem;font-weight:800;margin:0;color:var(--v73-ink);line-height:1.2}
.v73-course{background:#e4eefc;color:#123c78;padding:.42rem .7rem;border-radius:9px;font-size:.78rem;font-weight:650;white-space:nowrap}
.st-key-v73_hero{background:radial-gradient(ellipse at 100% 10%,#07518b 0%,transparent 56%),linear-gradient(120deg,#124d83 0%,#073064 43%,#09274e 100%);border-radius:18px;padding:1.25rem 1.8rem;box-shadow:0 8px 20px #143c7814}
.st-key-v73_hero [data-testid="stHorizontalBlock"]{align-items:center;gap:1rem}
.st-key-v73_hero .v73-headline{font-size:clamp(1.75rem,3.3vw,2.85rem);text-wrap:pretty;font-weight:800;line-height:1.16;color:#fff;letter-spacing:-.035em;margin:0 0 .65rem;max-width:610px}
.st-key-v73_hero .v73-lead{color:#e2f2ff;font-size:1.08rem;line-height:1.6;margin:0 0 .2rem}
.v73-hero-art{display:block;width:100%;max-width:275px!important;height:auto;margin:auto!important}
.st-key-v73_hero [data-testid="stButton"] button{min-height:3rem;box-shadow:none!important;padding:.5rem .65rem!important;border-radius:10px!important;font-size:.94rem;font-weight:700!important;white-space:normal}
.st-key-v73_hero [data-testid="stButton"] button[kind="primary"]{background:#fff!important;color:#164ba5!important;border:1px solid white!important}
.st-key-v73_hero [data-testid="stButton"] button:not([kind="primary"]){border:1px solid #bed9fa!important;background:#ffffff0a!important;color:#fff!important}
 .st-key-v73_hero button [data-testid="stMarkdownContainer"] p{font-size:1rem!important;font-weight:750!important;white-space:normal}
.st-key-v73_hero [data-testid="stIconMaterial"]{font-size:1.18rem!important}
.st-key-v73_hero [data-testid="stButton"] button:hover{transform:none;filter:brightness(.96)}
.st-key-v73_phases [data-testid="stHorizontalBlock"]{gap:.8rem;align-items:stretch}
.st-key-v73_phases [data-testid="stColumn"]{min-width:0}
.st-key-v73_phase_T1,.st-key-v73_phase_T2,.st-key-v73_phase_T3{padding:.85rem .95rem .95rem;border-radius:14px;border:1px solid #b6cef5;min-height:146px;background:#edf4ff}
.st-key-v73_phase_T2{background:#e8f8f6;border-color:#b3e6df}
.st-key-v73_phase_T3{background:#eef0ff;border-color:#c4cef7}
.v73-tag{display:inline-flex;align-items:center;justify-content:center;min-width:36px;padding:.2rem .5rem;font-size:.76rem;font-weight:800;line-height:1.3;background:#1558d6;color:#fff;border-radius:7px}
.st-key-v73_phase_T2 .v73-tag{background:#087f7e}
.st-key-v73_phase_T3 .v73-tag{background:#4857ce}
.st-key-v73_phases [data-testid="stButton"] button{background:transparent!important;color:#10294b!important;border:0!important;text-align:left;justify-content:flex-start;padding:.18rem 0!important;min-height:2rem;box-shadow:none!important;font-weight:750;white-space:normal}
.st-key-v73_phases [data-testid="stButton"] button p{font-size:1.07rem;font-weight:750;line-height:1.25}
 .st-key-v73_phases [data-testid="stIconMaterial"]{font-size:1.4rem!important;color:#2563eb}
.st-key-v73_phase_T2 [data-testid="stIconMaterial"]{color:#087f7e}
.st-key-v73_phase_T3 [data-testid="stIconMaterial"]{color:#4857ce}
.st-key-v73_phases [data-testid="stButton"] button:hover{color:#174ba5!important;box-shadow:none!important;transform:none!important;text-decoration:underline}
.v73-phase-desc{font-size:.94rem;color:#344c67;line-height:1.45;margin:0}
.st-key-v73_topic{background:linear-gradient(115deg,#fff 5%,#f3faff 65%,#dff5f7);border:1px solid #cbdff0;padding:1.05rem 1.35rem;border-radius:15px}
.st-key-v73_topic [data-testid="stHorizontalBlock"]{align-items:center;gap:.65rem}
.v73-topic-title{font-size:1.4rem;font-weight:800;color:#10294b;letter-spacing:-.025em;margin:0 0 .75rem}
.v73-stats{display:flex;flex-wrap:wrap;gap:.35rem .7rem;align-items:center;color:#213c59;font-size:.98rem;line-height:1.55}
.v73-stats strong{color:#123c78;font-weight:800}
.v73-stats span+span{border-left:1px solid #c7d9ea;padding-left:.7rem}
.v73-topic-art{display:block;width:100%;max-width:150px!important;height:auto;margin:auto!important}
.st-key-v73_topic [data-testid="stButton"] button{justify-content:flex-start;color:#1b55b8!important;border:0!important;background:transparent!important;box-shadow:none!important;font-weight:750;padding:0!important;min-height:2rem}
.st-key-v73_topic button [data-testid="stMarkdownContainer"] p{font-size:1rem!important;font-weight:750!important}
.st-key-v73_topic [data-testid="stButton"] button:hover{text-decoration:underline;transform:none!important}
.v73-small-note{font-size:.79rem;color:#49627d;line-height:1.5}
.st-key-v73_lessons [data-testid="stExpander"]{border:1px solid #dbe5f0;background:white;border-radius:11px}
[data-testid="stSidebar"] button:focus-visible,.st-key-v73_hero button:focus-visible,.st-key-v73_phases button:focus-visible,.st-key-v73_topic button:focus-visible{outline:3px solid #60a5fa!important;outline-offset:2px}
.foot{margin-top:1.1rem;color:#49627d;font-size:.76rem}
.st-key-v73_phases [class*="st-key-v73_phase_"]{height:auto!important;gap:.5rem;padding-bottom:1rem}
.st-key-v73_phases .v73-phase-desc{margin:0!important;padding-bottom:.85rem;line-height:1.45!important}
.st-key-v73_topic .v73-topic-title{font-size:clamp(1.4rem,2.8vw,2.45rem);line-height:1.2;padding:0}
@media(min-width:761px){
  .stApp:has(.st-key-v74_home) [data-testid="stSidebar"]{min-width:232px!important;max-width:clamp(244px,21vw,260px)!important}
  .stMainBlockContainer:has(.st-key-v74_home){padding:.35rem 1.6rem 1rem!important}
  .stApp:has(.st-key-v74_home) [data-testid="stSidebarUserContent"]{padding-inline:0}
  .st-key-v73_hero .v73-headline{padding:0;max-width:10.8em}
  .stApp:has(.st-key-v74_home) .st-key-v73_nav [data-testid="stButton"] button{padding-inline:.42rem;gap:.4rem}
  .st-key-v73_hero .v73-lead{margin-bottom:.65rem}
  .st-key-v73_phases [data-testid="stColumn"] > div{height:100%}
  .st-key-v73_phases [class*="st-key-v73_phase_"]{height:100%!important}
}
@media(max-width:1030px){[data-testid="stAppViewContainer"] .block-container{padding:1rem 1.15rem 1.5rem}.st-key-v73_hero{padding:1.3rem}.st-key-v73_phase_T1,.st-key-v73_phase_T2,.st-key-v73_phase_T3{padding:.75rem}.st-key-v73_hero [data-testid="stHorizontalBlock"]{gap:.65rem}}
@media(max-width:760px){[data-testid="stAppViewContainer"] .block-container{padding:.8rem .8rem 1rem}.v73-topline h1{font-size:1.25rem}.v73-course{font-size:.72rem}.st-key-v73_hero{padding:1.1rem}.st-key-v73_hero [data-testid="stHorizontalBlock"],.st-key-v73_phases [data-testid="stHorizontalBlock"],.st-key-v73_topic [data-testid="stHorizontalBlock"]{flex-wrap:wrap!important}.st-key-v73_hero [data-testid="stColumn"],.st-key-v73_phases [data-testid="stColumn"],.st-key-v73_topic [data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;min-width:0!important}.v73-hero-art{max-width:185px!important}.v73-topic-art{max-width:112px!important}.v73-stats span+span{border-left:0;padding-left:0}.st-key-v73_phase_T1,.st-key-v73_phase_T2,.st-key-v73_phase_T3{min-height:0}.st-key-v73_topic{padding:1rem}.v73-topic-title{font-size:1.25rem}}
@media(max-width:760px){.v73-hero-art{margin-bottom:.85rem!important}.st-key-v73_hero .v73-headline{padding:0;margin-bottom:.45rem}}
@media(prefers-reduced-motion:reduce){.st-key-v73_hero button,.st-key-v73_nav button{transition:none!important}}
</style>
"""

def apply_visual_theme():
    font_css = Path(__file__).with_name("v73_fonts.css").read_text(encoding="utf-8")
    st.markdown("<style>" + font_css + "</style>" + CSS, unsafe_allow_html=True)


def navigate(screen: str):
    """Presentation-only navigation; preserve the active tutor, draft and consent."""
    if screen not in SECTIONS:
        raise ValueError("Unknown page")
    st.session_state.screen = screen


def sidebar_navigation() -> str:
    if st.session_state.screen not in SECTIONS:
        navigate("Trang chủ")
    selected = st.session_state.screen
    st.markdown(f'<div class="v73-brand">{art(LOGO, "v73-logo")}TRỢ LÝ GỢI MỞ<br>TOÁN 9</div>', unsafe_allow_html=True)
    with st.container(key="v73_nav"):
        for title, slug, icon in NAV_ITEMS:
            if slug == "teacher":
                st.divider()
            st.button(title, key=f"v73_nav_{slug}", icon=f":material/{icon}:", width="stretch",
                      type="primary" if selected == title else "secondary",
                      on_click=navigate, args=(title,))
    return selected


def render_home(lessons, exercises):
    st.markdown('<div class="v73-topline"><h1>Trang chủ</h1><span class="v73-course">Toán 9 · KNTT</span></div>', unsafe_allow_html=True)
    with st.container(key="v73_hero"):
        left, right = st.columns([1.9, 1], vertical_alignment="center")
        with left:
            st.markdown('<h2 class="v73-headline">Hiểu toán bằng chính tư duy của em</h2><p class="v73-lead">Tìm hướng giải, kiểm chứng lập luận và tự trình bày.</p>', unsafe_allow_html=True)
            start, library = st.columns(2, gap="small")
            with start:
                st.button("Bắt đầu học ngay", icon=":material/arrow_forward:", type="primary", width="stretch",
                          key="goto_circle_tutor", on_click=navigate, args=("Gia sư Đường tròn",))
            with library:
                st.button("Khám phá học liệu", icon=":material/menu_book:", width="stretch",
                          key="v73_home_library", on_click=navigate, args=("Học liệu",))
        with right:
            st.markdown(art(HERO_ART, "v73-hero-art"), unsafe_allow_html=True)

    with st.container(key="v73_phases"):
        for column, (tag, title, desc, icon) in zip(st.columns(3), PHASES):
            with column:
                with st.container(key=f"v73_phase_{tag}"):
                    st.markdown(f'<span class="v73-tag">{tag}</span>', unsafe_allow_html=True)
                    # Cards open the same adaptive tutor; its controller, not the
                    # card, determines the actual learning stage from the attempt.
                    st.button(title, key=f"v73_open_{tag}", icon=f":material/{icon}:",
                              width="stretch", on_click=navigate, args=("Gia sư Đường tròn",))
                    st.markdown(f'<p class="v73-phase-desc">{escape(desc)}</p>', unsafe_allow_html=True)

    with st.container(key="v73_topic"):
        info, picture = st.columns([3, 1], vertical_alignment="center")
        with info:
            st.markdown(f'<h2 class="v73-topic-title">Chương V – Đường tròn</h2><div class="v73-stats"><span><strong>{len(lessons)}</strong> bài học</span><span><strong>{len(exercises)}</strong> bài luyện tập</span><span><strong>{len(PHASES)}</strong> cách hỗ trợ học tập</span></div>', unsafe_allow_html=True)
            st.button("Xem học liệu", icon=":material/arrow_forward:", key="v73_topic_library",
                      on_click=navigate, args=("Học liệu",))
        with picture:
            st.markdown(art(TOPIC_ART, "v73-topic-art"), unsafe_allow_html=True)


def render_library(lessons, exercises_for_lesson):
    from ui_v74 import page_header, panel_title
    page_header("Học liệu Chương V – Đường tròn", "Toán 9 · Kết nối tri thức. Chọn bài để xem kiến thức trọng tâm và bài luyện.", "library")
    with st.container(key="v74_library_card"):
        a, b = st.columns(2)
        a.metric("Bài học", len(lessons))
        b.metric("Bài luyện tập", sum(len(exercises_for_lesson(lid)) for lid in lessons))
        st.button("Vào gia sư để luyện tập", key="v73_library_tutor", icon=":material/arrow_forward:",
                  type="primary", on_click=navigate, args=("Gia sư Đường tròn",))
        st.caption("Nếu đang có lượt học, gia sư tiếp tục lượt hiện tại. Không tự xóa bài hoặc dữ liệu đã nhập.")
    panel_title("Danh sách bài học")
    with st.container(key="v73_lessons"):
        for lid, lesson in lessons.items():
            exercises = exercises_for_lesson(lid)
            with st.expander(f"{lesson['title']} · {len(exercises)} bài luyện"):
                st.write(lesson["summary"])
                for title, content in lesson["concepts"]:
                    st.markdown(f"**{title}**")
                    st.write(content)
                st.markdown("**Bài luyện trong ngân hàng**")
                for exercise in exercises:
                    st.write(f"{exercise['id']} · {exercise['title']}")

