"""Exercise text, OCR and geometry contracts for the two-altitude example."""
import math
import re
import unittest

from geometry_geogebra_v60 import commands, render_geogebra
from sgk_geometry_fixtures import EMPTY_IMAGE_NOTE
from test_sgk_uploaded_relations import route, angle, diff, dot, mid

PROBLEM = (
    "Cho tam giác nhọn ABC cân tại A. Từ B và C kẻ lần lượt hai đường cao BH và CK của tam giác ABC. "
    "a) Chứng minh rằng đường tròn tâm O đường kính BC đi qua K và H. "
    "b) Chứng minh rằng hai cung nhỏ BH và CK bằng nhau. "
    "c) Tính số đo của cung nhỏ KH nếu BAC = 40°."
)


class AltitudeCircle(unittest.TestCase):
    def check(self, text, names="ABCHKO", degrees=40):
        options = route(text)
        self.assertEqual(len(options), 1, text)
        s = next(iter(options.values()))
        a,b,c,h,k,o = names
        p = s["points"]
        self.assertEqual(set(p), set(names))
        self.assertEqual(mid(p[b],p[c]), p[o])
        self.assertAlmostEqual(angle(p[b],p[a],p[c]), degrees)
        self.assertAlmostEqual(math.dist(p[a],p[b]), math.dist(p[a],p[c]))
        self.assertEqual(len(s["right_angles"]), 2)
        self.assertEqual(s["circles"], [(o,s["R"])])
        for v,f,w in ((b,h,c),(c,k,b)):
            self.assertAlmostEqual(dot(diff(p[v],p[f]),diff(p[w],p[a])), 0)
            self.assertAlmostEqual(math.dist(p[a],p[f])+math.dist(p[f],p[w]),math.dist(p[a],p[w]))
            self.assertAlmostEqual(math.dist(p[o],p[f]),s["R"])
            self.assertIn((o,f), s["segments"])
        self.assertAlmostEqual(angle(p[k],p[o],p[h]), 180-2*degrees)
        self.assertTrue(commands(s))
        self.assertIn("local-fallback",render_geogebra(s))
        self.assertFalse(s["review_required"])

    def test_full_text_and_ocr(self):
        for text in [PROBLEM, "Ví dụ 1. "+PROBLEM+EMPTY_IMAGE_NOTE,
                     PROBLEM.replace("BAC = 40°",r"\(\widehat{BAC}=40^\circ\)"),
                     PROBLEM.replace("BAC = 40°","∠BAC=40°").replace(". ", ".\n"),
                     PROBLEM.replace("nhọn ABC","ABC nhọn").replace("BAC","góc BAC")]:
            with self.subTest(text=text):
                self.check(text)

    def test_labels_and_angle_are_bound(self):
        names = "MNPDEI"
        table = str.maketrans("ABCHKO",names)
        text = re.sub(r"\b[ABCHKO]+\b",lambda m:m[0].translate(table),PROBLEM)
        for value in (30, 45, 57.5, 70):
            self.check(text.replace("40°",str(value).replace(".",",")+"°"),names,value)

    def test_inconsistent_clauses_do_not_trigger_a_template(self):
        for old,new in (("40°","90°"),("40°","0°"),("BAC","ABC"),("đường kính BC","đường kính AB"),
                        ("cân tại A","cân tại C"),("BH và CK","BK và CH"),("tâm O","tâm H"),
                        ("40°.","40°. Biết thêm AB = 7 cm.")):
            self.assertFalse(route(PROBLEM.replace(old,new,1)),new)
