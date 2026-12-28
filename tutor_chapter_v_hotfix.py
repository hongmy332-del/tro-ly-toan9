"""Bounded dialogue repair for the established Chapter V practice tasks.

Only exact stored exercise wording (or independently verified V6.2 tasks) is
used, never the teacher answer. Numerical verifiers require current learner
work; hints and assistant messages are not proof evidence.
"""
from fractions import Fraction
import math
import re
from geometry_diagram_v57 import _diagram_text, _two_circle_measurements
from circle_curriculum import EXERCISES


def exercise(problem):
    n=_diagram_text(problem).strip(" .!?")
    return next((e for e in EXERCISES if _diagram_text(e["problem"]).strip(" .!?")==n),None)


def repair_task(problem):
    """Admit only exact, single-goal calculations already in the 40 exercises."""
    e=exercise(problem)
    if not e:return None
    ident=e["id"]
    from geometry_chapter_v_hotfix import chapter_v_options
    from geometry_extended_v61 import circle_relation
    options=chapter_v_options(problem)
    spec=next(iter(options.values()),None)
    task=dict(part=None,switched=False,lesson=e["lesson"])
    f=lambda x:Fraction(str(x))
    if ident in {"13-02","13-08"}:
        o=spec["center"];p="A" if ident=="13-02" else "M"
        R=spec["R"];d=math.dist(spec["points"][o],spec["points"][p]);q=o+p
        return dict(task,kind="point",center=o,R=R,d=d,point=p,quantity=q,subject=f"điểm {p}",expected="trong" if d<R else "ngoai" if d>R else "tren")
    if ident in {"14-01","14-02"}:
        a,o,b,deg=spec["central_angles"][0]
        target=f(deg) if ident=="14-01" else 360-f(deg)
        return dict(task,center=o,R=spec["R"],kind="arc_degree",expected=target,unit="degree",quantity="số đo cung cần tìm",deg=deg,target=target,pair=a+b)
    if ident in {"15-01","15-02","15-03","15-04","15-07"}:
        a,o,b,deg=spec["central_angles"][0];R=f(spec["R"])
        sector=ident in {"15-02","15-04"}
        return dict(task,center=o,R=R,kind="sector" if sector else "arc_length",deg=deg,target=f(deg),pair=a+b,
                    expected=(R*R*f(deg)/360 if sector else R*f(deg)/180),unit="cm2" if sector else "cm",quantity="diện tích hình quạt" if sector else "độ dài cung")
    if ident in {"15-05","15-08"}:
        if spec:R,r=spec["annulus"]
        else:R,r,_=_two_circle_measurements(problem)
        return dict(task,center="O",R=R,r=r,kind="annulus",expected=f(R)**2-f(r)**2,unit="cm2",quantity="diện tích hình vành khuyên")
    if ident in {"16-01","16-02","16-03"}:
        R=spec["R"];d=abs(spec["display_lines"][0][0][1]);name={"16-01":"a","16-02":"b","16-03":"m"}[ident]
        return dict(task,center="O",R=R,d=d,kind="line",expected="cat" if d<R else "tiep" if d==R else "khong",quantity=f"khoảng cách từ O đến {name}",subject=f"đường thẳng {name}",allow_count=ident!="16-02")
    if ident in {"17-01","17-02","17-03","17-04","17-05"}:
        R,r,d=_two_circle_measurements(problem)
        return dict(task,center="O",R=R,r=r,d=d,kind="circles",expected=circle_relation(R,r,d),quantity="d",subject="hai đường tròn",centers={"o","p"},allow_count=ident in {"17-02","17-04","17-05"})
    if ident=="16-06":
        R=spec["R"];d=math.dist(spec["points"]["O"],spec["points"]["M"])
        return dict(task,center="O",R=R,d=d,kind="tangent_length",expected=f(math.sqrt(d*d-R*R)),unit="cm",quantity="độ dài MA")
    return None


