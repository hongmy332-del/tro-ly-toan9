"""Restricted B14+B16 proof-progress check for chord and tangent task.

Detects an explicitly presented 3-sides congruence step about OIP/OIQ
and a claimed perpendicular. A student's asserted reasoning is NOT
automatically certified as a valid proof. The next question uses only
the given fact M is on OI and I is the midpoint of PQ.

This protects a narrow classroom test, not arbitrary geometric proofs.
"""
from __future__ import annotations

import re

from circle_curriculum import normalize


def _has_equality(step: str, a: str, b: str) -> bool:
    pattern = rf"\b(?:{a}\s*=\s*{b}|{b}\s*=\s*{a})\b"
    return bool(re.search(pattern, step, re.I))


def _proper_chord_tangent_task(problem: str, linked_lessons: list[str]) -> bool:
    if not {"b14", "b16"}.issubset(set(linked_lessons or [])):
        return False
    p = normalize(problem)
    return all(x in p for x in (
        "duong tron", "day pq", "i la trung diem", "tiep tuyen tai p",
        "oi", "m", "mq", "tiep tuyen",
    )) and any(x in p for x in (
        "chung minh mq", "mq cung la tiep tuyen",
    ))


def chord_tangent_progress(problem: str, student_step: str,
                           linked_lessons: list[str], turn: int) -> str | None:
    """Conservative progress flag; the proof claim remains unverified."""
    if turn < 2 or not _proper_chord_tangent_task(problem, linked_lessons):
        return None
    s = normalize(student_step)
    if any(x in s for x in (
        "em chua biet", "em khong biet", "em chi doan", "em nghi rang",
        "tam giac vuong ngay", "khong bang nhau", "khong vuong goc",
        "luc dau", "ban dau", "ban em",
    )):
        return None
    if not all(_has_equality(student_step, a,b) for a,b in
               (("OP","OQ"),("IP","IQ"))):
        return None
    if not any(x in s for x in (
        "oi la canh chung", "oi canh chung", "oi chung",
    )):
        return None
    if not any(x in s for x in (
        "c c c", "ba canh", "tam giac bang nhau",
    )):
        return None
    if not (("oi vuong goc pq" in s) or
            re.search(r"\bOI\s*[⊥⟂]\s*PQ\b", student_step, re.I)):
        return None
    if not any(x in s for x in (
        "tiep theo", "lam gi", "buoc sau", "huong dan",
    )):
        return None
    return "chord_congruence_perpendicular_claimed"


def next_interlesson_question(progress: str) -> str:
    """Acknowledge evidence, not proof validity. One mathematical next step."""
    if progress != "chord_congruence_perpendicular_claimed":
        raise ValueError("Unknown interlesson progress state")
    return (
        "Em đã nêu ba cặp cạnh tương ứng bằng nhau của hai tam giác OIP và OIQ, "
        "rồi suy ra OI vuông góc với PQ. Để tiếp nối bước đó, "
        "vì M thuộc đường thẳng OI và I là trung điểm của PQ, "
        "em có thể tìm được quan hệ gì giữa MP và MQ?"
    )


def verify_next_question(reply: str) -> bool:
    """Narrow rubric for this guided step; does not certify pupil proof."""
    n = normalize(reply)
    return (
        reply.count("?") == 1
        and all(x in n for x in ("oi", "pq", "trung diem", "mp", "mq"))
        and "duong kinh va day" not in n
        and "mp bang mq" not in n
        and "mq la tiep tuyen" not in n
        and "q nam tren duong tron" not in n
        and "gia thiet cho biet dieu gi ve tiep tuyen tai p" not in n
    )
