"""Actual Streamlit student journey, not mocked session state. No personal data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
PROBLEM="Cho đường tròn (K; 7 cm). Lấy điểm M sao cho KM = 4 cm. Xác định vị trí của điểm M đối với đường tròn (K)."
STEPS=("Em chưa biết bắt đầu.","Em kết luận điểm M nằm ngoài đường tròn (K).",
       "Em kết luận điểm M nằm trong đường tròn (K).","Em muốn trình bày lời giải.")

class StudentJourneyV75(unittest.TestCase):
    def run_app(self):
        td=TemporaryDirectory();self.addCleanup(td.cleanup)
        env=patch.dict("os.environ",{"DATABASE_PATH":str(Path(td.name)/"syn.db"),"ADMIN_PASSWORD":"synthetic-v75-test",
                    "ENABLE_GEMINI_FOR_STUDENTS":"false","ALLOW_LEGACY_RAW_PILOT_STORAGE":"false","GITHUB_TEST_REPORT_TOKEN":""})
        env.start();self.addCleanup(env.stop)
        self.app=AppTest.from_file(str(ROOT/"streamlit_app.py"),default_timeout=45).run()
        self.healthy()
    def healthy(self):
        self.assertEqual(len(self.app.exception),0,str(self.app.exception))
    def journey(self):
        self.app.button(key="goto_circle_tutor").click().run();self.healthy()
        self.app.text_area(key="topic_problem").set_value(PROBLEM)
        next(b for b in self.app.button if "Bắt đầu trao đổi" in b.label).click().run();self.healthy()
        sid=self.app.session_state.circle_chat["id"]
        for step,stage,verified in zip(STEPS,("exploring","concluded","concluded","writing"),(False,False,True,False)):
            self.app.chat_input[0].set_value(step).run();self.healthy()
            ss=self.app.session_state.circle_chat
            self.assertEqual(ss["learner_model"]["pedagogy_state"]["stage"],stage)
            self.assertEqual(ss["learner_model"]["v62_result_verified"],verified)
            self.assertEqual(ss["messages"][-2]["text"],step)
            self.assertEqual(ss["messages"][-1]["text"].count("?"),1)
            self.assertFalse(ss["session_closed"] or ss["lesson_completed"] or ss["use_ai"] or ss["test_sync"] or ss["research_enabled"])
        self.assertFalse(any("V5.3 DEBUG" in w.value for w in self.app.warning))
        self.app.button(key="goto_s2_"+sid).click().run();self.healthy()
        self.assertEqual(self.app.session_state.circle_chat["phase"],"S2")
        self.app.button(key="v73_nav_journal").click().run();self.healthy()
        self.app.button(key="v74_journal_resume").click().run();self.healthy()
        self.assertEqual(self.app.session_state.circle_chat["id"],sid)
        self.assertEqual(self.app.session_state.circle_chat["turns"],4)
        self.app.button(key="goto_s3_"+sid).click().run();self.healthy()
        self.assertEqual(self.app.session_state.circle_chat["phase"],"S3")
        self.assertFalse(self.app.chat_input)
        self.assertNotEqual(self.app.session_state.circle_chat["s3_problem"],PROBLEM)
        self.app.text_area(key="tutor_s3_"+sid).set_value("quá ngắn")
        self.app.button(key="submit_s3_"+sid).click().run();self.healthy()
        self.assertEqual(self.app.session_state.circle_chat["phase"],"S3")
        self.app.text_area(key="tutor_s3_"+sid).set_value("Đây là lời giải giả lập do học sinh tự nhập để kiểm tra quy trình.")
        self.app.button(key="submit_s3_"+sid).click().run();self.healthy()
        ss=self.app.session_state.circle_chat
        self.assertEqual(ss["phase"],"Done")
        self.assertEqual(ss["turns"],4)
        self.assertFalse(ss["lesson_completed"] or ss["session_closed"])
        self.assertFalse(self.app.chat_input)
        self.assertTrue(any("không tự chấm điểm" in x.value for x in self.app.success))
    def test_student_end_to_end(self):
        self.run_app()
        with patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("No real model")) as model:
            self.journey();model.assert_not_called()

if __name__=="__main__":unittest.main()
