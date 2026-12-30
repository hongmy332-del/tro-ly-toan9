"""Pedagogical phase classifier for Trợ lý gợi mở Toán 9 (V5.3 extension).

Independent of Gemini, Streamlit and the existing S0-S3 interface progression.
Stages are tutoring intentions, not assessments of mathematical correctness.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any, Mapping, Sequence

STAGE_EXPLORING = "exploring"   # T1: seeking a solution approach
STAGE_CONCLUDED = "concluded"   # T2: claimed a conclusion, needs reasoning/checking
STAGE_WRITING = "writing"       # T3: drafting or improving the presentation
STAGES = (STAGE_EXPLORING, STAGE_CONCLUDED, STAGE_WRITING)


def _norm(text: Any) -> str:
    """Fold Vietnamese accents and normalize spaces for lightweight matching."""
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", text).strip()


def _has(text: str, patterns: Sequence[str]) -> bool:
    return any(re.search(pattern, text) for pattern in patterns)


_WRITING = (
    r"\btrinh bay\b", r"\bviet loi giai\b", r"\btrinh bay bai giai\b",
    r"\bsua loi giai\b", r"\bgop y loi giai\b", r"\bviet bai giai\b",
    r"\bviet tung cau\b", r"\bviet cau\b", r"\bviet cho chat che\b",
    r"\bcach viet\b", r"\bcach dien dat\b", r"\bsap xep lap luan\b",
    r"\bsua cach viet\b", r"\bbo cuc\b",
)
_CONCLUSION = (
    r"\bem (?:da |nghi |cho rang )?ket luan\b",
    r"\bem (?:da |nghi )?xac dinh duoc (?:vi tri tuong doi|so diem chung|nghiem|dap an)\b",
    r"\bsuy ra\b", r"\bdo do\b", r"\bvi vay\b",
    r"\btiep xuc ngoai\b", r"\btiep xuc trong\b",
    r"\bcat nhau tai hai diem\b", r"\bhai duong tron cat nhau\b",
    r"\bco (?:mot|1|hai|2|khong|0) diem chung\b",
    r"\bnghiem (?:la|bang)\b", r"\bket qua (?:la|bang)\b",
)
_UNCERTAIN = (
    r"\bchua biet (?:ket luan|giai|bat dau|lam the nao)\b",
    r"\bkhong biet (?:ket luan|giai|bat dau|lam the nao)\b",
    r"\bchua the ket luan\b", r"\bkhong chac\b",
    r"\bchua hieu\b",
)
_RESTART = (
    r"\bquay lai (?:tu )?dau\b", r"\bgiai lai tu dau\b",
    r"\bdoi bai\b", r"\blam bai khac\b",
)


_FINISH_REQUEST = (
    r"\bket thuc\b", r"\bdung huong dan\b", r"\bdung tai day\b",
    r"\bngung huong dan\b", r"\bkhong hoi (?:them|nua)\b",
    r"\bchot bai\b", r"\bhoan tat phan huong dan\b",
    r"\bxac nhan(?: em)? da hoan thanh (?:bai hoc|bai giai)\b",
)


def review_claim(student_step: str) -> bool:
    """A learner reporting completion requests review, never an unconditional stop."""
    return bool(re.fullmatch(
        r"(?:(?:vay|the|nhu vay) (?:la )?)?(?:(?:em|toi|minh|con|chau) )?(?:da )?"
        r"(?:(?:lam |giai |viet )?xong (?:ca |het |toan bo )?bai|"
        r"(?:lam |giai )?bai xong|hoan (?:thanh|tat) (?:xong )?"
        r"(?:(?:ca |toan bo )?bai|(?:ca )?(?:ba|3) y(?: a, ?b,? (?:va )?c)?))"
        r"(?: toan| hoc| tap| giai)?(?: nay)?(?: roi)?(?: a)?[.! ]*",
        _norm(student_step),
    ))


def finish_requested(student_step: str) -> bool:
    """Detect the student's explicit request to end tutoring; not a correctness check."""
    current = _norm(student_step)
    if re.search(
        r"\b(?:khong|chua)\s+(?:muon\s+)?(?:ket thuc|dung huong dan|dung tai day|chot bai)\b",
        current,
    ):
        return False
    return review_claim(student_step) or _has(current, _FINISH_REQUEST)



