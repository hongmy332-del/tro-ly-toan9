"""Gemini model lifecycle: narrow, safe retry on legacy model 404."""
import unittest

from gemini_model_policy import DEFAULT_MODEL, generate_with_legacy_replacement


class ApiError(Exception):
    def __init__(self, code):
        super().__init__("API error")
        self.code=code


class FakeModels:
    def __init__(self, error_code=None, replacement_error=None):
        self.calls=[]
        self.error_code=error_code
        self.replacement_error=replacement_error

    def generate_content(self, **kw):
        self.calls.append(kw["model"])
        if kw["model"] == "gemini-2.5-flash" and self.error_code:
            raise ApiError(self.error_code)
        if kw["model"] == "gemini-3.5-flash-lite" and self.replacement_error:
            raise ApiError(self.replacement_error)
        return "OK"


class GeminiModelRetryTests(unittest.TestCase):
    def test_legacy_model_404_retries_once(self):
        models=FakeModels(404)
        reply, model, switched=generate_with_legacy_replacement(
            models, model="gemini-2.5-flash",contents="hello",config="json"
        )
        self.assertEqual(reply,"OK")
        self.assertEqual(model,"gemini-3.5-flash-lite")
        self.assertTrue(switched)
        self.assertEqual(models.calls,["gemini-2.5-flash","gemini-3.5-flash-lite"])

    def test_other_errors_do_not_retry(self):
        for status in (400,403,429,500,503):
            with self.subTest(status=status):
                models=FakeModels(status)
                with self.assertRaises(ApiError):
                    generate_with_legacy_replacement(models,model="gemini-2.5-flash",contents="hi")
                self.assertEqual(models.calls,["gemini-2.5-flash"])

    def test_modern_model_404_never_silently_changes(self):
        models=FakeModels(replacement_error=404)
        with self.assertRaises(ApiError):
            generate_with_legacy_replacement(models,model="gemini-3.5-flash-lite",contents="hi")
        self.assertEqual(models.calls,["gemini-3.5-flash-lite"])

    def test_failed_replacement_preserves_error(self):
        models=FakeModels(404,replacement_error=429)
        with self.assertRaises(ApiError) as err:
            generate_with_legacy_replacement(models,model="gemini-2.5-flash",contents="hi")
        self.assertEqual(err.exception.code,429)
        self.assertEqual(len(models.calls),2)

    def test_supported_model_no_retry(self):
        models=FakeModels()
        reply, model, switched=generate_with_legacy_replacement(models,model=DEFAULT_MODEL,contents="hi")
        self.assertEqual((reply,model,switched),("OK",DEFAULT_MODEL,False))
        self.assertEqual(models.calls,[DEFAULT_MODEL])

    def test_no_model_defaults_to_current(self):
        models=FakeModels()
        _,model,switched=generate_with_legacy_replacement(models,model=None,contents="hi")
        self.assertEqual(model,DEFAULT_MODEL)
        self.assertFalse(switched)


if __name__ == "__main__":
    unittest.main()
