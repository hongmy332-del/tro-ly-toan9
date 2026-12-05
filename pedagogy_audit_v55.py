"""Conservative, rule-based audits of synthetic tutoring trials.

This is a detector for a short list of known errors, NOT an automated
verification of mathematical truth or an evaluation of learner competence.
Raw problem, dialogue, tutor answer never leave this Python process.
"""
from __future__ import annotations

from difflib import SequenceMatcher
import re

from circle_curriculum import normalize
from b14_misconception_v55 import student_assumes_unproved_right_angle, guided_proof_check
from b15_misconception_v55 import annulus_formula_misconception, guided_annulus_check
from b15_arc_misconception_v55 import arc_length_error, guided_arc_check
from b15_sector_misconception_v55 import sector_area_error, guided_sector_check
from b16_line_circle_v55 import line_circle_error, guided_line_circle_check
from b16_tangent_point_v55 import tangent_at_a_unjustified, guided_tangent_point_check
from b16_two_tangents_v55 import two_tangents_unjustified, guided_two_tangents_check
from b14_b16_progress_v56 import circular_tangent_reply, verify_third_turn_hint
from interlesson_router_v56 import detect_linked_lessons
from circle_tutor import (
    _b14_assumes_unproved_right_triangles,
    _b14_false_sgk_attribution,
)

AUDIT_FLAGS = frozenset({
    "multiple_questions", "solution_dump", "repeated_prompt",
    "b14_circular_right_triangle", "b14_unsupported_sgk",
    "b14_blocked_ai_reply", "b14_student_unproved_right",
    "b14_guidance_needs_review",
    "b15_student_wrong_annulus_formula", "b15_guidance_needs_review",
    "b15_student_arc_area_formula", "b15_student_arc_missing_fraction",
    "b15_student_sector_full_circle",
    "b16_student_distance_less", "b16_student_distance_equal",
    "b16_student_distance_greater", "b16_student_tangent_point",
    "b16_student_two_tangents",
    "b16_guidance_needs_review",
    "b14_b16_circular_tangent_triangle", "interlesson_proof_step_guard",
    "interlesson_circular_ai_rejected", "interlesson_guidance_needs_review",
})


