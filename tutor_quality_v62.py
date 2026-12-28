"""Bounded deterministic tutoring for independently verified V6.1 geometry.

Only explicit, supported task clauses are admitted. The figure's computed
coordinates and expected answer are private verifier inputs, not learner
evidence. An answer check is never proof completion. Legacy task policies
and real Gemini safety gates remain active for other inputs.
"""
import math
import re
from fractions import Fraction
from geometry_diagram_v57 import _diagram_text
from geometry_extended_v61 import clauses, parse_extended_geometry, circle_relation
from geometry_plan_v61 import GeometryPlanError

def fnum(x):
    return Fraction(str(x))

def task_from_geometry(problem,step,model):
    try:
        given,goals=clauses(problem)
        if not given or not goals:return None
        spec=parse_extended_geometry(problem)
    except GeometryPlanError:
        return None
    if spec is None or spec.get("review_required",True):return None
    markers=list(re.finditer(r"(?<!\S)([a-f])\)\s*",problem))
    part=None
    switched=False
    if len(goals)>1:
        if len(markers)!=len(goals) or [m[1] for m in markers]!=list("abcdef"[:len(markers)]):
            return None
        old=(model or {}).get("v62_active_part","a")
        if old not in [m[1] for m in markers]:old="a"
        m=re.fullmatch(r"(?:em\s+)?(?:lam|chuyen sang|tiep tuc)\s+cau\s+([a-f])",_diagram_text(step).strip(" .!?"))
        part=m[1] if m else old
        if part not in [m[1] for m in markers]:return None
        switched=bool(m)
        goal=goals[ord(part)-97]
    else:goal=goals[0]
    o=spec["center"];R=spec["R"];pts=spec["points"]
    task=dict(part=part,switched=switched,center=o,R=R)
    if goal.startswith("xac dinh vi tri") and "cua diem " in goal:
        p=next((n for n in pts if n!=o),None)
        if p is None or (o,p)==("O","M"):return None
        d=math.dist(pts[o],pts[p])
        task.update(lesson="b13",kind="point",point=p,d=d,
            expected="trong" if d<R else "ngoai" if d>R else "tren",
            quantity=o+p,subject=f"điểm {p}")
    elif goal.startswith("xac dinh vi tri tuong doi cua duong thang ") and spec.get("display_lines"):
        if o=="O":return None
        line=re.search(r"duong thang ([a-z]) va",goal)[1]
        d=abs(spec["display_lines"][0][0][1])
        task.update(lesson="b16",kind="line",d=d,quantity=f"khoảng cách từ {o} đến {line}",subject=f"đường thẳng {line}",
            expected="cat" if d<R else "khong" if d>R else "tiep")
    elif goal=="xac dinh vi tri tuong doi cua hai duong tron" and len(spec.get("circles",[]))==2:
        (a,R),(b,r)=spec["circles"]
        if a==b:return None
        d=math.dist(pts[a],pts[b])
        task.update(lesson="b17",kind="circles",R=R,r=r,d=d,quantity=a+b,centers={a.lower(),b.lower()},subject="hai đường tròn",
            expected=circle_relation(R,r,d))
    elif spec.get("annulus") and goal.startswith("tinh dien tich hinh vanh khuyen"):
        R,r=spec["annulus"]
        task.update(lesson="b15",kind="annulus",R=R,r=r,quantity="diện tích hình vành khuyên",expected=fnum(R)**2-fnum(r)**2,unit="cm2")
    elif spec.get("central_angles") or spec.get("major_arcs"):
        entries=spec["central_angles"]+spec["major_arcs"]
        if len(entries)!=1:return None
        a,_,b,deg=entries[0]
        # Keep established O-centered single-goal lesson policies unless
        # the task is a complementary/semicircle extension.
        target=fnum(deg)
        req="lon" if "cung lon" in goal else "nho" if "cung nho" in goal else None
        if (req=="lon" and deg<180) or (req=="nho" and deg>180):target=360-fnum(deg)
        if o=="O" and target==deg and deg!=180 and len(goals)==1:return None
        if goal.startswith("tinh so do cung"):
            task.update(lesson="b14",kind="arc_degree",expected=fnum(target),unit="degree",quantity="số đo cung cần tìm")
        elif goal.startswith("tinh do dai cung"):
            task.update(lesson="b15",kind="arc_length",expected=fnum(R)*fnum(target)/180,unit="cm",quantity="độ dài cung")
        elif goal.startswith("tinh dien tich hinh quat"):
            task.update(lesson="b15",kind="sector",expected=fnum(R)**2*fnum(target)/360,unit="cm2",quantity="diện tích hình quạt")
        else:return None
        task.update(deg=deg,target=target,pair=a+b)
    else:return None
    return task

