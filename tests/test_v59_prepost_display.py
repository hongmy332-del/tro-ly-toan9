"""Regression for displayed pre/post rubric comparisons (synthetic HS01)."""
from pathlib import Path
import unittest

from research_data_v59 import (
    RUBRIC_KEYS, new_rubric_row, combine_rubrics, paired_rubric_summary
)

ROOT = Path(__file__).resolve().parents[1]
RESEARCH_UI = (ROOT / "research_ui_v59.py").read_text(encoding="utf-8")


def example(code, phase, scores, form):
    return new_rubric_row(
        code, phase, form, dict(zip(RUBRIC_KEYS, scores))
    )


class PrePostDisplayV59(unittest.TestCase):
    def test_chronological_table_rows_regardless_of_input_order(self):
        before = example("HS01", "Trước", [1, 1, 1, 0, 1], "A")
        after = example("HS01", "Sau", [2, 2, 2, 1, 2], "B")
        records = combine_rubrics([after], [before])
        self.assertEqual([r["phase"] for r in records], ["Trước", "Sau"])

    def test_expected_synthetic_total_and_delta(self):
        rows = [
            example("HS01", "Trước", [1, 1, 1, 0, 1], "A"),
            example("HS01", "Sau", [2, 2, 2, 1, 2], "B"),
        ]
        summary = paired_rubric_summary(rows)
        self.assertEqual(summary["matched_count"], 1)
        before = sum(summary["metrics"][k]["Trước"] for k in RUBRIC_KEYS)
        after = sum(summary["metrics"][k]["Sau"] for k in RUBRIC_KEYS)
        self.assertEqual((before, after, after - before), (4, 9, 5))

    def test_comparison_chart_does_not_stack_separate_scores(self):
        # Streamlit defaults stack=None to Vega's default, which stacks
        # the bars. For KHKT, pre/post values must be side-by-side.
        self.assertIn("stack=False", RESEARCH_UI)
        self.assertIn('y_label="Điểm trung bình mỗi tiêu chí (0–3)"', RESEARCH_UI)
        self.assertIn('tot_pre.metric("Tổng điểm TB Trước /15"', RESEARCH_UI)
        self.assertIn('tot_post.metric("Tổng điểm TB Sau /15"', RESEARCH_UI)
        self.assertIn('tot_delta.metric("Chênh lệch quan sát"', RESEARCH_UI)


if __name__ == "__main__":
    unittest.main()
