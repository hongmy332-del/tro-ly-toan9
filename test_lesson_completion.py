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

    def test_natural_language_b13_correct_and_complete(self):
        solution=(
            "Em đã hiểu. Vì OM = 3 cm nhỏ hơn bán kính R = 5 cm "
            "nên điểm M nằm trong đường tròn (O), không phải nằm ngoài. "
            "Em đã sửa lại kết luận của mình."
        )
        reply, completed=self.check(solution)
        self.assertTrue(completed, reply)

    def test_natural_language_b13_wrong_comparison_rejected(self):
        reply, completed=self.check(
            "Vì OM = 3 cm lớn hơn bán kính R = 5 cm "
            "nên điểm M nằm trong đường tròn (O)."
        )
        self.assertFalse(completed, reply)

    def test_natural_language_b13_wrong_conclusion_rejected(self):
        reply, completed=self.check(
            "Vì OM = 3 cm nhỏ hơn bán kính R = 5 cm "
            "nên điểm M nằm ngoài đường tròn (O)."
        )
        self.assertFalse(completed, reply)

    def test_natural_language_b13_negated_true_claim_rejected(self):
        reply, completed=self.check(
            "Vì OM = 3 cm nhỏ hơn bán kính R = 5 cm "
            "nên không phải M nằm trong đường tròn (O)."
        )
        self.assertFalse(completed, reply)

    def test_b13_corrected_answer_ends_dialogue_without_repeat(self):
        correct=(
            "Em đã hiểu. Vì OM = 3 cm nhỏ hơn bán kính R = 5 cm "
            "nên điểm M nằm trong đường tròn (O), không phải nằm ngoài. "
            "Em đã sửa lại kết luận của mình."
        )
        wrong=("Em thấy OM = 3 cm nhỏ hơn bán kính R = 5 cm "
               "nên em nghĩ điểm M nằm ngoài đường tròn (O).")
        messages=[
            {"role":"student","text":wrong},
            {"role":"assistant","text":"Em hãy kiểm tra lại kết luận vị trí M nhé?"},
            {"role":"student","text":correct},
        ]
        reply, source, meta=ask_tutor(PROBLEM,correct,"b13",messages,2,False)
        self.assertTrue(meta["lesson_completed"],reply)
        self.assertTrue(meta["session_closed"],reply)
        self.assertIn("hoàn thành",reply.lower())
        self.assertNotIn("kiểm tra lại dấu",reply.lower())
        self.assertIn("kiểm chứng toán học",source.lower())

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



B14_PROBLEM = (
    "Cho đường tròn (O; 10 cm), dây AB = 16 cm. "
    "Kẻ OH vuông góc với AB tại H. Tính độ dài đoạn thẳng OH."
)
B14_PROOF = (
    "Do OA = OB là hai bán kính và hai tam giác OHA và OHB vuông tại H "
    "có cạnh huyền OA = OB, cạnh OH chung, suy ra AH = HB, H là trung điểm AB. "
    "Do đó AH = AB : 2 = 16 : 2 = 8 cm. "
    "Xét tam giác OHA vuông tại H, theo Pythagore: "
    "OH² = OA² − AH² = 10² − 8² = 36. "
    "Suy ra OH = 6 cm. Vậy OH = 6 cm. "
    "Nếu đúng, hãy xác nhận em đã hoàn thành bài học và kết thúc hướng dẫn."
)


