"""B16 KNTT: conservative detector for misuse of the two-tangents property.

Scope: MA is stated tangent, B is an arbitrary point on the circle,
MB is drawn but NOT established tangent. If a learner concludes
MA = MB solely because both segments begin at M / because of the
two-tangent theorem, ask for the missing tangent condition.

Absence of a given is not a proof of a false numeric equality; this is
only a test for *insufficient justification* in a narrow text task.
"""
from __future__ import annotations

import re

from circle_curriculum import normalize

ERROR = "two_tangents_not_verified"


def _normal(text: str) -> str:
    return normalize(text)


def _given_two_tangents(problem: str) -> bool:
    n = _normal(problem)
    if any(x in n for x in (
        "hai tiep tuyen ma mb", "hai tiep tuyen mb ma",
        "ma va mb la hai tiep tuyen", "ma mb la hai tiep tuyen",
        "ma mb deu la tiep tuyen", "ma va mb deu la tiep tuyen",
        "mb la tiep tuyen", "mb cung la tiep tuyen",
        "mb tiep xuc duong tron tai b",
        "b la tiep diem cua mb",
    )):
        return True
    return False


def _learner_proved_mb_tangent(step: str) -> bool:
    n = _normal(step)
    return any(x in n for x in (
        "em da chung minh mb la tiep tuyen",
        "em da xac minh mb la tiep tuyen",
        "mb vuong goc ob tai b va b thuoc duong tron",
        "da chung minh mb la tiep tuyen",
    ))


def two_tangents_unjustified(problem: str, step: str,
                             lesson: str | None) -> bool:
    if lesson != "b16":
        return False
    p, s = _normal(problem), _normal(step)
    if not all(x in p for x in (
        "duong tron", "ma", "mb", "tiep tuyen",
    )):
        return False
    if not any(x in p for x in (
        "ma la tiep tuyen", "ma la mot tiep tuyen",
        "ma tiep xuc", "ma la duong tiep tuyen",
    )):
        return False
    if not any(x in p for x in (
        "b thuoc duong tron", "diem b thuoc duong tron",
        "b bat ki thuoc duong tron", "b tuy y thuoc duong tron",
        "b nam tren duong tron", "b thuoc o",
        "b nam tren o",
    )):
        return False
    if not any(x in p for x in (
        "noi mb", "noi m voi b", "ve doan mb",
        "ke doan mb", "noi doan mb",
    )):
        return False
    if _given_two_tangents(problem):
        return False

    # Skip uncertainty, negation, comparison of alternative conclusions,
    # questions about theorem validity, and reported third-party claims.
    if any(x in s for x in (
        "chua biet", "chua the ket luan", "khong the ket luan",
        "chua du dieu kien", "chua du can cu",
        "khong the suy ra", "em khong dong y",
        "em da sua", "em nhan ra", "em da nham",
        "luc dau", "ban dau", "neu", "gia su",
        "ban em noi", "ban em cho", "ban em ket luan",
        "co the ket luan ma mb khong",
        "ma mb co bang nhau khong",
    )):
        return False
    if _learner_proved_mb_tangent(step):
        return False

    # Because normalization removes '=', keep the raw relation separate.
    relation = bool(re.search(r"\bMA\s*=\s*MB\b|\bMB\s*=\s*MA\b", step, re.I))
    relation = relation or any(x in s for x in (
        "ma va mb bang nhau", "ma bang mb", "mb bang ma",
        "hai doan ma mb bang nhau",
    ))
    if not relation:
        return False

    # Only an explicit, presented inference relying on the wrong premise.
    justification = any(x in s for x in (
        "cung xuat phat tu m", "cung ke tu m", "cung noi tu m",
        "cung bat dau tu m", "deu xuat phat tu m",
        "cung tu diem m", "cung co dau mut m",
        "tinh chat hai tiep tuyen", "hai tiep tuyen cat nhau",
    ))
    inference = any(x in s for x in (
        "nen", "do do", "suy ra", "ket luan", "vi", "ap dung",
    ))
    return justification and inference


def two_tangents_hint() -> str:
    """Socratic gate: don't assert a length relation or provide a proof."""
    return (
        "Em đang dùng tính chất hai tiếp tuyến cắt nhau để xét MA và MB. "
        "Đề đã cho MA là tiếp tuyến; trước khi áp dụng tính chất ấy, "
        "em cần kiểm tra điều kiện nào đối với MB?"
    )


def guided_two_tangents_check(reply: str) -> bool:
    n = _normal(reply)
    if reply.count("?") != 1:
        return False
    if not all(x in n for x in (
        "hai tiep tuyen", "ma", "mb", "tiep tuyen", "kiem tra",
        "dieu kien",
    )):
        return False
    if any(x in n for x in (
        "mb la tiep tuyen", "ma bang mb",
        "mb bang ma", "do do ma mb", "dap an",
    )):
        return False
    return True
