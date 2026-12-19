"""UI regression: student pages focus on T1–T3, legacy data stays intact.

Source-level assertions supplement Streamlit smoke testing; not a browser E2E.
"""
from pathlib import Path
import unittest
import ast


APP = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")
UI = (Path(__file__).resolve().parents[1] / "ui_v73.py").read_text(encoding="utf-8")


CONSTANTS = {
    n.targets[0].id: ast.literal_eval(n.value)
    for n in ast.parse(UI).body
    if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
    and n.targets[0].id in {"NAV_ITEMS", "PHASES"}
}
NAV_ITEMS, PHASES = CONSTANTS["NAV_ITEMS"], CONSTANTS["PHASES"]


class StudentUiT1T3Tests(unittest.TestCase):
    def test_home_shows_three_adaptive_stages_only(self):
        home = APP.split("def home():", 1)[1].split("def start_or_continue():", 1)[0]
        self.assertIn("render_home(LESSONS, EXERCISES)", home)
        self.assertEqual([(tag, title) for tag, title, *_ in PHASES], [
            ("T1", "Tìm hướng giải"), ("T2", "Kiểm chứng lập luận"), ("T3", "Tự trình bày")
        ])
        self.assertNotIn("CHẾ ĐỘ CŨ · LUYỆN", home)
        self.assertIn("Bắt đầu học ngay", UI)

    def test_legacy_nav_is_hidden_but_tutor_and_teacher_preserved(self):
        self.assertEqual([title for title, *_ in NAV_ITEMS],
            ["Trang chủ", "Gia sư Đường tròn", "Học liệu", "Nhật ký cá nhân", "Góc giáo viên", "Hướng dẫn"])
        self.assertNotIn('elif selected == "Luyện bài mẫu S0–S3"', APP)
        self.assertIn('if st.session_state.screen not in SECTIONS:', UI)
        self.assertIn('elif selected == "Gia sư Đường tròn": circle_topic_tutor()', APP)
        self.assertIn('elif selected == "Góc giáo viên": teacher_dashboard()', APP)
        self.assertIn('def show_assessment_form():', APP)
        self.assertIn('def show_results():', APP)

    def test_live_chat_stages_show_t1_t3_not_s0_s3_strip(self):
        tutor = APP.split("def circle_topic_tutor():", 1)[1].split("def guide():", 1)[0]
        self.assertIn('stage_label = {', tutor)
        for name in ("T1 – Tìm hướng giải", "T2 – Kiểm chứng kết luận", "T3 – Hỗ trợ trình bày"):
            self.assertIn(name, tutor)
        self.assertNotIn('class="v5-phase', tutor)
        self.assertIn("📄 Đề bài đang học", tutor)
        self.assertIn("Hình vẽ hỗ trợ", tutor)
        self.assertIn("Tự kiểm chứng", tutor)
        self.assertIn("Bài vận dụng độc lập", tutor)

    def test_sidebar_stage_uses_current_exercise_not_stale_global(self):
        self.assertIn('stage_now = pedagogy_status.get(', APP)
        self.assertIn('st.sidebar.info("Trạng thái T1–T3: " + stage_now)', APP)
        self.assertNotIn(
            '+ st.session_state.get("t1t3_stage", "chưa có")', APP
        )

    def test_personal_journal_supports_current_topic_session(self):
        journal = APP.split("def personal_log():", 1)[1].split("def access_teacher():", 1)[0]
        self.assertIn('st.session_state.get("circle_chat")', journal)
        self.assertIn('json.dumps(report, ensure_ascii=False, indent=2)', journal)
        self.assertIn('if not st.session_state.session:', journal)


if __name__ == "__main__":
    unittest.main()