class B14CompletionTests(unittest.TestCase):
    def check(self, content, problem=B14_PROBLEM):
        return verify_lesson_completion("b14", problem, content)

    def test_b14_correct_proof(self):
        response, complete = self.check(B14_PROOF)
        self.assertTrue(complete, response)

    def test_b14_missing_proof_midpoint(self):
        content = (
            "Do OH vuông góc AB nên H là trung điểm AB. "
            "AH = AB : 2 = 16 : 2 = 8 cm. "
            "Xét tam giác OHA vuông tại H. "
            "OH² = OA² − AH² = 10² − 8² = 36. "
            "Suy ra OH = 6 cm."
        )
        result, complete = self.check(content)
        self.assertFalse(complete, result)

    def test_b14_rejects_wrong_ah(self):
        content = B14_PROOF.replace("16 : 2 = 8 cm", "16 : 2 = 9 cm")
        result, complete = self.check(content)
        self.assertFalse(complete, result)

    def test_b14_rejects_wrong_pythagorean_calculation(self):
        content = B14_PROOF.replace("10² − 8² = 36", "10² − 8² = 35")
        result, complete = self.check(content)
        self.assertFalse(complete, result)

    def test_b14_rejects_wrong_final_length(self):
        content = B14_PROOF.replace("OH = 6 cm", "OH = 7 cm")
        result, complete = self.check(content)
        self.assertFalse(complete, result)

    def test_b14_rejects_wrong_squaring(self):
        content = B14_PROOF.replace("10² − 8² = 36", "10 − 8 = 36")
        result, complete = self.check(content)
        self.assertFalse(complete, result)

    def test_b14_excludes_other_problem_types(self):
        result = self.check(B14_PROOF, "Cho đường tròn (O), góc AOB = 80°. Tính số đo cung nhỏ AB.")
        self.assertIsNone(result)

    def test_b14_integration_session_complete(self):
        prior = {"pedagogy_state": {"stage": "writing"}}
        reply, source, meta = ask_tutor(
            B14_PROBLEM, B14_PROOF, "b14",
            [{"role": "student", "text": B14_PROOF}],
            turn=6, use_ai=False, learner_model=prior, phase="S1",
        )
        self.assertTrue(meta["lesson_completed"], reply)
        self.assertTrue(meta["session_closed"], reply)


    def test_b14_wrong_work_conditional_finish_keeps_session_open(self):
        prior = {"pedagogy_state": {"stage": "writing"}}
        wrong = B14_PROOF.replace("10² − 8² = 36", "10² − 8² = 35").replace(
            "Nếu đúng, hãy xác nhận em đã hoàn thành bài học và kết thúc hướng dẫn.",
            "Nếu bài giải đúng, thầy/cô hãy xác nhận em đã hoàn thành bài học và kết thúc hướng dẫn.",
        )
        reply, source, meta = ask_tutor(
            B14_PROBLEM, wrong, "b14", [{"role": "student", "text": wrong}],
            turn=6, use_ai=False, learner_model=prior, phase="S1",
        )
        self.assertFalse(meta["lesson_completed"], reply)
        self.assertFalse(meta["session_closed"], reply)
        self.assertIn("sửa", reply)

    def test_b14_correct_work_conditional_finish_closes_session(self):
        prior = {"pedagogy_state": {"stage": "writing"}}
        correct = B14_PROOF.replace(
            "Nếu đúng, hãy xác nhận em đã hoàn thành bài học và kết thúc hướng dẫn.",
            "Nếu bài giải đúng, thầy/cô hãy xác nhận em đã hoàn thành bài học và kết thúc hướng dẫn.",
        )
        reply, source, meta = ask_tutor(
            B14_PROBLEM, correct, "b14", [{"role": "student", "text": correct}],
            turn=6, use_ai=False, learner_model=prior, phase="S1",
        )
        self.assertTrue(meta["lesson_completed"], reply)
        self.assertTrue(meta["session_closed"], reply)

    def test_b14_wrong_work_unconditional_stop_stops(self):
        prior = {"pedagogy_state": {"stage": "writing"}}
        wrong = B14_PROOF.replace("10² − 8² = 36", "10² − 8² = 35").replace(
            "Nếu đúng, hãy xác nhận em đã hoàn thành bài học và kết thúc hướng dẫn.",
            "Em muốn kết thúc hướng dẫn ngay.",
        )
        reply, source, meta = ask_tutor(
            B14_PROBLEM, wrong, "b14", [{"role": "student", "text": wrong}],
            turn=6, use_ai=False, learner_model=prior, phase="S1",
        )
        self.assertFalse(meta["lesson_completed"], reply)
        self.assertTrue(meta["session_closed"], reply)


if __name__ == "__main__":
    unittest.main()
