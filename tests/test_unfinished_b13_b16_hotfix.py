"""Independent regression cases for the specifically reproduced unfinished bugs.
Existing pilot and release tests are deliberately not changed.
"""
import unittest
from unittest.mock import patch

from circle_tutor import ask_tutor
from de2_tangent_completion_v762 import assess_approved_de2
from lesson_completion import p1_dialogue

DE1 = ("Cho hai điểm X, Y cùng cách điểm I một khoảng 5 cm; "
       "lấy Z đối xứng X qua I. Hãy giải thích X, Y, Z có cùng thuộc "
       "một đường tròn tâm I không, nêu bán kính.")
DE2 = ("Từ Q ở ngoài (I; 6 cm), hai tiếp tuyến QX, QY có tiếp điểm X, Y. "
       "Biết IQ = 10 cm. Tính QX, QY và giải thích vì sao chúng bằng nhau.")
WORK = "Tam giác IQX vuông tại X. Theo Pythagore, QX² = 10² − 6² = 64 nên QX = 8 cm."
WHY = "Vì QX và QY là hai tiếp tuyến xuất phát từ cùng điểm Q nên QX = QY. Vậy QY = 8 cm."
FULL = WORK + " " + WHY


def history(*steps):
    return [{"role":"student", "text":s} for s in steps]


class B13KnownGivenRegression(unittest.TestCase):
    def test_known_givens_unknown_reflected_distance(self):
        for text in ("Em biết IX = IY = 5 cm nhưng chưa biết tính IZ.",
                     "IX=IY=5cm, chưa biết tính IZ",
                     "Em đã biết YI=XI=5 cm nhưng em không biết tìm ZI?"):
            with self.subTest(text=text):
                reply, done = p1_dialogue(DE1, text)
                self.assertIn("IZ bằng bao nhiêu", reply)
                self.assertFalse(done)
                self.assertEqual(reply.count("?"), 1)

    def test_wrong_given_still_corrected(self):
        reply, done = p1_dialogue(DE1, "Em biết IX=IY=7 cm nhưng chưa biết tính IZ.")
        self.assertIn("kiểm tra lại dữ kiện", reply)
        self.assertFalse(done)

    def test_renamed_given_same_narrow_case(self):
        p = ("Cho hai điểm M, N cùng cách điểm O một khoảng 6 cm; "
             "lấy P đối xứng với M qua O. Chứng minh M, N, P cùng thuộc "
             "một đường tròn tâm O và xác định bán kính.")
        reply, done = p1_dialogue(p, "OM=ON=6 cm nhưng chưa biết tính OP.")
        self.assertFalse(done)
        self.assertIn("OP bằng bao nhiêu", reply)

    def test_real_route_does_not_return_to_givens(self):
        with patch("circle_tutor.generate_with_legacy_replacement",
                   side_effect=AssertionError("No external AI for recognized task")):
            reply, source, meta = ask_tutor(DE1, "IX=IY=5 cm, chưa biết tính IZ", "b13", [], 1, True)
        self.assertIn("IZ bằng bao nhiêu", reply)
        self.assertEqual(meta["lesson"], "b13")
        self.assertFalse(meta["lesson_completed"])


