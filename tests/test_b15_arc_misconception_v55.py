"""B15 partial-arc diagnostic, Socratic replies, audit and privacy."""
import json
import unittest

from b15_arc_misconception_v55 import (
    ERROR_AREA, ERROR_FRACTION, arc_length_error,
    arc_correction_hint, guided_arc_check,
)
from circle_curriculum import guess_lesson
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

PROBLEM=(
    "Cho đường tròn (O; 6 cm), cung nhỏ AB có số đo 60°. "
    "Tính độ dài cung nhỏ AB."
)
WRONG_AREA=(
    "Em tính độ dài cung AB bằng công thức π × 6² = 36π cm. "
    "Em làm như vậy có đúng không?"
)
WRONG_WHOLE="Em tính độ dài cung AB bằng chu vi đường tròn 2π × 6 = 12π cm."
WRONG_SYMBOLIC="Em ghi l = 2πR vì em muốn tính độ dài cung."
CORRECT="Em tính chu vi 2π × 6 trước, rồi lấy 60/360 của chu vi."
INTERMEDIATE="Em tính chu vi đường tròn là 12π cm; tiếp theo cần tính phần cung 60 độ."
DENIAL="Không dùng công thức πR² vì đây là diện tích, em cần tính độ dài cung."


class ArcLengthMisconceptionTests(unittest.TestCase):
    def test_arc_still_routes_to_b15(self):
        self.assertEqual(guess_lesson(PROBLEM)[0],"b15")

    def test_known_area_as_length_detected(self):
        self.assertEqual(arc_length_error(PROBLEM,WRONG_AREA,"b15"),ERROR_AREA)
        self.assertEqual(arc_length_error(
            PROBLEM, "Em lấy l = πR² để tính độ dài cung.", "b15"
        ),ERROR_AREA)
        self.assertEqual(arc_length_error(
            PROBLEM, "Em tính độ dài cung bằng π × 6².", "b15"
        ),ERROR_AREA)

    def test_known_missing_angle_fraction_detected(self):
        for step in (WRONG_WHOLE, WRONG_SYMBOLIC,
                     "Em tính l = 12π cm cho độ dài cung nhỏ AB."):
            with self.subTest(step=step):
                self.assertEqual(arc_length_error(PROBLEM,step,"b15"),ERROR_FRACTION)

    def test_correct_work_and_intermediate_not_flagged(self):
        for step in (
            CORRECT, INTERMEDIATE, DENIAL,
            "Em lúc đầu em nhầm l = πR², bây giờ dùng chu vi và nhân 60/360.",
            "Em tính l = 2π × 6 × 60/360 = 2π cm.",
            "Em tính độ dài cung bằng π × 6² thì sai, em đã sửa lại.",
            "Em chưa biết bắt đầu từ đâu.",
        ):
            with self.subTest(step=step):
                self.assertIsNone(arc_length_error(PROBLEM,step,"b15"))

    def test_other_tasks_and_full_circle_not_flagged(self):
        other="Cho hình quạt tròn bán kính 6 cm, góc ở tâm 60°. Tính diện tích hình quạt."
        full="Cho đường tròn (O; 6 cm), cung AB có số đo 360°. Tính độ dài cung AB."
        no_angle="Cho đường tròn (O; 6 cm), tính độ dài cung AB."
        for problem,lesson,step in (
            (other,"b15",WRONG_AREA),
            (full,"b15",WRONG_SYMBOLIC),
            (no_angle,"b15",WRONG_AREA),
            (PROBLEM,"b14",WRONG_AREA),
        ):
            with self.subTest(problem=problem,lesson=lesson):
                self.assertIsNone(arc_length_error(problem,step,lesson))

    def test_different_radius_no_overmatch(self):
        self.assertIsNone(arc_length_error(
            PROBLEM,"Em tính độ dài cung bằng π × 10².","b15"
        ))

    def test_both_fixed_hints_one_question_no_answer(self):
        for err in (ERROR_AREA,ERROR_FRACTION):
            with self.subTest(error=err):
                reply=arc_correction_hint(err)
                self.assertTrue(guided_arc_check(reply,err),reply)
                self.assertEqual(reply.count("?"),1)
                self.assertNotIn("2π cm",reply)

    def test_bad_hints_do_not_pass(self):
        for err in (ERROR_AREA,ERROR_FRACTION):
            bad="Đáp số là 2π cm, em nhớ công thức nhé."
            self.assertFalse(guided_arc_check(bad,err))

    def test_end_to_end_and_telemetry(self):
        for step,expected,flag in (
            (WRONG_AREA,ERROR_AREA,"b15_student_arc_area_formula"),
            (WRONG_WHOLE,ERROR_FRACTION,"b15_student_arc_missing_fraction"),
        ):
            with self.subTest(error=expected):
                history=[
                    {"role":"assistant","text":"Em đã thử cách nào?"},
                    {"role":"student","text":step},
                ]
                reply,source,meta=ask_tutor(
                    PROBLEM,step,"b15",history,1,True,phase="S1",
                )
                self.assertEqual(meta.get("b15_misconception"),expected)
                self.assertEqual(meta.get("b15_correction"),"deterministic_scaffold")
                self.assertEqual(meta.get("fallback_reason"),flag)
                self.assertFalse(meta["ai_used"])
                self.assertFalse(meta["lesson_completed"])
                self.assertIn("Kiểm chứng sai lầm B15",source)
                self.assertTrue(guided_arc_check(reply,expected))
                history.append({"role":"assistant","text":reply})
                audit=audit_turn(
                    lesson="b15",problem=PROBLEM,student_step=step,
                    reply=reply,messages=history,meta=meta,
                )
                self.assertEqual(audit["b15_student_error"],expected)
                self.assertEqual(audit["b15_teaching_response"],"scaffold_rule_passed")
                self.assertEqual(audit["status"],"guard_intervened")
                self.assertEqual(audit["flags"],[flag])
                report=event_from_turn(
                    revision="21a017ff",lesson="b15",phase="S1",turn=1,
                    source=source,meta=meta,use_ai=True,audit=audit,
                )
                self.assertEqual(report["b15_student_error"],expected)
                self.assertEqual(report["b15_teaching_response"],"scaffold_rule_passed")
                self.assertEqual(report["quality_flags"],[flag])
                self.assertEqual(report["channel"],"verifier")
                self.assertFalse(report["ai_used"])
                self.assertNotIn("Em tính",json.dumps(report,ensure_ascii=False))
                self.assertNotIn("36π",json.dumps(report,ensure_ascii=False))

    def test_bad_tutor_response_flagged_not_certified(self):
        result=audit_turn(
            lesson="b15",problem=PROBLEM,student_step=WRONG_AREA,
            reply="Em làm đúng rồi, kết quả là 36π cm!",
            messages=[{"role":"student","text":WRONG_AREA},
                      {"role":"assistant","text":"Em làm đúng rồi, kết quả là 36π cm!"}],
            meta={},
        )
        self.assertEqual(result["b15_student_error"],ERROR_AREA)
        self.assertEqual(result["b15_teaching_response"],"needs_review")
        self.assertIn("b15_guidance_needs_review",result["flags"])
        self.assertEqual(result["status"],"flagged_for_review")


if __name__ == "__main__":
    unittest.main()
