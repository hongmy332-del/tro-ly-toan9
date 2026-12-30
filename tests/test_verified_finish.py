import unittest

from circle_tutor import ask_tutor, _validate_ai_reply
from pedagogical_controller import finish_requested, finish_conditioned_on_correctness
from test_v75_altitude_circle import PROBLEM
from sgk_geometry_fixtures import EMPTY_IMAGE_NOTE

A = "BH ⊥ AC và CK ⊥ AB nên H và K thuộc đường tròn đường kính BC."
B = "Do tam giác ABC cân tại A nên hai dây BH=CK, suy ra hai cung nhỏ BH và CK bằng nhau."
C = "Số đo cung nhỏ KH = 180° - 2 × 40° = 100°."
DONE = "vậy tôi đã xong bài rồi"
SHORT = "số đo cung nhỏ = 2. 50=100"
CLAIM = "vậy là tôi đã hoàn thành xong bài toán"
PRAISE = "Em đã hoàn thành xuất sắc các ý a, b và c của bài toán đường tròn này rồi đấy!"


def turn(*steps, problem=PROBLEM):
    history = [{"role":"student","text":s} for s in steps[:-1]]
    history.extend([{"role":"assistant","text":PRAISE}, {"role":"student","text":steps[-1]}])
    return ask_tutor(problem,steps[-1],None,history,len(steps),False)


class VerifiedFinish(unittest.TestCase):
    def check(self, expected, *steps, **kwargs):
        reply, source, meta = turn(*steps, **kwargs)
        for state in (meta, meta["learning"]):
            for k in ("lesson_completed", "session_closed"):
                self.assertIs(state[k],expected)
        if expected:
            self.assertIn("hoàn thành bài học",reply)
            self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])
        return reply

    def test_claim_is_conditional(self):
        for s in (DONE, "Em đã làm xong bài rồi!", "Mình hoàn thành bài rồi ạ."):
            self.assertTrue(finish_requested(s))
            self.assertTrue(finish_conditioned_on_correctness(s))
            self.check(False,s)
        for s in ("Em chưa xong bài", "Em xong ý a", "Tôi không muốn kết thúc"):
            self.assertFalse(finish_requested(s))
        self.assertTrue(turn("Dừng hướng dẫn")[2]["session_closed"])

    def test_inscribed_angle_review(self):
        for claim in (CLAIM, "Em đã hoàn thành cả ba ý a, b, c rồi."):
            self.assertTrue(finish_requested(claim))
            self.assertTrue(finish_conditioned_on_correctness(claim))
            self.check(True,A,B,SHORT,claim)
            self.assertIn("Ý a", self.check(False,SHORT,claim))
        for step in (SHORT,"cung KH=2 × 50°=100°","HK = 50 · 2 = 100"):
            self.check(True,A,B,step)
        self.check(True,A,B,"KH=2 x 40=80",problem=PROBLEM.replace("40°","50°"))
        for step in ("cung HC=2. 50=100","KH=2.50=100","cung=2*45=100",
                     "KH=2*50=105","cung=2*50=100?"):
            self.check(False,A,B,step,CLAIM)
        self.check(False,A,B,SHORT,"số đo cung nhỏ = 2. 45=90",CLAIM)
        self.assertFalse(finish_requested("Em chưa hoàn thành xong bài toán"))
        self.assertFalse(finish_requested("Em đã hoàn thành ý a"))

    def test_model_cannot_grade(self):
        self.assertIsNone(_validate_ai_reply(PRAISE,DONE,"concluded"))
        self.check(False,DONE,problem="Cho đường tròn (O). Nêu tính chất của các dây bằng nhau.")

    def test_previous_submission_for_single_point(self):
        p = "Cho đường tròn (O; 5 cm). Biết OM = 3 cm. Xác định vị trí của điểm M so với đường tròn (O)."
        proof = "Vì OM = 3 cm < R = 5 cm nên M nằm trong đường tròn (O)."
        self.assertTrue(turn(proof,DONE,problem=p)[2]["lesson_completed"])
        self.check(False,proof,"M ở ngoài đường tròn",DONE,problem=p)
        self.check(False,proof+"?",DONE,problem=p)

    def test_multiturn_and_review(self):
        self.check(True,A,B,C)
        self.check(True,A,B,C,DONE)
        self.check(True,A+" "+B+" "+C,problem=PROBLEM+EMPTY_IMAGE_NOTE)
        self.check(True,A,B,"Cung KC=140°, cung HC=40° nên cung KH=KC-HC=100°",DONE)

    def test_negative_and_corrections(self):
        for steps in ((A,C),(B,C),(C,), (A,B,"KH=100°"),(A,B,C.replace("100","90")),
                      (A,B,C,"KH=90°"), (A,B,C,"Em làm lại từ đầu"), (A,B,C+"?"),
                      (A,B,"KH=140-30=100°"),(A,B,"HC=30°",C)):
            self.check(False,*steps,DONE)
        self.check(True,A,B,"KH=90°",C)
        self.assertIn("Ý b",self.check(False,A,C,DONE))

    def test_angle_and_labels_are_bound(self):
        self.check(False,A,B,C,problem=PROBLEM.replace("40°","50°"))
        self.check(True,A,B,"KH=180-50-50=80°",problem=PROBLEM.replace("40°","50°"))
        t=str.maketrans("ABCHKO","MNPQRI")
        self.check(True,A.translate(t),B.translate(t),C.translate(t),problem=PROBLEM.translate(t).replace("Pho ","Cho ").replace("Phứng","Chứng"))


class CompletionScreen(unittest.TestCase):
    def test_student_journey(self):
        self.journey((A, B, "Cung KH = 90°", DONE, C))

    def test_inscribed_angle_screen(self):
        self.journey((A, B, SHORT))

    def journey(self, steps):
        from test_v75_student_flow import StudentJourneyV75
        journey = StudentJourneyV75()
        self.addCleanup(journey.doCleanups)
        journey.run_app()
        app = journey.app
        app.button(key="goto_circle_tutor").click().run()
        app.text_area(key="topic_problem").set_value(PROBLEM)
        next(b for b in app.button if "Bắt đầu trao đổi" in b.label).click().run()
        for text in steps:
            app.chat_input[0].set_value(text).run()
            journey.healthy()
            state = app.session_state.circle_chat
            self.assertEqual(state["lesson_completed"], text == steps[-1])
            self.assertEqual(state["session_closed"], text == steps[-1])
        self.assertTrue(any("Bài học đã hoàn thành" in msg.value for msg in app.success))
        self.assertTrue(app.chat_input[0].disabled)
        self.assertTrue(any("Đổi đề" in b.label for b in app.button))
