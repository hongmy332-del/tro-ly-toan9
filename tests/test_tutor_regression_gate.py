"""B14 end-to-end regression contract.

Tests exercise ask_tutor (student input -> source + response + state), not just
the completion helper. No external Gemini API is contacted.
Run: python -m unittest discover -s tests -p 'test_tutor_regression_gate.py' -v
"""
import sys
import types
import unittest
from unittest.mock import patch

from circle_tutor import ask_tutor


PROBLEM = (
    "Cho đường tròn (O; 10 cm), dây AB = 16 cm. "
    "Gọi H là trung điểm của dây AB. Tính độ dài OH."
)
WRONG = "Em có AH = 8 cm. OH² = 10² − 8² = 35. Vậy OH = 6 cm."
REPAIR = "Em tính lại được 10² − 8² = 100 − 64 = 36. Vậy OH = √36 = 6 cm."
COMPLETE = (
    "Vì OA = OB nên tam giác OAB cân tại O. H là trung điểm của AB "
    "nên OH là đường trung tuyến ứng với đáy AB, do đó OH vuông góc với AB. "
    "Suy ra tam giác OHA vuông tại H. Ta có AH = AB/2 = 8 cm. "
    "Áp dụng định lý Pythagore: OH² = OA² − AH² = 100 − 64 = 36. "
    "Vậy OH = 6 cm."
)


def turns(*items):
    history = [{"role": "assistant", "text": "Em đã thử cách nào?"}]
    history.extend({"role": "student", "text": item} for item in items)
    return history


def tutor(step, *previous, use_ai=False, lesson="b14", learner_model=None):
    return ask_tutor(
        PROBLEM, step, lesson, turns(*previous, step),
        turn=len(previous) + 1, use_ai=use_ai,
        learner_model=learner_model or {},
        phase="S1",
    )


def fake_gemini_failure():
    google = types.ModuleType("google")
    google.__path__ = []
    genai = types.ModuleType("google.genai")
    genai.__path__ = []
    api_types = types.ModuleType("google.genai.types")

    class HttpOptions:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class GenerateContentConfig:
        def __init__(self, **kwargs):
            self.kwargs = kwargs

    class FakeClient:
        def __init__(self, **kwargs):
            self.models = types.SimpleNamespace(
                generate_content=self.generate_content
            )

        @staticmethod
        def generate_content(**kwargs):
            raise RuntimeError("SIMULATED_GEMINI_API_FAILURE")

    api_types.HttpOptions = HttpOptions
    api_types.GenerateContentConfig = GenerateContentConfig
    genai.Client = FakeClient
    genai.types = api_types
    google.genai = genai
    return {
        "google": google,
        "google.genai": genai,
        "google.genai.types": api_types,
    }


