"""Dialogue-only guard. No proof completion is inferred by this module."""
import re
from difflib import SequenceMatcher

from circle_curriculum import normalize
from geometry_diagram_v57 import _diagram_text
from tutor_chapter_v_hotfix import scaffold_pause


_RESTART = re.compile(r"\b(?:lam lai tu dau|bat dau lai|quay lai tu dau|doi bai|lam bai khac)\b")
_PROTEST = re.compile(r"\b(?:da (?:tra loi|noi|giai thich|chung minh|lam)|hoi lai|hoi lap|hoi vong|tra loi roi)\b")
_RESET = re.compile(r"bai thuoc phan|ve hoac mo ta hinh theo de|neu thay du kien bang so don gian"
                    r"|mo ta hinh ve hoac mot du kien|chi ra mot du kien em chac chan")
_WORK = re.compile(r"[=<>∈⊥⟂≤≥]|\b(?:suy ra|vi .+ nen|thuoc|vuong goc|bang nhau|do do|tiep xuc)\b")


def _key(reply):
    # Compare the question itself even if the model changes its introduction.
    parts = re.split(r"(?<=[.!?:])\s+", reply.strip())
    focus = next((p for p in reversed(parts) if "?" in p), reply)
    return re.sub(r"\b(?:em hay|em thu|em co the|giup minh|nhe|duoc khong)\b", "",
                  normalize(focus)).strip()


def _seen(reply, history):
    key = _key(reply)
    for old in history:
        other = _key(old)
        if key and key == other:
            return True
        if (len(key) >= 22 and abs(len(key)-len(other)) < len(key)*0.25
                and re.findall(r"\b(?:[a-z]{1,2}|\d+)\b", key) ==
                    re.findall(r"\b(?:[a-z]{1,2}|\d+)\b", other)
                and SequenceMatcher(None, key[:450], other[:450]).ratio() > .87):
            return True
    return False


def _history(messages):
    students, replies = [], []
    for item in messages or []:
        text = item.get("text") or item.get("content") or ""
        if item.get("role") in ("student", "user"):
            if _RESTART.search(normalize(text)):
                students.clear()
                replies.clear()
            students.append(text)
        elif item.get("role") == "assistant":
            replies.append(text)
    return students, replies


def _next(options, history):
    for prompt in options:
        if not _seen(prompt, history):
            return prompt
    return scaffold_pause([_diagram_text(r) for r in history])


def _goal(problem):
    # Use only the task, never the answer key or a student's proposed result.
    n = normalize(problem.split("[Mô tả")[0])
    for pattern, question in (
        ("doi xung", "Phép đối xứng trong đề giữ nguyên khoảng cách giữa những điểm nào?"),
        ("hai duong tron", "Em có thể so sánh khoảng cách hai tâm với tổng và hiệu hai bán kính như thế nào?"),
        ("tiep tuyen", "Tại tiếp điểm, bán kính và tiếp tuyến tạo thành góc nào?"),
        ("hinh quat|vanh khuyen|do dai cung", "Phần cần tính liên hệ với cả hình tròn hoặc cả đường tròn như thế nào?"),
        ("day|cung nho|cung lon", "Hai đầu mút của dây hoặc cung cần xét là những điểm nào?"),
        ("duong tron", "Trong đề, khoảng cách nào có thể so sánh với bán kính?"),
    ):
        if re.search(r"\b(?:" + pattern + r")\b", n):
            return question
    return "Em muốn kiểm tra bước suy luận nào trong bài đang làm?"


def _answered_membership(reply, students):
    """Reject re-asking a stated conclusion without certifying its proof."""
    if "?" not in reply:
        return False
    question = _diagram_text(reply)
    if re.search(r"\b(?:vi sao|can cu|tai sao|giai thich|chung minh)\b", question):
        return False
    relation = r"\b([a-z]) (?:co )?(?:thuoc|nam tren|∈) (?:duong tron )?\(([a-z])\)"
    asked = set(re.findall(relation, question))
    if not asked:
        return False
    for turn in reversed(students):
        n = _diagram_text(turn)
        if "?" not in n and not re.search(r"\b(?:khong|chua|doan)\b", n):
            if asked.intersection(re.findall(relation, n)):
                return True
    return False


