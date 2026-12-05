"""V5.8 numeric B15/B16 figure regression: mathematical givens, stages, safety.

The tests check generated SVG's geometry parameters and safe rejection.
They do not validate every possible unstructured Vietnamese exercise.
"""
import re
import unittest
from math import isclose

from geometry_diagram_v57 import match_diagram, render_diagram


B15 = (
    "Cho hình quạt tròn có bán kính 6 cm, góc ở tâm 90°. "
    "Tính diện tích hình quạt tròn."
)
B16 = (
    "Cho đường tròn (O; 5 cm) và đường thẳng a cách tâm O "
    "một khoảng bằng 3 cm. Xác định vị trí tương đối."
)


class NumericDiagramsV58(unittest.TestCase):
    def test_b15_screenshot_problem_resolves_without_topic_metadata(self):
        for related in (None, [], ["b15"]):
            with self.subTest(related=related):
                spec = match_diagram(B15, related)
                self.assertIsNotNone(spec)
                self.assertEqual(spec["kind"], "sector")
                self.assertEqual(spec["R"], 6.0)
                self.assertEqual(spec["angle"], 90.0)
                self.assertTrue(spec["exact_given"])
                svg = render_diagram(spec)
                self.assertIn("90°", svg)
                self.assertIn('fill="#dbeafe"', svg)
                self.assertIn("<path ", svg)
                self.assertNotIn("9π", svg)
                self.assertNotIn("đáp số", svg)

    def test_b15_three_stages_show_only_given_geometry(self):
        spec = match_diagram(B15, ["b15"])
        self.assertNotIn("<path ", render_diagram(spec, 0))
        self.assertNotIn('fill="#dbeafe"', render_diagram(spec, 1))
        self.assertIn('fill="#dbeafe"', render_diagram(spec, 2))
        with self.assertRaises(ValueError):
            render_diagram(spec, 3)

    def test_b15_full_circle_angle_and_small_sector(self):
        s360 = match_diagram(
            "Hình quạt tròn bán kính R=3 cm, góc ở tâm 360°.", ["b15"]
        )
        self.assertEqual(s360["angle"], 360)
        self.assertIn('fill="#dbeafe"', render_diagram(s360))
        s60 = match_diagram(
            "Cho hình quạt tròn bán kính 4 cm và góc ở tâm 60°.", ["b15"]
        )
        self.assertEqual(s60["angle"], 60)
        self.assertIn("60°", render_diagram(s60))

    def test_b15_missing_invalid_or_conflicting_data_does_not_draw(self):
        for problem in (
            "Hình quạt tròn bán kính 6 cm, tìm diện tích.",
            "Hình quạt tròn góc ở tâm 90°, tìm diện tích.",
            "Hình quạt tròn bán kính 6 cm, góc ở tâm 400°.",
            "Hình quạt tròn R=6 cm, bán kính 5 cm, góc ở tâm 90°.",
            "Hình quạt tròn bán kính 6 cm, góc ở tâm 90°, n=60°.",
        ):
            with self.subTest(problem=problem):
                self.assertIsNone(match_diagram(problem, ["b15"]))

    def test_b16_screenshot_distance_ratio_and_appearance(self):
        spec = match_diagram(B16, [])
        self.assertEqual(spec["kind"], "line_circle")
        self.assertEqual((spec["R"], spec["d"]), (5.0, 3.0))
        self.assertTrue(spec["exact_given"])
        svg = render_diagram(spec)
        circle = re.search(
            r'<circle cx="([0-9.]+)" cy="[0-9.]+" r="([0-9.]+)"',
            svg,
        )
        self.assertIsNotNone(circle)
        center, radius = map(float, circle.groups())
        vertical = re.search(
            r'<line x1="([0-9.]+)" y1="30.00" x2="[0-9.]+" y2="300.00"',
            svg,
        )
        self.assertIsNotNone(vertical)
        distance = float(vertical.group(1)) - center
        self.assertTrue(isclose(distance/radius, 3/5, rel_tol=0.001))
        self.assertIn(">a</text>", svg)
        self.assertIn(">H</text>", svg)
        self.assertNotIn("cắt nhau", svg)
        self.assertNotIn("tiếp xúc", svg)

    def test_b16_three_geometric_cases_and_exact_distance(self):
        for d in (0, 3, 5, 7):
            with self.subTest(d=d):
                spec = match_diagram(
                    f"Cho đường tròn (O; 5 cm) và đường thẳng a "
                    f"cách tâm O một khoảng bằng {d} cm.", ["b16"]
                )
                self.assertEqual((spec["R"], spec["d"]), (5.0, float(d)))
                self.assertNotIn(">a</text>", render_diagram(spec, 0))
                self.assertIn(">a</text>", render_diagram(spec, 1))
                self.assertIn(">H</text>", render_diagram(spec, 2))

    def test_b16_missing_conflicting_measurements_rejected(self):
        for problem in (
            "Cho đường tròn (O; 5 cm) và đường thẳng a.",
            "Cho đường tròn (O) và đường thẳng a cách tâm O một khoảng 3 cm.",
            "Cho đường tròn (O; 5 cm), R=6 cm và đường thẳng a cách tâm O bằng 3 cm.",
            "Cho đường tròn (O; 5 cm) và đường thẳng a cách tâm O bằng 3 cm, h=4 cm.",
        ):
            with self.subTest(problem=problem):
                self.assertIsNone(match_diagram(problem, ["b16"]))

    def test_old_b13_b14_b17_diagrams_stay_supported(self):
        self.assertEqual(match_diagram(
            "Cho đường tròn (O; 5 cm), điểm M có OM=3 cm.", ["b13"]
        )["kind"], "point_circle")
        self.assertEqual(match_diagram(
            "Cho đường tròn (O), dây AB, H là trung điểm AB.", ["b14"]
        )["kind"], "ab_mid")
        self.assertEqual(match_diagram(
            "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), OO'=7 cm.", ["b17"]
        )["kind"], "two_circles")


if __name__ == "__main__":
    unittest.main()
