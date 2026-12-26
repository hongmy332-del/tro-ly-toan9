"""Conservative non-repetition repair for the approved existing practice bank.

No AI grades; no answer extraction from the teacher solution. Only clear
student assertions with checked numerical/relational evidence can close a
lesson. Unrecognized prose, uncertain questions, and proof tasks still use
the established tutors. Prior assistant text is never evidence.
"""
import re
import unicodedata
from fractions import Fraction
from circle_curriculum import normalize
from geometry_chapter_practice import matched_exercise


def fold(s):
    return " ".join("".join(c for c in unicodedata.normalize("NFD",s.lower().replace("đ","d"))
                            if unicodedata.category(c)!="Mn").split()).replace("−","-").replace("–","-")


def _uncertain(s):
    return "?" in s or bool(re.search(r"\b(?:khong chac|chua chac|chua biet|co phai|hay la|gia su|neu|khong dung|khong phai|co le|doan|hoac|nham|sai|luc dau|ban noi)\b",s))


def _eq_values(raw,name):
    return [Fraction(v.replace(",",".")) for v in re.findall(
        rf"(?<![a-z0-9]){re.escape(name)}\s*=\s*(\d+(?:[.,]\d+)?)(?!\d|[.,]\d)",raw)]


def _comparison(raw,left,right,d,R):
    """Recognize statements of the expected relation; reject contrary ones."""
    op="<" if d<R else ">" if d>R else "="
    v1,v2=str(d),str(R)
    raw=raw.replace("nho hon","<").replace("lon hon",">").replace("bang","=")
    # Numbers, named symbols (possibly with assigned values), or mixed.
    a=rf"(?:{left}(?:\s*=\s*{v1}(?:\s*cm)?)?|{v1}(?:\s*cm)?)"
    b=rf"(?:{right}(?:\s*=\s*{v2}(?:\s*cm)?)?|{v2}(?:\s*cm)?)"
    def collect(x,y):
        return re.findall(rf"(?<![\w.,]){x}\s*(<=|>=|[<>=])\s*{y}(?![\w]|[.,]\d)",raw)
    forward,reverse=collect(a,b),collect(b,a) if d!=R else []
    inv={"<":">",">":"<","=":"=","<=":">=",">=":"<="}
    observed=forward+[inv[z] for z in reverse]
    # For equality the same two numeric operands can be read in both orders;
    # insist on explicit equality, not d <= R.
    if not observed:return None
    # Reject additional false numerical comparisons (including wrong numbers).
    for x,z,y in re.findall(r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(<=|>=|[<>=])\s*(\d+(?:[.,]\d+)?)(?![\w]|[.,]\d)",raw):
        x,y=Fraction(x.replace(",",".")),Fraction(y.replace(",","."))
        if not {"<":x<y,">":x>y,"=":x==y,"<=":x<=y,">=":x>=y}[z]:return False
    return all(z==op for z in observed)


def _point_claim(raw,point):
    # Exact affirmative/negative position claims; never turn a negated
    # correct statement into a positive assessment.
    matches=re.findall(rf"\b(?:diem\s+)?{point}\s+(?:(khong)\s+)?(?:nam\s+)?(?:ben\s+)?(trong|tren|ngoai|thuoc)\s+(?:duong\s+tron|\([a-z]\))",raw)
    return [(neg,"tren" if loc=="thuoc" else loc) for neg,loc in matches]


def _line_claim(raw):
    matches=[]
    for pattern,value in [
        (r"\b(?:cat(?: nhau)?|giao nhau)\b",2),
        (r"\b(?:tiep xuc(?: nhau)?|tiep tuyen)\b",1),
        (r"\b(?:khong giao nhau|khong cat nhau|khong co diem chung)\b",0),
        (r"\b(?:hai|2)\s+diem (?:chung|phan biet)\b",2),
        (r"\b(?:mot|1)\s+diem chung\b",1),
        (r"\b(?:0|khong)\s+diem chung\b",0),
    ]:
        for m in re.finditer(pattern,raw):
            if re.search(r"\bkhong\s*$",raw[:m.start()]) and value!=0:continue
            matches.append(value)
    return matches


def _recent_student(messages,step):
    # A current contradictory statement cannot be overridden by old history.
    out=[m.get("text","") for m in messages or [] if isinstance(m,dict)
         and m.get("role") in ("student","user") and isinstance(m.get("text"),str)]
    if out and out[-1]==step:out.pop()
    return out[-10:]


def _checked_comparison(raw, previous, left, right, d, R):
    # Check each given if explicitly asserted on the current turn.
    for symbol,expected in ((left,d),(right,R)):
        if any(v!=expected for v in _eq_values(raw,symbol)):
            return False
    check=_comparison(raw,left,right,d,R)
    if check is not None:return check
    # Use the most recent explicit comparison, not an old correct one
    # after a later contradictory comparison.
    for turn in reversed(previous):
        t=fold(turn)
        if _uncertain(t):continue
        for symbol,expected in ((left,d),(right,R)):
            if any(v!=expected for v in _eq_values(t,symbol)):return None
        c=_comparison(t,left,right,d,R)
        if c is not None:return c
    return None


def _point_response(i,raw,previous):
    p,left,d,R={"13-01":("m","om",3,5),"13-02":("a","ia",4,4),
                 "13-08":("m","om",7,6)}[i]
    claims=_point_claim(raw,p)
    if not claims:return None
    expect="trong" if d<R else "ngoai" if d>R else "tren"
    if any((not neg and v!=expect) or (neg and v==expect) for neg,v in claims):
        return ("Kết luận chưa phù hợp. Em đối chiếu khoảng cách từ tâm với bán kính rồi tự sửa vị trí điểm nhé?",False)
    if not any(not neg and v==expect for neg,v in claims):return None
    evidence=_checked_comparison(raw,previous,left,"r",d,R)
    if evidence is False:return ("Số liệu hoặc dấu so sánh chưa đúng; em tự sửa bước so sánh nhé?",False)
    if evidence is None:return ("Em đã nêu vị trí của điểm. Hãy chỉ rõ phép so sánh khoảng cách tới tâm với bán kính làm căn cứ.",False)
    return ("Em đã so sánh đúng khoảng cách với bán kính và kết luận đúng vị trí của điểm. Bài giải đã hoàn thành.",True)


def _line_response(i,raw,previous):
    d,R={"16-01":(3,5),"16-02":(4,4),"16-03":(8,6)}[i]
    claims=_line_claim(raw)
    if not claims:return None
    if re.search(r"\bkhong\s+(?:phai\s+)?(?:tiep tuyen|tiep xuc|cat)(?!\s+nhau)",raw):return None
    expect=2 if d<R else 1 if d==R else 0
    if any(v!=expect for v in claims):
        return ("Kết luận chưa khớp với quan hệ giữa khoảng cách và bán kính. Em hãy sửa lại số điểm chung hoặc vị trí tương đối.",False)
    # h and d are equivalent in this lesson; do not confuse a named line b.
    raw=re.sub(r"\bh\b","d",raw)
    previous=[re.sub(r"\bh\b","d",fold(t)) for t in previous]
    evidence=_checked_comparison(raw,previous,"d","r",d,R)
    if evidence is False:return ("Em hãy sửa số liệu hoặc dấu so sánh trước khi kết luận.",False)
    if evidence is None:return ("Em đã nêu kết luận. Hãy viết quan hệ giữa khoảng cách từ tâm đến đường thẳng với bán kính để kiểm chứng.",False)
    return ("Quan hệ khoảng cách – bán kính và kết luận của em đều đúng. Bài giải đã hoàn thành.",True)


def _arc_response(i,raw,previous):
    expected={"14-01":80,"14-02":250}[i]
    target="cung nho ab" if i=="14-01" else "cung lon ab"
    claims=re.findall(rf"\b{target}\s*(?:co so do|bang|la|=)\s*(\d+)\s*(?:°|do\b)",raw)
    if not claims:return None
    if any(int(v)!=expected for v in claims):return ("Em hãy đối chiếu số đo với góc ở tâm hoặc tổng số đo cả đường tròn rồi tự sửa.",False)
    # Accept only an explicit checked reasoning statement or exact calculation.
    if i=="14-01":
        reason=bool(re.search(r"\b(?:so do )?cung nho(?: ab)?\s+(?:bang|=)\s+(?:so do )?goc o tam\b",raw))
    else:
        reason=bool(re.search(r"(?<!\d)360\s*°?\s*-\s*110\s*°?\s*=\s*250\s*(?:°|do\b)",raw))
    if not reason:return ("Số đo em nêu đúng. Em hãy nêu căn cứ toán học để hoàn thiện lời giải.",False)
    return ("Số đo cung và căn cứ của em đều đúng. Bài giải đã hoàn thành.",True)


def _pi_expression(raw):
    """Evaluate only products/quotients of literal positive rational numbers
    times one pi. No arbitrary code, no guessed implicit terms."""
    raw=raw.replace("pi","π").replace("×","*").replace("·","*").replace("⋅","*").replace(" ","")
    raw=re.sub(r"(?<=\d)π","*π",raw)
    raw=re.sub(r"π(?=\d)","π*",raw)
    # A dot between factors is accepted only if pi is in that expression.
    raw=raw.replace("π.","π*")
    if raw.count("π")!=1:return None
    # In school notation "π.8.90/180" means multiplication; reject decimal
    # ambiguity unless dot-separated integers follow π.
    if re.fullmatch(r"π\*\d+(?:\.\d+)+/\d+",raw):raw=raw.replace(".","*")
    if not re.fullmatch(r"(?:π|\d+(?:,\d+)?)(?:[*/](?:π|\d+(?:,\d+)?))*",raw):return None
    terms=re.split(r"([*/])",raw)
    def num(x):return Fraction(1) if x=="π" else Fraction(x.replace(",","."))
    try:
        v=num(terms[0])
        for op,t in zip(terms[1::2],terms[2::2]):
            if t=="π" and op=="/":return None
            v=v*num(t) if op=="*" else v/num(t)
        return v
    except (ValueError,ZeroDivisionError):return None


def _pi_response(i,raw,previous):
    expected={"15-01":4,"15-03":4,"15-07":35}[i]
    # Accept a fully checked equality chain in a single pupil calculation.
    m=re.search(r"(?<![a-z])(?:l|do dai cung)\s*=\s*([^;\n]+?)\s*cm\b",raw)
    if not m:return None
    chain=m[1].split("=")
    vals=[_pi_expression(x) for x in chain]
    if not vals or vals[-1] is None:return None
    if vals[-1]!=expected or any(v is not None and v!=expected for v in vals):
        return ("Em hãy kiểm tra phép tính độ dài cung và kết quả theo π rồi tự sửa.",False)
    # A correct numeric value repeated twice is not a demonstrated substitution.
    # Require the supplied radius and angle and the standard 180 denominator,
    # with all pi expressions checked, not merely a coincidentally equal result.
    R,n={"15-01":(8,90),"15-03":(12,60),"15-07":(35,180)}[i]
    expr=chain[0].replace(" ", "").replace("pi","π").replace("×","*").replace("·","*").replace("⋅","*").replace(".","*")
    expr=re.sub(r"(?<=\d)π","*π",expr)
    expr=re.sub(r"π(?=\d)","π*",expr)
    factors,sep,den=expr.partition("/")
    substitution=(sep=="/" and den=="180" and sorted(factors.split("*"))==sorted(["π",str(R),str(n)]))
    if len(vals)<2 or any(v is None for v in vals) or not substitution:
        return ("Kết quả em nêu đúng. Hãy viết phép thay số vào công thức độ dài cung để hoàn thiện lập luận.",False)
    return ("Phép thay số và kết quả độ dài cung của em đều đúng. Bài giải đã hoàn thành.",True)


def _two_circle_response(i,raw,previous):
    R,r,d={"17-01":(5,3,2),"17-02":(6,2,5),"17-03":(4,3,7),"17-04":(5,2,10),"17-05":(8,3,2)}[i]
    lo,hi=R-r,R+r
    # Use only explicit conclusions; no position inferred from a distance alone.
    n=normalize(raw)
    claims=[]
    for pattern,value in [
        ("tiep xuc trong","internal"),("tiep xuc ngoai","external"),
        ("cat nhau","intersect"),("hai diem chung","intersect"),
        ("2 diem chung","intersect"),("khong co diem chung","none"),
        ("khong giao nhau","none"),("nam trong nhau","none")]:
        if pattern in n and not (pattern=="cat nhau" and "khong cat nhau" in n):claims.append(value)
    if not claims:return None
    if re.search(r"\bkhong (?:tiep xuc|cat nhau)",n):return None
    result="internal" if d==lo else "external" if d==hi else "intersect" if lo<d<hi else "none"
    if any(c!=result for c in claims):return ("Kết luận chưa khớp với hai mốc tổng và hiệu bán kính. Em hãy tự sửa sau khi so sánh.",False)
    # Check the numerical inequality itself, not merely keywords.
    clean=re.sub(r"\s+","",raw.replace("cm",""))
    tests={
        "internal":[f"{d}={lo}"],"external":[f"{d}={hi}"],
        "intersect":[f"{lo}<{d}<{hi}",f"{hi}>{d}>{lo}"],
        "none":[f"{d}>{hi}",f"{hi}<{d}"] if d>hi else [f"{d}<{lo}",f"{lo}>{d}"]}
    # Explicit wrong arithmetic or given values block closure.
    for sym,val in (("d",d),("r",r)):
        if sym=="d" and any(v!=val for v in _eq_values(raw,sym)):return ("Em hãy kiểm tra lại khoảng cách hai tâm.",False)
    for a,op,b in re.findall(r"(?=(?<![\d.,])(\d+)\s*([<>=])\s*(\d+)(?!\d|[.,]\d))",clean):
        a,b=int(a),int(b)
        if not {"<":a<b,">":a>b,"=":a==b}[op]:return ("Em hãy sửa phép so sánh chưa đúng.",False)
    for a,op,b,c in re.findall(r"(?<![\d.,])(\d+)([+-])(\d+)=(\d+)(?!\d|[.,]\d)",clean):
        if (int(a)+int(b) if op=="+" else int(a)-int(b))!=int(c):return ("Em hãy kiểm tra lại tổng hoặc hiệu bán kính.",False)
    evidence=False
    for pattern in tests[result]:
        if re.search(r"(?<![\d.,])"+re.escape(pattern)+r"(?!\d|[.,]\d)",clean):evidence=True
    if not evidence:return ("Em đã nêu vị trí. Hãy viết phép so sánh khoảng cách tâm với mốc tổng hoặc hiệu bán kính làm căn cứ.",False)
    return ("So sánh hai mốc và kết luận về hai đường tròn của em phù hợp với đề. Bài giải đã hoàn thành.",True)


def checked_practice_reply(problem,step,messages):
    e=matched_exercise(problem)
    if not e:return None
    raw=fold(step)
    if _uncertain(raw) or "trinh bay" in raw or "viet loi giai" in raw:return None
    prev=_recent_student(messages,step)
    i=e["id"]
    if i in {"13-01","13-02","13-08"}:return _point_response(i,raw,prev)
    if i in {"14-01","14-02"}:return _arc_response(i,raw,prev)
    if i in {"15-01","15-03","15-07"}:return _pi_response(i,raw,prev)
    if i in {"16-01","16-02","16-03"}:return _line_response(i,raw,prev)
    if i in {"17-01","17-02","17-03","17-04","17-05"}:return _two_circle_response(i,raw,prev)
    return None
