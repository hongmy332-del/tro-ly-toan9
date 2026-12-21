"""Narrow evidence-based dialogue gate for the approved DOT01 DE2.

The DE2 givens *already state* QX and QY are tangents. Do not send a
learner back to proving their tangency once the learner is working on
their lengths. Only learner turns count as proof of completion.
"""
from __future__ import annotations

import re
from circle_curriculum import normalize


def _is_approved_de2(problem: str) -> bool:
    n = normalize(problem)
    return (
        "tu q o ngoai" in n
        and "hai tiep tuyen qx qy" in n
        and "tiep diem x y" in n
        and "i 6 cm" in n
        and "iq 10 cm" in n
        and "tinh qx qy" in n
    )


def _value_claim(step: str, segment: str) -> float | None:
    """Read only a bare numerical equality for the named segment."""
    p = r"(?<![A-Za-z])" + segment + r"\s*(?:=|bằng|bang)\s*(\d+(?:[.,]\d+)?)\b"
    m = re.search(p, step, flags=re.IGNORECASE)
    return float(m.group(1).replace(",", ".")) if m else None


def _has_equality_reason(text: str) -> bool:
    n = normalize(text)
    has_relation = bool(re.search(r"\bQX\s*=\s*QY\b|\bQY\s*=\s*QX\b", text, re.I))
    has_relation = has_relation or "qx bang qy" in n or "qy bang qx" in n
    reason = any(x in n for x in (
        "hai tiep tuyen", "tinh chat hai tiep tuyen",
        "hai tiep tuyen xuat phat", "hai tiep tuyen cat nhau",
    ))
    return has_relation and reason


def _has_pythagoras_reason(text: str) -> bool:
    n = normalize(text)
    has_math = any(x in n for x in (
        "pythagore", "pitago", "pi ta go",
        "qx 2 iq 2 ix 2", "qx 2 10 2 6 2",
        "100 36 64",
    ))
    return has_math and ("qx" in n or "tam giac iqx" in n)


def assess_approved_de2(problem: str, student_step: str,
                        messages: list[dict] | None = None
                        ) -> tuple[str, bool] | None:
    """Return (single next response, completed) or None for other tasks.

    - Do not infer mastery from a bare "QY=8".
    - Do not reinterpret the GIVEN tangency as a proof obligation.
    - Verify numerical results and two separate mathematical reasons before
      marking completion. Previous assistant text is not student evidence.
    """
    if not _is_approved_de2(problem):
        return None
    current = student_step or ""
    turns = [
        m.get("text", "") for m in (messages or [])
        if isinstance(m, dict) and m.get("role") in ("student", "user")
        and isinstance(m.get("text"), str)
    ] + [current]
    # Reject a current conflicting numerical claim even if a historical
    # message contains a correct answer.
    for segment in ("QX", "QY"):
        value = _value_claim(current, segment)
        if value is not None and abs(value - 8.0) > 1e-9:
            return (
                f"Em hãy kiểm tra lại độ dài {segment}. Từ IQ = 10 cm, "
                "IX = 6 cm và góc IXQ vuông, em áp dụng Pythagore như thế nào?",
                False,
            )

    qx = any(_value_claim(t, "QX") == 8 for t in turns)
    qy = any(_value_claim(t, "QY") == 8 for t in turns)
    chain = any(
        re.search(r"\bQX\s*=\s*QY\s*=\s*8\b|\bQY\s*=\s*QX\s*=\s*8\b", t, re.I)
        for t in turns
    )
    if chain:
        qx = qy = True
    calc = any(_has_pythagoras_reason(t) for t in turns)
    equality = any(_has_equality_reason(t) for t in turns)
    n = normalize(current)
    is_relevant = (
        any(x in n for x in ("qx", "qy", "pythagore", "pitago", "vuong goc", "tiep tuyen"))
        or calc or equality
    )
    if not is_relevant:
        return None

    if qx and qy and calc and equality:
        return (
            "Em đã tính đúng QX = 8 cm bằng Pythagore trong tam giác IQX "
            "vuông tại X và giải thích QY = QX = 8 cm bằng tính chất hai "
            "tiếp tuyến xuất phát từ Q. Bài giải đã hoàn thành; "
            "mình kết thúc hướng dẫn tại đây.",
            True,
        )

    if not calc:
        if "vuong goc" in n:
            return (
                "Đúng về quan hệ hình học: IX vuông góc QX tại X, "
                "IY vuông góc QY tại Y vì đề đã cho hai tiếp tuyến. "
                "Không cần chứng minh lại chúng là tiếp tuyến. "
                "Trong tam giác IQX vuông tại X, em tính QX bằng Pythagore như thế nào?",
                False,
            )
        return (
            "Em đang đi đúng hướng. Đề đã cho QX và QY là hai tiếp tuyến, "
            "nên không cần chứng minh lại. Em hãy viết phép tính QX "
            "từ IQ = 10 cm và IX = 6 cm theo định lý Pythagore?",
            False,
        )
    if not qx:
        return (
            "Em đã nêu cách dùng Pythagore. Em hãy ghi rõ kết quả độ dài "
            "QX bằng bao nhiêu xăng-ti-mét?",
            False,
        )
    if not equality:
        return (
            "Phần tính QX đã có căn cứ. Vì đề cho QX và QY là hai "
            "tiếp tuyến xuất phát từ cùng điểm Q, em áp dụng tính chất "
            "nào để giải thích QX = QY?",
            False,
        )
    if not qy:
        return (
            "Em đã có QX và tính chất QX = QY. Em hãy ghi kết quả "
            "cuối cùng cho QY kèm đơn vị?",
            False,
        )
    return None
