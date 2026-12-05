"""Terminology contract for B16 – SGK Toán 9 KNTT, Bài 16.

Use the actual textbook names in user-facing curriculum and exercises:
'cắt nhau', 'tiếp xúc nhau', 'không giao nhau'. 'Cát tuyến' remains
accepted as an informal learner synonym, but not taught as a required
textbook term.
"""
import unittest

from circle_curriculum import LESSONS, lesson_exercises
from b16_line_circle_v55 import line_circle_error, LESS


class B16TextbookTermTests(unittest.TestCase):
    def test_lesson_display_text_uses_sgk_terms(self):
        lesson=LESSONS["b16"]
        self.assertNotIn("cát tuyến", str(lesson).lower())
        for term in ("cắt nhau", "tiếp xúc", "không giao nhau"):
            self.assertIn(term, str(lesson).lower())

    def test_teacher_exercises_do_not_teach_external_term(self):
        examples=lesson_exercises("b16")
        self.assertGreaterEqual(len(examples), 6)
        self.assertNotIn("cát tuyến", str(examples).lower())
        self.assertIn("cắt nhau tại hai điểm", str(examples).lower())

    def test_learner_synonym_still_recognized_as_student_error(self):
        problem=(
            "Cho đường tròn (O; 5 cm), khoảng cách từ O "
            "đến đường thẳng a bằng 3 cm. Tìm số điểm chung."
        )
        step="Em kết luận đường thẳng a là cát tuyến."
        # 'Cát tuyến' is understood as a description of two intersections,
        # so it is NOT a misconception when d<R.
        self.assertIsNone(line_circle_error(problem,step,"b16"))
        step="Em kết luận đường thẳng a là tiếp tuyến."
        self.assertEqual(line_circle_error(problem,step,"b16"),LESS)


if __name__=="__main__":
    unittest.main()
