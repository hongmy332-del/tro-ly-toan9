"""Regression: explicit arc-length problems must route to B15, not B14."""
import unittest

from circle_curriculum import guess_lesson


class LessonAutoRoutingTests(unittest.TestCase):
    def test_example_arc_length_minor_arc_routes_b15(self):
        text=(
            "Cho đường tròn (O; 6 cm), cung nhỏ AB có số đo 60 độ. "
            "Tính độ dài cung nhỏ AB."
        )
        self.assertEqual(guess_lesson(text)[0], "b15")

    def test_arc_length_variants_route_b15(self):
        for question in (
            "Tính độ dài cung AB khi bán kính bằng 6 cm, góc ở tâm 60°.",
            "Hãy tính chiều dài cung nhỏ AB của đường tròn bán kính 6 cm.",
            "Tìm độ dài cung lớn AB khi R = 5 cm.",
            "Xác định độ dài cung tròn khi góc ở tâm là 90 độ.",
        ):
            with self.subTest(text=question):
                self.assertEqual(guess_lesson(question)[0], "b15")

    def test_b14_measure_of_arc_not_misrouted_to_b15(self):
        for question in (
            "Cho cung nhỏ AB có số đo 60 độ. Tính số đo cung lớn AB.",
            "Cho đường tròn (O), dây AB và cung nhỏ AB. So sánh cung lớn và cung nhỏ.",
        ):
            with self.subTest(text=question):
                self.assertEqual(guess_lesson(question)[0], "b14")

    def test_explicit_selected_lesson_still_wins(self):
        text="Tính độ dài cung nhỏ AB khi góc ở tâm 60 độ."
        self.assertEqual(guess_lesson(text,selected="b14"),("b14",99))

    def test_other_lesson_type_unchanged(self):
        cases=(
            ("Cho đường tròn (O; 5 cm), OM = 3 cm. Điểm M ở trong hay ngoài?", "b13"),
            ("Cho hai đường tròn đồng tâm, bán kính 10 cm và 6 cm. Tính diện tích hình vành khuyên.", "b15"),
            ("Cho đường tròn (O), đường thẳng a là tiếp tuyến tại A. Chứng minh OA vuông góc a.", "b16"),
            ("Cho hai đường tròn (O) và (O') tiếp xúc ngoài. So sánh OO' với tổng bán kính.", "b17"),
        )
        for problem, expected in cases:
            with self.subTest(problem=problem):
                self.assertEqual(guess_lesson(problem)[0],expected)


if __name__ == "__main__":
    unittest.main()
