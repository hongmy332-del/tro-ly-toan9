"""V5.7 explicit-given diagram and no-premature-conclusion regression."""
import unittest
from math import sqrt
from geometry_diagram_v57 import match_diagram,render_diagram

PROBLEM=("Cho đường tròn (O), dây PQ không đi qua tâm. "
         "I là trung điểm của dây PQ. Tiếp tuyến tại P cắt đường thẳng OI ở M. "
         "Chứng minh MQ cũng là tiếp tuyến của đường tròn (O).")
class DrawingTests(unittest.TestCase):
    def test_b14_b16_geometry_and_no_answer_marks(self):
        s=match_diagram(PROBLEM,["b14","b16"])
        self.assertEqual(s["kind"],"pq")
        r,d=125.0,85.0
        off=sqrt(r*r-d*d)
        self.assertAlmostEqual(d*off+(-off)*d,0.0)
        drawing=render_diagram(s)
        for mark in (">O<",">P<",">Q<",">I<",">M<",'stroke-dasharray='):
            self.assertIn(mark,drawing)
        for false in ("90°","MP = MQ","MQ ⟂ OQ","đã chứng minh"):
            self.assertNotIn(false,drawing)
    def test_scaffold_stages(self):
        s=match_diagram(PROBLEM,["b14","b16"])
        a=render_diagram(s,0)
        self.assertNotIn(">P<",a)
        b=render_diagram(s,2)
        self.assertIn(">I<",b)
        self.assertNotIn(">M<",b)
        c=render_diagram(s,4,True)
        self.assertGreater(c.count('stroke-dasharray='),1)
    def test_no_invented_geometry_for_unknown(self):
        self.assertIsNone(match_diagram("Cho đường tròn, điểm A nằm ngoài, chứng minh tiếp tuyến",["b16"]))
        self.assertIsNone(match_diagram("Hai đường tròn (O) và (O') có R=4, r=1, d=9",["b17"]))
        self.assertIsNone(match_diagram("",[]))
    def test_simple_lesson_templates(self):
        a=match_diagram("Cho đường tròn (O), dây AB và H là trung điểm AB",["b14"])
        self.assertEqual(a["kind"],"ab_mid")
        self.assertIn(">H<",render_diagram(a))
        b=match_diagram("Cho đường tròn (O), kẻ tiếp tuyến tại A.",["b16"])
        self.assertEqual(b["kind"],"tangent")
        self.assertIn(">A<",render_diagram(b))
        with self.assertRaises(ValueError):
            render_diagram(b,20)
if __name__=="__main__":
    unittest.main()