def read_claim(task,step):
    """Read only a single unambiguous CURRENT claim, never negated alternatives."""
    n=_diagram_text(step).strip(" .!?")
    n=re.sub(r"^(?:em\s+)?(?:da\s+)?(?:ket luan|nghi|cho rang)\s*(?::\s*)?","",n)
    n=re.sub(r"[.,;]?\s*(?:thay co|thay|co|gia su)\s+kiem tra(?: giup em)?(?: co dung khong)?\s*$","",n)
    n=re.sub(r"\s+(?:dung khong|co dung khong)(?: a)?$","",n).strip(" .?,")
    kind=task["kind"]
    if task.get("allow_count"):
        m=re.fullmatch(r"(?:(?:co|chung)\s+)?(0|1|2|khong|mot|hai)\s+diem\s+chung",n)
        if m:
            return "count:"+str({"khong":0,"mot":1,"hai":2}.get(m[1],m[1]))
        if n in ("khong co diem chung","khong giao nhau"):
            return "count:0"
    if kind=="point":
        p=task["point"].lower();o=task["center"].lower()
        m=re.fullmatch(r"(?:diem\s+)?"+p+r"\s+(?:nam\s+)?(?:ben\s+)?(trong|ngoai|tren|thuoc)\s+duong tron(?:\s*\("+o+r"\))?",n)
        return ("tren" if m[1]=="thuoc" else m[1]) if m else None
    if kind=="line":
        prefix=r"(?:duong thang\s+"+task["subject"][-1]+r"\s+)"
        m=re.fullmatch(prefix+r"(cat(?: nhau)?|tiep xuc|khong giao nhau)(?:\s+voi)?(?:\s+duong tron(?:\s*\("+task["center"].lower()+r"\))?)?(?:\s+tai\s+(?:hai|2|mot|1)\s+diem(?: phan biet)?)?",n)
        if not m:return None
        count=re.search(r"tai\s+(hai|2|mot|1)\s+diem",n)
        if count and ((m[1].startswith("cat") and count[1] not in ("hai","2")) or (m[1]=="tiep xuc" and count[1] not in ("mot","1")) or m[1]=="khong giao nhau"):return None
        return "cat" if m[1].startswith("cat") else "tiep" if m[1]=="tiep xuc" else "khong"
    if kind=="circles":
        m=re.fullmatch(r"hai duong tron(?:\s*\([a-z]\)\s+va\s+\([a-z]\))?\s+(cat nhau(?: tai (?:hai|2) diem(?: phan biet)?)?|tiep xuc ngoai|tiep xuc trong|ngoai nhau|nam ngoai nhau|dung nhau|nam trong nhau|khong giao nhau)",n)
        if not m:return None
        labels=re.findall(r"\(([a-z])\)",n)
        if labels and set(labels)!=task["centers"]:return None
        return {"tiep xuc ngoai":"external","tiep xuc trong":"internal","ngoai nhau":"separate","nam ngoai nhau":"separate","dung nhau":"contained","nam trong nhau":"contained","khong giao nhau":"disjoint"}.get(m[1],"intersect")
    # Require explicit final scalar, not an expression fragment. Do not
    # compute arbitrary expressions or silently interpret approximate decimals.
    # "S = 9π cm²", "l = 4π cm", "số đo cung lớn AB = 260°".
    raw=n.replace("²","2").replace("^2","2").replace("π","pi")
    if kind=="arc_degree":
        head=r"(?:(?:so do cung(?: nho| lon)?(?: [a-z]{2})?)\s*(?:=|la|bang)\s*)?"
    elif kind=="arc_length":
        head=r"(?:(?:l|do dai cung(?: nho| lon)?(?: [a-z]{2})?)\s*(?:=|la|bang)\s*)?"
    elif kind=="sector":
        head=r"(?:(?:s|dien tich hinh quat(?: tron)?)\s*(?:=|la|bang)\s*)?"
    elif kind=="tangent_length":
        head=r"(?:(?:ma|am|do dai ma)\s*(?:=|la|bang)\s*)?"
    else:
        head=r"(?:(?:s|dien tich hinh vanh khuyen)\s*(?:=|la|bang)\s*)?"
    named=re.search(r"(?:so do|do dai)\s+cung(?:\s+(nho|lon))?(?:\s+([a-z]{2}))?\s*(?:=|la|bang)",raw)
    if named:
        if named[2] and set(named[2].upper())!=set(task.get("pair","")):return None
        if named[1] and (task["target"]==180 or (named[1]=="lon")!=(task["target"]>180)):return None
    m=re.fullmatch(head+r"(\d+(?:[.,]\d+)?)(?:\s*/\s*(\d+))?\s*(pi)?\s*(cm2|cm|°|do)?",raw)
    if not m:return None
    try:
        value=Fraction(m[1].replace(",","."))/int(m[2] or 1)
    except (ValueError,ZeroDivisionError):return None
    unit="degree" if m[4] in ("°","do") else m[4]
    return (value,bool(m[3]),unit)