def guard_response(problem, step, messages, result):
    reply, source, meta = result
    if (meta.get("lesson_completed") or meta.get("session_closed")
            or meta.get("v60_focus_changed") or _RESTART.search(normalize(step))
            or len(problem.strip()) < 15):
        return result
    students, history = _history(messages)
    general = source.startswith(("Học liệu giáo viên · dự phòng", "Gia sư AI Gemini"))
    # A checked correction and a later writing prompt can share their last
    # question. Preserve distinct verdicts from the mathematical verifiers.
    repeated = _seen(reply, history) if general else reply in history
    reset = general and _RESET.search(normalize(reply))
    protest = general and _PROTEST.search(normalize(step))
    answered = general and _answered_membership(reply, students + [step])
    if not (reset or repeated or protest or answered):
        return result
    # Do not suppress a mathematical correction or a terminal notice.
    if not general and ("?" not in reply or "sai lầm" in source or "kiểm tra lại" in reply.lower()):
        return result
    options = []
    if protest:
        options.append("Mình đã nhận được câu trả lời trước. Em muốn mình kiểm tra căn cứ của bước đó hay chuyển sang ý tiếp theo?")
    work = any(_WORK.search(_diagram_text(t)) for t in students + [step])
    if answered:
        options.append("Em đã nêu vị trí của điểm. Hãy nối kết luận đó với yêu cầu tiếp theo của đề.")
    if work:
        options += [
            "Mình giữ lại bước em vừa nêu. Từ kết quả đó, em suy ra được điều gì cho ý đang làm?",
            "Em thử nối kết quả vừa có với điều cần chứng minh bằng một câu bắt đầu bằng “Do đó…”.",
        ]
    else:
        options.append(_goal(problem))
    replacement = _next(options, history)
    meta.update(ai_used=False, diagnostic="Giữ mạch lập luận, tránh hỏi lại")
    if not meta.get("fallback_reason"):
        meta["fallback_reason"] = "dialogue_continuity"
    return replacement, ("Gợi mở tiếp nối · học liệu giáo viên" if general else source), meta


# Match relationships and labels, never the book number. Backreferences ensure
# that the line passes through the centre and both reflections use that centre.
_REFLECTIONS = re.compile(
    r"duong tron (?P<o>[a-z]) duong thang (?P<line>[a-z]) (?:di )?qua (?P=o) "
    r"(?:va )?(?:diem )?(?P<a>[a-z]) thuoc (?P=o) (?:nhung )?khong (?:thuoc|nam tren) (?P=line) "
    r"(?:goi )?(?P<b>[a-z]) (?:la diem )?doi xung (?:voi )?(?P=a) qua (?P=line) "
    r"(?P<c>[a-z]) (?:va )?(?P<d>[a-z]) lan luot (?:la (?:cac )?diem )?doi xung "
    r"(?:voi )?(?P=a) (?:va )?(?P=b) qua (?P=o) "
    r"a (?:ba diem )?(?P=b) (?P=c) (?:va )?(?P=d) co thuoc (?P=o) khong "
    r"(?:vi sao )?b chung minh (?:tu giac )?(?P=a)(?P=b)(?P=c)(?P=d) la hinh chu nhat\b"
)