def _compact(text):
    return re.sub(r"\s+", "", _diagram_text(text).replace("−","-").replace("²","^2").replace("×","*").replace("·","*").replace("π","pi").replace("°",""))


def proof_check(task, text):
    """True/False only for a narrow, explicit mathematical relation; else None."""
    n=_compact(text).strip(".,;!")
    k=task["kind"]
    R=task["R"]
    if k in ("point","line"):
        d=task["d"]
        want="<" if d<R else ">" if d>R else "="
        names=(task["quantity"].lower(),task["quantity"][::-1].lower()) if k=="point" else ("h","d")
        m=re.fullmatch(r"(?:"+"|".join(map(re.escape,names))+r")([<>=])r",n)
        if m:return m[1]==want
        # Exact two numeric alternatives, with optional matching cm units.
        m=re.fullmatch(r"(\d+(?:[.,]\d+)?)(?:cm)?([<>=])(\d+(?:[.,]\d+)?)(?:cm)?",n)
        if m:
            a,b=Fraction(m[1].replace(",",".")),Fraction(m[3].replace(",","."))
            if (a,b)==(Fraction(str(d)),Fraction(str(R))):return m[2]==want
        return None
    if k=="circles":
        # Strict condition check; ordering or abbreviated text is never guessed.
        conditions={"intersect":"|r-r|<d<r+r","external":"d=r+r","internal":"d=|r-r|","separate":"d>r+r","contained":"d<|r-r|"}
        # Lower-cased R/r is ambiguous unless the original expression uses
        # both symbols. Preserve mathematical distinctions in the raw text.
        raw=re.sub(r"\s+","",text.replace("−","-")).strip(".;!")
        if "R" in raw and "r" in raw and n in conditions.values():
            return n==conditions.get(task["expected"])
        # Numeric inequalities for the crossing condition.
        if task["expected"]=="intersect":
            m=re.fullmatch(r"(\d+(?:[.,]\d+)?)<(\d+(?:[.,]\d+)?)<(\d+(?:[.,]\d+)?)",n)
            if m:
                vals=tuple(Fraction(x.replace(",",".")) for x in m.groups());R,r,d=(Fraction(str(task[k])) for k in ("R","r","d"));return vals==(abs(R-r),d,R+r)
        return None
    if k=="arc_degree":
        # Verify the actual complement calculation. A standalone angle claim
        # is not evidence that the learner has justified the relation.
        m=re.fullmatch(r"360-(\d+(?:[.,]\d+)?)=(\d+(?:[.,]\d+)?)",n)
        if m and task["target"]!=Fraction(str(task["deg"])):
            return Fraction(m[1].replace(",","."))==Fraction(str(task["deg"])) and Fraction(m[2].replace(",","."))==task["expected"]
        if n=="sodocungnho=sodogocotam":
            return task["target"]==Fraction(str(task["deg"]))
        return None
    if k in ("arc_length","sector") and task["target"]!=Fraction(str(task["deg"])):
        return None  # complementary-arc work needs an additional proof step
    if k=="arc_length":
        if n in ("l=pirn/180","l=pi*r*n/180", "l=2pir*n/360", "l=2*pi*r*n/360"):
            return True
    elif k=="sector":
        if n in ("s=pir^2n/360","s=pi*r^2*n/360","s=pir^2*n/360","s=pi*r^2n/360"):
            return True
    elif k=="annulus":
        raw=re.sub(r"\s+","",text.replace("−","-").replace("²","^2").replace("π","pi").replace("×","*"))
        if raw.lower().startswith("s=") and raw[2:] in ("pi(R^2-r^2)","pi*(R^2-r^2)","piR^2-pir^2","pi*R^2-pi*r^2"):
            return True
    elif k=="tangent_length":
        if n in ("ma^2=om^2-oa^2","am^2=mo^2-ao^2","ma^2=mo^2-ao^2"):
            return True
    return None


