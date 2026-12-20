"""Deterministic, bounded constructions for the five DOT01 practice families.

Only complete recognized statements are accepted. Coordinates for unspecified
orientations/radii are representative, never presented as measured givens.
P1 deliberately shows points and segments WITHOUT the circle being proved.
P3 and P5 return independent visual selections; no calculated answers.
"""
import math
import re

from geometry_diagram_v57 import _diagram_text
from geometry_extended_v61 import spec_base, named_segment, dim, label, number, NUM

# Normalize punctuation only at clause boundaries, never delete unknown clauses.
SEP = r"\s*[.;]\s*"
COMMA = r"\s*,\s*"
DEG = r"\s*(?:°|do)"
CM = r"\s*cm"
HELP_TAIL = re.compile(
    r"(?:[.;]\s*(?:ve hinh minh hoa|hay ve hinh minh hoa|ve hinh|"
    r"em chua biet bat dau tu dau|em chua biet bat dau|hay goi mo de em tu giai)[.!?]*)$"
)

def _text(problem):
    if not isinstance(problem, str) or not 1 <= len(problem) <= 6000:
        return ""
    n = _diagram_text(problem).strip()
    while (m := HELP_TAIL.search(n)):
        n = n[:m.start()].strip()
    return n.rstrip(" .!?")

def _valid_names(*names):
    return len(set(names)) == len(names)

def _mark(spec, family, illustrative=False):
    spec.update(practice_family=family,
                analysis_source="Quy tắc hình học V7.5.8",
                illustrative=illustrative,
                review_required=False)
    return spec

def _point(center, radius, degrees):
    theta = math.radians(degrees)
    x, y = center
    return (x + radius*math.cos(theta), y + radius*math.sin(theta))

def _p1(n):
    m = re.fullmatch(
        r"cho hai diem (?P<a>[a-z])\s*(?:,| va)\s*(?P<b>[a-z]) cung cach (?:diem |tam )?(?P<o>[a-z]) "
        r"(?:mot khoang |khoang cach )?" + NUM + CM + SEP +
        r"(?:lay|goi) (?P<z>[a-z]) (?:la diem )?doi xung (?:voi )?(?:diem )?(?P=a) qua (?:diem )?(?P=o)" + SEP +
        r"(?:hay )?giai thich (?P=a)\s*,\s*(?P=b)\s*(?:,| va)\s*(?P=z) co cung thuoc (?:mot )?duong tron tam (?P=o) khong"
        r"[,;]\s*(?:neu|xac dinh) ban kinh", n)
    if not m: return None
    a,b,o,z = (m[k].upper() for k in ("a","b","o","z"))
    if not _valid_names(a,b,o,z): return None
    d=number(m[4])
    # The unknown angle between IA and IB is illustrative. No circle, no
    # numeric label on IZ and no equality marks for the requested conclusion.
    spec=spec_base(o,d,{o:(0.,0.),a:(-d,0.),b:_point((0.,0.),d,68),z:(d,0.)})
    spec["circles"]=[]
    named_segment(spec,o,a,d);named_segment(spec,o,b,d)
    spec["segments"].append((o,z))
    return {"Hình theo giả thiết (chưa vẽ đường tròn cần chứng minh)":_mark(spec,"P1",True)}

