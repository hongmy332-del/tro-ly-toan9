"""Bounded 5-step completion check for one B14+B16 chord/tangent problem.

Checks exact mathematical premises and evidence from *student* turns only:
two chord triangles c.c.c. -> OI perpendicular PQ -> perpendicular bisector
-> MP=MQ -> OPM/OQM c.c.c. -> angles at P/Q -> tangent at Q.

This is deliberately task-specific, not a general theorem prover or
an SGK 2026 edition certificate. A claim like 'em da hoan thanh' alone
never certifies a proof. No student text is emitted as telemetry.
"""
from __future__ import annotations

import re
from circle_curriculum import normalize
from b14_b16_progress_v56 import _proper_chord_tangent_task


def _eq(s: str, a: str, b: str) -> bool:
    return bool(re.search(rf"\b(?:{a}\s*=\s*{b}|{b}\s*=\s*{a})\b", s, re.I))


def _angle_eq(s: str, a: str, b: str) -> bool:
    # Student often writes 'góc OQM = góc OPM'; unlike plain segment
    # equalities, 'góc' can appear on BOTH sides of '='.
    pat=rf"\b(?:góc\s+)?(?:{a})\s*=\s*(?:góc\s+)?(?:{b})\b"
    inv=rf"\b(?:góc\s+)?(?:{b})\s*=\s*(?:góc\s+)?(?:{a})\b"
    return bool(re.search(pat,s,re.I) or re.search(inv,s,re.I))


def _perp(s: str, a: str, b: str) -> bool:
    n=normalize(s)
    return (bool(re.search(rf"\b(?:{a}|{b})\s*[⊥⟂]\s*(?:{b}|{a})\b",s,re.I))
            or f"{a.lower()} vuong goc {b.lower()}" in n
            or f"{b.lower()} vuong goc {a.lower()}" in n)


def _ccc(s: str) -> bool:
    n=normalize(s)
    return ("c c c" in n or "ba canh" in n)


def _congruent(s: str, a: str, b: str) -> bool:
    n=normalize(s)
    return a.lower() in n and b.lower() in n and (
        "bang nhau" in n or "suy ra" in n or "tam giac" in n
    ) and _ccc(s)


def _is_conclusion(s: str) -> bool:
    n=normalize(s)
    # Identify a claim/attempt even if 'tai Q' was omitted. The precise
    # tangent point and circle are separately checked in the final rubric.
    return any(x in n for x in (
        "mq la tiep tuyen", "mq cung la tiep tuyen",
        "suy ra mq la tiep tuyen", "nen mq la tiep tuyen",
    ))


def _final_request(s: str) -> bool:
    # Completion is an explicit *review intent*, not yet a verified claim.
    # Even if the learner omits their final tangent conclusion, the tutor
    # should enter the checking stage and point out that missing step.
    n=normalize(s)
    return any(x in n for x in (
        "em da hoan thanh", "em da lam xong", "kiem tra toan bo",
        "kiem tra loi giai", "dung va day du", "hay kiem tra",
        "em da chung minh xong", "em xin ket luan",
        "em ket luan", "thay co kiem tra", "kiem tra giup em",
        "co dung khong", "co chinh xac khong",
    ))


def completion_gate(problem: str, student_step: str,
                    linked_lessons: list[str]) -> str:
    """Metadata-only gate diagnosis; never returns learner prose."""
    if not _proper_chord_tangent_task(problem, linked_lessons):
        return "out_of_scope"
    if not _final_request(student_step):
        return "not_review_turn"
    return "review_intent_matched"


def _affirm_current(s: str) -> bool:
    n=normalize(s)
    # Don't treat a polite review request ('Nếu còn thiếu bước nào...')
    # as a hypothetical mathematical claim. Only filter explicit
    # hesitation/negation about the actual conclusion or proof.
    if any(x in n for x in (
        "mq khong phai tiep tuyen",
        "khong the ket luan mq",
        "chua the ket luan mq",
        "em nghi ket luan sai",
        "em khong dong y mq la tiep tuyen",
        "ban em noi mq la tiep tuyen",
        "luc dau em nghi mq",
    )):
        return False
    return True


def _student_turns(step: str, messages: list[dict] | None) -> list[str]:
    arr=[m["text"] for m in (messages or []) if isinstance(m,dict)
         and m.get("role")=="student"
         and isinstance(m.get("text"),str)
         and m["text"].strip()]
    if not arr or arr[-1]!=step:
        arr.append(step)
    return arr[-15:]


