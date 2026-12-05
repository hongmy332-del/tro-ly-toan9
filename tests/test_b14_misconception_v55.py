"""V5.5 B14 specific logical-error recognition; NO real Gemini API."""
import unittest

from b14_misconception_v55 import (
    student_assumes_unproved_right_angle, correction_hint, guided_proof_check
)
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

PROBLEM=(
    "Cho đường tròn (O; 13 cm), dây AB = 10 cm. "
    "Gọi H là trung điểm của dây AB. Tính độ dài đoạn thẳng OH."
)
ERROR=(
    "Em nghĩ hai tam giác OHA và OHB đều là tam giác vuông "
    "vì H là trung điểm của AB. Vậy em có thể áp dụng "
    "định lý Pythagore ngay được không?"
)
PREVIOUS=(
    "Em biết H là trung điểm của dây AB và OA = OB, "
    "nhưng em chưa hiểu vì sao OH vuông góc với AB. "
    "Em nên sử dụng kiến thức nào để giải thích?"
)
SUFFICIENT_PROOF=(
    "Vì OA = OB, AH = HB và OH chung nên hai tam giác "
    "OHA và OHB bằng nhau theo trường hợp c.c.c. "
    "Do hai góc OHA và OHB kề bù và bằng nhau nên mỗi góc 90 độ. "
    "Vậy hai tam giác OHA và OHB vuông tại H."
)


class B14MisconceptionTests(unittest.TestCase):
    def test_exact_classroom_error_detected(self):
        self.assertTrue(student_assumes_unproved_right_angle(PROBLEM,ERROR,"b14"))

    def test_assumption_not_confused_with_genuine_question(self):
        self.assertFalse(student_assumes_unproved_right_angle(
            PROBLEM,PREVIOUS,"b14"))
        self.assertFalse(student_assumes_unproved_right_angle(
            PROBLEM,SUFFICIENT_PROOF,"b14"))

    def test_right_angle_given_in_problem_is_safe(self):
        given="Cho (O), dây AB, H là trung điểm AB và OH vuông góc với AB. Tính OH."
        self.assertFalse(student_assumes_unproved_right_angle(given,ERROR,"b14"))
        given_symbol="Cho (O), H là trung điểm của dây AB và OH ⟂ AB. Tính OH."
        self.assertFalse(student_assumes_unproved_right_angle(given_symbol,ERROR,"b14"))

    def test_other_chapter_unchanged(self):
        self.assertFalse(student_assumes_unproved_right_angle(PROBLEM,ERROR,"b16"))

    def test_tutor_intercepts_without_generating_solution(self):
        history=[
            {"role":"assistant","text":"Em đã thử cách nào?"},
            {"role":"student","text":PREVIOUS},
            {"role":"assistant","text":"Em nên thử so sánh các cạnh của OHA và OHB?"},
            {"role":"student","text":ERROR},
        ]
        reply,source,meta=ask_tutor(
            PROBLEM,ERROR,"b14",history,2,True,phase="S1",
        )
        self.assertEqual(meta.get("b14_misconception"),"unproved_right_triangle")
        self.assertEqual(meta.get("b14_correction"),"deterministic_scaffold")
        self.assertEqual(meta["fallback_reason"],"b14_student_unproved_right")
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["ai_used"])
        self.assertIn("Kiểm chứng sai lầm B14",source)
        self.assertEqual(reply.count("?"),1)
        self.assertIn("chưa",reply)
        self.assertIn("Pythagore",reply)
        self.assertIn("cặp",reply)
        self.assertNotIn("OH =",reply)
        self.assertTrue(guided_proof_check(reply))

        history.append({"role":"assistant","text":reply})
        audit=audit_turn(
            lesson="b14",problem=PROBLEM,student_step=ERROR,
            reply=reply,messages=history,meta=meta,
        )
        self.assertEqual(audit["b14_student_error"],"unproved_right_triangle")
        self.assertEqual(audit["b14_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(audit["status"],"guard_intervened")
        self.assertIn("b14_student_unproved_right",audit["flags"])
        self.assertNotIn("b14_guidance_needs_review",audit["flags"])

        report=event_from_turn(
            revision="110e0bf5",lesson="b14",phase="S1",turn=2,
            source=source,meta=meta,use_ai=True,audit=audit,
        )
        self.assertEqual(report["b14_student_error"],"unproved_right_triangle")
        self.assertEqual(report["b14_teaching_response"],"scaffold_rule_passed")
        self.assertFalse(report["ai_used"])
        self.assertTrue(report["requested_gemini"])

    def test_weak_response_cannot_claim_success(self):
        audit=audit_turn(
            lesson="b14",problem=PROBLEM,student_step=ERROR,
            reply="Đúng rồi, em cứ dùng Pythagore ngay nhé!",
            messages=[{"role":"student","text":ERROR},
                      {"role":"assistant","text":"Đúng rồi, em cứ dùng Pythagore ngay nhé!"}],
            meta={},
        )
        self.assertEqual(audit["b14_teaching_response"],"needs_review")
        self.assertEqual(audit["status"],"flagged_for_review")
        self.assertIn("b14_guidance_needs_review",audit["flags"])


if __name__ == "__main__":
    unittest.main()
