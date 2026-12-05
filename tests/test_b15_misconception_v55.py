"""Conservative B15 annulus formula detector and opt-in metadata tests."""
import json
import unittest

from b15_misconception_v55 import (
    annulus_formula_misconception, correction_hint, guided_annulus_check
)
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

PROBLEM=(
    "Cho hai đường tròn đồng tâm O có bán kính lần lượt là 10 cm "
    "và 6 cm. Tính diện tích hình vành khuyên nằm giữa hai đường tròn."
)
WRONG=(
    "Em lấy hiệu hai bán kính trước: 10 − 6 = 4 cm. Sau đó em tính diện tích "
    "hình vành khuyên là S = π × 4² = 16π cm². Em làm như vậy đúng chưa?"
)
CORRECT=(
    "Em lấy hiệu diện tích hai hình tròn: "
    "S = π(10² − 6²) = 64π cm²."
)
FORMULA_WRONG="Em tính diện tích vành khuyên theo S = π(R-r)² có được không?"
UNRELATED="Em nghĩ diện tích hình quạt là S = π × 4²."
QUESTION="Em chưa biết diện tích hình vành khuyên tính ra sao."


class B15MisconceptionTests(unittest.TestCase):
    def test_known_student_error_detected(self):
        self.assertTrue(annulus_formula_misconception(PROBLEM,WRONG,"b15"))
        self.assertTrue(annulus_formula_misconception(PROBLEM,FORMULA_WRONG,"b15"))

    def test_valid_solution_and_uncertain_student_not_flagged(self):
        for step in (CORRECT,QUESTION,
                     "Em biết công thức này sai: công thức này sai S = π(R-r)².",
                     "S = π(R²-r²) là công thức em muốn dùng."):
            with self.subTest(step=step):
                self.assertFalse(annulus_formula_misconception(PROBLEM,step,"b15"))

    def test_not_sector_and_not_other_lesson(self):
        sector="Cho hình quạt tròn bán kính 10 cm, góc 60 độ. Tính diện tích."
        self.assertFalse(annulus_formula_misconception(sector,WRONG,"b15"))
        self.assertFalse(annulus_formula_misconception(PROBLEM,WRONG,"b14"))
        self.assertFalse(annulus_formula_misconception(PROBLEM,UNRELATED,"b15"))

    def test_scaffold_is_one_question_without_answer(self):
        reply=correction_hint()
        self.assertTrue(guided_annulus_check(reply))
        self.assertEqual(reply.count("?"),1)
        self.assertNotIn("64π",reply)

    def test_end_to_end_tutor_and_technical_report(self):
        hist=[
            {"role":"assistant","text":"Em đã thử cách nào?"},
            {"role":"student","text":WRONG},
        ]
        reply,source,meta=ask_tutor(PROBLEM,WRONG,"b15",hist,1,True,phase="S1")
        self.assertEqual(meta.get("fallback_reason"),
                         "b15_student_wrong_annulus_formula")
        self.assertEqual(meta.get("b15_correction"),"deterministic_scaffold")
        self.assertFalse(meta["ai_used"])
        self.assertFalse(meta["lesson_completed"])
        self.assertIn("Kiểm chứng sai lầm B15",source)
        self.assertTrue(guided_annulus_check(reply))
        self.assertNotIn("64π",reply)

        hist.append({"role":"assistant","text":reply})
        a=audit_turn(lesson="b15",problem=PROBLEM,
                     student_step=WRONG,reply=reply,messages=hist,meta=meta)
        self.assertEqual(a["b15_student_error"],"annulus_radius_difference_squared")
        self.assertEqual(a["b15_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(a["status"],"guard_intervened")
        self.assertEqual(a["flags"],["b15_student_wrong_annulus_formula"])

        report=event_from_turn(
            revision="d77ccd5a", lesson="b15", phase="S1",turn=1,
            source=source,meta=meta,use_ai=True,audit=a,
        )
        self.assertEqual(report["b15_student_error"],
                         "annulus_radius_difference_squared")
        self.assertEqual(report["b15_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(report["quality_status"],"guard_intervened")
        self.assertFalse(report["ai_used"])
        for sensitive in ("Em lấy hiệu", "64π", "STUDENT_NAME"):
            self.assertNotIn(sensitive,json.dumps(report,ensure_ascii=False))

    def test_bad_scaffold_requires_review_not_pass(self):
        reply="Đúng rồi em nhé, diện tích là 16π cm²."
        a=audit_turn(lesson="b15",problem=PROBLEM,student_step=WRONG,
                     reply=reply,
                     messages=[{"role":"student","text":WRONG},
                               {"role":"assistant","text":reply}],meta={})
        self.assertEqual(a["b15_teaching_response"],"needs_review")
        self.assertIn("b15_guidance_needs_review",a["flags"])
        self.assertEqual(a["status"],"flagged_for_review")


if __name__ == "__main__":
    unittest.main()
