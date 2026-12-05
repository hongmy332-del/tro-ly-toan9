"""B16 two tangents: missing premise, good cases and privacy."""
import json
import unittest

from b16_two_tangents_v55 import (
    ERROR, two_tangents_unjustified, two_tangents_hint,
    guided_two_tangents_check,
)
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn
from circle_curriculum import lesson_exercises

PROBLEM=(
    "Cho đường tròn (O), điểm M nằm ngoài đường tròn. "
    "Kẻ MA là tiếp tuyến tại A. Lấy điểm B bất kì thuộc đường tròn (O), "
    "B khác A rồi nối MB. Có thể kết luận MA = MB không? Vì sao?"
)
STEP=(
    "Vì MA và MB cùng xuất phát từ M nên theo tính chất hai tiếp tuyến "
    "cắt nhau, em kết luận MA = MB. Em làm như vậy đúng không?"
)
GOOD_PROBLEM=(
    "Cho đường tròn (O), điểm M ngoài đường tròn. "
    "Từ M kẻ hai tiếp tuyến MA và MB tại A và B. "
    "Hỏi MA có bằng MB không?"
)
GOOD_VARIANT=(
    "Cho đường tròn (O), M nằm ngoài đường tròn. "
    "MA và MB là hai tiếp tuyến tại A và B. "
    "Biết MA = 7 cm, tính MB."
)


class B16TwoTangentsTests(unittest.TestCase):
    def test_insufficient_tangent_premise_detected(self):
        self.assertTrue(two_tangents_unjustified(PROBLEM,STEP,"b16"))
        self.assertTrue(two_tangents_unjustified(
            PROBLEM,
            "Vì hai đoạn MA, MB cùng xuất phát từ M nên em suy ra MA = MB.",
            "b16",
        ))

    def test_normalized_arbitrary_point_b_not_tangent(self):
        # Verify the exact B-bat-ki text used in the teacher's trial.
        self.assertTrue(two_tangents_unjustified(PROBLEM,STEP,"b16"))

    def test_valid_two_tangents_not_flagged(self):
        for p in (GOOD_PROBLEM,GOOD_VARIANT):
            with self.subTest(problem=p):
                self.assertFalse(two_tangents_unjustified(p,STEP,"b16"))
        self.assertFalse(two_tangents_unjustified(PROBLEM,STEP,"b17"))
        self.assertFalse(two_tangents_unjustified(
            "Cho đường tròn (O), M ở ngoài. Nối MA và MB với A, B thuộc đường tròn.",
            STEP,"b16",
        ))

    def test_uncertain_or_corrected_claims_not_flagged(self):
        for step in (
            "Em chưa biết MA có bằng MB không.",
            "Em nghĩ chưa đủ điều kiện để kết luận MA = MB.",
            "Em không thể suy ra MA = MB nếu chưa biết MB là tiếp tuyến.",
            "Em chỉ biết MA là tiếp tuyến, còn MB thì chưa rõ.",
            "Nếu MB cũng là tiếp tuyến thì mới suy ra MA = MB.",
            "Bạn em nói MA = MB vì cùng xuất phát từ M.",
            "Em đã chứng minh MB là tiếp tuyến nên áp dụng tính chất hai "
            "tiếp tuyến suy ra MA = MB.",
        ):
            with self.subTest(step=step):
                self.assertFalse(two_tangents_unjustified(PROBLEM,step,"b16"))

    def test_socratic_hint_one_question_no_solution(self):
        h=two_tangents_hint()
        self.assertEqual(h.count("?"),1)
        self.assertTrue(guided_two_tangents_check(h))
        self.assertNotIn("MA = MB",h)
        self.assertNotIn("MB là tiếp tuyến",h)

    def test_known_correct_b16_example_untouched(self):
        samples=lesson_exercises("b16")
        self.assertTrue(any("hai tiếp tuyến" in e["title"].lower() for e in samples))
        p=next(e["problem"] for e in samples if "hai tiếp tuyến" in e["title"].lower())
        self.assertFalse(two_tangents_unjustified(p,STEP,"b16"))

    def test_bad_reply_needs_review(self):
        reply="Đúng rồi, vì cùng từ M nên MA = MB."
        a=audit_turn(
            lesson="b16",problem=PROBLEM,student_step=STEP,
            reply=reply,messages=[
                {"role":"student","text":STEP},
                {"role":"assistant","text":reply},
            ],meta={},
        )
        self.assertEqual(a["b16_student_error"],ERROR)
        self.assertEqual(a["b16_teaching_response"],"needs_review")
        self.assertIn("b16_guidance_needs_review",a["flags"])
        self.assertEqual(a["status"],"flagged_for_review")

    def test_end_to_end_and_metadata_allowlist(self):
        h=[{"role":"assistant","text":"Em thử nêu căn cứ của mình."},
           {"role":"student","text":STEP}]
        reply,source,meta=ask_tutor(
            PROBLEM,STEP,"b16",h,1,True,phase="S1"
        )
        self.assertEqual(meta.get("b16_misconception"),ERROR)
        self.assertEqual(meta.get("fallback_reason"),"b16_student_two_tangents")
        self.assertEqual(meta.get("b16_correction"),"deterministic_scaffold")
        self.assertFalse(meta["ai_used"])
        self.assertFalse(meta["lesson_completed"])
        self.assertIn("Kiểm chứng sai lầm B16",source)
        self.assertTrue(guided_two_tangents_check(reply))
        h.append({"role":"assistant","text":reply})
        a=audit_turn(
            lesson="b16",problem=PROBLEM,student_step=STEP,
            reply=reply,messages=h,meta=meta,
        )
        self.assertEqual(a["b16_student_error"],ERROR)
        self.assertEqual(a["b16_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(a["flags"],["b16_student_two_tangents"])
        self.assertEqual(a["status"],"guard_intervened")
        e=event_from_turn(
            revision="0d786745",lesson="b16",phase="S1",turn=1,
            source=source,meta=meta,use_ai=True,audit=a,
        )
        self.assertEqual(e["channel"],"verifier")
        self.assertFalse(e["ai_used"])
        self.assertEqual(e["b16_student_error"],ERROR)
        self.assertEqual(e["b16_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(e["quality_flags"],["b16_student_two_tangents"])
        serialized=json.dumps(e,ensure_ascii=False)
        for secret in ("B khác A", "cùng xuất phát", "em kết luận", "PRIVATE", "GEMINI_API_KEY"):
            self.assertNotIn(secret,serialized)


if __name__=="__main__":
    unittest.main()
