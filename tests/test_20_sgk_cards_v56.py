"""Teacher-curated Chương V – consistent card audit, terminology and 40 examples."""
import json
import unittest

from circle_curriculum import LESSONS, EXERCISES, safe_teacher_context
from open_curriculum_v56 import load_knowledge, retrieve_open_knowledge


class CardsSGKAudit(unittest.TestCase):
    def test_20_cards_have_sample_pages_and_no_false_2026_attestation(self):
        cards=load_knowledge()
        self.assertEqual(len(cards),20)
        self.assertEqual([len([c for c in cards if c["lesson"]==lid])
                          for lid in LESSONS],[4,4,4,4,4])
        for c in cards:
            with self.subTest(card=c["id"]):
                a=c["audit"]
                self.assertEqual(a["sample_check"],"cross_checked_to_2023_sample")
                self.assertEqual(a["print_2026_verification"],"not_independently_verified")
                self.assertIn(a["statement_class"],(
                    "sgk_concept","sgk_observation","sgk_theorem","sgk_formula",
                    "cross_lesson_derivation","teacher_derived_from_exercise",
                    "teacher_derived_from_example","teacher_pedagogy"
                ))
                self.assertIn("BanMau",a["source_url"])
                self.assertEqual(
                    next(text for title,text in LESSONS[c["lesson"]]["concepts"]
                         if title==c["title"]),
                    c["content"], "Core drifted from audited open card"
                )
                self.assertNotIn('"answer":',json.dumps(c,ensure_ascii=False))

    def test_correct_b15_formula_and_domain(self):
        cards={c["id"]:c["content"] for c in load_knowledge()}
        self.assertIn("R > r > 0",cards["b15-k3"])
        self.assertNotIn("r ≥ 0",cards["b15-k3"])
        self.assertIn("lR/2",cards["b15-k2"])
        self.assertIn("0 ≤ n ≤ 360",cards["b15-k1"])

    def test_b16_theorems_and_conditions(self):
        c={c["id"]:c["content"] for c in load_knowledge()}
        self.assertIn("Định lí 1",c["b16-k2"])
        self.assertIn("A thuộc (O)",c["b16-k2"])
        self.assertIn("Định lí 2",c["b16-k3"])
        for x in ("MA = MB","MO phân giác góc AMB","OM phân giác góc AOB"):
            self.assertIn(x,c["b16-k3"])

    def test_b17_distinct_circles_and_sgk_wording(self):
        c={c["id"]:c["content"] for c in load_knowledge()}
        self.assertIn("phân biệt",c["b17-k1"])
        self.assertIn("phân biệt",c["b17-k2"])
        self.assertNotIn("trùng nhau",c["b17-k2"])
        self.assertIn("ngoài nhau",c["b17-k3"])
        self.assertIn("đựng",c["b17-k3"])
        self.assertEqual(len(EXERCISES),40)
        self.assertEqual(len({e["id"] for e in EXERCISES}),40)
        e={x["id"]:x for x in EXERCISES}
        self.assertEqual(e["17-04"]["title"],"Hai đường tròn ngoài nhau")
        self.assertEqual(e["17-05"]["title"],"Một đường tròn đựng đường tròn kia")

    def test_b14_not_silently_assume_right_triangle(self):
        c={c["id"]:c["content"] for c in load_knowledge()}
        self.assertIn("không được mặc nhiên coi OH vuông góc AB",c["b14-k3"])
        self.assertIn("không phải định lí riêng",c["b14-k3"])
        self.assertIn("đường kính là dây cung lớn nhất",c["b14-k4"])

    def test_one_unseen_task_retrieval_provides_audited_cards_not_solutions(self):
        p=("Cho đường tròn (O), dây PQ không đi qua tâm, I là trung điểm "
           "dây PQ; đường thẳng qua P là tiếp tuyến của đường tròn. "
           "Chứng minh tiếp tuyến tại Q đi qua giao điểm M.")
        ctx=safe_teacher_context(p,"b16")
        self.assertIn("b14",ctx["linked_lessons"])
        self.assertIn("b16",ctx["linked_lessons"])
        self.assertTrue(ctx["matched_knowledge"])
        for item in ctx["matched_knowledge"]:
            self.assertTrue(item["sgk_sample_checked"])
            self.assertFalse(item["sgk_2026_print_checked"])
            self.assertNotIn("answer",item)
        self.assertFalse(ctx["sgk_exact_2026_wording_verified"])


if __name__=="__main__":
    unittest.main()
