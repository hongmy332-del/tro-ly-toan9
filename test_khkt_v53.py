"""Chạy bằng: python -m unittest -v test_khkt_v53.py"""
import unittest
from khkt_v53 import classify_b17, apply_v53
from circle_tutor import _repeats_answered_circle_question, _t2_check_intersection_b17, _t2_check_b17, _validate_ai_reply, _ai_reply_validation_reason, _extract_response, _completion_b17, ask_tutor, _b14_false_sgk_attribution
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

    def test_t3_actionable_statement_without_question_is_accepted(self):
        reply = ("Câu mở đầu của em đã đủ dữ kiện. Tiếp theo, em hãy tự viết "
                 "phép so sánh các bán kính với khoảng cách giữa hai tâm.")
        self.assertEqual(_validate_ai_reply(reply, "", stage="writing"), reply)
        self.assertIsNone(_ai_reply_validation_reason(reply, "writing"))
        self.assertEqual(_ai_reply_validation_reason(reply, "exploring"), "missing_question_T1")

    def test_t3_declarative_without_action_is_rejected(self):
        reply = "Bài này có nhiều thông tin và cần suy nghĩ thật kỹ trước khi làm."
        self.assertEqual(_ai_reply_validation_reason(reply, "writing"), "missing_next_action_T3")
        self.assertIsNone(_validate_ai_reply(reply, "", stage="writing"))

    def test_t3_valid_question_is_still_accepted(self):
        reply = "Em đã nhận diện các bán kính rồi. Vậy em sẽ so sánh khoảng cách hai tâm với tổng nào?"
        self.assertEqual(_validate_ai_reply(reply, "", stage="writing"), reply)

    def test_t3_multiline_action_is_normalized(self):
        reply = "Câu của em đã ghi đủ dữ kiện.\\nEm hãy tự trình bày tiếp phép tính."
        reply = reply.replace("\\n", "\n")
        self.assertEqual(
            _validate_ai_reply(reply, "", stage="writing"),
            "Câu của em đã ghi đủ dữ kiện. Em hãy tự trình bày tiếp phép tính."
        )

    def test_full_solution_still_blocked_in_t3(self):
        reply = "Đáp án đúng là hai đường tròn tiếp xúc ngoài. Em hãy chép vào vở."
        self.assertEqual(_ai_reply_validation_reason(reply, "writing"), "possible_full_solution")
        self.assertIsNone(_validate_ai_reply(reply, "", stage="writing"))

    def test_b17_no_repeat_number_after_student_has_concluded(self):
        student = ("Em tính được R + r = 5 + 3 = 8 cm và R - r = 5 - 3 = 2 cm. "
                   "Vì 2 < 7 < 8, em nghĩ hai đường tròn cắt nhau tại hai điểm "
                   "phân biệt. Thầy/cô hãy kiểm tra lập luận của em.")
        self.assertTrue(_repeats_answered_circle_question(
            "Hai đường tròn có bao nhiêu điểm chung?", student))
        self.assertTrue(_repeats_answered_circle_question(
            "Em hãy cho biết vị trí tương đối và số điểm chung?", student))
        self.assertFalse(_repeats_answered_circle_question(
            "Em hãy tự viết câu kết luận vào lời giải.", student))
        self.assertFalse(_repeats_answered_circle_question(
            "Em đã thử cách nào?", "Em chưa biết làm bài toán."))

    def test_b17_verify_exact_student_text_despite_wrong_prior_state(self):
        problem = ("Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), "
                   "biết OO' = 7 cm. Xác định vị trí tương đối "
                   "của hai đường tròn và số điểm chung của chúng.")
        student = ("Em tính được R + r = 5 + 3 = 8 cm và R - r = 5 - 3 = 2 cm. "
                   "Khoảng cách hai tâm OO' = 7 cm nên 2 < 7 < 8. "
                   "Em nghĩ hai đường tròn cắt nhau tại hai điểm phân biệt. "
                   "Thầy/cô hãy kiểm tra lập luận của em.")
        for prior in ("exploring", "concluded", "writing"):
            with self.subTest(prior=prior):
                reply, source, meta = ask_tutor(
                    problem, student, "b17",
                    [{"role": "assistant", "text": "Em thử so sánh d với tổng hiệu."},
                     {"role": "student", "text": student}],
                    2, False, learner_model={"pedagogy_state": {"stage": prior}},
                )
                self.assertEqual(source, "Kiểm chứng theo dữ kiện đề bài")
                self.assertIn("kết luận hai điểm chung của em đúng", reply)
                self.assertNotIn("có bao nhiêu điểm chung", reply.lower())
                self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])
                self.assertFalse(meta["lesson_completed"])

    def test_t2_b17_two_points_student_already_concluded(self):
        problem = "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), biết OO'=7 cm."
        step = ("Em tính được R + r = 5 + 3 = 8 cm và R − r = 5 − 3 = 2 cm. "
                "Vì 2 < 7 < 8 em nghĩ hai đường tròn cắt nhau tại hai điểm "
                "phân biệt. Thầy cô hãy kiểm tra lập luận của em.")
        msg = [{"role": "student", "text": step}]
        response, source, meta = ask_tutor(problem, step, "b17", msg, 2, False)
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "concluded")
        self.assertEqual(source, "Kiểm chứng theo dữ kiện đề bài")
        self.assertTrue(meta["learning"]["pedagogy_state"]["conclusion_verified"])
        self.assertIn("kết luận hai điểm chung của em đúng", response)
        self.assertNotIn("có bao nhiêu điểm chung?", response)
        self.assertFalse(meta["lesson_completed"])

    def test_t2_b17_intersection_rejects_wrong_arithmetic(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 7 cm."
        step = ("Em tính R + r = 5 + 3 = 9 cm và kết luận hai đường tròn "
                "cắt nhau tại hai điểm. Hãy kiểm tra giúp em.")
        reply = _t2_check_intersection_b17(problem, step)
        self.assertIn("sửa phép tính tổng", reply)
        self.assertNotIn("kết luận hai điểm chung của em đúng", reply)

    def test_t2_b17_intersection_does_not_certify_ambiguous_data(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm, OO'=7 cm, d=8 cm."
        step = "Em kết luận hai đường tròn cắt nhau tại hai điểm. Kiểm tra giúp em."
        self.assertIsNone(_t2_check_intersection_b17(problem, step))

    def test_t2_b17_intersection_does_not_certify_uncertain_student(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm, OO'=7 cm."
        step = "Em chưa hiểu tại sao hai đường tròn cắt nhau tại hai điểm. Kiểm tra giúp em."
        self.assertIsNone(_t2_check_intersection_b17(problem, step))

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


    def test_t3_finish_two_intersections_with_history(self):
        problem = "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), biết OO'=7 cm."
        given = "Ta có hai đường tròn (O; 5 cm) và (O'; 3 cm), với OO'=7 cm."
        solution = ("Ta có R + r = 5 + 3 = 8 cm và |R − r| = |5 − 3| = 2 cm. "
                    "Vì |R − r| = 2 < OO' = 7 < R + r = 8 nên hai đường tròn "
                    "(O) và (O') cắt nhau tại hai điểm phân biệt. "
                    "Đây là lời giải hoàn chỉnh của em. Nếu đúng, xác nhận em đã hoàn thành bài học.")
        messages = [{"role":"student","text":given},{"role":"student","text":solution}]
        reply, source, meta = ask_tutor(
            problem, solution, "b17", messages, 3, False,
            learner_model={"pedagogy_state":{"stage":"writing"}})
        self.assertEqual(source,"Đánh giá kết thúc bài học")
        self.assertTrue(meta["lesson_completed"])
        self.assertTrue(meta["session_closed"])
        self.assertIn("Bài này đã hoàn thành",reply)

    def test_t3_finish_two_intersections_wrong_sum_is_not_completed(self):
        problem = "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), biết OO'=7 cm."
        text = ("R + r = 5 + 3 = 9 cm và |R−r| = |5−3| = 2 cm. "
                "Vì |R−r| = 2 < OO'=7 < R+r=9 nên hai đường tròn "
                "cắt nhau tại hai điểm phân biệt. Nếu đúng hãy xác nhận em đã hoàn thành bài học.")
        reply, _, meta = ask_tutor(problem,text,"b17",
            [{"role":"student","text":"Ta có hai đường tròn O và O', OO'=7 cm."},
             {"role":"student","text":text}],3,False,
            learner_model={"pedagogy_state":{"stage":"writing"}})
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertNotIn("Bài này đã hoàn thành",reply)

    def test_t3_finish_two_intersections_missing_proof(self):
        problem = "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), biết OO'=7 cm."
        text = ("Hai đường tròn cắt nhau tại hai điểm phân biệt. "
                "Nếu đúng, xác nhận em đã hoàn thành bài học.")
        reply, _, meta = ask_tutor(problem,text,"b17",
            [{"role":"student","text":text}],2,False,
            learner_model={"pedagogy_state":{"stage":"writing"}})
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])

    def test_t3_finish_verified_with_complete_student_history(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm."
        first = "Em tính được R + r = 5 + 3 = 8 cm và OO' = 8 cm. Hai đường tròn tiếp xúc ngoài."
        draft = 'Em viết tiếp: "Ta có R + r = 5 + 3 = 8 (cm). Do đó OO\' = R + r."'
        final = ("Em đã sửa kết luận: Vì OO' = R + r nên hai đường tròn tiếp xúc ngoài "
                 "và có đúng một điểm chung. Thầy cô hãy xác nhận và kết thúc hướng dẫn.")
        messages = [
            {"role": "student", "text": first},
            {"role": "assistant", "text": "Em hãy trình bày lại lời giải."},
            {"role": "student", "text": draft},
            {"role": "student", "text": final},
        ]
        reply, source, meta = ask_tutor(
            problem, final, "b17", messages, 3, False,
            learner_model={"pedagogy_state": {"stage": "writing"}},
        )
        self.assertEqual(meta["learning"]["pedagogy_state"]["stage"], "writing")
        self.assertTrue(meta["lesson_completed"])
        self.assertTrue(meta["session_closed"])
        self.assertTrue(meta["learning"]["lesson_completed"])
        self.assertIn("Bài này đã hoàn thành", reply)
        self.assertNotIn("?", reply)
        self.assertNotIn("bài toán khác", reply)
        self.assertEqual(source, "Đánh giá kết thúc bài học")

    def test_t3_rejects_wrong_conclusion_but_stops_on_explicit_request(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm."
        step = ("Vì OO' = R + r nên hai đường tròn cắt nhau tại hai điểm phân biệt. "
                "Em muốn kết thúc phần hướng dẫn.")
        reply, _, meta = ask_tutor(
            problem, step, "b17", [{"role": "student", "text": step}], 2, False,
            learner_model={"pedagogy_state": {"stage": "writing"}},
        )
        self.assertFalse(meta["lesson_completed"])
        self.assertTrue(meta["session_closed"])
        self.assertIn("mâu thuẫn", reply)
        self.assertNotIn("đã hoàn thành", reply)

    def test_t3_conditional_finish_without_proof_is_not_completed_or_closed(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm."
        step = ("Vì OO' = R + r nên hai đường tròn tiếp xúc ngoài và có đúng một điểm chung. "
                "Nếu đúng, hãy xác nhận và kết thúc phần hướng dẫn.")
        reply, _, meta = ask_tutor(
            problem, step, "b17", [{"role": "student", "text": step}], 1, False,
            learner_model={"pedagogy_state": {"stage": "writing"}},
        )
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertIn("chưa thấy đủ bước tính", reply)

    def test_t3_finish_not_triggered_without_explicit_end(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm và OO' = 8 cm."
        step = "Em muốn viết tiếp câu cuối: Vì OO' = R + r nên hai đường tròn tiếp xúc ngoài."
        _, _, meta = ask_tutor(
            problem, step, "b17", [{"role": "student", "text": step}], 2, False,
            learner_model={"pedagogy_state": {"stage": "writing"}},
        )
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])

    def test_t3_wrong_external_tangency_gets_specific_math_feedback(self):
        problem = ("Cho hai đường tròn có bán kính lần lượt là 5 cm và 3 cm, "
                   "khoảng cách giữa hai tâm OO' = 7 cm.")
        step = ("Em viết kết luận: Vì OO' = 7 cm nên hai đường tròn tiếp xúc ngoài "
                "và có đúng một điểm chung. Em đã hoàn thành bài giải. "
                "Thầy/cô hãy kiểm tra, nếu đúng thì xác nhận và kết thúc hướng dẫn.")
        reply, source, meta = ask_tutor(
            problem, step, "b17", [
                {"role": "student", "text": "Em muốn trình bày lời giải tự luận."},
                {"role": "student", "text": step},
            ], 2, False, learner_model={"pedagogy_state": {"stage": "writing"}}
        )
        self.assertEqual(source, "Đánh giá kết thúc bài học")
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assertIn("chưa đúng", reply)
        self.assertIn("R + r = 8", reply)
        self.assertIn("OO' = 7", reply)
        self.assertNotIn("chưa thấy đủ câu kết luận", reply)

    def test_t3_finish_rejects_conflicting_problem_data(self):
        problem = "Hai đường tròn có R = 5 cm, r = 3 cm, OO' = 7 cm."
        history = [
            {"role": "student", "text": "Em viết Ta có R + r = 5 + 3 = 8 cm."},
        ]
        final = ("Vì OO' = R + r nên hai đường tròn tiếp xúc ngoài và có một điểm chung. "
                 "Em muốn kết thúc phần hướng dẫn.")
        reply, completed = _completion_b17(problem, final, history)
        self.assertFalse(completed)
        self.assertNotIn("Bài này đã hoàn thành", reply)


    def test_b14_blocks_falsely_attributed_theorem(self):
        incorrect = ("Em có thể viện dẫn trực tiếp định lý về đường kính vuông góc "
                     "với một dây trong sách giáo khoa để áp dụng.")
        self.assertTrue(_b14_false_sgk_attribution(incorrect, "b14"))

    def test_b14_does_not_block_proof_by_right_triangles(self):
        correct = ("Em hãy xét hai tam giác vuông OHA và OHB: "
                   "OA và OB có bằng nhau không?")
        self.assertFalse(_b14_false_sgk_attribution(correct, "b14"))

    def test_b14_guard_does_not_change_other_lessons(self):
        incorrect = ("Em có thể viện dẫn trực tiếp định lý về đường kính "
                     "vuông góc với một dây trong sách giáo khoa.")
        self.assertFalse(_b14_false_sgk_attribution(incorrect, "b17"))



if __name__ == "__main__":
    unittest.main()
