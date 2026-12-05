"""V5.7: visual support for Chapter V. Never invent measurements from a problem.

Only a narrow, checked two-circle format gets a to-scale drawing. Other
problems receive an explicitly labelled conceptual sketch, not an alleged
reconstruction of the student's exercise.
"""
from __future__ import annotations

from dataclasses import dataclass
from html import escape
import math
import re


@dataclass(frozen=True)
class Drawing:
    html: str
    caption: str
    steps: tuple[str, ...]
    exact: bool


_NUM = r"(\d+(?:[.,]\d+)?)"


def _number(match):
    return float(match.group(1).replace(",", ".")) if match else None


def _fmt(value: float) -> str:
    return f"{value:g}"


def _two_circle_values(problem: str):
    """Read only explicit geometry measurements; return None if incomplete."""
    source = (problem or "").split("\n[", 1)[0]
    source = source.replace("′", "'").replace("’", "'").replace("‘", "'")
    R = _number(re.search(r"(?<![A-Za-z])R\s*=\s*" + _NUM, source))
    r = _number(re.search(r"(?<![A-Za-z])r\s*=\s*" + _NUM, source))
    if R is None or r is None:
        named = re.findall(r"\(\s*O\s*'?\s*;\s*" + _NUM + r"\s*cm\s*\)", source, re.I)
        if len(named) == 2:
            R, r = (float(x.replace(",", ".")) for x in named)
    if R is None or r is None:
        pair = re.search(
            r"bán kính(?:\s+lần lượt)?\s*(?:là|:)?\s*" + _NUM +
            r"\s*cm\s*(?:và|,|;)\s*" + _NUM + r"\s*cm",
            source, flags=re.I,
        )
        if pair:
            R, r = (_number(pair), float(pair.group(2).replace(",", ".")))
    d = _number(re.search(r"(?<![A-Za-z])d\s*=\s*" + _NUM, source))
    if d is None:
        d = _number(re.search(r"OO'\s*=\s*" + _NUM, source, flags=re.I))
    if d is None:
        d = _number(re.search(
            r"khoảng cách hai tâm\s*(?:là|bằng|:)\s*" + _NUM, source, flags=re.I,
        ))
    if d is None and re.search(r"(?:cùng tâm|đồng tâm)", source, re.I):
        d = 0.0
    if any(v is None or not math.isfinite(v) for v in (R, r, d)):
        return None
    if not (0 < R <= 10000 and 0 < r <= 10000 and 0 <= d <= 10000):
        return None
    return R, r, d


def _frame(svg: str) -> str:
    return (
        '<!doctype html><html lang="vi"><meta charset="utf-8"><style>'
        'body{margin:0;font-family:Arial,sans-serif;background:#fff}'
        'svg{display:block;width:100%;height:226px;border:1px solid #e2eaf3;'
        'border-radius:12px;background:#f9fcff;box-sizing:border-box}'
        'text{font:14px Arial,sans-serif;fill:#183654}'
        '</style><body><svg xmlns="http://www.w3.org/2000/svg" '
        'viewBox="0 0 440 230" role="img" '
        'aria-label="Hình học hỗ trợ học sinh quan sát dữ kiện">'
        + svg + '</svg></body></html>'
    )


def _two_circle_drawing(R: float, r: float, d: float) -> Drawing:
    left, right = min(-R, d-r), max(R, d+r)
    extent = max(1e-9, right-left)
    sc = min(365/extent, 185/(2*max(R, r)))
    cx = 220 - (left+right)*sc/2
    dx = cx + d*sc
    y = 115
    circle = (
        f'<circle cx="{cx:.2f}" cy="{y}" r="{R*sc:.2f}" '
        'fill="#d8e8fc" fill-opacity=".35" stroke="#2268be" stroke-width="2.5"/>'
        f'<circle cx="{dx:.2f}" cy="{y}" r="{r*sc:.2f}" '
        'fill="#d4f6ef" fill-opacity=".25" stroke="#149e91" stroke-width="2.5"/>'
    )
    if d:
        circle += (f'<line x1="{cx:.2f}" y1="{y}" x2="{dx:.2f}" y2="{y}" '
                   'stroke="#d48422" stroke-width="2" stroke-dasharray="5,4"/>')
        circle += (f'<circle cx="{cx:.2f}" cy="{y}" r="3" fill="#18578f"/>'
                   f'<circle cx="{dx:.2f}" cy="{y}" r="3" fill="#087c76"/>'
                   f'<text x="{cx:.2f}" y="{y-9}" text-anchor="middle">O</text>'
                   f'<text x="{dx:.2f}" y="{y+20}" text-anchor="middle">O′</text>')
    else:
        circle += (f'<circle cx="{cx:.2f}" cy="{y}" r="3" fill="#18578f"/>'
                   f'<text x="{cx:.2f}" y="{y-9}" text-anchor="middle">O = O′</text>')
    circle += (f'<text x="14" y="22" fill="#2268be">R = {_fmt(R)} cm</text>'
               f'<text x="14" y="43" fill="#149e91">r = {_fmt(r)} cm</text>'
               f'<text x="14" y="64" fill="#bd741e">OO′ = {_fmt(d)} cm</text>')
    return Drawing(
        html=_frame(circle),
        caption="Hình dựng theo đúng tỉ lệ của ba dữ kiện đã nhận diện (R, r, OO′). "
                "Các yếu tố khác của bài toán chưa được tự động dựng; hãy đối chiếu với đề.",
        steps=(
            f"Vẽ hai điểm O và O′ sao cho OO′ = {_fmt(d)} cm."
            if d else "Xác định hai đường tròn có cùng tâm O = O′.",
            f"Dùng compa vẽ đường tròn tâm O, bán kính {_fmt(R)} cm.",
            f"Vẽ đường tròn tâm O′, bán kính {_fmt(r)} cm; kiểm tra lại độ dài và nhãn trên hình.",
        ),
        exact=True,
    )


