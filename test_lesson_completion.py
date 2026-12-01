import unittest
from lesson_completion import verify_lesson_completion
from circle_tutor import ask_tutor


PROBLEM = "Cho đường tròn (O; 5 cm) và điểm M thỏa mãn OM = 3 cm. Xác định vị trí của M so với đường tròn."
SOLUTION = (
    "Em trình bày bài giải hoàn chỉnh như sau: "
    "Cho đường tròn (O; 5 cm), ta có bán kính R = 5 cm và khoảng cách OM = 3 cm. "
    "Vì OM = 3 cm < R = 5 cm nên điểm M nằm trong đường tròn (O). "
    "Vậy điểm M nằm trong đường tròn (O), không thuộc đường tròn. "
    "Nếu đúng, hãy xác nhận em đã hoàn thành bài học và kết thúc hướng dẫn."
)


class LessonCompletionTests(unittest.TestCase):
    def check(self, solution, problem=PROBLEM, lesson="b13"):
        return verify_lesson_completion(lesson, problem, solution)

    def test_complete_b13_inside(self):
        response, completed = self.check(SOLUTION)
        self.assertTrue(completed, response)

    def test_reject_wrong_conclusion(self):
        response, completed = self.check(
            "OM = 3 cm, R = 5 cm. Vì OM = 3 cm < R = 5 cm nên điểm M nằm trên đường tròn (O).")
        self.assertFalse(completed, response)

    def test_reject_wrong_numeric_comparison(self):
        response, completed = self.check(
            "R = 5 cm và OM = 3 cm. Vì OM = 3 cm > R = 5 cm nên điểm M nằm trong đường tròn.")
        self.assertFalse(completed, response)

    def test_reject_changed_radius(self):
        response, completed = self.check(
            "R = 4 cm, OM = 3 cm. Vì OM = 3 cm < R = 4 cm nên M nằm trong đường tròn.")
        self.assertFalse(completed, response)

    def test_reject_missing_comparison(self):
        response, completed = self.check(
            "R = 5 cm, OM = 3 cm. Vậy điểm M nằm trong đường tròn.")
        self.assertFalse(completed, response)

    def test_reject_missing_conclusion(self):
        response, completed = self.check(
            "R = 5 cm, OM = 3 cm. Vì OM = 3 cm < R = 5 cm nên em đã hoàn thành.")
        self.assertFalse(completed, response)

    def test_reject_contradictory_conclusions(self):
        response, completed = self.check(
            "R = 5 cm, OM = 3 cm. Vì OM = 3 cm < R = 5 cm nên "
            "M nằm trong đường tròn. Vậy M nằm trên đường tròn.")
        self.assertFalse(completed, response)

    def test_reject_negation_of_correct_claim(self):
        response, completed = self.check(
            "R = 5 cm, OM = 3 cm. Vì OM = 3 cm < R = 5 cm nên "
            "M nằm trong đường tròn. Vậy M không nằm trong đường tròn.")
        self.assertFalse(completed, response)

    def test_no_assumption_other_b13_exercises(self):
        self.assertIsNone(self.check(
            SOLUTION,
            problem="Trong đường tròn (O), đường kính AB = 12 cm. M cách O 7 cm. Xác định vị trí M."
        ))

    def test_on_circle(self):
        result = self.check(
            "Cho (O; 5 cm), R = 5 cm, OM = 5 cm. Vì OM = 5 cm = R = 5 cm "
            "nên M thuộc đường tròn (O).",
            problem="Cho đường tròn (O; 5 cm), OM = 5 cm. Xác định vị trí điểm M."
        )
        self.assertIsNotNone(result)
        self.assertTrue(result[1], result[0])

    def test_outside_circle(self):
        result = self.check(
            "R = 5 cm, OM = 7 cm. Vì OM = 7 cm > R = 5 cm nên M nằm ngoài đường tròn.",
            problem="Cho đường tròn (O; 5 cm), OM = 7 cm. Xác định vị trí điểm M."
        )
        self.assertIsNotNone(result)
        self.assertTrue(result[1], result[0])

    def test_no_unsupported_lesson_certification(self):
        self.assertIsNone(self.check(SOLUTION, lesson="b14"))

    def test_integration_completes_and_closes(self):
        prior = {"pedagogy_state": {"stage": "writing"}}
        reply, source, meta = ask_tutor(
            PROBLEM, SOLUTION, "b13",
            [{"role":"student", "text":SOLUTION}],
            turn=6, use_ai=False, learner_model=prior, phase="S1",
        )
        self.assertTrue(meta["lesson_completed"], reply)
        self.assertTrue(meta["session_closed"], reply)
        self.assertIn("hoàn thành", reply.lower())

    def test_integration_wrong_does_not_complete(self):
        prior = {"pedagogy_state": {"stage": "writing"}}
        attempt = (
            "R = 5 cm, OM = 3 cm. Vì OM = 3 cm < R = 5 cm nên "
            "điểm M nằm trên đường tròn. "
            "Nếu đúng hãy xác nhận em đã hoàn thành bài học và kết thúc."
        )
        reply, source, meta = ask_tutor(
            PROBLEM, attempt, "b13",
            [{"role":"student", "text":attempt}],
            turn=6, use_ai=False, learner_model=prior, phase="S1",
        )
        self.assertFalse(meta["lesson_completed"], reply)
        self.assertFalse(meta["session_closed"], reply)


if __name__ == "__main__":
    unittest.main()
