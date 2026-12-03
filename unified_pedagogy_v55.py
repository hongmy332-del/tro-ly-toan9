"""V5.5: one conservative tutoring policy for Chapter V, Toán 9 KNTT.

Task recognition and hints are *not* proof checking. Only certified mathematical
verifiers can mark a session complete. This policy never sends teacher answers.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
import re
from typing import Mapping, Sequence

from circle_curriculum import normalize

# Each task has its own subject-specific questions while sharing the SAME
# evidence -> next-question -> non-repetition decision pipeline.
TASKS = {
    "b13": [
        ("point_position", ("vi tri", "thuoc duong tron", "nam trong", "nam ngoai", "om"),
         ("Em hãy chỉ ra bán kính R và khoảng cách OM được cho trong đề.",
          "Em hãy so sánh OM và R; dấu so sánh đó giúp em dự đoán vị trí M thế nào?",
          "Em thử kiểm tra lại dấu so sánh OM với R trước khi kết luận vị trí điểm M.")),
        ("symmetry", ("doi xung", "truc doi xung", "tam doi xung"),
         ("Em hãy xác định tâm và đối tượng đang xét tính đối xứng.",
          "Em cần dùng tính chất đối xứng nào của đường tròn để giải thích?",
          "Em hãy kiểm tra điều kiện đối xứng trước khi viết kết luận.")),
    ],
    "b14": [
        ("chord_distance", ("day ab", "trung diem", "oh", "khoang cach tu tam"),
         ("Em hãy chỉ rõ bán kính, độ dài dây và dữ kiện trung điểm hoặc vuông góc.",
          "Em muốn xét tam giác vuông nào? Em hãy giải thích điều kiện để tam giác đó vuông.",
          "Em hãy kiểm tra căn cứ vuông góc, độ dài nửa dây và phép tính Pythagore.")),
        ("arc_chord", ("cung", "day", "goc o tam"),
         ("Em hãy phân biệt cung tròn với đoạn thẳng là dây cung.",
          "Cung đang xét tương ứng với góc ở tâm nào trên hình?",
          "Em hãy kiểm tra đề đang hỏi cung lớn, cung nhỏ hay dây trước khi kết luận.")),
    ],
    "b15": [
        ("annulus", ("vanh khuyen", "dong tam"),
         ("Em hãy xác định bán kính ngoài và bán kính trong.",
          "Em hãy thử viết hiệu diện tích hai hình tròn.",
          "Em kiểm tra biểu thức hiệu diện tích và đơn vị diện tích nhé.")),
        ("sector", ("hinh quat", "dien tich quat", "quat tron"),
         ("Em hãy tìm bán kính và số đo góc ở tâm của hình quạt.",
          "Hình quạt chiếm phần nào trong toàn bộ hình tròn?",
          "Em kiểm tra công thức, phép tính và đơn vị diện tích nhé.")),
        ("arc_length", ("do dai cung", "tinh do dai cung"),
         ("Em hãy chỉ ra bán kính và số đo góc ở tâm chắn cung.",
          "Cung đó chiếm phần nào của chu vi toàn đường tròn?",
          "Em kiểm tra công thức và đơn vị độ dài cung nhé.")),
    ],
    "b16": [
        ("tangent_proof", ("chung minh tiep tuyen", "la tiep tuyen", "tiep diem"),
         ("Em hãy chỉ ra điểm tiếp xúc dự kiến và bán kính đi qua điểm ấy.",
          "Để chứng minh tiếp tuyến, em cần kiểm tra điểm thuộc đường tròn và điều kiện vuông góc nào?",
          "Em kiểm tra cả hai điều kiện trước khi kết luận tiếp tuyến nhé.")),
        ("line_circle", ("duong thang", "tiep tuyen", "cat tuyen", "khoang cach tu tam"),
         ("Em hãy xác định khoảng cách h từ tâm đến đường thẳng và bán kính R.",
          "Em hãy so sánh h với R rồi dự đoán số điểm chung.",
          "Em kiểm tra dấu so sánh và số điểm chung trước khi kết luận.")),
    ],
    "b17": [
        ("two_circles", ("hai duong tron", "hai tam", "oo", "tiep xuc trong", "tiep xuc ngoai"),
         ("Em hãy xác định R, r và khoảng cách d giữa hai tâm.",
          "Em thử so sánh d với cả tổng và hiệu hai bán kính.",
          "Em hãy kiểm tra đủ hai mốc |R−r|, R+r trước khi kết luận số điểm chung.")),
    ],
}


def detect_task(problem: str, lesson: str | None) -> tuple[str, tuple[str, str, str]] | None:
    """Only classify within an already recognized lesson; return None if weak."""
    n = normalize(problem)
    candidates = TASKS.get(lesson or "", [])
    scores = []
    for name, keywords, questions in candidates:
        score = sum(len(normalize(w).split()) + 2 for w in keywords if normalize(w) in n)
        if name == "chord_distance" and "oh" in n and "ab" in n:
            score += 10
        if name == "tangent_proof" and "chung minh" in n:
            score += 5
        scores.append(score)
    if not scores or max(scores) <= 0:
        return None
    i = max(range(len(scores)), key=lambda k: scores[k])
    return candidates[i][0], candidates[i][2]


def arithmetic_error(text: str) -> str | None:
    """Catch explicit incorrect *numeric* equality without solving the task.

    Intentionally excludes symbolic claims and inferred computations.
    """
    raw = (text or "").replace("−", "-").replace("–", "-").replace("—", "-")
    raw = raw.replace("²", "^2").replace("³", "^3").replace("×", "*").replace("÷", "/")
    pat = (
        r"(?<![\w])(?P<a>\d+(?:[.,]\d+)?)(?P<pa>\^[23])?"
        r"\s*(?P<op>[+\-*/])\s*"
        r"(?P<b>\d+(?:[.,]\d+)?)(?P<pb>\^[23])?"
        r"\s*=\s*(?P<c>\d+(?:[.,]\d+)?)(?![\w]|\s*[-+*/]\s*\d)"
    )
    for m in re.finditer(pat, raw):
        try:
            a, b, c = (Decimal(m.group(x).replace(",", ".")) for x in ("a", "b", "c"))
            if m.group("pa"):
                a **= int(m.group("pa")[-1])
            if m.group("pb"):
                b **= int(m.group("pb")[-1])
            op = m.group("op")
            if op == "/" and b == 0:
                continue
            expected = {"+":lambda:a+b, "-":lambda:a-b, "*":lambda:a*b, "/":lambda:a/b}[op]()
            if not expected.is_finite() or abs(expected) > Decimal("1e12"):
                continue
            if abs(expected-c) > Decimal("0.000001"):
                expression=m.group(0).split("=")[0].strip()
                return ("Em hãy kiểm tra lại phép tính " + expression
                        + ". Em thử tính từng thành phần rồi đối chiếu kết quả vừa viết nhé?")
        except (InvalidOperation, ArithmeticError, OverflowError, ZeroDivisionError):
            continue
    return None


def _near(a: str, b: str) -> bool:
    x, y = normalize(a), normalize(b)
    return bool(x and y and SequenceMatcher(None, x, y).ratio() >= 0.79)


def scaffold(problem: str, step: str, lesson: str | None,
             messages: Sequence[Mapping] | None, level: int = 1,
             phase: str = "S1") -> tuple[str, str] | None:
    """Pick one concrete next question. Never certify math as correct."""
    entry=detect_task(problem, lesson)
    if entry is None:
        return None
    name, (identify, reason, verify)=entry
    n=normalize(step)
    old_student=[
        normalize(m.get("text", "")) for m in (messages or [])
        if isinstance(m, Mapping) and m.get("role")=="student"
        and isinstance(m.get("text"),str)
    ]
    combined=" ".join(old_student)
    if "chua hieu" in n or "khong biet" in n or "em chiu" in n:
        preferred=identify if level <= 1 else reason
    elif any(x in n for x in ("vi ", "suy ra", "do do", "vay ", "theo dinh ly")):
        preferred=verify
    elif any(x in combined for x in ("=", "<", ">", "vuong goc", "dien tich", "chu vi", "tiep xuc")):
        preferred=reason
    else:
        preferred=identify
    if phase=="S2" and preferred == identify:
        preferred=reason
    past=[
        m.get("text","") for m in (messages or [])
        if isinstance(m, Mapping) and m.get("role")=="assistant" and isinstance(m.get("text"),str)
    ][-6:]
    if any(_near(preferred,x) for x in past):
        for alternative in (reason, verify, identify):
            if not any(_near(alternative,x) for x in past):
                preferred=alternative
                break
        else:
            preferred="Em hãy ghi rõ căn cứ toán học của bước gần nhất để mình kiểm tra tiếp nhé?"
    return preferred, "V5.5 · gợi mở theo dạng " + name


def off_topic(problem: str, lesson: str | None, response: str) -> bool:
    """Guard only obvious task mismatch; not an all-purpose AI correctness check."""
    entry=detect_task(problem,lesson)
    if entry is None:
        return False
    name=entry[0]
    reply=normalize(response)
    if name=="chord_distance":
        return any(term in reply for term in (
            "de dang hoi so do cung", "de hoi cung lon", "de dang hoi do dai cung",
            "de dang hoi goc o tam", "so sanh hai day hay"
        ))
    if name=="point_position":
        return "de dang hoi dien tich hinh quat" in reply
    if name in ("sector","annulus"):
        return "de dang hoi so diem chung cua hai duong tron" in reply
    return False
