import unittest
from pedagogical_controller import (
    analyze_pedagogical_state, pedagogy_instruction,
    STAGE_EXPLORING, STAGE_CONCLUDED, STAGE_WRITING, finish_requested,
)

class PedagogyTests(unittest.TestCase):
    def state(self, txt, messages=None, previous_state=None):
        return analyze_pedagogical_state(txt, messages, previous_state)

    def test_unknown_start(self):
        self.assertEqual(self.state("Em chưa biết bắt đầu từ đâu")['stage'], STAGE_EXPLORING)

    def test_dont_confuse_unknown_solution_with_writing(self):
        self.assertEqual(self.state("Em chưa biết lời giải") ["stage"], STAGE_EXPLORING)

    def test_given_values_do_not_imply_conclusion(self):
        steps = [
            "Em xác định được: R=5 cm, r=3 cm và OO'=7 cm.",
            "Em tính được R+r=8 cm và |R-r|=2 cm; 2 < 7 < 8. Hãy gợi ý.",
            "Em đã nêu giả thiết và tính được tổng hai bán kính.",
        ]
        for step in steps:
            with self.subTest(step=step):
                self.assertEqual(self.state(step)["stage"], STAGE_EXPLORING)

    def test_previous_unverified_false_positive_can_recover(self):
        old = {"stage": STAGE_CONCLUDED, "conclusion_verified": False}
        self.assertEqual(
            self.state("Em xác định được R=5 cm, r=3 cm và OO'=7 cm.",
                       previous_state=old)["stage"],
            STAGE_EXPLORING,
        )
        self.assertEqual(
            self.state("2 < 7 < 8. Em cần dùng định lý nào?",
                       previous_state=old)["stage"],
            STAGE_EXPLORING,
        )

    def test_actual_explicit_conclusion_stays_t2(self):
        self.assertEqual(
            self.state("Em kết luận hai đường tròn cắt nhau tại hai điểm phân biệt.")["stage"],
            STAGE_CONCLUDED,
        )

    def test_conclusion_circle(self):
        self.assertEqual(self.state("Em nghĩ hai đường tròn tiếp xúc ngoài và có một điểm chung")['stage'], STAGE_CONCLUDED)

    def test_writing_explicit(self):
        self.assertEqual(self.state("Em đã hiểu, hướng dẫn em trình bày lời giải cho chặt chẽ")['stage'], STAGE_WRITING)

    def test_writing_diacritics(self):
        self.assertEqual(self.state("Em chưa biết viết từng câu trong bài giải")['stage'], STAGE_WRITING)

    def test_writing_history(self):
        messages = [
            {'role': 'student', 'text': "Em đã biết OO' = R + r nên tiếp xúc ngoài"},
            {'role': 'assistant', 'text': "Em thử tính lại nhé"},
        ]
        self.assertEqual(self.state("Hãy hướng dẫn em cách trình bày", messages)['stage'], STAGE_WRITING)

    def test_no_assistant_evidence(self):
        messages = [{'role':'assistant', 'text': 'Hai đường tròn tiếp xúc ngoài'}]
        self.assertEqual(self.state("Em chưa biết bắt đầu", messages)['stage'], STAGE_EXPLORING)

    def test_writing_sticky(self):
        prior = {'stage': STAGE_WRITING}
        self.assertEqual(self.state("Ta có OO' = 8 cm", previous_state=prior)['stage'], STAGE_WRITING)

    def test_restart(self):
        prior = {'stage': STAGE_WRITING}
        self.assertEqual(self.state("Em muốn giải lại từ đầu", previous_state=prior)['stage'], STAGE_EXPLORING)

    def test_unverified(self):
        self.assertFalse(self.state("Hai đường tròn tiếp xúc ngoài")['conclusion_verified'])

    def test_finish_after_writing_stays_t3(self):
        prior = {"stage": STAGE_WRITING}
        answer = self.state(
            "Em sửa kết luận rồi. Thầy cô xác nhận và kết thúc phần hướng dẫn bài này.",
            previous_state=prior,
        )
        self.assertEqual(answer["stage"], STAGE_WRITING)
        self.assertTrue(answer["completion_requested"])
        self.assertFalse(answer["conclusion_verified"])
        self.assertNotIn("completed", answer["stage"])

    def test_finish_negation_not_a_request(self):
        self.assertFalse(finish_requested("Em chưa muốn kết thúc bài này"))
        self.assertFalse(finish_requested("Em không muốn kết thúc bài này"))
        self.assertTrue(finish_requested("Nếu đúng xin xác nhận và kết thúc phần hướng dẫn bài này"))

    def test_instruction(self):
        p = pedagogy_instruction(self.state("Em muốn trình bày lời giải"))
        self.assertIn("T3", p)
        self.assertIn("MỘT", p)

if __name__ == '__main__':
    unittest.main()
