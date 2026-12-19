"""Focused mathematical-safety regressions for the 5 Chapter-V lessons.

These tests exercise deterministic, offline gates; they do not test Gemini,
model accuracy on arbitrary student inputs, or teaching efficacy.
"""
import unittest
from unittest.mock import patch

from unified_pedagogy_v55 import arithmetic_error, diagnose_task_mismatch
from b14_misconception_v55 import student_assumes_unproved_right_angle
from b15_misconception_v55 import annulus_formula_misconception
from b16_line_circle_v55 import line_circle_error
from circle_tutor import _completion_b17, _t2_check_b17, _t2_check_intersection_b17, ask_tutor


B17 = ("Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), biết OO' = 7 cm. "
       "Xác định vị trí tương đối của hai đường tròn.")


class ChapterVMathSafety(unittest.TestCase):
    def test_b13_wrong_point_position_flagged(self):
        task = "Cho đường tròn (O; 5 cm), OM = 3 cm. Xác định vị trí điểm M."
        self.assertIsNotNone(
            diagnose_task_mismatch(task, "Điểm M nằm ngoài đường tròn.", "b13")
        )
        self.assertIsNone(
            diagnose_task_mismatch(task, "Điểm M nằm trong đường tròn.", "b13")
        )

    def test_b14_no_unproved_right_angle_from_midpoint(self):
        task = "Cho đường tròn (O), H là trung điểm dây AB. Chứng minh OH vuông góc AB."
        self.assertTrue(student_assumes_unproved_right_angle(
            task, "Vì H là trung điểm AB nên em nghĩ tam giác OHA vuông tại H.", "b14"
        ))
        self.assertFalse(student_assumes_unproved_right_angle(
            task, "H là trung điểm, em chưa thể khẳng định tam giác OHA vuông.", "b14"
        ))

    def test_b15_annulus_difference_of_areas_not_radii(self):
        task = "Hình vành khuyên hai đường tròn đồng tâm bán kính R = 10 cm, r = 6 cm."
        self.assertTrue(annulus_formula_misconception(
            task, "Em tính diện tích S = pi*(R-r)^2.", "b15"
        ))
        self.assertFalse(annulus_formula_misconception(
            task, "Em tính S = pi*(R^2-r^2).", "b15"
        ))

    def test_b16_distance_equals_radius_not_secant(self):
        task = ("Cho đường tròn (O; 5 cm) và đường thẳng a cách tâm O "
                "một khoảng 5 cm. Xác định vị trí tương đối.")
        self.assertIsNotNone(line_circle_error(
            task, "Em kết luận đường thẳng a cắt nhau với đường tròn.", "b16"
        ))
        self.assertIsNone(line_circle_error(
            task, "Đường thẳng a tiếp xúc với đường tròn.", "b16"
        ))

    def test_b17_wrong_arithmetic_is_caught(self):
        self.assertIsNotNone(arithmetic_error("5 + 3 = 9"))
        self.assertIsNone(arithmetic_error("5 + 3 = 8"))

    def test_b17_no_completion_by_claim_alone(self):
        reply, done = _completion_b17(
            B17,
            "Em kết luận hai đường tròn cắt nhau tại hai điểm phân biệt. "
            "Em đã hoàn thành bài giải.",
            [],
        )
        self.assertFalse(done, reply)

    def test_b17_student_correction_retracts_old_wrong_claim(self):
        task = ("Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), "
                "biết OO' = 8 cm. Xác định vị trí tương đối.")
        mistaken = ("Em kết luận hai đường tròn cắt nhau tại hai điểm phân biệt. "
                    "Thầy cô kiểm tra giúp em.")
        corrected = ("Em đã nhận ra sai lầm. Vì OO' = R + r = 8 cm nên hai "
                     "đường tròn (O) và (O') tiếp xúc ngoài tại một điểm, "
                     "không phải cắt nhau tại hai điểm phân biệt. "
                     "Thầy cô kiểm tra giúp em đã sửa đúng chưa ạ?")
        self.assertIn("chưa phù hợp", _t2_check_intersection_b17(task, mistaken))
        self.assertIsNone(_t2_check_intersection_b17(task, corrected))
        self.assertIn("chính xác", _t2_check_b17(task, corrected))
        history = [
            {"role": "student", "text": mistaken},
            {"role": "assistant", "text": "Em hãy kiểm tra lại dấu so sánh."},
        ]
        reply, _, meta = ask_tutor(
            task, corrected, "b17", history, 2, False,
            learner_model={"pedagogy_state": {"stage": "concluded"}},
        )
        self.assertIn("chính xác", reply)
        self.assertIn("tiếp xúc ngoài", reply)
        self.assertNotIn("chưa phù hợp", reply)
        self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])

    @patch("circle_tutor.ai_is_enabled", return_value=False)
    def test_b17_offline_fallback_does_not_claim_full_completion(self, _):
        reply, source, meta = ask_tutor(
            B17, "Em chưa biết bắt đầu từ đâu.", "b17",
            [], 1, False,
        )
        self.assertTrue(reply.strip())
        self.assertFalse(meta.get("lesson_completed", False))
        self.assertFalse(meta.get("session_closed", False))
        self.assertTrue(source.strip())


if __name__ == "__main__":
    unittest.main()
