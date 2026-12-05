"""Regression for the real 2026-12-05 turn-3 screenshot.

Gemini prematurely called OQM a right triangle and supplied the target
90° angle. This tests a conservative named-task guard, not a general
proof checker.
"""
import json
import unittest
from unittest.mock import patch

from b14_b16_progress_v56 import (
    tangent_second_step_claim, next_congruence_question,
    circular_tangent_reply, verify_third_turn_hint,
)
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

PROBLEM=(
    "Cho đường tròn (O), dây PQ không đi qua tâm. "
    "I là trung điểm của dây PQ. Tiếp tuyến tại P cắt "
    "đường thẳng OI ở M. Chứng minh MQ cũng là tiếp tuyến của "
    "đường tròn (O)."
)
STEP=(
    "Em có OI vuông góc PQ tại I và IP = IQ. Do M thuộc "
    "đường thẳng OI, suy ra MI là đường trung trực của đoạn PQ. "
    "Vì vậy MP = MQ. Em đã làm được bước này. Tiếp theo em "
    "cần xét hai tam giác nào để chứng minh MQ là tiếp tuyến?"
)
GEMINI_BAD=(
    "Em đã chứng minh rất tốt phần trung trực và suy ra MP = MQ. "
    "Bây giờ, để chứng minh MQ là tiếp tuyến của đường tròn (O), "
    "em hãy xét hai tam giác vuông nào chứa OQ và OM để chứng minh "
    "chúng bằng nhau, từ đó suy ra góc OQM bằng 90 độ nhé?"
)


class ThirdTurnMathSafety(unittest.TestCase):
    def test_identify_valid_evidence_without_certifying_final_proof(self):
        state=tangent_second_step_claim(PROBLEM,STEP,["b14","b16"],3)
        self.assertEqual(state,"equal_tangents_segments_claimed")
        reply=next_congruence_question(state)
        self.assertTrue(verify_third_turn_hint(reply))
        self.assertNotIn("hai tam giác vuông",reply)
        self.assertNotIn("90",reply)
        self.assertNotIn("MQ là tiếp tuyến",reply)

    def test_actual_bad_gemini_reply_flagged(self):
        self.assertTrue(circular_tangent_reply(PROBLEM,STEP,GEMINI_BAD,["b14","b16"]))
        audit=audit_turn(
            lesson="b16",problem=PROBLEM,student_step=STEP,
            reply=GEMINI_BAD,
            messages=[{"role":"student","text":STEP},
                      {"role":"assistant","text":GEMINI_BAD}],
            meta={"linked_lessons":["b14","b16"]}
        )
        self.assertEqual(audit["status"],"flagged_for_review")
        self.assertIn("b14_b16_circular_tangent_triangle",audit["flags"])

    def test_both_legitimate_goal_and_other_lessons_not_misflagged(self):
        self.assertFalse(circular_tangent_reply(
            PROBLEM,STEP,
            "Để chứng minh tam giác OQM vuông tại Q, em cần dựa vào những đoạn nào?",
            ["b14","b16"]))
        self.assertFalse(circular_tangent_reply(
            PROBLEM,STEP,GEMINI_BAD,["b15"]))
        for answer in (
            "Em chưa chứng minh MP = MQ. Tiếp theo em làm gì?",
            "Em nghĩ MP không bằng MQ vì I là trung điểm.",
            "Nếu MP = MQ thì em phải làm gì tiếp theo?",
            "Bạn em nói MP = MQ, tiếp theo?",
        ):
            with self.subTest(msg=answer):
                self.assertIsNone(tangent_second_step_claim(
                    PROBLEM,answer,["b14","b16"],3))
        self.assertIsNone(tangent_second_step_claim(
            PROBLEM,STEP,["b14","b16"],2))

    def test_end_to_end_teacher_guard_preempts_ai(self):
        msgs=[
            {"role":"assistant","text":"Em có thể tìm quan hệ gì giữa MP và MQ?"},
            {"role":"student","text":STEP},
        ]
        with patch("circle_tutor.ai_is_enabled",side_effect=AssertionError(
            "The narrow third-turn scaffold must precede any model call"
        )):
            reply,source,meta=ask_tutor(
                PROBLEM,STEP,"b16",msgs,3,True,phase="S1"
            )
        self.assertTrue(verify_third_turn_hint(reply))
        self.assertEqual(meta["fallback_reason"],"v56_interlesson_second_step")
        self.assertEqual(meta["interlesson_progress"],
                         "equal_tangents_segments_claimed")
        self.assertFalse(meta["ai_used"])
        self.assertFalse(meta["lesson_completed"])
        self.assertEqual(meta["linked_lessons"],["b14","b16"])
        msgs.append({"role":"assistant","text":reply})
        audit=audit_turn(
            lesson="b16",problem=PROBLEM,student_step=STEP,reply=reply,
            messages=msgs,meta=meta
        )
        self.assertEqual(audit["status"],"guard_intervened")
        self.assertEqual(audit["flags"],["interlesson_proof_step_guard"])
        ev=event_from_turn(revision="b5b0596a",lesson="b16",
                           phase="S1",turn=3,source=source,
                           meta=meta,use_ai=True,audit=audit)
        self.assertEqual(ev["interlesson_progress"],
                         "equal_tangents_segments_claimed")
        self.assertIn("interlesson_proof_step_guard",ev["quality_flags"])
        self.assertEqual(ev["quality_status"],"guard_intervened")
        self.assertFalse(ev["ai_used"])
        blob=json.dumps(ev,ensure_ascii=False)
        for x in ("Em có OI","đường trung trực","hai tam giác","MQ là tiếp tuyến"):
            self.assertNotIn(x,blob)


if __name__=="__main__":
    unittest.main()
