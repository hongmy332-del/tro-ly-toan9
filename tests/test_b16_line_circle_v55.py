"""B16 line vs circle misconception: all 3 distance cases and metadata."""
import json
import unittest

from b16_line_circle_v55 import (
    LESS, EQUAL, GREATER, line_circle_error, line_circle_hint,
    guided_line_circle_check,
)
from circle_curriculum import guess_lesson
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

P_LESS=(
    "Cho đường tròn (O; 5 cm), khoảng cách từ O đến đường thẳng a "
    "bằng 3 cm. a có bao nhiêu điểm chung với đường tròn?"
)
P_EQUAL=(
    "Đường tròn bán kính 4 cm, đường thẳng b cách tâm đúng 4 cm. "
    "b có vị trí nào với đường tròn?"
)
P_GREATER=(
    "Đường tròn (O; 6 cm), đường thẳng m cách tâm O một khoảng "
    "8 cm. Tìm số điểm chung."
)
W_LESS="Em thấy 3 nhỏ hơn 5 nên đường thẳng a là tiếp tuyến của đường tròn."
W_EQUAL="Em kết luận b cắt đường tròn ở hai điểm vì khoảng cách là 4 cm."
W_GREATER="Em nghĩ đường thẳng m là cát tuyến, cắt đường tròn tại 2 điểm."
C_LESS="Vì khoảng cách 3 cm nhỏ hơn bán kính 5 cm, a cắt tại 2 điểm."
C_EQUAL="b tiếp xúc đường tròn tại một điểm vì khoảng cách bằng bán kính."
C_GREATER="m không có điểm chung vì khoảng cách 8 cm lớn hơn bán kính 6 cm."


