"""V5.7 T3: bài toán hai đường tròn, học sinh TỰ viết và kết thúc có điều kiện.
Không dùng Gemini API thực; kiểm tra hành vi bộ gợi mở dự phòng và cổng xác nhận.
"""
import unittest

from circle_tutor import ask_tutor

PROBLEM = (
    "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), biết OO' = 7 cm. "
    "Xác định vị trí tương đối của hai đường tròn."
)


def invoke(step, previous=None, phase="S1"):
    history = [{"role": "assistant", "text": "Em đã thử cách nào?"}]
    history += [{"role": "student", "text": text} for text in (previous or [])]
    history.append({"role": "student", "text": step})
    return ask_tutor(
        PROBLEM, step, "b17", history, turn=len(previous or []) + 1,
        use_ai=False, learner_model={"pedagogy_state": {"stage": "concluded"}},
        phase=phase,
    )


class B17T3WritingTests(unittest.TestCase):
    def test_t3_start_with_own_opening_sentence(self):
        step = (
            "Em đã nhận xét hai đường tròn cắt nhau tại hai điểm. "
            "Em muốn trình bày lời giải tự luận nhưng chưa biết bắt đầu thế nào."
        )
        reply, _, meta = invoke(step)
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "writing")
        self.assertIn("câu mở đầu", reply.lower(), reply)
        self.assertIn("bán kính", reply.lower(), reply)
        self.assertIn("?", reply)
        self.assertNotIn("vì |r−r|", reply.lower(), reply)
        self.assertNotIn("hai đường tròn cắt nhau tại hai điểm phân biệt", reply.lower())
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])

    def test_t3_draft_advances_to_calculations_not_reask_givens(self):
        step = (
            "Em viết lời giải: Theo đề bài, bán kính hai đường tròn là "
            "5 cm và 3 cm; OO' = 7 cm. Em nên viết tiếp thế nào?"
        )
        reply, _, meta = invoke(step)
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "writing")
        self.assertIn("tổng và hiệu", reply.lower(), reply)
        self.assertNotIn("câu mở đầu", reply.lower(), reply)
        self.assertFalse(meta["lesson_completed"])

    def test_t3_complete_checked_proof_ends_only_when_requested(self):
        step = (
            "Em đã trình bày lời giải: Theo đề bài, hai đường tròn có "
            "R = 5 cm, r = 3 cm và OO' = 7 cm. "
            "Ta có R+r = 5+3 = 8 cm và |R−r| = |5−3| = 2 cm. "
            "Vì 2 < 7 < 8, tức |R−r| < OO' < R+r, "
            "nên hai đường tròn cắt nhau tại hai điểm phân biệt. "
            "Nếu bài giải đúng thì em muốn kết thúc hướng dẫn."
        )
        reply, source, meta = invoke(step)
        self.assertTrue(meta["lesson_completed"], reply)
        self.assertTrue(meta["session_closed"], reply)
        self.assertIn("hoàn thành", reply.lower())
        self.assertNotIn("?", reply)
        self.assertIn("kết thúc", source.lower())

    def test_t3_conclusion_only_never_certifies_full_proof(self):
        step = (
            "Em viết lời giải: Theo đề bài, hai đường tròn có R=5 cm, "
            "r=3 cm và OO'=7 cm. Em kết luận hai đường tròn cắt nhau "
            "tại hai điểm. Nếu đúng thì kết thúc hướng dẫn giúp em."
        )
        reply, _, meta = invoke(step)
        self.assertFalse(meta["lesson_completed"], reply)
        self.assertFalse(meta["session_closed"], reply)
        self.assertNotIn("Bài này đã hoàn thành", reply)


if __name__ == "__main__":
    unittest.main()
