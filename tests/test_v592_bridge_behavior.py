"""End-to-end bridge-contract tests using an isolated Streamlit component stub."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import browser_autosave_v592 as bridge
from session_resume_v591 import save_session, ResumeError


def session():
    return {
        "id": "test-bridge-session",
        "student_code": "HS01",
        "problem": "Cho hai đường tròn bán kính 5 cm và 3 cm, cách nhau 7 cm.",
        "selected_lesson": "b17", "related_lessons": ["b17"],
        "messages": [{"role": "assistant", "text": "Em bắt đầu từ đâu?"}],
        "phase": "S0", "turns": 0,
        "lesson_completed": False, "session_closed": False,
        "learner_model": {"pedagogy_state": {"stage": "exploring"}},
    }


class BridgeContractTests(unittest.TestCase):
    def invoke(self, raw, active=None, **kwargs):
        def fake_component(**_):
            return SimpleNamespace(
                recovery=raw, error=None, cleared_id=None, replaced_id=None
            )
        with patch.object(bridge, "_get_autosave_component", return_value=fake_component):
            return bridge.mount_browser_autosave(active, **kwargs)

    def test_restored_valid_backup_returns_four_values(self):
        output = self.invoke(save_session(session()).decode("utf-8"))
        self.assertEqual(len(output), 4)
        self.assertEqual(output[0]["id"], "test-bridge-session")
        self.assertIsNone(output[1])

    def test_corrupt_backup_returns_error_and_four_values(self):
        output = self.invoke('{"invalid":true}')
        self.assertEqual(len(output), 4)
        self.assertIsNone(output[0])
        self.assertIn("hỏng", output[1])

    def test_empty_backup_returns_four_values(self):
        output = self.invoke(None)
        self.assertEqual(len(output), 4)
        self.assertIsNone(output[0])

    def test_oversized_live_session_reports_save_failure(self):
        active = session()
        active["messages"] = [
            {"role": "student", "text": "a" * 4000} for _ in range(100)
        ]
        output = self.invoke(None, active=active, enabled=True)
        self.assertEqual(len(output), 4)
        self.assertIn("Không tự lưu", output[1])


if __name__ == "__main__":
    unittest.main()
