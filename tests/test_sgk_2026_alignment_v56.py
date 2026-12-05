"""Narrow B16 SGK alignment and source-transparency regression."""
import unittest

from sgk_2026_alignment_v56 import (
    SCOPE, STATUS, B16_TERMS,
    unsafe_sgk_claim, safe_sgk_prompt,
)
from circle_curriculum import LESSONS, safe_teacher_context


class TextbookAlignmentTests(unittest.TestCase):
    def test_scope_is_chapter_v_and_disclaims_full_2026_verification(self):
        self.assertIn("Chương V", SCOPE)
        self.assertIn("not_full_2026_verification", STATUS)
        self.assertIn("hai tiếp tuyến cắt nhau", B16_TERMS)

    def test_catch_non_textbook_default_terminology(self):
        self.assertEqual(
            unsafe_sgk_claim("Đây là cát tuyến của đường tròn.","b16"),
            "b16_non_sgk_default_term"
        )
        self.assertEqual(
            unsafe_sgk_claim("Đây là cát tuyến.", "b14",["b16"]),
            "b16_non_sgk_default_term"
        )
        self.assertIsNone(unsafe_sgk_claim(
            "Đường thẳng a cắt đường tròn tại hai điểm.", "b16"))
        self.assertIsNone(unsafe_sgk_claim(
            "Đó là một đường thẳng đi qua hai điểm A B.", "b14"))

    def test_false_theorem_number_and_missing_hypothesis(self):
        self.assertEqual(
            unsafe_sgk_claim("Theo định lí 3 của Bài 16 về tiếp tuyến, ...","b16"),
            "b16_invented_theorem_number")
        self.assertEqual(
            unsafe_sgk_claim(
                "Cứ vuông góc với bán kính là tiếp tuyến.","b16"),
            "b16_missing_tangent_hypothesis")
        self.assertIsNone(unsafe_sgk_claim(
            "Để dùng định lí 1, cần điểm A thuộc đường tròn và "
            "đường thẳng vuông góc OA tại A.", "b16"))

    def test_safe_one_question_no_answer(self):
        for issue in (
            "b16_non_sgk_default_term",
            "b16_invented_theorem_number",
            "b16_missing_tangent_hypothesis",
        ):
            with self.subTest(issue=issue):
                text=safe_sgk_prompt(issue)
                self.assertEqual(text.count("?"),1)
                self.assertNotIn("cát tuyến",text)
                self.assertNotIn("Định lí 3",text)

    def test_approved_material_not_automatically_assumed_exact_2026_text(self):
        p="Cho đường tròn (O), từ M kẻ hai tiếp tuyến MA và MB."
        ctx=safe_teacher_context(p,"b16")
        self.assertEqual(ctx["sgk_alignment_status"],STATUS)
        self.assertIn("2026", ctx["sgk_alignment_status"])
        self.assertFalse(ctx["sgk_exact_2026_wording_verified"])
        self.assertEqual(LESSONS["b16"]["title"].split(" · ")[0], "Bài 16")


if __name__=="__main__":
    unittest.main()
