"""B16 – an unsupported tangent-at-A proof, with no false certification."""
import json
import unittest

from b16_tangent_point_v55 import (
    ERROR, tangent_at_a_unjustified, tangent_point_hint,
    guided_tangent_point_check,
)
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

PROBLEM=(
    "Cho đường tròn (O; 5 cm). Điểm A được chọn sao cho OA = 7 cm. "
    "Qua A kẻ đường thẳng a vuông góc với OA tại A. "
    "Hỏi a có phải là tiếp tuyến của đường tròn (O) tại A không?"
)
STEP=(
    "Vì đường thẳng a vuông góc với OA tại A nên em kết luận "
    "a là tiếp tuyến của đường tròn (O) tại A. Em làm đúng không?"
)
NO_MEMBERSHIP=(
    "Cho đường tròn (O). Qua A kẻ đường thẳng a vuông góc với OA tại A. "
    "Có thể kết luận a là tiếp tuyến của đường tròn không?"
)
MEMBER=(
    "Cho đường tròn (O; 5 cm), A thuộc đường tròn (O). "
    "Qua A kẻ đường thẳng a vuông góc với OA tại A. "
    "Chứng minh a là tiếp tuyến của đường tròn (O) tại A."
)
RADIUS_EQUAL=(
    "Cho đường tròn (O; 5 cm), điểm A có OA = 5 cm. "
    "Qua A kẻ đường thẳng a vuông góc với OA tại A. "
    "Chứng minh a là tiếp tuyến của đường tròn tại A."
)


class B16TangentAtPointTests(unittest.TestCase):
    def test_missing_or_contradicted_membership_triggers(self):
        for problem in (PROBLEM,NO_MEMBERSHIP):
            with self.subTest(problem=problem):
                self.assertTrue(tangent_at_a_unjustified(problem,STEP,"b16"))

    def test_explicit_membership_suppresses_warning(self):
        for problem in (
            MEMBER, RADIUS_EQUAL,
            "Cho đường tròn (O). Biết OA=R. Qua A kẻ đường thẳng a "
            "vuông góc với OA tại A. Chứng minh a tiếp xúc đường tròn.",
            "Cho đường tròn (O), điểm A nằm trên đường tròn. "
            "Qua A kẻ đường thẳng a vuông góc với OA tại A. Chứng minh.",
        ):
            with self.subTest(problem=problem):
                self.assertFalse(tangent_at_a_unjustified(problem,STEP,"b16"))

    def test_no_false_positive_on_questions_or_self_correction(self):
        for step in (
            "Em chưa biết a có phải là tiếp tuyến tại A không.",
            "Em không đồng ý vì chưa thể kết luận a là tiếp tuyến tại A.",
            "Em nhận ra em đã nhầm, chưa đủ căn cứ kết luận tiếp tuyến tại A.",
            "Nếu a vuông góc với OA tại A thì có phải là tiếp tuyến không?",
            "Em chỉ biết a vuông góc với OA tại A.",
            "Bạn em cho rằng a là tiếp tuyến tại A vì vuông góc OA.",
        ):
            with self.subTest(student=step):
                self.assertFalse(tangent_at_a_unjustified(PROBLEM,step,"b16"))

    def test_other_lesson_or_unrelated_construction_not_flagged(self):
        self.assertFalse(tangent_at_a_unjustified(PROBLEM,STEP,"b17"))
        p=("Cho đường tròn (O). Đường thẳng a vuông góc với OA. "
           "Hỏi a có phải tiếp tuyến tại A?")
        self.assertFalse(tangent_at_a_unjustified(p,STEP,"b16"))

    def test_single_question_not_a_solution(self):
        hint=tangent_point_hint()
        self.assertEqual(hint.count("?"),1)
        self.assertTrue(guided_tangent_point_check(hint))
        self.assertNotIn("A không thuộc",hint)
        self.assertNotIn("5 cm",hint)
        self.assertNotIn("7 cm",hint)

    def test_wrong_teacher_reply_marked_for_review(self):
        reply="Đúng rồi, a là tiếp tuyến tại A vì a vuông góc với OA."
        audit=audit_turn(
            lesson="b16",problem=PROBLEM,student_step=STEP,
            reply=reply,messages=[
                {"role":"student","text":STEP},
                {"role":"assistant","text":reply},
            ],meta={}
        )
        self.assertEqual(audit["b16_student_error"],ERROR)
        self.assertEqual(audit["b16_teaching_response"],"needs_review")
        self.assertIn("b16_guidance_needs_review",audit["flags"])
        self.assertEqual(audit["status"],"flagged_for_review")

    def test_end_to_end_and_privacy(self):
        history=[
            {"role":"assistant","text":"Em đã thử lập luận như thế nào?"},
            {"role":"student","text":STEP},
        ]
        reply,source,meta=ask_tutor(
            PROBLEM,STEP,"b16",history,1,True,phase="S1"
        )
        self.assertEqual(meta.get("b16_misconception"),ERROR)
        self.assertEqual(meta.get("fallback_reason"),"b16_student_tangent_point")
        self.assertEqual(meta.get("b16_correction"),"deterministic_scaffold")
        self.assertFalse(meta["ai_used"])
        self.assertFalse(meta["lesson_completed"])
        self.assertIn("Kiểm chứng sai lầm B16",source)
        self.assertTrue(guided_tangent_point_check(reply))
        history.append({"role":"assistant","text":reply})
        audit=audit_turn(
            lesson="b16",problem=PROBLEM,student_step=STEP,
            reply=reply,messages=history,meta=meta
        )
        self.assertEqual(audit["b16_student_error"],ERROR)
        self.assertEqual(audit["b16_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(audit["flags"],["b16_student_tangent_point"])
        self.assertEqual(audit["status"],"guard_intervened")
        event=event_from_turn(
            revision="2cd30fb6",lesson="b16",phase="S1",turn=1,
            source=source,meta=meta,use_ai=True,audit=audit
        )
        self.assertEqual(event["channel"],"verifier")
        self.assertFalse(event["ai_used"])
        self.assertEqual(event["b16_student_error"],ERROR)
        self.assertEqual(event["b16_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(event["quality_flags"],["b16_student_tangent_point"])
        serialized=json.dumps(event,ensure_ascii=False)
        for fragment in (
            "Điểm A được chọn","Qua A kẻ", "Vì đường thẳng", "OA = 7",
            "GEMINI_API_KEY",
        ):
            self.assertNotIn(fragment,serialized)


if __name__=="__main__":
    unittest.main()
