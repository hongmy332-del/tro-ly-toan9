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


def verify_lesson_completion(
    lesson_id: str | None,
    problem: str,
    student_step: str,
) -> Optional[tuple[str, bool]]:
    """Trả (phản hồi, đã kiểm chứng) hoặc None nếu chưa hỗ trợ dạng toán."""
    if lesson_id == "b13":
        return _b13_single_point(problem, student_step)
    return None
