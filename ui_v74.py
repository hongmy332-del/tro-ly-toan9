"""V7.4 presentation layer for the approved Sample 1.

Only rendering helpers: no session mutation, scoring, geometry, calls to AI,
research exports or permission decisions. T1–T3 are displayed, never selected.
"""
from html import escape
import streamlit as st

STAGE_DISPLAY = (
    ("exploring", "T1", "Tìm hướng giải"),
    ("concluded", "T2", "Kiểm chứng lập luận"),
    ("writing", "T3", "Tự trình bày"),
)

CSS = """
<style>
:root{--v74-ink:#10294b;--v74-muted:#48627d;--v74-border:#ccdae9;--v74-blue:#1558c0;--v74-surface:#fff;--v74-bg:#f5f8fc;--v74-radius:14px}
/* Match the home page, using native Streamlit controls and calendar-independent layouts. */
:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide){color:var(--v74-ink)}
:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) h1,:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) h2,:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) h3,:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) h4{font-family:"Be Vietnam Pro",system-ui,sans-serif;letter-spacing:-.025em;color:var(--v74-ink);overflow-wrap:break-word}
:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) p,:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) label,:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) li{overflow-wrap:break-word}
:is(.st-key-v74_tutor,.st-key-v74_journal,.st-key-v74_teacher,.st-key-v74_library,.st-key-v74_guide) [data-testid="stCaptionContainer"]{color:var(--v74-muted)!important;line-height:1.55}
.v74-page-header{border:1px solid #bed5ed;border-radius:16px;background:linear-gradient(115deg,#fff,#f1f7ff 64%,#e1f5f6);padding:1.05rem 1.35rem;display:flex;align-items:center;justify-content:space-between;gap:1rem;margin:0}
.v74-page-header.v74-navy{background:radial-gradient(ellipse at 100% 12%,#07518b 0%,transparent 66%),linear-gradient(120deg,#124d83,#09274e 75%);border-color:#123c78;box-shadow:0 6px 17px #123c7814}
.v74-page-header h1{font-size:clamp(1.35rem,2.6vw,2rem)!important;line-height:1.25;font-weight:800;margin:0 0 .34rem;padding:0!important;color:var(--v74-ink)!important}
.v74-page-header p{color:#38536e;font-size:.91rem;line-height:1.55;margin:0!important}
.v74-page-header.v74-navy h1{color:#fff!important}.v74-page-header.v74-navy p{color:#e1f2ff!important}
.v74-header-mark{width:54px;height:54px;flex:0 0 54px;display:grid;place-items:center;border-radius:14px;background:#deecff;color:#123c78}
.v74-page-header.v74-navy .v74-header-mark{background:#ffffff14;color:#d3efff;border:1px solid #9cd9f557}
.v74-header-mark svg{width:28px;height:28px;fill:none;stroke:currentColor;stroke-width:1.65;stroke-linecap:round;stroke-linejoin:round}
.v74-panel-title{display:flex;align-items:center;gap:.53rem;margin:.15rem 0;padding:0 0 .55rem;border-bottom:1px solid #e0e9f2;color:var(--v74-ink);font-size:1.06rem;font-weight:750;line-height:1.4}
.v74-panel-title[id]{scroll-margin-top:72px}
.v74-panel-title span{display:block;min-width:5px;height:1.1em;border-radius:4px;background:#2563eb}
.v74-pane-teal span{background:#0d9488}.v74-pane-purple span{background:#5359ce}
.v74-stage-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:.65rem;margin:0}
.v74-stage{background:#fff;border:1px solid #d6e2ee;border-radius:12px;padding:.73rem .8rem;min-width:0;display:flex;align-items:center;gap:.55rem;line-height:1.45;color:#415b77;font-size:.84rem;font-weight:600}
.v74-stage strong{display:inline-flex;justify-content:center;align-items:center;background:#eaf1fa;color:#526780;border-radius:6px;min-width:30px;padding:.23rem .35rem;font-size:.75rem;flex-shrink:0}
.v74-stage[aria-current="step"]{border-color:#79a5f2;background:#edf4ff;color:#123c78;box-shadow:inset 0 0 0 1px #a0bdf0}
.v74-stage[aria-current="step"] strong{background:#1558d6;color:#fff}
.v74-stage.v74-T2[aria-current="step"]{background:#e6f8f5;border-color:#4eafa4;color:#055e5b;box-shadow:inset 0 0 0 1px #91d3ca}.v74-stage.v74-T2[aria-current="step"] strong{background:#087f7e}
.v74-stage.v74-T3[aria-current="step"]{background:#eff0ff;border-color:#9298e6;color:#373c98;box-shadow:inset 0 0 0 1px #b4b9ee}.v74-stage.v74-T3[aria-current="step"] strong{background:#4857ce}
.v74-jump{display:flex;gap:.65rem;flex-wrap:wrap;margin:.15rem 0 .25rem;font-size:.84rem}.v74-jump a{color:#1558c0!important;text-decoration:underline;text-underline-offset:3px;font-weight:650}
.v74-route-note{color:var(--v74-muted);font-size:.82rem;line-height:1.5;margin:0}
/* Scoped to inner routes. Do not restyle the approved home cards. */
.st-key-v74_tutor [data-testid="stExpander"],.st-key-v74_journal [data-testid="stExpander"],.st-key-v74_teacher [data-testid="stExpander"],.st-key-v74_library [data-testid="stExpander"]{background:white;border:1px solid var(--v74-border);border-radius:12px;overflow:hidden}
.st-key-v74_tutor [data-testid="stExpander"] summary,.st-key-v74_journal [data-testid="stExpander"] summary,.st-key-v74_teacher [data-testid="stExpander"] summary,.st-key-v74_library [data-testid="stExpander"] summary{padding:.65rem .85rem;font-weight:600;min-height:44px}
.st-key-v74_tutor [data-testid="stExpander"] summary:hover,.st-key-v74_teacher [data-testid="stExpander"] summary:hover,.st-key-v74_library [data-testid="stExpander"] summary:hover{background:#edf4fd}
.st-key-v74_support_panel,.st-key-v74_chat_panel,.st-key-v74_journal_card,[class*="st-key-v74_guide_group_"],.st-key-v74_library_card,.st-key-v74_teacher_card,.st-key-v74_cohort_card{padding:1rem;border:1px solid var(--v74-border);background:white;border-radius:var(--v74-radius);min-width:0;box-shadow:0 3px 9px #123c7808}
.st-key-v74_geometry_panel{padding:.8rem;background:#f8fbff;border:1px solid #d7e5f5;border-radius:12px;min-width:0}
.st-key-v74_problem_panel{padding:.8rem .95rem;border:1px solid #d5e3f3;border-left:4px solid #2563eb;background:#f4f8ff;border-radius:10px;line-height:1.7}
.st-key-v74_problem_panel p{margin:0!important}
.st-key-v74_chat_history{border-color:#deebf5!important;background:#fbfdff!important;border-radius:12px!important}
.st-key-v74_chat_panel [data-testid="stChatMessage"]{background:#edf4ff;border:1px solid #d9e6f8;border-radius:12px;padding:.75rem;margin:0 0 .45rem;line-height:1.6}
.st-key-v74_chat_panel [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]){background:#f4f9f8;border-color:#d3e9e4}
.st-key-v74_chat_panel [data-testid="stChatInput"]{background:#fff;border-radius:12px}
.st-key-v74_tutor [data-testid="stAlert"],.st-key-v74_teacher [data-testid="stAlert"],.st-key-v74_journal [data-testid="stAlert"]{border-radius:12px;overflow-wrap:anywhere}
.st-key-v74_tutor [data-testid="stFileUploaderDropzone"],.st-key-v74_teacher [data-testid="stFileUploaderDropzone"]{border:1px dashed #a6bfdc!important;border-radius:10px;background:#f4f8fd}
.st-key-v74_journal [data-testid="stMetric"],.st-key-v74_teacher [data-testid="stMetric"],.st-key-v74_library [data-testid="stMetric"]{padding:.8rem .9rem;border:1px solid #d8e5f3;background:#fff;border-radius:12px;min-width:0}
.st-key-v74_journal [data-testid="stMetricValue"],.st-key-v74_teacher [data-testid="stMetricValue"],.st-key-v74_library [data-testid="stMetricValue"]{font-weight:750;color:#123c78;font-size:clamp(1.15rem,2vw,1.65rem);white-space:normal;overflow-wrap:anywhere}
.st-key-v74_teacher [data-testid="stMetricLabel"] p,.st-key-v74_journal [data-testid="stMetricLabel"] p,.st-key-v74_library [data-testid="stMetricLabel"] p{font-size:.84rem;white-space:normal;color:#48627d}
.st-key-v74_teacher [data-testid="stForm"]{background:#fff;border:1px solid var(--v74-border);border-radius:14px;padding:1rem}
.st-key-v74_teacher [role="tablist"]{padding:.28rem;background:#eaf1fb;border:1px solid #d7e3f1;border-radius:12px;gap:.3rem;overflow-x:auto;max-width:100%}
.st-key-v74_teacher [role="tab"]{padding:.55rem .7rem;min-height:44px;color:#294b71;border-radius:9px;font-weight:650;white-space:nowrap}
.st-key-v74_teacher [role="tab"][aria-selected="true"]{background:white;color:#1558c0;font-weight:750}
.st-key-v74_teacher [data-testid="stDataFrame"]{border-radius:10px;max-width:100%}
.st-key-v74_library_card{margin:0;padding:.9rem 1rem}.st-key-v74_library_card [data-testid="stMetric"]{background:#f3f8ff}
[class*="st-key-v74_guide_group_"]{margin:0}[class*="st-key-v74_guide_group_"] h3{font-size:1.08rem!important;padding-top:0!important}
/* Consistent keyboard focus and comfortable action sizes; no change to disabled states. */
.st-key-v74_tutor button:focus-visible,.st-key-v74_journal button:focus-visible,.st-key-v74_teacher button:focus-visible,.st-key-v74_library button:focus-visible,.st-key-v74_guide a:focus-visible,.v74-jump a:focus-visible{outline:3px solid #4d90f0!important;outline-offset:2px}
.st-key-v74_tutor [data-testid="stButton"] button,.st-key-v74_teacher [data-testid="stButton"] button,.st-key-v74_journal [data-testid="stDownloadButton"] button,.st-key-v74_library [data-testid="stButton"] button{min-height:44px;white-space:normal;line-height:1.4}
.st-key-v74_tutor [data-testid="stButton"] button[kind="primary"],.st-key-v74_teacher [data-testid="stButton"] button[kind="primary"],.st-key-v74_teacher [data-testid="stFormSubmitButton"] button[kind="primary"],.st-key-v74_library [data-testid="stButton"] button[kind="primary"]{background:#1658c4!important;box-shadow:0 3px 9px #1558c426}
.st-key-v74_tutor iframe{max-width:100%}
@media(max-width:1120px){.st-key-v74_support_panel,.st-key-v74_chat_panel{padding:.72rem}.v74-page-header{padding:1rem}}
@media(max-width:850px){.v74-stage{padding:.55rem .4rem;gap:.35rem;font-size:.77rem}.v74-stage strong{min-width:26px}}
@media(max-width:760px){
.v74-page-header{padding:.9rem;gap:.6rem}.v74-page-header h1{font-size:1.35rem!important}.v74-page-header p{font-size:.83rem}.v74-header-mark{width:40px;height:40px;flex-basis:40px}.v74-header-mark svg{width:24px;height:24px}
.v74-stage-grid{gap:.38rem}.v74-stage{display:flex;flex-direction:column;text-align:center;align-items:center;justify-content:center;min-height:78px}.v74-stage strong{padding:.2rem .4rem}.v74-panel-title{font-size:1rem}
.st-key-v74_support_panel,.st-key-v74_chat_panel,.st-key-v74_journal_card,[class*="st-key-v74_guide_group_"],.st-key-v74_library_card,.st-key-v74_teacher_card,.st-key-v74_cohort_card{padding:.65rem;border-radius:12px}
.st-key-v74_chat_history{max-height: min(440px, 52vh)!important}
.st-key-v74_geometry_panel{padding:.55rem}.st-key-v74_problem_panel{padding:.7rem}
.st-key-v74_tutor [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-v74_support_panel){flex-wrap:wrap!important}
.st-key-v74_tutor [data-testid="stHorizontalBlock"]:has(> [data-testid="stColumn"] .st-key-v74_support_panel)>[data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;min-width:0!important}
/* Table/chart horizontal scroll stays inside the native widget. */
.st-key-v74_teacher [role="tablist"]{max-width:100%;overflow-x:auto}.st-key-v74_teacher [data-testid="stMetricValue"]{font-size:1.3rem}
}
@media(prefers-reduced-motion:reduce){.stApp button{transition:none!important}}
</style>
"""

