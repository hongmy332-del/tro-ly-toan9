"""Review student evidence for the two-altitude family, independent of Gemini."""
import math
import re

from geometry_chapter_v_relations import altitude_circle, canonical
from geometry_image_input import strip_empty_image_description
from geometry_sgk_chapter_v import textbook_text
from pedagogical_controller import finish_requested, finish_conditioned_on_correctness
from tutor_continuity import _history, _RESTART
from circle_curriculum import normalize


def _notation(text):
    n = canonical(textbook_text(text)).replace("⟂", "⊥")
    n = re.sub(r"\b(?:goc|nho|hai|deu|so do|sd)\b", " ", n)
    n = re.sub(r"\bvuong goc(?: voi)?\b", "⊥", n)
    n = re.sub(r"\b(?:bang|la)\b", "=", n)
    n = re.sub(r"(?<=\d)\s*(?:do\b|°)", "", n)
    n = re.sub(r"(?<=[=+-])\s*cung +", "", n)
    # A spaced full stop denotes multiplication. Preserve decimals like 2.50.
    n = re.sub(r"(?<=\d)(?:\s+\.\s*|\.\s+|\s*[·⋅×*x]\s*)(?=\d)", "*", n)
    return " ".join(re.sub(r"\s*([=⊥+×*−-])\s*", r"\1", n).replace("−", "-").split())