def finish_conditioned_on_correctness(student_step: str) -> bool:
    """A request to *confirm and then finish if correct*, not a request to stop now.

    Keep the learning session open if verification fails, so the pupil can
    repair the mistake and submit a new proof. Plain 'stop tutoring' without
    this correctness condition remains an unconditional stop request.
    """
    if review_claim(student_step):
        return True
    if not finish_requested(student_step):
        return False
    current = _norm(student_step)
    # Allow 'nếu bài giải đúng/đầy đủ ...' as well as 'nếu đúng ...'.
    criterion = r"(?:dung|chinh xac|day du|hoan chinh|hop ly|dat yeu cau)"
    conditional = (
        r"\bneu\b[^.!?;\n]{0,105}\b" + criterion + r"\b"
    )
    only_when = (
        r"\bchi khi\b[^.!?;\n]{0,105}\b" + criterion + r"\b"
    )
    after_checked = (
        r"\bsau khi\b[^.!?;\n]{0,105}\b(?:kiem tra|xac minh)"
        r"[^.!?;\n]{0,70}\b" + criterion + r"\b"
    )
    return bool(re.search(conditional, current)
                or re.search(only_when, current)
                or re.search(after_checked, current))

def _student_turns(messages: Sequence[Mapping[str, Any]] | None) -> list[str]:
    turns: list[str] = []
    for m in messages or []:
        if isinstance(m, Mapping) and m.get("role") in ("student", "user"):
            txt = m.get("text", m.get("content", ""))
            if isinstance(txt, str) and txt.strip():
                turns.append(txt)
    return turns


def _writing_intent(current: str) -> bool:
    """Distinguish a request to WRITE from a report of MISSING writing.

    E.g. "Em chưa trình bày phép so sánh, kiểm tra kết luận giúp em"
    asks for T2 verification, not a T3 writing lesson. In contrast,
    "Em chưa biết viết lời giải, hướng dẫn em" is a T3 request.
    """
    if not _has(current, _WRITING):
        return False
    explicit_writing_request = bool(re.search(
        r"\b(?:muon|can|xin|nho|giup|huong dan|hay|chi|nen|thu)\b"
        r"[^.!?;\n]{0,110}\b(?:trinh bay|viet|dien dat|bo cuc|sap xep)"
        r"\b",
        current,
    ))
    cannot_write = bool(re.search(
        r"\bchua biet\s+(?:cach\s+)?(?:trinh bay|viet)\b",
        current,
    ))
    if explicit_writing_request or cannot_write:
        return True
    checking_an_existing_conclusion = bool(re.search(
        r"\b(?:kiem tra|day du chua|dung khong|co dung|nhan xet)\b",
        current,
    ))
    merely_describing_writing = bool(re.search(
        r"\b(?:chua|khong|da|vua)\s+(?:trinh bay|viet)\b",
        current,
    ))
    if checking_an_existing_conclusion and merely_describing_writing:
        return False
    return True


