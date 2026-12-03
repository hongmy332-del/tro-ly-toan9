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