class B16LineCircleTests(unittest.TestCase):
    def test_all_three_wrong_claims(self):
        for p,s,expected in (
            (P_LESS,W_LESS,LESS),
            (P_EQUAL,W_EQUAL,EQUAL),
            (P_GREATER,W_GREATER,GREATER),
        ):
            with self.subTest(case=expected):
                self.assertEqual(line_circle_error(p,s,"b16"),expected)

    def test_real_streamlit_trial_d_equals_r_phrasing(self):
        # Exact wording from the teacher's live S1 test that bypassed the
        # guard in issue #5 on revision 1fc8b468.
        problem = (
            "Cho đường tròn có bán kính 4 cm. Đường thẳng b cách tâm "
            "của đường tròn đúng 4 cm. Hỏi đường thẳng b có vị trí "
            "tương đối như thế nào với đường tròn?"
        )
        wrong = (
            "Em thấy khoảng cách từ tâm đến đường thẳng b bằng bán kính "
            "4 cm nên đường thẳng b là cát tuyến, cắt đường tròn tại "
            "hai điểm. Em kết luận như vậy có đúng không?"
        )
        self.assertEqual(line_circle_error(problem, wrong, "b16"), EQUAL)

        history = [
            {"role": "assistant", "text": "Em đã thử cách nào?"},
            {"role": "student", "text": wrong},
        ]
        reply, source, meta = ask_tutor(
            problem, wrong, "b16", history, 1, True, phase="S1"
        )
        self.assertEqual(meta.get("fallback_reason"), "b16_student_distance_equal")
        self.assertEqual(meta.get("b16_misconception"), EQUAL)
        self.assertTrue(guided_line_circle_check(reply, EQUAL))
        self.assertFalse(meta["ai_used"])
        history.append({"role": "assistant", "text": reply})
        report = audit_turn(
            lesson="b16", problem=problem, student_step=wrong,
            reply=reply, messages=history, meta=meta,
        )
        self.assertEqual(report["b16_student_error"], EQUAL)
        self.assertEqual(report["b16_teaching_response"], "scaffold_rule_passed")
        self.assertEqual(report["status"], "guard_intervened")

    def test_other_unverified_distances_not_inferred(self):
        p = (
            "Cho đường tròn có bán kính 4 cm. Đường thẳng b đi qua B; "
            "đoạn OB dài 4 cm. Hỏi vị trí tương đối của b với đường tròn."
        )
        self.assertIsNone(line_circle_error(p, W_EQUAL, "b16"))

    def test_negated_intersection_is_explicit_disjoint_claim(self):
        self.assertEqual(line_circle_error(
            P_LESS,
            "Em nghĩ đường thẳng a không cắt nhau với đường tròn.",
            "b16",
        ), LESS)
        self.assertEqual(line_circle_error(
            P_LESS,
            "Em kết luận a không cắt đường tròn (O).",
            "b16",
        ), LESS)
        self.assertIsNone(line_circle_error(
            P_GREATER,
            "Em nghĩ đường thẳng m không cắt đường tròn.",
            "b16",
        ))

    def test_correct_claims_not_flagged(self):
        for p,s in (
            (P_LESS,C_LESS), (P_EQUAL,C_EQUAL), (P_GREATER,C_GREATER),
        ):
            with self.subTest(case=p):
                self.assertIsNone(line_circle_error(p,s,"b16"))

    def test_uncertain_and_quoted_wrong_claim_not_flagged(self):
        for s in (
            "Em đang phân vân a là tiếp tuyến hay cát tuyến.",
            "Em chưa biết đường thẳng có bao nhiêu điểm chung.",
            "Bạn em nói a là tiếp tuyến, em không đồng ý.",
            "Lúc đầu em nhầm a là tiếp tuyến, bây giờ em đã sửa lại.",
            "Nếu a là tiếp tuyến thì h phải bằng R, có đúng không?",
            "Em chỉ tính được 3 < 5, chưa biết kết luận.",
            "Em đang tìm khoảng cách từ O đến a.",
        ):
            with self.subTest(step=s):
                self.assertIsNone(line_circle_error(P_LESS,s,"b16"))

    def test_no_inference_from_arbitrary_segment_or_ambiguous_givens(self):
        p1="Cho đường tròn (O; 5 cm), OA = 3 cm. Hỏi vị trí đường thẳng a."
        p2="Cho đường tròn (O; 5 cm), h = 3 cm và h = 7 cm. Hỏi vị trí đường thẳng a."
        p3="Cho đường tròn (O; 5 cm), đường thẳng a cách tâm O một khoảng 3 cm."
        for p in (p1,p2):
            self.assertIsNone(line_circle_error(p,W_LESS,"b16"))
        self.assertEqual(line_circle_error(p3,W_LESS,"b16"),LESS)

    def test_other_lesson_or_other_topic_not_flagged(self):
        for p,lesson in (
            (P_LESS,"b17"),
            ("Cho hai đường tròn có bán kính R=5 cm, r=3 cm, d=4 cm. Hỏi số điểm chung.","b16"),
        ):
            self.assertIsNone(line_circle_error(p,W_LESS,lesson))

    def test_scaffold_is_one_question_not_full_solution(self):
        for e in (LESS,EQUAL,GREATER):
            with self.subTest(error=e):
                h=line_circle_hint(e)
                self.assertEqual(h.count("?"),1)
                self.assertTrue(guided_line_circle_check(h,e),h)
                self.assertNotIn("2 điểm chung",h)
                self.assertNotIn("0 điểm chung",h)

    def test_e2e_each_case_and_privacy(self):
        for p,step,e,flag in (
            (P_LESS,W_LESS,LESS,"b16_student_distance_less"),
            (P_EQUAL,W_EQUAL,EQUAL,"b16_student_distance_equal"),
            (P_GREATER,W_GREATER,GREATER,"b16_student_distance_greater"),
        ):
            with self.subTest(error=e):
                history=[
                    {"role":"assistant","text":"Em đã thử cách nào?"},
                    {"role":"student","text":step},
                ]
                reply,source,meta=ask_tutor(
                    p,step,"b16",history,1,True,phase="S1"
                )
                self.assertEqual(meta.get("b16_misconception"),e)
                self.assertEqual(meta.get("fallback_reason"),flag)
                self.assertEqual(meta.get("b16_correction"),"deterministic_scaffold")
                self.assertFalse(meta["ai_used"])
                self.assertFalse(meta["lesson_completed"])
                self.assertIn("Kiểm chứng sai lầm B16",source)
                self.assertTrue(guided_line_circle_check(reply,e))
                history.append({"role":"assistant","text":reply})
                audit=audit_turn(
                    lesson="b16",problem=p,student_step=step,
                    reply=reply,messages=history,meta=meta,
                )
                self.assertEqual(audit["b16_student_error"],e)
                self.assertEqual(audit["b16_teaching_response"],"scaffold_rule_passed")
                self.assertEqual(audit["flags"],[flag])
                self.assertEqual(audit["status"],"guard_intervened")
                event=event_from_turn(
                    revision="4c63c84f",lesson="b16",phase="S1",
                    turn=1,source=source,meta=meta,use_ai=True,audit=audit,
                )
                self.assertEqual(event["b16_student_error"],e)
                self.assertEqual(event["b16_teaching_response"],"scaffold_rule_passed")
                self.assertEqual(event["quality_flags"],[flag])
                self.assertEqual(event["channel"],"verifier")
                self.assertFalse(event["ai_used"])
                serialized=json.dumps(event,ensure_ascii=False)
                for private in ("Em thấy", "Em kết luận", "Em nghĩ", "đường thẳng a", "GEMINI_API_KEY"):
                    self.assertNotIn(private,serialized)

    def test_bad_response_not_certified(self):
        reply="Đúng rồi, em đã kết luận tiếp tuyến chính xác!"
        result=audit_turn(
            lesson="b16",problem=P_LESS,student_step=W_LESS,
            reply=reply,messages=[
                {"role":"student","text":W_LESS},
                {"role":"assistant","text":reply}
            ],meta={},
        )
        self.assertEqual(result["b16_student_error"],LESS)
        self.assertEqual(result["b16_teaching_response"],"needs_review")
        self.assertIn("b16_guidance_needs_review",result["flags"])
        self.assertEqual(result["status"],"flagged_for_review")


if __name__ == "__main__":
    unittest.main()