def review(problem, step, messages):
    if not 1 <= len(problem) <= 6000:
        return None
    try:
        options = altitude_circle(canonical(textbook_text(strip_empty_image_description(problem))))
    except (ArithmeticError, ValueError):
        return None
    if not options:
        return None
    spec = next(iter(options.values()))
    # Read the bound labels and apex angle from the existing construction.
    (b,h,c), (_,k,_) = spec["right_angles"]
    a = spec["segments"][0][0]
    o = spec["circles"][0][0]
    d = math.degrees(math.atan2(abs(spec["points"][b][0]), spec["points"][a][1])) * 2
    a,b,c,h,k,o = (v.lower() for v in (a,b,c,h,k,o))
    target = 180 - 2*d
    students, replies = _history(messages)
    if _RESTART.search(normalize(step)):
        return None
    if students and _RESTART.search(normalize(students[0])):
        students.pop(0)
    if not students or students[-1] != step:
        students.append(step)
    stopping = finish_requested(step) and not finish_conditioned_on_correctness(step)

    right_h = right_k = member = reason = equal = False
    measures = {}
    expected_arcs = {b+k:d, h+c:d, k+c:180-d}
    arc_names = {name: pair for pair in expected_arcs
                 for ends in (pair, pair[::-1])
                 for name in (ends, ends[0]+o+ends[1])}
    result = calculation = False
    answer = None
    for raw in students:
        n = _notation(raw)
        if '?' in raw or re.search(r"\b(?:chua chac|gia su|neu|khong biet|de bai|can chung minh)\b", n):
            continue
        if re.search(r"\b(?:khong|sai|chua dung)\b|≠", n):
            if "sai" in n or "chua dung" in n:
                result = calculation = False
            if h+k in n or k+h in n:
                result = calculation = False
            if b+h in n or c+k in n:
                reason = equal = False
            if "thuoc" in n:
                member = False
            continue
        if re.search(rf"\b(?:{b}{h}{c}|{c}{k}{b})=(?!90(?!\d))\d", n):
            right_h = right_k = False
            continue
        # An assertion must actually name the feet and diameter or centre.
        for foot, vertex, side in ((h,b,c),(k,c,b)):
            angle = f"(?:{vertex}{foot}{side}|{side}{foot}{vertex})"
            perp = f"(?:{vertex}{foot}|{foot}{vertex})⊥(?:{a}{side}|{side}{a}|{foot}{side}|{side}{foot})"
            other = f"(?:{b}{h}{c}|{c}{k}{b}|{c}{h}{b}|{b}{k}{c})"
            checked = re.search(rf"\b(?:{perp}|{angle}(?:(?:=| va |, ){other})?=90(?![\d.,]\d|\d))", n)
            if checked:
                if foot == h:
                    right_h = True
                else:
                    right_k = True
        pair = rf"(?:{h}(?:, ?| va ){k}|{k}(?:, ?| va ){h})"
        member |= bool(re.search(
            rf"\b{pair} *(?:cung )?(?:thuoc|nam tren|∈) *(?:duong tron )?(?:\({o}\)|(?:tam {o} )?duong kinh {b}{c}\b)", n))
        # Equality of corresponding chords, or symmetry of the isosceles triangle.
        chords = rf"(?:{b}{h}={c}{k}|{c}{k}={b}{h})"
        reason |= bool(re.search(
            rf"\b(?:doi xung|tam giac {a}{b}{c} can tai {a}|duong cao .*?=nhau|"
            rf"{a}{b}{h}={a}{c}{k}|{b}{h}{c}={c}{k}{b})\b", n))
        if "day" in n and re.search(rf"(?<!cung )\b{chords}\b", n):
            reason = True
        for first, second in ((b+h,c+k), (c+k,b+h)):
            equal |= bool(re.search(
                rf"\bcung {first}(?:=(?:cung )?{second}| va (?:cung )?{second}=nhau)\b", n))

        # The two outer arcs have measure d, the long arc KC measures 180-d.
        for name, value in re.findall(r"(?<![-+*])\b([a-z]{2,3})=(\d+(?:[.,]\d+)?)", n):
            if name in arc_names:
                pair = arc_names[name]
                x = float(value.replace(",", "."))
                measures[pair] = math.isclose(x, expected_arcs[pair])
        arc = rf"(?:{h}{k}|{k}{h}|{k}{o}{h}|{h}{o}{k})"
        # This problem asks for just one numerical arc. Bind only a
        # standalone unnamed answer, never a different explicitly named arc.
        shorthand = re.fullmatch(r"(?:c[.)] *)?cung=([0-9.,=*\-]+)", n)
        if shorthand:
            n = k+h+"="+shorthand[1]
        for m in re.finditer(rf"\b{arc}(?:=| co=)([a-z0-9.,=*×-]+)", n):
            expr = m[1].replace("×","*")
            num = r"\d+(?:[.,]\d+)?"
            expr = re.split(r"[ .!?](?!\d)|,(?!\d)",expr)[0].replace(",",".")
            rhs = expr.split("=")
            result = calculation = False
            answer = None
            if not re.fullmatch(num, rhs[-1]):
                continue
            answer = float(rhs[-1])
            result = math.isclose(answer,target)
            for formula in rhs[:-1]:
                # Each equality in the chain must hold.
                if formula in (k+c+"-"+h+c, k+o+c+"-"+h+o+c):
                    calculation = measures.get(k+c) and measures.get(h+c)
                elif formula in ("180-"+b+k+"-"+h+c,"180-"+b+o+k+"-"+h+o+c):
                    calculation = measures.get(b+k) and measures.get(h+c)
                elif re.fullmatch(r"2[*]"+num, formula):
                    calculation = math.isclose(float(formula[2:]),target/2)
                elif re.fullmatch(num+r"[*]2", formula):
                    calculation = math.isclose(float(formula[:-2]),target/2)
                elif re.fullmatch(num+"-"+num, formula):
                    x,y = map(float,formula.split("-"))
                    calculation = math.isclose(x,180-d) and math.isclose(y,d)
                elif re.fullmatch("180-"+num+"-"+num, formula):
                    calculation = all(math.isclose(float(v),d) for v in formula.split("-")[1:])
                elif re.fullmatch(r"180-2[*x]"+num, formula):
                    calculation = math.isclose(float(formula[6:]),d)
                else:
                    calculation = False
                if not calculation:
                    result = False
                    break
    small_b, small_c, large = (measures.get(pair, False) for pair in (b+k,h+c,k+c))
    parts = (right_h and right_k and member, equal and (reason or (small_b and small_c)),
             all(measures.values()) and result and (calculation or (small_c and (small_b or large))))
    if all(parts) and "?" not in step:
        return ("✅ Chúc mừng em đã hoàn thành bài học! Các ý a, b và c đều đã được đối chiếu. "
                f"Số đo cung nhỏ {k.upper()}{h.upper()} là {target:g}°. Chọn Đổi đề để học bài tiếp theo.", True)
    if all(parts) or stopping or ("?" in step and not finish_requested(step)):
        return None
    if not (finish_requested(step) or answer is not None or equal or member):
        return None
    missing = parts.index(False)
    hints = (
        (f"Ý a còn thiếu căn cứ. Em hãy chỉ ra hai góc vuông tại {h.upper()} và {k.upper()} rồi liên hệ với đường tròn đường kính {b.upper()}{c.upper()}.",
         "Ý a cần nối tính chất hai đường cao với dấu hiệu nhận biết điểm thuộc đường tròn đường kính đã cho."),
        ("Ý b cần giải thích vì sao hai cung bằng nhau. Em có thể so sánh hai dây tương ứng.",
         "Ở ý b, hãy dùng tính đối xứng của tam giác cân để giải thích quan hệ giữa hai cung."),
        (f"Ở ý c, em hãy kiểm tra lại phép tính cung nhỏ {k.upper()}{h.upper()} dựa vào tổng số đo các cung trên nửa đường tròn.",
         "Ý c cần có phép tính kèm kết quả. Em có thể lấy số đo cung lớn hơn trừ đi phần cung đã biết."),
    )[missing]
    prefix = "Chưa thể xác nhận hoàn thành. " if finish_requested(step) else ""
    if parts[2] and missing < 2:
        prefix += f"Phép tính cung nhỏ {k.upper()}{h.upper()} bằng {target:g}° là đúng. "
    for hint in hints:
        if not any(hint in r for r in replies):
            return prefix + hint, False
    return f"Mình đang giữ các bước đã kiểm chứng. Ý {'abc'[missing]} còn thiếu căn cứ để xác nhận toàn bài.", False
