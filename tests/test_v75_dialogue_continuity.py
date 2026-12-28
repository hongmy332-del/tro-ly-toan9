"""Synthetic turns through the public tutor, including uploaded exercise text."""
import re
import sys
import unittest
from unittest.mock import patch

from circle_curriculum import EXERCISES, normalize
from circle_tutor import ask_tutor
from sgk_geometry_fixtures import CASES, USER_SYMMETRY_CASE as PROBLEM, EMPTY_IMAGE_NOTE
from test_tutor_regression_gate import fake_gemini_failure
from tutor_continuity import guard_response

C = "Vì C đối xứng với A qua O nên OA=OC=R, nên C thuộc đường tròn (O)"
B = "Vì B đối xứng với A qua d nên OB=OA=R, nên B thuộc (O)"
D = "Vì D đối xứng với B qua O nên OD=OB=R, nên D thuộc (O)"
PROTEST = "Tôi đã trả lời C thuộc (O) đúng rồi mà"


def chat(problem, steps, lesson=None, ai=False, history=()):
    history = list(history)
    model = {}
    for turn, step in enumerate(steps, 1):
        history.append(dict(role="student", text=step))
        reply, source, meta = ask_tutor(problem, step, lesson, history, turn, ai,
                                        learner_model=model)
        model = meta.get("learning", {})
        history.append(dict(role="assistant", text=reply))
        yield reply, meta


class Continuity(unittest.TestCase):
    def test_user_report(self):
        for suffix in ("", EMPTY_IMAGE_NOTE):
            for lesson in (None, "b13"):
                with self.subTest(lesson=lesson, image=bool(suffix)):
                    out = list(chat(PROBLEM+suffix, [C, PROTEST], lesson,
                                    history=[dict(role="assistant", text="C có thuộc (O) không?")]))
                    self.assertIn("đúng C thuộc (O)", out[0][0])
                    self.assertIn("OB", out[0][0])
                    for reply, meta in out:
                        self.assertFalse(meta["lesson_completed"] or meta["session_closed"])
                        self.assertNotIn("bài thuộc phần", reply)
                        self.assertNotIn("vẽ hoặc mô tả", reply)
                        self.assertNotIn("OC", reply)
                    self.assertNotEqual(out[0][0], out[1][0])

    def test_step_memory_and_part_transition(self):
        out = list(chat(PROBLEM, [B, C, PROTEST, D]))
        self.assertIn("OC", out[0][0])
        self.assertIn("OD", out[1][0])
        self.assertIn("OD", out[2][0])
        self.assertIn("ý b", out[3][0])
        self.assertFalse(any(m["lesson_completed"] for _, m in out))

    def test_wrong_uncertain_or_assistant_not_verified(self):
        for text in [C+"?", C.replace("OA=OC", "OA=OD"), C.replace("qua O", "qua d"),
                     C.replace("=R", "=2R"), "Em đoán "+C, PROTEST, D]:
            reply, meta = next(chat(PROBLEM, [text], history=[dict(role="assistant", text=C)]))
            self.assertNotIn("đã chứng minh đúng", reply)
            self.assertFalse(meta["lesson_completed"])
        reply, _ = next(chat(PROBLEM.replace("qua O và điểm", "qua I và điểm"), [C]))
        self.assertNotIn("đã chứng minh đúng", reply)

    def test_renamed_points_and_no_number(self):
        rename = str.maketrans("ABCDO", "MNPQK")
        problem = re.sub(r"\b[ABCDO]+\b", lambda m: m[0].translate(rename),
                         PROBLEM.removeprefix("5.3. "))
        reply, _ = next(chat(problem, [C.translate(rename)]))
        self.assertIn("đúng P thuộc (K)", reply)
        self.assertIn("KN", reply)

    def test_no_repeated_question_when_stuck(self):
        tasks = [(p, None) for p in CASES.values()] + [
            (e["problem"], e["lesson"]) for e in EXERCISES]
        for index, (problem, lesson) in enumerate(tasks):
            with self.subTest(case=index):
                seen = set()
                for reply, meta in chat(problem, ["Em chưa hiểu."]*12, lesson):
                    self.assertFalse(meta["session_closed"] or meta["lesson_completed"])
                    self.assertNotIn("bài thuộc phần", reply)
                    if "?" in reply:
                        self.assertNotIn(normalize(reply), seen)
                        seen.add(normalize(reply))

    def test_ai_failure_and_rephrased_question(self):
        with patch.dict(sys.modules, fake_gemini_failure()), patch(
                "circle_tutor.ai_is_enabled", return_value=True), patch(
                "circle_tutor.secret_value", return_value="TEST_ONLY"):
            out = list(chat(PROBLEM, ["Em chưa hiểu.", C, PROTEST], ai=True))
            self.assertTrue(out[0][1]["api_error"])
            self.assertIn("đúng C thuộc (O)", out[1][0])
            self.assertFalse(any(m["lesson_completed"] for _, m in out))
        for question in ("Mình cùng xem tiếp nhé. C có thuộc (O) không?",
                         "Em thử nghĩ tiếp. Em so sánh OB với OA thế nào?"):
            before = "Hãy xét trục d. Em so sánh OB với OA thế nào?"
            result = (question, "Gia sư AI Gemini · gợi mở thích ứng", {"ai_used": True})
            reply, _, meta = guard_response(PROBLEM, C, [dict(role="assistant", text=before)], result)
            self.assertFalse(meta["ai_used"])
            self.assertNotEqual(reply, question)
