"""Geometry oracles for numbered SGK tasks, with independent vector checks.

All fixtures are paraphrased, synthetic or fixed public mathematical facts.
No Gemini, student data, network, or proof-grading changes are involved.
"""
import math
import unittest
from sgk_geometry_fixtures import CASES, EMPTY_IMAGE_NOTE, OCR_NO_DIAGRAM_NOTE, USER_SYMMETRY_CASE, OCR_VISIBLE_REGION
from geometry_sgk_chapter_v import sgk_options, construct, strip_empty_image_description
from geometry_sgk_fingerprints import FINGERPRINTS
from geometry_geogebra_v60 import construction_options, commands, render_geogebra, drawing_bounds, measurement_layout_geometry
from geometry_diagram_v57 import match_diagram
from interlesson_router_v56 import detect_linked_lessons

def v(a,b):return b[0]-a[0],b[1]-a[1]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def d(a,b):return math.dist(a,b)
def center(a,b):return tuple((x+y)/2 for x,y in zip(a,b))

def options(n):
    p=CASES[n]
    return construction_options(p,match_diagram(p,detect_linked_lessons(p)["lessons"]))

class SGKGeometry(unittest.TestCase):
    def near(self,a,b):self.assertAlmostEqual(a,b,places=7)
    def same(self,a,b):self.near(d(a,b),0)
    def on(self,s,*pairs):
        p=s["points"]
        for point,c,R in pairs:self.near(d(p[point],p[c]),R)
    def perp(self,p,a,b,c):self.near(dot(v(p[b],p[a]),v(p[b],p[c])),0)
    def col(self,p,a,b,c):self.near(cross(v(p[a],p[b]),v(p[a],p[c])),0)

    def test_teacher_accepted_diagrams(self):
        """Protect the verified output through the application router, not just construct()."""
        for n, names, edges, marks in (
            (3, "OABCD", ("AB","BC","CD","DA"), ("d",)),
            (9, "OABC", ("AB","AC","BC","OB","OC"), ("4 cm","70°")),
            (40, "OPABEFIK", ("OP","OI","PK"), ("d",)),
        ):
            with self.subTest(exercise=n):
                result=options(n)
                self.assertEqual(len(result),1)
                spec=next(iter(result.values()))
                self.assertEqual(spec["sgk_case"],n)
                self.assertEqual(set(spec["points"]),set(names))
                self.assertCountEqual(spec["annotation_names"],marks)
                payload=commands(spec)
                for a,b in edges:
                    self.assertTrue(any(cmd.endswith((f"=Segment({a},{b})",f"=Segment({b},{a})"))
                                        for cmd in payload), (n,a,b))
                self.assertEqual(sum("=Circle(" in c for c in payload),2 if n==40 else 1)
                if n in (3,40):
                    self.assertEqual(sum("=Line(" in c for c in payload),1)
                    (start,end),=spec["display_lines"]
                    pts=spec["points"]
                    for point in ([pts["O"],center(pts["A"],pts["B"])] if n==3
                                  else [pts[k] for k in "EIAKF"]):
                        self.near(cross(v(start,end),v(start,point)),0)
                if n==9:
                    self.assertEqual(spec["central_angles"],[("B","O","C",70)])
                    self.assertEqual(spec["equal_segments"],[[("A","B"),("A","C")]])
                    self.assertEqual(spec["measurement_attachments"][0],
                                     (spec["points"]["O"],spec["points"]["A"]))
                if n==40:
                    self.assertEqual(measurement_layout_geometry(spec)["point_aliases"],{"P":"O′"})
                    self.assertEqual(spec["equal_segments"],
                                     [[("E","I"),("I","A")],[("A","K"),("K","F")]])

    def test_numbered_set_and_renderer(self):
        count=0
        for n in range(1,41):
            with self.subTest(n=n):
                o=options(n)
                if n==24:
                    self.assertFalse(o);continue
                self.assertTrue(o)
                for s in o.values():
                    count+=1
                    self.assertTrue(commands(s))
                    self.assertTrue(all(math.isfinite(x) for x in drawing_bounds(s)))
                    self.assertIn("GGBApplet",render_geogebra(s))
                    layout=measurement_layout_geometry(s)
                    self.assertTrue(layout["lines"])
                    for t in layout["measurements"]:
                        self.assertTrue(all(math.isfinite(x) for x in t["anchor"]))
                    if s.get("sgk_case"):
                        self.assertFalse(s["review_required"])
                        self.assertEqual(s["sgk_case"],n)
                        self.assertNotIn(CASES[n],render_geogebra(s))
                        p=s["points"]
                        for a,b,c in s["right_angles"]:self.perp(p,a,b,c)
                        for group in s["equal_segments"]:
                            sizes=[d(p[a],p[b]) for a,b in group]
                            for x in sizes:self.near(x,sizes[0])
        self.assertEqual(count,55)

    def test_full_statement_gate_and_unsupported_photo(self):
        self.assertEqual(set(FINGERPRINTS.values()),set(range(1,41))-{21,22,24})
        for n,p in CASES.items():
            with self.subTest(n=n):
                self.assertFalse(sgk_options(p+" Biết thêm OA = 999 cm."))
                self.assertFalse(sgk_options(f"Bài 5.{n}"))
                if n not in (21,22,24):
                    self.assertTrue(sgk_options(f"Bài 5.{n}. {p}"))
                    self.assertFalse(sgk_options(f"Bài 5.{(n%40)+1}. {p}"))
        self.assertFalse(sgk_options(CASES[24]))
        self.assertFalse(sgk_options("Tính diện tích hình quạt tròn bán kính 4 cm có góc ở tâm 0°."))

    def test_photo_input_without_diagram_matches_plain_text(self):
        for n, p in CASES.items():
            with self.subTest(n=n):
                photo = p + EMPTY_IMAGE_NOTE
                actual = construction_options(photo, match_diagram(photo, detect_linked_lessons(photo)["lessons"]))
                self.assertEqual(actual, options(n))
                for spec in actual.values():
                    self.assertTrue(commands(spec))

    def test_image_note_gate_preserves_actual_geometry_and_extra_givens(self):
        p = CASES[3]
        self.assertEqual(strip_empty_image_description(p + EMPTY_IMAGE_NOTE), p)
        self.assertEqual(strip_empty_image_description(p + " [Mô tả hình vẽ đã được học sinh đối chiếu: Không có hình vẽ.]"), p)
        for tail in (
            " [Mô tả hình vẽ đã được học sinh đối chiếu: A thuộc d.]",
            " [Mô tả hình vẽ đã được học sinh đối chiếu: Không có hình vẽ. OA = 999 cm.]",
            EMPTY_IMAGE_NOTE + " OA = 999 cm.",
        ):
            with self.subTest(tail=tail):
                self.assertEqual(strip_empty_image_description(p + tail), p + tail)
                self.assertFalse(sgk_options(p + tail))
        self.assertFalse(sgk_options(strip_empty_image_description(p + " OA = 999 cm." + EMPTY_IMAGE_NOTE)))
        self.assertFalse(sgk_options(strip_empty_image_description(CASES[24] + EMPTY_IMAGE_NOTE)))

    def test_vision_absence_note_generalization(self):
        # Regression on the teacher's actual exercise and vision response.
        def route(p):
            return construction_options(p, match_diagram(p, detect_linked_lessons(p)["lessons"]))
        p = USER_SYMMETRY_CASE
        expected = route(p)
        self.assertTrue(expected)
        self.assertEqual(expected, route(p + OCR_NO_DIAGRAM_NOTE))
        s = next(iter(expected.values()))
        self.assertTrue(commands(s))
        self.assertIn("GGBApplet", render_geogebra(s))
        notes = [
            "Không có hình vẽ minh họa trong văn bản được cắt ra từ ảnh.",
            "Không có hình vẽ trong nội dung văn bản được trích xuất từ ảnh.",
            "Không thấy hình minh họa trong ảnh chụp.",
            "Ảnh được cung cấp không có hình vẽ.",
            "Không tìm thấy bất kỳ hình vẽ minh họa trong vùng ảnh.",
            "KHÔNG CÓ HÌNH VẼ MINH HỌA TRONG  ẢNH ĐƯỢC GỬI.",
            "Không có hình vẽ trong đề bài.",
            OCR_VISIBLE_REGION,
            "Không quan sát thấy hình vẽ minh họa trong phạm vi ảnh chụp này.",
            "Không phát hiện hình minh họa trong khu vực nhìn thấy của ảnh đề bài.",
            "Không có hình vẽ minh họa đi kèm trong phần văn bản trích xuất từ ảnh.",
            "Ảnh đề bài chỉ chứa văn bản, không có hình vẽ minh họa.",
            "Vùng ảnh được cung cấp không chứa hình vẽ minh họa.",
        ]
        for q in list(CASES.values()) + [p]:
            for note in notes:
                with self.subTest(q=q[:35], note=note):
                    photo = q + " [Mô tả hình vẽ đã được học sinh đối chiếu: " + note + "]"
                    self.assertEqual(strip_empty_image_description(photo), q)
                    self.assertEqual(route(photo), route(q))
                    # The chat-image path has a distinct label.
                    chat_photo = q + " [Mô tả hình đã được đối chiếu: " + note + "]"
                    self.assertEqual(strip_empty_image_description(chat_photo), q)
                    self.assertEqual(route(chat_photo), route(q))
        for note in [
            "Không có hình vẽ minh họa trong ảnh. OA = 999 cm.",
            "Không có hình vẽ minh họa trong ảnh nhưng AB là đường kính.",
            "Không có hình vẽ trong văn bản; có đường tròn trong ảnh.",
            "Không có hình vẽ minh họa trong ảnh chứa điểm A.",
            "Không có hình vẽ minh họa trong ảnh, trừ đường thẳng d.",
            "Hình vẽ có đường kính AC.",
            "Không có hình vẽ minh họa trong vùng nhìn thấy của ảnh. A thuộc d.",
            "Ảnh chỉ chứa văn bản, không có hình vẽ minh họa. B và C nằm trên (O).",
            "Không có hình vẽ minh họa trong vùng nhìn thấy của ảnh 5.37.",
            "Không có hình vẽ minh họa trong ảnh bên trái, có hình bên phải.",
        ]:
            photo = p + " [Mô tả hình vẽ đã được học sinh đối chiếu: " + note + "]"
            self.assertEqual(strip_empty_image_description(photo), photo)

    def test_B13(self):
        s=construct(1);p=s["points"]
        self.same(p["M"],(0,2));self.same(p["N"],(0,-3));self.same(p["P"],(2,-1));self.on(s,("P","O",math.sqrt(5)))
        s=construct(2);p=s["points"];self.near(d(p["A"],p["B"]),3);self.near(d(p["A"],p["C"]),4);self.perp(p,"B","A","C")
        self.assertFalse(s["circles"]) # make no proof conclusion visible
        s=construct(3);p=s["points"];self.same(p["B"],(p["A"][0],-p["A"][1]));self.same(center(p["A"],p["C"]),p["O"]);self.same(center(p["B"],p["D"]),p["O"])
        s=construct(4);p=s["points"];self.same(center(p["A"],p["C"]),p["E"]);self.same(center(p["B"],p["D"]),p["E"])
        for a,b in [("A","B"),("B","C"),("C","D"),("D","A")]:self.near(d(p[a],p[b]),3)

    def test_B14_and_B15(self):
        s=construct(5);p=s["points"];self.near(d(p["M"],center(p["A"],p["B"])),d(p["A"],p["B"])/2);self.assertEqual(s["sgk_arcs"][0][3],180)
        s=construct(6);p=s["points"];self.on(s,("A","O",5),("B","O",5));self.near(d(p["A"],p["B"]),6)
        s=construct(7);p=s["points"];self.near(center(p["A"],p["B"])[1],3);self.near(math.degrees(math.acos(dot(v(p["O"],p["A"]),v(p["O"],p["B"]))/s["R"]**2)),100)
        s=construct(9);p=s["points"];self.on(s,*[(a,"O",4) for a in "ABC"]);self.near(d(p["A"],p["B"]),d(p["A"],p["C"]));self.near(math.degrees(math.acos(dot(v(p["O"],p["B"]),v(p["O"],p["C"]))/16)),70)
        s=construct(10);self.assertEqual(s["central_angles"],[("A","O","B",36)]);self.assertTrue(s["sector_highlights"])
        s=construct(11);self.assertEqual(s["annulus"],[6,4])
        self.assertEqual([s["R"] for s in construct(12).values()],[8,9])
        s=construct(13);self.near(s["sgk_arcs"][0][1]-s["sgk_arcs"][1][1],1.6);self.assertEqual([a[3] for a in s["sgk_arcs"]],[180,180])

    def test_mixed_first(self):
        s=construct(14);p=s["points"];self.same(center(p["A"],p["C"]),p["O"]);self.same(center(p["B"],p["D"]),p["O"]);self.assertEqual(s["sgk_label_aliases"],{"C":"A′","D":"B′"})
        s=construct(15);p=s["points"];self.col(p,"A","H","C");self.col(p,"A","K","B");self.perp(p,"B","H","C");self.perp(p,"C","K","B")
        self.assertEqual(s["right_angles"],[("B","H","C"),("C","K","B")])
        s=construct(16);p=s["points"];self.near(d(p["A"],p["B"]),4);self.near(d(p["H"],p["C"]),.5);self.on(s,*[(a,"O",s["R"]) for a in "ABC"])
        s=construct(17);p=s["points"];self.on(s,("A","O",5),("B","O",5));self.near(d(p["O"],center(p["A"],p["B"])),2.5)
        self.assertEqual([x["R"] for x in construct(18).values()],[15,4,32.5])
        s=construct(19);p=s["points"]
        for a,b in [("A","B"),("A","C"),("B","C")]:self.near(d(p[a],p[b]),2*math.sqrt(3))
        self.col(p,"A","D","B");self.col(p,"A","E","C")
        for a in "DE":self.near(d(p[a],center(p["B"],p["C"])),d(p["B"],p["C"])/2)

    def test_tangents_and_two_circles(self):
        self.assertEqual([s["R"] for s in construct(20).values()],[4,6,7,8])
        for j,s in enumerate(construct(23).values()):
            p=s["points"];self.on(s,*[(a,"O",4) for a in "ABM"])
            self.col(p,"S","E","A");self.col(p,"S","F","B");self.col(p,"E","M","F")
            self.perp(p,"O","A","S");self.perp(p,"O","B","S");self.perp(p,"O","M","E")
            if j:self.col(p,"S","M","O")
        for r,s in zip((3,1,8),construct(25).values()):
            self.assertEqual(s["circles"],[("O",3),("P",r)]);self.near(d(s["points"]["O"],s["points"]["P"]),5)
        for j,s in enumerate(construct(26).values()):
            p=s["points"];self.col(p,"O","A","P");self.on(s,("A","O",s["circles"][0][1]),("A","P",s["circles"][1][1]))
            if j==0:self.near(d(p["O"],p["A"])+d(p["A"],p["P"]),d(p["O"],p["P"]))
        s=construct(27);p=s["points"];self.on(s,("A","O",3),("A","P",2),("B","O",3),("C","P",2));self.col(p,"B","A","C")
        self.assertEqual(s["right_angles"],[])
        s=construct(29);self.assertEqual(s["circles"],[("O",3),("O",2),("P",1)]);self.near(d(s["points"]["O"],s["points"]["P"]),1.5)
        for j,s in enumerate(construct(30).values()):
            p=s["points"];self.same(center(p["A"],p["B"]),p["O"]);self.on(s,*[(a,"O",4) for a in "ABP"])
            self.col(p,"M","P","N");self.perp(p,"O","P","M")
            if j:self.col(p,"M","Q","N");self.perp(p,"A","O","Q")
            self.assertNotIn(("M","Q"),s["equal_segments"])
        s=construct(31);p=s["points"];self.on(s,("A","O",3),("A","P",2),("B","O",3),("C","P",2))
        self.col(p,"O","A","P");self.col(p,"B","M","C");self.perp(p,"O","A","M")

    def test_final_chapter(self):
        s=construct(32);p=s["points"];self.near(d(p["O"],p["A"]),math.sqrt(15));self.on(s,("B","O",4))
        s=construct(33);p=s["points"];self.same(center(p["B"],p["D"]),p["O"]);self.assertEqual([a[-1] for a in s["central_angles"]],[40,100])
        s=construct(34,{"second":True});self.on(s,("C","A",4),("C","B",3),("D","A",4),("D","B",3))
        s=construct(35);self.assertEqual(s["display_lines"][0][0][1],2);self.assertEqual(abs(s["display_lines"][1][0][1]),4)
        s=list(construct(36).values())[1];p=s["points"];self.on(s,("A","B",3),("A","O",3));self.near(d(p["B"],p["C"]),6)
        for s in construct(37).values():
            p=s["points"];self.same(center(p["A"],p["C"]),p["O"]);self.same(center(p["B"],p["D"]),p["O"]);self.on(s,*[(a,"O",4) for a in "ABCD"])
        s=construct(38);p=s["points"];self.col(p,"A","B","C");self.near(d(p["A"],p["B"]),2);self.near(d(p["B"],p["C"]),1);self.assertEqual(s["circles"],[("A",1.5),("B",3),("C",2)])
        s=construct(39);p=s["points"];self.on(s,("A","B",4),("D","B",4),("A","C",3),("D","C",3));self.perp(p,"B","A","C");self.assertEqual(s["right_angles"],[("B","A","C")])
        s=construct(40);p=s["points"];self.on(s,("A","O",5),("B","O",5),("A","P",5),("B","P",5),("E","O",5),("F","P",5))
        self.col(p,"E","A","F");self.near(d(p["E"],p["A"])+d(p["A"],p["F"]),d(p["E"],p["F"]))
        self.same(center(p["E"],p["A"]),p["I"]);self.same(center(p["A"],p["F"]),p["K"]);self.assertEqual(s["right_angles"],[])
        self.assertEqual(measurement_layout_geometry(s)["point_aliases"],{"P":"O′"})

    def test_secant_givens_without_proof_questions(self):
        q=("Cho hai đường tròn (O) và (O') cắt nhau tại A và B. "
           "Một đường thẳng d đi qua A cắt (O) tại E và cắt (O') tại F (E và F khác A). "
           "Biết điểm A nằm trong đoạn EF. Gọi I và K lần lượt là trung điểm của AE và AF")
        for text in (q, "5.40. "+q+" (H.5.46).", q.replace("'", "′")+" (Hình 5.46)."+EMPTY_IMAGE_NOTE,
                     CASES[40].split(" Chứng")[0]):
            with self.subTest(text=text):
                diagram=match_diagram(text,detect_linked_lessons(text)["lessons"])
                self.assertEqual(construction_options(text,diagram),options(40))
        for bad in (q.replace("AE và AF","AE và BF"),q.replace("đoạn EF","đoạn EB"),
                    q.replace("I và K","K và K"),q+" và OA = 7 cm.",q.split(" Gọi")[0],
                    "Bài 5.3. "+q,q.replace("tại E","tại B")):
            self.assertFalse(sgk_options(bad))
        other=q.replace("(O')","(N)").replace("(O)","(M)").replace("I và K","X và Y")
        spec=next(iter(sgk_options(other).values()))
        self.assertTrue(commands(spec))
        p=spec["points"]
        self.on(spec,("A","M",5),("B","N",5),("E","M",5),("F","N",5))
        self.same(p["X"],center(p["A"],p["E"]))
        self.same(p["Y"],center(p["A"],p["F"]))

    def test_bounded_numeric_variants(self):
        for R in range(3,13):
            for L in (R,1.5*R):
                p=f"Cho đường tròn (O; {R} cm), dây AB = {L:g} cm. Tính khoảng cách từ O đến AB."
                with self.subTest(p=p):
                    s=next(iter(sgk_options(p).values()));self.on(s,("A","O",R),("B","O",R));self.near(d(s["points"]["A"],s["points"]["B"]),L)
            for g in (30,90,140,240):
                p=f"Tính diện tích của hình quạt tròn bán kính {R} cm, ứng với cung {g}°."
                with self.subTest(p=p):
                    s=next(iter(sgk_options(p).values()));self.assertEqual(s["R"],R);self.assertEqual(s["sector_highlights"][0][-1],g)
            for r in (1,R-1):
                p=f"Tính diện tích hình vành khuyên nằm giữa hai đường tròn đồng tâm có bán kính là {R} cm và {r} cm."
                with self.subTest(p=p):
                    s=next(iter(sgk_options(p).values()));self.assertEqual(s["annulus"],[R,r])
        self.assertFalse(sgk_options("Cho đường tròn (O; 4 cm), dây AB = 9 cm. Tính khoảng cách từ O đến AB."))
        self.assertFalse(sgk_options("Tính diện tích hình vành khuyên nằm giữa hai đường tròn đồng tâm có bán kính là 2 cm và 3 cm."))

if __name__=="__main__":unittest.main()
