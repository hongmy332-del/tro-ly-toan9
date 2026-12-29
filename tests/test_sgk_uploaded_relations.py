"""Independent checks for the uploaded-edition diagnostic prompts and renamed data."""
import math
import random
import unittest
from scripts.sgk_uploaded_edition_probe import P
from geometry_chapter_v_relations import relation_options
from geometry_geogebra_v60 import construction_options, commands, drawing_bounds, measurement_layout_geometry, render_geogebra
from geometry_diagram_v57 import match_diagram
from interlesson_router_v56 import detect_linked_lessons
from sgk_geometry_fixtures import EMPTY_IMAGE_NOTE

def route(p):
    return construction_options(p,match_diagram(p,detect_linked_lessons(p)["lessons"]))
def diff(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def mid(a,b):return tuple((x+y)/2 for x,y in zip(a,b))
def dist_line(p,a,b):
    return abs(cross(diff(p,a),diff(b,a)))/math.dist(a,b)
def angle(a,b,c):
    u,v=diff(a,b),diff(c,b)
    return math.degrees(math.acos(max(-1,min(1,dot(u,v)/(math.hypot(*u)*math.hypot(*v))))))

class UploadedRelations(unittest.TestCase):
    def near(self,a,b):self.assertAlmostEqual(a,b,places=7)
    def get(self,k,i=0):return list(route(P[k]).values())[i]
    def on(self,s,*pairs):
        for p,o,r in pairs:self.near(math.dist(s["points"][p],s["points"][o]),r)
    def test_all_diagnostics_compile_and_render(self):
        count=0
        for k,p in P.items():
            with self.subTest(k=k):
                opts=route(p)
                self.assertTrue(opts)
                self.assertEqual(opts,route(p+EMPTY_IMAGE_NOTE))
                for s in opts.values():
                    count+=1
                    self.assertTrue(commands(s));self.assertTrue(all(math.isfinite(x) for x in drawing_bounds(s)))
                    self.assertIn("GGBApplet",render_geogebra(s))
                    self.assertTrue(measurement_layout_geometry(s)["lines"])
                    if s["kind"]=="structured":
                        pts=s["points"]
                        for a,h,b in s["right_angles"]:self.near(angle(pts[a],pts[h],pts[b]),90)
                        for group in s["equal_segments"]:
                            lengths=[math.dist(pts[a],pts[b]) for a,b in group]
                            for L in lengths:self.near(L,lengths[0])
        self.assertEqual(count,41)
    def test_b13_b14(self):
        s=self.get('B13 VD1 p84');p=s["points"];self.assertEqual(mid(p["A"],p["B"]),p["O"]);self.on(s,("A","O",4),("B","O",4))
        s=self.get('B13 LT1 p84');p=s["points"];self.near(angle(p["B"],p["A"],p["C"]),90);self.on(s,("B","O",math.sqrt(13)),("C","O",math.sqrt(13)))
        s=self.get('B13 VDung1 p84');self.assertEqual(s["points"],{"O":(0,0),"A":(3,0),"B":(-2,0),"C":(0,4)})
        s=self.get('B13 VD2 p86');p=s["points"];self.assertEqual(mid(p["N"],p["M"]),p["O"]);self.near(p["P"][0],p["M"][0]);self.near(p["P"][1],-p["M"][1])
        s=self.get('B13 LT2 p86');p=s["points"];a,b=s["display_lines"][0];self.near(dist_line(mid(p["A"],p["B"]),a,b),0);self.near(dot(diff(a,b),diff(p["A"],p["B"])),0)
        s=self.get('B14 HD p87');p=s["points"];self.on(s,("A","O",4),("B","O",4));self.assertGreater(dist_line(p["O"],p["A"],p["B"]),0)
        s=self.get('B14 VD1 p88');p=s["points"];self.near(angle(p["B"],p["A"],p["C"]),90);self.near(angle(p["B"],p["D"],p["C"]),90)
        s=self.get('B14 LT1 p88');p=s["points"];self.assertEqual(mid(p["B"],p["C"]),p["O"]);self.on(s,("A","O",4))
        s=self.get('B14 VD2 p89');self.on(s,*[(a,"O",4) for a in "ABC"])
        s=self.get('B14 VD3 p89');p=s["points"];self.near(math.dist(p["A"],p["B"]),math.dist(p["A"],p["C"]));self.near(angle(p["B"],p["A"],p["C"]),90)
        s=self.get('B14 LT2 p90');p=s["points"];self.on(s,("A","O",4),("B","O",4));self.near(math.dist(p["A"],p["C"]),4);self.near(math.dist(p["B"],p["C"]),4)
    def test_areas(self):
        s=self.get('B15 VD1 p91');self.near(angle(s["points"]["A"],s["points"]["O"],s["points"]["B"]),120);self.near(s["R"],3)
        s=self.get('B15 LT1 p92');self.near(s["R"],9);self.assertEqual(s["central_angles"][0][-1],40)
        s=self.get('B15 VD2 p93');self.assertEqual(s["annulus"],[5,3]);self.assertTrue(any(x[0]=="5 m" for x in s["annotations"]))
        s=self.get('B15 VD3 p94');self.near(s["sector_highlights"][0][-1]*math.pi/180*s["R"],4*math.pi);self.assertFalse(s["central_angles"])
        s=self.get('B15 TH p94');self.near(s["sector_highlights"][0][-1]/360,.4)
        s=self.get('B15 LT2 p94');self.assertEqual(s["sector_highlights"][0][-1],144);self.near(s["R"],4)
        s=self.get('B15 VDung2 p94');self.assertEqual([r for o,r in s["circles"]],[5,10,15,20,30])
        s=self.get('LTC1 VD1 p96');p=s["points"];self.near(angle(p["B"],p["A"],p["C"]),40);self.on(s,("H","O",4),("K","O",4))
        s=self.get('LTC1 VD2 p96');self.assertTrue(s["sgk_polygons"]);self.assertEqual(s["central_angles"][0][-1],90)
    def test_line_circle(self):
        for i,R in enumerate([5,3,2]):
            s=self.get('B16 HD1 p99',i);p=s["points"];self.near(math.dist(p["O"],p["A"]),R);self.near(dist_line(p["O"],*s["display_lines"][0]),3)
        for i,R in enumerate([3,5,4]):
            s=self.get('B16 LT1 p100',i);self.near(s["R"],R);self.near(dist_line(s["points"]["O"],*s["display_lines"][0]),4)
        s=self.get('B16 VD1 p101');p=s["points"];self.on(s,("A","O",4),("B","O",4));self.near(dot(diff(p["A"],p["B"]),diff(p["O"],p["C"])),0)
        s=self.get('B16 LT2 p101');self.assertEqual(s["circles"],[("I",3)])
        for a,b in s["display_segments"][:4]:self.near(math.dist(a,b),6);self.near(dist_line(s["points"]["I"],a,b),3)
        s=self.get('B16 TH p101');self.near(dist_line(s["points"]["M"],*s["display_lines"][0]),s["R"])
        s=self.get('B16 HD3 p101');p=s["points"];self.on(s,("A","O",4),("B","O",4));self.near(angle(p["M"],p["A"],p["O"]),90)
        s=self.get('B16 VD2 p102');p=s["points"];self.near(math.dist(p["M"],p["O"]),4);self.on(s,("A","O",2),("B","O",2))
        s=self.get('B16 challenge p103');p=s["points"];self.on(s,("A","O",s["circles"][0][1]));self.near(dist_line(p["O"],*s["display_segments"][1]),s["circles"][0][1])
    def test_circle_pairs(self):
        for k,expected in [('B17 VD1 p104',(4,3,5)),('B17 VD2 p105',(3,2,5)),('B17 LT2 p105',(8,5,3))]:
            s=self.get(k);self.assertEqual(tuple(r for _,r in s["circles"])+(math.dist(*s["points"].values()),),expected)
            self.assertIn("O′",s["sgk_label_aliases"].values())
        for i,r in enumerate([4,6]):
            s=self.get('B17 LT1 p105',i);self.assertEqual(s["circles"],[("O",5),("I",r)]);self.near(math.dist(*s["points"].values()),2)
        s=self.get('B17 VD3 p106');self.assertGreater(math.dist(*s["points"].values()),8)
        s=self.get('B17 LT3 p106');self.assertLess(math.dist(*s["points"].values())+s["circles"][1][1],5)
        s=self.get('LTC2 VD1 p108');p=s["points"];self.assertEqual(mid(p["M"],p["A"]),p["O"]);self.assertEqual(mid(p["N"],p["A"]),p["I"]);self.near(cross(diff(p["M"],p["B"]),diff(p["N"],p["B"])),0)
        s=self.get('LTC2 VD2 p108');p=s["points"];self.near(angle(p["O"],p["A"],p["P"]),90);self.near(angle(p["I"],p["B"],p["P"]),90);self.near(dist_line(p["B"],p["A"],p["P"]),0)
    def test_generalized_names_dimensions_and_refusal(self):
        rng=random.Random(20261228)
        for i in range(40):
            o,a,b,m=rng.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ",4);R=2+i/5;d=2*R
            q=f"Cho hai tiếp tuyến {m}{a} và {m}{b} của đường tròn ({o}; {R:g} cm), {a} và {b} là tiếp điểm. {m}{o} = {d:g} cm."
            s=next(iter(relation_options(q).values()));self.on(s,(a,o,R),(b,o,R));self.near(math.dist(s["points"][m],s["points"][o]),d)
            self.assertFalse(relation_options(q+" Biết thêm "+a+b+" = 999 cm."))
            self.assertFalse(relation_options(q.replace(f"{d:g} cm.",f"{R:g} cm.")))
            R=3+i/7;L=R*1.25
            q=f"Vẽ hình quạt tròn bán kính {R:.6f} cm, độ dài cung {L:.6f}π cm."
            s=next(iter(relation_options(q).values()));self.near(s["sector_highlights"][0][-1]*math.pi/180*s["R"],float(f"{L:.6f}")*math.pi)
        for q in P.values():self.assertFalse(relation_options(q+" Biết thêm OA = 999 cm."))
        for q in ("Vẽ hình quạt tròn ứng với 105% diện tích hình tròn.","Vẽ hình quạt tròn bán kính 0 cm có góc ở tâm 30°.","Vẽ ba đường tròn đồng tâm bán kính 1 cm, 2 cm.","Cho OO' = 2 cm. Vẽ hai đường tròn (O; 5 cm), (O'; r) với 0 < r < 10 cm.","Bài 5.24. Chỉ ra các cặp đường tròn trong ảnh."):
            self.assertFalse(relation_options(q))
    def test_source_wording_variants(self):
        for q in ("Cho tam giác XYZ vuông tại X. Chứng minh rằng điểm X thuộc đường tròn đường kính YZ.",
            "Cho điểm M nằm trên đường tròn (O) đường kính AB. Sử dụng tính đối xứng của (O), hãy nêu cách tìm: a) Điểm N đối xứng với điểm M qua tâm O; b) Điểm P đối xứng với điểm M qua đường thẳng AB.",
            "Cho đường tròn tâm O và hai điểm A, B thuộc (O). Gọi d là đường trung trực của đoạn AB. Chứng minh rằng d là một trục đối xứng của (O).",
            "Cho A và B là hai điểm trên đường tròn (O; 3 cm) sao cho góc AOB = 120°. Tính số đo và độ dài các cung có hai mút A, B.",
            "Tính diện tích của hình quạt tròn bán kính 5 cm và có độ dài cung tương ứng với nó bằng 4π cm.",
            "Cho một hình vuông có độ dài mỗi cạnh bằng 6 cm và hai đường chéo cắt nhau tại I. Chứng minh rằng đường tròn (I; 3 cm) tiếp xúc với cả bốn cạnh của hình vuông.",
            "Cho đường thẳng a và điểm M không thuộc a. Hãy vẽ đường tròn tâm M tiếp xúc với a.",
            "Cho hai điểm O và O' sao cho OO' = 5 cm. Hãy giải thích tại sao hai đường tròn (O; 4 cm) và (O'; 3 cm) cắt nhau.",
            "Tứ giác ABCD có BAC = BDC = 90°. Chứng minh bốn điểm A, B, C, D cùng nằm trên một đường tròn và AD < BC.",
            "Cho đường tròn đường kính BC. Chứng minh rằng với điểm A bất kì (khác B và C) nằm trên đường tròn, ta đều có BC < AB + AC < 2BC.",
            "Cho ba điểm A, B và C thuộc đường tròn (O) như Hình 5.10. a) Tìm các góc ở tâm có hai cạnh đi qua hai trong ba điểm A, B, C. b) Tìm các cung có hai mút là hai trong ba điểm A, B, C.",
            "Cho điểm C nằm trên đường tròn (O). Đường trung trực của đoạn OC cắt (O) tại A và B. Tính số đo của các cung ACB và ABC.",
            "Cho AB là một dây không đi qua tâm của đường tròn (O). Đường thẳng qua O và vuông góc với AB cắt tiếp tuyến tại A của (O) ở điểm C. Chứng minh rằng CB là một tiếp tuyến của (O).",
            "Cho hai tiếp tuyến MA và MB của đường tròn (O; R) (A và B là hai tiếp điểm). a) Chứng minh rằng OM ⟂ AB. b) Tính MA và MB, biết R = 2 cm và MO = 4 cm.",
            "Cho đường tròn (O; 5 cm) và điểm I cách O một khoảng 2 cm. Xác định vị trí tương đối của đường tròn đã cho và đường tròn (I; r) trong mỗi trường hợp sau: a) r = 4 cm; b) r = 6 cm.",
            "Xác định vị trí tương đối của hai đường tròn (O; 3 cm) và (O'; 5 cm), biết rằng OO' > 8 cm.",
            "Cho hai điểm O và O' sao cho OO' = 2 cm. Xác định vị trí tương đối của hai đường tròn (O; 5 cm) và (O'; r), biết rằng 0 < r < 3 cm.") :
            with self.subTest(q=q):
                self.assertTrue(relation_options(q))
                self.assertTrue(route(q))
                self.assertFalse(relation_options(q+" Biết thêm OA = 999 cm."))

    def test_additional_numbered_figures(self):
        q="Cho đường tròn (K). M nằm trên, N nằm trong và P nằm ngoài đường tròn (K)."
        s=next(iter(relation_options(q).values()));p=s["points"];self.near(math.dist(p["M"],p["K"]),4);self.assertLess(math.dist(p["N"],p["K"]),4);self.assertGreater(math.dist(p["P"],p["K"]),4)
        q="Cho đường tròn (K) đường kính MN và dây PQ."
        s=next(iter(relation_options(q).values()));p=s["points"];self.assertEqual(mid(p["M"],p["N"]),p["K"]);self.on(s,*[(a,"K",4) for a in "MNPQ"])
        for rel,expected in [("cắt nhau",2.4),("tiếp xúc",4),("không giao nhau",5.2)]:
            s=next(iter(relation_options("Cho đường tròn (K) và đường thẳng d "+rel+".").values()));self.near(dist_line(s["points"]["K"],*s["display_lines"][0]),expected)
        for rel,d in [("cắt nhau",4),("tiếp xúc ngoài",6),("tiếp xúc trong",2),("nằm ngoài nhau",7.5),("không giao nhau và một đường tròn nằm trong đường tròn kia",1)]:
            s=next(iter(relation_options("Cho hai đường tròn (K) và (K') "+rel+".").values()));self.near(math.dist(*s["points"].values()),d);self.assertIn("K′",s["sgk_label_aliases"].values())
        q="Vẽ hình chữ nhật ABCD. I và K lần lượt là trung điểm AB và CD. E là giao điểm của AK và DI; F là giao điểm của BK và CI. Vẽ bốn cung AB tâm K, BC tâm F, CD tâm I, DA tâm E."
        s=next(iter(relation_options(q).values()));p=s["points"];arcs=s["sgk_arcs"];self.assertEqual(len(arcs),4)
        for j,(center,R,start,sweep) in enumerate(arcs):
            a,b="ABCD"[j],"BCDA"[j]
            self.near(math.dist(center,p[a]),R);self.near(math.dist(center,p[b]),R)
            nextcenter=arcs[(j+1)%4][0];self.near(cross(diff(p[b],center),diff(p[b],nextcenter)),0)
        self.assertEqual(len([c for c in commands(s) if "=CircularArc" in c]),4);self.assertTrue(render_geogebra(s))


class TextbookInputRegression(unittest.TestCase):
    def test_chapter_with_headers_and_image_note(self):
        import unicodedata
        from sgk_geometry_fixtures import CASES

        for key, text in {**CASES, **P}.items():
            if key == 24:
                continue
            with self.subTest(key=key):
                header = f"Bài 5.{key}. " if isinstance(key, int) else "Ví dụ 1. "
                body = text.replace("°", "º").replace("'", "′").replace(" ", "\n")
                variant = unicodedata.normalize("NFD", header + body) + EMPTY_IMAGE_NOTE
                actual = list(route(variant).values())
                expected = list(route(text).values())
                self.assertTrue(actual)
                if key == 11:
                    # Both supported annulus renderers must keep the two radii.
                    self.assertEqual(actual[0].get("annulus") or
                                     [actual[0]["R"], actual[0]["r"]], [6, 4])
                else:
                    self.assertEqual(list(map(commands, actual)), list(map(commands, expected)))

    def test_edited_measurements_and_conflicts(self):
        prompt = r"Luyện tập 1. Tính độ dài cung \(52^{\circ}\) của đường tròn bán kính 7 cm."
        s = next(iter(route(prompt + EMPTY_IMAGE_NOTE).values()))
        self.assertEqual(s["R"], 7)
        self.assertEqual(s["central_angles"][0][-1], 52)
        self.assertFalse(route(prompt + " Nhưng bán kính bằng 3 cm."))
        self.assertFalse(route("Ví dụ 2."))
        self.assertFalse(route("Luyện tập 2 trang 94."))
        self.assertFalse(route("Cho đường tròn (O). M là điểm chưa xác định."))

    def test_page_reference_requires_context(self):
        text = "Tính diện tích của hình quạt tròn đã vẽ trong Thực hành trên nếu bán kính của nó bằng 4 cm."
        self.assertFalse(route(text))
        self.assertEqual(route("Luyện tập 2 trang 94. " + text), route(P["B15 LT2 p94"]))
        self.assertFalse(route("Luyện tập 2 trang 94. " + text.replace("4 cm", "9 cm")))

    def test_reviewed_activities_keep_their_construction(self):
        from geometry_sgk_fingerprints import ACTIVITIES
        for prompt in ACTIVITIES.values():
            with self.subTest(text=prompt):
                self.assertTrue(relation_options(prompt))
                self.assertEqual(relation_options(prompt), route(prompt))

    def test_named_pair_and_changed_dimensions(self):
        text = ("Cho hai điểm O và O′ sao cho OO′ = 5 cm. Giải thích tại sao hai đường tròn "
                "(O; 3 cm) và (O′; 2 cm) tiếp xúc với nhau. Chúng tiếp xúc trong hay tiếp xúc ngoài?")
        spec = next(iter(route("Ví dụ 2. " + text + EMPTY_IMAGE_NOTE).values()))
        self.assertIn("O′", spec["sgk_label_aliases"].values())
        self.assertFalse(relation_options(text.replace("5 cm", "7 cm")))