def _p2(n):
    m=re.fullmatch(
        r"tren duong tron tam (?P<o>[a-z]) co ba diem (?P<a>[a-z])\s*,\s*(?P<b>[a-z])\s*(?:,| va)\s*(?P<c>[a-z])"+SEP+
        r"hai cung nho (?P=a)(?P=b)\s*(?:,| va)\s*(?P=b)(?P=c) lien tiep tao cung nho (?P=a)(?P=c)\s*,?\s*co so do lan luot(?: la)? "+NUM+DEG+r" va "+NUM+DEG+SEP+
        r"tinh so do cung nho (?P=a)(?P=c) va cung lon (?P=a)(?P=c)[;,]\s*neu can cu",n)
    if not m:return None
    o,a,b,c=(m[k].upper() for k in ("o","a","b","c"))
    if not _valid_names(o,a,b,c):return None
    u,v=number(m[5]),number(m[6])
    if not (0<u<180 and 0<v<180 and u+v<180):return None
    R=4.0 # illustrative radius, no centimetre annotation
    spec=spec_base(o,R,{o:(0.,0.),a:_point((0.,0.),R,-25),b:_point((0.,0.),R,-25+u),c:_point((0.,0.),R,-25+u+v)})
    spec["segments"]=[(o,a),(o,b),(o,c)]
    spec["central_angles"]=[(a,o,b,u),(b,o,c,v)]
    for A,B,deg,start in [(a,b,u,-25),(b,c,v,-25+u)]:
        label(spec,f"{deg:g}°",_point((0.,0.),.76*R,start+deg/2),f"Cung nhỏ {A}{B} = {deg:g}°")
    spec["illustrative_dimensions"]=True
    return {"Hình hai cung nhỏ (bán kính minh họa)":_mark(spec,"P2",True)}

def _p3(n):
    m=re.fullmatch(
        r"(?:mot |cho )?mat dia tron ban kinh "+NUM+CM+r" co phan quat goc "+NUM+DEG+SEP+
        r"tinh do dai cung nho va dien tich (?:hinh )?quat do"+SEP+
        r"neu bo phan dia dong tam ban kinh "+NUM+CM+r"\s*,\s*tinh dien tich vanh khuyen toan phan",n)
    if not m:return None
    R,deg,r=map(number,m.groups())
    if not (0<r<R and 0<deg<180):return None
    o,a,b="O","A","B"
    sector=spec_base(o,R,{o:(0.,0.),a:(R,0.),b:_point((0.,0.),R,deg)})
    named_segment(sector,o,a,R);sector["segments"].append((o,b))
    sector["central_angles"]=[(a,o,b,deg)];sector["sector_highlights"]=[(a,o,b,deg)]
    label(sector,f"{deg:g}°",_point((0.,0.),.45*R,deg/2),f"Góc {a}{o}{b} = {deg:g}°")
    # Separate condition: the removed disk is not overlaid on the first figure.
    ring=spec_base(o,R,circles=[(o,R),(o,r)])
    ring["annulus"]=[R,r]
    dim(ring,R,(0.,0.),(R,0.),f"Bán kính ngoài = {R:g} cm")
    dim(ring,r,(0.,0.),(0.,-r),f"Bán kính trong = {r:g} cm")
    return {"Hình quạt (yêu cầu thứ nhất)":_mark(sector,"P3"),
            "Hình vành khuyên (yêu cầu thứ hai)":_mark(ring,"P3")}

def _p4(n):
    m=re.fullmatch(
        r"tu (?P<q>[a-z]) (?:o |nam )?ngoai\s*\(\s*(?P<o>[a-z])\s*;\s*"+NUM+CM+r"\s*\)\s*,\s*"
        r"(?:ke |ve )?hai tiep tuyen (?P=q)(?P<a>[a-z])\s*(?:,| va)\s*(?P=q)(?P<b>[a-z]) co (?:hai )?tiep diem (?P=a)\s*(?:,| va)\s*(?P=b)"+SEP+
        r"(?:biet )?(?P=o)(?P=q)\s*=\s*"+NUM+CM+SEP+
        r"tinh (?P=q)(?P=a)\s*(?:,| va)\s*(?P=q)(?P=b) va giai thich vi sao chung bang nhau",n)
    if not m:return None
    q,o,a,b=(m[k].upper() for k in ("q","o","a","b"))
    if not _valid_names(q,o,a,b):return None
    R,d=number(m[3]),number(m[6])
    if not 0<R<d:return None
    x=R*R/d;y=R*math.sqrt(1-(R/d)**2)
    if not y>1e-8*R:return None
    spec=spec_base(o,R,{o:(0.,0.),q:(d,0.),a:(x,y),b:(x,-y)})
    named_segment(spec,o,q,d);named_segment(spec,o,a,R)
    spec["segments"].extend([(o,b),(q,a),(q,b)])
    # Perpendicularity follows the given tangency; do not mark equality of
    # tangent lengths or include their computed length.
    spec["right_angles"]=[(o,a,q),(o,b,q)]
    return {"Hình hai tiếp tuyến theo giả thiết":_mark(spec,"P4")}

