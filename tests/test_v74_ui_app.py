"""V7.4 UI regressions. Synthetic data only; no AI, no telemetry, no real DB."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from streamlit.testing.v1 import AppTest
from ui_v74 import stage_strip
from circle_curriculum import LESSONS, EXERCISES

ROOT = Path(__file__).resolve().parents[1]
PASSWORD = "synthetic-v74-app-test"
PROBLEM = "Cho đường tròn (O; 5 cm). Điểm M cách tâm O là 3 cm. Hỏi điểm M nằm ở đâu so với đường tròn?"


class V74UI(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        env = patch.dict("os.environ", {"DATABASE_PATH": str(Path(directory.name)/"fake.db"),
                                       "ADMIN_PASSWORD": PASSWORD, "ENABLE_GEMINI_FOR_STUDENTS": "false",
                                       "ALLOW_LEGACY_RAW_PILOT_STORAGE":"false", "GITHUB_TEST_REPORT_TOKEN":""})
        env.start(); self.addCleanup(env.stop)
        self.app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=45).run()
        self.healthy()

    def healthy(self):
        self.assertEqual(len(self.app.exception), 0, str(self.app.exception))

    def click(self, key, expected):
        self.app.button(key=key).click().run(); self.healthy()
        self.assertEqual(self.app.session_state.screen, expected)

    def start(self):
        self.click("goto_circle_tutor", "Gia sư Đường tròn")
        self.app.text_area(key="topic_problem").set_value(PROBLEM)
        next(b for b in self.app.button if "Bắt đầu trao đổi" in b.label).click().run()
        self.healthy()
        return self.app.session_state.circle_chat

    def test_journal_empty_and_resume_preserve_session(self):
        self.click("v73_nav_journal", "Nhật ký cá nhân")
        self.assertNotIn("circle_chat", self.app.session_state)
        self.click("v74_journal_start", "Gia sư Đường tròn")
        self.click("v73_nav_home", "Trang chủ")
        ss = self.start()
        snapshot = {k: ss[k] for k in ("id", "problem", "phase", "turns", "messages", "research_enabled", "use_ai", "test_sync")}
        self.assertFalse(ss["research_enabled"] or ss["use_ai"] or ss["test_sync"])
        self.click("v73_nav_journal", "Nhật ký cá nhân")
        self.assertEqual({m.label: m.value for m in self.app.metric}, {"Lượt trao đổi":"0", "Hướng dẫn":"Đang học", "Hoàn thành bài":"Chưa"})
        self.click("v74_journal_resume", "Gia sư Đường tròn")
        self.assertEqual({k: self.app.session_state.circle_chat[k] for k in snapshot}, snapshot)

    def test_library_counts_and_no_answer_exposure(self):
        self.click("v73_nav_library", "Học liệu")
        self.assertEqual({m.label: m.value for m in self.app.metric}, {"Bài học":str(len(LESSONS)), "Bài luyện tập":str(len(EXERCISES))})
        self.assertEqual(len(self.app.expander), len(LESSONS)+1)  # plus system info
        text = " ".join(m.value for m in self.app.markdown)
        self.assertNotIn("Đáp án giáo viên:", text)
        self.click("v73_library_tutor", "Gia sư Đường tròn")
        self.assertIsNone(self.app.session_state.circle_chat)

    def test_teacher_login_wrong_correct_and_logout(self):
        self.click("v73_nav_teacher", "Góc giáo viên")
        self.assertFalse(self.app.session_state.teacher_authorized)
        self.assertEqual(len(self.app.tabs), 0)
        self.app.text_input[0].set_value("wrong-synthetic")
        next(b for b in self.app.button if b.label == "Đăng nhập").click().run(); self.healthy()
        self.assertFalse(self.app.session_state.teacher_authorized)
        self.assertTrue(any("Mật khẩu không đúng" in e.value for e in self.app.error))
        self.app.text_input[0].set_value(PASSWORD)
        next(b for b in self.app.button if b.label == "Đăng nhập").click().run(); self.healthy()
        self.assertTrue(self.app.session_state.teacher_authorized)
        self.assertEqual(len(self.app.tabs), 6)
        next(b for b in self.app.button if b.label == "Đăng xuất khu vực giáo viên").click().run(); self.healthy()
        self.assertFalse(self.app.session_state.teacher_authorized)
        self.assertEqual(len(self.app.tabs), 0)

    def test_tutor_status_presentation_does_not_change_state(self):
        self.start()
        self.assertTrue(any('class="v74-stage v74-T1" aria-current="step"' in m.value for m in self.app.markdown))
        for stage, phase_label in [("concluded", "T2"), ("writing", "T3")]:
            ss = self.app.session_state.circle_chat
            ss["learner_model"] = {"pedagogy_state": {"stage": stage}}
            self.app.run(); self.healthy()
            self.assertTrue(any(f'class="v74-stage v74-{phase_label}" aria-current="step"' in m.value for m in self.app.markdown))
            self.assertEqual(self.app.session_state.circle_chat["learner_model"]["pedagogy_state"]["stage"], stage)
        ss = self.app.session_state.circle_chat
        ss["session_closed"] = True
        self.app.run(); self.healthy()
        self.assertFalse(any('aria-current="step"' in m.value for m in self.app.markdown if m.value.startswith('<div class="v74-stage-grid"')))
        self.assertTrue(self.app.session_state.circle_chat["session_closed"])

    def test_strip_independent_and_unknown_never_highlight(self):
        with patch("ui_v74.st.markdown") as md:
            for stage, kwargs in [("exploring", {"independent":True}), ("writing", {"closed":True}), ("unknown", {})]:
                stage_strip(stage, **kwargs)
                self.assertNotIn('aria-current="step"', md.call_args.args[0])
                self.assertEqual(md.call_args.args[0].count('class="v74-stage v74-'), 3)


if __name__ == "__main__":
    unittest.main()
