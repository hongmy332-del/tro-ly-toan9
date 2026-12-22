"""Regression from the deployed B13 student conversation, 22 December 2026."""
import unittest
from unittest.mock import patch

from lesson_completion import p1_dialogue

P1 = ("Cho hai điểm X, Y cùng cách điểm I một khoảng 5 cm; "
      "lấy Z đối xứng X qua I. Hãy giải thích X, Y, Z có cùng thuộc một "
      "đường tròn tâm I không, nêu bán kính.")
STEPS = [
    "Em biết IX = IY = 5 cm nhưng chưa biết tính IZ.",
    "IZ=5cm",
    "X, Y, Z có cùng thuộc đường tròn tâm I",
    "Bán kính của đường tròn tâm I bằng 5cm",
]

def prior(*texts):
    return [{"role": "student", "text": s} for s in texts]

class NamedRadiusRegression(unittest.TestCase):
    def test_exact_live_dialogue(self):
        h=[]
        for ix, step in enumerate(STEPS):
            h.append({"role":"student","text":step})
            reply, done = p1_dialogue(P1,step,h)
            self.assertEqual(done,ix==3,reply)
            self.assertIn(("IZ bằng bao nhiêu","có cùng thuộc","Bán kính của đường tròn tâm I","Bài giải đã hoàn thành")[ix],reply)
            self.assertEqual(reply.count("?"),0 if done else 1)
            h.append({"role":"assistant","text":reply})

    def test_variants_of_explicit_radius(self):
        h=prior("IZ=5cm",STEPS[2])
        for step in ("Bán kính của đường tròn tâm I bằng 5cm",
                     "Bán kính đường tròn tâm I là 5 cm.",
                     "Bán kính của đường tròn đó là 5cm",
                     "Bán kính của đường tròn là 5 cm",
                     "Bán kính của đường tròn tâm I R=5,0 cm",
                     "Bán kính đường tròn tâm I = 5 CM"):
            with self.subTest(step=step):
                reply,done=p1_dialogue(P1,step,h)
                self.assertTrue(done,reply)
                self.assertNotIn("?",reply)

    def test_wrong_radius_wrong_center_units_and_tentative_question(self):
        h=prior("IZ=5cm",STEPS[2])
        for step in ("Bán kính của đường tròn tâm I bằng 4cm",
                     "Bán kính của đường tròn tâm O bằng 5cm",
                     "Bán kính của đường tròn tâm I bằng -5cm",
                     "Bán kính của đường tròn tâm I bằng 5kg",
                     "Bán kính của đường tròn tâm I bằng 5cm²",
                     "Bán kính của đường tròn tâm I bằng 5cm?",
                     "Bán kính của đường tròn tâm I không bằng 5cm"):
            with self.subTest(step=step):
                reply,done=p1_dialogue(P1,step,h)
                self.assertFalse(done,reply)
                self.assertIn("Bán kính của đường tròn tâm I bằng bao nhiêu",reply)
                self.assertNotIn("có cùng thuộc",reply)

    def test_correct_radius_does_not_supply_missing_distance_or_membership(self):
        for h,requested in (
            (prior(STEPS[2]),"IZ bằng bao nhiêu"),
            (prior("IZ=5 cm"),"có cùng thuộc"),
            (prior("IZ=7cm", STEPS[2]),"IZ bằng bao nhiêu"),
            (prior("IZ=5cm", "X,Y,Z cùng thuộc đường tròn tâm O"),"có cùng thuộc"),
            ([{"role":"assistant","text":"IZ=5cm; X,Y,Z cùng thuộc đường tròn tâm I"}],"IZ bằng bao nhiêu"),
        ):
            with self.subTest(h=h):
                reply,done=p1_dialogue(P1,STEPS[-1],h)
                self.assertFalse(done,reply)
                self.assertIn(requested,reply)

    def test_corrected_named_radius_preserves_prior_membership(self):
        reply,done=p1_dialogue(P1,STEPS[-1],prior(
            "IZ=5cm",STEPS[2],"Bán kính của đường tròn tâm I bằng 4cm"))
        self.assertTrue(done,reply)

    def test_renamed_points_and_decimal_radius(self):
        p=("Cho hai điểm A, B cùng cách điểm K một khoảng 7,5 cm; "
           "lấy C đối xứng A qua K. Hãy giải thích A, B, C có cùng thuộc một "
           "đường tròn tâm K không, nêu bán kính.")
        h=prior("CK=AK", "C, A và B cùng thuộc đường tròn tâm K")
        self.assertTrue(p1_dialogue(p,"Bán kính của đường tròn tâm K bằng 7,5cm",h)[1])
        self.assertFalse(p1_dialogue(p,"Bán kính của đường tròn tâm I bằng 7,5cm",h)[1])

    def test_no_unrelated_problem_expansion(self):
        self.assertIsNone(p1_dialogue(P1+" Tính thêm góc XIY.",STEPS[-1],prior(*STEPS[:-1])))

class NamedRadiusIntegration(unittest.TestCase):
    def test_full_actual_tutor_route_with_live_wording(self):
        from circle_tutor import ask_tutor
        for use_ai in (True,False):
            h=[];model={}
            with patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("No live Gemini")):
                for ix,step in enumerate(STEPS):
                    h.append({"role":"student","text":step})
                    reply,source,meta=ask_tutor(P1,step,"b13",h,ix+1,use_ai,learner_model=model)
                    self.assertEqual(meta["lesson_completed"],ix==3,reply)
                    self.assertEqual(meta["session_closed"],ix==3,reply)
                    self.assertFalse(meta["ai_used"])
                    self.assertIn("B13",source)
                    if ix==3:
                        self.assertIn("Bài giải đã hoàn thành",reply)
                        self.assertNotIn("?",reply)
                    h.append({"role":"assistant","text":reply})
                    model=meta["learning"]

class NamedRadiusStreamlitRegression(unittest.TestCase):
    def test_student_ui_exact_live_wording(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from streamlit.testing.v1 import AppTest
        root=Path(__file__).resolve().parents[1]
        with TemporaryDirectory() as td, patch.dict("os.environ",{
            "DATABASE_PATH":str(Path(td)/"synthetic.db"),
            "ADMIN_PASSWORD":"synthetic-b13",
            "ENABLE_GEMINI_FOR_STUDENTS":"false",
            "ALLOW_LEGACY_RAW_PILOT_STORAGE":"false",
            "GITHUB_TEST_REPORT_TOKEN":"",
        }), patch("circle_tutor.generate_with_legacy_replacement",side_effect=AssertionError("No live Gemini")) as model:
            app=AppTest.from_file(str(root/"streamlit_app.py"),default_timeout=45).run()
            self.assertEqual(len(app.exception),0,str(app.exception))
            app.button(key="goto_circle_tutor").click().run()
            app.text_area(key="topic_problem").set_value(P1)
            next(b for b in app.button if "Bắt đầu trao đổi" in b.label).click().run()
            self.assertEqual(len(app.exception),0,str(app.exception))
            for ix,step in enumerate(STEPS):
                app.chat_input[0].set_value(step).run()
                self.assertEqual(len(app.exception),0,str(app.exception))
                s=app.session_state.circle_chat
                self.assertEqual(bool(s["lesson_completed"]),ix==3)
                self.assertEqual(bool(s["session_closed"]),ix==3)
            self.assertIn("Bài giải đã hoàn thành",s["messages"][-1]["text"])
            model.assert_not_called()

if __name__=="__main__":
    unittest.main()
