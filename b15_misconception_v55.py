"""B15 restricted annulus formula misconception checker.

Recognize specific wrong uses of pi*(R-r)^2 for the area of an annulus.
Not a general symbolic algebra evaluator, correctness judge, or grader.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
import re

from circle_curriculum import normalize


def _annulus_task(problem: str, lesson: str | None) -> bool:
    if lesson != "b15":
        return False
    n = normalize(problem)
    return ("vanh khuyen" in n or "dong tam" in n) and (
        "dien tich" in n or "vanh khuyen" in n
    )


def _standard_math(text: str) -> str:
    return (text or "").replace("−", "-").replace("–", "-").replace("—", "-").replace(
        "²", "^2"
    ).replace("×", "*").replace("·", "*").replace("⋅", "*").lower()


def annulus_formula_misconception(problem: str, student_step: str,
                                  lesson: str | None) -> bool:
    """Only classify a student-endorsed difference-of-radii-squared formula.

    Also handles the exact numeric classroom form: 10 - 6 = 4 followed
    by S = pi*4^2. Does NOT flag the valid pi*(R^2-r^2) formula.
    """
    if not _annulus_task(problem, lesson):
        return False
    step = normalize(student_step)
    math = re.sub(r"\s+", "", _standard_math(student_step)).replace("π", "pi")
    if not math:
        return False
    # A student describing a rejected formula is not asserting it.
    if any(t in step for t in (
        "cong thuc nay sai", "cong thuc do sai", "khong phai la",
        "khong dung cong thuc", "em da sua lai", "em nhan ra sai",
    )):
        return False

    # Symbolic: pi*(R-r)^2 (not pi*(R^2-r^2)).
    if re.search(r"pi\*?\([a-z]-[a-z]\)\^2", math):
        return bool(
            re.search(r"\b(?:s|dien tich|vanh khuyen)\b", step)
            and (math.startswith("s=") or "s=pi" in math
                 or "dien tich" in step or "vanh khuyen" in step)
        )

    # Numerical: the student computes the difference of the radii, then
    # uses that SAME numerical difference as the squared radius in S.
    explicit = re.search(r"\bs=pi\*?(\d+(?:[.,]\d+)?)\^2", math)
    if not explicit:
        return False
    try:
        chosen = Decimal(explicit.group(1).replace(",", "."))
    except InvalidOperation:
        return False
    # Strong evidence: '10-6=4', with both 10 and 6 in the given problem.
    numbers = re.findall(
        r"(\d+(?:[.,]\d+)?)\s*cm\b", _standard_math(problem)
    )
    given_numbers = {Decimal(s.replace(",", ".")) for s in numbers}
    for a, b, c in re.findall(
        r"(\d+(?:[.,]\d+)?)\s*-\s*(\d+(?:[.,]\d+)?)\s*=\s*(\d+(?:[.,]\d+)?)",
        _standard_math(student_step),
    ):
        da, db, dc = (Decimal(v.replace(",", ".")) for v in (a, b, c))
        if (da in given_numbers and db in given_numbers
                and da > db >= 0 and da-db == dc == chosen):
            return True
    # A conservative alternative explicitly identifying the base as R-r.
    return ("hieu hai ban kinh" in step and
            any(t in step for t in ("lay hieu", "hieu la", "hieu bang", "tinh hieu")))


def correction_hint() -> str:
    """One question: direct attention to subtraction of areas, not radii."""
    return (
        "Em đã dùng hiệu hai bán kính làm bán kính của một hình tròn rồi "
        "tính diện tích, nhưng hình vành khuyên không phải hình tròn đó. "
        "Em hãy nghĩ đến hình tròn lớn và hình tròn nhỏ đồng tâm: "
        "phần vành khuyên bằng hiệu của hai diện tích nào?"
    )


def guided_annulus_check(reply: str) -> bool:
    """Only validate the bounded deterministic hint, never arbitrary proofs."""
    n = normalize(reply)
    if reply.count("?") != 1:
        return False
    if not all(s in n for s in (
        "hieu hai ban kinh", "hinh tron lon", "hinh tron nho",
        "vanh khuyen", "hieu cua hai dien tich",
    )):
        return False
    if re.search(r"\b(?:s|dien tich)\s*=\s*\d", reply, re.I):
        return False
    if any(s in n for s in ("dap so la", "ket qua cuoi cung")):
        return False
    return True
