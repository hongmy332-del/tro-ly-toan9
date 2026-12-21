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


# V7.6.2: the actual DE2 uses "Chứng minh ... và xác định bán kính".
P1_DE2 = ("Cho hai điểm M, N cùng cách điểm O một khoảng 6 cm; "
          "lấy P đối xứng với M qua O. Chứng minh M, N, P cùng thuộc "
          "một đường tròn tâm O và xác định bán kính.")
DE2_END = "M,N,P thuộc đường tròn tâm O bán kính 6cm"


class P1De2Regression(unittest.TestCase):
    def test_both_test_forms_share_one_bounded_grammar(self):
        from b13_symmetry import parse_b13_symmetry
        self.assertEqual(parse_b13_symmetry(P1), ("x","y","i","z",5.0))
        self.assertEqual(parse_b13_symmetry(P1_DE2), ("m","n","o","p",6.0))
        variant = ("Cho hai điểm A và B cùng cách tâm K một khoảng 7,5 cm. "
                   "Gọi C là điểm đối xứng với A qua K. Hãy chứng minh "
                   "C, A và B đều nằm trên một đường tròn tâm K; tính bán kính.")
        self.assertEqual(parse_b13_symmetry(variant), ("a","b","k","c",7.5))
        for invalid in (
            P1_DE2 + " Tính thêm góc MON.",
            P1_DE2.replace("6 cm","0 cm"),
            P1_DE2.replace("M, N, P cùng","M, N, Q cùng"),
            P1_DE2.replace("tâm O và","tâm I và"),
            P1_DE2.replace("cùng thuộc","không thuộc"),
            P1_DE2.replace("qua O","qua N"),
            P1_DE2.replace(" và xác định bán kính",""),
        ):
            with self.subTest(invalid=invalid):
                self.assertIsNone(parse_b13_symmetry(invalid))
                self.assertIsNone(p1_dialogue(invalid, DE2_END, history(["OP=6cm"])))

    def test_explicit_membership_and_radius_in_same_student_turn(self):
        for final in (DE2_END, "M,N,P cùng thuộc đường tròn tâm O, bán kính bằng 6 cm",
                      "M, N và P thuộc đường tròn tâm O,bán kính R=6cm"):
            with self.subTest(final=final):
                reply, done = p1_dialogue(P1_DE2, final, history(["OP=OM"]))
                self.assertTrue(done)
                self.assertIn("Bài giải đã hoàn thành", reply)
                self.assertNotIn("?", reply)
        post = history(["OM=ON=OP=6cm", DE2_END])
        reply, done = p1_dialogue(P1_DE2,
            "vì chúng cách O một khoảng bằng nhau nên thuộc cùng đường tròn tâm O", post)
        self.assertTrue(done)
        self.assertNotIn("?", reply)

    def test_no_premature_or_wrong_radius_completion(self):
        for steps in (
            [DE2_END], # correct conclusion alone, no student's OP evidence
            ["OP=5cm", DE2_END],
            ["OP=6cm", DE2_END.replace("6cm","5cm")],
            ["OP=6cm", DE2_END.replace("tâm O","tâm I")],
            ["OP=6cm", DE2_END.replace("thuộc","không thuộc")],
            ["OP=6cm", DE2_END + "?"],
            ["OP=6cm", DE2_END, "bán kính bằng 5cm"],
        ):
            with self.subTest(steps=steps):
                self.assertFalse(p1_dialogue(P1_DE2, steps[-1], history(steps))[1])
        self.assertFalse(p1_dialogue(P1_DE2,DE2_END,
            [{"role":"assistant", "text":"OP=OM=6cm"}])[1])

    def test_geogebra_de2_draws_givens_not_requested_circle(self):
        from geometry_geogebra_v60 import construction_options, commands
        from geometry_plan_v61 import verified_local_geometry
        for p, center, points, radius in (
            (P1, "I", {"I","X","Y","Z"}, 5),
            (P1_DE2, "O", {"O","M","N","P"}, 6),
        ):
            with self.subTest(problem=p):
                options = construction_options(p)
                self.assertEqual(len(options), 1)
                spec = next(iter(options.values()))
                self.assertEqual(spec, verified_local_geometry(p))
                self.assertEqual(spec["practice_family"], "P1")
                self.assertEqual(spec["center"],center)
                self.assertEqual(set(spec["points"]), points)
                self.assertEqual(spec["R"],radius)
                self.assertEqual(spec["circles"],[])
                self.assertEqual(spec["equal_segments"],[])
                self.assertEqual(len(spec["annotations"]),2)
                self.assertEqual(len(spec["segments"]),3)
                self.assertFalse(any("Circle(" in cmd for cmd in commands(spec)))

    def test_de2_end_to_end_no_gemini_or_fallback(self):
        from circle_tutor import ask_tutor
        for use_ai in (True, False):
            for lesson in ("b13", None):
                turns, model = [], {}
                for i, (step, expected) in enumerate([
                    ("Em chưa biết", "OP bằng bao nhiêu"),
                    ("OP=OM=6cm", "có cùng thuộc đường tròn tâm O không"),
                    (DE2_END,"Bài giải đã hoàn thành")
                ]):
                    turns.append({"role":"student","text":step})
                    with patch("circle_tutor.generate_with_legacy_replacement",
                               side_effect=AssertionError("Recognized DE2 must not call Gemini")):
                        reply, source, meta = ask_tutor(
                            P1_DE2, step, lesson, turns, i+1, use_ai, learner_model=model)
                    self.assertIn(expected, reply)
                    self.assertEqual(meta["lesson_completed"], i==2)
                    self.assertEqual(meta["session_closed"], i==2)
                    self.assertFalse(meta["ai_used"])
                    if i == 2:
                        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "concluded")
                        self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])
                        self.assertNotIn("?",reply)
                    turns.append({"role":"assistant","text":reply})
                    model = meta["learning"]
