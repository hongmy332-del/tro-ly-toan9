"""Scoped regression for approved Chapter V exercises; no network/student data."""
import math
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch
from circle_curriculum import EXERCISES
from chapter_dialogue_repair import checked_practice_reply
from geometry_chapter_practice import practice_bank_options
from geometry_geogebra_v60 import construction_options, commands, render_geogebra
from geometry_natural_v763 import render_natural_static
from geometry_plan_v61 import verified_local_geometry

BANK={e["id"]:e["problem"] for e in EXERCISES}
STEPS={
"13-01":"OM = 3 < 5 = R nên M nằm trong đường tròn.",
"13-02":"IA = R = 4 nên A nằm trên đường tròn.",
"13-08":"OM = 7 > 6 = R nên M nằm ngoài đường tròn.",
"14-01":"Số đo cung nhỏ bằng số đo góc ở tâm. Cung nhỏ AB bằng 80°.",
"14-02":"360° - 110° = 250°. Cung lớn AB bằng 250°.",
"15-01":"l = π*8*90/180 = 4π cm",
"15-03":"l = π*12*60/180 = 4π cm",
"15-07":"l = π*35*180/180 = 35π cm",
"16-01":"3 < 5 nên a có hai điểm chung với đường tròn.",
"16-02":"d = R = 4 nên b là tiếp tuyến.",
"16-03":"8 > 6 nên m không có điểm chung.",
"17-01":"2 = 2 nên hai đường tròn tiếp xúc trong.",
"17-02":"4 < 5 < 8 nên hai đường tròn cắt nhau.",
"17-03":"7 = 7 nên hai đường tròn tiếp xúc ngoài.",
"17-04":"10 > 7 nên hai đường tròn không có điểm chung.",
"17-05":"2 < 5 nên hai đường tròn không có điểm chung.",
}
def hist(*steps):return [{"role":"student","text":s} for s in steps]

class ChapterDialogue(unittest.TestCase):
    def test_checked_answers_close_without_gemini(self):
        from circle_tutor import ask_tutor
        for i,step in STEPS.items():
            with self.subTest(i=i):
                with patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("checked locally")):
                    reply,_,meta=ask_tutor(BANK[i],step,"b"+i[:2],hist(step),1,True)
                self.assertIn("Bài giải đã hoàn thành",reply)
                self.assertTrue(meta["lesson_completed"])
                self.assertTrue(meta["session_closed"])
                self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])
                self.assertFalse(meta["ai_used"])
                self.assertNotIn("?",reply)
    def test_missing_or_wrong_evidence_does_not_close(self):
        for i,step in [
            ("13-01","M nằm trong đường tròn."),
            ("13-01","OM=3 > R=5 nên M nằm trong đường tròn."),
            ("13-01","3 < 5 nên M nằm ngoài đường tròn."),
            ("13-02","IA=3, R=4; A nằm trên đường tròn."),
            ("14-01","Cung nhỏ AB bằng 80°."),
            ("14-02","Cung lớn AB bằng 240°."),
            ("15-01","l = 4π = 4π cm"),
            ("15-01","l = π*2*2 = 4π cm"),
            ("15-01","l = π*8*90/180 = 5π cm"),
            ("16-01","3 < 5 nên a là tiếp tuyến."),
            ("16-01","3 < 5 nên a có hai điểm chung. 3 > 5."),
            ("17-02","Hai đường tròn cắt nhau."),
            ("17-02","4 < 5 < 8 nên hai đường tròn cắt nhau. 6+2=7."),
            ("17-03","7 = 7 nên hai đường tròn tiếp xúc trong."),
            ("17-04","Hai đường tròn không có điểm chung."),
        ]:
            with self.subTest(i=i,step=step):
                r=checked_practice_reply(BANK[i],step,[])
                self.assertFalse(r and r[1])
    def test_history_and_t3(self):
        p=BANK["13-01"]
        s="M nằm trong đường tròn."
        self.assertTrue(checked_practice_reply(p,s,hist("OM=3 < R=5"))[1])
        self.assertFalse(checked_practice_reply(p,s,hist("OM=3 < R=5","OM=6"))[1])
        self.assertFalse(checked_practice_reply(p,s,[{"role":"assistant","text":"OM=3 < R=5"}])[1])
        self.assertIsNone(checked_practice_reply(p,"Em muốn tự trình bày lời giải",[]))
        self.assertIsNone(checked_practice_reply(p,STEPS["13-01"]+"?",[]))
        self.assertIsNone(checked_practice_reply(p.replace("5 cm","6 cm"),STEPS["13-01"],[]))

class ChapterDrawing(unittest.TestCase):
    def test_bank_render_and_no_fabricated_distances(self):
        self.assertEqual(len(BANK),40)
        unsupported={"16-08","17-07","17-08"}
        for i,p in BANK.items():
            with self.subTest(i=i):
                options=construction_options(p)
                if i in unsupported:
                    self.assertFalse(options)
                    continue
                self.assertTrue(options)
                for spec in options.values():
                    self.assertTrue(commands(spec))
                    self.assertTrue(render_geogebra(spec))
                    self.assertFalse(spec.get("review_required",False))
                    for c,r in spec["circles"]:
                        self.assertIn(c,spec["points"])
                        self.assertTrue(math.isfinite(r) and r>0)
                    for a,b in spec["segments"]:
                        self.assertNotEqual(spec["points"][a],spec["points"][b])
                    if spec.get("natural_family")=="chapter_practice":
                        self.assertEqual(spec,verified_local_geometry(p))
                        ET.fromstring(render_natural_static(spec))
    def test_exact_statement_guard(self):
        p=BANK["13-01"]
        self.assertTrue(practice_bank_options(p))
        self.assertFalse(practice_bank_options(p.replace("5 cm","6 cm")))
        self.assertFalse(practice_bank_options(p+" OM = 8 cm."))
    def test_geometry_invariants(self):
        for i,d,r in [("13-01",3,5),("13-02",4,4),("13-08",7,6)]:
            s=next(iter(practice_bank_options(BANK[i]).values()))
            c,R=s["circles"][0]
            self.assertEqual(R,r)
            p="A" if i=="13-02" else "M"
            self.assertAlmostEqual(math.dist(s["points"][c],s["points"][p]),d)
        for i,d,r in [("16-01",3,5),("16-02",4,4),("16-03",8,6)]:
            s=next(iter(practice_bank_options(BANK[i]).values()))
            a,b=s["display_lines"][0]
            self.assertEqual(a[1],b[1])
            self.assertAlmostEqual(abs(a[1]),d)
            self.assertEqual(s["circles"][0][1],r)
        s=next(iter(practice_bank_options(BANK["16-06"]).values()))
        P=s["points"]
        self.assertAlmostEqual(math.dist(P["O"],P["M"]),13)
        self.assertAlmostEqual(math.dist(P["O"],P["A"]),5)
        self.assertAlmostEqual(math.dist(P["M"],P["A"]),12)
        self.assertAlmostEqual(sum((a-o)*(m-a) for a,o,m in zip(P["A"],P["O"],P["M"])),0)