def analyze_pedagogical_state(
    student_step: str,
    messages: Sequence[Mapping[str, Any]] | None = None,
    previous_state: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Determine tutoring phase, using only student evidence.

    `previous_state` is optional: passing it allows phase T3 to survive follow-up
    turns. A new exercise/session should pass None to reset the phase.

    Does NOT certify the student's mathematical conclusion as correct.
    """
    current = _norm(student_step)
    history = [_norm(x) for x in _student_turns(messages)]
    if current and (not history or history[-1] != current):
        history.append(current)

    previous_state = previous_state or {}
    previous_stage = previous_state.get("stage", STAGE_EXPLORING)
    if previous_stage not in STAGES:
        previous_stage = STAGE_EXPLORING

    writing_now = _writing_intent(current)
    claimed_now = _has(current, _CONCLUSION)
    # A claim is an assertion, not merely a quoted possibility or a question.
    uncertain_now = _has(current, _UNCERTAIN)
    claimed_any = any(_has(t, _CONCLUSION) and not _has(t, _UNCERTAIN) for t in history)
    started_draft = bool(re.search(r"\b(ta co|theo de bai|vi |suy ra|vay )\b", current))
    restarted = _has(current, _RESTART)
    # A request to revisit the solution approach is not a writing request.
    # Do not let a historical conclusion keep the new turn in T2/T3.
    restart_focus = bool(re.fullmatch(
        r"(?:em\s+)?(?:muon\s+)?(?:tim lai huong giai|quay lai buoc tim huong giai|"
        r"quay lai tim huong giai|chua biet bat dau lai tu dau)[.!? ]*",current
    ))
    if restarted or restart_focus:
        claimed_any = claimed_now = False
        writing_now = False

    if restarted or restart_focus:
        stage = STAGE_EXPLORING
    elif writing_now or previous_stage == STAGE_WRITING:
        stage = STAGE_WRITING
    elif (claimed_now and not uncertain_now) or claimed_any or (previous_stage == STAGE_CONCLUDED and previous_state.get("conclusion_verified") is True):
        stage = STAGE_CONCLUDED
    else:
        stage = STAGE_EXPLORING

    # Do not infer from statement alone whether a mathematical claim is true.
    return {
        "stage": stage,
        "stage_label": {STAGE_EXPLORING: "T1 – Tìm hướng giải",
                        STAGE_CONCLUDED: "T2 – Kiểm chứng kết luận",
                        STAGE_WRITING: "T3 – Hỗ trợ trình bày"}[stage],
        "writing_requested": bool(writing_now),
        "student_claims_conclusion": bool(claimed_any or (claimed_now and not uncertain_now)),
        "student_draft_detected": bool(started_draft),
        "conclusion_verified": False,
        "completion_requested": finish_requested(student_step),
        "reason": ("Yêu cầu hỗ trợ diễn đạt/trình bày hoặc đang ở T3" if stage == STAGE_WRITING
                   else "Đã xuất hiện kết luận cần kiểm chứng" if stage == STAGE_CONCLUDED
                   else "Đang tìm hiểu hướng giải"),
    }


def pedagogy_instruction(state: Mapping[str, Any]) -> str:
    """Short instruction for the existing Gemini system prompt.

    Treat this as advisory: existing math validation, content safety,
    and non-leaking Socratic safeguards must remain effective.
    """
    stage = state.get("stage", STAGE_EXPLORING)
    common = (
        "Chỉ dùng dữ kiện học sinh thực sự đã viết; không tự nhận là đã kiểm chứng "
        "một kết luận nếu chưa có bằng chứng toán học. Đừng hỏi lại dữ kiện hay "
        "phép tính mà học sinh vừa nêu rõ. Mỗi lượt chỉ yêu cầu MỘT thao tác mới; "
        "khi đặt câu hỏi gợi mở chỉ hỏi MỘT câu rõ ràng, không nối hai câu hỏi. "
        "Đánh giá đúng bước học sinh thực sự làm được; không khen quá mức kiểu "
        "'tuyệt vời, em đã nắm rất chắc' nếu học sinh chưa tự chứng minh hoặc "
        "trình bày hoàn chỉnh. Không tự giải toàn bài. "
    )
    if stage == STAGE_WRITING:
        return (common +
                "TRẠNG THÁI T3 — HỖ TRỢ TRÌNH BÀY: Học sinh cần học cách diễn đạt lời giải, "
                "không cần giải lại. Ghi nhận những ý đã có, chỉ ra bố cục ngắn gọn, "
                "yêu cầu học sinh tự viết CÂU TIẾP THEO (ví dụ bắt đầu 'Ta có ...'). "
                "Nếu học sinh đã gửi một câu dự thảo, góp ý câu đó rồi yêu cầu câu kế tiếp. "
                "Không quay lại hỏi công thức/số liệu đã nêu, trừ khi học sinh làm sai. "
                "Nếu học sinh yêu cầu kết thúc, chỉ xác nhận hoàn thành khi đã đủ bằng chứng "
                "toán học và có bài trình bày; sau đó DỪNG, không hỏi hoặc gợi bài mới. "
                "Nếu thiếu bằng chứng, nói rõ chưa thể xác nhận hoàn chỉnh. ")
    
    if stage == STAGE_CONCLUDED:
        return (common +
            "TRẠNG THÁI T2 – KIỂM CHỨNG: Học sinh đã nêu kết luận, nhưng kết luận có thể đúng hoặc sai. "
            "Khi học sinh yêu cầu kiểm tra, phải đối chiếu ngay với dữ kiện và định lý của bài toán. "
            "Nếu đủ cơ sở, xác nhận rõ kết luận đúng hay sai và giải thích ngắn gọn bằng hệ thức toán học cụ thể. "
            "Nếu thiếu cơ sở, nêu rõ điểm chưa đủ và đặt duy nhất MỘT câu hỏi gợi mở đúng chỗ thiếu. "
            "Không hỏi lại phép tính, dữ kiện, định lý hoặc kết luận học sinh đã trình bày đúng. "
            "Không đặt câu hỏi vòng vo thay cho việc kiểm chứng. "
            "Nếu học sinh yêu cầu hỗ trợ viết lời giải, chuyển ngay sang T3. ")

    return (common +
            "TRẠNG THÁI T1 — TÌM HƯỚNG: Hỏi một câu ngắn giúp học sinh xác định "
            "dữ kiện hoặc kiến thức cần dùng; chỉ thêm gợi ý nhỏ nếu em mắc kẹt. ")
