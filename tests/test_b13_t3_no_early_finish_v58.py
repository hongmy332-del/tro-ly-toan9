"""V5.8 regression: B13 must not close a T3 writing lesson prematurely.

Based on real teacher pilot: student corrected M inside (O) and explicitly
requested step-by-step help to write the proof, but the app auto-closed.
Mathematical validation is retained; ending requires student intent in T3.
"""
import unittest

from circle_tutor import ask_tutor

PROBLEM = (
    "Cho đường tròn (O; 5 cm) và điểm M sao cho OM = 3 cm. "
    "Xác định vị trí của điểm M đối với đường tròn (O)."
)
CORRECT = (
    "Vì OM = 3 cm nhỏ hơn bán kính R = 5 cm nên "
    "điểm M nằm trong đường tròn (O), không phải nằm trên đường tròn."
)
WRITING = (
    "Em đã sửa lại kết luận: " + CORRECT + " "
    "Em muốn trình bày lời giải dưới dạng tự luận cho đầy đủ và chặt chẽ. "
    "Thầy cô hướng dẫn em tự viết từng bước, không viết lời giải hộ em nhé."
)
FINISH = (
    "R = 5 cm, OM = 3 cm. " + CORRECT + " "
    "Nếu bài giải đúng và đầy đủ, hãy xác nhận em đã hoàn thành bài "
    "học và kết thúc hướng dẫn."
)


def tutor(step, previous=None, turn=2):
    history = [
        {"role": "student", "text":
            "Em kết luận M nằm trên đường tròn vì OM=3<R=5, đúng không?"},
        {"role": "assistant", "text":
            "Em kiểm tra lại điều kiện một điểm nằm trên đường tròn nhé."},
        {"role": "student", "text": step},
    ]
    return ask_tutor(
        PROBLEM, step, "b13", history,
        turn=turn, use_ai=False, learner_model=previous or {},
        phase="S1",
    )


class B13T3NoPrematureCompletion(unittest.TestCase):
    def test_real_teacher_case_keeps_writing_session_open(self):
        reply, source, meta = tutor(WRITING)
        self.assertEqual(
            meta["learning"]["pedagogy_state"]["stage"], "writing",
            msg=reply,
        )
        self.assertFalse(meta["lesson_completed"], msg=reply)
        self.assertFalse(meta["session_closed"], msg=reply)
        self.assertTrue(meta.get("math_checked"), msg=reply)
        self.assertIn("trình bày", reply.lower())
        self.assertIn("câu mở đầu", reply.lower())
        self.assertNotIn("kết thúc hướng dẫn", reply.lower())
        self.assertIn("T3", source)

    def test_t3_followup_still_not_automatically_closed(self):
        next_step = (
            "Em viết: Ta có R = 5 cm, OM = 3 cm. " + CORRECT
            + " Em nên chỉnh cách trình bày câu này thế nào?"
        )
        reply, _, meta = tutor(
            next_step,
            previous={"pedagogy_state": {"stage": "writing"}},
            turn=3,
        )
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "writing")
        self.assertFalse(meta["session_closed"], msg=reply)
        self.assertFalse(meta["lesson_completed"], msg=reply)

    def test_explicit_conditional_finish_still_closes_if_correct(self):
        reply, _, meta = tutor(
            FINISH,
            previous={"pedagogy_state": {"stage": "writing"}},
            turn=3,
        )
        self.assertTrue(meta["lesson_completed"], msg=reply)
        self.assertTrue(meta["session_closed"], msg=reply)

    def test_corrected_conclusion_without_writing_request_preserves_old_flow(self):
        reply, _, meta = tutor("Em đã sửa kết luận: " + CORRECT)
        self.assertTrue(meta["lesson_completed"], msg=reply)
        self.assertTrue(meta["session_closed"], msg=reply)


if __name__ == "__main__":
    unittest.main()