class B16EvidenceRegression(unittest.TestCase):
    def not_complete(self, step, messages=None, contains=None):
        reply, done = assess_approved_de2(DE2, step, messages)
        self.assertFalse(done, reply)
        if contains:
            self.assertIn(contains, reply)

    def test_wrong_angle_vertex(self):
        self.not_complete(FULL.replace("vuông tại X","vuông tại Q"), contains="góc vuông")

    def test_wrong_angle_contradiction(self):
        self.not_complete(FULL+" Tam giác IQY vuông tại I.", contains="góc vuông")

    def test_wrong_angle_notation(self):
        self.not_complete(FULL+" ∠IQX=90°.", contains="góc vuông")

    def test_wrong_cross_perpendicular(self):
        self.not_complete(FULL+" IX vuông góc QY.", contains="tiếp điểm")

    def test_area_unit_not_length(self):
        for unit in ("cm²", "cm^2", "cm2"):
            with self.subTest(unit=unit):
                self.not_complete(FULL.replace("8 cm","8 "+unit), contains="đơn vị")

    def test_wrong_or_unknown_unit(self):
        for unit in ("kg", "m", "lít", "xyz", "cm³"):
            with self.subTest(unit=unit):
                self.not_complete(FULL.replace("8 cm","8 "+unit), contains="đơn vị")

    def test_squared_quantity_unit(self):
        self.not_complete(FULL.replace("64 nên","64 cm nên"), contains="đơn vị")

    def test_correct_squared_unit(self):
        for u in ("64 cm²", "64cm²"):
            self.assertTrue(assess_approved_de2(DE2, FULL.replace("64 nên", u+" nên"))[1])

    def test_wrong_calculation(self):
        self.not_complete(FULL.replace("64","65"), contains="phép tính")

    def test_wrong_formula_despite_right_result(self):
        self.not_complete(FULL.replace("10² − 6²","10² + 6²"), contains="Pythagore")

    def test_wrong_symbolic_side(self):
        self.not_complete(FULL.replace("10² − 6²","IX² - IQ²"), contains="Pythagore")

    def test_named_theorem_is_not_a_calculation(self):
        self.not_complete("Theo Pythagore QX=8 cm. "+WHY, contains="viết phép tính")

    def test_square_result_without_calculation(self):
        self.not_complete("QX²=64. QX=8 cm. "+WHY, contains="viết phép tính")

    def test_wrong_given_axis(self):
        self.not_complete("IQ=9 cm. "+FULL, contains="IQ")

    def test_wrong_given_radius(self):
        self.not_complete("IX=IY=5 cm. "+FULL, contains="IX")

    def test_negative_or_conflicting_result(self):
        self.not_complete(FULL+" QX=-8 cm.", contains="QX")
        self.not_complete(FULL+" QY=7 cm.", contains="QY")

    def test_wrong_calculation_in_history(self):
        self.not_complete(WHY, history(WORK.replace("64","65")))

    def test_corrected_result_keeps_unrelated_verified_steps(self):
        self.assertTrue(assess_approved_de2(DE2, "QY=8 cm", history(FULL, "QY=7 cm"))[1])

    def test_full_corrected_work(self):
        self.assertTrue(assess_approved_de2(DE2, FULL, history(FULL.replace("8 cm","8 kg")))[1])

    def test_correct_symbolic_formula(self):
        self.assertTrue(assess_approved_de2(DE2, FULL.replace("10² − 6²", "QI² − XI² = 100 − 36"))[1])

    def test_correct_chain_and_bare_length(self):
        text = "QX²=10²-6²=64. Hai tiếp tuyến từ Q nên QX=QY=8."
        self.assertTrue(assess_approved_de2(DE2,text)[1])

    def test_valid_alternative_triangle_reports_actual_work(self):
        text = ("Tam giác IQY vuông tại Y. QY²=IQ²-IY²=10²-6²=64. "
                "Hai tiếp tuyến từ Q nên QY=QX=8 cm.")
        reply, done=assess_approved_de2(DE2,text)
        self.assertTrue(done,reply)
        self.assertIn("tam giác IQY vuông tại Y",reply)

    def test_correct_proof_in_reordered_triangle(self):
        self.assertTrue(assess_approved_de2(DE2,FULL.replace("IQX vuông tại X","XQI vuông tại X"))[1])

    def test_correct_tangent_lengths_reversed_names(self):
        self.assertTrue(assess_approved_de2(DE2,FULL.replace("QX","XQ").replace("QY","YQ"))[1])

    def test_confirming_question_is_not_math_evidence(self):
        self.not_complete(FULL+" Đúng không?")
        self.not_complete("QY=8?", history(WORK))

    def test_assistant_not_student_evidence(self):
        self.not_complete(WHY, [{"role":"assistant","text":WORK}])

    def test_restart_drops_previous_calculation(self):
        self.not_complete(WHY, history(WORK,"quay lại từ đầu"))

    def test_missing_common_origin_explanation(self):
        self.not_complete(WORK+" Vì QX,QY là hai tiếp tuyến nên QX=QY=8 cm.",
                          contains="tính chất")

    def test_extra_task_not_intercepted(self):
        self.assertIsNone(assess_approved_de2(DE2+" Tính diện tích tam giác.",FULL))

    def test_other_tangent_exercise_not_intercepted(self):
        p = DE2.replace("(I; 6 cm)", "(I; 5 cm)").replace("10 cm","13 cm")
        self.assertIsNone(assess_approved_de2(p,FULL))


