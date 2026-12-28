"""Independent oracles for new wording and compositional symmetry paths."""
import math
import random
import unittest
from geometry_general_fallback import general_options
from geometry_geogebra_v60 import construction_options, commands, render_geogebra
from sgk_geometry_fixtures import EMPTY_IMAGE_NOTE, CASES


class GeneralFallbackTests(unittest.TestCase):
    def test_renamed_symmetries(self):
        rng = random.Random(532)
        for i in range(60):
            o,a,b,c,d = rng.sample("ABCDEFGHIJKLMNOPQRSTUVWXYZ",5)
            axis = "t" if "T" not in (o,a,b,c,d) else "z" if "Z" not in (o,a,b,c,d) else "x"
            if axis.upper() in (o,a,b,c,d):axis="j"
            if axis.upper() in (o,a,b,c,d):axis="k"
            R = 3+i/4
            p = (f"Cho đường tròn tâm {o} bán kính {R} cm. Đường thẳng {axis} đi qua {o}. "
                 f"Điểm {a} thuộc ({o}) nhưng không thuộc {axis}. "
                 f"Gọi {b} là điểm đối xứng với {a} qua {axis}; "
                 f"{c} và {d} lần lượt là điểm đối xứng với {a} và {b} qua {o}. "
                 f"Chứng minh tứ giác {a}{b}{c}{d} là hình chữ nhật.")
            with self.subTest(i=i):
                s=next(iter(construction_options(p+EMPTY_IMAGE_NOTE).values()))
                self.assertEqual(s["general_fallback"],"symmetry")
                x=s["points"]
                for t in (a,b,c,d):self.assertAlmostEqual(math.dist(x[t],x[o]),R)
                self.assertAlmostEqual(x[a][0],x[b][0])
                self.assertAlmostEqual(x[a][1],-x[b][1])
                for u,v in ((a,c),(b,d)):
                    for j in (0,1): self.assertAlmostEqual((x[u][j]+x[v][j])/2,x[o][j])
                self.assertFalse(s["right_angles"])
                self.assertTrue(commands(s))
                self.assertIn("GGBApplet",render_geogebra(s))

    def test_renamed_wording(self):
        for R in range(3,23):
            for o,a,b,h,p in ("KABHM","TCDPQ","ZEFGI"):
                statement=(f"Cho đường tròn tâm {o} bán kính {R} cm. {a} và {b} nằm trên đường tròn ({o}). "
                           f"Gọi {h} là trung điểm {a}{b}. Gọi {p} là chân đường vuông góc hạ từ {h} xuống {o}{a}. Nối {h}{p}.")
                with self.subTest(R=R,o=o):
                    s=next(iter(construction_options(statement).values()))
                    self.assertEqual(s["general_fallback"],"wording")
                    x=s["points"]
                    for q in (a,b):self.assertAlmostEqual(math.dist(x[q],x[o]),R)
                    for j in (0,1):self.assertAlmostEqual(x[h][j],(x[a][j]+x[b][j])/2)
                    u=[x[h][j]-x[p][j] for j in (0,1)]
                    v=[x[a][j]-x[o][j] for j in (0,1)]
                    self.assertAlmostEqual(sum(i*j for i,j in zip(u,v)),0)
                    self.assertTrue(commands(s))
    def test_refusal(self):
        p="Cho đường tròn tâm K bán kính 5 cm. Đường thẳng t đi qua K. M thuộc (K) không thuộc t. N đối xứng với M qua t."
        self.assertTrue(general_options(p))
        for q in (p+" Biết MN = 999 cm.",p+" [Mô tả hình vẽ: M thuộc t.]",p.replace("qua t","qua điểm t"),p.replace("qua t","qua đường thẳng K"),p.replace("N đối xứng","M đối xứng"),p+" Chứng minh tứ giác MNPQ là hình chữ nhật.",p.replace("qua K","qua Z"),p.replace("5 cm","0 cm")):
            with self.subTest(q=q):self.assertFalse(general_options(q))
    def test_image_question_format(self):
        p=("Cho đường tròn (K), đường thẳng t đi qua K và điểm M thuộc (K) nhưng không thuộc t. "
           "Gọi N là điểm đối xứng với M qua t; P và Q lần lượt là điểm đối xứng với M và N qua K. "
           "a) Ba điểm N, P và Q có thuộc (K) không? Vì sao? b) Chứng minh tứ giác MNPQ là hình chữ nhật. "
           "c) Chứng minh rằng P và Q đối xứng với nhau qua t.")
        self.assertTrue(general_options(p))
        self.assertTrue(general_options(CASES[3])) # d and D are different objects
        self.assertTrue(construction_options(p))
        self.assertEqual(construction_options(p),construction_options(p+EMPTY_IMAGE_NOTE))
        self.assertFalse(general_options(p+" Biết MN = 999 cm."))

if __name__=="__main__":unittest.main()
