"""V5.8 B14 T3: one step per turn after congruence of OHA and OHB.

These deterministic checks complement, but do not replace, real Gemini review.
"""
import unittest
from circle_tutor import (
    _b14_t3_congruence_hint,
    _b14_t3_ai_oversteps,
    ask_tutor,
)

PROBLEM = (
    "Cho đường tròn (O; 10 cm), dây AB = 16 cm. "
    "Gọi H là trung điểm của AB. "
    "a) Chứng minh OH vuông góc với AB. b) Tính độ dài OH."
)
STUDENT = (
    "Ta có OA = OB vì đều là bán kính, AH = HB vì H là trung điểm AB, "
    "OH là cạnh chung. Suy ra hai tam giác OHA và OHB bằng nhau "
    "theo trường hợp cạnh – cạnh – cạnh. "
    "Em muốn trình bày tiếp câu a, thầy cô chỉ gợi ý một bước."
)
BAD_AI = (
    "Em đã chứng minh xong hai tam giác bằng nhau. Từ kết quả đó, "
    "em hãy suy ra hai góc tương ứng tại H và kết luận vuông góc nhé?"
)
GOOD_AI = (
    "Em đã nêu ba cặp cạnh. Từ hai tam giác OHA và OHB bằng nhau, "
    "em tự viết được quan hệ nào giữa hai góc tại H?"
)


class B14T3OneStep(unittest.TestCase):
    def test_student_congruence_only_asks_angle_relation(self):
        hint = _b14_t3_congruence_hint(PROBLEM, STUDENT)
        self.assertIsNotNone(hint)
        self.assertIn("góc OHA", hint)
        self.assertIn("góc OHB", hint)
        self.assertNotIn("vuông góc", hint.lower())
        self.assertNotIn("90", hint)

    def test_student_angle_equal_moves_to_supplementary_relation(self):
        student = (
            STUDENT + " Em suy ra hai góc OHA và OHB bằng nhau, "
            "em chưa biết viết tiếp thế nào."
        )
        hint = _b14_t3_congruence_hint(PROBLEM, student)
        self.assertIsNotNone(hint)
        self.assertIn("thẳng hàng", hint)
        self.assertNotIn("vuông góc", hint.lower())

    def test_reject_gemini_that_merges_two_steps(self):
        self.assertTrue(_b14_t3_ai_oversteps(BAD_AI, STUDENT))
        self.assertFalse(_b14_t3_ai_oversteps(GOOD_AI, STUDENT))

    def test_do_not_assume_congruence_from_given_midpoint_alone(self):
        unclear = "Em muốn trình bày câu a, em mới biết H là trung điểm."
        self.assertIsNone(_b14_t3_congruence_hint(PROBLEM, unclear))
        self.assertIsNone(_b14_t3_congruence_hint(
            "Cho đường tròn O; R. Tính số đo cung AB.", STUDENT
        ))

    def test_end_to_end_fallback_preserves_t3_and_asks_one_step(self):
        messages = [
            {"role": "student", "text": "Em muốn học cách trình bày chứng minh."},
            {"role": "student", "text": STUDENT},
        ]
        reply, source, meta = ask_tutor(
            PROBLEM, STUDENT, "b14", messages,
            turn=2, use_ai=False,
            learner_model={"pedagogy_state": {"stage": "writing"}},
            phase="S1",
        )
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "writing")
        self.assertIn("góc OHA", reply)
        self.assertIn("góc OHB", reply)
        self.assertNotIn("kết luận vuông góc", reply.lower())
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertFalse(meta["ai_used"])


if __name__ == "__main__":
    unittest.main()
