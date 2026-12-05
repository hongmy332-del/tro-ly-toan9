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


def tangent_second_step_claim(problem: str, student_step: str,
                              linked_lessons: list[str],
                              turn: int) -> str | None:
    """Spot the student's *claim* MP=MQ after midpoint/line reasoning.

    This is task-specific, not a proof verifier; the teacher still needs to
    check the logical justification and whether the goal was demonstrated.
    """
    if turn < 3 or not _proper_chord_tangent_task(problem, linked_lessons):
        return None
    s = normalize(student_step)
    if any(x in s for x in (
        "chua suy ra", "khong bang", "khong the suy ra",
        "chua chung minh", "em chi doan", "gia su", "neu",
        "ban em", "em nghi minh sai",
    )):
        return None
    has_equality = _has_equality(student_step, "MP", "MQ") or any(
        x in s for x in ("mp bang mq", "mq bang mp")
    )
    if not has_equality:
        return None
    if not any(x in s for x in (
        "trung truc", "mi la duong trung truc",
        "oi vuong goc pq", "oi la duong trung truc",
    )):
        return None
    if not any(x in s for x in (
        "tiep theo", "lam gi", "hai tam giac nao",
        "can xet", "huong dan", "buoc sau",
    )):
        return None
    return "equal_tangents_segments_claimed"


def next_congruence_question(state: str) -> str:
    """Explicitly respond to 'which triangles?' without giving full proof."""
    if state != "equal_tangents_segments_claimed":
        raise ValueError("Unknown stage")
    return (
        "Em đã nêu MP = MQ từ lập luận về đường trung trực của PQ. "
        "Để tiếp tục, hãy xét hai tam giác OPM và OQM. "
        "Với OP = OQ và OM là cạnh chung, "
        "em còn cần đối chiếu cặp cạnh nào để áp dụng trường hợp c.c.c.?"
    )


def circular_tangent_reply(problem: str, student_step: str, reply: str,
                           linked_lessons: list[str]) -> bool:
    """Catch high-confidence premature 'OQM is right' in this narrow task.

    Do not flag a *goal* such as 'cần chứng minh OQM vuông tại Q', or
    a learner whose proof already includes Q-perpendicularity.
    """
    if not _proper_chord_tangent_task(problem, linked_lessons) or not reply:
        return False
    n = normalize(reply)
    st = normalize(student_step)
    if any(x in st for x in (
        "mq vuong goc oq", "oq vuong goc mq",
        "goc oqm bang 90", "goc oqm la goc vuong",
    )):
        return False
    if "hai tam giac vuong" in n and any(
        term in n for term in ("oq", "om", "opm", "oqm")
    ):
        return True
    if "tam giac oqm vuong" in n and not any(
        x in n for x in (
            "can chung minh", "hay chung minh",
            "de chung minh", "chua chung minh",
            "co the chung minh", "muon chung minh",
        )
    ):
        return True
    return False


def verify_third_turn_hint(reply: str) -> bool:
    n=normalize(reply)
    return (
        reply.count("?")==1
        and all(x in n for x in ("mp", "mq", "opm", "oqm", "op", "oq",
                                "om", "canh", "c c c"))
        and "tam giac vuong" not in n
        and "goc oqm" not in n
        and "mq la tiep tuyen" not in n
        and "mp bang mq" not in n.replace("em da neu mp bang mq","")
    )
