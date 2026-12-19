"""V7.3 navigation and state regression; all input is synthetic, AI disabled."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest
from circle_curriculum import LESSONS, EXERCISES
from ui_v73 import NAV_ITEMS, PHASES

ROOT = Path(__file__).resolve().parents[1]

class UIAppV73(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=45)
        self.app.secrets["ADMIN_PASSWORD"] = "synthetic-ci-password-V73"
        self.app.run()
        self.assertHealthy()

    def assertHealthy(self):
        self.assertEqual(len(self.app.exception), 0, str(self.app.exception))

    def click(self, key, page):
        self.app.button(key=key).click().run()
        self.assertHealthy()
        self.assertEqual(self.app.session_state.screen, page)

    def test_home_brand_and_3_stages_real_buttons(self):
        self.assertEqual(self.app.session_state.screen, "Trang chủ")
        markdown = "\n".join(m.value for m in self.app.markdown)
        self.assertIn("Hiểu toán bằng chính tư duy của em", markdown)
        self.assertIn(f"<strong>{len(LESSONS)}</strong> bài học", markdown)
        self.assertIn(f"<strong>{len(EXERCISES)}</strong> bài luyện tập", markdown)
        for tag, title, *_ in PHASES:
            self.assertEqual(self.app.button(key=f"v73_open_{tag}").label, title)
            self.click(f"v73_open_{tag}", "Gia sư Đường tròn")
            self.assertIsNone(self.app.session_state.circle_chat)
            self.click("v73_nav_home", "Trang chủ")

    def test_library_routes_and_all_lesson_titles(self):
        for button in ("v73_home_library", "v73_topic_library", "v73_nav_library"):
            self.click(button, "Học liệu")
            for lesson in LESSONS.values():
                self.assertTrue(any(lesson["title"] in e.label for e in self.app.expander))
            self.click("v73_library_tutor", "Gia sư Đường tròn")
            self.click("v73_nav_home", "Trang chủ")

    def test_all_sidebar_destinations_and_teacher_gate(self):
        for page, slug, _ in NAV_ITEMS:
            self.click(f"v73_nav_{slug}", page)
            if slug == "teacher":
                self.assertFalse(self.app.session_state.teacher_authorized)
                self.assertTrue(any(t.label=="Mật khẩu giáo viên" for t in self.app.text_input))

    def test_active_synthetic_tutor_preserved_between_pages(self):
        self.click("goto_circle_tutor", "Gia sư Đường tròn")
        self.app.text_area(key="topic_problem").set_value("Cho đường tròn (O; 5 cm). Điểm M cách tâm O là 3 cm. Hỏi điểm M nằm ở đâu so với đường tròn?")
        next(b for b in self.app.button if "Bắt đầu trao đổi" in b.label).click().run()
        self.assertHealthy()
        original = self.app.session_state.circle_chat
        self.assertFalse(original["use_ai"])
        self.assertFalse(original["research_enabled"])
        self.assertFalse(original["test_sync"])
        snapshot = {k: original[k] for k in ("id","problem","phase","turns","lesson_completed","session_closed","research_enabled","use_ai","test_sync")}
        for key, page in [("v73_nav_library","Học liệu"),("v73_nav_journal","Nhật ký cá nhân"),("v73_nav_home","Trang chủ"),("v73_open_T3","Gia sư Đường tròn")]:
            self.click(key, page)
            self.assertEqual({k:self.app.session_state.circle_chat[k] for k in snapshot}, snapshot)

if __name__ == "__main__":
    unittest.main()
