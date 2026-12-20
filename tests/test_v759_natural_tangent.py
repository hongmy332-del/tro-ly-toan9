import unittest
import math
from geometry_practice_v758 import practice_options
from geometry_plan_v61 import verified_local_geometry

PROBLEM = "Cho đường tròn (O) bán kính 3 cm và điểm A nằm ngoài đường tròn sao cho OA = 5 cm. Từ A kẻ hai tiếp tuyến AB và AC với đường tròn (O), trong đó B, C là các tiếp điểm. a) Tính độ dài AB. b) Chứng minh OA vuông góc với BC."

class NaturalTangentTest(unittest.TestCase):
    def test_reported_problem(self):
        s = verified_local_geometry(PROBLEM)
        self.assertEqual(s["practice_family"], "P4")
        p = s["points"]
        for k in ("B", "C"):
            x,y = p[k]
            self.assertAlmostEqual(math.hypot(x,y),3)
            self.assertAlmostEqual(x*(5-x)-y*y,0)
        self.assertIn(("B","C"),s["segments"])
        self.assertEqual(len(s["right_angles"]),2)
        self.assertFalse(s["equal_segments"])
    def test_invalid(self):
        self.assertFalse(practice_options(PROBLEM.replace("OA = 5","OA = 2")))
        self.assertFalse(practice_options(PROBLEM.replace("B, C là","B, D là")))
    def test_variant(self):
        self.assertTrue(practice_options(PROBLEM.replace("3 cm","6 cm").replace("5 cm","10 cm").replace("kẻ","vẽ")))
