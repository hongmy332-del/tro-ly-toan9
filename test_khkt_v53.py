"""Chạy bằng: python -m unittest -v test_khkt_v53.py"""
import unittest
from khkt_v53 import classify_b17, apply_v53
from circle_tutor import _t2_check_b17, _validate_ai_reply, _extract_response, ask_tutor
import json


class TestV53Rules(unittest.TestCase):
    def test_unknown(self):
        self.assertEqual(classify_b17("")["code"], "U00")

    def test_help(self):
        self.assertEqual(classify_b17("Em chưa hiểu câu hỏi trước ạ")["code"], "H01")

    def test_missing_difference(self):
        self.assertEqual(classify_b17("Hai đường tròn cắt nhau vì d < R + r")["code"], "E01")

    def test_internal_touch_confused(self):
        self.assertEqual(classify_b17("Tiếp xúc trong khi d = R + r")["code"], "E02")

    def test_external_touch_confused(self):
        self.assertEqual(classify_b17("Tiếp xúc ngoài vì d = |R-r|")["code"], "E03")

    def test_do_not_misclassify_full_condition(self):
        self.assertEqual(classify_b17("Em thấy |R-r| < d < R+r nên hai đường tròn cắt nhau")["code"], "W00")

    def test_no_claim_of_correctness(self):
        result = apply_v53({"hint_level": 1}, student_step="d = R+r theo đề", lesson_id="b17")
        self.assertIn("chưa phát hiện", result["khkt_v53"]["observed_signal"].lower())
        self.assertIn("cần giáo viên", result["khkt_v53"]["validation_status"])

    def test_unrelated_lesson_preserves_level(self):
        result = apply_v53({"hint_level": 3}, student_step="Em chưa hiểu", lesson_id="b14")
        self.assertEqual(result["hint_level"], 3)
        self.assertEqual(result["khkt_v53"]["rule_id"], "OUT_OF_SCOPE")

    def test_repeat_help_escalates_only_as_needed(self):
        messages = [{"role": "student", "text": "Em chưa hiểu"}]
        result = apply_v53({"hint_level": 1}, student_step="Em vẫn chưa hiểu", lesson_id="b17", messages=messages)
        self.assertEqual(result["hint_level"], 2)

    def test_original_plan_unchanged(self):
        plan = {"hint_level": 1, "needs_work": "ban đầu"}
        apply_v53(plan, student_step="Hai đường tròn cắt nhau vì d < R+r", lesson_id="b17")
        self.assertEqual(plan, {"hint_level": 1, "needs_work": "ban đầu"})


    def test_t2_accepts_declarative_ai_reply(self):
        result = "Kết luận của em chính xác vì OO' = R+r = 8 cm, nên hai đường tròn tiếp xúc ngoài."
        self.assertEqual(_validate_ai_reply(result, "", stage="concluded"), result)
        self.assertIsNone(_validate_ai_reply(result, "", stage="exploring"))
        parsed, _ = _extract_response(json.dumps({"reply": result}), "", "concluded")
        self.assertEqual(parsed, result)

    def test_t2_confirm_external_tangency_from_problem(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm. Xét vị trí tương đối."
        step = "Em tính R + r = 5 + 3 = 8 cm và OO' = 8 cm. Em kết luận hai đường tròn tiếp xúc ngoài và có một điểm chung. Thầy cô kiểm tra giúp em có chính xác không?"
        result = _t2_check_b17(problem, step)
        self.assertIsNotNone(result)
        self.assertIn("Kết luận của em chính xác", result)
        self.assertIn("đúng một điểm chung", result)
        self.assertNotIn("?", result)

    def test_t2_rejects_wrong_external_tangency(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 7 cm."
        step = "Em kết luận hai đường tròn tiếp xúc ngoài. Thầy cô kiểm tra giúp em?"
        result = _t2_check_b17(problem, step)
        self.assertIsNotNone(result)
        self.assertIn("chưa đúng", result)
        self.assertNotIn("chính xác", result)

    def test_t2_detects_conflicting_student_distance(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 7 cm."
        step = "OO' = 8 cm nên hai đường tròn tiếp xúc ngoài. Kiểm tra giúp em."
        result = _t2_check_b17(problem, step)
        self.assertIsNotNone(result)
        self.assertIn("đối chiếu lại khoảng cách", result)

    def test_t2_does_not_confirm_without_problem_data(self):
        problem = "Cho hai đường tròn. Xác định vị trí tương đối."
        step = "Em kết luận hai đường tròn tiếp xúc ngoài. Kiểm tra giúp em."
        self.assertIsNone(_t2_check_b17(problem, step))

    def test_t2_do_not_confirm_if_problem_distances_conflict(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm, d = 7 cm."
        step = "Hai đường tròn tiếp xúc ngoài. Kiểm tra giúp em."
        self.assertIsNone(_t2_check_b17(problem, step))

    def test_t2_detects_wrong_student_sum(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm."
        step = "Em tính R + r = 5 + 3 = 9 cm nên hai đường tròn tiếp xúc ngoài. Kiểm tra giúp em."
        result = _t2_check_b17(problem, step)
        self.assertIsNotNone(result)
        self.assertIn("kiểm tra lại phép tính", result)

    def test_t2_ask_tutor_without_gemini_for_explicit_data(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm. Xét vị trí tương đối."
        step = "Em tính R + r = 5 + 3 = 8 cm và OO' = 8 cm. Em kết luận hai đường tròn tiếp xúc ngoài và có đúng một điểm chung. Thầy cô kiểm tra giúp em có chính xác không?"
        reply, source, meta = ask_tutor(
            problem, step, "b17", [{"role": "student", "text": step}], 1, False
        )
        self.assertIn("Kết luận của em chính xác", reply)
        self.assertEqual(source, "Kiểm chứng theo dữ kiện đề bài")
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "concluded")


if __name__ == "__main__":
    unittest.main()
