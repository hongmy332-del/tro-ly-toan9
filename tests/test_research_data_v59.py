"""Research module regression and privacy tests; entirely synthetic examples.

No requests, no personal data, no filesystem or database mutations.
"""
import csv
import io
import unittest

from research_data_v59 import (
    EVENT_COLUMNS, RUBRIC_COLUMNS, STUDY_CODE_PATTERN, EVENT_SCHEMA,
    RUBRIC_SCHEMA, make_event, append_event, events_csv, parse_events_csv,
    summarize_events, new_rubric_row, rubric_csv, parse_rubric_csv,
    combine_rubrics, paired_rubric_summary, paired_summary_csv, valid_study_code,
    RUBRIC_KEYS,
)


def sample_event(**kw):
    fields = {
        "study_code": "HS01",
        "session_key": "abc123abc123",
        "lesson": "b16",
        "turn": 1,
        "stage": "concluded",
        "source": "Gia sư AI Gemini · gợi mở thích ứng",
        "meta": {
            "ai_used": True, "hint_level": 1,
            "fallback_reason": None, "lesson_completed": False,
            "session_closed": False,
        },
        "gemini_requested": True,
    }
    fields.update(kw)
    return make_event(**fields)


class AnonymizedEventTests(unittest.TestCase):
    def test_event_schema_contains_only_allowlisted_metadata(self):
        # Treat the source as untrusted; it must NEVER be copied into rows.
        row = sample_event(source="Gia sư AI Gemini: Tên Nguyễn Văn A, SĐT 0901112223")
        self.assertEqual(set(row), set(EVENT_COLUMNS))
        self.assertEqual(row["study_code"], "HS01")
        self.assertEqual(row["channel"], "gemini")
        self.assertNotIn("Nguyễn", str(row))
        self.assertNotIn("0901112223", str(row))
        self.assertFalse(any(x in row for x in (
            "problem", "messages", "transcript", "photo", "audio", "real_name"
        )))
        self.assertNotIn("utc", row)

    def test_optin_code_requires_nonidentifying_pseudonym(self):
        for code in ("HS01", "HS999", "HS000"):
            self.assertTrue(valid_study_code(code))
        for code in ("", "HS1", "HS0000", "NguyenVanA", "=HYPERLINK()", "hs01"):
            self.assertFalse(valid_study_code(code))
        with self.assertRaises(ValueError):
            sample_event(study_code="John")

    def test_event_csv_round_trip_and_no_transcripts(self):
        a = sample_event()
        b = sample_event(turn=2, stage="writing",
                         meta={"ai_used": False, "hint_level": 2,
                               "lesson_completed": True, "session_closed": True})
        data = events_csv([a, b])
        self.assertIn(b"study_code", data)
        self.assertNotIn(b"problem", data)
        self.assertNotIn(b"messages", data)
        reloaded = parse_events_csv(data)
        self.assertEqual(reloaded, [a, b])
        summary = summarize_events(reloaded)
        self.assertEqual(summary["codes"], 1)
        self.assertEqual(summary["sessions"], 1)
        self.assertEqual(summary["turns"], 2)
        self.assertEqual(summary["sessions_completed"], 1)

    def test_guard_dedup_and_channel(self):
        guarded = sample_event(
            source="Kiểm soát gợi mở T2 · không tiết lộ kết luận B16",
            meta={"ai_used": False,
                  "fallback_reason": "v58_b16_t2_answer_leak_rejected",
                  "lesson_completed": False, "session_closed": False},
        )
        self.assertEqual(guarded["guard_applied"], "1")
        self.assertEqual(guarded["channel"], "verifier")
        rows = append_event([], guarded)
        self.assertEqual(append_event(rows, guarded), rows)
        self.assertEqual(summarize_events(rows)["guard_turns"], 1)
        self.assertEqual(summarize_events(rows)["sessions_completed"], 0)

    def test_malformed_files_and_extra_sensitive_columns_are_rejected(self):
        data = events_csv([sample_event()])
        with self.assertRaises(ValueError):
            parse_events_csv(data.replace(b"study_code", b"student_name"))
        with self.assertRaises(ValueError):
            parse_events_csv(data + b"\n" + b"z" * 1_100_000)
        # Inject an extra sensitive column independently of schema version.
        header, body = data.decode("utf-8-sig").split("\n", 1)
        invalid_extra = header + ",raw_chat\n" + body
        with self.assertRaises(ValueError):
            parse_events_csv(invalid_extra.encode())
        with self.assertRaises(ValueError):
            parse_events_csv(b"student_code,problem,messages\nHS01,abc,def")

    def test_conflicting_session_turn_is_rejected_for_summary(self):
        a = sample_event()
        b = sample_event(meta={"ai_used": False})
        with self.assertRaises(ValueError):
            summarize_events([a, b])

    def test_untrusted_freeform_stage_cannot_enter_export(self):
        e = sample_event(stage="student says my school is ABC")
        self.assertEqual(e["stage"], "unknown")
        self.assertNotIn("ABC", events_csv([e]).decode())


