"""Narrow evidence-based dialogue gate for the approved DOT01 DE2.

The DE2 givens *already state* QX and QY are tangents. Do not send a
learner back to proving their tangency once the learner is working on
their lengths. Only learner turns count as proof of completion.
"""
from __future__ import annotations

import re
from circle_curriculum import normalize


def _math_text(text: str) -> str:
    """Fold spelling, while preserving mathematical operators and dimensions."""
    import unicodedata
    text = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(text.replace("²", "^2").replace("−", "-").split())


def _is_approved_de2(problem: str) -> bool:
    # Recognize only the approved one-task statement, not a longer assignment.
    return bool(re.fullmatch(
        r"tu q o ngoai i 6 cm hai tiep tuyen qx qy co tiep diem x y "
        r"biet iq 10 cm tinh qx qy(?: va giai thich vi sao chung bang nhau)?",
        normalize(problem),
    ))


_NUM = r"\d+(?:[.,]\d+)?"
_CANON = {"qx":"qx", "xq":"qx", "qy":"qy", "yq":"qy",
          "iq":"iq", "qi":"iq", "ix":"ix", "xi":"ix", "iy":"iy", "yi":"iy"}
_EXPECTED = {"qx":8, "qy":8, "iq":10, "ix":6, "iy":6}
_SEG = "(?:" + "|".join(_CANON) + ")"
_TARGET = r"(?:qx|xq|qy|yq)"
_CLAIM = re.compile(
    rf"\b({_SEG}(?:\s*(?:=|bang)\s*{_SEG})*)\s*(?:=|bang)\s*(-?{_NUM})(?!\d|[.,]\d)")
_CONNECTIVES = frozenset(("nen", "va", "suy", "vi", "do", "vay", "tu", "theo",
                          "thi", "la", "con", "em", "ta", "sau", "dap", "ket",
                          "hay", "chung", "cung", "roi", "voi", "duoc", "nhu",
                          "de", "trong", "o", "khi", "nhung"))
_RESTART = re.compile(r"\b(?:quay lai (?:tu )?dau|giai lai tu dau|lam lai tu dau|"
                      r"bat dau lai|tim lai huong giai|quay lai (?:buoc )?tim huong giai|doi bai|lam bai khac)\b")
_UNCERTAIN = re.compile(r"\b(?:khong chac|chua chac|co le|hinh nhu|doan|"
                        r"chua biet|khong biet|chua dung|sai|khong phai)\b")


def _number(text: str):
    from fractions import Fraction
    return Fraction(text.replace(",", "."))


def _unit_ok(tail: str, *, squared: bool = False) -> bool:
    """A stated unit must match; omitted units keep the existing convention."""
    m = re.match(r"\s*([a-z]+(?:\s*\^\s*[+-]?\d+|\d+|[³⁴⁵⁶⁷⁸⁹¹])?)", tail)
    if m:
        token = m[1].replace(" ", "")
        if tail.startswith(" ") and token in _CONNECTIVES:
            return True
        if token not in (("cm^2", "cm2") if squared else ("cm",)):
            return False
        return not re.match(r"\s*[\d^*/+\-=%°]", tail[m.end():])
    return not re.match(r"\s*[\d^*/+\-=%°]", tail)


def _length_claims(text: str) -> tuple[set[str], str, set[str]]:
    """Check each stated length and each link in chained equalities."""
    verified, invalid = set(), set()
    for m in _CLAIM.finditer(text):
        names = [_CANON[s] for s in re.findall(_SEG, m[1])]
        for name in names:
            if _number(m[2]) != _EXPECTED[name] or not _unit_ok(text[m.end():]):
                invalid.add(name)
            else:
                verified.add(name)
    if invalid:
        name = sorted(invalid)[0]
        return set(), f"Em hãy kiểm tra lại độ dài {name.upper()} và đơn vị theo đề nhé.", invalid
    return verified, "", set()


