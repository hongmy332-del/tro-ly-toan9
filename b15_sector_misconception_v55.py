"""Conservative B15 sector-area diagnostic and Socratic correction.

Detects the narrowly evidenced misconception of treating whole-circle area
as sector area for a proper sector (0 < central angle < 360 degrees).
It does not validate general symbolic expressions or grade student work.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from circle_curriculum import normalize

SECTOR_ERROR = "sector_full_circle_area"


def _decimal(value: str) -> Decimal | None:
    try:
        return Decimal(value.replace(",", "."))
    except (InvalidOperation, ValueError):
        return None


def _math(text: str) -> str:
    raw = (text or "").lower()
    for a, b in (("−", "-"), ("–", "-"), ("—", "-"), ("²", "^2"),
                 ("×", "*"), ("·", "*"), ("⋅", "*"), ("π", "pi")):
        raw = raw.replace(a, b)
    return re.sub(r"\s+", "", raw)


def _proper_sector(problem: str, lesson: str | None) -> bool:
    p = normalize(problem)
    if lesson != "b15" or not ("hinh quat" in p or "quat tron" in p):
        return False
    if "dien tich" not in p:
        return False
    angles = re.findall(
        r"(\d+(?:[.,]\d+)?)\s*(?:°|độ\b|do\b)",
        problem or "", re.I,
    )
    if len(angles) != 1:
        return False
    angle = _decimal(angles[0])
    return angle is not None and 0 < angle < 360


def _known_radius(problem: str) -> Decimal | None:
    patterns = (
        r"bán\s*kính\s*(?:bằng|là|=)?\s*(\d+(?:[.,]\d+)?)\s*cm\b",
        r"\(\s*O\s*;\s*(\d+(?:[.,]\d+)?)\s*cm\s*\)",
        r"\bR\s*=\s*(\d+(?:[.,]\d+)?)\s*cm\b",
    )
    found = []
    for pat in patterns:
        found.extend(_decimal(x) for x in re.findall(pat, problem or "", re.I))
    found = [v for v in found if v is not None and v > 0]
    if not found or any(v != found[0] for v in found):
        return None
    return found[0]


def sector_area_error(problem: str, student_step: str,
                      lesson: str | None) -> str | None:
    """Find a positive claim that the sector's area equals πR².

    Only detect when the learner explicitly names the sector as the
    desired area (or labels S_quat), not when calculating the whole
    circle as a legitimate intermediate step.
    """
    if not _proper_sector(problem, lesson):
        return None
    step = normalize(student_step)
    math = _math(student_step)
    if not step or not math:
        return None

    # Explicit rejection, revision, or a properly scaled intermediate step.
    if any(t in step for t in (
        "em da sua", "em nhan ra", "cong thuc nay sai",
        "em da nham", "luc dau em nham", "khong dung cong thuc",
        "khong phai dien tich", "khong the lay", "khong duoc lay",
        "chua phai ket qua", "moi la dien tich hinh tron",
        "sau do em nhan", "tiep theo em nhan", "tiep theo em lay",
    )):
        return None
    if (re.search(r"(?:/|:)\s*360\b", student_step) or
        re.search(r"(?:/|:)\s*360\b", math) or
        "chia cho 360" in step or "nhan voi ti so" in step or
        "nhan voi phan" in step or "lay 1/6" in step):
        return None

    sector_claim = (
        "dien tich hinh quat" in step or "dien tich quat" in step or
        "s_quat=" in math or "squat=" in math
    )
    if not sector_claim:
        return None

    # Do not mistake a description of calculating the WHOLE circle
    # as the final sector result. The learner must explicitly assign
    # that formula to the sector, not to the auxiliary whole disk.
    if ("dien tich hinh tron" in step and
        "dien tich hinh quat" not in step and
        "s_quat=" not in math):
        return None

    match = re.search(r"pi\*?(r|\d+(?:[.,]\d+)?)\^2(?!\d)", math)
    if not match:
        return None

    base = match.group(1)
    if base != "r":
        radius = _known_radius(problem)
        if radius is None or _decimal(base) != radius:
            return None

    # Only a claim of full-circle formula directly used as sector area.
    # "Em tính diện tích cả hình tròn trước..." does not by itself qualify.
    if ("dien tich ca hinh tron" in step or
        "dien tich toan hinh tron" in step or
        "dien tich hinh tron truoc" in step or
        "buoc dau em tinh dien tich hinh tron" in step):
        return None

    # A proven stated formula is enough when in context of sector area;
    # do not infer a learner mistake from vague mathematical discussion.
    return SECTOR_ERROR


def sector_correction_hint() -> str:
    """Exactly one targeted question, with no numerical final answer."""
    return (
        "Em đang lấy diện tích của cả hình tròn để làm diện tích hình quạt, "
        "nhưng góc ở tâm của hình quạt nhỏ hơn 360°. "
        "Em hãy so sánh góc ở tâm với 360°: hình quạt chiếm bao nhiêu "
        "phần diện tích của cả hình tròn?"
    )


def guided_sector_check(reply: str) -> bool:
    """Verify only the shape of the deterministic Socratic hint."""
    n = normalize(reply)
    if reply.count("?") != 1:
        return False
    if not all(x in n for x in (
        "dien tich", "ca hinh tron", "hinh quat",
        "goc o tam", "360", "bao nhieu phan",
    )):
        return False
    if re.search(r"\b(?:s|s_quat)\s*=\s*(?:\d|π|pi)", reply, re.I):
        return False
    if any(t in n for t in ("dap so la", "ket qua cuoi cung", "loi giai hoan chinh")):
        return False
    return True
