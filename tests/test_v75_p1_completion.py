"""HS pilot regression: completion must use checked student evidence, not AI praise."""
import unittest
from unittest.mock import patch

from lesson_completion import verify_p1_completion, p1_dialogue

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


class P1NoLoop(unittest.TestCase):
    def test_short_membership_reply_after_existing_gemini_question(self):
        turns = history(["IZ=5cm", "IX=IY=IZ=R=5cm"])
        turns.append({"role":"assistant","text":
            "Em đã nêu các khoảng cách IX, IY, IZ đều bằng 5 cm và bằng bán kính R "
            "của đường tròn tâm I. Vậy theo định nghĩa đường tròn, ta suy ra điều gì về ba điểm này?"})
        result = p1_dialogue(P1, "thuộc 1 đường tròn", turns)
        self.assertTrue(result[1])
        self.assertIn("Bài giải đã hoàn thành", result[0])

    def test_one_missing_step_and_short_numeric_replies(self):
        turns = []
        for step, expected in [
            ("Em chưa biết", "IZ bằng bao nhiêu"),
            ("5cm", "có cùng thuộc đường tròn tâm I không"),
            ("thuộc 1 đường tròn", "Bán kính của đường tròn tâm I bằng bao nhiêu"),
            ("5", "Bài giải đã hoàn thành"),
        ]:
            with self.subTest(step=step):
                turns.append({"role":"student","text":step})
                reply, done = p1_dialogue(P1, step, turns)
                self.assertIn(expected, reply)
                self.assertEqual(done, step == "5")
                self.assertEqual(reply.count("?"), 0 if done else 1)
                turns.append({"role":"assistant","text":reply})

    def test_yes_no_reply_does_not_reopen_checked_length(self):
        turns = history(["IZ=5cm","R=5cm"])
        reply, done = p1_dialogue(P1, "R=5cm", turns)
        self.assertFalse(done)
        turns.append({"role":"assistant","text":reply})
        self.assertTrue(p1_dialogue(P1, "có", turns)[1])
        retry, done = p1_dialogue(P1, "không", turns)
        self.assertFalse(done)
        self.assertIn("có cùng thuộc",retry)
        self.assertNotIn("IZ bằng bao nhiêu",retry)

    def test_explicit_finish_with_checked_prior_evidence(self):
        self.assertTrue(p1_dialogue(P1, "Em muốn kết thúc", history(STEPS),
                                    end_requested=True)[1])
        self.assertFalse(p1_dialogue(P1, "Em muốn kết thúc", history(STEPS[:2]),
                                     end_requested=True)[1])

    def test_resumed_gemini_context_bare_numbers(self):
        turns = [
            {"role":"assistant","text":"Từ giả thiết đối xứng, IZ bằng bao nhiêu?"},
            {"role":"student","text":"5cm"},
            {"role":"assistant","text":"Bán kính của đường tròn bằng bao nhiêu?"},
            {"role":"student","text":"5 cm"},
            {"role":"assistant","text":"Theo định nghĩa đường tròn, ta suy ra điều gì về ba điểm này?"},
        ]
        self.assertTrue(p1_dialogue(P1, "thuộc 1 đường tròn", turns)[1])

    def test_out_of_order_radius_and_length_accepted(self):
        turns = history(["Bán kính bằng 5 cm", "IZ=IX"])
        reply, done = p1_dialogue(P1, "IZ=IX", turns)
        self.assertFalse(done)
        self.assertIn("có cùng thuộc đường tròn tâm I không", reply)
        turns.append({"role":"assistant","text":reply})
        self.assertTrue(p1_dialogue(P1, "thuộc 1 đường tròn", turns)[1])

    def test_verbal_equalities_and_number_with_radius(self):
        for first in ("IZ bằng 5 cm", "IX, IY, IZ đều bằng 5cm", "IZ=XI"):
            turns = history([first, "X,Y,Z cùng thuộc đường tròn tâm I"])
            self.assertTrue(p1_dialogue(P1,"R=5",turns)[1])
        self.assertTrue(p1_dialogue(P1,"X,Y,Z cùng thuộc đường tròn tâm I",
                                    history(["IX=IY=IZ=5cm=R"]))[1])

    def test_no_false_completion_on_wrong_fact_or_unrelated_question(self):
        for turns, step, expected in [
            (history(["IZ=6cm", "R=5cm"]), "thuộc 1 đường tròn", "IZ bằng bao nhiêu"),
            (history(["IZ=5cm", "R=4cm"]), "X,Y,Z thuộc đường tròn tâm I", "Bán kính"),
            (history(["IZ=5cm", "R=5cm"]), "X,Y,Z thuộc đường tròn tâm O", "tâm I không"),
            (history(["IZ=5cm", "R=5cm"]), "X,Y,Z không thuộc đường tròn tâm I", "tâm I không"),
            ([{"role":"assistant","text":"IZ=5cm; X,Y,Z thuộc đường tròn tâm I; R=5cm"}], "đúng", "IZ bằng bao nhiêu"),
            ([{"role":"assistant","text":"Em có bao nhiêu tuổi?"}], "5", "IZ bằng bao nhiêu"),
            (history(["IZ=5cm","X,Y,Z thuộc đường tròn tâm I"]), "Bán kính bằng 5 cm?", "Bán kính"),
        ]:
            with self.subTest(turns=turns,step=step):
                reply, done = p1_dialogue(P1, step, turns)
                self.assertFalse(done)
                self.assertIn(expected, reply)

class P1NoLoopIntegration(unittest.TestCase):
    def test_full_dialogue_is_independent_of_gemini_and_closes_only_at_end(self):
        from circle_tutor import ask_tutor
        for use_ai in (True, False):
            turns = []
            model = {}
            for ix, (step, expected) in enumerate([
                ("Em chưa biết", "IZ bằng bao nhiêu"),
                ("5cm", "có cùng thuộc đường tròn tâm I không"),
                ("thuộc 1 đường tròn", "Bán kính của đường tròn tâm I bằng bao nhiêu"),
                ("5", "Bài giải đã hoàn thành"),
            ]):
                turns.append({"role":"student","text":step})
                with patch("circle_tutor.generate_with_legacy_replacement",
                           side_effect=AssertionError("P1 must not use generic Gemini")):
                    reply, source, meta = ask_tutor(P1,step,"b13",turns,ix+1,use_ai,
                                                     learner_model=model)
                self.assertIn(expected, reply)
                self.assertEqual(meta["lesson_completed"], ix==3)
                self.assertEqual(meta["session_closed"], ix==3)
                self.assertFalse(meta["ai_used"])
                turns.append({"role":"assistant","text":reply})
                model = meta["learning"]
