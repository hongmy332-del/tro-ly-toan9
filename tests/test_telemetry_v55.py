"""Unit tests for synthetic V5.5 telemetry. No real GitHub requests."""
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from telemetry_v55 import event_from_turn, upload_event


class TelemetryV55Tests(unittest.TestCase):
    def sample(self, **extra):
        options = dict(revision="36d7be79", lesson="b14", phase="S1",
                       turn=2, source="Gia sư AI Gemini · gợi mở thích ứng",
                       meta={"ai_used": True, "diagnostic": "SECRET STUDENT DETAIL",
                             "fallback_reason": "ClientError:404"}, use_ai=True)
        options.update(extra)
        return event_from_turn(**options)

    def test_allowlist_contains_no_student_material(self):
        value=self.sample(meta={"ai_used":True,"student_work":"PRIVATE",
                                "diagnostic":"STUDENT DETAILS",
                                "GEMINI_API_KEY":"API_SECRET"})
        blob=json.dumps(value,ensure_ascii=False)
        for secret in ("PRIVATE","STUDENT DETAILS","API_SECRET","GEMINI_API_KEY","diagnostic"):
            self.assertNotIn(secret,blob)
        self.assertEqual(value["lesson"],"b14")

    def test_reason_sanitized(self):
        value=self.sample(meta={"fallback_reason":"secret = TOP SECRET"})
        self.assertEqual(value["reason"],"redacted")

    def test_channel_metadata(self):
        value=self.sample(source="Học liệu giáo viên · dự phòng thích ứng",
                          meta={"api_error":True,"fallback_reason":"ClientError:404"})
        self.assertEqual(value["channel"],"fallback")
        self.assertTrue(value["api_error"])
        self.assertEqual(value["reason"],"ClientError:404")

    def test_no_token_no_network(self):
        with patch("telemetry_v55.request.urlopen") as call:
            self.assertFalse(upload_event(self.sample(),""))
        call.assert_not_called()

    def test_issues_only_and_no_token_in_body(self):
        class Response:
            status=201
            def __enter__(self): return self
            def __exit__(self,*args): pass
        with patch("telemetry_v55.request.urlopen",return_value=Response()) as send:
            self.assertTrue(upload_event(self.sample(),"FAKE_TOKEN"))
            req=send.call_args.args[0]
            self.assertIn("/issues/5/comments",req.full_url)
            self.assertNotIn("FAKE_TOKEN",json.loads(req.data)["body"])

    def test_audit_flags_in_metadata_no_raw_text(self):
        report=self.sample(audit={
            "status":"flagged_for_review",
            "flags":["repeated_prompt", "API_SECRET", "b14_circular_right_triangle"],
            "learner_text":"PRIVATE"
        })
        raw=json.dumps(report,ensure_ascii=False)
        self.assertEqual(report["quality_status"],"flagged_for_review")
        self.assertEqual(report["quality_flags"],
                         ["b14_circular_right_triangle","repeated_prompt"])
        self.assertNotIn("PRIVATE",raw)
        self.assertNotIn("API_SECRET",raw)
        self.assertEqual(report["quality_scope"],"limited_rules")

    def test_b14_audit_enum_whitelisted(self):
        report=self.sample(audit={
            "b14_student_error":"student_secret",
            "b14_teaching_response":"scaffold_rule_passed",
            "flags":["b14_student_unproved_right"],
            "status":"guard_intervened"
        })
        self.assertEqual(report["b14_student_error"],"not_applicable")
        self.assertEqual(report["b14_teaching_response"],"scaffold_rule_passed")
        self.assertNotIn("student_secret",json.dumps(report))

    def test_b15_audit_enum_whitelisted(self):
        report=self.sample(audit={
            "b15_student_error":"user_STUDENT_SECRET",
            "b15_teaching_response":"scaffold_rule_passed",
            "flags":["b15_student_wrong_annulus_formula","UNTRUSTED"],
            "status":"guard_intervened"
        })
        self.assertEqual(report["b15_student_error"],"not_applicable")
        self.assertEqual(report["b15_teaching_response"],"scaffold_rule_passed")
        self.assertEqual(report["quality_flags"],["b15_student_wrong_annulus_formula"])
        self.assertNotIn("STUDENT_SECRET",json.dumps(report))

    def test_github_error_does_not_block_chat(self):
        with patch("telemetry_v55.request.urlopen",
                   side_effect=HTTPError("url",403,"denied",{},None)):
            self.assertFalse(upload_event(self.sample(),"FAKE_TOKEN"))


if __name__=="__main__":
    unittest.main()
