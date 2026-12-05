"""Conservative, rule-based audits of synthetic tutoring trials.

This is a detector for a short list of known errors, NOT an automated
verification of mathematical truth or an evaluation of learner competence.
Raw problem, dialogue, tutor answer never leave this Python process.
"""
from __future__ import annotations

from difflib import SequenceMatcher
import re

from circle_curriculum import normalize
from circle_tutor import (
    _b14_assumes_unproved_right_triangles,
    _b14_false_sgk_attribution,
)

AUDIT_FLAGS = frozenset({
    "multiple_questions", "solution_dump", "repeated_prompt",
    "b14_circular_right_triangle", "b14_unsupported_sgk",
    "b14_blocked_ai_reply",
})


def audit_turn(*, lesson: str, problem: str, student_step: str, reply: str,
               messages: list, meta: dict) -> dict:
    """Return ONLY fixed flag names and status; never return raw source text."""
    if lesson not in ("b13", "b14", "b15", "b16", "b17"):
        return {"status": "not_evaluated", "flags": [], "scope": "limited_rules"}
    if not isinstance(reply, str) or not reply.strip():
        return {"status": "not_evaluated", "flags": [], "scope": "limited_rules"}
    flags: set[str] = set()
    n = normalize(reply)
    if reply.count("?") > 2:
        flags.add("multiple_questions")
    if any(term in n for term in (
        "loi giai hoan chinh", "dap an dung la", "dap an cuoi cung la",
    )) or (re.search(r"\bb[uư]ớc\s*1\s*[:.)]", reply, re.I)
           and re.search(r"\bb[uư]ớc\s*2\s*[:.)]", reply, re.I)):
        flags.add("solution_dump")

    # In app the current assistant turn is already appended; discard it.
    previous = [
        str(m.get("text", ""))
        for m in (messages or [])[:-1]
        if isinstance(m, dict) and m.get("role") == "assistant"
    ]
    if len(n) >= 35 and any(
        len(normalize(old)) >= 35 and
        SequenceMatcher(None, n, normalize(old)).ratio() >= 0.95
        for old in previous[-6:]
    ):
        flags.add("repeated_prompt")

    if lesson == "b14":
        if _b14_assumes_unproved_right_triangles(
            problem, student_step, reply, lesson
        ):
            flags.add("b14_circular_right_triangle")
        if _b14_false_sgk_attribution(reply, lesson):
            flags.add("b14_unsupported_sgk")
        # The guard has already substituted a safe reply. Record intervention,
        # not a claim that the PRESENTED response was mathematically wrong.
        if (meta or {}).get("fallback_reason") == "b14_unproved_right_angle":
            flags.add("b14_blocked_ai_reply")

    items = sorted(flags & AUDIT_FLAGS)
    if "b14_blocked_ai_reply" in items:
        status = "guard_intervened"
    elif items:
        status = "flagged_for_review"
    else:
        status = "no_rule_triggered"
    return {"status": status, "flags": items, "scope": "limited_rules"}
