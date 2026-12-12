"""V5.9.1 portable session backup / restore regression checks."""
import json
import unittest

from session_resume_v591 import save_session, load_session, ResumeError


def sample():
    return {
        "id": "session-test-01", "student_code": "HS01",
        "problem": "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), OO'=7 cm.",
        "selected_lesson": "b17", "related_lessons": ["b17"],
        "phase": "S1", "turns": 2, "lesson_completed": False,
        "session_closed": False, "learner_model": {
            "pedagogy_state": {"stage": "writing"},
            "other_safe_metric": 1,
        },
        "messages": [
            {"role": "assistant", "text": "Em đã thử cách nào?"},
            {"role": "student", "text": "R+r=8 và R-r=2"},
            {"role": "assistant", "text": "Em so sánh với OO' thế nào?"},
        ],
        "support_log": [{"turn": 1, "source": "Gemini"}],
        "geometry_observations": [{"prediction": "cat nhau"}],
        "started_at": "2026-12-08T09:00:00+00:00",
        "use_ai": True, "research_enabled": True, "test_sync": True,
        "GEMINI_API_KEY": "SHOULD_NEVER_EXPORT",
        "research_events": [{"private": "SHOULD_NEVER_EXPORT"}],
    }


class PortableSessionTests(unittest.TestCase):
    def test_roundtrip_preserves_pedagogy_and_messages(self):
        original = sample()
        imported = load_session(save_session(original))
        for key in ("id", "student_code", "problem", "messages", "turns",
                    "selected_lesson", "support_log", "geometry_observations"):
            self.assertEqual(imported[key], original[key])
        self.assertEqual(
            imported["learner_model"]["pedagogy_state"]["stage"], "writing"
        )
        self.assertFalse(imported["use_ai"])
        self.assertFalse(imported["research_enabled"])
        self.assertFalse(imported["test_sync"])

    def test_t2_t3_resume_stages_across_two_lessons(self):
        from pedagogical_controller import analyze_pedagogical_state
        cases = (
            ("b16", "concluded", "Em kết luận tiếp tuyến, xin kiểm tra căn cứ."),
            ("b17", "writing", "Em đã tính tổng hiệu; xin hướng dẫn trình bày."),
        )
        for lesson, stage, student_step in cases:
            with self.subTest(lesson=lesson, stage=stage):
                data = sample()
                data["selected_lesson"] = lesson
                data["related_lessons"] = [lesson]
                data["learner_model"]["pedagogy_state"]["stage"] = stage
                data["messages"].append({"role": "student", "text": student_step})
                restored = load_session(save_session(data))
                self.assertEqual(
                    restored["learner_model"]["pedagogy_state"]["stage"], stage
                )
                updated = analyze_pedagogical_state(
                    "Em muốn tiếp tục bước trước.", restored["messages"],
                    restored["learner_model"]["pedagogy_state"],
                )
                self.assertEqual(updated["stage"], stage)
                self.assertEqual(restored["messages"][-1]["text"], student_step)

    def test_resume_does_not_resurrect_expired_permissions(self):
        data = sample()
        data["use_ai"] = True
        data["research_enabled"] = True
        data["test_sync"] = True
        restored = load_session(save_session(data))
        self.assertFalse(restored["use_ai"])
        self.assertFalse(restored["research_enabled"])
        self.assertFalse(restored["test_sync"])

    def test_no_secrets_or_research_exported(self):
        raw = save_session(sample())
        self.assertNotIn(b"SHOULD_NEVER_EXPORT", raw)
        self.assertNotIn(b"GEMINI_API_KEY", raw)
        self.assertNotIn(b"research_events", raw)

    def test_completed_session_remains_closed(self):
        active = sample()
        active["lesson_completed"] = True
        active["session_closed"] = True
        result = load_session(save_session(active))
        self.assertTrue(result["lesson_completed"])
        self.assertTrue(result["session_closed"])

    def test_tampered_shape_rejected(self):
        blob = json.loads(save_session(sample()))
        for bad in [
            {"format": "other", "version": 1, "session": blob["session"]},
            dict(blob, version=999),
        ]:
            with self.assertRaises(ResumeError):
                load_session(json.dumps(bad).encode())
        blob["session"]["messages"][0]["role"] = "system"
        with self.assertRaises(ResumeError):
            load_session(json.dumps(blob).encode())

    def test_invalid_and_oversize_rejected(self):
        for data in (b"not-json", b"[]" , b" " * 250_001):
            with self.assertRaises(ResumeError):
                load_session(data)

    def test_missing_math_evidence_cannot_be_invented(self):
        data = sample()
        data["messages"] = [{"role": "student", "text": "Em nghĩ hai đường tròn cắt nhau."}]
        result = load_session(save_session(data))
        self.assertEqual(len(result["messages"]), 1)
        self.assertFalse(result["lesson_completed"])


if __name__ == "__main__":
    unittest.main()