def assess_chord_tangent_completion(problem: str, student_step: str,
                                    messages: list[dict] | None,
                                    linked_lessons: list[str]) -> tuple[str, str, bool] | None:
    """Return (response, fixed status, complete), or None if not in scope."""
    gate = completion_gate(problem, student_step, linked_lessons)
    if gate != "review_intent_matched":
        return None
    if not _affirm_current(student_step):
        return (
            "Em đang nêu một kết luận còn chưa chắc chắn. "
            "Em hãy xác nhận mình đang khẳng định hay đang phản bác kết luận nào?",
            "uncertain_conclusion",False,
        )
    turns=_student_turns(student_step,messages)
    accepted=[s for s in turns if _affirm_current(s)]
    # Each relevant step must appear in student evidence, not in an
    # assistant hint, title, exercise bank, or problem statement.
    def first_index(pred):
        return next((i for i,s in enumerate(accepted) if pred(s)),None)

    first=first_index(lambda s:
        _eq(s,"OP","OQ") and _eq(s,"IP","IQ")
        and "oi la canh chung" in normalize(s)
    )
    # Prevent a bare equality collection from passing: both triangles,
    # c.c.c., claimed perpendicularity and the collinearity are mandatory.
    if first is not None:
        s=accepted[first]
        if not (_congruent(s,"oip","oiq")
                and _perp(s,"OI","PQ")
                and ("thang hang" in normalize(s) or "ke bu" in normalize(s))):
            first=None

    second=first_index(lambda s:
        (_eq(s,"MP","MQ") or "mp bang mq" in normalize(s))
        and "trung truc" in normalize(s)
        and (("m thuoc duong thang oi" in normalize(s))
             or ("mi la duong trung truc" in normalize(s))
             or ("oi la duong trung truc" in normalize(s))))
    third=first_index(lambda s:
        _congruent(s,"opm","oqm")
        and _eq(s,"OP","OQ") and _eq(s,"MP","MQ")
        and ("om la canh chung" in normalize(s)
             or "om canh chung" in normalize(s)))
    final=first_index(lambda s:
        (_angle_eq(s,"OQM","OPM") or "goc oqm bang goc opm" in normalize(s))
        and (_perp(s,"OP","MP") or "goc opm 90" in normalize(s))
        and (_perp(s,"OQ","MQ") or "goc oqm 90" in normalize(s))
        and "q thuoc" in normalize(s)
        and "tai q" in normalize(s)
        and _is_conclusion(s)
        and ("tiep tuyen" in normalize(s))
    )
    checks=[
        ("chord_congruence",first,
         "Em hãy bổ sung căn cứ từ hai tam giác OIP, OIQ để suy ra OI vuông góc PQ; "
         "cần nêu rõ các cạnh bằng nhau, trường hợp c.c.c. và quan hệ góc tại I."),
        ("perpendicular_bisector",second,
         "Từ OI vuông góc PQ và I là trung điểm của PQ, "
         "em hãy chỉ ra vì sao M cách đều P và Q."),
        ("tangent_triangles_congruence",third,
         "Em hãy trình bày ba cặp cạnh tương ứng bằng nhau của hai tam giác OPM và OQM "
         "và nêu trường hợp bằng nhau được dùng."),
        ("tangent_criterion",final,
         "Em hãy chỉ ra hai góc tương ứng tại P và Q, căn cứ OP vuông góc MP "
         "và điều kiện Q thuộc (O) trước khi kết luận MQ là tiếp tuyến."),
    ]
    for code,index,prompt in checks:
        if index is None:
            return (prompt,code,False)
    if not (first<=second<=third<=final):
        return (
            "Em đã nêu đủ một số kết quả nhưng cần trình bày theo đúng thứ tự: "
            "chứng minh quan hệ vuông góc với dây, chứng minh MP = MQ, "
            "chứng minh hai tam giác bằng nhau, rồi áp dụng dấu hiệu tiếp tuyến.",
            "out_of_order",False,
        )
    return (
        "Mình đã đối chiếu các bước em tự trình bày: từ hai tam giác OIP, OIQ "
        "suy ra OI vuông góc PQ; dùng đường trung trực để có MP = MQ; "
        "chứng minh hai tam giác OPM và OQM bằng nhau theo c.c.c.; "
        "suy ra góc OQM bằng góc OPM = 90°, đồng thời Q thuộc (O). "
        "Vì vậy kết luận MQ là tiếp tuyến tại Q có đủ căn cứ trong bài này. "
        "Khi trình bày tự luận, em nên ghi rõ hai góc tại I bằng nhau "
        "và kề bù để giải thích chặt chẽ bước OI vuông góc PQ. "
        "Em có muốn tự viết lại bài giải theo đúng thứ tự vừa kiểm tra không?",
        "verified_5_steps",True,
    )
