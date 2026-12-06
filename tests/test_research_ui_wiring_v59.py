"""Static wiring safety checks for the research UI.

No Streamlit import, no external services. Existing CI smoke loads the UI.
"""
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "streamlit_app.py").read_text(encoding="utf-8")
UI = (ROOT / "research_ui_v59.py").read_text(encoding="utf-8")


class ResearchUIWiring(unittest.TestCase):
    def test_study_logging_requires_explicit_opt_in(self):
        self.assertIn("research_opt_in = student_research_opt_in(code)", APP)
        self.assertIn('"research_enabled": bool(research_opt_in)', APP)
        self.assertIn('if ss.get("research_enabled"):', APP)
        self.assertIn('"research_events": [], "research_error": False', APP)
        self.assertIn('value=False, disabled=not valid', UI)

    def test_consent_expires_on_exercise_reset(self):
        self.assertIn(
            'st.session_state.pop("v59_local_metadata_optin", None)', APP
        )

    def test_metadata_is_logged_from_bounded_fields_only(self):
        self.assertIn("event = make_event(", APP)
        self.assertIn('stage=ped.get("stage", "unknown")', APP)
        self.assertNotIn("make_event(problem=", APP)
        self.assertNotIn("make_event(messages=", APP)

    def test_student_full_chat_export_cannot_be_mistaken_for_csv(self):
        self.assertIn('KHÔNG nộp vào bộ dữ liệu nghiên cứu ẩn danh', APP)
        self.assertIn('student_research_download(ss)', APP)
        self.assertIn('student_research_download(active)', APP)

    def test_legacy_raw_sqlite_storage_disabled_by_default(self):
        self.assertIn("ALLOW_LEGACY_RAW_PILOT_STORAGE", APP)
        self.assertIn(
            'if str(secret_value("ALLOW_LEGACY_RAW_PILOT_STORAGE") or "").strip().lower() == "true":',
            APP,
        )
        self.assertIn("st.caption(\"Lưu nguyên văn trên máy chủ thử đã tắt", APP)

    def test_teacher_tools_always_behind_existing_password(self):
        self.assertIn('if not access_teacher():\n        return', APP)
        self.assertIn('with tabs[5]:\n        teacher_research_panel()', APP)
        self.assertIn('📈 KHKT: minh chứng ẩn danh', APP)

    def test_teacher_scores_are_manual_no_ai_scoring(self):
        self.assertIn("st.form_submit_button", UI)
        self.assertIn("new_rubric_row", UI)
        self.assertNotIn("gemini_connection_test", UI)
        self.assertNotIn("ask_tutor(", UI)
        self.assertIn("paired_rubric_summary", UI)
        self.assertIn("Chênh lệch quan sát được không chứng minh", UI)


if __name__ == "__main__":
    unittest.main()
