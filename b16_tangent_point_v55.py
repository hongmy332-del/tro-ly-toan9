"""B16 – a restricted check of an unjustified tangent-at-A inference.

A line passing through A and perpendicular to OA is tangent to (O) AT A
only when A lies on (O). This rule checks selected text-only classroom
cases, not diagrams or arbitrary geometric proofs. It never certifies
a complete proof.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from circle_curriculum import normalize
from b16_line_circle_v55 import _unique_positive, _RADIUS_PATTERNS

ERROR = "tangent_point_not_verified"


def _normalized(text: str) -> str:
    return normalize((text or "").replace("⟂", " vuông góc "))


def _a_on_circle_stated(problem: str) -> bool:
    """Known facts sufficient to suppress a missing-membership warning."""
    n = _normalized(problem)
    if any(s in n for s in (
        "a thuoc duong tron", "a nam tren duong tron", "a o tren duong tron",
        "diem a thuoc duong tron", "diem a nam tren duong tron",
        "a thuoc o", "a nam tren o", "a tren duong tron",
    )):
        return True
    if re.search(r"\bOA\s*=\s*R\b|\bR\s*=\s*OA\b", problem, re.I):
        return True

    # OA=radius is mathematical membership even when "A belongs" is
    # not literally written. Never infer membership from a drawing.
    radius = _unique_positive(_RADIUS_PATTERNS, problem)
    oa = re.findall(r"\bOA\s*=\s*(\d+(?:[.,]\d+)?)\s*cm\b", problem, re.I)
    if radius is not None and len(oa) == 1:
        try:
            return Decimal(oa[0].replace(",", ".")) == radius
        except InvalidOperation:
            pass
    return False


def tangent_at_a_unjustified(problem: str, student_step: str,
                             lesson: str | None) -> bool:
    """Require: relevant construction, student's own asserted inference,
    and no verified membership of A in the problem givens.
    """
    if lesson != "b16":
        return False
    p, s = _normalized(problem), _normalized(student_step)
    if not all(x in p for x in ("duong tron", "oa", "vuong goc")):
        return False
    # The perpendicular has to be constructed through A; otherwise the
    # same words might refer to an unrelated line or construction.
    if not any(x in p for x in (
        "qua a ke duong thang", "di qua a va vuong goc",
        "di qua diem a va vuong goc", "vuong goc voi oa tai a",
        "vuong goc oa tai a", "qua a va vuong goc",
    )):
        return False
    if _a_on_circle_stated(problem):
        return False

    # A mere question, corrected claim or discussion of another pupil
    # must not be labelled as the learner's own conclusion.
    if any(x in s for x in (
        "khong phai la tiep tuyen", "khong la tiep tuyen",
        "chua the ket luan", "chua du can cu", "khong du",
        "em chua biet", "em khong dong y", "em da sua",
        "em nhan ra", "em da nham", "luc dau", "ban dau",
        "ban em noi", "ban em cho rang", "neu", "gia su",
        "tiep tuyen hay khong", "co phai la tiep tuyen",
    )):
        return False
    if not ("tiep tuyen" in s and
            ("tai a" in s or "tai diem a" in s)):
        return False
    if not ("vuong goc" in s and "oa" in s):
        return False
    # The student must actually infer, not only mention the theorem.
    if not any(x in s for x in (
        "nen", "suy ra", "do do", "ket luan", "vi", "cho rang",
    )):
        return False
    # Don't warn on a student's own claimed membership proof; evaluating
    # that proof is outside the scope of this restricted detector.
    if any(x in s for x in (
        "em da chung minh a thuoc", "da xac minh a thuoc",
        "em biet a thuoc", "oa bang ban kinh",
    )):
        return False
    return True


def tangent_point_hint() -> str:
    """One Socratic question; no solution or assertion of tangency."""
    return (
        "Em đang dựa vào điều kiện đường thẳng vuông góc với OA. "
        "Để kết luận đường thẳng ấy là tiếp tuyến tại điểm A của "
        "đường tròn (O), em còn cần kiểm tra điều kiện nào về điểm A?"
    )


def guided_tangent_point_check(reply: str) -> bool:
    """An exact narrow rubric for a deterministic response, not Gemini."""
    n = _normalized(reply)
    return (
        reply.count("?") == 1
        and all(x in n for x in (
            "vuong goc", "oa", "tiep tuyen", "diem a",
            "duong tron", "dieu kien",
        ))
        and not any(x in n for x in (
            "dap an dung la", "vay duong thang la tiep tuyen",
            "do do la tiep tuyen", "a khong thuoc duong tron",
        ))
    )
