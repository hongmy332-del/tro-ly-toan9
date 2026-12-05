"""Regression tests for the B14 given-midpoint completion path.

Run: python -m unittest discover -s tests -p 'test_b14_midpoint_completion.py'
"""
import unittest

from lesson_completion import verify_lesson_completion, b14_midpoint_guidance


PROBLEM = (
    "Cho đường tròn (O; 10 cm), dây AB = 16 cm. "
    "Gọi H là trung điểm của dây AB. Tính độ dài OH."
)

FIRST_WRONG = "Em có AH = 8 cm. OH² = 10² − 8² = 35. Vậy OH = 6 cm."
CORRECTED = "Em tính lại được 10² − 8² = 100 − 64 = 36. Vậy OH = √36 = 6 cm."
FULL = (
    "Vì OA = OB nên tam giác OAB cân tại O. H là trung điểm của AB "
    "nên OH là đường trung tuyến ứng với đáy AB, do đó OH vuông góc với AB. "
    "Suy ra tam giác OHA vuông tại H. Ta có AH = AB/2 = 8 cm. "
    "Áp dụng định lý Pythagore: OH² = OA² − AH² = 100 − 64 = 36. "
    "Vậy OH = 6 cm."
)


def history(*turns):
    return [{"role": "student", "text": text} for text in turns]


class TestB14GivenMidpoint(unittest.TestCase):
    def test_wrong_subtraction_yields_relevant_hint(self):
        hint = b14_midpoint_guidance(PROBLEM, FIRST_WRONG, history(FIRST_WRONG))
        self.assertIsNotNone(hint)
        self.assertTrue(hint[2])
        self.assertIn("10", hint[0])
        self.assertIn("8", hint[0])
        self.assertNotIn("số đo cung", hint[0])

    def test_corrected_step_requests_geometry(self):
        hint = b14_midpoint_guidance(PROBLEM, CORRECTED,
                                     history(FIRST_WRONG, CORRECTED))
        self.assertIsNotNone(hint)
        self.assertFalse(hint[2])
        self.assertIn("vuông góc", hint[0])

    def test_no_auto_answer_or_completion_from_result_only(self):
        hint = b14_midpoint_guidance(PROBLEM, "Vậy OH = 6 cm.", history("Vậy OH = 6 cm."))
        self.assertIsNotNone(hint)
        self.assertFalse(hint[2])
        self.assertNotIn("hoàn thành", hint[0])

    def test_wrong_half_chord_prompts_half_chord(self):
        hint = b14_midpoint_guidance(PROBLEM, "AH = 9 cm. Em đang thử tính.", history("AH = 9 cm. Em đang thử tính."))
        self.assertIsNotNone(hint)
        self.assertTrue(hint[2])
        self.assertIn("AB : 2", hint[0])

    def test_wrong_arithmetic_not_completed(self):
        result = verify_lesson_completion("b14", PROBLEM, FIRST_WRONG,
                                          history(FIRST_WRONG))
        self.assertFalse(result is not None and result[1])

    def test_correct_number_without_reason_not_completed(self):
        result = verify_lesson_completion("b14", PROBLEM, CORRECTED,
                                          history(FIRST_WRONG, CORRECTED))
        self.assertFalse(result is not None and result[1])

    def test_full_solution_finishes_even_after_previous_error(self):
        result = verify_lesson_completion("b14", PROBLEM, FULL,
                                          history(FIRST_WRONG, CORRECTED, FULL))
        self.assertIsNotNone(result)
        self.assertTrue(result[1])
        self.assertIn("hoàn thành", result[0])

    def test_without_corrected_arithmetic_not_completed(self):
        almost = FULL.replace("100 − 64 = 36", "100 − 64 = 35")
        result = verify_lesson_completion("b14", PROBLEM, almost,
                                          history(almost))
        self.assertFalse(result is not None and result[1])

    def test_answer_only_not_completed(self):
        result = verify_lesson_completion("b14", PROBLEM, "OH = 6 cm.",
                                          history("OH = 6 cm."))
        self.assertFalse(result is not None and result[1])


if __name__ == "__main__":
    unittest.main()
