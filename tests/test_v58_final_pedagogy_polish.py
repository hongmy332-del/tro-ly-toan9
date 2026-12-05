"""V5.8 final pedagogical polish: one-step prompts and no premature reveal.

Targets observed cases from teacher's B13/B16 pilot screenshots.
This is code-policy validation, not empirical validation of Gemini output.
"""
import unittest

from circle_tutor import (
    _b16_t2_leaks_position_before_student_revision,
    ask_tutor,
)
from pedagogical_controller import pedagogy_instruction
from unified_pedagogy_v55 import diagnose_task_mismatch

B13 = (
    "Cho đường tròn (O; 5 cm) và điểm M sao cho OM = 3 cm. "
    "Xác định vị trí của điểm M đối với đường tròn (O)."
)
WRONG_B13 = (
    "Em kết luận điểm M nằm trên đường tròn (O) "
    "vì OM = 3 cm nhỏ hơn bán kính R = 5 cm. "
    "Thầy cô kiểm tra giúp em kết luận này có đúng không?"
)
B16_WRONG = (
    "Em kết luận đường thẳng a tiếp xúc với đường tròn (O) vì "
    "khoảng cách từ tâm O đến đường thẳng a bằng 3 cm, nhỏ hơn "
    "bán kính 5 cm. Thầy cô kiểm tra giúp em kết luận này có đúng không?"
)
B16_OVERREVEAL = (
    "Kết luận tiếp xúc chưa chính xác vì khoảng cách 3 cm nhỏ hơn bán kính "
    "5 cm. Em hãy xem lại hệ thức giữa khoảng cách và bán kính "
    "khi đường thẳng cắt đường tròn nhé."
)


class PedagogyPolishV58(unittest.TestCase):
    def test_b13_wrong_position_prompts_exactly_one_step(self):
        hint = diagnose_task_mismatch(B13, WRONG_B13, "b13")
        self.assertIsNotNone(hint)
        self.assertEqual(hint.count("?"), 1)
        self.assertIn("nhỏ hơn", hint)
        self.assertIn("vị trí", hint)
        self.assertNotIn("trên hay trong", hint)
        self.assertNotIn("Em có muốn sửa", hint)

    def test_b13_t2_end_to_end_stays_open(self):
        reply, source, meta = ask_tutor(
            B13, WRONG_B13, "b13",
            [{"role": "student", "text": WRONG_B13}],
            1, False, learner_model={}, phase="S1",
        )
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "concluded")
        self.assertEqual(reply.count("?"), 1)
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertIn("kiểm chứng", source.lower())

    def test_b16_detects_observed_gemini_answer_leak(self):
        self.assertTrue(_b16_t2_leaks_position_before_student_revision(
            B16_WRONG, B16_OVERREVEAL
        ))
        self.assertFalse(_b16_t2_leaks_position_before_student_revision(
            B16_WRONG,
            "Em hãy so sánh khoảng cách từ tâm đến đường thẳng với bán kính nhé?"
        ))

    def test_b16_does_not_block_when_student_already_reached_secant(self):
        self.assertFalse(_b16_t2_leaks_position_before_student_revision(
            "Em đã sửa: đường thẳng a cắt đường tròn tại hai điểm.",
            B16_OVERREVEAL
        ))

    def test_prompt_policy_avoids_exaggerated_praise_and_two_questions(self):
        for stage in ("exploring", "concluded", "writing"):
            with self.subTest(stage=stage):
                instruction = pedagogy_instruction({"stage": stage})
                self.assertIn("MỘT thao tác", instruction)
                self.assertIn("không khen quá mức", instruction)
                self.assertIn("hai câu hỏi", instruction)


if __name__ == "__main__":
    unittest.main()
