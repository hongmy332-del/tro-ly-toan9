"""Regression for two real classroom input reports and controlled variants."""
import math
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from geometry_geogebra_v60 import construction_options, commands, render_geogebra
from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
from geometry_natural_v763 import render_natural_static, natural_options

ANGLE = ("Cho góc xOy với đường phân giác Ot và điểm A trên cạnh Ox, điểm B trên cạnh Oy sao cho OA = OB. "
         "Đường thẳng qua A và vuông góc với Ox cắt Ot tại M. "
         "Chứng minh rằng OA và OB là hai tiếp tuyến cắt nhau của đường tròn (M; MA).")
TRIANGLE = ("Cho đường tròn (O) đi qua ba đỉnh A, B và C của một tam giác cân tại A, "
            "Chứng minh rằng đường thẳng đi qua A và song song với BC là một tiếp tuyến của (O).")

def vec(a,b): return (b[0]-a[0],b[1]-a[1])
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return a[0]*b[1]-a[1]*b[0]

class NaturalGeometry(unittest.TestCase):
    def spec(self, p):
        options=construction_options(p)
        self.assertEqual(len(options),1,p)
        spec=next(iter(options.values()))
        self.assertEqual(spec,verified_local_geometry(p))
        self.assertFalse(spec["review_required"])
        self.assertTrue(spec["illustrative"])
        self.assertTrue(spec["illustrative_dimensions"])
        self.assertTrue(commands(spec))
        self.assertNotIn(p,render_geogebra(spec))
        root=ET.fromstring(render_natural_static(spec))
        self.assertTrue(root.tag.endswith("svg"))
        self.assertEqual((root.get("width"), root.get("height")), ("360","300"))
        self.assertGreaterEqual(len(root.findall("{http://www.w3.org/2000/svg}circle")), 5)
        self.assertTrue(root.findall("{http://www.w3.org/2000/svg}line"))
        self.assertNotIn("http",render_natural_static(spec).replace("http://www.w3.org/2000/svg",""))
        self.assertNotIn("<script",render_natural_static(spec))
        self.assertNotIn("cm",render_natural_static(spec))
        return spec

    def angle_geometry(self,p,o,a,b,m):
        spec=self.spec(p)
        self.assertEqual(spec["natural_family"],"bisector_perpendicular")
        P=spec["points"]
        self.assertEqual(set(P),{o,a,b,m})
        OA,OB,OM,AM=vec(P[o],P[a]),vec(P[o],P[b]),vec(P[o],P[m]),vec(P[a],P[m])
        self.assertAlmostEqual(math.hypot(*OA),math.hypot(*OB))
        self.assertAlmostEqual(dot(OA,OM),dot(OB,OM))
        self.assertAlmostEqual(dot(OA,AM),0.)
        self.assertGreater(math.hypot(*OM),0)
        self.assertEqual(spec["right_angles"],[(o,a,m)])
        self.assertEqual(spec["equal_segments"],[[(o,a),(o,b)]])
        self.assertEqual(spec["circles"][0][0],m)
        self.assertAlmostEqual(spec["circles"][0][1],math.dist(P[a],P[m]))
        self.assertEqual(len(spec["display_segments"]),3)
        self.assertNotIn((m,b),spec["segments"])
        self.assertNotIn((b,m),spec["segments"])
        self.assertEqual(len(spec["display_lines"]),1)
        self.assertEqual(len(spec["annotations"]),3)

    def triangle_geometry(self,p,o,a,b,c):
        spec=self.spec(p)
        self.assertEqual(spec["natural_family"],"isosceles_inscribed")
        P=spec["points"]
        self.assertEqual(set(P),{o,a,b,c})
        R=spec["circles"][0][1]
        for z in (a,b,c):
            self.assertAlmostEqual(math.dist(P[o],P[z]),R)
        self.assertAlmostEqual(math.dist(P[a],P[b]),math.dist(P[a],P[c]))
        self.assertNotAlmostEqual(math.dist(P[a],P[b]),math.dist(P[b],P[c]))
        Q,S=spec["display_lines"][0]
        self.assertAlmostEqual(cross(vec(Q,S),vec(P[b],P[c])),0)
        self.assertAlmostEqual(cross(vec(Q,S),vec(Q,P[a])),0)
        self.assertEqual(spec["right_angles"],[])
        self.assertEqual(spec["equal_segments"],[[(a,b),(a,c)]])
        self.assertEqual({frozenset(s) for s in spec["segments"]},
                         {frozenset(s) for s in [(a,b),(b,c),(c,a)]})
        self.assertEqual(spec["annotations"],[])

    def test_two_classroom_reports(self):
        self.angle_geometry(ANGLE,"O","A","B","M")
        self.triangle_geometry(TRIANGLE,"O","A","B","C")

    def test_bisector_variants(self):
        count=0
        for x,o,y,t,a,b,m in [("x","O","y","t","A","B","M"),("u","K","v","w","P","Q","N"),("p","I","q","r","D","E","F")]:
            for head in (f"Cho góc {x}{o}{y} với đường phân giác {o}{t} và điểm",f"Cho góc {x}{o}{y} có tia phân giác {o}{t}. Lấy điểm"):
                for sep in (". ","; ",", "):
                    for perp in ("vuông góc với","⊥"):
                        p=(f"{head} {a} nằm trên tia {o}{x}, điểm {b} thuộc tia {o}{y} sao cho {o}{a}={o}{b}"+sep+
                           f"Đường thẳng đi qua {a} và {perp} {o}{x} cắt {o}{t} tại {m}"+sep+
                           f"Hãy chứng minh rằng {o}{a} và {o}{b} là hai tiếp tuyến của đường tròn ({m}; {m}{a}).")
                        with self.subTest(p=p):
                            self.angle_geometry(p,o,a,b,m)
                        count+=1
        self.assertEqual(count,36)

    def test_triangle_variants(self):
        count=0
        for o,a,b,c in [("O","A","B","C"),("I","M","N","P"),("K","D","E","F")]:
            for head in (f"Cho đường tròn ({o}) đi qua ba đỉnh {a}, {b} và {c} của tam giác cân tại {a}",
                         f"Cho tam giác {a}{b}{c} cân tại {a} nội tiếp đường tròn ({o})"):
                for sep in (". ",", ","; "):
                    for parallel in ("song song với","∥"):
                        p=(head+sep+f"Chứng minh đường thẳng qua {a} và {parallel} {b}{c} là tiếp tuyến của đường tròn ({o}).")
                        with self.subTest(p=p):
                            self.triangle_geometry(p,o,a,b,c)
                        count+=1
        self.assertEqual(count,36)

    def test_reject_unknown_or_inconsistent(self):
        invalid=[
            ANGLE.replace("OA = OB","OA = 2OB"),
            ANGLE.replace("OA = OB","OA không bằng OB"),
            ANGLE.replace("cắt Ot tại M","cắt Oy tại M"),
            ANGLE.replace("cắt Ot tại M","cắt Ot tại B"),
            ANGLE.replace("vuông góc với Ox","song song với Ox"),
            ANGLE.replace("(M; MA)","(M; OA)"),
            ANGLE.replace("điểm B trên cạnh Oy","điểm B trên cạnh Ox"),
            ANGLE.replace("đường phân giác Ot","đường phân giác Oy"),
            ANGLE.replace("Chứng minh rằng","Biết OA = 3 cm và OB = 4 cm. Chứng minh rằng"),
            TRIANGLE.replace("cân tại A","cân tại B"),
            TRIANGLE.replace("cân tại A","không cân tại A"),
            TRIANGLE.replace("song song với BC","song song với AB"),
            TRIANGLE.replace("ba đỉnh A, B và C","ba đỉnh A, B và B"),
            TRIANGLE.replace("của (O)","của (I)"),
            TRIANGLE.replace("Chứng minh rằng","Biết AB = 3 cm, AC = 4 cm. Chứng minh rằng"),
            ANGLE+" Thêm một đường cao.",
            TRIANGLE+" B, C và O thẳng hàng.",
            TRIANGLE+" <script>alert(1)</script>",
        ]
        for p in invalid:
            with self.subTest(p=p):
                self.assertEqual(natural_options(p),{})
                self.assertEqual(construction_options(p),{})
                with self.assertRaises(GeometryPlanError):
                    verified_local_geometry(p)

    def test_normalize_existing_family_no_changed_measurement(self):
        for o,R,d in [("O","5",3),("K","6,5",7),("I","4",0)]:
            for desc in (f"tâm {o} bán kính {R} cm",f"({o}) có bán kính R = {R}cm"):
                p=f"Cho đường tròn {desc} và đường thẳng d cách {o} {d} cm. Hãy xác định vị trí tương đối của đường thẳng d và đường tròn."
                opts=construction_options(p)
                self.assertEqual(len(opts),1,p)
                spec=next(iter(opts.values()))
                self.assertEqual(spec,verified_local_geometry(p))
                self.assertAlmostEqual(spec["R"],float(R.replace(",",".")))
                self.assertAlmostEqual(spec["display_lines"][0][0][1],d)
                self.assertTrue(spec["normalized_wording"])
                self.assertEqual(construction_options(p+" Đường thẳng d còn đi qua điểm H."),{})

    def test_ui_wiring(self):
        src=(Path(__file__).resolve().parents[1]/"streamlit_app.py").read_text()
        self.assertIn("if natural_static_spec:",src)
        self.assertIn("if not ggb_enabled:",src)
        self.assertIn("render_natural_static(natural_static_spec)",src)
        self.assertIn("Hình tĩnh dự phòng",src)

