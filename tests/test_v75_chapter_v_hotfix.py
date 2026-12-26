"""Synthetic regressions for missing Chapter V drawings and dialogue loops.

No student data, live Gemini, or external applet requests are used here.
"""
import math
import unittest
from circle_curriculum import EXERCISES
from circle_tutor import ask_tutor
from geometry_chapter_v_hotfix import chapter_v_options
from geometry_diagram_v57 import match_diagram
from geometry_geogebra_v60 import construction_options, commands, drawing_bounds, measurement_layout_geometry, render_geogebra
from de2_tangent_completion_v762 import assess_approved_de2

E={e["id"]:e for e in EXERCISES}
OPEN={"16-08","17-07","17-08"}

def spec(i):
    e=E[i]
    return next(iter(construction_options(e["problem"],match_diagram(e["problem"],[e["lesson"]])).values()))


def given(s):
    return [m["text"] for m in measurement_layout_geometry(s)["measurements"]]


class ChapterVGeometryRepair(unittest.TestCase):
    def test_all_40_curated_exercises_audited(self):
        for ident,e in E.items():
            with self.subTest(ident=ident):
                opts=construction_options(e["problem"], match_diagram(e["problem"],[e["lesson"]]))
                self.assertEqual(bool(opts),ident not in OPEN)
                for s in opts.values():
                    self.assertTrue(commands(s))
                    self.assertTrue(all(math.isfinite(v) for v in drawing_bounds(s)))
                    html=render_geogebra(s)
                    self.assertIn("GGBApplet",html)
                    self.assertNotIn(e["problem"],html)
                    if s.get("chapter_v_repair"):
                        self.assertFalse(s["review_required"])
                        self.assertIn("local-fallback",html)
    def test_B13_named_points_and_diameter(self):
        s=spec("13-02");self.assertEqual(set(s["points"]),{"I","A"});self.assertEqual(math.dist(s["points"]["I"],s["points"]["A"]),4)
        self.assertEqual(given(s),["4 cm","4 cm"])
        s=spec("13-08");p=s["points"]
        self.assertEqual(math.dist(p["A"],p["B"]),12);self.assertEqual(math.dist(p["O"],p["M"]),7)
        self.assertNotIn("6 cm",given(s))
    def test_B14_chord_perpendicular_and_midpoint_proof_not_leaked(self):
        s=spec("14-04");p=s["points"]
        self.assertAlmostEqual(math.dist(p["A"],p["B"]),16);self.assertAlmostEqual(math.dist(p["A"],p["O"]),10)
        self.assertEqual(s["right_angles"],[("O","H","B")]);self.assertNotIn("6 cm",given(s));self.assertNotIn("8 cm",given(s))
        s=spec("14-07");self.assertFalse(s["right_angles"]);self.assertTrue(s["equal_segments"]);self.assertEqual(given(s),[])
        s=spec("14-02");self.assertIn("110°",given(s));self.assertNotIn("250°",given(s))
    def test_B15_arcs_sector_and_annulus_no_derived_values(self):
        s=spec("15-01");self.assertEqual(s["R"],8);self.assertEqual(s["central_angles"][0][-1],90)
        s=spec("15-06");self.assertEqual(s["R"],6);self.assertIn("2π cm",given(s));self.assertNotIn("60°",given(s))
        s=spec("15-08");self.assertEqual(s["annulus"],[10,6]);self.assertEqual(given(s),["20 cm","12 cm"])
    def test_B16_line_and_tangent_independent_geometry(self):
        s=spec("16-01");self.assertEqual(s["R"],5);self.assertEqual(s["display_lines"][0][0][1],3)
        s=spec("16-06");p=s["points"]
        self.assertAlmostEqual(math.dist(p["O"],p["A"]),5);self.assertAlmostEqual(math.dist(p["O"],p["M"]),13)
        OA=tuple(p["O"][i]-p["A"][i] for i in range(2));MA=tuple(p["M"][i]-p["A"][i] for i in range(2))
        self.assertAlmostEqual(sum(a*b for a,b in zip(OA,MA)),0);self.assertNotIn("12 cm",given(s))
    def test_contradictory_or_unknown_clauses_not_consumed(self):
        for ident in E:
            p=E[ident]["problem"]
            self.assertFalse(chapter_v_options(p+" Biết thêm AB = 100 cm."),ident)
        for p in (E["14-04"]["problem"].replace("16 cm","24 cm"),E["16-06"]["problem"].replace("13 cm","3 cm"),E["15-08"]["problem"].replace("12 cm","30 cm"),E["13-02"]["problem"].replace("cách I","cách K")):
            self.assertFalse(chapter_v_options(p),p)
    def test_natural_variants_and_both_perpendicular_symbols(self):
        for token in ("⊥","⟂","vuông góc với"):
            p=E["14-04"]["problem"].replace("⟂",token).replace("10 cm","13 cm").replace("16 cm","10 cm")
            s=next(iter(construction_options(p).values()));self.assertAlmostEqual(math.dist(s["points"]["O"],s["points"]["H"]),12)
        p=E["13-02"]["problem"].replace("I","K").replace("A","P").replace("4 cm","7,5 cm")
        s=next(iter(construction_options(p).values()));self.assertEqual(set(s["points"]),{"K","P"});self.assertEqual(s["R"],7.5)


