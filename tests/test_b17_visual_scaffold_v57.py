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


if __name__ == "__main__":
    unittest.main()