def _natural_double_tangent(n):
    """Explicit external point and two tangents, without revealing goals."""
    m = re.fullmatch(
        r"cho duong tron\s*\(\s*(?P<o>[a-z])\s*\)\s*ban kinh "+NUM+CM+
        r"\s+va diem (?P<q>[a-z]) nam ngoai duong tron sao cho (?P=o)(?P=q)\s*=\s*"+NUM+CM+SEP+
        r"tu (?P=q) (?:ke|ve) hai tiep tuyen (?P=q)(?P<a>[a-z]) va (?P=q)(?P<b>[a-z]) voi duong tron\s*\(\s*(?P=o)\s*\)\s*,\s*trong do (?P=a)\s*,\s*(?P=b) la cac tiep diem"+SEP+
        r"a\s*\)\s*tinh do dai (?P=q)(?P=a)"+SEP+
        r"b\s*\)\s*chung minh (?P=o)(?P=q) vuong goc voi (?P=a)(?P=b)", n)
    if not m: return None
    o,q,a,b=(m[k].upper() for k in ("o","q","a","b"))
    if not _valid_names(o,q,a,b): return None
    R,d=number(m[2]),number(m[4])
    if not 0<R<d: return None
    x=R*R/d
    y=R*math.sqrt(1-(R/d)**2)
    if not y>1e-8*R: return None
    spec=spec_base(o,R,{o:(0.,0.),q:(d,0.),a:(x,y),b:(x,-y)})
    named_segment(spec,o,q,d);named_segment(spec,o,a,R)
    spec["segments"].extend([(o,b),(q,a),(q,b),(a,b)])
    spec["right_angles"]=[(o,a,q),(o,b,q)]
    return {"Hình hai tiếp tuyến theo giả thiết":_mark(spec,"P4")}

def _p5(n):
    m=re.fullmatch(
        r"(?:cho )?hai duong tron (?:co )?ban kinh (?:lan luot la )?"+NUM+CM+r" va "+NUM+CM+SEP+
        r"(?:hay )?phan loai vi tri tuong doi khi khoang cach hai tam lan luot (?:la )?"+NUM+r"\s*(?:cm)?\s*,\s*"+NUM+r"\s*(?:cm)? va "+NUM+CM+
        r"\s*[;,]\s*giai thich bang so sanh",n)
    if not m:return None
    R,r=number(m[1]),number(m[2])
    distances=[number(raw,zero=True) for raw in m.groups()[2:]]
    if len(set(distances))!=3:return None
    result={}
    for d in distances:
        if d==0:
            # Two concentric circles share one illustrative center label.
            spec=spec_base("O",R,circles=[("O",R),("O",r)])
            dim(spec,R,(0.,0.),(0.,R),f"Bán kính thứ nhất = {R:g} cm")
            dim(spec,r,(0.,0.),(0.,-r),f"Bán kính thứ hai = {r:g} cm")
            label(spec,"0 cm",(0.,0.),"Khoảng cách hai tâm = 0 cm")
        else:
            spec=spec_base("O",R,{"O":(0.,0.),"P":(d,0.)},[("O",R),("P",r)])
            dim(spec,R,(0.,0.),(0.,R),f"Bán kính thứ nhất = {R:g} cm")
            dim(spec,r,(d,0.),(d,-r),f"Bán kính thứ hai = {r:g} cm")
            named_segment(spec,"O","P",d)
        result[f"Hai tâm cách {d:g} cm"]=_mark(spec,"P5")
    return result

def practice_options(problem):
    """Return named independent constructions, or {} if not fully supported."""
    from geometry_plan_v61 import GeometryPlanError
    n=_text(problem)
    if not n:return {}
    for parse in (_p1,_p2,_p3,_p4,_natural_double_tangent,_p5):
        try:
            result=parse(n)
            if result:return result
        except (GeometryPlanError,ValueError,OverflowError):
            return {}
    return {}
