import unittest

from image_reader import _safe_image_api_error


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
