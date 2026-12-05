"""Conservative SGK KNTT alignment guard for tutor replies, V5.6.

Content standard: Toán 9 Kết nối tri thức với cuộc sống, tập một,
Chương V, Bài 13–17; school-year 2026–2027 catalog checked.
Textual cross-reference: NXBGDVN 2023 sample book; exact 2026 printing
has NOT been fully collated against every note in the repository.

This is a narrow red-flag detector, not a proof checker. Failing to
flag a response does NOT certify its correctness or its SGK fidelity.
"""
from __future__ import annotations

import re
from circle_curriculum import normalize

SCOPE = "SGK Toán 9 Kết nối tri thức, tập một, Chương V (Bài 13–17)"
STATUS = "schoolyear_2026_catalog_checked__2023_sample_compared__not_full_2026_verification"

# These direct labels are checked against B16's text in the NXBGDVN
# sample: 'cắt nhau', 'tiếp xúc nhau', 'không giao nhau';
# 'tiếp tuyến', 'tiếp điểm', 'hai tiếp tuyến cắt nhau'.
B16_TERMS = ("cắt nhau", "tiếp xúc nhau", "không giao nhau",
             "tiếp tuyến", "tiếp điểm", "hai tiếp tuyến cắt nhau")


def unsafe_sgk_claim(reply: str, lesson: str | None,
                     linked_lessons: list[str] | None = None) -> str | None:
    """Flag only high-confidence, explicitly known SGK misstatements."""
    if not isinstance(reply, str) or not reply.strip():
        return None
    scope = {lesson} | set(linked_lessons or [])
    n = normalize(reply)
    if "b16" in scope and "cat tuyen" in n:
        return "b16_non_sgk_default_term"
    # B16 has two named theorems, not 'Định lí 3' in its lesson.
    if "b16" in scope and re.search(
        r"(?:dinh li\s*(?:so\s*)?3\b|dinh ly\s*(?:so\s*)?3\b)", n
    ) and any(x in n for x in ("tiep tuyen", "duong thang", "bai 16")):
        return "b16_invented_theorem_number"
    # A false sufficient condition: perpendicular to a radius at an
    # arbitrary point does NOT imply a tangent without point-on-circle.
    if "b16" in scope and any(x in n for x in (
        "cu vuong goc voi ban kinh la tiep tuyen",
        "bat ki duong thang nao vuong goc voi ban kinh deu la tiep tuyen",
    )):
        return "b16_missing_tangent_hypothesis"
    return None


def safe_sgk_prompt(issue: str) -> str:
    """One question and no claimed answer, for high-confidence risks."""
    if issue == "b16_non_sgk_default_term":
        return ("Để dùng đúng thuật ngữ trong Bài 16, em hãy xét "
                "đường thẳng và đường tròn đang cắt nhau tại hai điểm, "
                "tiếp xúc tại một điểm hay không giao nhau?")
    if issue == "b16_missing_tangent_hypothesis":
        return ("Trước khi kết luận là tiếp tuyến, em hãy kiểm tra "
                "điểm đang xét có thuộc đường tròn và đường thẳng "
                "có vuông góc với bán kính tại điểm ấy không?")
    return ("Em hãy chỉ ra giả thiết và nội dung định lí thực sự "
            "đã học trong SGK liên quan đến bước suy luận này?")
