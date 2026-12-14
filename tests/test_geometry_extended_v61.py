"""V6.1 quality gate: 200 parameterized, mathematically checked cases.
Legacy pedagogy and GeoGebra regression suites remain separate and mandatory.
"""
import math
import re
import shutil
import subprocess
import unittest
from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
from geometry_geogebra_v60 import commands, construction_options, drawing_bounds, measurement_layout_geometry, render_geogebra
from geometry_extended_v61 import circle_relation, geometry_for_part, requested_geometry_part

RADII=[(6,3),(8,3),(9,4),(10,2),(7,5)]
NAMES=[("K","I"),("H","N")]

def circles(o,p,R,r,d):
    return f"Cho hai đường tròn ({o}; {R} cm) và ({p}; {r} cm). Biết {o}{p} = {d} cm."

def polygon_area(poly):
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))/2

class TestGeometryExtendedV61(unittest.TestCase):
    def check_spec(self,spec):
        self.assertFalse(spec["review_required"])
        self.assertEqual(spec["kind"],"structured")
        pts=spec["points"]
        bounds=drawing_bounds(spec)
        self.assertTrue(all(math.isfinite(v) for v in bounds))
        for x,y in pts.values():
            self.assertTrue(bounds[0]<=x<=bounds[1] and bounds[2]<=y<=bounds[3])
        self.assertTrue(all(math.isfinite(x) and math.isfinite(y) for x,y in pts.values()))
        geo=measurement_layout_geometry(spec)
        self.assertEqual(len(geo["measurements"]),len(spec["annotations"]))
        return geo

    def test_50_named_two_circle_positions(self):
        for R,r in RADII:
            for d,expected in [(R+r+2,"separate"),(R+r,"external"),(R,"intersect"),(R-r,"internal"),((R-r)/2,"contained")]:
                for o,p in NAMES:
                    with self.subTest(R=R,r=r,d=d,o=o,p=p):
                        problem=circles(o,p,R,r,d)+" Xác định vị trí tương đối của hai đường tròn."
                        # For R,r positive and R>r, d=R is always intersect.
                        self.assertEqual(circle_relation(R,r,d),expected)
                        spec=next(iter(construction_options(problem).values()))
                        geo=self.check_spec(spec)
                        self.assertEqual(set(spec["points"]),{o,p})
                        self.assertEqual(spec["circles"],[(o,R),(p,r)])
                        self.assertAlmostEqual(math.dist(spec["points"][o],spec["points"][p]),d)
                        self.assertEqual([m["text"] for m in geo["measurements"]],[f"{R:g} cm",f"{r:g} cm",f"{d:g} cm"])
                        self.assertIn(f"c2=Circle({p},{r})",commands(spec))
                        self.assertNotIn(expected, spec["details"])

    def test_20_explicit_contact_intersection(self):
        for R,r in RADII:
            for d,relation,extra,points in [
                (R+r,"external","Hai đường tròn tiếp xúc ngoài tại T.",["T"]),
                (R-r,"internal","Hai đường tròn tiếp xúc trong tại T.",["T"]),
                (R,"intersect","Hai đường tròn cắt nhau tại A và B.",["A","B"]),
                (R+r/2,"intersect","Hai đường tròn cắt nhau tại C và D.",["C","D"])]:
                with self.subTest(R=R,r=r,d=d,relation=relation):
                    p=circles("K","I",R,r,d)+" "+extra+" Tính độ dài K"+points[0]+"."
                    spec=verified_local_geometry(p)
                    self.check_spec(spec)
                    for a in points:
                        self.assertAlmostEqual(math.dist(spec["points"][a],spec["points"]["K"]),R)
                        self.assertAlmostEqual(math.dist(spec["points"][a],spec["points"]["I"]),r)
                    self.assertEqual(set(spec["points"]),{"K","I",*points})
                    self.assertEqual(len(spec["annotations"]),3)

    def test_36_point_and_line_positions(self):
        for R in [3,4,5,6,7,8]:
            for d in [R/2,R,R+2]:
                for typ in ["point","line"]:
                    with self.subTest(R=R,d=d,typ=typ):
                        head=f"Cho đường tròn (K; {R} cm). "
                        if typ=="point":
                            p=head+f"Lấy điểm M sao cho KM = {d} cm. Xác định vị trí của điểm M đối với đường tròn (K)."
                        else:
                            p=head+f"Đường thẳng a cách K {d} cm. Xác định vị trí tương đối của đường thẳng a và đường tròn (K)."
                        spec=verified_local_geometry(p)
                        geo=self.check_spec(spec)
                        self.assertEqual([m["text"] for m in geo["measurements"][:2]],[f"{R:g} cm",f"{d:g} cm"])
                        if typ=="point":
                            self.assertAlmostEqual(math.dist(spec["points"]["K"],spec["points"]["M"]),d)
                        else:
                            a,b=spec["display_lines"][0]
                            self.assertAlmostEqual(a[1],d)
                            self.assertAlmostEqual(b[1],d)
                            self.assertTrue(any("=Line(" in c for c in commands(spec)))
                            self.assertEqual(set(spec["points"]),{"K"})

    def test_36_complementary_and_semicircle_cases(self):
        for R in [3,4,5,6,7,8]:
            for given,deg,goal,shade in [
                ("Cung nhỏ AB có số đo 60°.",60,"Tính số đo cung lớn AB.",None),
                ("Cung nhỏ AB có số đo 100°.",100,"Tính diện tích hình quạt tròn ứng với cung lớn AB.",260),
                ("Cung lớn AB có số đo 240°.",240,"Tính số đo cung nhỏ AB.",None),
                ("Cung lớn AB có số đo 270°.",270,"Tính diện tích hình quạt tròn ứng với cung nhỏ AB.",90),
                ("Cung AB có số đo 180°.",180,"Tính độ dài cung AB. Tính diện tích hình quạt tròn KAB.",180),
                ("Góc ở tâm AKB bằng 180°.",180,"Tính diện tích hình quạt tròn KAB.",180)]:
                with self.subTest(R=R,deg=deg,goal=goal):
                    p=f"Cho đường tròn (K; {R} cm). {given} {goal}"
                    spec=verified_local_geometry(p)
                    geo=self.check_spec(spec)
                    a,b=(spec["points"][k] for k in "AB")
                    self.assertAlmostEqual(math.hypot(*a),R)
                    self.assertAlmostEqual(math.hypot(*b),R)
                    self.assertAlmostEqual(sum(x*y for x,y in zip(a,b))/R**2,math.cos(math.radians(deg)))
                    self.assertEqual([m["text"] for m in geo["measurements"] if m["text"].endswith("°")],[f"{deg}°"])
                    if shade is not None:
                        self.assertEqual(len(geo["sector_polygons"]),1)
                        self.assertAlmostEqual(polygon_area(geo["sector_polygons"][0])/(math.pi*R*R),shade/360,delta=.001)
                    else:
                        self.assertFalse(geo["sector_polygons"])

    def test_12_named_annuli(self):
        for R,r in RADII+[(12,7)]:
            for o in ["K","H"]:
                with self.subTest(R=R,r=r,o=o):
                    p=f"Cho hai đường tròn đồng tâm {o} có bán kính lần lượt là {R} cm và {r} cm. Tính diện tích hình vành khuyên tạo bởi hai đường tròn đó."
                    spec=verified_local_geometry(p)
                    geo=self.check_spec(spec)
                    self.assertEqual(set(spec["points"]),{o})
                    self.assertEqual(spec["circles"],[(o,R),(o,r)])
                    self.assertEqual(len(geo["annulus_rings"]),2)
                    self.assertAlmostEqual(math.hypot(*geo["annulus_rings"][0][0]),R)
                    self.assertAlmostEqual(math.hypot(*geo["annulus_rings"][1][0]),r)
                    self.assertEqual([m["text"] for m in geo["measurements"]],[f"{R:g} cm",f"{r:g} cm"])
                    self.assertIn('ring.setAttribute("fill-rule","evenodd")',render_geogebra(spec))

    def test_16_reject_inconsistent_or_unsupported(self):
        good=circles("K","I",6,3,7)
        arc="Cho đường tròn (K; 6 cm). Cung lớn AB có số đo 240°."
        invalid=[
            good+" Hai đường tròn tiếp xúc ngoài tại T. Xác định vị trí tương đối của hai đường tròn.",
            good+" Hai đường tròn tiếp xúc trong tại T. Xác định vị trí tương đối của hai đường tròn.",
            good+" Hai đường tròn cắt nhau tại A và A. Xác định vị trí tương đối của hai đường tròn.",
            good+" Biết KI = 9 cm. Xác định vị trí tương đối của hai đường tròn.",
            good.replace("KI = 7","KH = 7")+" Xác định vị trí tương đối của hai đường tròn.",
            good.replace("KI = 7","KI = 0")+" Xác định vị trí tương đối của hai đường tròn.",
            good.replace("(I; 3 cm)","(I; 0 cm)")+" Xác định vị trí tương đối của hai đường tròn.",
            good+" Tính độ dài KT.",
            arc.replace("240°","120°")+" Tính độ dài cung lớn AB.",
            arc.replace("240°","360°")+" Tính độ dài cung lớn AB.",
            arc.replace("240°","180°")+" Tính độ dài cung lớn AB.",
            arc+" Tính độ dài cung nhỏ AC.",
            arc+" Tính diện tích hình quạt tròn KAB.",
            "Cho đường tròn (K; 6 cm). Cung AB có số đo 180°. Tính độ dài cung nhỏ AB.",
            "Cho đường tròn (K; 6 cm). Đường thẳng a cách H 3 cm. Xác định vị trí tương đối của đường thẳng a và đường tròn (K).",
            "Cho hai đường tròn đồng tâm K có bán kính lần lượt là 6 cm và 6 cm. Tính diện tích hình vành khuyên."
        ]
        self.assertEqual(len(invalid),16)
        for p in invalid:
            with self.subTest(problem=p),self.assertRaises(GeometryPlanError):
                verified_local_geometry(p)

    def test_20_joint_tangent_intersection_proof_cases(self):
        for R in [3,4,5,6,8]:
            for o,m,a,b,h in [("N","M","C","D","H"),("K","P","A","B","I"),("O","M","A","B","H"),("I","Q","C","D","E")]:
                with self.subTest(R=R,o=o,m=m):
                    d=2*R
                    p=f"Cho đường tròn ({o}; {R} cm). Lấy điểm {m} nằm ngoài đường tròn ({o}) sao cho {o}{m} = {d} cm. Từ {m} kẻ hai tiếp tuyến {m}{a}, {m}{b} với đường tròn ({o}), {a} và {b} là các tiếp điểm. Gọi {h} là giao điểm của {o}{m} và {a}{b}. a) Chứng minh {o}{m} vuông góc với {a}{b} tại {h}. b) Tính độ dài {m}{a} và {m}{b}."
                    spec=verified_local_geometry(p)
                    geo=self.check_spec(spec)
                    self.assertEqual(set(spec["points"]),{o,m,a,b,h})
                    self.assertAlmostEqual(spec["points"][h][0],R*R/d)
                    self.assertAlmostEqual(spec["points"][h][1],0)
                    self.assertFalse(geo["right_markers"])
                    self.assertFalse(geo["equal_markers"])
                    self.assertEqual({x["text"] for x in geo["measurements"]},{f"R = {R:g} cm",f"{d:g} cm"})

    def test_10_stage_selection(self):
        for R in [3,4,5,6,8]:
            for typ in ["sector","construction"]:
                with self.subTest(R=R,typ=typ):
                    if typ=="sector":
                        p=f"Cho đường tròn (K; {R} cm). Cung nhỏ AB có số đo 100°. a) Tính diện tích hình quạt tròn KAB. b) Tính diện tích hình quạt tròn ứng với cung lớn AB."
                        spec=verified_local_geometry(p)
                        a=geometry_for_part(p,spec,"a")
                        b=geometry_for_part(p,spec,"b")
                        self.assertEqual(a["points"],b["points"])
                        self.assertEqual(a["sector_highlights"][0][3],100)
                        self.assertEqual(b["sector_highlights"][0][3],260)
                        self.assertEqual(a["annotations"],b["annotations"])
                        self.assertEqual(spec["sector_highlights"][0][3],100)
                    else:
                        p=f"Cho đường tròn (N; {R} cm). Lấy điểm M nằm ngoài đường tròn (N) sao cho NM = {2*R} cm. Từ M kẻ hai tiếp tuyến MC, MD với đường tròn (N), C và D là các tiếp điểm. a) Tính độ dài MC và MD. b) Gọi H là giao điểm của NM và CD. Chứng minh NM vuông góc với CD tại H."
                        spec=verified_local_geometry(p)
                        a=geometry_for_part(p,spec,"a")
                        b=geometry_for_part(p,spec,"b")
                        self.assertNotIn("H",a["points"])
                        self.assertIn("H",b["points"])
                        self.assertEqual(a["points"],{k:v for k,v in b["points"].items() if k!="H"})
                        self.assertFalse(a["right_angles"])
                    self.assertEqual(requested_geometry_part("Em chuyển sang câu b."),"b")
                    self.assertIsNone(requested_geometry_part("Em nghĩ câu b đúng rồi."))

    def test_v611_distance_marker_and_requested_segment(self):
        for R in [3,4,5,6,8]:
            for d in [0,R/2,R,R+2]:
                with self.subTest(R=R,d=d):
                    problem=f"Cho đường tròn (K; {R} cm). Đường thẳng a cách K {d} cm. Xác định vị trí tương đối của đường thẳng a và đường tròn (K)."
                    spec=verified_local_geometry(problem)
                    geo=self.check_spec(spec)
                    self.assertEqual(set(spec["points"]),{"K"})
                    self.assertEqual(len(geo["right_markers"]),int(d>0))
                    if d>0:
                        a,b,c=geo["right_markers"][0]
                        self.assertAlmostEqual(a[0],0)
                        self.assertAlmostEqual(c[1],d)
                        self.assertAlmostEqual(math.dist(a,b),math.dist(b,c))
                        self.assertAlmostEqual((a[0]-b[0])*(c[0]-b[0])+(a[1]-b[1])*(c[1]-b[1]),0)
        for R,r in RADII:
            p=circles("K","I",R,r,R)+" Hai đường tròn cắt nhau tại A và B. Tính độ dài KA."
            spec=verified_local_geometry(p)
            geo=self.check_spec(spec)
            self.assertIn(("K","A"),spec["segments"])
            self.assertTrue(any("=Segment(K,A)" in c for c in commands(spec)))
            self.assertEqual(len(geo["measurements"]),3)
            self.assertFalse(any("KA =" in m["description"] for m in geo["measurements"]))

    def test_v611_concrete_tangent_transition_without_completion(self):
        from unittest.mock import patch
        from circle_tutor import ask_tutor
        from geometry_extended_v61 import verified_tangent_transition_hint
        p="Cho đường tròn (N; 6 cm). Lấy điểm M nằm ngoài đường tròn (N) sao cho NM = 12 cm. Từ M kẻ hai tiếp tuyến MC, MD với đường tròn (N), C và D là các tiếp điểm. a) Tính độ dài MC và MD. b) Gọi H là giao điểm của NM và CD. Chứng minh NM vuông góc với CD tại H."
        step="Em chuyển sang câu b."
        self.assertIn("so sánh MC và MD",verified_tangent_transition_hint(p,step))
        for s in ["Em chuyển sang câu a.","Em nghĩ câu b đúng rồi.","Em chuyển sang câu b. MC = MD.","Em chuyển sang câu c."]:
            self.assertIsNone(verified_tangent_transition_hint(p,s))
        with patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("No AI request for this verified transition")) as ai:
            reply,source,meta=ask_tutor(p,step,"b16",[{"role":"student","text":step}],1,True)
            ai.assert_not_called()
        self.assertIn("so sánh MC và MD",reply)
        self.assertEqual(reply.count("?"),1)
        self.assertNotIn("MC = MD",reply)
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertFalse(meta["learning"]["pedagogy_state"]["conclusion_verified"])
        self.assertFalse(meta["ai_used"])

    def test_render_and_browser_syntax(self):
        cases=[
            circles("K","I",6,3,7)+" Xác định vị trí tương đối của hai đường tròn.",
            "Cho đường tròn (K; 5 cm). Đường thẳng a cách K 3 cm. Xác định vị trí tương đối của đường thẳng a và đường tròn (K).",
            "Cho đường tròn (K; 6 cm). Cung lớn AB có số đo 240°. Tính diện tích hình quạt tròn ứng với cung nhỏ AB.",
            "Cho hai đường tròn đồng tâm K có bán kính lần lượt là 6 cm và 3 cm. Tính diện tích hình vành khuyên."
        ]
        node=shutil.which("node")
        for p in cases:
            with self.subTest(problem=p):
                html=render_geogebra(verified_local_geometry(p))
                self.assertNotIn(p,html)
                self.assertIn("deployggb.js",html)
                if node:
                    script=re.findall(r"<script>(.*?)</script>",html,re.S)[-1]
                    subprocess.run([node,"--check"],input=script,text=True,check=True,capture_output=True)

if __name__=="__main__":
    unittest.main()
