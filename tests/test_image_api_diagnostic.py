import unittest
import json

from image_reader import _safe_image_api_error, parse_image_response
from geometry_image_input import normalize_diagram_description


class ImageDiagramContractTests(unittest.TestCase):
    def test_structured_ocr_boundary(self):
        from sgk_geometry_fixtures import USER_SYMMETRY_CASE, OCR_VISIBLE_REGION
        from geometry_geogebra_v60 import construction_options, commands
        from geometry_diagram_v57 import match_diagram
        from interlesson_router_v56 import detect_linked_lessons
        for note in ("", OCR_VISIBLE_REGION,
                     "Không thấy hình vẽ trong phần có thể nhìn thấy của ảnh gốc.",
                     "Ảnh đề bài chỉ chứa văn bản, không có hình vẽ minh họa."):
            with self.subTest(note=note):
                parsed = parse_image_response(json.dumps({
                    "problem_text": USER_SYMMETRY_CASE,
                    "diagram_description": note,
                    "uncertain_details": ["Kiểm tra ký hiệu điểm"],
                    "image_quality": "rõ",
                }, ensure_ascii=False))
                self.assertEqual(parsed["problem_text"], USER_SYMMETRY_CASE)
                self.assertEqual(parsed["diagram_description"], "")
                self.assertEqual(parsed["uncertain_details"], ["Kiểm tra ký hiệu điểm"])
                p = parsed["problem_text"]
                options = construction_options(p, match_diagram(p, detect_linked_lessons(p)["lessons"]))
                self.assertTrue(options)
                self.assertTrue(commands(next(iter(options.values()))))

    def test_real_and_uncertain_notes_are_not_removed(self):
        for note in ("A thuộc d.", "Không rõ hình vẽ.", "Không có hình vẽ trong ảnh. OA = 4 cm.",
                     "Hình vẽ minh họa không có điểm D.", "Không có hình vẽ trong ảnh 5.37.",
                     "Không thấy rõ hình vẽ.", "Không có hình vẽ, trừ đường tròn."):
            with self.subTest(note=note):
                self.assertEqual(normalize_diagram_description(note), note)
                parsed = parse_image_response(json.dumps({"problem_text": "Cho đường tròn (O).", "diagram_description": note}))
                self.assertEqual(parsed["diagram_description"], note)


class ProviderError(Exception):
    def __init__(self, code=None, details=None, status_code=None):
        super().__init__("private request content: synthetic-secret")
        self.code = code
        self.details = details
        self.status_code = status_code


class ImageApiDiagnosticTests(unittest.TestCase):
    def test_known_codes(self):
        for code in (400, 401, 403, 404, 408, 429, 500, 502, 503, 504):
            with self.subTest(code=code):
                message = _safe_image_api_error(ProviderError(code))
                self.assertIn(f"API {code}", message)
                self.assertNotIn("synthetic-secret", message)

    def test_allowlisted_reason_only(self):
        error = ProviderError(400, {"error": {"details": [
            {"reason": "API_KEY_INVALID", "metadata": {"secret": "synthetic-secret"}}]}})
        message = _safe_image_api_error(error)
        self.assertIn("API_KEY_INVALID", message)
        self.assertNotIn("synthetic-secret", message)

    def test_unknown_reason_and_code_not_exposed(self):
        error = ProviderError(400, [{"reason": "synthetic-secret"}])
        self.assertNotIn("synthetic-secret", _safe_image_api_error(error))
        self.assertNotIn("synthetic-secret", _safe_image_api_error(ProviderError("synthetic-secret")))
        self.assertIn("Không xác định", _safe_image_api_error(ProviderError(418)))

    def test_status_code_fallback(self):
        self.assertIn("API 429", _safe_image_api_error(ProviderError(status_code=429)))


if __name__ == "__main__":
    unittest.main()
