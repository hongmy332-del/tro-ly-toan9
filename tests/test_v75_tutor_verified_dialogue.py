"""Multi-turn regressions using synthetic learner turns only."""
import unittest

from circle_curriculum import EXERCISES
from circle_tutor import ask_tutor
from de2_tangent_completion_v762 import assess_approved_de2

DE2 = ("Từ Q ở ngoài (I; 6 cm), hai tiếp tuyến QX, QY có tiếp điểm X, Y. "
       "Biết IQ = 10 cm. Tính QX, QY và giải thích vì sao chúng bằng nhau.")
REASON = "Vì QX và QY là hai tiếp tuyến từ Q nên QY = QX = 8 cm."


def dialogue(problem, lesson, steps):
    history, model = [], {}
    for index, step in enumerate(steps, 1):
        history.append(dict(role="student", text=step))
        reply, source, meta = ask_tutor(problem, step, lesson, history, index,
                                        False, learner_model=model)
        history.append(dict(role="assistant", text=reply))
        model = meta["learning"]
        yield reply, meta


class VerifiedDialogue(unittest.TestCase):
    def assert_open(self, output):
        replies = set()
        for reply, meta in output:
            self.assertFalse(meta["lesson_completed"] or meta["session_closed"], reply)
            self.assertLessEqual(reply.count("?"), 1, reply)
            self.assertNotIn(reply, replies)
            replies.add(reply)

    def test_stuck_all_chapter_exercises(self):
        self.assertEqual(len(EXERCISES), 40)
        for e in EXERCISES:
            with self.subTest(exercise=e["id"]):
                self.assert_open(dialogue(e["problem"], e["lesson"], ["Em chưa hiểu."] * 7))

    def test_conclusion_writing_then_evidence(self):
        cases = {
            "13-02": ("Điểm A nằm trên đường tròn (I).", "IA=R"),
            "14-02": ("Số đo cung lớn AB = 250°.", "360 - 110 = 250"),
            "15-02": ("S = 9π cm².", "S = πR²n/360"),
            "16-06": ("MA=12 cm.", "MA²=OM²-OA²"),
            "17-02": ("2 điểm chung", "4 < 5 < 8"),
        }
        for key, (claim, proof) in cases.items():
            e = next(e for e in EXERCISES if e["id"] == key)
            write = "Em muốn tự trình bày lời giải."
            with self.subTest(exercise=key):
                for phrase in (claim, write):
                    self.assert_open(dialogue(e["problem"], e["lesson"], [phrase] * 5))
                out = list(dialogue(e["problem"], e["lesson"], [claim, write, proof]))
                self.assert_open(out[:2])
                self.assertEqual([m["learning"]["pedagogy_state"]["stage"] for _, m in out[:2]],
                                 ["concluded", "writing"])
                self.assertTrue(out[-1][1]["lesson_completed"] and out[-1][1]["session_closed"])
                self.assertNotIn("?", out[-1][0])

    def test_no_tangency_loop(self):
        for steps in (["Em chưa biết bắt đầu."] * 6, ["QX=8 cm"] * 5,
                      ["QX²=100-36=64", "QX=8 cm"] + ["Em chưa biết"] * 4):
            out = list(dialogue(DE2, "b16", steps))
            self.assert_open(out)
            for reply, meta in out:
                self.assertNotIn("Để chứng minh tiếp tuyến", reply)
                self.assertEqual(meta["fallback_reason"], "v762_approved_de2_evidence")

    def test_equivalent_pythagore_both_contacts(self):
        for eq, side in (("IQ² = IX² + QX²", "X"), ("QI^2=YQ^2+YI^2", "Y")):
            steps = [f"I{side} ⟂ Q{side}", eq, f"Q{side} = 8 cm", REASON]
            out = list(dialogue(DE2, "b16", steps))
            self.assert_open(out[:-1])
            reply, meta = out[-1]
            self.assertTrue(meta["math_checked"] and meta["lesson_completed"] and meta["session_closed"])
            self.assertIn("hoàn thành", reply)
            self.assertNotIn("?", reply)

    def test_no_credit_for_invalid_or_assistant_equation(self):
        eq = "IQ²=IX²+QX²"
        for turn in (eq+"?", eq+"+1", eq+"=99", "IQ²=IX²-QX²", "IQ²=IX²+QY²",
                     "IQ²=IQ²+QX²", "Không phải "+eq, "IX ⟂ QY", "IQ ⊥ QX"):
            with self.subTest(turn=turn):
                history = [dict(role="assistant", text=eq), dict(role="student", text=turn)]
                self.assertFalse(assess_approved_de2(DE2, REASON, history)[1])
                self.assertFalse(assess_approved_de2(DE2, turn+". "+REASON, [])[1])

    def test_long_pause_does_not_recycle_questions_or_block_new_work(self):
        for key in ("13-01", "15-02"):
            e = next(e for e in EXERCISES if e["id"] == key)
            steps = ["Em chưa hiểu."] * 20
            if key == "15-02":
                steps += ["S = 9π cm².", "S = πR²n/360"]
            out = list(dialogue(e["problem"], e["lesson"], steps))
            for reply, meta in out[10:20]:
                self.assertIn("tạm dừng", reply)
                self.assertFalse(meta["lesson_completed"] or meta["session_closed"])
            if key == "15-02":
                self.assertFalse(out[-2][1]["lesson_completed"])
                self.assertTrue(out[-1][1]["lesson_completed"])
