"""V5.6 multi-label Chapter V topic candidates for unseen mathematics tasks.

Rule-based signals indicate *possible* required knowledge, not that each
theorem is applicable. Nothing here certifies a proof or draws a diagram.
No reliance on the fixed bank of 40 sample exercises.
"""
from __future__ import annotations

from circle_curriculum import LESSONS, normalize, guess_lesson


def _has(p: str, term: str) -> bool:
    return (" " + normalize(term) + " ") in (" " + p + " ")


def detect_linked_lessons(problem: str, chosen: str = "auto") -> dict:
    """Return evidence-based candidate lessons, not inferred correctness.

    'primary_lesson' keeps the existing single-lesson tutor/guard compatible;
    'lessons' can contain several independently relevant lessons.
    """
    p = normalize(problem)
    hints: dict[str, list[str]] = {lid: [] for lid in LESSONS}

    def mark(lid: str, label: str, trigger: bool):
        if trigger and label not in hints[lid]:
            hints[lid].append(label)

    if p:
        mark("b13", "Vị trí điểm so với đường tròn",
             any(_has(p, x) for x in (
                 "vị trí điểm", "vị trí của điểm", "điểm nằm trong",
                 "điểm ở ngoài đường tròn", "xét vị trí điểm",
             )))
        mark("b13", "Tâm hoặc trục đối xứng",
             any(_has(p,x) for x in ("tâm đối xứng", "trục đối xứng")))
        mark("b13", "Bán kính – đường kính",
             any(_has(p,x) for x in (
                 "tính đường kính", "tìm đường kính",
                 "đường kính bằng bao nhiêu", "đổi đường kính",
             )))

        mark("b14", "Dây và trung điểm của dây",
             _has(p,"dây") or _has(p,"dây ab") or _has(p,"dây cung")
             or (_has(p,"trung điểm") and any(_has(p,x) for x in
                 ("ab","dây","oh vuông góc","oh ⟂ ab"))))
        mark("b14", "Số đo cung hoặc góc ở tâm",
             any(_has(p,x) for x in (
                 "tính số đo cung", "tìm số đo cung",
                 "số đo cung nhỏ", "số đo cung lớn", "góc ở tâm"
             )) and (
                 "do dai cung" not in p
                 or any(_has(p,x) for x in (
                     "số đo cung", "góc ở tâm và số đo cung",
                     "góc ở tâm bằng bao nhiêu"
                 ))
             ))
        mark("b14", "So sánh dây",
             any(_has(p,x) for x in (
                 "dây cung lớn nhất", "so sánh các dây",
                 "hai dây bằng nhau", "chứng minh dây"
             )))

        mark("b15", "Độ dài cung tròn",
             any(_has(p,x) for x in (
                 "độ dài cung", "chiều dài cung",
                 "tính cung tròn", "tính độ dài cung"
             )))
        mark("b15", "Hình quạt tròn",
             any(_has(p,x) for x in (
                 "hình quạt", "diện tích quạt", "quạt tròn"
             )))
        mark("b15", "Hình vành khuyên",
             any(_has(p,x) for x in ("vành khuyên", "hình vành khuyên")))

        mark("b16", "Tiếp tuyến và dấu hiệu nhận biết",
             any(_has(p,x) for x in (
                 "tiếp tuyến", "tiếp điểm", "chứng minh tiếp tuyến",
                 "hai tiếp tuyến"
             )))
        mark("b16", "Vị trí đường thẳng với đường tròn",
             any(_has(p,x) for x in (
                 "vị trí tương đối của đường thẳng",
                 "khoảng cách từ tâm đến đường thẳng",
                 "đường thẳng cắt đường tròn",
                 "đường thẳng tiếp xúc",
             )) or (_has(p, "đường thẳng") and
                    any(_has(p,x) for x in (
                        "cách tâm", "vị trí tương đối", "khoảng cách từ tâm"
                    ))))
        mark("b16", "Hai tiếp tuyến xuất phát từ một điểm",
             _has(p,"hai tiếp tuyến")
             or (_has(p,"ma") and _has(p,"mb") and _has(p,"tiếp tuyến")))

        two_circles = _has(p, "hai đường tròn") or _has(p,"hai tâm")
        annulus_only = (_has(p,"vành khuyên")
                        and not any(_has(p,x) for x in
                                    ("vị trí tương đối", "điểm chung","tiếp xúc")))
        mark("b17", "Vị trí tương đối hai đường tròn",
             (two_circles and not annulus_only)
             or any(_has(p,x) for x in (
                 "khoảng cách hai tâm", "tiếp xúc trong",
                 "tiếp xúc ngoài", "hai đường tròn cắt nhau",
             )))

    matched = [lid for lid in LESSONS if hints[lid]]
    old_primary, _ = guess_lesson(problem)
    if chosen in LESSONS:
        primary = chosen
        if chosen not in matched:
            matched.insert(0,chosen)
    elif matched:
        primary = old_primary if old_primary in matched else matched[0]
    else:
        primary = None

    return {
        "primary_lesson": primary,
        "lessons": matched,
        "candidate_reasons": {lid: hints[lid] for lid in matched},
        "status": ("needs_confirmation" if not matched
                   else "multi_lesson_candidate" if len(matched)>1
                   else "single_lesson_candidate"),
        "verification": "not_a_mathematical_proof",
    }


def initial_linked_scaffold(problem: str, student_step: str,
                            linked_lessons: list[str], turn: int) -> str | None:
    """First-step B14+B16 scaffold for *stuck* learners, not a proof.

    It deliberately asks for an elementary justification before treating a
    midpoint-to-centre segment as perpendicular to a chord. The following
    steps remain the learner's task; this does not certify tangency.
    """
    if turn != 1 or not {"b14", "b16"}.issubset(set(linked_lessons)):
        return None
    p = normalize(problem)
    s = normalize(student_step)
    if not ("day" in p and "trung diem" in p and "tiep tuyen" in p):
        return None
    if not any(x in s for x in (
        "chua biet", "khong biet", "bat dau tu dau",
        "chua tim duoc huong", "chua co huong",
    )):
        return None
    if any(x in s for x in ("em da chung minh", "em da suy ra", "em da ket luan",
                           "dung lai", "ket thuc")):
        return None
    return (
        "Bài toán có thể cần kiến thức về dây (Bài 14) và tiếp tuyến (Bài 16). "
        "Trước khi xét tiếp tuyến, em hãy bắt đầu từ dữ kiện trung điểm của "
        "dây: em có thể xét hai tam giác nào để tìm căn cứ cho quan hệ "
        "vuông góc cần chứng minh?"
    )
