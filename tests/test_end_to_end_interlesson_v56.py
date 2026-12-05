"""End-to-end scripted Chatbox trial on an UNSEEN B14+B16 proof task.

The deterministic first prompt is intentionally not counted as proof
verification or real Gemini behavior. Real Streamlit/Gemini still needs a
consented teacher trial after deploy.
"""
import json
import unittest
from unittest.mock import patch

from circle_tutor import ask_tutor
from circle_curriculum import guess_lesson, safe_teacher_context, EXERCISES
from interlesson_router_v56 import detect_linked_lessons, initial_linked_scaffold
from telemetry_v55 import event_from_turn
from pedagogy_audit_v55 import audit_turn

PROBLEM = (
    "Cho đường tròn (O), dây PQ không đi qua tâm. I là trung điểm của dây PQ. "
    "Tiếp tuyến tại P cắt đường thẳng OI ở M. "
    "Chứng minh MQ cũng là tiếp tuyến của đường tròn (O)."
)
STEP = (
    "Em chưa biết phải bắt đầu từ đâu để chứng minh MQ là tiếp tuyến. "
    "Thầy cô hãy hướng dẫn từng bước mà không giải thay."
)


class EndToEndInterlessonTrial(unittest.TestCase):
    def test_unseen_problem_not_from_fixed_40(self):
        self.assertFalse(any(PROBLEM == e["problem"] for e in EXERCISES))
        r = detect_linked_lessons(PROBLEM)
        self.assertEqual(set(r["lessons"]), {"b14", "b16"})
        self.assertEqual(r["status"], "multi_lesson_candidate")
        self.assertIn(r["primary_lesson"],r["lessons"])

    def test_socratic_first_step_and_technical_metadata(self):
        r = detect_linked_lessons(PROBLEM)
        teacher_context=safe_teacher_context(PROBLEM,r["primary_lesson"])
        self.assertEqual(set(teacher_context["linked_lessons"]), {"b14","b16"})
        self.assertEqual({x["lesson"] for x in teacher_context["matched_knowledge"]},
                         {"b14","b16"})
        self.assertTrue(all(x["sgk_sample_checked"]
                            for x in teacher_context["matched_knowledge"]))
        self.assertFalse(teacher_context["sgk_exact_2026_wording_verified"])

        messages=[
            {"role":"assistant","text":"Em đã thử cách nào?"},
            {"role":"student","text":STEP},
        ]
        with patch("circle_tutor.ai_is_enabled", side_effect=AssertionError(
            "First-step guard must not invoke Gemini for a missing proof"
        )):
            reply,source,meta=ask_tutor(
                PROBLEM,STEP,r["primary_lesson"],messages,1,
                True,phase="S1"
            )
        self.assertEqual(set(meta["linked_lessons"]),{"b14","b16"})
        self.assertEqual(meta["fallback_reason"],"v56_interlesson_start")
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["ai_used"])
        self.assertEqual(reply.count("?"),1)
        self.assertIn("trung điểm", reply)
        self.assertIn("dây",reply)
        self.assertIn("tiếp tuyến",reply)
        for forbidden in (
            "MQ cũng là tiếp tuyến",
            "đã chứng minh",
            "do đó MQ",
            "OI vuông góc PQ",
            "OPM và OQM bằng nhau",
        ):
            self.assertNotIn(forbidden,reply)

        messages.append({"role":"assistant","text":reply})
        audit = audit_turn(
            lesson=r["primary_lesson"],problem=PROBLEM,
            student_step=STEP,reply=reply,messages=messages,meta=meta
        )
        # It is a targeted prompt; absence of flags does not certify
        # that the student's solution has been checked.
        self.assertEqual(audit["status"],"no_rule_triggered")
        ev=event_from_turn(
            revision="e040fca0", lesson=r["primary_lesson"],phase="S1",
            turn=1,source=source,meta=meta,use_ai=True,audit=audit
        )
        self.assertEqual(ev["linked_lessons"],["b14","b16"])
        self.assertFalse(ev["ai_used"])
        self.assertFalse(ev["completed"])
        blob=json.dumps(ev,ensure_ascii=False)
        for x in ("dây PQ","trung điểm","MQ cũng là","Em chưa biết"):
            self.assertNotIn(x,blob)

    def test_no_unneeded_scaffold_when_student_has_proof_or_unrelated(self):
        self.assertIsNone(initial_linked_scaffold(
            PROBLEM,"Em đã chứng minh OI vuông góc PQ. Tiếp theo làm gì?",
            ["b14","b16"],1))
        self.assertIsNone(initial_linked_scaffold(
            PROBLEM,STEP,["b16"],1))
        self.assertIsNone(initial_linked_scaffold(
            PROBLEM,STEP,["b14","b16"],2))


if __name__ == "__main__":
    unittest.main()
