"""15 scenario checks: 5 Chapter-V lessons x T1/T2/T3.

These are deterministic controller tests, not a claim of Gemini quality.
They verify intent routing only; mathematical correctness needs separate tests.
"""
import unittest

from pedagogical_controller import analyze_pedagogical_state

CASES = {
    "b13": (
        "Cho (O; 5 cm), OM = 3 cm. Em chưa biết bắt đầu từ đâu.",
        "Em kết luận điểm M nằm trong đường tròn. Thầy cô kiểm tra giúp.",
        "Em đã kết luận điểm M nằm trong đường tròn, hãy hướng dẫn em trình bày lời giải.",
    ),
    "b14": (
        "Cho dây AB và trung điểm H. Em chưa biết bắt đầu chứng minh OH vuông góc AB.",
        "Em kết luận OH vuông góc AB. Hãy kiểm tra căn cứ giúp em.",
        "Em có kết luận OH vuông góc AB, hãy hướng dẫn em trình bày bài giải.",
    ),
    "b15": (
        "Cho cung 90 độ bán kính 8 cm. Em chưa biết bắt đầu tính độ dài cung.",
        "Em kết luận độ dài cung là 4π cm, xin kiểm tra giúp em.",
        "Em tìm được kết quả 4π cm, hãy hướng dẫn em trình bày lời giải từng bước.",
    ),
    "b16": (
        "Cho đường tròn bán kính 5 cm và đường thẳng cách tâm 5 cm. Em chưa biết bắt đầu.",
        "Em kết luận đường thẳng tiếp xúc đường tròn, hãy kiểm tra giúp em.",
        "Em đã kết luận đường thẳng tiếp xúc đường tròn; hãy hướng dẫn em trình bày bài giải.",
    ),
    "b17": (
        "Cho hai đường tròn bán kính 5 và 3 cm, OO' = 7 cm. Em chưa biết bắt đầu.",
        "Em kết luận hai đường tròn cắt nhau tại hai điểm, thầy cô kiểm tra giúp.",
        "Em đã kết luận hai đường tròn cắt nhau tại hai điểm; hãy hướng dẫn em trình bày lời giải.",
    ),
}
STAGES = ("exploring", "concluded", "writing")


class ChapterVIntentMatrix(unittest.TestCase):
    def test_fifteen_t1_t2_t3_intents(self):
        checked = 0
        for lesson, texts in CASES.items():
            for phase, (message, expected) in enumerate(zip(texts, STAGES), start=1):
                with self.subTest(lesson=lesson, phase=f"T{phase}"):
                    actual = analyze_pedagogical_state(message, [], None)
                    self.assertEqual(actual["stage"], expected)
                    self.assertFalse(actual["completion_requested"])
                    checked += 1
        self.assertEqual(checked, 15)

    def test_t3_persists_across_five_lessons(self):
        for lesson, texts in CASES.items():
            with self.subTest(lesson=lesson):
                current = "Ta có các dữ kiện theo đề bài, em sẽ viết câu tiếp theo."
                state = analyze_pedagogical_state(
                    current,
                    [{"role": "student", "text": texts[2]}],
                    {"stage": "writing", "conclusion_verified": False},
                )
                self.assertEqual(state["stage"], "writing")

    def test_explicit_new_session_resets_old_t3(self):
        state = analyze_pedagogical_state(
            "Em muốn làm bài khác, chưa biết bắt đầu.",
            [],
            {"stage": "writing"},
        )
        self.assertEqual(state["stage"], "exploring")


if __name__ == "__main__":
    unittest.main()
