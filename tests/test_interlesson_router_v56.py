"""V5.6 linked lessons: verify multi-label candidates and curated retrieval."""
import json
import unittest
from unittest.mock import patch

from interlesson_router_v56 import detect_linked_lessons
from circle_curriculum import safe_teacher_context
from telemetry_v55 import event_from_turn

B14_B16 = (
    "Cho đường tròn (O), dây AB không đi qua tâm. Gọi H là trung điểm "
    "của AB. Qua A kẻ đường thẳng d vuông góc với OA. "
    "Chứng minh OH vuông góc AB và d là tiếp tuyến của đường tròn (O)."
)
B14_B15 = (
    "Cho đường tròn bán kính 9 cm, cung nhỏ AB có góc ở tâm AOB bằng "
    "120 độ. Tính số đo cung nhỏ AB và độ dài cung nhỏ AB."
)
B15_ONLY = (
    "Cho đường tròn bán kính 8 cm và góc ở tâm 72 độ. "
    "Tính độ dài cung tròn ứng với góc ở tâm đó."
)
B16_ONLY = (
    "Cho đường tròn (O; 5 cm). Đường thẳng a cách tâm O đúng 5 cm. "
    "Hỏi đường thẳng a có vị trí tương đối như thế nào?"
)
B15_ANNULUS = (
    "Một mảnh bìa hình vành khuyên giữa hai đường tròn đồng tâm "
    "có bán kính 9 cm và 4 cm. Tính diện tích mảnh bìa."
)
B16_ONLY_TANGENT = (
    "Cho đường tròn (O), điểm A thuộc đường tròn. Qua A kẻ "
    "đường thẳng t vuông góc OA. Chứng minh t là tiếp tuyến tại A."
)


class LinkedLessonsTests(unittest.TestCase):
    def test_two_distinct_mixed_problems(self):
        for task, expected in (
            (B14_B16, {"b14", "b16"}),
            (B14_B15, {"b14", "b15"}),
        ):
            with self.subTest(problem=task):
                r = detect_linked_lessons(task)
                self.assertEqual(set(r["lessons"]), expected)
                self.assertEqual(r["status"], "multi_lesson_candidate")
                self.assertIn(r["primary_lesson"], expected)
                self.assertEqual(r["verification"], "not_a_mathematical_proof")
                c = safe_teacher_context(task, r["primary_lesson"])
                self.assertEqual(set(c["linked_lessons"]), expected)
                self.assertEqual({x["lesson"] for x in c["matched_knowledge"]}, expected)
                self.assertTrue(c["linked_lesson_candidates_only"])
                self.assertFalse(c["knowledge_match_uncertain"])

    def test_single_lesson_not_overclassified(self):
        for task, expected in (
            (B15_ONLY, "b15"),
            (B15_ANNULUS, "b15"),
            (B16_ONLY_TANGENT, "b16"),
            (B16_ONLY, "b16"),
        ):
            with self.subTest(problem=task):
                r = detect_linked_lessons(task)
                self.assertEqual(r["lessons"], [expected])

    def test_unrecognized_problem_not_fake_certified(self):
        r = detect_linked_lessons("Giải bài tập chưa đọc rõ ký hiệu.")
        self.assertEqual(r["lessons"], [])
        self.assertIsNone(r["primary_lesson"])
        self.assertEqual(r["status"], "needs_confirmation")

    def test_teacher_override_only_affects_primary(self):
        r = detect_linked_lessons(B14_B16, "b14")
        self.assertEqual(r["primary_lesson"], "b14")
        self.assertEqual(set(r["lessons"]), {"b14", "b16"})
        r = detect_linked_lessons(B14_B16, "b15")
        self.assertEqual(r["primary_lesson"], "b15")
        self.assertEqual(set(r["lessons"]), {"b14", "b15", "b16"})

    def test_knowledge_does_not_depend_on_40_examples(self):
        with patch("circle_curriculum.retrieve", side_effect=AssertionError(
            "Cannot use answers in the 40 examples")):
            out = safe_teacher_context(B14_B16, "b16")
        self.assertEqual(set(out["linked_lessons"]), {"b14","b16"})
        self.assertTrue(all("answer" not in k for k in out["matched_knowledge"]))

    def test_telemetry_only_whitelisted_lesson_codes(self):
        ev = event_from_turn(
            revision="8a7d007f", lesson="b14", phase="S1", turn=1,
            source="Kiểm chứng toán học", use_ai=True,
            meta={"linked_lessons":["b14","b16","malicious",B14_B16]},
        )
        self.assertEqual(ev["linked_lessons"], ["b14","b16"])
        self.assertNotIn("Dây AB",json.dumps(ev,ensure_ascii=False))
        self.assertEqual(ev["lesson"], "b14")


if __name__=="__main__":
    unittest.main()