def method_hint(task):
    k=task["kind"]
    if k=="point":return f"Dùng định nghĩa đường tròn: so sánh khoảng cách {task['quantity']} với R. Em viết dấu so sánh giữa hai đại lượng đó nhé?"
    if k=="line":return "Hãy dùng khoảng cách từ tâm đến đường thẳng, không phải độ dài một đoạn xiên. Em viết dấu so sánh giữa khoảng cách ấy và bán kính nhé?"
    if k=="circles":return "Xét cả hai mốc |R−r| và R+r; chỉ so sánh với một mốc có thể chưa đủ. Em hãy viết hệ thức giữa d và các mốc theo đề?"
    if k=="arc_degree":return "Số đo cung nhỏ bằng số đo góc ở tâm; hai cung chung hai đầu mút có tổng 360°. Em viết phép tính phù hợp với cung được hỏi nhé?"
    if k=="arc_length":return "Độ dài cung bằng chu vi nhân với phần góc n/360. Em viết biểu thức với R và n của đề nhé?"
    if k=="sector":return "Diện tích hình quạt bằng diện tích hình tròn nhân với n/360. Em viết công thức có đủ bán kính và góc nhé?"
    if k=="annulus":return "Diện tích vành khuyên là hiệu diện tích hai hình tròn, không phải bình phương hiệu bán kính. Em viết biểu thức theo hai bán kính nhé?"
    if k=="tangent_length":return "Đề đã cho tiếp tuyến; bán kính tại tiếp điểm vuông góc với tiếp tuyến. Em hãy viết hệ thức Pythagore trong tam giác OAM?"
    return "Em hãy viết riêng một bước lập luận để mình đối chiếu."


def bounded_evidence(task, step, messages, read_claim, compare_claim):
    """Track independent exact answer and reason; do not count teacher text.

    The current turn must add verified evidence, with no current conflict.
    Never close a multi-part task or promote an uncertain/questioning turn.
    """
    if task.get("part") or task.get("switched"):
        return False,False
    texts=[m.get("text","") for m in messages if m.get("role") in ("student","user")]
    if not texts or texts[-1]!=step:texts.append(step)
    result=reason=False;current_good=False
    for i,text in enumerate(texts):
        n=_diagram_text(text)
        current=i==len(texts)-1
        if re.search(r"\b(?:bat dau lai|lam lai|giai lai|tim lai huong giai|doi bai|sai|khong chac|chua chac)\b",n):
            result=reason=False
            if current:return False,False
            continue
        if "?" in n:
            if current:return False,False
            continue
        # Split only statement boundaries, not decimal punctuation.
        clauses=re.split(r";|[.!]\s+|\n+",text.strip())
        for clause in clauses:
            x=re.sub(r"^(?:vi|do do|vay|suy ra|theo de bai|theo cong thuc|ta co|em ket luan|nen)\s*[: ,]?\s*","",_diagram_text(clause)).strip()
            checked=compare_claim(task,read_claim(task,x))
            # Proof checker keeps R/r case. Try the original clause (not the
            # accent-folded copy); no inference from vague words or keywords.
            proved=proof_check(task,clause.strip())
            if checked is False or checked in ("unit_wrong","unit_missing"):
                result=False
                if current:return False,False
            elif checked is True:
                result=True;current_good=current_good or current
            if checked is None and proved is None and re.search(r"[=<>]",clause):
                # Unrecognized equations may conflict with earlier evidence.
                # Keep the gate conservative rather than certifying the work.
                reason=False
                if current:return False,False
            if proved is False:
                reason=False
                if current:return False,False
            elif proved is True:
                reason=True;current_good=current_good or current
    return result and reason and current_good,reason


def recent_prompts(messages):
    """Repeated pause notices must not evict the actual questions."""
    seen = {}
    for message in reversed(messages):
        if message.get("role") == "assistant":
            seen[_diagram_text(message.get("text", ""))] = None
            if len(seen) == 12:
                break
    return list(seen)


