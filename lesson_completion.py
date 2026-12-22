"""Bộ xác nhận hoàn thành có kiểm chứng cho một số dạng bài Chương V.

Không dựa vào lời khen của Gemini hay câu 'em đã hoàn thành' của học sinh.
Các dạng chưa được kiểm chứng phải trả None, để lớp gọi xử lý thận trọng.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Optional


_NUM = r"(\d+(?:[.,]\d+)?)"
_TOL = 1e-6


def _norm(value: str) -> str:
    value = unicodedata.normalize("NFD", value.lower().replace("đ", "d"))
    value = "".join(c for c in value if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", value)


def _to_float(value: str) -> float:
    return float(value.replace(",", "."))


def _b13_single_point(problem: str, student_step: str) -> Optional[tuple[str, bool]]:
    """Xác minh bài điểm M so với (O; R), khi OM và R cho trực tiếp.

    Chỉ áp dụng nếu đề có một bán kính và một khoảng cách OM rõ ràng;
    không suy đoán từ bài có nhiều điểm hoặc hình vẽ.
    """
    p = _norm(problem)
    s = _norm(student_step)
    radii = re.findall(r"\(\s*o\s*;\s*" + _NUM + r"\s*cm\s*\)", p)
    distances = re.findall(r"\bom\s*=\s*" + _NUM + r"\s*cm\b", p)
    if len(radii) != 1 or len(distances) != 1:
        return None
    R, OM = _to_float(radii[0]), _to_float(distances[0])
    if R <= 0 or OM < 0 or not (R < 1e8 and OM < 1e8):
        return None

    # Chỉ kiểm chứng đầy đủ các trường hợp: M ở trong, trên hoặc ngoài.
    relation = "trong" if OM < R - _TOL else ("tren" if abs(OM - R) <= _TOL else "ngoai")
    values_R = [_to_float(v) for v in re.findall(r"(?<![a-z])r\s*=\s*" + _NUM, s)]
    values_OM = [_to_float(v) for v in re.findall(r"\bom\s*=\s*" + _NUM, s)]
    if any(abs(v-R) > _TOL for v in values_R) or any(abs(v-OM) > _TOL for v in values_OM):
        return "Em đang ghi số liệu khác với đề bài. Hãy kiểm tra lại R và OM trước khi kết thúc.", False
    if not values_R or not values_OM:
        return "Em hãy ghi đầy đủ bán kính R và khoảng cách OM trong bài giải.", False

    # Không chấp nhận các bất đẳng thức đúng số nhưng sai chiều, hay đảo OM/R.
    comparisons = re.findall(
        r"\bom\s*=\s*" + _NUM + r"\s*(?:cm)?\s*(<=|>=|[<>=])\s*r\s*=\s*"
        + _NUM, s
    )
    # Học sinh lớp 9 có thể viết lời giải bằng lời, chẳng hạn:
    # "OM = 3 cm nhỏ hơn bán kính R = 5 cm". Kiểm chứng đúng lời
    # so sánh ấy, không yêu cầu chuyển sang ký hiệu nếu đã rõ ràng.
    verbal = re.findall(
        r"\bom\s*=\s*" + _NUM
        + r"\s*(?:cm)?\s*(nho hon|lon hon|bang)\s+(?:ban kinh\s+)?r\s*=\s*"
        + _NUM, s
    )
    verbal_ops = {"nho hon": "<", "lon hon": ">", "bang": "="}
    comparisons.extend((a, verbal_ops[op], b) for a, op, b in verbal)
    expected_op = {"trong": "<", "tren": "=", "ngoai": ">"}[relation]
    if not comparisons:
        return "Em hãy viết phép so sánh OM với R để làm căn cứ kết luận.", False
    if any(abs(_to_float(a)-OM) > _TOL or abs(_to_float(b)-R) > _TOL or op != expected_op
           for a, op, b in comparisons):
        return "Dấu so sánh hoặc các số trong phép so sánh OM với R chưa đúng. Hãy tự sửa lại.", False

    # Tìm một kết luận khẳng định về M; câu phủ định 'M không thuộc' không bị tính sai.
    claims = re.findall(
        r"\b(?:diem\s+)?m\s+(?:(khong)\s+)?(?:(nam)\s+)?"
        r"(trong|tren|ngoai|thuoc)\s+(duong|hinh)\s+tron\b",
        s,
    )
    affirmative = [loc for neg, _, loc, shape in claims if not neg and shape == "duong"]
    if not affirmative:
        return "Em hãy viết câu kết luận về vị trí của điểm M so với đường tròn (O).", False
    correct_locs = {"trong": {"trong"}, "tren": {"tren", "thuoc"}, "ngoai": {"ngoai"}}[relation]
    if any(loc not in correct_locs for loc in affirmative) or not any(loc in correct_locs for loc in affirmative):
        return "Kết luận về vị trí điểm M đang mâu thuẫn với phép so sánh OM và R.", False
    # Ví dụ 'M không nằm trong' phủ nhận kết luận đúng.
    if any(neg and loc in correct_locs and shape == "duong"
           for neg, _, loc, shape in claims):
        return "Trong lời giải còn có một câu phủ định mâu thuẫn với kết luận đúng.", False
    # "Không phải M nằm trong" phủ định chính kết luận ở dòng sau;
    # không được xác nhận hoàn thành nếu phát biểu mâu thuẫn.
    if re.search(
        r"\bkhong\s+(?:phai|dung)\s+(?:diem\s+)?m\s+"
        r"(?:nam\s+)?(" + "|".join(correct_locs) + r")\s+duong\s+tron\b",
        s,
    ):
        return "Em hãy kiểm tra câu phủ định trong kết luận của mình.", False

    if not re.search(r"\b(vi|do|boi vi)\b", s) or not re.search(r"\b(nen|suy ra|vay)\b", s):
        return "Em hãy nối phép so sánh và kết luận bằng một câu giải thích rõ ràng.", False
    if any(x in s for x in ("chua chac", "chua biet", "khong chac ket luan")):
        return "Em hãy xác nhận rõ kết luận cuối cùng của mình sau khi đối chiếu với dữ kiện.", False

    return (
        "Em đã ghi đúng R và OM, so sánh chính xác khoảng cách với bán kính "
        "và kết luận đúng vị trí của M so với đường tròn (O). "
        "Bài giải đã hoàn thành. Mình kết thúc hướng dẫn tại đây.",
        True,
    )



def _b14_chord_distance(problem: str, student_step: str) -> Optional[tuple[str, bool]]:
    """Chỉ kiểm chứng dạng tính OH từ bán kính, dây AB, OH vuông góc AB.

    SGK Toán 9 KNTT Bài 14: không coi AH=HB là định lí được sách
    phát biểu trực tiếp. Học sinh phải đưa ra suy luận có căn cứ.
    Bộ kiểm chứng này không thay thế đánh giá mọi cách chứng minh hợp lệ.
    """
    p = _norm(problem).replace("−", "-").replace("²", "^2")
    s = (_norm(student_step).replace("−", "-").replace("–", "-")
         .replace("²", "^2").replace("×", "*"))

    perpendicular = bool(re.search(
        r"\boh\s*(?:⊥|vuong goc(?:\s+voi)?)\s*ab\b", p
    ))
    if not ("day ab" in p and perpendicular
            and re.search(r"\btinh\b.*\boh\b", p)):
        return None

    radii = (re.findall(r"\(\s*o\s*;\s*" + _NUM + r"\s*cm\s*\)", p)
             or re.findall(r"\bban kinh(?:\s+(?:la|bang))?\s*" + _NUM + r"\s*cm\b", p))
    chords = re.findall(r"\bab\s*=\s*" + _NUM + r"\s*cm\b", p)
    if len(radii) != 1 or len(chords) != 1:
        return None
    R, AB = _to_float(radii[0]), _to_float(chords[0])
    if not (0 < R < 1e8 and 0 < AB < 2*R - _TOL):
        return None
    AH = AB / 2
    OH_squared = R*R - AH*AH
    OH = OH_squared**0.5

    # Đối chiếu các số học sinh viết với đề và kết quả độc lập.
    for variable, expected in (("r", R), ("oa", R), ("ab", AB),
                               ("ah", AH), ("oh", OH)):
        expression = r"(?<![a-z])" + variable + r"\s*=\s*(-?\d+(?:[.,]\d+)?)"
        for value in re.findall(expression, s):
            if abs(_to_float(value) - expected) > _TOL:
                return (
                    f"Giá trị {variable.upper()} em ghi chưa khớp với đề hoặc "
                    "với phép tính. Em hãy kiểm tra và sửa bước này.", False
                )

    right_triangles = (
        ("tam giac oha" in s or "tam giac oah" in s)
        and ("tam giac ohb" in s or "tam giac obh" in s
             or "va ohb" in s or "va obh" in s)
        and "vuong" in s
    )
    equal_radii = bool(re.search(r"\boa\s*=\s*ob\b|\bob\s*=\s*oa\b", s))
    common_leg = bool(re.search(
        r"\boh\s+(?:la\s+)?(?:canh\s+)?chung\b|\bcanh\s+oh\s+chung\b", s
    ))
    midpoint = ("h la trung diem" in s or
                bool(re.search(r"\bah\s*=\s*hb\b|\bhb\s*=\s*ah\b", s)))

    if not (right_triangles and equal_radii and common_leg):
        return (
            "Em hãy chứng minh H là trung điểm của AB: hai tam giác vuông "
            "OHA và OHB có những cạnh nào bằng nhau?", False
        )
    if not midpoint:
        return (
            "Em đã có các dữ kiện để so sánh hai tam giác vuông. "
            "Em hãy kết luận AH và HB có quan hệ gì.", False
        )

    # Cần thấy AH = AB/2 và số đo AH đúng; không chỉ dựa vào câu kết luận.
    half_step = bool(re.search(
        r"\b(?:ah|hb)\s*=\s*(?:hb\s*=\s*)?ab\s*[:/]\s*2\b", s
    ) or re.search(
        r"\bah\s*=\s*hb\s*=\s*" + _NUM + r"\s*cm\b", s
    ))
    has_ah_value = bool(re.search(
        r"\bah\s*=\s*" + _NUM + r"\s*cm\b", s
    ) or re.search(
        r"\bah\s*=\s*ab\s*[:/]\s*2\s*=\s*" + _NUM, s
    ))
    # Support common chain: AH = AB : 2 = 16 : 2 = 8 cm
    half_chain = re.search(
        r"\bah\s*=\s*ab\s*[:/]\s*2\s*=\s*" + _NUM
        + r"\s*[:/]\s*2\s*=\s*" + _NUM, s
    )
    if half_chain:
        numerator, result = map(_to_float, half_chain.groups())
        if abs(numerator - AB) > _TOL or abs(result - AH) > _TOL:
            return "Phép chia đôi dây AB chưa đúng. Em hãy kiểm tra AH.", False
        has_ah_value = True
    if not (half_step and has_ah_value):
        return "Em hãy viết rõ AH = AB : 2 và tính giá trị AH.", False

    if not re.search(r"\b(?:tam giac oha|tam giac oah)\s+vuong\s+tai\s+h\b", s):
        return "Em hãy nêu tam giác OHA vuông tại H trước khi dùng Pythagore.", False
    if not re.search(r"\boh\s*\^2\s*=\s*oa\s*\^2\s*-\s*ah\s*\^2", s):
        return "Em hãy viết đúng hệ thức Pythagore OH² = OA² − AH².", False

    # Kiểm tra cả phép thế số, không chỉ đọc kết quả OH ở cuối.
    substitutions = re.findall(
        r"\boh\s*\^2\s*=\s*oa\s*\^2\s*-\s*ah\s*\^2"
        r"\s*=\s*" + _NUM + r"\s*(\^2)?\s*-\s*"
        + _NUM + r"\s*(\^2)?\s*=\s*" + _NUM, s
    )
    if not substitutions:
        return (
            "Em hãy viết phép thế số vào hệ thức Pythagore "
            "và kết quả tính OH².", False
        )
    for raw_a, sq_a, raw_b, sq_b, raw_c in substitutions:
        a, b, c = map(_to_float, (raw_a, raw_b, raw_c))
        a_value = a*a if sq_a else a
        b_value = b*b if sq_b else b
        if (abs(a_value - R*R) > _TOL or
                abs(b_value - AH*AH) > _TOL or
                abs(c - OH_squared) > _TOL or
                abs(a_value - b_value - c) > _TOL):
            return (
                "Phép thế số hoặc kết quả tính OH² chưa chính xác. "
                "Em hãy sửa trước khi kết thúc.", False
            )
    if not re.search(r"\boh\s*=\s*" + _NUM + r"\s*cm\b", s):
        return "Em hãy suy ra OH và viết đơn vị độ dài trong kết luận.", False
    if not re.search(r"\b(?:suy ra|vay|do do)\b", s):
        return "Em hãy viết rõ câu kết luận cuối cùng.", False

    return (
        "Em đã chứng minh được H là trung điểm dây AB từ hai tam giác vuông, "
        "tính đúng AH và áp dụng Pythagore chính xác. "
        "Bài giải đã hoàn thành. Mình kết thúc hướng dẫn tại đây.",
        True,
    )



def _b14_midpoint_dialogue(
    problem: str,
    student_step: str,
    messages: list[dict] | None = None,
) -> Optional[tuple[str, bool]]:
    """Xac minh dang de CHO SAN H la trung diem day AB, tu nhieu luot.

    Khong suy luan dung tu dap so cuoi. Chi hoan thanh neu HS da viet
    du can cu hinh hoc, he thuc Pythagore va phep tinh chinh xac.
    """
    p = _norm(problem)
    if not (
        re.search(r"\bh\s+la\s+trung\s+diem\s+(?:cua\s+)?(?:day\s+)?ab\b", p)
        and re.search(r"\btinh\b.{0,90}\boh\b", p)
    ):
        return None
    radii = (
        re.findall(r"\(\s*o\s*;\s*" + _NUM + r"\s*cm\s*\)", p)
        or re.findall(r"\bban kinh(?:\s+(?:la|bang))?\s*" + _NUM + r"\s*cm\b", p)
    )
    chords = re.findall(r"\bab\s*=\s*" + _NUM + r"\s*cm\b", p)
    if len(radii) != 1 or len(chords) != 1:
        return None
    R, AB = _to_float(radii[0]), _to_float(chords[0])
    if not (0 < R < 1e8 and 0 < AB < 2 * R - _TOL):
        return None
    AH = AB / 2
    OH2 = R * R - AH * AH
    OH = OH2 ** 0.5

    student_turns = [
        m["text"] for m in (messages or [])
        if isinstance(m, dict) and m.get("role") == "student"
        and isinstance(m.get("text"), str)
    ]
    if not student_turns or student_turns[-1].strip() != student_step.strip():
        student_turns.append(student_step)
    turns = [
        _norm(t).replace("²", "^2").replace("−", "-")
        .replace("–", "-").replace("—", "-")
        for t in student_turns
    ]
    has_perpendicular_reason = any(
        re.search(r"\bh\s+la\s+trung\s+diem\b", t)
        and re.search(r"\boh\s+vuong\s+goc(?:\s+voi)?\s+ab\b", t)
        for t in turns
    )
    has_right_triangle = any(
        re.search(r"\btam\s+giac\s+o(?:ha|ah)\s+vuong\s+tai\s+h\b", t)
        for t in turns
    )
    half_values = [
        _to_float(x)
        for t in turns
        for x in re.findall(
            r"\bah\s*=\s*(?:ab\s*[:/]\s*2\s*=\s*)?" + _NUM, t
        )
    ]
    correct_half = bool(half_values) and abs(half_values[-1] - AH) <= _TOL
    has_pythagoras = any(
        re.search(
            r"\boh\s*\^2\s*=\s*(?:oa|\d+(?:[.,]\d+)?)\s*\^2"
            r"\s*-\s*(?:ah|\d+(?:[.,]\d+)?)\s*\^2", t
        )
        for t in turns
    )

    # Chi gia tri phep tinh MOI NHAT moi quyet dinh dung/sai.
    calc_values = []
    for t in turns:
        calc_values.extend(
            ("square", m.groups())
            for m in re.finditer(
                r"(?<![a-z0-9])" + _NUM + r"\s*\^2\s*-\s*"
                + _NUM + r"\s*\^2\s*=\s*(?:" + _NUM
                + r"\s*-\s*" + _NUM + r"\s*=\s*)?" + _NUM,
                t,
            )
        )
        calc_values.extend(
            ("numeric", m.groups())
            for m in re.finditer(
                r"(?<![a-z0-9])" + _NUM + r"\s*-\s*"
                + _NUM + r"\s*=\s*" + _NUM + r"\b", t
            )
        )
    correct_calculation = False
    if calc_values:
        kind, nums = calc_values[-1]
        vals = [_to_float(x) if x is not None else None for x in nums]
        if kind == "numeric":
            a, b, result = vals
            correct_calculation = (
                abs(a - R*R) <= _TOL and abs(b - AH*AH) <= _TOL
                and abs(result - OH2) <= _TOL and abs(a-b-result) <= _TOL
            )
        else:
            r, ah, r2, ah2, result = vals
            correct_calculation = (
                abs(r-R) <= _TOL and abs(ah-AH) <= _TOL
                and abs(result-OH2) <= _TOL
                and (r2 is None or abs(r2-R*R) <= _TOL)
                and (ah2 is None or abs(ah2-AH*AH) <= _TOL)
            )
    oh_values = [
        _to_float(x)
        for t in turns for x in re.findall(
            r"\boh\s*=\s*(?:√\s*\d+(?:[.,]\d+)?\s*=\s*)?"
            + _NUM + r"\s*cm\b", t
        )
    ]
    correct_oh = bool(oh_values) and abs(oh_values[-1] - OH) <= _TOL

    if not all((has_perpendicular_reason, has_right_triangle,
                correct_half, has_pythagoras, correct_calculation, correct_oh)):
        return None
    return (
        "Chính xác! Em đã sử dụng đúng giả thiết H là trung điểm dây AB, "
        "giải thích được vì sao OH vuông góc AB và tam giác OHA vuông tại H. "
        "Em cũng tính đúng AH và áp dụng Pythagore để tìm OH. "
        f"Vậy OH = {OH:g} cm. Em đã hoàn thành bài toán.",
        True,
    )




def b14_midpoint_guidance(
    problem: str,
    student_step: str,
    messages: list[dict] | None = None,
) -> Optional[tuple[str, str, bool]]:
    """Step-aware scaffold for B14 tasks that GIVE H as the midpoint.

    Returns (student-facing prompt, diagnostic, arithmetic_error).
    This is not a grader. It never invents verified work or reveals the
    expected answer. It only verifies literal numeric steps against the
    unambiguous problem data.
    """
    p = _norm(problem)
    if not (
        re.search(r"\bh\s+la\s+trung\s+diem\s+(?:cua\s+)?(?:day\s+)?ab\b", p)
        and re.search(r"\btinh\b.{0,90}\boh\b", p)
    ):
        return None

    radii = (
        re.findall(r"\(\s*o\s*;\s*" + _NUM + r"\s*cm\s*\)", p)
        or re.findall(r"\bban kinh(?:\s+(?:la|bang))?\s*" + _NUM + r"\s*cm\b", p)
    )
    chords = re.findall(r"\bab\s*=\s*" + _NUM + r"\s*cm\b", p)
    if len(radii) != 1 or len(chords) != 1:
        return None
    R, AB = _to_float(radii[0]), _to_float(chords[0])
    if not (0 < R < 1e8 and 0 < AB < 2*R - _TOL):
        return None
    AH, OH2 = AB/2, R*R - (AB/2)**2
    s = (_norm(student_step).replace("²", "^2").replace("−", "-")
         .replace("–", "-").replace("—", "-"))

    # The most recent explicit AH value matters, even if the student
    # previously gave a different answer.
    ah_values = re.findall(
        r"\bah\s*=\s*(?:ab\s*[:/]\s*2\s*=\s*)?" + _NUM, s
    )
    if ah_values and abs(_to_float(ah_values[-1]) - AH) > _TOL:
        return (
            "Em đã xác định AH từ dây AB. Theo giả thiết H là trung điểm, "
            "em thử tính lại AH = AB : 2 nhé?",
            "B14: kiểm tra độ dài nửa dây", True,
        )

    # Check the student's own arithmetic, not a guessed solution.
    squared = list(re.finditer(
        r"(?<![a-z0-9])(?P<radius>\d+(?:[.,]\d+)?)\s*\^2\s*-\s*"
        r"(?P<half>\d+(?:[.,]\d+)?)\s*\^2\s*=\s*"
        r"(?:(?P<radius2>\d+(?:[.,]\d+)?)\s*-\s*"
        r"(?P<half2>\d+(?:[.,]\d+)?)\s*=\s*)?"
        r"(?P<result>\d+(?:[.,]\d+)?)", s,
    ))
    numeric = list(re.finditer(
        r"(?<![a-z0-9])(?P<radius2>\d+(?:[.,]\d+)?)\s*-\s*"
        r"(?P<half2>\d+(?:[.,]\d+)?)\s*=\s*"
        r"(?P<result>\d+(?:[.,]\d+)?)(?![0-9])", s,
    ))
    has_correct_arithmetic = False
    if squared:
        m = squared[-1]
        r0, a0, out = (_to_float(m.group(k)) for k in ("radius", "half", "result"))
        operands_ok = abs(r0-R) <= _TOL and abs(a0-AH) <= _TOL
        expanded_ok = all(
            m.group(k) is None or abs(_to_float(m.group(k))-expected) <= _TOL
            for k, expected in (("radius2", R*R), ("half2", AH*AH))
        )
        if not operands_ok or not expanded_ok:
            return (
                "Em đã lập phép tính với bình phương độ dài. "
                "Em hãy đối chiếu lại hai số đã thế vào hệ thức Pythagore nhé?",
                "B14: kiểm tra dữ kiện thế số", True,
            )
        if abs(out-OH2) > _TOL:
            return (
                "Em đã dùng phép tính bình phương để tìm OH. "
                f"Em hãy tính lại {R:g}² − {AH:g}² xem kết quả bằng bao nhiêu?",
                "B14: phép trừ bình phương chưa đúng", True,
            )
        has_correct_arithmetic = True
    if numeric:
        m = numeric[-1]
        a, b, out = (_to_float(m.group(k)) for k in ("radius2", "half2", "result"))
        # Only treat it as the relevant subtraction if its operands are
        # exactly the expected squared lengths, not an unrelated equation.
        if abs(a-R*R) <= _TOL and abs(b-AH*AH) <= _TOL:
            if abs(out-OH2) > _TOL:
                return (
                    "Em đã viết phép trừ hai bình phương. "
                    "Em hãy kiểm tra lại kết quả của phép trừ trước khi tìm OH nhé?",
                    "B14: phép trừ bình phương chưa đúng", True,
                )
            has_correct_arithmetic = True

    prior = [
        m.get("text", "") for m in (messages or [])
        if isinstance(m, dict) and m.get("role") == "student"
        and isinstance(m.get("text"), str)
    ]
    if not prior or prior[-1].strip() != student_step.strip():
        prior.append(student_step)
    history = _norm(" ".join(prior))
    reason_given = bool(
        re.search(r"\bh\s+la\s+trung\s+diem\b", history)
        and re.search(r"\boh\s+vuong\s+goc(?:\s+voi)?\s+ab\b", history)
    )
    right_triangle_given = bool(
        re.search(r"\btam\s+giac\s+o(?:ha|ah)\s+vuong\s+tai\s+h\b", history)
    )

    if has_correct_arithmetic and not reason_given:
        return (
            "Em đã sửa đúng phép tính. Vì OA = OB và H là trung điểm của AB, "
            "em hãy giải thích vì sao OH vuông góc với AB?",
            "B14: còn thiếu căn cứ hình học", False,
        )
    if reason_given and not right_triangle_given:
        return (
            "Em đã giải thích vì sao OH vuông góc AB. "
            "Từ đó tam giác OHA có đặc điểm gì để em áp dụng Pythagore?",
            "B14: xác định tam giác vuông", False,
        )
    if reason_given and right_triangle_given:
        return (
            "Em đã nêu được căn cứ hình học. Em hãy viết phép thế số "
            "vào hệ thức Pythagore và kiểm tra kết quả tính OH nhé?",
            "B14: hoàn thiện phép tính Pythagore", False,
        )
    if ah_values or has_correct_arithmetic:
        return (
            "Em đã có bước tính nửa dây. H là trung điểm AB và OA = OB; "
            "em hãy nêu lý do để suy ra OH vuông góc AB?",
            "B14: giải thích đường vuông góc với dây", False,
        )
    return (
        "Đề đã cho H là trung điểm của dây AB. "
        "Em thử tính AH từ AB trước, rồi nói xem em muốn xét tam giác nào?",
        "B14: bắt đầu từ giả thiết trung điểm", False,
    )



def p1_dialogue(
    problem: str, student_step: str, messages: list[dict] | None = None,
    *, end_requested: bool = False,
) -> Optional[tuple[str, bool]]:
    """A bounded evidence-driven dialogue for the B13 symmetry family.

    Reconstruct checked facts from student turns, including short answers
    to a single previous question. Assistant text only disambiguates the
    referent of an answer; it never supplies mathematical evidence.
    Return a single missing-step prompt, or a verified terminal response,
    so a recognized P1 never returns to the generic Gemini question loop.
    """
    from b13_symmetry import parse_b13_symmetry
    parsed = parse_b13_symmetry(problem)
    if parsed is None:
        return None
    a, b, o, z, R = parsed

    import itertools
    A, B, O, Z = (x.upper() for x in (a, b, o, z))
    pairs = {token: pt for pt in (a, b, z) for token in (o+pt, pt+o)}
    pair = "(?:" + "|".join(pairs) + ")"
    num = r"\d+(?:[.,]\d+)?"
    token = r"(?:" + pair + r"|r|" + num + r"\s*(?:cm)?)"
    chain = re.compile(token + r"(?:\s*=\s*" + token + r")+")
    list_equal = re.compile(
        r"(" + pair + r"(?:\s*(?:,|va)\s*" + pair + r")+)"
        r"\s+(?:deu\s+)?bang\s*(" + num + r")\s*(?:cm)?"
        r"(?:\s*(?:va\s+)?bang\s+(?:ban kinh\s+)?r)?"
    )
    names = "(?:" + "|".join(
        r"\s*,\s*".join(order[:2]) + r"\s*(?:,|va)\s*" + order[2]
        for order in itertools.permutations((a, b, z))
    ) + ")"
    subject = r"(?:(?:ba|3)\s+diem(?:\s+nay|\s+tren)?|(?:ba diem |3 diem )?" + names + r"|chung)"
    membership = re.compile(
        r"(?:(?P<subject>" + subject + r")\s+)?"
        r"(?:co\s+)?(?:deu\s+|cung\s+)*(?:nam tren|thuoc)\s+"
        r"(?:cung\s+|mot\s+|1\s+)*duong tron"
        r"(?:\s+tam\s+(?P<center>[a-z]))?"
        r"(?:\s+(?:dung\s+)?bang\s*(?P<amount>" + num + r")\s*cm)?"
        r"(?:(?:\s*,\s*|\s+)ban kinh(?:\s+(?:la|bang))?\s*(?:r\s*)?=?\s*"
        r"(?P<explicit_radius>" + num + r")\s*(?:cm)?)?"
    )
    radius = re.compile(r"ban kinh(?:\s+(?:la|bang))?\s*(?:r\s*)?=?\s*("
                        + num + r")\s*(?:cm)?")
    # Full natural-language radius answers (e.g. "Bán kính của đường
    # tròn tâm I bằng 5cm") describe R, not membership. Check the stated
    # center and unit as well as the value; preserve previous membership.
    named_radius = re.compile(
        r"ban kinh\s+(?:cua\s+)?duong tron"
        r"(?:\s+tam\s+(?P<center>[a-z])|\s+do)?"
        r"(?:\s+(?P<negative>khong))?"
        r"(?:\s+(?:la|bang))?\s*(?:r\s*)?=?\s*"
        r"(?P<value>-?" + num + r")\s*"
        r"(?P<unit>[a-z]+(?:\s*(?:[²³]|\^[23]|[23]))?)?"
    )
    equidistant = re.compile(subject + r"\s+(?:deu\s+)?cach deu\s+(?:diem\s+)?" + o)
    relevant_distance = re.compile(r"\b" + pair + r"\s*(?:[=≠<>]|bang\b)")
    # The two given lengths are established by the *problem*, not by Gemini.
    # However, a student's explicit contradiction of either must be repaired.
    values = {a: True, b: True, z: None}
    member_ok = radius_ok = None
    latest_evidence = False
    z_prompt = f"Vì {Z} đối xứng {A} qua {O}, em suy ra {O}{Z} bằng bao nhiêu?"
    member_prompt = f"Từ ba khoảng cách đã xác định, {A}, {B}, {Z} có cùng thuộc đường tròn tâm {O} không?"
    radius_prompt = f"Bán kính của đường tròn tâm {O} bằng bao nhiêu?"

    turns = [x for x in (messages or []) if isinstance(x, dict)
             and x.get("role") in ("student", "user", "assistant")
             and isinstance(x.get("text"), str)]
    if (not turns or turns[-1]["role"] == "assistant"
            or turns[-1]["text"].strip() != student_step.strip()):
        turns.append({"role": "student", "text": student_step})
    previous_question = ""
    for turn in turns:
        s = _norm(turn["text"]).strip()
        if turn["role"] == "assistant":
            previous_question = s
            continue
        context = previous_question
        previous_question = ""
        latest_evidence = False
        # The explicit yes/no question has one unambiguous referent.
        if context.endswith(_norm(member_prompt)):
            if re.fullmatch(r"(?:co|dung|vang)(?:\s+a)?[.!]?", s):
                member_ok = True
                latest_evidence = True
                continue
            if re.fullmatch(r"khong(?:\s+a)?[.!]?", s):
                member_ok = False
                latest_evidence = True
                continue
        # A mixed turn can confidently restate BOTH given radii while
        # explicitly asking about the reflected point. Keep those two facts;
        # the unresolved derived distance is the next step, not the givens.
        given_pairs = "(?:" + "|".join((o+a, a+o, o+b, b+o)) + ")"
        reflected = "(?:" + o+z + "|" + z+o + ")"
        mixed = re.fullmatch(
            rf"(?:(?:em )?(?:da )?(?:biet|co) )?({given_pairs})\s*=\s*"
            rf"({given_pairs})\s*=\s*({num})\s*(?:cm)?\s*"
            rf"(?:,\s*)?(?:nhung )?(?:em )?(?:chua biet|khong biet)"
            rf"(?: cach)?(?: tinh| tim)?\s+{reflected}[.?!]?", s)
        if mixed and {pairs[mixed[1]], pairs[mixed[2]]} == {a, b}:
            correct = abs(_to_float(mixed[3])-R) <= _TOL
            values[a] = values[b] = correct
            values[z] = None
            continue
        # Do not treat quoted examples, questions or guesses as assertions.
        # A retraction invalidates only its relevant facts; broad uncertainty
        # requires rechecking the derived evidence, not repeating the givens.
        if ("?" in s or re.search(r"\b(khong|chua chac|co le|hinh nhu|sai|doan)\b", s)):
            # A question or negation solely about a named radius must not
            # revoke the already checked three-point membership conclusion.
            if named_radius.fullmatch(s.rstrip(" .?!")):
                radius_ok = None
                continue
            if relevant_distance.search(s):
                for match in re.finditer(r"\b" + pair + r"\b", s):
                    values[pairs[match[0]]] = None
            if "duong tron" in s:
                member_ok = None
            if "ban kinh" in s or re.search(r"\br\s*=", s):
                radius_ok = None
            if ("?" not in s and not relevant_distance.search(s)
                    and "duong tron" not in s and "ban kinh" not in s
                    and not re.search(r"\br\s*=", s)):
                values[z] = member_ok = radius_ok = None
            continue
        clauses = re.split(r"\s*(?:;|(?<!\d)\.|\.(?!\d)|\bnen\b|\bsuy ra\b|\bvay\b)\s*", s)
        for clause in clauses:
            clause = re.sub(r"^(?:vi|do|boi vi|em thay|em ket luan)\s+", "", clause.strip()).rstrip(" ,!")
            if not clause:
                continue
            # Common symbolic and natural notation (including 3 lengths and R).
            if match := list_equal.fullmatch(clause):
                ok = abs(_to_float(match[2])-R) <= _TOL
                for term in re.split(r"\s*(?:,|va)\s*", match[1]):
                    values[pairs[term]] = ok
                if re.search(r"\bbang\s+(?:ban kinh\s+)?r$", clause):
                    radius_ok = ok
                latest_evidence = True
                continue
            expr = re.sub(r"\s+bang\s+", "=", clause)
            expr = re.sub(r"\s+va\s*(?:ban kinh\s+)?r$", "=r", expr)
            if chain.fullmatch(expr):
                terms = [x.strip() for x in expr.split("=")]
                pts = [pairs[t] for t in terms if t in pairs]
                nums = [_to_float(t.removesuffix("cm").strip()) for t in terms
                        if re.fullmatch(num + r"\s*(?:cm)?", t)]
                established = bool(nums or a in pts or b in pts)
                if established and (pts or "r" in terms):
                    ok = all(abs(v-R) <= _TOL for v in nums)
                    for pt in pts:
                        values[pt] = ok
                    if "r" in terms:
                        radius_ok = ok
                    latest_evidence = True
                    continue
            if match := membership.fullmatch(clause):
                # A short reply ("thuộc 1 đường tròn") is unambiguous in
                # response to the three-point question. The assistant's
                # wording supplies only the referent, not proof of membership.
                member_context = ("?" in context and bool(
                    re.search(r"\b(?:ba|3)\s+diem\b", context)
                    or re.search(names, context)
                ) and ("duong tron" in context or "ket luan" in context
                       or "suy ra" in context or "vi tri" in context))
                if (match["subject"] or member_context or member_ok is True
                        or all(v is True for v in values.values())):
                    member_ok = ((match["center"] is None or match["center"] == o)
                                 and (not match["amount"] or
                                      abs(_to_float(match["amount"])-R) <= _TOL))
                    if match["explicit_radius"]:
                        radius_ok = ((match["center"] is None or match["center"] == o)
                                     and abs(_to_float(match["explicit_radius"])-R) <= _TOL)
                    latest_evidence = True
                    continue
            if match := named_radius.fullmatch(clause):
                radius_ok = ((match["center"] is None or match["center"] == o)
                             and not match["negative"]
                             and match["unit"] in (None, "cm")
                             and abs(_to_float(match["value"])-R) <= _TOL)
                latest_evidence = True
                continue
            if match := radius.fullmatch(clause):
                radius_ok = abs(_to_float(match[1])-R) <= _TOL
                latest_evidence = True
                continue
            # Interpret bare numbers only with a single-target question.
            # Also recognize previously saved Gemini questions, not just the
            # exact new deterministic prompt. Never use its claimed answer.
            if re.fullmatch(r"(?:deu\s+bang\s+|bang\s+|la\s+)?" + num + r"\s*(?:cm)?", clause):
                number_text = re.sub(r"^(?:deu\s+bang\s+|bang\s+|la\s+)", "", clause)
                ok = abs(_to_float(number_text.removesuffix("cm").strip())-R) <= _TOL
                q = re.split(r"(?<=[.!?])\s+", context)[-1]
                asks_amount = bool(re.search(r"\b(?:bao nhieu|bang may|la may)\b", q))
                asks_z = bool(re.search(r"\b(?:" + o+z + "|" + z+o + r")\b", q)
                              or re.search(r"\bkhoang cach\s+(?:tu\s+)?(?:diem\s+)?" + o
                                           + r"\s+den\s+(?:diem\s+)?" + z + r"\b", q))
                asks_other = bool(re.search(r"\b(?:" + o+a + "|" + a+o + "|"
                                           + o+b + "|" + b+o + r")\b", q))
                asks_radius = "ban kinh" in q
                if (context.endswith(_norm(z_prompt)) or
                        ("?" in q and asks_amount and asks_z and not asks_other and not asks_radius)):
                    values[z] = ok
                    latest_evidence = True
                    continue
                if (context.endswith(_norm(radius_prompt)) or
                        ("?" in q and asks_amount and asks_radius and not asks_z and not asks_other
                         and "khoang cach" not in q)):
                    radius_ok = ok
                    latest_evidence = True
                    continue
            if equidistant.fullmatch(clause):
                continue
            # Uninterpretable claims about a checked fact require clarification
            # of that fact only, and never erase unrelated verified steps.
            if relevant_distance.search(clause):
                for match in re.finditer(r"\b" + pair + r"\b", clause):
                    values[pairs[match[0]]] = None
            if "duong tron" in clause:
                member_ok = None
            if "ban kinh" in clause or re.search(r"\br\s*=", clause):
                radius_ok = None

    if ((latest_evidence or end_requested) and all(v is True for v in values.values())
            and member_ok is True and radius_ok is True):
        return (
            f"Chính xác! Em đã xác định {O}{A} = {O}{B} = {O}{Z} = {R:g} cm, "
            f"suy ra {A}, {B}, {Z} cùng thuộc đường tròn tâm {O}, bán kính {R:g} cm. "
            "Em đã trả lời đủ yêu cầu của đề. Bài giải đã hoàn thành.", True,
        )
    # Single missing-step policy. Neither an unrecognized phrase nor a
    # model compliment bypasses the proof gate, and known facts aren't asked again.
    for pt in (a, b):
        if values[pt] is not True:
            return f"Em kiểm tra lại dữ kiện đề cho về độ dài {o.upper()}{pt.upper()} nhé?", False
    if values[z] is not True:
        return z_prompt, False
    if member_ok is not True:
        return f"Em đã xác định đúng {O}{Z}. " + member_prompt, False
    if radius_ok is not True:
        return "Kết luận ba điểm cùng thuộc đường tròn là đúng. " + radius_prompt, False
    # All facts were recorded but the current utterance was not an assertion.
    return ("Các ý toán học em đã nêu đều phù hợp. "
            "Em hãy xác nhận lại kết luận của mình nếu muốn kết thúc.", False)


def verify_p1_completion(
    problem: str, student_step: str, messages: list[dict] | None = None,
) -> Optional[tuple[str, bool]]:
    """Compatibility wrapper: only return a checked terminal result."""
    result = p1_dialogue(problem, student_step, messages)
    return result if result and result[1] else None


def verify_lesson_completion(
    lesson_id: str | None,
    problem: str,
    student_step: str,
    messages: list[dict] | None = None,
) -> Optional[tuple[str, bool]]:
    """Trả (phản hồi, đã kiểm chứng) hoặc None nếu chưa hỗ trợ dạng toán."""
    if lesson_id == "b13":
        return _b13_single_point(problem, student_step)
    if lesson_id == "b14":
        return (_b14_midpoint_dialogue(problem, student_step, messages)
                or _b14_chord_distance(problem, student_step))
    return None