ICONS = {
    "tutor": '<circle cx="12" cy="11" r="8"/><path d="M12 11v8M3 19h18M12 16h3v3"/>',
    "library": '<path d="M3 5h7a2 2 0 0 1 2 2v13a3 3 0 0 0-3-3H3zM21 5h-7a2 2 0 0 0-2 2v13a3 3 0 0 1 3-3h6z"/>',
    "journal": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M9 8h6M9 12h6M9 16h4"/>',
    "teacher": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="M6 16c0-3 6-3 6 0M15 9h3M15 13h3"/>',
    "guide": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.9 2c-1.4 1-1.4 2-1.4 2M12 16h.01"/>',
}


def apply_inner_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def page_header(title, subtitle, icon, *, navy=False):
    modifier = " v74-navy" if navy else ""
    st.markdown(f'<div class="v74-page-header{modifier}"><div><h1>{escape(title)}</h1>'
                f'<p>{escape(subtitle)}</p></div><span aria-hidden="true" class="v74-header-mark">'
                f'<svg viewBox="0 0 24 24">{ICONS[icon]}</svg></span></div>', unsafe_allow_html=True)


def panel_title(title, *, anchor=None, tone="blue"):
    attr = f' id="{escape(anchor, quote=True)}"' if anchor else ""
    style = {"blue":"", "teal":" v74-pane-teal", "purple":" v74-pane-purple"}[tone]
    # st.html preserves the explicitly assigned fragment IDs; Markdown
    # headings are automatically assigned different, generated IDs.
    st.html(f'<h3{attr} class="v74-panel-title{style}"><span aria-hidden="true"></span>{escape(title)}</h3>')


def stage_strip(stage, *, independent=False, closed=False):
    """Do not suggest a stage is active when tutoring is paused or closed."""
    cards = []
    for key, code, name in STAGE_DISPLAY:
        active = ' aria-current="step"' if stage == key and not independent and not closed else ""
        cards.append(f'<div class="v74-stage v74-{code}"{active}><strong>{code}</strong><span>{escape(name)}</span></div>')
    st.markdown('<div class="v74-stage-grid" aria-label="Ba cơ chế hỗ trợ">' + "".join(cards) + '</div>', unsafe_allow_html=True)


def tutor_jump_links():
    st.html('<nav class="v74-jump" aria-label="Đi đến khu vực học tập"><a href="#v74-problem">Đề và hình vẽ</a><a href="#v74-chat">Hội thoại</a><a href="#v74-support">Góc hỗ trợ</a></nav>')
