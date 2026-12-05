"""Regression from real 2026-12-05 screenshot: learner gave three sides and perpendicular."""
import json
import unittest
from unittest.mock import patch

from b14_b16_progress_v56 import (
    chord_tangent_progress,next_interlesson_question,verify_next_question,
)
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

PROBLEM=(
    "Cho đường tròn (O), dây PQ không đi qua tâm. "
    "I là trung điểm của dây PQ. Tiếp tuyến tại P cắt đường thẳng OI ở M. "
    "Chứng minh MQ cũng là tiếp tuyến của đường tròn (O)."
)
STUDENT=(
    "Em xét hai tam giác OIP và OIQ: OP = OQ (bán kính), IP = IQ "
    "(vì I là trung điểm của PQ), OI là cạnh chung. Suy ra hai "
    "tam giác bằng nhau theo trường hợp c.c.c. Vì P, I, Q thẳng "
    "hàng nên em suy ra OI vuông góc PQ. Em đã chứng minh được "
    "bước này. Tiếp theo, em cần làm gì để chứng minh MQ là tiếp tuyến?"
)
NO_CCC=(
    "Em thấy I là trung điểm PQ nên chắc chắn OI vuông góc PQ. "
    "Tiếp theo làm gì?"
)
WRONG=(
    "Em nghĩ hai tam giác OIP OIQ không bằng nhau. Tiếp theo làm gì?"
)


class ChordTangentFollowupTests(unittest.TestCase):
    def test_correct_sides_claim_detected_without_certifying_proof(self):
        state=chord_tangent_progress(PROBLEM,STUDENT,["b14","b16"],2)
        self.assertEqual(state,"chord_congruence_perpendicular_claimed")
        reply=next_interlesson_question(state)
        self.assertTrue(verify_next_question(reply))
        self.assertNotIn("đường kính",reply)
        self.assertNotIn("Q thuộc đường tròn chưa",reply)
        self.assertNotIn("MQ là tiếp tuyến",reply)
        self.assertNotIn("MP = MQ",reply)

    def test_insufficient_unrelated_or_earlier_steps_not_flagged(self):
        cases=[
            (PROBLEM,NO_CCC,["b14","b16"],2),
            (PROBLEM,WRONG,["b14","b16"],2),
            (PROBLEM,STUDENT,["b16"],2),
            (PROBLEM,STUDENT,["b14","b16"],1),
            ("Tìm số đo cung lớn PQ.","Em tính được n=270 độ. Tiếp theo làm gì?",
             ["b14","b16"],2),
        ]
        for p,s,lessons,t in cases:
            with self.subTest(s=s[:30]):
                self.assertIsNone(chord_tangent_progress(p,s,lessons,t))

    def test_screenshot_bad_reply_rejected_by_rubric(self):
        bad=(
            "Em đã chứng minh rất tốt phần quan hệ giữa đường kính và dây cung! "
            "Tiếp theo, giả thiết cho biết điều gì về tiếp tuyến tại P, "
            "và điểm Q nằm trên đường tròn (O) chưa?"
        )
        self.assertFalse(verify_next_question(bad))

    def test_live_path_two_turns_with_existing_messages(self):
        msgs=[
            {"role":"assistant","text":"Trước khi xét tiếp tuyến, em có thể xét hai tam giác nào?"},
            {"role":"student","text":STUDENT},
        ]
        with patch("circle_tutor.ai_is_enabled",side_effect=AssertionError(
            "Verified narrowly scoped next-step scaffold should precede Gemini"
        )):
            reply,source,meta=ask_tutor(
                PROBLEM,STUDENT,"b16",msgs,2,True,phase="S1"
            )
        self.assertTrue(verify_next_question(reply))
        self.assertEqual(meta["fallback_reason"],"v56_interlesson_followup")
        self.assertEqual(meta["interlesson_progress"],
                         "chord_congruence_perpendicular_claimed")
        self.assertEqual(meta["linked_lessons"],["b14","b16"])
        self.assertFalse(meta["ai_used"])
        self.assertFalse(meta["lesson_completed"])
        msgs.append({"role":"assistant","text":reply})
        audit=audit_turn(lesson="b16",problem=PROBLEM,student_step=STUDENT,
                         reply=reply,messages=msgs,meta=meta)
        self.assertEqual(audit["status"],"no_rule_triggered")
        event=event_from_turn(
            revision="8906150b",lesson="b16",phase="S1",turn=2,
            source=source,meta=meta,use_ai=True,audit=audit
        )
        self.assertEqual(event["interlesson_progress"],
                         "chord_congruence_perpendicular_claimed")
        self.assertEqual(event["linked_lessons"],["b14","b16"])
        self.assertFalse(event["ai_used"])
        for phrase in ("Em xét hai", "cạnh chung", "P, I, Q"):
            self.assertNotIn(phrase,json.dumps(event,ensure_ascii=False))


if __name__=="__main__":
    unittest.main()
