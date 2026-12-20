"""Exact approved practice texts, geometric oracles and conservative variants."""
import math
import unittest

from geometry_practice_v758 import practice_options
from geometry_geogebra_v60 import construction_options, commands, measurement_layout_geometry, drawing_bounds, render_geogebra
from geometry_plan_v61 import verified_local_geometry
from geometry_diagram_v57 import match_diagram

PROBLEMS=(
"Cho hai điểm X, Y cùng cách điểm I một khoảng 5 cm; lấy Z đối xứng X qua I. Hãy giải thích X, Y, Z có cùng thuộc một đường tròn tâm I không, nêu bán kính.",
"Trên đường tròn tâm I có ba điểm E, F, G. Hai cung nhỏ EF, FG liên tiếp tạo cung nhỏ EG, có số đo lần lượt 42° và 58°. Tính số đo cung nhỏ EG và cung lớn EG; nêu căn cứ.",
"Một mặt đĩa tròn bán kính 10 cm có phần quạt góc 72°. Tính độ dài cung nhỏ và diện tích quạt đó. Nếu bỏ phần đĩa đồng tâm bán kính 4 cm, tính diện tích vành khuyên toàn phần.",
"Từ Q ở ngoài (I; 6 cm), hai tiếp tuyến QX, QY có tiếp điểm X, Y. Biết IQ = 10 cm. Tính QX, QY và giải thích vì sao chúng bằng nhau.",
"Hai đường tròn bán kính 8 cm và 3 cm. Hãy phân loại vị trí tương đối khi khoảng cách hai tâm lần lượt là 4, 5 và 12 cm; giải thích bằng so sánh."
)

def values(s):return [x["text"] for x in measurement_layout_geometry(s)["measurements"]]
def distance(p,q):return math.hypot(p[0]-q[0],p[1]-q[1])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def vec(a,b):return (b[0]-a[0],b[1]-a[1])

