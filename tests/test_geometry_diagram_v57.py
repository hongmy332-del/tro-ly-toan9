"""V5.7 explicit-given diagram and no-premature-conclusion regression."""
import unittest
from math import sqrt
from geometry_diagram_v57 import match_diagram,render_diagram

PROBLEM=("Cho đường tròn (O), dây PQ không đi qua tâm. "
         "I là trung điểm của dây PQ. Tiếp tuyến tại P cắt đường thẳng OI ở M. "
         "Chứng minh MQ cũng là tiếp tuyến của đường tròn (O).")
class DrawingTests(unittest.TestCase):
    def test_b14_b16_geometry_and_no_answer_marks(self):
        s=match_diagram(PROBLEM,["b14","b16"])
        self.assertEqual(s["kind"],"pq")
        r,d=125.0,85.0
        off=sqrt(r*r-d*d)
        self.assertAlmostEqual(d*off+(-off)*d,0.0)
        drawing=render_diagram(s)
        for mark in (">O<",">P<",">Q<",">I<",">M<",'stroke-dasharray='):
            self.assertIn(mark,drawing)
        for false in ("90°","MP = MQ","MQ ⟂ OQ","đã chứng minh"):
            self.assertNotIn(false,drawing)
    def test_scaffold_stages(self):
        s=match_diagram(PROBLEM,["b14","b16"])
        a=render_diagram(s,0)
        self.assertNotIn(">P<",a)
        b=render_diagram(s,2)
        self.assertIn(">I<",b)
        self.assertNotIn(">M<",b)
        c=render_diagram(s,4,True)
        self.assertGreater(c.count('stroke-dasharray='),1)
    def test_no_invented_geometry_for_unknown(self):
        self.assertIsNone(match_diagram("Cho đường tròn, điểm A nằm ngoài, chứng minh tiếp tuyến",["b16"]))
        self.assertIsNone(match_diagram("Hai đường tròn (O) và (O') chưa cho bán kính và khoảng cách",["b17"]))
        self.assertIsNone(match_diagram("",[]))
    def test_b13_point_cannot_invent_distance(self):
        p="Cho đường tròn (O; 5 cm), điểm M có OM = 7 cm. Xét vị trí điểm M."
        spec=match_diagram(p,["b13"])
        self.assertEqual(spec["kind"],"point_circle")
        self.assertEqual(spec["R"],5)
        self.assertEqual(spec["om"],7)
        self.assertIn(">M<",render_diagram(spec))
        self.assertIsNone(match_diagram("Cho đường tròn (O), điểm M.",["b13"]))

    def test_b15_annulus_correct_radii(self):
        spec=match_diagram("Hình vành khuyên có R=8 cm, r=3 cm.",["b15"])
        self.assertEqual(spec["kind"],"annulus")
        self.assertEqual((spec["R"],spec["r"]),(8,3))
        self.assertEqual(render_diagram(spec,0).count('stroke="#2675aa"'),1)
        self.assertEqual(render_diagram(spec,1).count('stroke="#2675aa"'),2)
        self.assertIsNone(match_diagram("Hình vành khuyên R=3 cm, r=8 cm.",["b15"]))

    def test_b17_two_circles_numerical_positions(self):
        spec=match_diagram("Cho hai đường tròn với R=5 cm, r=3 cm, d=7 cm.",["b17"])
        self.assertEqual(spec["kind"],"two_circles")
        self.assertEqual((spec["R"],spec["r"],spec["d"]),(5,3,7))
        image=render_diagram(spec)
        self.assertEqual(image.count('stroke="#2675aa"'),2)
        self.assertIn(">O′<",image)
        self.assertIsNone(match_diagram("Cho hai đường tròn R=5 cm, r=3 cm.",["b17"]))
        self.assertIsNone(match_diagram("Cho hai đường tròn R=5, R=6, r=3, d=4.",["b17"]))

    def test_b17_named_circles_use_actual_problem_measurements(self):
        problem="Cho hai đường tròn (O; 5 cm) và (O′; 3 cm), biết OO′ = 7 cm."
        spec=match_diagram(problem,["b17"])
        self.assertIsNotNone(spec)
        self.assertEqual(spec["kind"],"two_circles")
        self.assertEqual((spec["R"],spec["r"],spec["d"]),(5,3,7))
        self.assertIn(">O′<",render_diagram(spec))

    def test_screenshot_20261205_exact_input_without_lesson_metadata(self):
        # Hình bị bỏ qua trong bản triển khai dù có đủ R, r, OO'.
        problem=("Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), "
                 "biết OO' = 7 cm. Xác định vị trí tương đối của hai đường tròn.")
        for related in ([], None, ["b17"]):
            with self.subTest(related=related):
                spec=match_diagram(problem,related)
                self.assertIsNotNone(spec)
                self.assertEqual(spec["kind"],"two_circles")
                self.assertEqual((spec["R"],spec["r"],spec["d"]),(5,3,7))
                self.assertIn(">O′<",render_diagram(spec))

    def test_screenshot_problem_routes_to_b17(self):
        from interlesson_router_v56 import detect_linked_lessons
        problem=("Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), "
                 "biết OO' = 7 cm. Xác định vị trí tương đối của hai đường tròn.")
        route=detect_linked_lessons(problem)
        self.assertIn("b17",route["lessons"])

    def test_b17_worded_radius_pair(self):
        spec=match_diagram(
            "Hai đường tròn có bán kính 4 cm và 3 cm, d = 7 cm.",
            ["b17"])
        self.assertEqual((spec["R"],spec["r"],spec["d"]),(4,3,7))

    def test_b17_concentric_without_explicit_center_distance(self):
        spec=match_diagram(
            "Hai đường tròn có cùng tâm, bán kính lần lượt 4 cm và 6 cm.",
            ["b17"])
        self.assertEqual((spec["R"],spec["r"],spec["d"]),(4,6,0))

    def test_b17_rejects_conflicting_and_missing_data(self):
        self.assertIsNone(match_diagram(
            "Hai đường tròn (O; 5 cm) và (O′; 3 cm), R = 4 cm, OO′ = 7 cm.",
            ["b17"]))
        self.assertIsNone(match_diagram(
            "Hai đường tròn (O; 5 cm) và (O′; 3 cm), d là số nguyên dương.",
            ["b17"]))

    def test_problem_panel_precedes_diagram_and_chat_on_mobile(self):
        from pathlib import Path
        app=Path(__file__).resolve().parents[1].joinpath("streamlit_app.py").read_text(
            encoding="utf-8")
        self.assertIn('support_col, chat_col = st.columns([1.25, 1.85]',app)
        self.assertLess(app.index('panel_title("📄 Đề bài đang học", anchor="v74-problem")'),
                        app.index('panel_title("Hình vẽ hỗ trợ", tone="purple")'))
        self.assertNotIn('with st.expander("📄 Đề bài đang học"',app)

    def test_simple_lesson_templates(self):
        a=match_diagram("Cho đường tròn (O), dây AB và H là trung điểm AB",["b14"])
        self.assertEqual(a["kind"],"ab_mid")
        self.assertIn(">H<",render_diagram(a))
        b=match_diagram("Cho đường tròn (O), kẻ tiếp tuyến tại A.",["b16"])
        self.assertEqual(b["kind"],"tangent")
        self.assertIn(">A<",render_diagram(b))
        with self.assertRaises(ValueError):
            render_diagram(b,20)
if __name__=="__main__":
    unittest.main()