def compare_claim(task,claim):
    if claim is None:return None
    if task["kind"] in ("point","line","circles"):
        if task.get("allow_count") and isinstance(claim,str) and claim.startswith("count:"):
            expected={"cat":2,"tiep":1,"khong":0,"intersect":2,"external":1,"internal":1,"separate":0,"contained":0}.get(task["expected"])
            return int(claim.split(":")[1])==expected
        if claim=="disjoint":return None # not specific enough for B17
        return claim==task["expected"]
    value,pi,unit=claim
    if unit is None:return "unit_missing"
    if unit!=task["unit"]:return "unit_wrong"
    if pi!=(unit!="degree" and task["kind"]!="tangent_length"):return None # numeric approximations require a separate verifier
    return value==task["expected"]

def prompts(task):
    k=task["kind"];o=task["center"];q=task["quantity"]
    if k=="point":
        return (f"Em hãy xác định khoảng cách {q} và bán kính đường tròn ({o})?",
                f"Em hãy so sánh {q} với bán kính R?",f"Em dựa vào dấu so sánh giữa {q} và R để giải thích vị trí {task['subject']} như thế nào?")
    if k=="line":
        return (f"Em hãy xác định {q} theo đề?",f"Em hãy so sánh {q} với bán kính R?",f"Em hãy nêu điều kiện về khoảng cách và bán kính tương ứng với kết luận của em?")
    if k=="circles":
        return (f"Em hãy xác định hai bán kính và khoảng cách {q}?",f"Em thử so sánh {q} với tổng và hiệu hai bán kính?",f"Em sẽ viết hệ thức giữa {q}, tổng và hiệu hai bán kính như thế nào?")
    if k=="arc_degree":
        return (f"Em hãy xác định số đo cung đã cho trên hình?", "Hai cung chung hai đầu mút có tổng số đo bằng bao nhiêu?", "Em sẽ viết phép tính số đo cung cần tìm như thế nào?")
    if k=="annulus":
        return ("Để tính diện tích hình vành khuyên, em hãy xác định bán kính ngoài và bán kính trong?", "Em thử viết hiệu diện tích hai hình tròn?", "Em sẽ trình bày công thức diện tích hình vành khuyên như thế nào?")
    if k in ("arc_length","sector"):
        start=("Em hãy xác định số đo cung ứng với hình quạt cần tính diện tích?" if k=="sector" else "Em hãy xác định số đo của cung cần tính độ dài?")
        if task["target"]!=task["deg"]:
            reason="Em cần tính số đo cung còn lại từ số đo cung đã cho bằng quan hệ nào?"
        else:
            reason=("Cung cần tính chiếm phần nào của chu vi đường tròn?" if k=="arc_length" else "Hình quạt cần tính chiếm phần nào của diện tích hình tròn?")
        return (start,reason,f"Em sẽ viết công thức tính {q} như thế nào?")
    if k=="tangent_length":
        return ("Đề đã cho MA là tiếp tuyến. Bán kính OA tạo góc nào với MA?",
                "Trong tam giác OAM, em chọn cạnh huyền nào?",
                "Em hãy viết hệ thức Pythagore để tính MA?")
    raise ValueError("unknown task")