class ChapterVDialogueRepair(unittest.TestCase):
    cases={"13-02":("Điểm A nằm trên đường tròn (I).","IA=R"),
           "14-02":("Số đo cung lớn AB = 250°.","360 - 110 = 250"),
           "15-02":("S = 9π cm².","S = πR²n/360"),
           "16-06":("MA=12 cm.","MA²=OM²-OA²"),
           "17-02":("2 điểm chung","4 < 5 < 8")}
    def run_dialogue(self,ident,steps):
        e=E[ident];history=[];model={};outputs=[]
        for step in steps:
            history.append({"role":"student","text":step})
            r,source,m=ask_tutor(e["problem"],step,e["lesson"],history,len(outputs)+1,False,learner_model=model)
            history.append({"role":"assistant","text":r});model=m["learning"];outputs.append((r,source,m))
        return outputs
    def test_full_evidence_completes_only_after_reason_across_five_lessons(self):
        for ident,(claim,reason) in self.cases.items():
            with self.subTest(ident=ident):
                outputs=self.run_dialogue(ident,["Em chưa biết bắt đầu.",claim,reason])
                self.assertFalse(outputs[0][2]["lesson_completed"]);self.assertFalse(outputs[1][2]["lesson_completed"])
                r,_,m=outputs[2];self.assertTrue(m["lesson_completed"],r);self.assertTrue(m["session_closed"]);self.assertNotIn("?",r)
    def test_unknown_wrong_assistant_or_uncertain_evidence_never_certifies(self):
        for ident,(claim,reason) in self.cases.items():
            e=E[ident]
            for history,current in [([{"role":"assistant","text":claim}],reason),([{"role":"student","text":claim}],reason+"?"),([{"role":"student","text":claim}],reason+"; sai")]:
                with self.subTest(ident=ident,current=current):
                    _,_,m=ask_tutor(e["problem"],current,e["lesson"],history,2,False);self.assertFalse(m["lesson_completed"])
        for ident,wrong in {"13-02":"IA<R","14-02":"360-110=240","16-06":"MA²=OM²+OA²","17-02":"4<5<9"}.items():
            self.assertFalse(self.run_dialogue(ident,[self.cases[ident][0],wrong])[-1][2]["lesson_completed"])
    def test_stuck_questions_progress_in_all_lessons(self):
        for ident in self.cases:
            with self.subTest(ident=ident):
                turns=self.run_dialogue(ident,["Em chưa hiểu."]*4)
                replies=[r for r,_,_ in turns]
                self.assertEqual(len(set(replies)),4,replies)
                for r,_,m in turns:
                    self.assertLessEqual(r.count("?"),1);self.assertFalse(m["lesson_completed"])
        # Regression: B13 named point I/A must not be sent to a different O/M example.
        self.assertNotIn("OM",self.run_dialogue("13-02",["Em chưa hiểu."])[0][0])
    def test_DE2_calculating_Y_first_does_not_ask_for_X_before_reason(self):
        p="Từ Q ở ngoài (I; 6 cm), hai tiếp tuyến QX, QY có tiếp điểm X, Y. Biết IQ = 10 cm. Tính QX, QY và giải thích vì sao chúng bằng nhau."
        h=[{"role":"student","text":"QY² = IQ² - IY² = 100 - 36 = 64"}]
        r,ok=assess_approved_de2(p,"QY=8 cm",h);self.assertFalse(ok);self.assertIn("Phần tính QY",r);self.assertNotIn("Phần tính QX",r)
        h.append({"role":"student","text":"QY=8 cm"})
        r,ok=assess_approved_de2(p,"Vì QX,QY là hai tiếp tuyến từ Q nên QX=QY",h);self.assertFalse(ok);self.assertIn("kết quả cuối cùng cho QX",r)
        h.append({"role":"student","text":"Vì QX,QY là hai tiếp tuyến từ Q nên QX=QY"})
        r,ok=assess_approved_de2(p,"QX=8 cm",h);self.assertTrue(ok,r)

if __name__=="__main__":unittest.main()
