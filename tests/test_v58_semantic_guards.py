"""V5.8: kiểm chứng ngữ nghĩa kết luận vs. lời giải, lỗi số học,
và điều kiện tiếp xúc ngoài. Chạy trên đường xử lý ask_tutor thật.
Không gọi Gemini thật; mọi đánh giá đều là mức gợi mở/kiểm chứng có giới hạn.
"""
import unittest
from circle_tutor import ask_tutor
# Dữ kiện kiểm thử được tự biên soạn theo phạm vi từng bài Chương V.
CASES = {
    "b13": {"problem": "Cho đường tròn (O; 5 cm), điểm M có OM = 3 cm. Xác định vị trí của M."},
    "b14": {"problem": "Cho đường tròn (O; 10 cm), dây AB = 16 cm. Gọi H là trung điểm dây AB. Tính OH."},
    "b15": {"problem": "Cho hình quạt tròn bán kính 6 cm, góc ở tâm 90 độ. Tính diện tích hình quạt."},
    "b16": {"problem": "Cho đường tròn (O; 5 cm), đường thẳng a cách O 3 cm. Xác định vị trí tương đối."},
    "b17": {"problem": "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), OO' = 7 cm. Xác định vị trí tương đối."},
}
CASES["b17"]["claim"] = (
    "Em kết luận hai đường tròn cắt nhau tại hai điểm. "
    "Em chưa so sánh tổng và hiệu bán kính, nhờ kiểm tra."
)


def question(lid, step):
    problem = CASES[lid]["problem"]
    history = [
        {"role": "assistant", "text": "Em đã làm được những bước nào?"},
        {"role": "student", "text": step},
    ]
    return ask_tutor(
        problem, step, lid, history, turn=1, use_ai=False,
        learner_model={}, phase="S1",
    )


class SemanticGuardsV58(unittest.TestCase):
    def test_t1_topic_focus_five_lessons(self):
        expected = {
            "b13": ("om", "bán kính", "r", "tâm"),
            "b14": ("dây", "oh", "ab", "tam giác", "trung điểm"),
            "b15": ("bán kính", "góc", "diện tích", "hình quạt"),
            "b16": ("khoảng cách", "bán kính", "h", "r", "đường thẳng"),
            "b17": ("bán kính", "hai tâm", "d", "r", "o"),
        }
        for lid, relevant in expected.items():
            with self.subTest(lesson=lid):
                reply, _, meta = question(
                    lid, "Em chưa biết bắt đầu. Hướng dẫn em tự làm từng bước nhé."
                )
                self.assertTrue(any(word in reply.lower() for word in relevant), reply)
                self.assertFalse(meta["lesson_completed"], reply)

    def test_t2_b17_unwritten_comparison_does_not_switch_to_t3(self):
        # Real teacher pilot: "chưa trình bày" means missing proof, NOT
        # requesting T3 help to draft an essay.
        statement = (
            "Em kết luận hai đường tròn cắt nhau tại hai điểm phân biệt. "
            "Nhưng em chưa trình bày phép so sánh khoảng cách hai tâm "
            "với tổng và hiệu hai bán kính. Thầy cô kiểm tra xem "
            "kết luận và lập luận của em đã đầy đủ chưa?"
        )
        reply, source, meta = question("b17", statement)
        self.assertEqual(
            meta["learning"]["pedagogy_state"]["stage"],
            "concluded", msg=reply,
        )
        self.assertIn("Kết luận", reply)
        self.assertIn("chưa trình bày", reply)
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])

    def test_t2_b17_claim_without_inequality_is_not_proved(self):
        reply, source, meta = question("b17", CASES["b17"]["claim"])
        self.assertIn("kết luận", reply.lower(), reply)
        self.assertIn("chưa trình bày", reply.lower(), reply)
        self.assertNotIn("lập luận về vị trí tương đối và kết luận", reply.lower())
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertIn("Kiểm chứng", source)

    def test_t2_b17_actual_comparison_can_be_verified(self):
        text = (
            "Em tính R+r=5+3=8 cm; |R−r|=|5−3|=2 cm; "
            "vì 2<7<8 nên em kết luận hai đường tròn cắt nhau tại hai điểm. "
            "Thầy cô kiểm tra lập luận giúp em."
        )
        reply, _, meta = question("b17", text)
        self.assertIn("lập luận về vị trí tương đối", reply.lower(), reply)
        self.assertNotIn("chưa trình bày", reply.lower(), reply)
        self.assertFalse(meta["lesson_completed"])  # Still no finished essay

    def test_t2_b17_wrong_external_tangency_with_named_radii(self):
        text = (
            "Em kết luận hai đường tròn tiếp xúc ngoài vì OO' = 7 cm. "
            "Thầy cô kiểm tra đúng không ạ?"
        )
        reply, source, meta = question("b17", text)
        self.assertIn("tiếp xúc ngoài chưa đúng", reply.lower(), reply)
        self.assertIn("d = r + r", reply.lower(), reply)
        self.assertIn("tự so sánh", reply.lower(), reply)
        self.assertNotIn("cắt nhau tại hai điểm phân biệt", reply.lower())
        self.assertFalse(meta["lesson_completed"])

    def test_t2_b17_arithmetic_error_preempts_correct_verbal_conclusion(self):
        text = (
            "R + r = 5 + 3 = 9 cm; em kết luận hai đường tròn "
            "cắt nhau tại hai điểm. Thầy cô kiểm tra giúp em."
        )
        reply, _, meta = question("b17", text)
        self.assertIn("kiểm tra lại", reply.lower(), reply)
        self.assertNotIn("lập luận về vị trí tương đối và kết luận", reply.lower())
        self.assertFalse(meta["lesson_completed"])

    def test_t3_wrong_arithmetic_still_prioritized_over_writing(self):
        step = (
            "Em muốn trình bày lời giải: OH² = 100 − 64 = 35, "
            "vậy OH = 6 cm. Thầy cô chỉ cách viết câu tiếp theo."
        )
        reply, source, meta = question("b14", step)
        self.assertIn("phép tính", (source + " " + reply).lower(), reply)
        self.assertFalse(meta["lesson_completed"], reply)


if __name__ == "__main__":
    unittest.main()