class NaturalGeometryStudentUI(unittest.TestCase):
    def test_both_classroom_problems_without_external_services(self):
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest
        root=Path(__file__).resolve().parents[1]
        for p in (ANGLE,TRIANGLE):
            with self.subTest(p=p), TemporaryDirectory() as td, patch.dict("os.environ",{
                "DATABASE_PATH":str(Path(td)/"synthetic.db"),
                "ADMIN_PASSWORD":"synthetic-v763",
                "ENABLE_GEMINI_FOR_STUDENTS":"false",
                "ALLOW_LEGACY_RAW_PILOT_STORAGE":"false",
                "GITHUB_TEST_REPORT_TOKEN":"",
            }), patch("circle_tutor.generate_with_legacy_replacement",
                      side_effect=AssertionError("No live Gemini")) as model, patch(
                "geometry_natural_v763.render_natural_static", wraps=render_natural_static
            ) as renderer:
                app=AppTest.from_file(str(root/"streamlit_app.py"),default_timeout=45).run()
                self.assertEqual(len(app.exception),0,str(app.exception))
                app.button(key="goto_circle_tutor").click().run()
                app.text_area(key="topic_problem").set_value(p)
                next(b for b in app.button if "Bắt đầu trao đổi" in b.label).click().run()
                self.assertEqual(len(app.exception),0,str(app.exception))
                ggb=next(c for c in app.checkbox if "Bật GeoGebra" in c.label)
                self.assertFalse(ggb.value)
                self.assertTrue(renderer.called)
                self.assertTrue(any("Hình theo giả thiết; kích thước" in c.value for c in app.caption))
                self.assertFalse(app.session_state.circle_chat["lesson_completed"])
                self.assertFalse(app.session_state.circle_chat["session_closed"])
                self.assertTrue(app.chat_input)
                ggb.check().run()
                self.assertEqual(len(app.exception),0,str(app.exception))
                self.assertTrue(any("Hình tĩnh dự phòng" in e.label for e in app.expander))
                model.assert_not_called()


if __name__=="__main__":unittest.main()
