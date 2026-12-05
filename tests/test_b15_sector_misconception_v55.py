"""Sector-area misconception: narrow scope, no false alarm on intermediate."""
import json
import unittest

from b15_sector_misconception_v55 import (
    SECTOR_ERROR, sector_area_error, sector_correction_hint,
    guided_sector_check,
)
from circle_curriculum import guess_lesson
from circle_tutor import ask_tutor
from pedagogy_audit_v55 import audit_turn
from telemetry_v55 import event_from_turn

PROBLEM=(
    "Cho hình quạt tròn bán kính 6 cm, có góc ở tâm bằng 60°. "
    "Tính diện tích hình quạt tròn đó."
)
ERROR=(
    "Em tính diện tích hình quạt tròn bằng công thức "
    "S = π × 6² = 36π cm². Em nghĩ chỉ cần biết bán kính là đủ, "
    "không cần dùng góc 60 độ. Em làm như vậy đúng chưa?"
)
SYMBOLIC="Em tính diện tích hình quạt theo S = πR², đúng không?"
INTERMEDIATE=(
    "Em tính diện tích hình tròn S = π × 6² = 36π cm² "
    "trước, sau đó em lấy 60/360 để tính hình quạt."
)
CORRECT="Em tính diện tích hình quạt S = π × 6² × 60/360 = 6π cm²."
DENIAL="Em nhận ra công thức πR² không phải diện tích hình quạt, em đã sửa lại."


class B15SectorMisconceptionTests(unittest.TestCase):
    def test_example_classroom_error_detected(self):
        self.assertEqual(sector_area_error(PROBLEM,ERROR,"b15"),SECTOR_ERROR)
        self.assertEqual(sector_area_error(PROBLEM,SYMBOLIC,"b15"),SECTOR_ERROR)
        self.assertEqual(guess_lesson(PROBLEM)[0],"b15")

    def test_bare_intermediate_circle_area_is_not_flagged(self):
        for step in (
            INTERMEDIATE,
            "Em tính diện tích cả hình tròn trước S = π × 6² = 36π cm².",
            "Bước đầu em tính diện tích hình tròn là S = π × 6².",
            "Em biết diện tích cả hình tròn trước, tiếp theo lấy tỉ số góc.",
            CORRECT, DENIAL,
            "Em chỉ tính được diện tích hình tròn là π × 6², chưa biết phần quạt.",
            "Em chưa biết bắt đầu.",
            "Em lấy 60/360 diện tích hình tròn 36π cm² để tìm diện tích hình quạt.",
        ):
            with self.subTest(step=step):
                self.assertIsNone(sector_area_error(PROBLEM,step,"b15"))

    def test_out_of_scope_and_full_circle(self):
        full="Cho hình quạt tròn bán kính 6 cm, góc ở tâm bằng 360°. Tính diện tích."
        arc="Cho đường tròn (O; 6 cm), cung nhỏ AB 60°. Tính độ dài cung AB."
        annulus="Cho hai đường tròn đồng tâm bán kính 10 cm và 6 cm. Tính diện tích vành khuyên."
        for p,l in ((full,"b15"),(arc,"b15"),(annulus,"b15"),(PROBLEM,"b14")):
            with self.subTest(p=p,l=l):
                self.assertIsNone(sector_area_error(p,ERROR,l))

    def test_different_radius_not_flagged(self):
        self.assertIsNone(sector_area_error(
            PROBLEM,"Em tính diện tích hình quạt S = π × 9².","b15"
        ))

    def test_bad_answer_not_marked_as_pass(self):
        reply="Đúng rồi, đáp số là 36π cm²."
        self.assertFalse(guided_sector_check(reply))
        audit=audit_turn(
            lesson="b15",problem=PROBLEM,student_step=ERROR,
            reply=reply,messages=[
                {"role":"student","text":ERROR},
                {"role":"assistant","text":reply},
            ],meta={}
        )
        self.assertEqual(audit["b15_student_error"],SECTOR_ERROR)
        self.assertEqual(audit["b15_teaching_response"],"needs_review")
        self.assertIn("b15_guidance_needs_review",audit["flags"])
        self.assertEqual(audit["status"],"flagged_for_review")

    def test_socratic_scaffold_one_question_no_solution(self):
        reply=sector_correction_hint()
        self.assertEqual(reply.count("?"),1)
        self.assertTrue(guided_sector_check(reply))
        self.assertNotIn("6π cm²",reply)
        self.assertNotIn("60/360",reply)

    def test_end_to_end_and_privacy(self):
        history=[
            {"role":"assistant","text":"Em đã thử cách nào?"},
            {"role":"student","text":ERROR}
        ]
        reply,source,meta=ask_tutor(
            PROBLEM,ERROR,"b15",history,1,True,phase="S1",
        )
        self.assertEqual(meta.get("b15_misconception"),SECTOR_ERROR)
        self.assertEqual(meta.get("fallback_reason"),"b15_student_sector_full_circle")
        self.assertEqual(meta.get("b15_correction"),"deterministic_scaffold")
        self.assertFalse(meta["ai_used"])
        self.assertFalse(meta["lesson_completed"])
        self.assertIn("Kiểm chứng sai lầm B15",source)
        self.assertTrue(guided_sector_check(reply))
        history.append({"role":"assistant","text":reply})
        a=audit_turn(
            lesson="b15",problem=PROBLEM,student_step=ERROR,
            reply=reply,messages=history,meta=meta,
        )
        self.assertEqual(a["b15_student_error"],SECTOR_ERROR)
        self.assertEqual(a["b15_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(a["status"],"guard_intervened")
        self.assertEqual(a["flags"],["b15_student_sector_full_circle"])
        event=event_from_turn(
            revision="1a63e46a",lesson="b15",phase="S1",turn=1,
            source=source,meta=meta,use_ai=True,audit=a,
        )
        self.assertEqual(event["b15_student_error"],SECTOR_ERROR)
        self.assertEqual(event["b15_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(event["quality_flags"],["b15_student_sector_full_circle"])
        self.assertEqual(event["channel"],"verifier")
        self.assertFalse(event["ai_used"])
        serialized=json.dumps(event,ensure_ascii=False)
        for secret in ("Em tính", "36π", "API_KEY", "số đo"):
            self.assertNotIn(secret,serialized)


if __name__=="__main__":
    unittest.main()