def _geometry_error(text: str) -> str:
    for match in re.finditer(r"\btam giac ([a-z]{3}) (?:la tam giac )?vuong (?:tai|o) ([a-z])\b", text):
        for contact in "xy":
            if set(match[1]) == {"i", "q", contact} and match[2] != contact:
                return f"Em hãy kiểm tra lại góc vuông tại tiếp điểm {contact.upper()} nhé."
    for match in re.finditer(r"(?:\bgoc |∠\s*)([a-z]{3})\s*(?:=|bang)\s*90(?:\s*°|\s*do)?(?!\d|[.,]\d)", text):
        for contact in "xy":
            if set(match[1]) == {"i", "q", contact} and match[1][1] != contact:
                return f"Em hãy kiểm tra lại góc vuông tại tiếp điểm {contact.upper()} nhé."
    for match in re.finditer(rf"\b({_SEG})\s*(?:vuong goc(?: voi)?|⊥)\s*({_SEG})\b", text):
        a, b = _CANON[match[1]], _CANON[match[2]]
        if {a, b} in ({"ix","qy"}, {"iy","qx"}):
            return "Em hãy kiểm tra bán kính đi qua đúng tiếp điểm của tiếp tuyến nhé."
    return ""


_TERM = rf"(?:[a-z]{{2}}|{_NUM})(?:\s*\^\s*2)?"
_EXPR = re.compile(rf"\s*=\s*({_TERM}(?:\s*[+-]\s*{_TERM})?)(?!\d|[.,]\d)")


def _calculation(text: str) -> tuple[set[str], str]:
    """Check explicit Pythagore equations, not the mere name of the theorem."""
    proof = set()
    for start in re.finditer(rf"\b({_TARGET})\s*\^\s*2\s*(?==)", text):
        target = _CANON[start[1]]
        contact = target[1]
        pos = start.end()
        found = False
        while m := _EXPR.match(text, pos):
            found = True
            expr = re.sub(r"\s+", "", m[1]).replace(",", ".")
            terms = expr.split("-")
            if len(terms) == 2:
                lhs, rhs = terms
                # Equivalent symbolic formulas or the actual numerical subtraction.
                symbolic = (lhs in ("iq^2", "qi^2") and
                            rhs in (f"i{contact}^2", f"{contact}i^2"))
                def numeric_term(t):
                    if not re.fullmatch(rf"{_NUM}(?:\^2)?", t):
                        return None
                    return _number(t[:-2])**2 if t.endswith("^2") else _number(t)
                correct = symbolic or (numeric_term(lhs), numeric_term(rhs)) == (100, 36)
                if not correct:
                    return set(), "Em hãy kiểm tra lại hệ thức Pythagore với cạnh huyền IQ nhé."
                proof.add(target)
            elif re.fullmatch(_NUM, expr) and _number(expr) == 64:
                pass  # the result alone is not evidence of the subtraction.
            else:
                return set(), "Em hãy kiểm tra lại phép tính bình phương cạnh theo Pythagore nhé."
            pos = m.end()
        if not found or not _unit_ok(text[pos:], squared=True):
            return set(), "Em hãy kiểm tra lại phép tính bình phương cạnh và đơn vị nhé."
    return proof, ""


def _has_equality_reason(text: str) -> bool:
    n = _math_text(text)
    has_relation = bool(re.search(r"\b(?:qx|xq)\s*(?:=|bang)\s*(?:qy|yq)\b|"
                                  r"\b(?:qy|yq)\s*(?:=|bang)\s*(?:qx|xq)\b", n))
    return (has_relation and bool(re.search(r"\b(?:hai|2) tiep tuyen\b", n))
            and bool(re.search(r"\b(?:tu (?:cung (?:mot )?diem |diem )?q\b|"
                               r"tu cung mot diem\b|chung goc q\b|cat nhau tai q\b)", n)))


def _student_texts(messages):
    return [m.get("text") or m.get("content") or "" for m in messages or []
            if isinstance(m, dict) and m.get("role") in ("student", "user")
            and isinstance(m.get("text") or m.get("content") or "", str)]


def _short_assertion(text: str) -> bool:
    return bool(re.fullmatch(
        rf"(?:(?:em tinh duoc|em tim duoc|vay|suy ra|do do|vi vay)[:,]? )?"
        rf"{_TARGET}(?:\s*=\s*{_TARGET})?\s*(?:=|bang)\s*-?{_NUM}\s*(?:mm|cm|dm|m)?[.!]?",
        _math_text(text)))


def _tentative_numeric(text: str) -> bool:
    s = _math_text(text)
    return s.endswith("?") and _short_assertion(s[:-1].rstrip())


