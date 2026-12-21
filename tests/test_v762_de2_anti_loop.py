"""Regression for the approved DE2 during DOT01 V7.6.2 pilot."""
import unittest

from de2_tangent_completion_v762 import assess_approved_de2
from circle_tutor import ask_tutor

DE2 = (
    "Từ Q ở ngoài (I; 6 cm), hai tiếp tuyến QX, QY có tiếp điểm X, Y. "
    "Biết IQ = 10 cm. Tính QX, QY và giải thích vì sao chúng bằng nhau."
)


class ApprovedDe2AntiLoopTests(unittest.TestCase):
    def test_bare_correct_qy_does_not_prove_completion(self):
        reply, completed = assess_approved_de2(DE2, "QY=8", [])
        self.assertFalse(completed)
        self.assertIn("Pythagore", reply)
        self.assertNotIn("chứng minh lại", reply.lower() if "chứng minh lại" not in reply else "no")

    def test_perpendicular_answer_not_sent_back_to_tangency_proof(self):
        reply, completed = assess_approved_de2(DE2, "QX, QY vuông góc với bán kính", [])
        self.assertFalse(completed)
        self.assertIn("IX vuông góc QX", reply)
        self.assertIn("không cần chứng minh lại", reply)
        self.assertIn("Pythagore", reply)

    def test_complete_learner_work_verified_across_turns(self):
        messages = [
            {"role": "student", "text": "Vì QX là tiếp tuyến tại X nên IX vuông góc QX."},
            {"role": "assistant", "text": "Em thử tính QX?"},
            {"role": "student", "text": "Theo Pythagore, QX² = IQ² - IX² = 100 - 36 = 64 nên QX=8 cm."},
            {"role": "assistant", "text": "Nêu kết luận của em?"},
            {"role": "student", "text": "Vì QX,QY là hai tiếp tuyến từ Q, nên QX=QY."},
        ]
        reply, completed = assess_approved_de2(DE2, "Vậy QY=8 cm.", messages)
        self.assertTrue(completed, reply)
        self.assertIn("hoàn thành", reply)
        answer, source, meta = ask_tutor(DE2, "Vậy QY=8 cm.", "b16", messages, 4, False)
        self.assertTrue(meta["lesson_completed"], answer)
        self.assertTrue(meta["session_closed"], answer)
        self.assertIn("hoàn thành", answer)
        self.assertIn("DE2", source)

    def test_numerical_answer_alone_not_autocompleted(self):
        reply, completed = assess_approved_de2(DE2, "QX=8 cm; QY=8 cm", [])
        self.assertFalse(completed)
        self.assertIn("Pythagore", reply)

    def test_wrong_current_answer_rejected_despite_previous_correct(self):
        history = [{"role": "student", "text": "QY = 8 cm"}]
        reply, completed = assess_approved_de2(DE2, "QY = 7 cm", history)
        self.assertFalse(completed)
        self.assertIn("kiểm tra lại", reply)

    def test_different_tangent_problem_not_intercepted(self):
        other = "Cho (O; 6 cm), hai tiếp tuyến MA, MB, OM=10 cm. Tính MA, MB."
        self.assertIsNone(assess_approved_de2(other, "MA=8 cm", []))

    def test_normal_request_to_stop_is_not_intercepted_by_gate(self):
        reply, source, meta = ask_tutor(DE2, "Em muốn dừng bài.", "b16", [], 1, False)
        self.assertTrue(meta["session_closed"], reply)

    def test_full_single_turn_solution_completes(self):
        step = (
            "Vì QX, QY là hai tiếp tuyến từ Q nên QX=QY. "
            "Áp dụng định lý Pythagore trong tam giác IQX vuông tại X: "
            "QX² = IQ² - IX² = 100 - 36 = 64, do đó QX=8 cm, QY=8 cm."
        )
        reply, complete = assess_approved_de2(DE2, step, [])
        self.assertTrue(complete, reply)


if __name__ == "__main__":
    unittest.main()
