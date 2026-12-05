"""B15 arc-length misconception gate for two bounded, observable errors.

Only act on an explicitly partial arc-length task whose central angle is
between 0 and 360 degrees. A detector is NOT a proof checker or a grader.
The student's raw words never enter telemetry.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from circle_curriculum import normalize

ERROR_AREA = "arc_area_as_length"
ERROR_FRACTION = "arc_missing_angle_fraction"


def _math(text: str) -> str:
    raw = (text or "").lower()
    for old, new in (("−", "-"), ("–", "-"), ("—", "-"), ("²", "^2"),
                     ("×", "*"), ("·", "*"), ("⋅", "*"), ("π", "pi")):
        raw = raw.replace(old, new)
    return re.sub(r"\s+", "", raw)


def _num(text: str) -> Decimal | None:
    try:
        return Decimal(text.replace(",", "."))
    except (InvalidOperation, ValueError):
        return None


def _partial_angle(problem: str) -> bool:
    angles = re.findall(
        r"(\d+(?:[.,]\d+)?)\s*(?:°|độ\b|do\b)",
        problem or "", flags=re.I,
    )
    if len(angles) != 1:
        return False
    n = _num(angles[0])
    return n is not None and 0 < n < 360


def _radius(problem: str) -> Decimal | None:
    raw = problem or ""
    patterns = (
        r"\(\s*O\s*;\s*(\d+(?:[.,]\d+)?)\s*cm\s*\)",
        r"\bR\s*=\s*(\d+(?:[.,]\d+)?)\s*cm\b",
        r"bán\s*kính\s*(?:bằng|là|=)?\s*(\d+(?:[.,]\d+)?)\s*cm\b",
    )
    values = []
    for pat in patterns:
        values.extend(_num(n) for n in re.findall(pat, raw, flags=re.I))
    values = [v for v in values if v is not None and v > 0]
    return values[0] if values and all(v == values[0] for v in values) else None


def arc_length_error(problem: str, student_step: str,
                     lesson: str | None) -> str | None:
    """Return fixed error code for an explicit error, or None if unsure.

    Avoid flagging intermediate whole-circle circumference computations.
    Checking an angle/radius, a full solution, or symbolic equivalence in
    general is outside this detector's narrow remit.
    """
    p = normalize(problem)
    s = normalize(student_step)
    if lesson != "b15" or not _partial_angle(problem):
        return None
    if not ("do dai cung" in p or "chieu dai cung" in p):
        return None
    if not s.strip():
        return None
    # Reject a student explicitly DENYING or correcting the wrong formula.
    if any(t in s for t in (
        "khong dung cong thuc", "khong su dung", "khong phai",
        "em da sua", "em nhan ra", "luc dau em nham",
        "cong thuc nay sai", "cong thuc do sai",
        "khac voi dien tich", "chua phai ket qua",
    )):
        return None

    m = _math(student_step)
    r = _radius(problem)
    # If the learner already uses a fraction of the full circle or
    # correctly proposes dividing by 360, do not flag a preliminary step.
    fraction_applied = bool(re.search(r"/360\b|:360\b", m)) or any(
        t in s for t in ("chia cho 360", "chia 360", "phan cua chu vi",
                       "mot phan sau", "mot phan tu", "lay 1/6", "lay 1/4")
    )

    # Area pi*R^2 or pi*6^2 incorrectly treated as arc LENGTH.
    # The radius is cross-checked with the actual given where numeric.
    area_pattern = re.search(
        r"pi\*?(r|\d+(?:[.,]\d+)?)\^2(?!\w)", m
    )
    if area_pattern and not fraction_applied:
        base = area_pattern.group(1)
        valid_base = base == "r" or (r is not None and _num(base) == r)
        explicitly_length = (
            "do dai cung" in s or "chieu dai cung" in s
            or re.search(r"(?:^|[^\w])l\s*=", student_step, flags=re.I)
        )
        if valid_base and explicitly_length:
            return ERROR_AREA

    if fraction_applied:
        return None

    length_claim = (
        "do dai cung" in s or "chieu dai cung" in s
        or re.search(r"(?:^|[^\w])l\s*=", student_step, flags=re.I)
    )
    if not length_claim:
        return None

    # Explicitly writes arc length as 2*pi*R, or its numeric version
    # without scaling by the central angle. Whole-circle circumference
    # mentioned only as an intermediate is not a misconception.
    arc_assigned = bool(re.search(r"(?:^|[^\w])l\s*=", student_step, re.I))
    claims_whole = any(t in s for t in (
        "bang chu vi", "lay ca chu vi", "lay toan bo chu vi",
        "cung bang chu vi", "cung co do dai bang chu vi",
    ))
    if not (arc_assigned or claims_whole or "do dai cung" in s):
        return None

    compact_assign = re.search(r"(?:^|[.;])l=([^.;]+)", m)
    if compact_assign:
        expr = compact_assign.group(1)
        if re.match(r"2\*?pi\*?(?:r|\d+(?:[.,]\d+)?)(?:=|$|cm)", expr):
            return ERROR_FRACTION
        if r is not None:
            numeric = re.match(r"(\d+(?:[.,]\d+)?)\*?pi(?:=|$|cm)", expr)
            if numeric and _num(numeric.group(1)) == 2 * r:
                return ERROR_FRACTION

    # Spoken explanation where the student calls 2*pi*R the final arc
    # length, not just a preparatory calculation of the circumference.
    if "do dai cung" in s and any(t in s for t in (
        "em tinh do dai cung", "do dai cung ab bang", "do dai cung la",
    )):
        if re.search(r"2\*?pi\*?(?:r|\d+(?:[.,]\d+)?)(?:=|cm|$)", m):
            return ERROR_FRACTION
        if r is not None and re.search(
            r"(?:=|bang)(\d+(?:[.,]\d+)?)pi(?:cm|$)", m
        ):
            for coef in re.findall(r"(\d+(?:[.,]\d+)?)pi(?:cm|$)", m):
                if _num(coef) == 2 * r:
                    return ERROR_FRACTION
    return None


def arc_correction_hint(error: str) -> str:
    """A single reflective question, no answer or full formula."""
    if error == ERROR_AREA:
        return (
            "Em đang dùng πR², đó là công thức tính diện tích hình tròn, "
            "không phải độ dài cung. Muốn tính độ dài cung, ta xét chu vi "
            "đường tròn và góc ở tâm: cung này chiếm bao nhiêu phần của "
            "một vòng tròn?"
        )
    if error == ERROR_FRACTION:
        return (
            "Em đã lấy toàn bộ chu vi đường tròn làm độ dài cung, "
            "nhưng góc ở tâm của cung nhỏ hơn 360°. "
            "Em hãy so sánh góc ở tâm của cung với 360° để xác định "
            "phần chu vi cần lấy?"
        )
    raise ValueError("Unknown B15 arc error")


def guided_arc_check(reply: str, error: str) -> bool:
    """Evaluate only the fixed scaffold shape, not arbitrary AI explanations."""
    if error not in (ERROR_AREA, ERROR_FRACTION):
        return False
    n = normalize(reply)
    if reply.count("?") != 1 or "chu vi" not in n or "cung" not in n:
        return False
    if "goc o tam" not in n:
        return False
    if error == ERROR_AREA and not all(t in n for t in (
        "dien tich hinh tron", "khong phai do dai cung", "phan",
    )):
        return False
    if error == ERROR_FRACTION and not all(t in n for t in (
        "toan bo chu vi", "360", "phan chu vi",
    )):
        return False
    # A final numeric answer, or a full solution, is never a scaffold.
    if re.search(r"\b(?:l|s)\s*=\s*[\dπ]", reply, re.I):
        return False
    if any(t in n for t in ("dap so la", "loi giai hoan chinh")):
        return False
    return True