class TutorRegressionGate(unittest.TestCase):
    def assert_relevant(self, reply):
        self.assertNotIn("số đo cung", reply.lower())
        self.assertNotIn("cung nhỏ", reply.lower())
        self.assertNotIn("so sánh hai dây", reply.lower())
        self.assertNotIn("đang hỏi độ dài dây", reply.lower())

    def test_wrong_arithmetic_is_checked_before_ai_or_fallback(self):
        for use_ai in (False, True):
            with self.subTest(use_ai=use_ai):
                reply, source, meta = tutor(WRONG, use_ai=use_ai)
                self.assertIn("10", reply)
                self.assertIn("8", reply)
                self.assertIn("phép tính", source.lower())
                self.assertFalse(meta["lesson_completed"])
                self.assertFalse(meta["session_closed"])
                self.assert_relevant(reply)

    def test_arithmetic_corrected_not_asked_to_recompute(self):
        reply, source, meta = tutor(REPAIR, WRONG)
        self.assertIn("vuông góc", reply.lower())
        self.assertNotIn("tính lại", reply.lower())
        self.assertNotIn("bằng bao nhiêu", reply.lower())
        self.assertFalse(meta["lesson_completed"])
        self.assert_relevant(reply)

    def test_full_solution_after_error_is_terminal(self):
        reply, source, meta = tutor(COMPLETE, WRONG, REPAIR)
        self.assertTrue(meta["lesson_completed"])
        self.assertTrue(meta["session_closed"])
        self.assertIn("hoàn thành", reply.lower())
        self.assertNotIn("?", reply)
        self.assertIn("kiểm chứng", source.lower())

    def test_answer_only_is_not_completion(self):
        reply, source, meta = tutor("Vậy OH = 6 cm.")
        self.assertFalse(meta["lesson_completed"])
        self.assertFalse(meta["session_closed"])
        self.assert_relevant(reply)

    def test_gemini_legacy_404_automatically_retries_and_uses_ai(self):
        import json
        calls=[]
        module_map=fake_gemini_failure()
        module=module_map["google.genai"]

        class LegacyNotFound(Exception):
            code=404

        class FakeClient:
            def __init__(self, **kwargs):
                self.models=types.SimpleNamespace(generate_content=self.generate_content)

            @staticmethod
            def generate_content(**kwargs):
                calls.append(kwargs["model"])
                if kwargs["model"] == "gemini-2.5-flash":
                    raise LegacyNotFound("model removed")
                return types.SimpleNamespace(text=json.dumps({
                    "reply": "Em đã sửa phép tính. Em thử giải thích tại sao OH vuông góc với dây AB?",
                    "evidence_quote": "",
                    "needs_work": "Giải thích điều kiện tam giác vuông",
                    "misconception": "",
                    "ready_to_check": False,
                }, ensure_ascii=False))

        module.Client=FakeClient
        with patch.dict(sys.modules,module_map), (
            patch("circle_tutor.ai_is_enabled",return_value=True)
        ), patch("circle_tutor.secret_value",side_effect=lambda key: {
            "GEMINI_MODEL":"gemini-2.5-flash",
            "GEMINI_API_KEY":"TEST_ONLY",
        }.get(key,"")):
            reply,source,meta=tutor(REPAIR,WRONG,use_ai=True)
        self.assertEqual(calls,["gemini-2.5-flash","gemini-3.5-flash-lite"])
        self.assertTrue(meta["ai_used"])
        self.assertFalse(meta["api_error"])
        self.assertTrue(meta["model_replaced"])
        self.assertEqual(meta["model_used"],"gemini-3.5-flash-lite")
        self.assertIn("Gia sư AI Gemini",source)
        self.assertIn("vuông góc",reply.lower())

    def test_b14_rejects_ai_assuming_right_triangles_before_proof(self):
        import json
        from circle_tutor import _b14_assumes_unproved_right_triangles, _b14_sgk_safe_hint

        midpoint_problem=(
            "Cho đường tròn (O; 13 cm), dây AB = 10 cm. "
            "Gọi H là trung điểm của dây AB. Tính OH."
        )
        step=(
            "Em biết H là trung điểm của dây AB và OA = OB, nhưng em "
            "chưa hiểu vì sao OH vuông góc với AB. Em nên dùng kiến thức nào?"
        )
        bad_hint=(
            "Em đã nhận thấy OA = OB và H là trung điểm AB. Em hãy thử xét xem "
            "hai tam giác vuông OHA và OHB có cạnh huyền nào bằng nhau không?"
        )
        self.assertTrue(_b14_assumes_unproved_right_triangles(
            midpoint_problem,step,bad_hint,"b14"
        ))
        self.assertFalse(_b14_assumes_unproved_right_triangles(
            midpoint_problem,step,
            "Hai tam giác OHA và OHB có những cặp cạnh nào bằng nhau?","b14"
        ))
        self.assertNotIn("tam giác vuông",_b14_sgk_safe_hint())

        modules=fake_gemini_failure()
        genai=modules["google.genai"]

        class Client:
            def __init__(self, **kwargs):
                self.models=types.SimpleNamespace(generate_content=self.generate_content)

            @staticmethod
            def generate_content(**kwargs):
                return types.SimpleNamespace(text=json.dumps({
                    "reply":bad_hint, "evidence_quote":"",
                    "needs_work":"", "misconception":"", "ready_to_check":False
                },ensure_ascii=False))

        genai.Client=Client
        history=turns(step)
        with patch.dict(sys.modules,modules), (
            patch("circle_tutor.ai_is_enabled",return_value=True)
        ), patch("circle_tutor.secret_value",side_effect=lambda key:{
            "GEMINI_API_KEY":"TEST_ONLY","GEMINI_MODEL":"gemini-3.5-flash-lite"
        }.get(key,"")):
            reply,source,meta=ask_tutor(
                midpoint_problem,step,"b14",history,1,True
            )
        self.assertFalse(meta["ai_used"])
        self.assertFalse(meta["api_error"])
        self.assertEqual(meta["fallback_reason"],"b14_unproved_right_angle")
        self.assertNotIn("tam giác vuông",reply)
        self.assertIn("cạnh bằng nhau",reply)
        self.assertIn("chống suy luận vòng tròn",source)

    def test_b14_does_not_block_right_triangles_if_perpendicular_given(self):
        from circle_tutor import _b14_assumes_unproved_right_triangles
        problem=(
            "Trong (O) dây AB = 10 cm, OH vuông góc AB tại H. Tính AH."
        )
        self.assertFalse(_b14_assumes_unproved_right_triangles(
            problem,"Em muốn chứng minh OH vuông góc AB?",
            "Hai tam giác vuông OHA và OHB có cạnh huyền bằng nhau không?","b14"
        ))

    def test_gemini_api_failure_has_contextual_fallback(self):
        with patch.dict(sys.modules, fake_gemini_failure()), (
            patch("circle_tutor.ai_is_enabled", return_value=True)
        ), patch("circle_tutor.secret_value", return_value="TEST_ONLY"):
            reply, source, meta = tutor(REPAIR, WRONG, use_ai=True)
        self.assertTrue(meta["api_error"])
        self.assertIn("dự phòng", source.lower())
        self.assertIn("vuông góc", reply.lower())
        self.assertNotIn("tính lại", reply.lower())
        self.assert_relevant(reply)

    def test_gemini_api_failure_does_not_prevent_verified_completion(self):
        with patch.dict(sys.modules, fake_gemini_failure()), (
            patch("circle_tutor.ai_is_enabled", return_value=True)
        ), patch("circle_tutor.secret_value", return_value="TEST_ONLY"):
            reply, source, meta = tutor(COMPLETE, WRONG, REPAIR, use_ai=True)
        self.assertTrue(meta["lesson_completed"])
        self.assertTrue(meta["session_closed"])
        self.assertIn("hoàn thành", reply.lower())
        self.assertNotIn("?", reply)

    def test_wrong_numeric_subtraction_is_not_marked_complete(self):
        bad = "AH = 8 cm. OH² = OA² − AH² = 100 − 64 = 35. Vậy OH = 6 cm."
        reply, source, meta = tutor(bad)
        self.assertFalse(meta["lesson_completed"])
        self.assertIn("kiểm tra", reply.lower())
        self.assert_relevant(reply)

    def test_ambiguous_task_is_not_certified_as_b14(self):
        other = "Tính diện tích hình quạt tròn bán kính 10 cm, góc ở tâm 60°."
        step = "Em được 100 cm²."
        reply, source, meta = ask_tutor(
            other, step, "b15", turns(step), turn=1, use_ai=False
        )
        self.assertFalse(meta["lesson_completed"])


if __name__ == "__main__":
    unittest.main()