def _radius_proof(text, o, image, original, axis):
    """Only accept an affirmative reflection + radius chain for this point."""
    n = _diagram_text(text).strip(" .!")
    if len(n) > 500 or re.search(r"\?|\b(khong|chua|doan|sai|co le|hinh nhu)\b", n):
        return False
    # Keep case for a line d versus a point D.
    if not re.search(r"\bqua\s+(?:điểm\s+|trục\s+)?"+re.escape(axis)+r"\b", text):
        return False
    p, q = image.lower(), original.lower()
    form = (rf"(?:(?:vi|do|ta co) )?(?:diem )?{p} (?:la diem )?doi xung (?:voi )?"
            rf"(?:diem )?{q} qua (?:diem |truc )?{axis.lower()}[, ]+(?:nen |suy ra )?"
            rf"([a-z]{{2}})\s*=\s*([a-z]{{2}})\s*=\s*r"
            rf"(?:[.,; ]+(?:(?:nen|vay|suy ra|do do) )?(?:diem )?{p} (?:thuoc|nam tren|∈) "
            rf"(?:duong tron )?\(?{o.lower()}\)?)?")
    m = re.fullmatch(form, n)
    if not m:
        return False
    return {frozenset(s) for s in m.groups()} == {
        frozenset(o.lower()+p), frozenset(o.lower()+q)}


def reflection_progress(problem, step, messages):
    """Remember checked points in part a. Leave other parts to normal tutoring."""
    if "doi xung" not in normalize(problem):
        return None
    from geometry_image_input import strip_empty_image_description
    match = _REFLECTIONS.search(normalize(strip_empty_image_description(problem)))
    if not match:
        return None
    o, line, a, b, c, d = match.groups()
    if len({o, a, b, c, d}) != 5:
        return None
    o, a, b, c, d = (p.upper() for p in (o, a, b, c, d))
    students, history = _history(messages)
    if not students or students[-1] != step:
        students.append(step)
    proved = set()
    targets = [(b, a, line), (c, a, o), (d, b, o)]
    for text in students:
        if re.search(r"^(?:(?:em )?(?:chuyen sang |lam )?(?:cau |y |phan )?[bc]\)|"
                     r"(?:em )?(?:chuyen sang |lam )?(?:cau|y|phan) [bc]\b)", _diagram_text(text)):
            proved.clear()
        current = set()
        for point, original, axis in targets:
            if _radius_proof(text, o, point, original, axis):
                current.add(point)
        proved.update(current)
    if not current and not (_PROTEST.search(normalize(step)) and proved):
        return None
    if d in proved and b not in proved:
        proved.remove(d)
        if current == {d}:
            return _next([f"Phép đối xứng cho {o}{d} = {o}{b}. Em dựa vào đâu để có {o}{b} = R?",
                          f"Vì {o} nằm trên trục {line}, em so sánh {o}{b} với {o}{a} thế nào?"], history)
    if not proved:
        return None
    note = "Em đã chứng minh đúng " + ", ".join(sorted(proved)) + f" thuộc ({o}). "
    if not current:
        note = "Mình đã ghi nhận phần chứng minh về " + ", ".join(sorted(proved)) + ". "
    if b not in proved:
        prompts = [
            f"Vì {o} nằm trên trục {line}, em so sánh {o}{b} với {o}{a} thế nào?",
            f"Phép đối xứng qua {line} biến {a} thành {b} và giữ nguyên điểm nào?",
            f"Thử dùng tính chất bảo toàn khoảng cách để viết một đẳng thức chứa {o}{b}.",
        ]
    elif c not in proved or d not in proved:
        point, original = (c, a) if c not in proved else (d, b)
        prompts = [
            f"Vì {point} đối xứng với {original} qua {o}, em so sánh {o}{point} với {o}{original} thế nào?",
            f"{o} là trung điểm của đoạn {original}{point}. Em suy ra điều gì về {o}{point}?",
            f"Em thử viết một đẳng thức nối {o}{point} với bán kính.",
        ]
    else:
        prompts = [
            f"Sang ý b, hai đường chéo {a}{c} và {b}{d} có chung trung điểm nào?",
            f"Em so sánh độ dài {a}{c} và {b}{d} dựa vào bán kính được không?",
        ]
    return _next([note + p for p in prompts], history)