def audit_turn(*, lesson: str, problem: str, student_step: str, reply: str,
               messages: list, meta: dict) -> dict:
    """Return ONLY fixed flag names and status; never return raw source text."""
    if lesson not in ("b13", "b14", "b15", "b16", "b17"):
        return {"status": "not_evaluated", "flags": [], "scope": "limited_rules",
                "b14_student_error": "not_applicable",
                "b14_teaching_response": "not_applicable",
                "b15_student_error": "not_applicable",
                "b15_teaching_response": "not_applicable",
                "b16_student_error": "not_applicable",
                "b16_teaching_response": "not_applicable"}
    if not isinstance(reply, str) or not reply.strip():
        return {"status": "not_evaluated", "flags": [], "scope": "limited_rules",
                "b14_student_error": "not_applicable",
                "b14_teaching_response": "not_applicable",
                "b15_student_error": "not_applicable",
                "b15_teaching_response": "not_applicable",
                "b16_student_error": "not_applicable",
                "b16_teaching_response": "not_applicable"}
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

    b14_student_error = "not_applicable"
    b14_teaching_response = "not_applicable"
    if lesson == "b14" and student_assumes_unproved_right_angle(
        problem, student_step, lesson
    ):
        b14_student_error = "unproved_right_triangle"
        flags.add("b14_student_unproved_right")
        # A fixed scaffold can be checked against this narrowly defined rubric.
        # AI replies and other open-ended explanations need teacher review;
        # absence of other flags is NOT enough to certify them.
        if (meta or {}).get("b14_correction") == "deterministic_scaffold" and (
            guided_proof_check(reply)
        ):
            b14_teaching_response = "scaffold_rule_passed"
        else:
            b14_teaching_response = "needs_review"
            flags.add("b14_guidance_needs_review")

    b15_student_error = "not_applicable"
    b15_teaching_response = "not_applicable"
    if lesson == "b15" and annulus_formula_misconception(
        problem, student_step, lesson
    ):
        b15_student_error = "annulus_radius_difference_squared"
        flags.add("b15_student_wrong_annulus_formula")
        if (meta or {}).get("b15_correction") == "deterministic_scaffold" and (
            guided_annulus_check(reply)
        ):
            b15_teaching_response = "scaffold_rule_passed"
        else:
            b15_teaching_response = "needs_review"
            flags.add("b15_guidance_needs_review")

    # Only one narrow B15 misconception can be attributed to the turn.
    # Reject a plausible-looking reply if its scaffold has not passed the
    # corresponding rule's rubric.
    if lesson == "b15" and b15_student_error == "not_applicable":
        arc_error = arc_length_error(problem, student_step, lesson)
        if arc_error is not None:
            b15_student_error = arc_error
            if arc_error == "arc_area_as_length":
                flags.add("b15_student_arc_area_formula")
            else:
                flags.add("b15_student_arc_missing_fraction")
            if (meta or {}).get("b15_correction") == "deterministic_scaffold" and (
                guided_arc_check(reply, arc_error)
            ):
                b15_teaching_response = "scaffold_rule_passed"
            else:
                b15_teaching_response = "needs_review"
                flags.add("b15_guidance_needs_review")

    if lesson == "b15" and b15_student_error == "not_applicable":
        sector_error = sector_area_error(problem, student_step, lesson)
        if sector_error == "sector_full_circle_area":
            b15_student_error = sector_error
            flags.add("b15_student_sector_full_circle")
            if (meta or {}).get("b15_correction") == "deterministic_scaffold" and (
                guided_sector_check(reply)
            ):
                b15_teaching_response = "scaffold_rule_passed"
            else:
                b15_teaching_response = "needs_review"
                flags.add("b15_guidance_needs_review")

    b16_student_error = "not_applicable"
    b16_teaching_response = "not_applicable"
    if lesson == "b16":
        b16_error = line_circle_error(problem, student_step, lesson)
        if b16_error is not None:
            b16_student_error = b16_error
            b16_flag = {
                "distance_less_wrong_position": "b16_student_distance_less",
                "distance_equal_wrong_position": "b16_student_distance_equal",
                "distance_greater_wrong_position": "b16_student_distance_greater",
            }[b16_error]
            flags.add(b16_flag)
            if (meta or {}).get("b16_correction") == "deterministic_scaffold" and (
                guided_line_circle_check(reply, b16_error)
            ):
                b16_teaching_response = "scaffold_rule_passed"
            else:
                b16_teaching_response = "needs_review"
                flags.add("b16_guidance_needs_review")

    # Independently cover the proof-gap case after the distance checks;
    # do not relabel a turn already attributed to a different B16 error.
    if lesson == "b16" and b16_student_error == "not_applicable" and (
        tangent_at_a_unjustified(problem, student_step, lesson)
    ):
        b16_student_error = "tangent_point_not_verified"
        flags.add("b16_student_tangent_point")
        if (meta or {}).get("b16_correction") == "deterministic_scaffold" and (
            guided_tangent_point_check(reply)
        ):
            b16_teaching_response = "scaffold_rule_passed"
        else:
            b16_teaching_response = "needs_review"
            flags.add("b16_guidance_needs_review")

    if lesson == "b16" and b16_student_error == "not_applicable" and (
        two_tangents_unjustified(problem, student_step, lesson)
    ):
        b16_student_error = "two_tangents_not_verified"
        flags.add("b16_student_two_tangents")
        if (meta or {}).get("b16_correction") == "deterministic_scaffold" and (
            guided_two_tangents_check(reply)
        ):
            b16_teaching_response = "scaffold_rule_passed"
        else:
            b16_teaching_response = "needs_review"
            flags.add("b16_guidance_needs_review")

    # Scope this guard to the actual B14+B16 combined problem, regardless
    # of which primary lesson the original router selected.
    interlinked = detect_linked_lessons(problem, lesson).get("lessons", [])
    if circular_tangent_reply(problem, student_step, reply, interlinked):
        flags.add("b14_b16_circular_tangent_triangle")
    if (meta or {}).get("fallback_reason") == "v56_interlesson_second_step":
        if verify_third_turn_hint(reply):
            flags.add("interlesson_proof_step_guard")
        else:
            flags.add("interlesson_guidance_needs_review")
    if (meta or {}).get("fallback_reason") == "v56_interlesson_circular_rejected":
        flags.add("interlesson_circular_ai_rejected")

    items = sorted(flags & AUDIT_FLAGS)
    if ("interlesson_proof_step_guard" in items or
            "interlesson_circular_ai_rejected" in items):
        status = "guard_intervened"
    elif b16_teaching_response == "scaffold_rule_passed":
        status = "guard_intervened"
    elif b15_teaching_response == "scaffold_rule_passed":
        status = "guard_intervened"
    elif b14_teaching_response == "scaffold_rule_passed":
        status = "guard_intervened"
    elif "b14_blocked_ai_reply" in items:
        status = "guard_intervened"
    elif items:
        status = "flagged_for_review"
    else:
        status = "no_rule_triggered"
    return {
        "status": status, "flags": items, "scope": "limited_rules",
        "b14_student_error": b14_student_error,
        "b14_teaching_response": b14_teaching_response,
        "b15_student_error": b15_student_error,
        "b15_teaching_response": b15_teaching_response,
        "b16_student_error": b16_student_error,
        "b16_teaching_response": b16_teaching_response,
    }
