"""Regression checks for V5.9.1 B17 T3 completion and full-solution review."""
import unittest

from circle_tutor import _completion_b17


PROBLEM = (
    "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), "
    "biết OO' = 7 cm. Xác định vị trí tương đối."
)


def turn(text):
    return {"role": "student", "text": text}


class B17T3ReviewTests(unittest.TestCase):
    def setUp(self):
        self.history = [
            turn("Ta có R = 5 cm, r = 3 cm, OO' = 7 cm."),
            turn("R + r = 5 + 3 = 8 cm; R - r = 5 - 3 = 2 cm. Vì 2 < 7 < 8."),
        ]

    def test_conclusion_can_complete_multiturn_proof(self):
        conclusion = (
            "Vì R - r < OO' < R + r nên hai đường tròn (O) và (O') "
            "cắt nhau tại hai điểm phân biệt."
        )
        reply, completed = _completion_b17(PROBLEM, conclusion, self.history)
        self.assertTrue(completed, reply)
        self.assertIn("hoàn thành", reply.lower())

    def test_review_request_checks_previous_written_work(self):
        history = self.history + [turn(
            "Vì R - r < OO' < R + r nên hai đường tròn (O) và (O') "
            "cắt nhau tại hai điểm phân biệt."
        )]
        request = (
            "Thầy cô hãy kiểm tra lại toàn bộ lời giải em đã trình bày, "
            "cho biết bài giải đã hoàn chỉnh chưa."
        )
        reply, completed = _completion_b17(PROBLEM, request, history)
        self.assertTrue(completed, reply)

    def test_unsubstantiated_claim_is_not_verified(self):
        reply, completed = _completion_b17(
            PROBLEM,
            "Em đã làm xong, thầy cô kiểm tra lại toàn bộ lời giải đã hoàn chỉnh chưa.",
            [turn("Em kết luận hai đường tròn cắt nhau tại hai điểm phân biệt.")],
        )
        self.assertFalse(completed, reply)


if __name__ == "__main__":
    unittest.main()
