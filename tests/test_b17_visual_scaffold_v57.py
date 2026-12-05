"""Kiểm thử tự động lượt 1 B17; không cần ảnh chụp/đăng nhập Streamlit.

Chạy: python -m unittest discover -s tests -p 'test_b17_visual_scaffold_v57.py' -v
"""
import unittest

from circle_tutor import ask_tutor

PROBLEM = (
    "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), biết OO' = 7 cm. "
    "Xác định vị trí tương đối của hai đường tròn."
)
STUDENT = (
    "Em đã tính được R + r = 8 cm và |R − r| = 2 cm, "
    "nhưng em chưa biết so sánh như thế nào với OO' = 7 cm "
    "để xác định vị trí tương đối của hai đường tròn. "
    "Thầy/cô hướng dẫn em với ạ."
)


class B17VisualScaffoldTest(unittest.TestCase):
    def test_first_turn_recognizes_both_completed_calculations(self):
        conversation = [
            {"role": "assistant", "text": "Em đã thử cách nào?"},
            {"role": "student", "text": STUDENT},
        ]
        reply, source, metadata = ask_tutor(
            PROBLEM, STUDENT, "b17", conversation,
            turn=1, use_ai=False, learner_model={},
            phase="S1",
        )
        self.assertEqual(metadata["lesson"], "b17")
        self.assertFalse(metadata["ai_used"])
        self.assertIn("hai mốc", reply.lower(), msg=reply)
        self.assertIn("OO′", reply, msg=reply)
        self.assertIn("hình", reply.lower(), msg=reply)
        self.assertIn("?", reply, msg=reply)
        self.assertNotIn("hai đường tròn cắt nhau", reply.lower(), msg=reply)
        self.assertNotIn("tiếp xúc ngoài", reply.lower(), msg=reply)
        self.assertNotIn("tính lại", reply.lower(), msg=reply)
        self.assertNotIn("một mốc so sánh", reply.lower(), msg=reply)
        self.assertFalse(metadata["lesson_completed"])
        self.assertFalse(metadata["session_closed"])


    def test_second_turn_verifies_two_intersections_without_reasking(self):
        # Lượt T2: học sinh đã tự viết điều kiện đúng và muốn gia sư kiểm tra.
        answer = (
            "Em thấy |R−r|=2 < OO'=7 < R+r=8 nên hai đường tròn "
            "cắt nhau tại hai điểm phân biệt. Thầy cô kiểm tra giúp em ạ."
        )
        history = [
            {"role": "assistant", "text": "Em đã thử cách nào?"},
            {"role": "student", "text": STUDENT},
            {"role": "assistant", "text": "Em hãy tự viết một bất đẳng thức."},
            {"role": "student", "text": answer},
        ]
        reply, source, meta = ask_tutor(
            PROBLEM, answer, "b17", history, turn=2,
            use_ai=False, learner_model={}, phase="S1",
        )
        self.assertIn("Lập luận về vị trí tương đối", reply, msg=reply)
        self.assertIn("hai điểm", reply.lower(), msg=reply)
        self.assertIn("Kiểm chứng", source)
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])

    def test_wrong_b17_arithmetic_cannot_pass_even_with_correct_claim(self):
        answer = (
            "R + r = 5 + 3 = 9 cm, |R−r| = 2 cm. "
            "Em kết luận hai đường tròn cắt nhau tại hai điểm. "
            "Nhờ thầy cô kiểm tra."
        )
        history = [
            {"role": "assistant", "text": "Em đã thử cách nào?"},
            {"role": "student", "text": answer},
        ]
        reply, _, meta = ask_tutor(
            PROBLEM, answer, "b17", history, turn=1,
            use_ai=False, learner_model={}, phase="S1",
        )
        self.assertIn("kiểm tra lại phép tính", reply, msg=reply)
        self.assertNotIn("Lập luận về vị trí tương đối", reply)
        self.assertFalse(meta["lesson_completed"])


if __name__ == "__main__":
    unittest.main()
