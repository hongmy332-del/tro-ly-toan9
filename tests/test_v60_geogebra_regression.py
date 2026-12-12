import unittest
from geometry_diagram_v57 import match_diagram
from geometry_geogebra_v60 import construction_options, commands, render_geogebra
from circle_tutor import _t2_check_b17

class TestV60(unittest.TestCase):
    def test_tangent_kt03(self):
        p="Cho đường tròn (O; 5 cm) và điểm A nằm ngoài đường tròn sao cho OA = 13 cm. Qua A kẻ tiếp tuyến AB với đường tròn (O), trong đó B là tiếp điểm. Tính độ dài AB."
        spec=next(iter(construction_options(p).values()))
        self.assertEqual(spec, {"kind":"tangent","R":5,"d":13})
        self.assertIn("s=Segment(A,B)",commands(spec))
        self.assertIn("deployggb.js", render_geogebra(spec))
        self.assertNotIn(p, render_geogebra(spec))
    def test_sector_kt06(self):
        p="Cho đường tròn (O; 6 cm) và cung AB có số đo 120°. Tính độ dài cung AB và diện tích hình quạt tròn OAB."
        spec=next(iter(construction_options(p).values()))
        self.assertEqual(spec, {"kind":"sector","R":6,"angle":120})
        self.assertIn("w=CircularSector(O,A,B)",commands(spec))
    def test_two_figures_kt04(self):
        p="Cho hai đường tròn (O; 6 cm) và (O'; 3 cm), biết OO' = 9 cm. a) Xác định vị trí tương đối của hai đường tròn. b) Tính diện tích hình vành khuyên giới hạn bởi hai đường tròn đồng tâm có bán kính lần lượt bằng bán kính của hai đường tròn đã cho."
        options=construction_options(p,match_diagram(p,["b15","b17"]))
        self.assertEqual({v["kind"] for v in options.values()},{"two_circles","annulus"})
    def test_missing_or_conflicting_data(self):
        self.assertEqual(construction_options("Cho đường tròn (O; 5 cm) và điểm A nằm ngoài đường tròn. Qua A kẻ tiếp tuyến AB, B là tiếp điểm."),{})
        self.assertEqual(construction_options("Cho đường tròn (O; 6 cm) và cung AB có số đo 120°. Cung AB có số đo 90°. Tính diện tích hình quạt."),{})
    def test_kt05_first_wrong_claim(self):
        p="Cho hai đường tròn (O; 8 cm) và (O'; 3 cm), biết OO' = 5 cm. Xác định vị trí tương đối của hai đường tròn."
        step="Em tính được R − r = 8 − 3 = 5 cm. Vì OO' = R − r nên em kết luận hai đường tròn tiếp xúc ngoài. Em làm đúng chưa ạ?"
        reply=_t2_check_b17(p,step)
        self.assertIsNotNone(reply)
        self.assertIn("chưa phù hợp",reply)
        self.assertNotIn("là: Tiếp xúc trong",reply)

    def test_graphics_view_and_equal_scale_guard(self):
        from geometry_geogebra_v60 import drawing_bounds
        spec={"kind":"tangent","R":5,"d":13}
        self.assertEqual(drawing_bounds(spec),[-5,13,-5,5])
        html=render_geogebra(spec)
        self.assertIn("perspective:'G'",html)
        self.assertIn("getViewProperties(1)",html)
        self.assertIn("Math.abs(sx/sy-1)<0.02",html)
        self.assertIn("Đưa hình về đúng tỉ lệ",html)
        self.assertEqual(drawing_bounds({"kind":"two_circles","R":3,"r":8,"d":1}),[-7,9,-8,8])

    def test_given_labels_ggb02_and_ggb01(self):
        from geometry_geogebra_v60 import given_annotations, given_summary
        spec={"kind":"sector","R":6,"angle":120}
        labels=given_annotations(spec)
        self.assertTrue(any('Text("6 cm"' in cmd for cmd in labels))
        self.assertTrue(any('Text("120°"' in cmd for cmd in labels))
        self.assertIn("a1=CircularArc(O,A,B)",labels)
        self.assertNotIn("4π",given_summary(spec))
        self.assertNotIn("12π",given_summary(spec))
        html=render_geogebra(spec)
        self.assertIn('id="givens"',html)
        self.assertIn("annotationsOK",html)
        self.assertNotIn("ANNOTATIONS",html)
        self.assertNotIn("GIVENS",html)
        tangent={"kind":"tangent","R":5,"d":13}
        self.assertIn("OA = 13 cm",given_summary(tangent))
        self.assertTrue(any("R = 5 cm" in cmd for cmd in given_annotations(tangent)))
        self.assertNotIn("AB = 12",given_summary(tangent))

    def test_ggb03_annulus_only_one_center(self):
        from geometry_geogebra_v60 import given_annotations, given_summary
        p="Cho hai đường tròn đồng tâm O có bán kính lần lượt là 6 cm và 3 cm. Tính diện tích hình vành khuyên tạo bởi hai đường tròn đó."
        options=construction_options(p,match_diagram(p,["b15"]))
        self.assertEqual(list(options.values()),[{"kind":"annulus","R":6,"r":3}])
        spec=next(iter(options.values()))
        self.assertNotIn("P=", " ".join(commands(spec)))
        self.assertIn("e=Circle(O,3)",commands(spec))
        self.assertIn("f=Circle(O,3)",commands(spec))
        self.assertTrue(any('Text("6 cm"' in cmd for cmd in given_annotations(spec)))
        self.assertTrue(any('Text("3 cm"' in cmd for cmd in given_annotations(spec)))
        self.assertNotIn("27",given_summary(spec))
        self.assertIn("api.setFilling('e',1)",render_geogebra(spec))

    def test_ggb03_renderer_exclusion(self):
        import ast
        from pathlib import Path
        source=(Path(__file__).resolve().parents[1]/"streamlit_app.py").read_text(encoding="utf-8")
        tree=ast.parse(source)
        legacy=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=="render_diagram"]
        self.assertTrue(legacy)
        guarded=[node for node in ast.walk(tree) if isinstance(node,ast.If) and isinstance(node.test,ast.UnaryOp) and isinstance(node.test.op,ast.Not) and isinstance(node.test.operand,ast.Name) and node.test.operand.id=="ggb_enabled"]
        self.assertTrue(any(call in list(ast.walk(block)) for block in guarded for call in legacy))

    def test_ggb04_center_segment_and_given_radii(self):
        from geometry_geogebra_v60 import given_annotations
        for R,r,d in [(6,4,7),(6,3,9),(8,3,5),(6,3,12),(8,3,2)]:
            with self.subTest(R=R,r=r,d=d):
                spec={"kind":"two_circles","R":R,"r":r,"d":d}
                labels=given_annotations(spec)
                self.assertIn("q3=Segment(O,P)",labels)
                for name,value in [("t1",R),("t2",r),("t3",d)]:
                    self.assertTrue(any(cmd.startswith(f'{name}=Text("{value} cm"') for cmd in labels))
                self.assertIn("api.setLineStyle(name,1)",render_geogebra(spec))
        concentric={"kind":"two_circles","R":6,"r":3,"d":0}
        self.assertNotIn("q3=Segment(O,P)",given_annotations(concentric))

if __name__=="__main__":
    unittest.main()
