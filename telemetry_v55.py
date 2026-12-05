"""Opt-in, metadata-only test tracking. No student content or identifiers."""
import json
import re
from datetime import datetime, timezone
from urllib import request, error

ISSUE_URL = "https://api.github.com/repos/hongmy332-del/tro-ly-toan9/issues/5/comments"
VIEW_URL = "https://github.com/hongmy332-del/tro-ly-toan9/issues/5"


def event_from_turn(*, revision, lesson, phase, turn, source, meta, use_ai, audit=None):
    """Explicit allowlist; NEVER serialize problem, transcript, or student ID."""
    meta = meta if isinstance(meta, dict) else {}
    src = str(source).lower()
    channel = ("gemini" if "gia sư ai gemini" in src
               else "fallback" if "dự phòng" in src
               else "verifier" if "kiểm chứng" in src else "other")
    reason = str(meta.get("fallback_reason") or "none")
    if not re.fullmatch(r"[A-Za-z0-9_:\-]{1,60}", reason):
        reason = "redacted"
    model = str(meta.get("model_used") or "none")
    if not re.fullmatch(r"gemini-[A-Za-z0-9.\-]{1,40}", model):
        model = "none"
    rev = str(revision)
    if not re.fullmatch(r"[0-9a-f]{8,12}", rev):
        rev = "unknown"
    return {
        "kind": "v55_test_event",
        "utc": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "revision": rev,
        "lesson": lesson if lesson in ("b13", "b14", "b15", "b16", "b17") else "unknown",
        "phase": phase if phase in ("S0", "S1", "S2", "S3") else "unknown",
        "turn": max(0, min(100, int(turn))),
        "requested_gemini": bool(use_ai),
        "channel": channel,
        "ai_used": bool(meta.get("ai_used")),
        "api_error": bool(meta.get("api_error")),
        "reason": reason,
        "model": model,
        "completed": bool(meta.get("lesson_completed")),
        "closed": bool(meta.get("session_closed")),
        # Whitelisted, fixed-value flags; never include text or student details.
        "quality_status": (
            audit.get("status") if isinstance(audit, dict)
            and audit.get("status") in
            ("no_rule_triggered", "flagged_for_review", "guard_intervened", "not_evaluated")
            else "not_evaluated"
        ),
        "quality_flags": sorted({
            code for code in (audit.get("flags", []) if isinstance(audit, dict) else [])
            if isinstance(code, str) and code in (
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
            )
        }),
        "linked_lessons": [
            lid for lid in ("b13", "b14", "b15", "b16", "b17")
            if lid in (meta.get("linked_lessons") if
                       isinstance(meta.get("linked_lessons"), list) else [])
        ],
        "interlesson_completion_gate": (
            meta.get("interlesson_completion_gate")
            if meta.get("interlesson_completion_gate") in (
                "out_of_scope", "not_review_turn", "review_intent_matched",
            ) else "not_applicable"
        ),
        "interlesson_completion_check": (
            meta.get("interlesson_completion_check")
            if meta.get("interlesson_completion_check") in (
                "verified_5_steps", "chord_congruence",
                "perpendicular_bisector", "tangent_triangles_congruence",
                "tangent_criterion", "out_of_order", "uncertain_conclusion",
            ) else "not_applicable"
        ),
        "interlesson_progress": (
            meta.get("interlesson_progress")
            if meta.get("interlesson_progress") in (
                "chord_congruence_perpendicular_claimed",
                "equal_tangents_segments_claimed",
            ) else "not_applicable"
        ),
        "quality_scope": "limited_rules",
        "b14_student_error": (
            audit.get("b14_student_error")
            if isinstance(audit, dict)
            and audit.get("b14_student_error") in ("unproved_right_triangle", "not_applicable")
            else "not_applicable"
        ),
        "b14_teaching_response": (
            audit.get("b14_teaching_response")
            if isinstance(audit, dict)
            and audit.get("b14_teaching_response") in
            ("scaffold_rule_passed", "needs_review", "not_applicable")
            else "not_applicable"
        ),
        "b15_student_error": (
            audit.get("b15_student_error")
            if isinstance(audit, dict)
            and audit.get("b15_student_error") in
            ("annulus_radius_difference_squared", "arc_area_as_length",
             "arc_missing_angle_fraction", "sector_full_circle_area",
             "not_applicable")
            else "not_applicable"
        ),
        "b15_teaching_response": (
            audit.get("b15_teaching_response")
            if isinstance(audit, dict)
            and audit.get("b15_teaching_response") in
            ("scaffold_rule_passed", "needs_review", "not_applicable")
            else "not_applicable"
        ),
        "b16_student_error": (
            audit.get("b16_student_error")
            if isinstance(audit, dict)
            and audit.get("b16_student_error") in (
                "distance_less_wrong_position", "distance_equal_wrong_position",
                "distance_greater_wrong_position",
                "tangent_point_not_verified",
                "two_tangents_not_verified", "not_applicable"
            ) else "not_applicable"
        ),
        "b16_teaching_response": (
            audit.get("b16_teaching_response")
            if isinstance(audit, dict)
            and audit.get("b16_teaching_response") in (
                "scaffold_rule_passed", "needs_review", "not_applicable"
            ) else "not_applicable"
        ),
    }


def upload_event(event, token):
    """Only a synthetic-trial event may be posted; errors never block tutoring."""
    if not token or not isinstance(event, dict) or event.get("kind") != "v55_test_event":
        return False
    keys = ("kind", "utc", "revision", "lesson", "phase", "turn",
            "requested_gemini", "channel", "ai_used", "api_error",
            "reason", "model", "completed", "closed",
            "quality_status", "quality_flags", "linked_lessons",
            "interlesson_progress", "interlesson_completion_check",
            "interlesson_completion_gate", "quality_scope",
            "b14_student_error", "b14_teaching_response",
            "b15_student_error", "b15_teaching_response",
            "b16_student_error", "b16_teaching_response")
    safe = {key: event.get(key) for key in keys}
    body = "V5.5 technical test report (no learner content):\n\n~~~json\n" + (
        json.dumps(safe, ensure_ascii=False, indent=2)) + "\n~~~"
    req = request.Request(
        ISSUE_URL,
        data=json.dumps({"body": body}).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "toan9-v55-anonymous-test",
        },
    )
    try:
        with request.urlopen(req, timeout=7) as res:
            return res.status == 201
    except (error.HTTPError, error.URLError, OSError, TimeoutError, ValueError):
        return False