class PracticeGeometry(unittest.TestCase):
    def test_real_texts_renderer(self):
        for i,(problem,count) in enumerate(zip(PROBLEMS,[1,1,2,1,3])):
            with self.subTest(i=i):
                opts=construction_options(problem,match_diagram(problem,[f"b{13+i}"]))
                self.assertEqual(opts,practice_options(problem))
                self.assertEqual(len(opts),count)
                self.assertEqual(verified_local_geometry(problem),next(iter(opts.values())))
                for spec in opts.values():
                    self.assertEqual(spec["practice_family"],f"P{i+1}")
                    self.assertFalse(spec["review_required"])
                    self.assertEqual(spec["analysis_source"],"Quy tắc hình học V7.5.8")
                    self.assertTrue(commands(spec))
                    self.assertTrue(all(math.isfinite(v) for v in drawing_bounds(spec)))
                    html=render_geogebra(spec)
                    self.assertIn("GGBApplet",html)
                    self.assertIn("layoutData",html)
                    self.assertNotIn("Cho hai điểm",html)
    def test_p1_only_hypotheses(self):
        s=next(iter(practice_options(PROBLEMS[0]).values()))
        p=s["points"]
        self.assertEqual(set(p),{"I","X","Y","Z"})
        for a in "XYZ":self.assertAlmostEqual(distance(p["I"],p[a]),5)
        self.assertEqual(tuple((p["X"][j]+p["Z"][j])/2 for j in range(2)),p["I"])
        self.assertEqual(s["circles"],[])
        self.assertEqual(s["equal_segments"],[])
        self.assertEqual(values(s),["5 cm","5 cm"])
        self.assertNotIn("Circle(", " ".join(commands(s)))
    def test_p2_only_given_arcs(self):
        s=next(iter(practice_options(PROBLEMS[1]).values()));p=s["points"]
        for a,b,expected in [("E","F",42),("F","G",58)]:
            u,v=vec(p["I"],p[a]),vec(p["I"],p[b])
            self.assertAlmostEqual(math.degrees(math.acos(dot(u,v)/distance(p["I"],p[a])/distance(p["I"],p[b]))),expected)
        self.assertEqual(values(s),["42°","58°"])
        self.assertTrue(s["illustrative_dimensions"])
    def test_p3_separate(self):
        a,b=practice_options(PROBLEMS[2]).values()
        self.assertEqual(a["circles"],[("O",10)])
        self.assertEqual(a["sector_highlights"],[("A","O","B",72)])
        self.assertEqual(values(a),["10 cm","72°"])
        self.assertEqual(b["circles"],[("O",10),("O",4)])
        self.assertEqual(values(b),["10 cm","4 cm"])
        self.assertEqual(b["annulus"],[10,4])
        self.assertFalse(b["central_angles"])
    def test_p4_tangent_oracle(self):
        s=next(iter(practice_options(PROBLEMS[3]).values()));p=s["points"]
        self.assertEqual(distance(p["I"],p["Q"]),10)
        for T in ("X","Y"):
            self.assertAlmostEqual(distance(p["I"],p[T]),6)
            self.assertAlmostEqual(dot(vec(p[T],p["I"]),vec(p[T],p["Q"])),0)
        self.assertEqual(values(s),["10 cm","6 cm"])
        self.assertEqual(s["equal_segments"],[])
        self.assertEqual(len(measurement_layout_geometry(s)["right_markers"]),2)
    def test_p5_three_independent_views(self):
        options=practice_options(PROBLEMS[4])
        for d,s in zip([4,5,12],options.values()):
            self.assertEqual(s["circles"],[("O",8),("P",3)])
            self.assertEqual(distance(s["points"]["O"],s["points"]["P"]),d)
            self.assertEqual(values(s),["8 cm","3 cm",f"{d} cm"])
    def test_complete_language_variants_and_numbers(self):
        for i,p in enumerate(PROBLEMS):
            for variant in (p,p.upper(),p+" Vẽ hình minh họa.",p+" Vẽ hình minh họa. Em chưa biết bắt đầu từ đâu."):
                with self.subTest(i=i,text=variant):
                    self.assertEqual(practice_options(variant),practice_options(p))
        for d in (1,2.5,7,20,100):
            p=PROBLEMS[0].replace("5 cm",f"{d:g} cm")
            s=next(iter(practice_options(p).values()))
            self.assertAlmostEqual(distance(s["points"]["I"],s["points"]["Z"]),d)
        for a,b in [(5,7),(30,50),(75,95)]:
            p=PROBLEMS[1].replace("42°",f"{a}°").replace("58°",f"{b}°")
            s=next(iter(practice_options(p).values()))
            self.assertEqual(values(s),[f"{a}°",f"{b}°"])
        for r,d in [(2,5),(5,13),(8,17),(2.5,7)]:
            p=PROBLEMS[3].replace("6 cm",f"{r:g} cm").replace("10 cm",f"{d:g} cm")
            s=next(iter(practice_options(p).values()));pts=s["points"]
            self.assertAlmostEqual(dot(vec(pts["X"],pts["I"]),vec(pts["X"],pts["Q"])),0,places=7)
        p=PROBLEMS[4].replace("4, 5 và 12 cm","1, 7 và 0 cm")
        self.assertEqual(len(practice_options(p)),3)
    def test_unrecognized_or_contradictory_not_silently_accepted(self):
        variants=[
            PROBLEMS[0].replace("5 cm","0 cm"),
            PROBLEMS[0].replace("qua I","qua K"),
            PROBLEMS[0].replace("lấy Z","lấy X"),
            PROBLEMS[0].replace("5 cm","5 cm và IX = 6 cm"),
            PROBLEMS[1].replace("42°","142°"),
            PROBLEMS[1].replace("EF, FG","EF, FH"),
            PROBLEMS[2].replace("4 cm","12 cm"),
            PROBLEMS[2].replace("72°","200°"),
            PROBLEMS[3].replace("10 cm","3 cm"),
            PROBLEMS[3].replace("IQ =","IX ="),
            PROBLEMS[4].replace("4, 5 và 12 cm","4, 4 và 12 cm"),
            PROBLEMS[4].replace("8 cm","0 cm"),
        ]+[p+" Biết thêm AB = 100 cm." for p in PROBLEMS]
        for p in variants:
            with self.subTest(p=p):self.assertEqual(practice_options(p),{})