def verified_geometry_hint(problem,step,messages,state,model=None):
    task=task_from_geometry(problem,step,model)
    if task is None:
        from tutor_chapter_v_hotfix import repair_task
        task=repair_task(problem)
    if task is None:return None
    stage="exploring" if task["switched"] else state.get("stage","exploring")
    claim=read_claim(task,step)
    checked=compare_claim(task,claim)
    identify,reason,write=prompts(task)
    n=_diagram_text(step)
    history=[_diagram_text(m.get("text","")) for m in messages if m.get("role")=="assistant"][-12:]
    if task["switched"]:history=[]
    result_verified=checked is True
    from tutor_chapter_v_hotfix import bounded_evidence, method_hint
    completed,reason_verified=bounded_evidence(task,step,messages,read_claim,compare_claim)
    if completed:
        return dict(lesson=task["lesson"],part=task["part"],
                    reply="Em đã nêu kết quả đúng và căn cứ toán học phù hợp với dữ kiện. Bài giải đã hoàn thành; mình kết thúc hướng dẫn tại đây.",
                    diagnostic="Đã đối chiếu kết quả và căn cứ từ lượt học sinh",result_verified=True,completed=True,
                    state={"stage":"concluded","stage_label":"T2 – Kiểm chứng kết luận","conclusion_verified":True})
    if checked is False:
        reply="Kết quả em vừa nêu chưa phù hợp với dữ kiện. "+reason
    elif checked=="unit_missing" or checked=="unit_wrong":
        reply="Em cần kiểm tra đơn vị của kết quả vừa viết. "+f"Đại lượng {task['quantity']} có đơn vị nào?"
    elif checked is True:
        reply="Kết quả em vừa nêu đúng với dữ kiện, nhưng mình chưa xác nhận đầy đủ lời giải. "+write
        if stage!="writing":stage="concluded"
    elif stage=="writing":
        reply=("Em hãy tự viết câu tiếp theo, nêu căn cứ của bước vừa làm. "+write
               if re.search(r"\b(?:ta co|theo de bai)\b",n) else
               "Em hãy tự viết một câu của lời giải, gia sư sẽ góp ý. "+write)
    elif stage=="concluded":
        reply="Mình chưa đủ căn cứ để kiểm chứng kết luận em muốn nêu. "+write
    else:
        # When the initial prompt has already been asked or the student
        # explicitly states numerical givens, change to the next operation.
        has_numbers=bool(re.search(r"(?<!\w)(?:[a-z]{1,2})\s*=\s*\d",n))
        if task["switched"] or has_numbers or any(_diagram_text(identify) in h for h in history):
            reply=reason
        else:reply=identify
        if any(_diagram_text(reply) in h for h in history):
            reply=write
    # Repeated questions in the old deterministic path never reached the
    # shared anti-loop logic. After a repeated prompt, provide the actual
    # method (not the final answer); if already given, invite one concrete
    # learner step instead of cycling back to the same question.
    normalized=_diagram_text(reply)
    if any(normalized==h for h in history):
        alternate=method_hint(task)
        if any(_diagram_text(alternate)==h for h in history):
            alternate="Mình chưa đủ căn cứ xác nhận toàn bộ lời giải. Em viết riêng phép tính hoặc lập luận còn thiếu để mình kiểm tra; không cần làm lại bước trước."
        if _diagram_text(alternate) in history:
            from tutor_chapter_v_hotfix import scaffold_pause
            options = []
            if checked is True:
                options = [
                    "Mình đã ghi nhận đáp số đúng. Em hãy bổ sung một dòng bắt đầu bằng “Vì…”.",
                    "Em thử giải thích cho một bạn cùng lớp cách đi từ dữ kiện đến đáp số ấy nhé.",
                ]
            elif stage == "writing":
                options = [
                    "Em thử viết riêng dòng đầu tiên bằng lời của mình. Chưa cần viết kết luận.",
                    "Nếu khó bắt đầu, em thử điền hai chỗ trống trong câu “Từ …, em suy ra …”.",
                ]
            alternate = next((p for p in options if _diagram_text(p) not in history),
                             scaffold_pause(history))
        reply=alternate
    if claim is not None and stage!="writing" and not task["switched"]:stage="concluded"
    return dict(lesson=task["lesson"],part=task["part"],reply=reply,
        diagnostic="Kiểm chứng kết quả hiện tại" if claim is not None else "Gợi mở theo đối tượng đã kiểm chứng",
        result_verified=result_verified,
        state={"stage":stage,"stage_label":{"exploring":"T1 – Tìm hướng giải","concluded":"T2 – Kiểm chứng kết luận","writing":"T3 – Hỗ trợ trình bày"}[stage],
        "conclusion_verified":False})
