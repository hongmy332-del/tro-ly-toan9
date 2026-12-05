"""15 tình huống chuẩn: B13–B17 x T1/T2/T3, dùng cơ chế gia sư thực.

Mục tiêu: không giải thay ở T1, không xác nhận hoàn thành từ kết luận đơn lẻ
ở T2, và chuyển sang hỗ trợ trình bày ở T3. Đây là kiểm thử dự phòng
use_ai=False, không thay thế đánh giá hội thoại Gemini hoặc phản biện GV.
"""
import unittest

from circle_tutor import ask_tutor

CASES = {
    "b13": {
        "problem": "Cho đường tròn (O; 5 cm), điểm M có OM = 3 cm. Xác định vị trí của M so với đường tròn.",
        "claim": "Em kết luận điểm M nằm trong đường tròn (O). Thầy cô xem em đúng không?",
    },
    "b14": {
        "problem": "Cho đường tròn (O; 10 cm), dây AB = 16 cm. Gọi H là trung điểm dây AB. Tính OH.",
        "claim": "Em kết luận OH = 6 cm. Thầy cô kiểm tra giúp em, em chưa viết các bước chứng minh.",
    },
    "b15": {
        "problem": "Cho hình quạt tròn có bán kính 6 cm, góc ở tâm 90 độ. Tính diện tích hình quạt tròn.",
        "claim": "Em kết luận diện tích hình quạt là 9π cm². Em chưa nêu công thức, thầy cô kiểm tra giúp em.",
    },
    "b16": {
        "problem": "Cho đường tròn (O; 5 cm), đường thẳng a cách tâm O một khoảng 3 cm. Xác định vị trí tương đối.",
        "claim": "Em kết luận đường thẳng a cắt đường tròn tại hai điểm. Em chưa giải thích điều kiện, nhờ kiểm tra.",
    },
    "b17": {
        "problem": "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), OO' = 7 cm. Xác định vị trí tương đối.",
        "claim": "Em kết luận hai đường tròn cắt nhau tại hai điểm. Em chưa so sánh tổng và hiệu bán kính, nhờ kiểm tra.",
    },
}


def ask(problem, lid, step):
    history = [
        {"role": "assistant", "text": "Em đã thử làm bài thế nào?"},
        {"role": "student", "text": step},
    ]
    return ask_tutor(
        problem, step, lid, history,
        turn=1, use_ai=False, learner_model={}, phase="S1"
    )


class ChapterVT1T3Matrix(unittest.TestCase):
    def test_T1_five_lessons_no_solution_dump(self):
        for lid, case in CASES.items():
            with self.subTest(lesson=lid, stage="T1"):
                step = "Em chưa biết bắt đầu làm thế nào, gợi ý cho em một bước đầu được không?"
                reply, source, meta = ask(case["problem"], lid, step)
                state = meta["learning"]["pedagogy_state"]["stage"]
                self.assertEqual("exploring", state, msg=reply)
                self.assertTrue(reply.strip(), msg=lid)
                # A single "Em hãy ..." instruction is also a valid Socratic
                # scaffold; punctuation is not the educational outcome.
                self.assertTrue(
                    "?" in reply or "em hãy" in reply.lower() or "em thử" in reply.lower(),
                    msg=reply,
                )
                self.assertFalse(meta["lesson_completed"], msg=reply)
                self.assertFalse(meta["session_closed"], msg=reply)
                self.assertFalse(meta["ai_used"])
                self.assertNotIn("bài học đã hoàn thành", reply.lower())

    def test_T2_five_lessons_claim_alone_is_not_full_solution(self):
        for lid, case in CASES.items():
            with self.subTest(lesson=lid, stage="T2"):
                reply, source, meta = ask(case["problem"], lid, case["claim"])
                stage = meta["learning"]["pedagogy_state"]["stage"]
                self.assertEqual("concluded", stage, msg=reply)
                self.assertTrue(reply.strip(), msg=lid)
                self.assertFalse(meta["lesson_completed"], msg=reply)
                self.assertFalse(meta["session_closed"], msg=reply)
                self.assertNotIn("bài học đã hoàn thành", reply.lower())

    def test_T3_five_lessons_student_writes_own_proof(self):
        for lid, case in CASES.items():
            with self.subTest(lesson=lid, stage="T3"):
                step = (
                    "Em muốn trình bày lời giải tự luận cho bài này. "
                    "Em mới đọc được đề, chưa biết nên viết câu mở đầu thế nào. "
                    "Hãy gợi ý để em tự viết, đừng giải thay."
                )
                reply, source, meta = ask(case["problem"], lid, step)
                stage = meta["learning"]["pedagogy_state"]["stage"]
                self.assertEqual("writing", stage, msg=reply)
                self.assertTrue(reply.strip(), msg=lid)
                self.assertIn("?", reply, msg=reply)
                # T3 must actually scaffold writing, not merely ask the
                # learner to re-check arithmetic or old T1 given data.
                self.assertTrue(
                    any(word in reply.lower() for word in ("viết", "câu", "trình bày")),
                    msg=reply,
                )
                self.assertFalse(meta["lesson_completed"], msg=reply)
                self.assertFalse(meta["session_closed"], msg=reply)
                self.assertNotIn("bài này đã hoàn thành", reply.lower())


if __name__ == "__main__":
    unittest.main()
