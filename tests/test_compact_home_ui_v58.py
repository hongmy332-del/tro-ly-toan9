"""V5.8: test trang chủ gọn hơn, nút học rõ và thẻ T1–T3 đọc được trên điện thoại.

Kiểm thử mã nguồn CSS và bố cục, chưa thay thế kiểm thử trực tiếp trình duyệt.
"""
from pathlib import Path
import unittest

APP = (Path(__file__).resolve().parents[1] / "streamlit_app.py").read_text(encoding="utf-8")
HOME = APP.split("def home():", 1)[1].split("def start_or_continue():", 1)[0]


class CompactHomeV58Tests(unittest.TestCase):
    def test_primary_cta_is_before_curriculum_intro(self):
        self.assertLess(HOME.index("key='goto_circle_tutor'"), HOME.index("topic-intro"))
        self.assertIn("st.session_state.screen = 'Gia sư Đường tròn'", HOME)
        self.assertIn("📚 Khám phá 5 bài học", HOME)

    def test_t1_t3_and_responsive_stacking(self):
        for stage in ("T1", "T2", "T3"):
            self.assertIn(f'("{stage}",', HOME)
        self.assertIn(".phase-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr))", APP)
        self.assertIn("@media(max-width:740px)", APP)
        self.assertIn(".phase-grid{grid-template-columns:1fr;gap:8px}", APP)
        self.assertIn(".phase-card .desc{font-size:.88rem", APP)

    def test_core_student_functions_unchanged(self):
        self.assertIn("def circle_topic_tutor():", APP)
        self.assertIn("def personal_log():", APP)
        self.assertIn("def teacher_dashboard():", APP)
        self.assertIn("from geometry_diagram_v57 import match_diagram, render_diagram", APP)
        self.assertIn("from circle_tutor import ask_tutor, next_self_practice", APP)
        self.assertIn('st.caption("Gia sư Chương V · Toán 9 KNTT")', APP)


if __name__ == "__main__":
    unittest.main()