class B16PhaseRouteRegression(unittest.TestCase):
    def run_route(self, step, messages=None, model=None):
        with patch("circle_tutor.generate_with_legacy_replacement",
                   side_effect=AssertionError("No external AI for DE2")):
            return ask_tutor(DE2, step, "b16", messages or [], 1, True, learner_model=model)

    def test_bare_length_is_T2_but_not_verified(self):
        _,source,meta = self.run_route("QY=8")
        self.assertIn("DE2",source)
        p = meta["learning"]["pedagogy_state"]
        self.assertEqual(p["stage"],"concluded")
        self.assertTrue(p["student_claims_conclusion"])
        self.assertFalse(p["conclusion_verified"])
        self.assertFalse(meta["lesson_completed"])

    def test_tentative_question_is_T1(self):
        _,_,meta = self.run_route("suy ra QY=8?")
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"],"exploring")
        self.assertFalse(meta["session_closed"])

    def test_given_is_T1_and_no_tangency_proof_loop(self):
        for step in ("IQ=10 cm","suy ra IQ=10 cm","IX=IY=6 cm"):
            with self.subTest(step=step):
                reply,source,meta = self.run_route(step)
                self.assertIn("DE2",source)
                self.assertIn("không cần chứng minh lại",reply)
                self.assertEqual(meta["learning"]["pedagogy_state"]["stage"],"exploring")

    def test_prior_actual_t2_is_preserved(self):
        _,_,meta = self.run_route("IQ=10 cm",history("QY=8"))
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"],"concluded")

    def test_T3_history_preserved(self):
        _,_,meta = self.run_route("IQ=10 cm", model={"pedagogy_state":{"stage":"writing"}})
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"],"writing")

    def test_wrong_math_keeps_session_open_and_source_DE2(self):
        for step in (FULL.replace("8 cm","8 kg"), FULL.replace("vuông tại X","vuông tại Q")):
            with self.subTest(step=step):
                _,source,meta=self.run_route(step)
                self.assertIn("DE2",source)
                self.assertFalse(meta["lesson_completed"])
                self.assertFalse(meta["session_closed"])
                self.assertFalse(meta["math_checked"])
                self.assertFalse(meta["learning"]["pedagogy_state"]["conclusion_verified"])
                self.assertFalse(meta["ai_used"])

    def test_conditional_finish_with_wrong_proof_keeps_open(self):
        step=FULL.replace("64","65")+" Nếu đúng thì kết thúc."
        _,_,meta=self.run_route(step)
        self.assertFalse(meta["session_closed"])
        self.assertFalse(meta["lesson_completed"])

    def test_unconditional_stop_keeps_old_semantics(self):
        _,_,meta=self.run_route("Em muốn dừng hướng dẫn.", history("QY=8"))
        self.assertTrue(meta["session_closed"])
        self.assertFalse(meta["lesson_completed"])

    def test_full_solution_keeps_old_terminal_metadata(self):
        reply,source,meta=self.run_route(FULL)
        self.assertIn("DE2",source)
        self.assertIn("hoàn thành",reply)
        self.assertEqual(meta["fallback_reason"],"v762_approved_de2_evidence")
        self.assertTrue(meta["lesson_completed"] and meta["session_closed"] and meta["math_checked"])




class B16StreamlitRegression(unittest.TestCase):
    """Actual student UI, synthetic isolated storage, no live API."""
    def test_student_question_wrong_proof_then_corrected_proof(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from streamlit.testing.v1 import AppTest
        root = Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as td, patch.dict("os.environ", {
            "DATABASE_PATH":str(Path(td)/"synthetic.db"),
            "ADMIN_PASSWORD":"synthetic-b16-hotfix",
            "ENABLE_GEMINI_FOR_STUDENTS":"false",
            "ALLOW_LEGACY_RAW_PILOT_STORAGE":"false",
            "GITHUB_TEST_REPORT_TOKEN":"",
        }), patch("circle_tutor.generate_with_legacy_replacement",
                  side_effect=AssertionError("No real model")) as model:
            app=AppTest.from_file(str(root/"streamlit_app.py"), default_timeout=45).run()
            self.assertEqual(len(app.exception),0,str(app.exception))
            app.button(key="goto_circle_tutor").click().run()
            app.text_area(key="topic_problem").set_value(DE2)
            next(b for b in app.button if "Bắt đầu trao đổi" in b.label).click().run()
            self.assertEqual(len(app.exception),0,str(app.exception))
            for step in ("suy ra QY=8?", FULL.replace("8 cm","8 kg"), FULL):
                app.chat_input[0].set_value(step).run()
                self.assertEqual(len(app.exception),0,str(app.exception))
                session=app.session_state.circle_chat
                self.assertEqual(bool(session["lesson_completed"]), step==FULL)
                self.assertEqual(bool(session["session_closed"]), step==FULL)
                if step=="suy ra QY=8?":
                    self.assertEqual(session["learner_model"]["pedagogy_state"]["stage"],"exploring")
            model.assert_not_called()


if __name__=="__main__":
    unittest.main()
