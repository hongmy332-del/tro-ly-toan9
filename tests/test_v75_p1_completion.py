"""HS pilot regression: completion must use checked student evidence, not AI praise."""
import unittest
from unittest.mock import patch

from lesson_completion import verify_p1_completion

P1 = ("Cho hai điểm X, Y cùng cách điểm I một khoảng 5 cm; "
      "lấy Z đối xứng X qua I. Hãy giải thích X, Y, Z có cùng thuộc một "
      "đường tròn tâm I không, nêu bán kính.")
STEPS = [
    "tôi không biết gì cả",
    "IZ=5cm",
    "IX=IZ=IY=5cm",
    "vậy 3 điểm này cách đều I nên 3 điểm này nằm trên đường tròn tâm I đúng bằng 5cm",
    "Bán kính bằng 5 cm",
]

def history(steps):
    return [{"role": "student", "text": step} for step in steps]

class P1Verifier(unittest.TestCase):
    def test_pilot_only_completes_after_all_answers(self):
        for ix, step in enumerate(STEPS):
            result = verify_p1_completion(P1, step, history(STEPS[:ix+1]))
            self.assertEqual(bool(result and result[1]), ix == len(STEPS)-1)
        self.assertTrue(verify_p1_completion(P1, STEPS[-1], history(STEPS[:-1]))[1])

    def test_renamed_points_decimal_and_reversed_lengths(self):
        p = ("Cho hai điểm A, B cùng cách điểm K một khoảng 7,5 cm; "
             "lấy C đối xứng A qua K. Hãy giải thích A, B, C có cùng thuộc một "
             "đường tròn tâm K không, nêu bán kính.")
        steps = ["AK=BK=CK=7.5cm", "C, A và B cùng thuộc đường tròn tâm K", "R=7,5 cm"]
        self.assertTrue(verify_p1_completion(p, steps[-1], history(steps))[1])

    def test_wrong_incomplete_or_uncertain_never_completes(self):
        for steps in (
            ["Bán kính bằng 5 cm"],
            [STEPS[2], STEPS[4]],
            [STEPS[3], STEPS[4]],
            [STEPS[2], STEPS[3], "Bán kính bằng 4 cm"],
            [STEPS[2], "X,Y,Z thuộc đường tròn tâm O", STEPS[4]],
            [STEPS[2], STEPS[3], "IZ=6cm", STEPS[4]],
            [STEPS[2], STEPS[3], "Bán kính bằng 5 cm?"],
            [STEPS[2], STEPS[3], "X,Y,Z không thuộc đường tròn tâm I", STEPS[4]],
            [STEPS[2], STEPS[3], "Em không chắc", STEPS[4]],
        ):
            with self.subTest(steps=steps):
                self.assertIsNone(verify_p1_completion(P1, steps[-1], history(steps)))

    def test_no_ai_evidence_and_no_unsupported_problem(self):
        ai_history = [{"role": "assistant", "text": s} for s in STEPS[:-1]]
        self.assertIsNone(verify_p1_completion(P1, STEPS[-1], ai_history))
        self.assertIsNone(verify_p1_completion(P1+" Tính thêm góc XIY.", STEPS[-1], history(STEPS)))
        self.assertIsNone(verify_p1_completion(P1.replace("5 cm", "0 cm"), STEPS[-1], history(STEPS)))

    def test_complete_single_turn(self):
        s = "Vì IX=IY=IZ=5 cm nên X,Y,Z cùng thuộc đường tròn tâm I; R=5 cm"
        self.assertTrue(verify_p1_completion(P1, s, [])[1])

class P1TutorIntegration(unittest.TestCase):
    def test_checked_completion_preempts_gemini_and_closes_session(self):
        from circle_tutor import ask_tutor
        for lesson in ("b13", None):
            with self.subTest(lesson=lesson):
                with patch("circle_tutor.generate_with_legacy_replacement", side_effect=AssertionError("Gemini must not be called")):
                    reply, source, meta = ask_tutor(
                        P1, STEPS[-1], lesson, history(STEPS), len(STEPS), True)
                self.assertTrue(meta["lesson_completed"])
                self.assertTrue(meta["session_closed"])
                self.assertTrue(meta["learning"]["lesson_completed"])
                self.assertTrue(meta["learning"]["session_closed"])
                self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])
                self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "concluded")
                self.assertIn("Bài giải đã hoàn thành", reply)
                self.assertNotIn("?", reply)
                self.assertFalse(meta["ai_used"])