def rubric(code, phase, scores=None, form="A"):
    base = dict(zip(RUBRIC_KEYS, scores or (1, 2, 1, 0, 1)))
    return new_rubric_row(code, phase, form, base)


class RubricTests(unittest.TestCase):
    def test_teacher_rubric_roundtrip_and_strict_numeric_scores(self):
        rows = [rubric("HS01", "Trước"), rubric("HS01", "Sau", (2, 3, 2, 1, 2), "B")]
        self.assertEqual(parse_rubric_csv(rubric_csv(rows)), rows)
        with self.assertRaises(ValueError):
            rubric("HS02", "Trước", (4, 1, 1, 1, 1))
        with self.assertRaises(ValueError):
            rubric("HS02", "Trước", ("=1+1", 1, 1, 1, 1))
        with self.assertRaises(ValueError):
            rubric("HS02", "Kiểm tra", (1, 1, 1, 1, 1))

    def test_summary_uses_matched_pairs_only(self):
        rows = [
            rubric("HS01", "Trước", (1, 2, 1, 0, 1)),
            rubric("HS01", "Sau", (2, 3, 2, 1, 2), "B"),
            rubric("HS02", "Trước", (3, 3, 3, 3, 3)),
        ]
        stats = paired_rubric_summary(rows)
        self.assertEqual(stats["matched_count"], 1)
        self.assertEqual(stats["unpaired_count"], 1)
        self.assertEqual(stats["metrics"]["math_reasoning"]["Trước"], 1)
        self.assertEqual(stats["metrics"]["math_reasoning"]["Sau"], 2)
        self.assertEqual(stats["metrics"]["math_reasoning"]["Chênh lệch"], 1)

    def test_cannot_fabricate_results_when_unpaired(self):
        stats = paired_rubric_summary([rubric("HS01", "Trước")])
        self.assertEqual(stats["matched_count"], 0)
        self.assertEqual(stats["metrics"], {})

    def test_aggregate_export_contains_no_individual_codes(self):
        results = paired_rubric_summary([
            rubric("HS01", "Trước", (1, 1, 1, 1, 1)),
            rubric("HS01", "Sau", (2, 2, 2, 2, 2)),
        ])
        report = paired_summary_csv(results).decode("utf-8-sig")
        self.assertEqual(len(report.splitlines()), 6)
        self.assertIn("n_pairs", report)
        self.assertIn("observed_delta", report)
        self.assertNotIn("HS01", report)
        self.assertNotIn("study_code", report)

    def test_conflicting_scores_require_teacher_resolution(self):
        with self.assertRaises(ValueError):
            combine_rubrics(
                [rubric("HS01", "Trước")],
                [rubric("HS01", "Trước", (2, 2, 2, 2, 2))],
            )
        duplicate = rubric("HS01", "Trước")
        self.assertEqual(combine_rubrics([duplicate], [duplicate]), [duplicate])

    def test_reject_extra_columns_from_old_raw_storage_export(self):
        header = ",".join(RUBRIC_COLUMNS + ("student_name",)) + "\n"
        with self.assertRaises(ValueError):
            parse_rubric_csv((header + "HS01,real name").encode())


if __name__ == "__main__":
    unittest.main()
