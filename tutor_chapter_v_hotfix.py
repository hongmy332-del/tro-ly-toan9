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


def exercise_hint(problem, step, messages, original):
    """Restore approved exercise-specific hints lost to the generic fallback.

    Only when the learner is stuck; never override a verified error, proof,
    completion or an answer to a concrete question. Do not expose answer keys.
    """
    e=exercise(problem)
    if not e or not re.search(r"\b(?:chua hieu|chua biet|khong biet|khong hieu|bi tac|goi y|goi mo)\b",_diagram_text(step)):
        return original
    history=[_diagram_text(m.get("text","")) for m in messages if m.get("role")=="assistant"][-12:]
    for hint in e["hints"][:2]:
        if _diagram_text(hint) not in history and not any(_diagram_text(hint) in h for h in history):
            # The approved teacher hints sometimes contain two questions;
            # keep only the first actionable question per turn.
            return hint.split("?",1)[0]+"?" if "?" in hint else hint
    # No unvalidated conclusion and no cycling through the same question.
    return "Mình đã gợi hai bước theo đúng đề. Em có thể viết riêng dữ kiện hoặc phép tính em còn vướng; mình sẽ kiểm tra bước đó, không bắt em làm lại từ đầu."
