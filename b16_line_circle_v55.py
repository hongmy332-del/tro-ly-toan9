"""B16: narrow, rule-based line–circle position misconception checker.

Covers only classroom tasks with separately verified numeric radius and
perpendicular centre-to-line distance, stated in centimetres. It is not
a general-purpose geometry solver, verifier of student understanding, or
evidence that a learner has mastered the material.

Based on Bài 16, Chương V, Toán 9 Kết nối tri thức:
d<R: 2 common points; d=R: 1 point; d>R: no common point.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from circle_curriculum import normalize

LESS = "distance_less_wrong_position"
EQUAL = "distance_equal_wrong_position"
GREATER = "distance_greater_wrong_position"
ERROR_CODES = frozenset({LESS, EQUAL, GREATER})


def _number(value: str) -> Decimal | None:
    try:
        result = Decimal(value.replace(",", "."))
        return result if result.is_finite() else None
    except (InvalidOperation, ValueError):
        return None


def _unique_positive(patterns: tuple[str, ...], text: str,
                     allow_zero: bool = False) -> Decimal | None:
    values = []
    for pat in patterns:
        for match in re.findall(pat, text or "", re.I):
            val = _number(match)
            if val is not None:
                values.append(val)
    if not values:
        return None
    if any(v != values[0] or v < 0 or (v == 0 and not allow_zero)
           for v in values):
        return None
    return values[0]


_NUM = r"(\d+(?:[.,]\d+)?)"
_RADIUS_PATTERNS = (
    rf"\(\s*O\s*;\s*(?:R\s*=\s*)?{_NUM}\s*cm\s*\)",
    rf"bán\s*kính\s*(?:bằng\s*|là\s*|có\s*độ\s*dài\s*|=\s*)?{_NUM}\s*cm\b",
    rf"\bR\s*=\s*{_NUM}\s*cm\b",
)
_DISTANCE_PATTERNS = (
    rf"khoảng\s*cách\s*từ\s*(?:tâm\s*)?O\s*đến\s*đường\s*thẳng\s*\w+\s*(?:bằng|là|=)\s*{_NUM}\s*cm\b",
    rf"đường\s*thẳng\s*\w+\s*cách\s*tâm\s*(?:O\s*|của\s*đường\s*tròn\s*)?(?:một\s*khoảng\s*|đúng\s*|bằng\s*|là\s*)?{_NUM}\s*cm\b",
    rf"đường\s*thẳng\s*\w+\s*cách\s*(?:tâm\s*)?O\s*một\s*khoảng\s*{_NUM}\s*cm\b",
    rf"\b(?:d|h)\s*=\s*{_NUM}\s*cm\b",
)


def _distance_relation(problem: str, lesson: str | None) -> str | None:
    """Trust explicit givens; never infer centre-to-line distance from
    an arbitrary segment, drawing, or generic use of the letter d.
    """
    if lesson != "b16":
        return None
    p = normalize(problem)
    if not ("duong thang" in p and "duong tron" in p):
        return None
    r = _unique_positive(_RADIUS_PATTERNS, problem)
    d = _unique_positive(_DISTANCE_PATTERNS, problem, allow_zero=True)
    if r is None or d is None:
        return None
    return "less" if d < r else "equal" if d == r else "greater"


def _student_claim(step: str) -> str | None:
    """Classify a single endorsed positional claim; skip mixed/quoted claims."""
    n = normalize(step)
    if not n:
        return None
    # Statements of uncertainty, rejection, reported error, or correction
    # are not treated as the student's own wrong mathematical conclusion.
    if any(phrase in n for phrase in (
        "khong dong y", "khong phai", "chua biet", "phan van",
        "em da sua", "em nhan ra", "em da nham", "luc dau",
        "ban dau", "khong dung", "la sai", "ket luan nay sai",
        "ban noi", "ban em noi", "neu", "gia su", "co the la",
    )):
        return None

    alternatives = set()
    negative_phrases = (
        "khong co diem chung", "0 diem chung", "khong giao nhau",
        "khong giao diem", "khong cat nhau", "khong cat duong tron",
        "nam ngoai duong tron",
    )
    if any(t in n for t in negative_phrases):
        alternatives.add("disjoint")
    # 'khong cat nhau' necessarily contains 'cat nhau'. Exclude explicit
    # negated claims from the positive detector before applying it.
    positive = n
    for phrase in negative_phrases:
        positive = positive.replace(phrase, " ")
    if any(t in positive for t in (
        "tiep tuyen", "tiep xuc", "cham duong tron",
        "chi co 1 diem chung", "co 1 diem chung",
        "duy nhat 1 diem chung", "mot diem chung",
        "1 diem chung",
    )):
        alternatives.add("tangent")
    if any(t in positive for t in (
        "cat nhau", "cat duong tron", "cat tai 2 diem",
        "cat o 2 diem", "cat tuyen", "co 2 diem chung",
        "hai diem chung", "2 diem chung",
    )):
        alternatives.add("secant")
    # Mixed alternatives indicate a question/discussion, not a conclusion.
    return next(iter(alternatives)) if len(alternatives) == 1 else None


def line_circle_error(problem: str, student_step: str,
                      lesson: str | None) -> str | None:
    relation = _distance_relation(problem, lesson)
    claim = _student_claim(student_step)
    if relation is None or claim is None:
        return None
    expected = {
        "less": "secant",
        "equal": "tangent",
        "greater": "disjoint",
    }[relation]
    if claim == expected:
        return None
    return {"less": LESS, "equal": EQUAL, "greater": GREATER}[relation]


def line_circle_hint(error: str) -> str:
    """A bounded question that does not supply the final number of points."""
    if error == LESS:
        return (
            "Em đang kết luận về vị trí của đường thẳng, nhưng cần kiểm tra "
            "lại dấu so sánh. Em hãy xét khoảng cách vuông góc từ tâm O "
            "đến đường thẳng và bán kính R: nếu khoảng cách nhỏ hơn bán kính "
            "thì đường thẳng có bao nhiêu điểm chung với đường tròn?"
        )
    if error == EQUAL:
        return (
            "Em hãy kiểm tra lại vị trí của đường thẳng bằng khoảng cách "
            "vuông góc từ tâm O đến đường thẳng và bán kính R: "
            "nếu hai độ dài bằng nhau thì đường thẳng có bao nhiêu "
            "điểm chung với đường tròn?"
        )
    if error == GREATER:
        return (
            "Em đang kết luận về giao điểm, nhưng hãy so sánh khoảng cách "
            "vuông góc từ tâm O đến đường thẳng với bán kính R: "
            "nếu khoảng cách lớn hơn bán kính thì đường thẳng "
            "còn có điểm chung với đường tròn không?"
        )
    raise ValueError("Unknown B16 line-circle misconception")


def guided_line_circle_check(reply: str, error: str) -> bool:
    """Checks deterministic prompt shape, not arbitrary AI quality."""
    n = normalize(reply)
    if error not in ERROR_CODES or reply.count("?") != 1:
        return False
    if not all(t in n for t in (
        "khoang cach", "tam o", "duong thang", "ban kinh", "diem chung",
    )):
        return False
    if error == LESS and "nho hon" not in n:
        return False
    if error == EQUAL and "bang nhau" not in n:
        return False
    if error == GREATER and "lon hon" not in n:
        return False
    if any(t in n for t in (
        "dap an la", "ket qua cuoi cung", "co hai diem chung",
        "co mot diem chung", "khong co diem chung",
    )):
        return False
    return True
