"""Tests for checked predictions and adaptive evidence, with no Gemini calls."""
import unittest

from math_tools import circle_observation_html
from geometry_evidence import (
    check_circle_prediction,
    geometry_insight,
    geometry_next_prompt,
)
from circle_tutor import ask_tutor


class GeometryEvidenceTests(unittest.TestCase):
    def test_all_three_b17_cases(self):
        for d, expected, relation in (
            (2, "1", "Tiếp xúc trong"),
            (7, "2", "Cắt nhau"),
            (8, "1", "Tiếp xúc ngoài"),
        ):
            with self.subTest(d=d):
                checked = check_circle_prediction(5, 3, d, expected)
                self.assertTrue(checked["correct"])
                self.assertEqual(checked["relation"], relation)
                self.assertIn("đúng", checked["feedback"])

    def test_wrong_prediction_is_not_marked_correct(self):
        checked = check_circle_prediction(5, 3, 7, "1")
        self.assertFalse(checked["correct"])
        self.assertEqual(checked["expected"], "2")

    def test_equal_coincident_circle_has_infinite_intersections(self):
        checked = check_circle_prediction(5, 5, 0, "Vô số")
        self.assertTrue(checked["correct"])
        self.assertEqual(checked["relation"], "Trùng nhau")

    def test_out_of_range_and_invalid_choice_fail(self):
        for R, r, d, prediction in [(0, 3, 7, "2"), (5, 3, 19, "0"),
                                     (5, 3, 7, "5"), (True, 3, 7, "2")]:
            with self.subTest(R=R, r=r, d=d, prediction=prediction):
                with self.assertRaises(ValueError):
                    check_circle_prediction(R, r, d, prediction)

    def test_only_checked_records_are_counted_and_tampered_flag_ignored(self):
        first = check_circle_prediction(5, 3, 7, "1")
        forged = dict(first, correct=True, expected="1")
        state = geometry_insight([forged, {"model": "line_circle"}, {"correct": True}])
        self.assertEqual(state["checked_predictions"], 1)
        self.assertEqual(state["wrong_streak"], 1)
        self.assertEqual(state["support_floor"], 2)
        self.assertFalse(state["last"]["correct"])

    def test_escalation_and_correct_requires_explanation(self):
        wrong1 = check_circle_prediction(5, 3, 7, "1")
        wrong2 = check_circle_prediction(5, 3, 8, "2")
        state = geometry_insight([wrong1, wrong2])
        self.assertEqual(state["support_floor"], 3)
        self.assertIn("đổi cách", geometry_next_prompt(state))
        correct = check_circle_prediction(5, 3, 7, "2")
        recovered = geometry_insight([wrong1, wrong2, correct])
        self.assertEqual(recovered["wrong_streak"], 0)
        self.assertEqual(recovered["support_floor"], 1)
        self.assertIn("giải thích", geometry_next_prompt(recovered))

    def test_learner_evidence_changes_hint_without_marking_complete(self):
        problem = "Cho hai đường tròn có R = 5 cm, r = 3 cm, OO' = 7 cm."
        two_wrong = [check_circle_prediction(5, 3, 7, "1"),
                     check_circle_prediction(5, 3, 8, "2")]
        student = ("Em đã kiểm chứng dự đoán trên hình học động B17, "
                   "nhưng em muốn hiểu và tự giải thích căn cứ toán học.")
        reply, source, meta = ask_tutor(
            problem, student, "b17", [{"role": "student", "text": student}],
            1, False, learner_model={"geometry_observations": two_wrong},
        )
        self.assertEqual(meta["hint_level"], 3)
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertIn("geometry_insight", meta["learning"])
        self.assertIn("geometry_observations", meta["learning"])
        self.assertIn("Học liệu giáo viên", source)
        self.assertTrue(reply)

    def test_svg_matches_controls(self):
        html = circle_observation_html(5, 3, 7)
        self.assertIn("bán kính 5, 3, khoảng cách hai tâm 7", html)
        self.assertIn("<svg", html)
        self.assertNotIn("input type=", html)


if __name__ == "__main__":
    unittest.main()
