"""B14 midpoint-of-chord misconception gate; one reason, one scaffold.

Recognize only explicit tentative right-triangle assumptions in the precise
task where H is given as AB's midpoint but perpendicularity is unproved.
Avoid guessing students' intent from vague questions. Not a theorem prover.
"""
from __future__ import annotations

import re

from circle_curriculum import normalize


def _is_midpoint_task(problem: str, lesson: str | None) -> bool:
    if lesson != "b14":
        return False
    p = normalize(problem)
    if not ("h la trung diem" in p and "ab" in p and "oh" in p):
        return False
    # Perpendicularity stated in the *problem* is a given, not an assumption.
    if re.search(r"\b(?:oh|ho)\s*[⊥⟂]\s*(?:ab|ba)\b", problem, re.I):
        return False
    perpendicular_in_words = re.search(
        r"\b(?:oh|ho)\s+vuong goc(?: voi)?\s+(?:ab|ba)\b", p
    )
    # "Chứng minh OH vuông góc AB" describes the TARGET, not a given.
    # Do not treat a proof request as if perpendicularity were supplied.
    target_to_prove = re.search(
        r"\b(?:chung minh|hay chung minh)\s+(?:rang\s+)?"
        r"(?:oh|ho)\s+vuong goc(?: voi)?\s+(?:ab|ba)\b", p
    )
    if perpendicular_in_words and not target_to_prove:
        return False
    return True


def student_assumes_unproved_right_angle(
    problem: str, student_step: str, lesson: str | None
) -> bool:
    """Catch the documented B14 mistake; avoid false accusations.

    Only when the student treats OHA/OHB as right solely from H being
    midpoint, or proposes using Pythagoras immediately on that basis.
    """
    if not _is_midpoint_task(problem, lesson):
        return False
    s = normalize(student_step)
    if "trung diem" not in s:
        return False
    triangle_names = re.search(r"\b(?:oha|oah|ohb|obh)\b", s)
    names_both = ("oha" in s or "oah" in s) and ("ohb" in s or "obh" in s)
    assumes_right = bool(
        re.search(r"\b(?:tam giac|hai tam giac)\s+(?:oha|oah|ohb|obh)\b.{0,85}\bvuong\b", s)
        or re.search(r"\b(?:oha|oah|ohb|obh)\b.{0,30}\bvuong\b", s)
        or (names_both and re.search(r"\btam giac vuong\b", s))
    )
    premature_pythagoras = bool(
        re.search(r"\bpythagore\b", s)
        and any(t in s for t in ("ap dung", "dung", "su dung"))
        and any(t in s for t in ("ngay", "luon", "chua chung minh"))
    )
    if not (assumes_right and triangle_names and
            (premature_pythagoras or
             any(x in s for x in ("em nghi", "cho rang", "vi h la trung diem",
                                  "nen em", "co phai", "vay em", "em suy ra")))):
        return False
    # Explicit denial or a correct, already supplied proof is not a misconception.
    if any(x in s for x in ("khong duoc coi", "khong the coi", "chua du co so",
                            "khong the khang dinh", "chua the khang dinh",
                            "khong the su dung", "khong nen ap dung")):
        return False
    if any(x in s for x in ("hai tam giac bang nhau",
                            "hai tam giac oha va ohb bang nhau",
                            "theo truong hop c c c", "ba canh tuong ung",
                            "tam giac oab can tai o",
                            "trung tuyen ung voi day")):
        return False
    return True


def correction_hint() -> str:
    """One question, no conclusion, no assumption of a right triangle."""
    return (
        "Em đang coi hai tam giác OHA và OHB là tam giác vuông khi chưa "
        "chứng minh được góc vuông tại H, nên chưa thể dùng Pythagore ngay. "
        "Từ OA = OB và H là trung điểm của AB, em hãy thử tìm ba cặp "
        "cạnh bằng nhau giữa hai tam giác OHA và OHB?"
    )


def guided_proof_check(reply: str) -> bool:
    """Check the exact bounded scaffold, not all mathematics."""
    n = normalize(reply)
    if reply.count("?") != 1:
        return False
    if not (all(x in n for x in ("tam giac oha", "ohb", "canh", "bang nhau"))
            and "chua" in n and ("chung minh" in n or "can cu" in n)
            and "pythagore ngay" in n):
        return False
    if "oh bang" in n or re.search(r"\boh\s*=\s*\d", reply, re.I):
        return False
    if "do do oh vuong goc" in n or "vay oh vuong goc" in n:
        return False
    return True
