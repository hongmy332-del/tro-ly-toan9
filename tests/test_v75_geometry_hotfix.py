"""V7.5.7 regression: exact production report and a bounded language family."""
import math
import re
import unittest
from geometry_extended_v61 import parse_extended_geometry
from geometry_geogebra_v60 import construction_options,commands,measurement_layout_geometry,render_geogebra
from geometry_plan_v61 import verified_local_geometry,GeometryPlanError

PROBLEM=("Cho đường tròn (O; 5 cm) và đường thẳng d cách tâm O một khoảng 3 cm. "
         "Xác định vị trí tương đối của đường thẳng d và đường tròn. "
         "Vẽ hình minh họa. Em chưa biết bắt đầu từ đâu.")

def assert_geometry(test,spec,o,line,R,d):
    test.assertEqual(spec["kind"],"structured")
    test.assertEqual(spec["circles"],[(o,R)])
    test.assertEqual(spec["points"],{o:(0.,0.)})
    test.assertFalse(spec["review_required"])
    ((x,y),(u,v)),=spec["display_lines"]
    # Perpendicular distance to a line; independent calculation.
    test.assertAlmostEqual(abs(x*v-y*u)/math.hypot(u-x,v-y),d)
    test.assertEqual(y,v)
    test.assertGreater(u,x)
    layout=measurement_layout_geometry(spec)
    test.assertEqual([item["text"] for item in layout["measurements"]],[f"{R:g} cm",f"{d:g} cm",line])
    test.assertEqual(len(layout["right_markers"]),int(d>0))
    test.assertTrue(any("=Line(" in c for c in commands(spec)))
    test.assertNotIn("điểm chung"," ".join(spec["details"]))

class NaturalLineCircle(unittest.TestCase):
    def test_exact_live_report(self):
        spec=verified_local_geometry(PROBLEM)
        options=construction_options(PROBLEM)
        self.assertEqual(len(options),1)
        self.assertEqual(next(iter(options.values())),spec)
        assert_geometry(self,spec,"O","d",5,3)
        self.assertIn("c=Circle(O,5)",commands(spec))
        self.assertIn("q2=Segment((0,0),(0,3))",commands(spec))
        self.assertIn("l1=Line((-6.5,3),(6.5,3))",commands(spec))
        html=render_geogebra(spec)
        self.assertIn("c=Circle(O,5)",html)
        self.assertIn("l1=Line((-6.5,3),(6.5,3))",html)
        self.assertNotIn(PROBLEM,html)

    def test_natural_phrasing_matrix(self):
        count=0
        for o,line,R in [("O","d",5),("K","a",6.5),("M","b",4)]:
            for d in (0,R/2,R,R+2):
                for join in (" và ",". ",", "):
                    for wording in ("cách {o} {d} cm","cách tâm {o} một khoảng {d} cm","cách tâm {o} một khoảng bằng {d} cm"):
                        head=f"Cho đường tròn ({o}; {R:g} cm)"+join+f"đường thẳng {line} "+wording.format(o=o,d=f"{d:g}")
                        for goal in ("",f" ({o})"):
                            p=head+f". Xác định vị trí tương đối của đường thẳng {line} và đường tròn{goal}. Vẽ hình minh họa. Em chưa biết bắt đầu từ đâu."
                            with self.subTest(p=p):
                                assert_geometry(self,next(iter(construction_options(p).values())),o,line,R,d)
                            count+=1
        self.assertEqual(count,216)

    def test_do_not_ignore_relations_or_guess(self):
        head="Cho đường tròn (O; 5 cm) và đường thẳng d cách tâm O một khoảng 3 cm."
        goal=" Xác định vị trí tương đối của đường thẳng d và đường tròn."
        invalid=[
            head.replace("tâm O","tâm K")+goal,
            head.replace("3 cm","-3 cm")+goal,
            head.replace("5 cm","0 cm")+goal,
            head.replace("3 cm","10001 cm")+goal,
            head.replace("3 cm","3 m")+goal,
            head+" Đường thẳng d cách tâm O 4 cm."+goal,
            head+" Đường thẳng d đi qua O."+goal,
            head+" Vẽ hình minh họa có điểm A thuộc đường tròn."+goal,
            head+" Em chưa biết bắt đầu từ đâu, biết thêm d cách O 7 cm."+goal,
            head+goal.replace("đường thẳng d","đường thẳng a"),
            head+goal.replace("và đường tròn","và đường tròn (K)"),
            head+" Tính độ dài AB.",
            head+" Vẽ hình minh họa.",
            head+goal+" Cho thêm đường thẳng a cách O 2 cm.",
        ]
        for p in invalid:
            with self.subTest(p=p):
                self.assertEqual(construction_options(p),{})
                with self.assertRaises(GeometryPlanError):verified_local_geometry(p)

if __name__=="__main__":unittest.main()