def _given_restatement(text: str) -> bool:
    given = r"(?:iq|qi|ix|xi|iy|yi)"
    return bool(re.fullmatch(
        rf"(?:(?:theo de(?: bai)?|de cho|ta co|em biet|suy ra|do do|vi vay|vay)[:,]? )?"
        rf"{given}(?:\s*=\s*{given})?\s*(?:=|bang)\s*-?{_NUM}\s*(?:mm|cm|dm|m)?[.!?]?",
        _math_text(text)))


def refine_de2_pedagogy(step, messages, previous_state):
    """Keep DE2-only phase refinements out of the shared, locked classifier."""
    from pedagogical_controller import analyze_pedagogical_state
    filtered = [m for m in messages or [] if not (
        isinstance(m, dict) and m.get("role") in ("student", "user")
        and (_tentative_numeric(m.get("text") or m.get("content") or "")
             or _given_restatement(m.get("text") or m.get("content") or "")))]
    phase_step = "" if _tentative_numeric(step) or _given_restatement(step) else step
    state = analyze_pedagogical_state(phase_step, filtered, previous_state=previous_state)
    turns = _student_texts(filtered) + [phase_step]
    recent = []
    for text in turns:
        if _RESTART.search(_math_text(text)):
            recent.clear()
        else:
            recent.append(text)
    if not _RESTART.search(_math_text(step)) and any(_short_assertion(t) for t in recent):
        state["student_claims_conclusion"] = True
        if state["stage"] == "exploring":
            state.update(stage="concluded", stage_label="T2 – Kiểm chứng kết luận",
                         reason="Đã xuất hiện kết luận cần kiểm chứng")
    return state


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
    turns = _student_texts(messages)
    if not turns or turns[-1].strip() != current.strip():
        turns.append(current)
    declared = set()
    calculations = set()
    equality = False
    issue = ""
    for turn in turns:
        n_turn = _math_text(turn)
        issue = ""
        if _RESTART.search(n_turn):
            declared.clear()
            calculations.clear()
            equality = False
            continue
        if "?" in n_turn or _UNCERTAIN.search(n_turn):
            issue = "Em hãy viết riêng bước em muốn kiểm tra dưới dạng một khẳng định nhé."
            continue
        values, length_error, invalid = _length_claims(n_turn)
        checked_calculations, calc_error = _calculation(n_turn)
        geometry_error = _geometry_error(n_turn)
        issue = geometry_error or length_error or calc_error
        if issue:
            # Do not count a conflicting turn. Invalidate the affected
            # evidence, not independent evidence from earlier correct turns.
            if geometry_error or invalid.intersection({"iq", "ix", "iy"}):
                declared.difference_update({"qx", "qy"})
                calculations.clear()
            if calc_error:
                calculations.clear()
            declared.difference_update(invalid)
            continue
        declared.update(values)
        calculations.update(checked_calculations)
        equality = equality or _has_equality_reason(turn)

    qx, qy = "qx" in declared, "qy" in declared
    calc = bool(calculations)
    n = normalize(current)
    is_relevant = (
        any(x in n for x in ("qx", "qy", "pythagore", "pitago", "vuong goc", "tiep tuyen"))
        or bool(_CLAIM.search(_math_text(current))) or calc or equality
        or bool(_RESTART.search(_math_text(current)))
    )
    if issue and is_relevant:
        return issue, False
    if not is_relevant:
        return None

    if qx and qy and calc and equality:
        if "qx" not in calculations and "qy" in calculations:
            return (
                "Em đã tính đúng QY = 8 cm bằng Pythagore trong tam giác IQY "
                "vuông tại Y và giải thích QX = QY = 8 cm bằng tính chất hai "
                "tiếp tuyến xuất phát từ Q. Bài giải đã hoàn thành; "
                "mình kết thúc hướng dẫn tại đây.", True,
            )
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
    # The learner may calculate QY first. A verified Y calculation must
    # not be described as a verified calculation of QX or sent back to X.
    if "qy" in calculations and "qx" not in calculations:
        if not qy:
            return "Em đã nêu cách dùng Pythagore. Em hãy ghi rõ kết quả độ dài QY kèm đơn vị?", False
        if not equality:
            return "Phần tính QY đã có căn cứ. Vì đề cho hai tiếp tuyến xuất phát từ Q, em áp dụng tính chất nào để giải thích QX = QY?", False
        if not qx:
            return "Em đã có QY và tính chất QX = QY. Em hãy ghi kết quả cuối cùng cho QX kèm đơn vị?", False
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
