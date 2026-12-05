"""V5.5 shared tutoring regression checks across B13, B14, B15, B16, B17."""
import unittest

from circle_tutor import ask_tutor
from unified_pedagogy_v55 import arithmetic_error, detect_task, scaffold, off_topic


CASES = [
 ("b13", "Cho đường tròn (O; 5 cm), điểm M có OM = 3 cm. Xác định vị trí M.", "point_position", "OM"),
 ("b14", "Cho đường tròn (O; 10 cm), dây AB = 16 cm. Gọi H là trung điểm AB. Tính OH.", "chord_distance", "dây"),
 ("b15", "Cho hình quạt tròn bán kính 6 cm góc ở tâm 60 độ. Tính diện tích hình quạt.", "sector", "bán kính"),
 ("b16", "Cho đường tròn (O; 5 cm), đường thẳng a cách O 4 cm. Xác định vị trí tương đối của đường thẳng và đường tròn.", "line_circle", "R"),
 ("b17", "Cho hai đường tròn (O; 5 cm) và (O'; 3 cm), khoảng cách hai tâm OO'=7 cm. Xác định vị trí tương đối.", "two_circles", "R"),
]


class SharedPedagogyTests(unittest.TestCase):
    def test_classifies_representative_tasks(self):
        for lid, problem, expected, _ in CASES:
            with self.subTest(lesson=lid):
                found = detect_task(problem, lid)
                self.assertIsNotNone(found)
                self.assertEqual(found[0], expected)

    def test_scaffold_is_contextual_and_not_full_solution(self):
        for lid, problem, _, term in CASES:
            with self.subTest(lesson=lid):
                reply = scaffold(problem, "Em chưa biết bắt đầu", lid, [], 1, "S1")
                self.assertIsNotNone(reply)
                self.assertIn(term.lower(), reply[0].lower())
                self.assertTrue(reply[0].endswith((".","?")))
                self.assertNotIn("bài học đã hoàn thành", reply[0].lower())

    def test_arithmetic_checks_multiple_lessons(self):
        bad = ["10² − 8² = 35", "169 − 25 = 143",
               "5 + 3 = 9", "4 * 6 = 25", "36 / 6 = 5"]
        for expr in bad:
            with self.subTest(expr=expr):
                self.assertIn("kiểm tra lại", arithmetic_error(expr).lower())
        for expr in ["10² − 8² = 36", "169 − 25 = 144",
                     "5 + 3 = 8", "36 / 6 = 6"]:
            self.assertIsNone(arithmetic_error(expr))
        self.assertIsNone(arithmetic_error("OH² = OA² − AH²"))

    def test_all_lessons_route_wrong_arithmetic_before_fallback(self):
        for lid, problem, _, _ in CASES:
            with self.subTest(lesson=lid):
                step = "Em tính được 5 + 3 = 9 nên em nghĩ vậy."
                answer, source, meta = ask_tutor(
                    problem, step, lid, [{"role":"student","text":step}],
                    turn=1, use_ai=False
                )
                self.assertIn("kiểm tra", answer.lower())
                self.assertIn("phép tính", source.lower())
                self.assertFalse(meta["lesson_completed"])

    def test_b13_wrong_position_from_classroom_screenshot(self):
        problem=("Cho đường tròn (O; 5 cm) và điểm M sao cho OM = 3 cm. "
                 "Xác định vị trí của điểm M đối với đường tròn (O).")
        step=("Em thấy OM = 3 cm nhỏ hơn bán kính R = 5 cm "
              "nên em nghĩ điểm M nằm ngoài đường tròn (O).")
        reply, source, meta=ask_tutor(
            problem, step, "b13", [{"role":"student","text":step}],
            turn=1, use_ai=False
        )
        self.assertIn("kết luận", reply.lower())
        self.assertIn("nhỏ hơn", reply.lower())
        self.assertNotIn("hãy chỉ ra bán kính", reply.lower())
        self.assertIn("kiểm chứng lập luận", source.lower())
        self.assertFalse(meta["lesson_completed"])

    def test_b13_mismatch_with_different_numbers(self):
        from unified_pedagogy_v55 import diagnose_task_mismatch
        cases=[
            ("Cho đường tròn (O; 6 cm), OM = 4 cm. Xác định vị trí M.",
             "OM = 4 cm < R = 6 cm nên M nằm ngoài đường tròn.", "nhỏ hơn"),
            ("Cho đường tròn (O; 3 cm), OM = 7 cm. Xác định vị trí M.",
             "OM = 7 cm > R = 3 cm nên M nằm trong đường tròn.", "lớn hơn"),
            ("Cho đường tròn (O; 5 cm), OM = 5 cm. Xác định vị trí M.",
             "OM = 5 cm = R = 5 cm nên M nằm ngoài đường tròn.", "bằng"),
        ]
        for problem, step, expected in cases:
            with self.subTest(problem=problem):
                reply=diagnose_task_mismatch(problem,step,"b13")
                self.assertIsNotNone(reply)
                self.assertIn(expected,reply)

    def test_b13_correct_claim_not_flagged(self):
        from unified_pedagogy_v55 import diagnose_task_mismatch
        problem="Cho đường tròn (O; 5 cm), OM = 3 cm. Xác định vị trí điểm M."
        step="OM = 3 cm < R = 5 cm nên điểm M nằm trong đường tròn (O)."
        self.assertIsNone(diagnose_task_mismatch(problem,step,"b13"))

    def test_b13_wrong_numeric_givens_checked_first(self):
        from unified_pedagogy_v55 import diagnose_task_mismatch
        problem="Cho đường tròn (O; 5 cm), OM = 3 cm. Xác định vị trí M."
        step="OM = 8 cm < R = 5 cm nên M nằm ngoài đường tròn."
        reply=diagnose_task_mismatch(problem,step,"b13")
        self.assertIsNotNone(reply)
        self.assertIn("số liệu",reply)

    def test_shared_does_not_reask_given_numbers(self):
        for lid, problem, _, _ in CASES:
            with self.subTest(lid=lid):
                step="Em đã có R = 5 cm và OM = 3 cm."
                question=scaffold(problem,step,lid,[{"role":"student","text":step}],1,"S1")
                self.assertIsNotNone(question)
                self.assertNotIn("em hãy chỉ ra bán kính",question[0].lower())

    def test_b13_corrected_answer_closes_even_with_gemini_enabled(self):
        from unittest.mock import patch
        problem=("Cho đường tròn (O; 5 cm) và điểm M sao cho OM = 3 cm. "
                 "Xác định vị trí của điểm M đối với đường tròn (O).")
        correction=("Em đã hiểu. Vì OM = 3 cm nhỏ hơn bán kính R = 5 cm "
                    "nên điểm M nằm trong đường tròn (O), không phải nằm ngoài. "
                    "Em đã sửa lại kết luận của mình.")
        prior=("Em thấy OM = 3 cm nhỏ hơn bán kính R = 5 cm "
               "nên em nghĩ điểm M nằm ngoài đường tròn (O).")
        history=[
            {"role":"student","text":prior},
            {"role":"assistant","text":"Em thử kiểm tra lại kết luận của mình?"},
            {"role":"student","text":correction},
        ]
        with patch("circle_tutor.ai_is_enabled", return_value=True):
            reply,source,meta=ask_tutor(
                problem,correction,"b13",history,turn=2,use_ai=True
            )
        self.assertTrue(meta["lesson_completed"],reply)
        # UI uses the completion flag as the authoritative status even
        # when the early stage classifier still labels the turn exploring.
        self.assertTrue(meta["session_closed"],reply)
        self.assertIn("Xác nhận hoàn thành B13",source)

    def test_repeated_fallback_is_not_identical(self):
        lid, problem, _, _ = CASES[2]
        previous = [{"role":"assistant","text":"Em hãy tìm bán kính và số đo góc ở tâm của hình quạt."}]
        reply = scaffold(problem,"Em chưa biết bắt đầu",lid,previous,1,"S1")
        self.assertNotEqual(reply[0],previous[0]["text"])

    def test_off_topic_ai_guard(self):
        problem=CASES[1][1]
        self.assertTrue(off_topic(problem,"b14","Đề đang hỏi số đo cung hay góc ở tâm?"))
        self.assertFalse(off_topic(problem,"b14","Em đã xác định tam giác vuông nào để tính OH?"))

    def test_no_false_completion_from_answer_only(self):
        lid, problem, _, _ = CASES[0]
        answer, source, meta = ask_tutor(problem,"Vậy M nằm trong đường tròn.",
                lid,[{"role":"student","text":"Vậy M nằm trong đường tròn."}],1,False)
        self.assertFalse(meta["lesson_completed"])


if __name__ == "__main__":
    unittest.main()