_CONCEPT = {
    "b13": (
        '<circle cx="220" cy="115" r="81" stroke="#2268be" fill="none" stroke-width="3"/>'
        '<circle cx="220" cy="115" r="4" fill="#2268be"/><text x="229" y="105">O</text>'
        '<circle cx="260" cy="97" r="4" fill="#d48422"/><text x="269" y="91">M</text>',
        ("Xác định tâm và bán kính của đường tròn.", "Đánh dấu điểm được nhắc đến trong đề.",
         "Nối điểm đó với tâm nếu cần và đối chiếu độ dài được cho."),
    ),
    "b14": (
        '<circle cx="220" cy="115" r="81" stroke="#2268be" fill="none" stroke-width="3"/>'
        '<line x1="160" y1="61" x2="280" y2="61" stroke="#149e91" stroke-width="3"/>'
        '<circle cx="220" cy="115" r="4" fill="#2268be"/><text x="229" y="125">O</text>'
        '<text x="148" y="54">A</text><text x="285" y="54">B</text>',
        ("Vẽ đường tròn và xác định tâm O.", "Xác định hai đầu mút của dây hoặc cung theo đề.",
         "Chỉ bổ sung góc, trung điểm, đường vuông góc khi đề cho hoặc em tự chứng minh."),
    ),
    "b15": (
        '<circle cx="220" cy="115" r="81" stroke="#2268be" fill="none" stroke-width="3"/>'
        '<path d="M220 115 L301 115 A81 81 0 0 0 220 34 Z" fill="#daeffa" stroke="#149e91" stroke-width="2"/>'
        '<text x="207" y="130">O</text><text x="309" y="117">A</text><text x="225" y="28">B</text>',
        ("Xác định tâm, bán kính và các đầu mút của cung.", "Vẽ hai bán kính xác định góc ở tâm.",
         "Chỉ tô hoặc xác định phần hình đề thực sự yêu cầu."),
    ),
    "b16": (
        '<circle cx="220" cy="111" r="81" stroke="#2268be" fill="none" stroke-width="3"/>'
        '<line x1="55" y1="192" x2="390" y2="192" stroke="#149e91" stroke-width="3"/>'
        '<line x1="220" y1="111" x2="220" y2="192" stroke="#d48422" stroke-width="2"/>'
        '<text x="226" y="107">O</text><text x="228" y="205">H</text><text x="395" y="197">a</text>',
        ("Vẽ đường tròn và đường thẳng theo đề.", "Nếu cần, hạ đường vuông góc từ tâm xuống đường thẳng.",
         "Đối chiếu vị trí đường thẳng với dữ kiện; sơ đồ mẫu không quyết định số giao điểm."),
    ),
    "b17": (
        '<circle cx="159" cy="113" r="81" stroke="#2268be" fill="none" stroke-width="3"/>'
        '<circle cx="271" cy="113" r="54" stroke="#149e91" fill="none" stroke-width="3"/>'
        '<line x1="159" y1="113" x2="271" y2="113" stroke="#d48422" stroke-dasharray="5 4" stroke-width="2"/>'
        '<text x="148" y="101">O</text><text x="277" y="101">O′</text>',
        ("Xác định hai tâm O và O′.", "Phác hai đường tròn và đánh dấu bán kính từng đường.",
         "Dùng dữ kiện khoảng cách hai tâm để dựng lại hình chính xác; không suy từ sơ đồ mẫu."),
    ),
}


def drawing_for_problem(problem: str, lesson_id: str | None) -> Drawing:
    """Return truthful visual support; unknown data is never fabricated."""
    if lesson_id == "b17":
        values = _two_circle_values(problem)
        if values:
            return _two_circle_drawing(*values)
    art, steps = _CONCEPT.get(lesson_id or "", _CONCEPT["b17"])
    return Drawing(
        html=_frame(art),
        caption="Sơ đồ kiến thức tham khảo, KHÔNG phải hình dựng đúng dữ kiện đề. "
                "Hãy tự kiểm tra tâm, bán kính, nhãn điểm và các quan hệ đã cho.",
        steps=steps,
        exact=False,
    )