def exercise_hint(problem, step, messages, original):
    """Restore approved exercise-specific hints lost to the generic fallback.

    Only when the learner is stuck; never override a verified error, proof,
    completion or an answer to a concrete question. Do not expose answer keys.
    """
    e=exercise(problem)
    if not e or not re.search(r"\b(?:chua hieu|chua biet|khong biet|khong hieu|bi tac|goi y|goi mo)\b",_diagram_text(step)):
        return original
    history = recent_prompts(messages)
    # Compare the actual question sent, not the teacher's entire multi-part hint.
    for hint in e["hints"][:2]:
        for part in re.split(r"(?<=\?)\s+", hint.strip()):
            if part and not any(_diagram_text(part) in h for h in history):
                return part
    # Use a smaller step before asking the learner to write independently.
    if e["id"] in _SMALL_STEP:
        prompt = _SMALL_STEP[e["id"]]
        if _diagram_text(prompt) not in history:
            return prompt
    return scaffold_pause(history)


_SMALL_STEP = {
    "13-01": "Em đi từ O đến M được 3 cm. Để tới đường tròn trên cùng tia, em còn phải đi thêm không?",
    "13-03": "Tưởng tượng một đường kính được chia tại tâm. Mỗi phần dài bao nhiêu?",
    "13-04": "Trên tia OA, em đánh dấu điểm cách O đúng 3 cm. A nằm trước hay sau điểm ấy?",
    "13-05": "O là trung điểm của AB. Em so sánh OB với OA được không?",
    "13-06": "Khi gấp hình theo d, tâm O có đổi chỗ không?",
    "13-07": "Tô phần bên trong đường tròn. P có nằm trong phần em tô không?",
    "14-03": "Trong hai tam giác vuông đó, cạnh nào là cạnh chung?",
    "14-04": "Trong tam giác vuông OHA, cạnh nào là bán kính và cũng là cạnh huyền?",
    "14-05": "Nếu dây đi qua O, nó gồm mấy đoạn dài bằng bán kính?",
    "14-06": "Thử dịch dây về phía tâm. Dây ở vị trí nào thì dài nhất?",
    "14-07": "Nối O với M và N. Hai tam giác OMK và ONK có những cặp cạnh nào bằng nhau?",
    "14-08": "Ghép hai cung MN lại được một vòng. Tổng số đo của chúng bằng bao nhiêu độ?",
    "15-06": "Trước hết em viết tỉ số giữa độ dài cung 2π và chu vi đường tròn được không?",
    "16-04": "Hạ đường vuông góc từ O xuống d. Chân đường vuông góc trùng với điểm nào?",
    "16-05": "Nếu gấp hình theo OM thì hai tiếp điểm nào sẽ trùng nhau?",
    "16-07": "Gọi H là tiếp điểm trên t. Đoạn OH có vai trò gì trong đường tròn?",
    "16-08": "Thử cho a đi qua tâm. Khi đó khoảng cách từ tâm đến a bằng bao nhiêu?",
    "17-06": "Một điểm chung sẽ phải cách cùng một tâm những khoảng nào?",
    "17-07": "Ở mốc d bằng tổng hai bán kính, hai đường tròn có mấy điểm chung?",
    "17-08": "Thử hai đường tròn đồng tâm khác bán kính. Chúng có thỏa bất đẳng thức đã cho không?",
}


def scaffold_pause(history):
    """Leave the session open without asking the same question again."""
    for prompt in (
        "Em đang vướng ở cách đọc đề hay ở bước áp dụng tính chất? Chỉ cần chọn một ý.",
        "Em có thể chép lại đúng một cụm từ hoặc ký hiệu em chưa hiểu để mình giải thích.",
        "Thử viết một dòng bắt đầu bằng “Theo đề, em biết…” rồi dừng ở chỗ em còn phân vân.",
        "Em có thể gửi phần nháp đang làm, kể cả khi chưa chắc đúng.",
    ):
        if _diagram_text(prompt) not in history:
            return prompt
    return "Mình tạm dừng gợi ý ở đây. Khi sẵn sàng, em gửi bước đang vướng để học tiếp nhé."
