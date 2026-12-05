"""Conservative, metadata-only sư phạm quality audit tests for B13–B17."""
import unittest

from pedagogy_audit_v55 import audit_turn

PROBLEM_B14=("Cho đường tròn (O; 13 cm), dây AB = 10 cm. "
             "Gọi H là trung điểm của dây AB. Tính độ dài OH.")
STUDENT_B14=("Em biết H là trung điểm của dây AB và OA = OB, "
             "nhưng em chưa hiểu vì sao OH vuông góc với AB.")
BAD_B14=("Em hãy thử xét xem hai tam giác vuông OHA và OHB "
         "có cạnh huyền nào bằng nhau không?")
GOOD_B14=("Em hãy xét hai tam giác OHA và OHB. OA = OB, AH = HB, "
          "và OH là cạnh chung. Em có thể so sánh hai góc tại H không?")


class AuditTests(unittest.TestCase):
    def run_audit(self, lesson="b14", problem=PROBLEM_B14,
                  step=STUDENT_B14, reply=GOOD_B14, messages=None, meta=None):
        return audit_turn(lesson=lesson,problem=problem,student_step=step,
                          reply=reply,messages=messages or [{"role":"student","text":step},
                                                            {"role":"assistant","text":reply}],
                          meta=meta or {})

    def test_b14_circular_reasoning_detected(self):
        a=self.run_audit(reply=BAD_B14)
        self.assertEqual(a["status"],"flagged_for_review")
        self.assertIn("b14_circular_right_triangle",a["flags"])

    def test_b14_ccc_scaffold_not_flagged(self):
        a=self.run_audit()
        self.assertEqual(a["status"],"no_rule_triggered")
        self.assertEqual(a["flags"],[])

    def test_b14_safety_intervention_recorded(self):
        a=self.run_audit(meta={"fallback_reason":"b14_unproved_right_angle"})
        self.assertEqual(a["status"],"guard_intervened")
        self.assertIn("b14_blocked_ai_reply",a["flags"])

    def test_b14_given_perpendicular_is_not_circular(self):
        p="Cho đường tròn (O), OH vuông góc với AB tại H. Tính AH."
        a=self.run_audit(problem=p,reply=BAD_B14)
        self.assertNotIn("b14_circular_right_triangle",a["flags"])

    def test_shared_detector_applies_to_every_lesson(self):
        for lesson in ("b13","b14","b15","b16","b17"):
            with self.subTest(lesson=lesson):
                a=self.run_audit(lesson=lesson,reply=(
                    "Em hãy kiểm tra công thức? Em có thể viết bước kế? "
                    "Em có nghĩ đến điều kiện còn thiếu không?"
                ))
                self.assertIn("multiple_questions",a["flags"])
                self.assertEqual(a["scope"],"limited_rules")

    def test_repeated_prompt_detected(self):
        prev="Em hãy so sánh số đo của các góc tại H rồi suy ra quan hệ hai đường thẳng?"
        a=self.run_audit(
            lesson="b16",reply=prev,
            messages=[{"role":"assistant","text":prev},
                      {"role":"student","text":"Em chưa biết"},
                      {"role":"assistant","text":prev}]
        )
        self.assertIn("repeated_prompt",a["flags"])

    def test_not_evaluated_outside_scope(self):
        a=self.run_audit(lesson="other")
        self.assertEqual(a["status"],"not_evaluated")

    def test_content_never_returned(self):
        a=self.run_audit(step="STUDENT_PRIVATE_SENTENCE",
                         reply="TEACHER_PRIVATE_SENTENCE? " + GOOD_B14)
        blob=str(a)
        self.assertNotIn("PRIVATE",blob)
        self.assertEqual(set(a),{"status","flags","scope","b14_student_error",
                                 "b14_teaching_response","b15_student_error",
                                 "b15_teaching_response",
                                 "b16_student_error", "b16_teaching_response"})


if __name__ == "__main__":
    unittest.main()
