"""Check exact versus conceptual sketches; no invented measurements."""
import unittest

from drawing_support import drawing_for_problem


class DrawingSupportTests(unittest.TestCase):
    def test_named_circle_problem_is_exact(self):
        s = drawing_for_problem(
            "Cho hai đường tròn (O; 5 cm) và (O′; 3 cm), biết OO′ = 7 cm. Xét vị trí.",
            "b17",
        )
        self.assertTrue(s.exact)
        self.assertIn("OO′ = 7 cm", s.html)
        self.assertEqual(len(s.steps), 3)
        self.assertNotIn("tiếp xúc ngoài", s.caption.lower())

    def test_symbolic_radii_and_distance(self):
        s = drawing_for_problem(
            "Hai đường tròn có R = 5 cm, r = 3 cm, d = 2 cm.", "b17"
        )
        self.assertTrue(s.exact)
        self.assertIn("R = 5 cm", s.html)
        self.assertIn("r = 3 cm", s.html)

    def test_textual_pair(self):
        s = drawing_for_problem(
            "Hai đường tròn có bán kính 4 cm và 3 cm, d = 7 cm.", "b17"
        )
        self.assertTrue(s.exact)

    def test_concentric_pair(self):
        s = drawing_for_problem(
            "Hai đường tròn có cùng tâm, bán kính lần lượt 4 cm và 6 cm.",
            "b17",
        )
        self.assertTrue(s.exact)
        self.assertIn("O = O′", s.html)

    def test_variable_distance_never_assumed(self):
        s = drawing_for_problem(
            "Hai đường tròn có R=6 cm, r=2 cm, d là số nguyên dương.",
            "b17",
        )
        self.assertFalse(s.exact)
        self.assertIn("KHÔNG phải", s.caption)

    def test_unknown_problem_uses_labelled_concept(self):
        s = drawing_for_problem(
            "Chứng minh đường thẳng a là tiếp tuyến của đường tròn O.",
            "b16",
        )
        self.assertFalse(s.exact)
        self.assertIn("Sơ đồ kiến thức tham khảo", s.caption)

    def test_arbitrary_text_is_not_injected_into_svg(self):
        s = drawing_for_problem(
            '<script>alert("X")</script> Hai đường tròn R=5 r=3 d=7',
            "b17",
        )
        self.assertTrue(s.exact)
        self.assertNotIn("<script>", s.html)


if __name__ == "__main__":
    unittest.main()
