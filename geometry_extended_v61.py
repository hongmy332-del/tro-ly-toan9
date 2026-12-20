"""V6.1 bounded extensions. All constructions originate from explicit givens.
No Gemini coordinates, calculated answers, or automatic proof completion.
Unsupported or ambiguous input is deliberately rejected.
"""
import math
import re
from copy import deepcopy
from geometry_diagram_v57 import _diagram_text

NUM=r"(\d+(?:[.,]\d+)?)"
CIRCLE=r"\(\s*([a-z])\s*;\s*"+NUM+r"\s*cm\s*\)"

def fail(code="unsupported"):
    from geometry_plan_v61 import GeometryPlanError
    raise GeometryPlanError(code)

def number(raw, zero=False):
    v=float(raw.replace(",","."))
    if not math.isfinite(v) or not (0<=v<=10000 if zero else 0<v<=10000):
        fail("inconsistent_measure")
    return v

def clauses(problem):
    from geometry_plan_v61 import split_geometry_clauses
    if not isinstance(problem,str) or not 1<=len(problem)<=6000:
        fail()
    given,goals=split_geometry_clauses(problem)
    return [_diagram_text(s).strip(" .;?") for s in given],[_diagram_text(s).strip(" .;?") for s in goals]

def spec_base(center,R,points=None,circles=None):
    return dict(kind="structured",R=R,center=center,
        points=points or {center:(0.,0.)},circles=circles or [(center,R)],
        segments=[],display_segments=[],display_lines=[],right_angles=[],
        equal_segments=[],central_angles=[],major_arcs=[],annotations=[],
        annotation_names=[],measurement_attachments=[],details=[],evidence=[],
        illustrative=False,analysis_source="Quy tắc hình học V6.1",review_required=False)

def label(spec,text,anchor,description=None,attachment=None):
    spec["annotations"].append((text,*anchor))
    spec["annotation_names"].append(description or text)
    spec["measurement_attachments"].append(attachment)

def dim(spec,value,origin,end,description=None):
    if origin!=end:
        spec["display_segments"].append((origin,end))
        label(spec,f"{value:g} cm",tuple((x+y)/2 for x,y in zip(origin,end)),
              description,(origin,end))
    else:
        label(spec,"0 cm",origin,description)

def named_segment(spec,a,b,value):
    if a==b or spec["points"][a]==spec["points"][b]:
        fail("inconsistent_measure")
    spec["segments"].append((a,b))
    u,v=spec["points"][a],spec["points"][b]
    label(spec,f"{value:g} cm",((u[0]+v[0])/2,(u[1]+v[1])/2),
          f"{a}{b} = {value:g} cm",(u,v))

def circle_relation(R,r,d):
    # The decimal inputs are measurements; use scale-relative tolerance
    # only to eliminate binary rounding at exact tangencies.
    eps=1e-10*max(R,r,d,1e-12)
    if d<=eps and abs(R-r)<=eps: return "coincident"
    if d>R+r+eps: return "separate"
    if abs(d-R-r)<=eps: return "external"
    if d<abs(R-r)-eps: return "contained"
    if abs(d-abs(R-r))<=eps: return "internal"
    return "intersect"

def named_two_circles(given,goals):
    m=re.fullmatch(r"cho hai duong tron\s*"+CIRCLE+r"\s+va\s*"+CIRCLE+r"(?:,\s*(?:biet\s+)?([a-z]{2})\s*=\s*"+NUM+r"\s*cm)?",given[0])
    if not m: return None
    o,p=m[1].upper(),m[3].upper()
    R,r=number(m[2]),number(m[4])
    if o==p: fail()
    rest=given[1:]
    # The optional suffix groups are the center pair and its value.
    if m[5]:
        pair,raw=m[5],m[6]
    else:
        if not rest: fail("missing_measure")
        dmatch=re.fullmatch(r"(?:biet\s+)?([a-z]{2})\s*=\s*"+NUM+r"\s*cm",rest[0])
        if not dmatch: fail("missing_measure")
        pair,raw=dmatch[1],dmatch[2]
        rest=rest[1:]
    if set(pair.upper())!={o,p}: fail()
    d=number(raw,zero=True)
    if d==0: fail("unsupported")  # coincident centers need one explicit center label
    relation=circle_relation(R,r,d)
    spec=spec_base(o,R,{o:(0.,0.),p:(d,0.)},[(o,R),(p,r)])
    dim(spec,R,(0.,0.),(0.,R),f"Bán kính ({o}) = {R:g} cm")
    dim(spec,r,(d,0.),(d,-r),f"Bán kính ({p}) = {r:g} cm")
    named_segment(spec,o,p,d)
    if rest:
        if len(rest)!=1: fail()
        cross=re.fullmatch(r"hai duong tron cat nhau tai\s+([a-z])\s+va\s+([a-z])",rest[0])
        tangent=re.fullmatch(r"hai duong tron tiep xuc(?:\s+(ngoai|trong))?\s+tai\s+([a-z])",rest[0])
        if cross:
            if relation!="intersect": fail("inconsistent_measure")
            a,b=cross[1].upper(),cross[2].upper()
            if len({o,p,a,b})!=4: fail()
            x=(R*R-r*r+d*d)/(2*d)
            y=math.sqrt(max(0.,R*R-x*x))
            if y<=1e-9*max(R,r): fail("inconsistent_measure")
            spec["points"].update({a:(x,y),b:(x,-y)})
        elif tangent:
            if relation not in ("external","internal") or tangent[1] and relation!=("external" if tangent[1]=="ngoai" else "internal"): fail("inconsistent_measure")
            a=tangent[2].upper()
            if a in spec["points"]: fail()
            x=(R*R-r*r+d*d)/(2*d)
            spec["points"][a]=(x,0.)
        else:
            fail()
    for goal in goals:
        if goal=="xac dinh vi tri tuong doi cua hai duong tron": continue
        # Draw the requested named segment, but never label its computed length.
        q=re.fullmatch(r"tinh(?:\s+do dai)?\s+([a-z]{2})",goal)
        if not q or len(set(q[1]))!=2 or not set(q[1].upper())<=set(spec["points"]): fail()
        a,b=q[1].upper()
        if not any({a,b}==set(s) for s in spec["segments"]):
            spec["segments"].append((a,b))
    return spec

def named_annulus(given,goals):
    # Preserve the existing O-centered legacy branch; support arbitrary
    # center names with an independently verified concentric construction.
    m=re.fullmatch(r"cho hai duong tron dong tam\s+([a-z])\s+co ban kinh lan luot la\s+"+NUM+r"\s*cm\s+va\s+"+NUM+r"\s*cm",given[0])
    if not m or m[1]=="o": return None
    if len(given)!=1: fail()
    o=m[1].upper()
    R,r=sorted((number(m[2]),number(m[3])),reverse=True)
    if R==r: fail("inconsistent_measure")
    if not goals or any(not re.fullmatch(r"tinh dien tich hinh vanh khuyen(?: tao boi hai duong tron do)?",g) for g in goals): fail()
    spec=spec_base(o,R,circles=[(o,R),(o,r)])
    spec["annulus"]=[R,r]
    dim(spec,R,(0.,0.),(R,0.),f"R = {R:g} cm")
    dim(spec,r,(0.,0.),(0.,-r),f"r = {r:g} cm")
    return spec

def point_or_line(given,goals):
    # Accept a bounded Vietnamese line-circle family, including a joined
    # circle/line hypothesis. Never discard arbitrary construction clauses.
    line_pattern=(r"(?:biet\s+)?duong thang\s+([a-z])\s+cach\s+(?:tam\s+)?([a-z])"
                  r"\s+(?:mot\s+khoang\s+)?(?:(?:bang|la|dung)\s+)?"+NUM+r"\s*cm")
    joined=re.fullmatch(r"cho duong tron\s*"+CIRCLE+r"\s*(?:va|,)\s*("+line_pattern+r")",given[0])
    m=joined or re.fullmatch(r"cho duong tron\s*"+CIRCLE,given[0])
    if not m: return None
    o,R=m[1].upper(),number(m[2])
    p=None
    if joined:
        l=re.fullmatch(line_pattern,joined[3])
        rest=given[1:]
    else:
        if len(given)<2: return None
        p=re.fullmatch(r"(?:lay|cho)\s+diem\s+([a-z])\s+sao cho\s+([a-z]{2})\s*=\s*"+NUM+r"\s*cm",given[1])
        l=re.fullmatch(line_pattern,given[1])
        rest=given[2:]
    if not (p or l): return None
    # A drawing request or a student's standalone help request is not a new
    # constraint. Ignore only these complete, explicitly allowlisted clauses.
    neutral={"ve hinh minh hoa","hay ve hinh minh hoa","ve hinh",
             "em chua biet bat dau tu dau","em chua biet bat dau",
             "em chua biet lam","hay goi mo de em tu giai"}
    if p:
        if rest or not goals: fail()
    elif any(item not in neutral for item in rest) or not goals:
        fail()
    spec=spec_base(o,R)
    if p:
        dim(spec,R,(0.,0.),(0.,R),f"R = {R:g} cm")
        a=p[1].upper()
        d=number(p[3],zero=True)
        if a==o or set(p[2].upper())!={o,a} or d==0: fail()
        spec["points"][a]=(d,0.)
        named_segment(spec,o,a,d)
        allowed=r"xac dinh vi tri(?: tuong doi)? cua diem\s+"+p[1]+r"\s+(?:doi voi|so voi|va)\s+duong tron\s*\("+o.lower()+r"\)"
    else:
        name=l[1];d=number(l[3],zero=True)
        if l[2].upper()!=o: fail()
        # Infinite horizontal line, clipped by the graphics viewport.
        extent=max(R,d)*1.3
        spec["display_lines"].append(((-extent,d),(extent,d)))
        dim(spec,R,(0.,0.),(R,0.) if d>0 else (0.,R),f"R = {R:g} cm")
        if d>0:
            dim(spec,d,(0.,0.),(0.,d),f"Khoảng cách từ {o} đến {name} = {d:g} cm")
            # Perpendicularity is the definition of the supplied distance,
            # not the answer to the relative-position question.
            spec["given_right_angle_coords"]=[((0.,0.),(0.,d),(extent,d))]
        else: label(spec,"0 cm",(.3*R,-.3*R),f"Khoảng cách từ {o} đến {name} = 0 cm")
        label(spec,name,(.8*extent,d-.12*max(R,d)),f"Đường thẳng {name}")
        # The given distance is shown, not the number of intersections.
        allowed=(r"xac dinh vi tri tuong doi cua duong thang\s+"+name
                 +r"\s+(?:va|doi voi|so voi)\s+duong tron(?:\s*\("+o.lower()+r"\))?")
        spec["details"]=[f"Đường tròn tâm {o}, bán kính {R:g} cm.",
                         f"Đường thẳng {name}, khoảng cách đến tâm {o} là {d:g} cm."]

    if any(not re.fullmatch(allowed,g) for g in goals): fail()
    return spec

def arc_extension(given,goals):
    # This fallback supplements the established one-circle grammar. Only a
    # single explicit arc or angle, no hidden construction or extra facts.
    m=re.fullmatch(r"cho duong tron\s*"+CIRCLE,given[0])
    if not m or len(given)!=2 or not goals: return None
    o,R=m[1].upper(),number(m[2])
    angle=re.fullmatch(r"goc o tam\s+([a-z])"+o.lower()+r"([a-z])\s*(?:=|bang|co so do)\s*"+NUM+r"\s*(?:°|do)",given[1])
    if not angle:
        angle=re.fullmatch(r"lay hai diem\s+([a-z])\s+va\s+([a-z])\s+thuoc duong tron\s*\("+o.lower()+r"\)\s+sao cho\s+(?:goc o tam|goc)\s+\1"+o.lower()+r"\2\s*(?:=|bang|co so do)\s*"+NUM+r"\s*(?:°|do)",given[1])
    arc=re.fullmatch(r"cung\s+(?:(nho|lon)\s+)?([a-z])([a-z])\s*(?:=|bang|co so do)\s*"+NUM+r"\s*(?:°|do)",given[1])
    if not (angle or arc): return None
    if angle:
        a,b,deg=angle[1].upper(),angle[2].upper(),number(angle[3])
        if not 0<deg<=180: fail("inconsistent_measure")
        kind="angle"
    else:
        a,b,deg=arc[2].upper(),arc[3].upper(),number(arc[4])
        kind=arc[1] or "half"
        if not (0<deg<180 if kind=="nho" else 180<deg<360 if kind=="lon" else deg==180):
            fail("inconsistent_measure")
    if len({o,a,b})!=3: fail()
    theta=math.radians(deg)
    spec=spec_base(o,R,{o:(0.,0.),a:(R,0.),b:(R*math.cos(theta),R*math.sin(theta))})
    spec["segments"]=[(o,a),(o,b)]
    label(spec,f"R = {R:g} cm",(.5*R,0.),attachment=((0.,0.),(R,0.)))
    spec["central_angles" if deg<=180 else "major_arcs"]=[(a,o,b,deg)]
    desc=(f"Góc {a}{o}{b} = {deg:g}°" if kind=="angle" else
          f"Cung lớn {a}{b} = {deg:g}°" if kind=="lon" else
          f"Cung nhỏ {a}{b} = {deg:g}°" if kind=="nho" else
          f"Nửa đường tròn {a}{b} = 180°")
    ratio=.30 if deg>180 else .76 if kind=="nho" else .48
    label(spec,f"{deg:g}°",(ratio*R*math.cos(theta/2),ratio*R*math.sin(theta/2)),desc)
    views={}
    for i,goal in enumerate(goals):
        q=re.fullmatch(r"tinh\s+(?:so do|do dai)\s+cung\s+(?:(nho|lon)\s+)?([a-z]{2})",goal)
        s=re.fullmatch(r"tinh dien tich hinh quat(?: tron)?\s+ung voi cung\s+(?:(nho|lon)\s+)?([a-z]{2})",goal)
        named=re.fullmatch(r"tinh dien tich hinh quat(?: tron)?\s+([a-z]{3})",goal)
        if q or s:
            req,pair=(q or s)[1],(q or s)[2]
        elif named:
            if named[1][0].upper()!=o: fail()
            req,pair=None,named[1][1:]
        else: fail()
        if set(pair.upper())!={a,b} or deg==180 and req: fail()
        if req is None and deg>180: fail()
        target=(b,o,a,360-deg) if req=="lon" and deg<180 or req=="nho" and deg>180 else (a,o,b,deg)
        if s or named: views[chr(97+i)]=[target]
    if views:
        spec["sector_views"]=views
        spec["sector_highlights"]=next(iter(views.values()))
    return spec

def parse_extended_geometry(problem,include_arcs=True):
    given,goals=clauses(problem)
    if not given:return None
    for parser in (named_two_circles,named_annulus,point_or_line):
        result=parser(given,goals)
        if result is not None:return result
    return arc_extension(given,goals) if include_arcs else None

def requested_geometry_part(text):
    # A visual selection only; it does not assert completion of a subpart.
    n=_diagram_text(text).strip(" .!?")
    m=re.match(r"^(?:em\s+)?(?:lam|xem|chuyen sang|tiep tuc)\s+cau\s+([a-f])(?:\b|[):.])",n)
    return m[1] if m else None

def select_geometry_view(spec,part):
    views=spec.get("sector_views",{})
    if part not in views:return spec
    copy=deepcopy(spec)
    copy["sector_highlights"]=views[part]
    return copy


def geometry_for_part(problem,spec,part=None):
    """Stage explicit later constructions only if the earlier independent
    construction has exactly the same coordinates as the full figure.
    Never use the student's claimed proof as a new geometric given.
    """
    chosen=select_geometry_view(spec,part)
    if spec.get("kind")!="structured" or spec.get("review_required",True):
        return chosen
    markers=list(re.finditer(r"(?<!\S)([a-f])\)\s*",problem))
    if len(markers)<2 or [m[1] for m in markers]!=list("abcdef"[:len(markers)]):
        return chosen
    part=part or "a"
    index=next((i for i,m in enumerate(markers) if m[1]==part),None)
    if index is None or index==len(markers)-1:return chosen
    prefix=problem[:markers[index+1].start()].strip()
    from geometry_plan_v61 import verified_local_geometry, GeometryPlanError
    try:
        stage=verified_local_geometry(prefix)
    except GeometryPlanError:
        return chosen
    if stage.get("kind")!="structured" or stage.get("review_required",True):
        return chosen
    if stage.get("circles",[(stage["center"],stage["R"])])!=spec.get("circles",[(spec["center"],spec["R"])]):
        return chosen
    old,new=stage["points"],spec["points"]
    if not set(old)<=set(new) or any(math.dist(x,new[k])>1e-8*max(1.,spec["R"]) for k,x in old.items()):
        return chosen
    if not {frozenset(s) for s in stage["segments"]}<={frozenset(s) for s in spec["segments"]}:
        return chosen
    if len(old)==len(new) and len(stage["segments"])==len(spec["segments"]):
        return chosen
    # Do not introduce inferred proof marks merely because later proof goals
    # have been hidden. Restrict to marks permitted by the full problem.
    for key in ("right_angles","equal_segments"):
        stage[key]=[v for v in stage[key] if v in spec[key]]
    return select_geometry_view(stage,part)


def verified_tangent_transition_hint(problem,student_step):
    """One concrete question on an explicit move to a two-tangent proof.
    Does not certify prior work or inject a proof conclusion.
    """
    n=_diagram_text(student_step).strip(" .!?")
    if not re.fullmatch(r"(?:em\s+)?(?:chuyen sang|lam|tiep tuc)\s+cau\s+([a-f])",n):
        return None
    part=requested_geometry_part(student_step)
    markers=list(re.finditer(r"(?<!\S)([a-f])\)\s*",problem))
    found=next((i for i,m in enumerate(markers) if m[1]==part),None)
    if found is None:return None
    fragment=problem[markers[found].end():markers[found+1].start() if found+1<len(markers) else len(problem)]
    from geometry_plan_v61 import explicit_circle_plan, verified_local_geometry, GeometryPlanError
    try:
        spec=verified_local_geometry(problem)
        ops=explicit_circle_plan(problem)["ops"]
    except GeometryPlanError:
        return None
    if spec.get("review_required",True):return None
    pairs=[i for i in ops if i["op"]=="tangent_pair"]
    if len(pairs)!=1:return None
    op=pairs[0]
    o,m,a,b=(op[key] for key in ("center","point","a","b"))
    _,goals=clauses(fragment)
    if len(goals)!=1:return None
    goal=re.fullmatch(r"chung minh\s+([a-z]{2})\s+vuong goc voi\s+([a-z]{2})\s+tai\s+([a-z])",goals[0])
    if not goal:return None
    if {frozenset(goal[1].upper()),frozenset(goal[2].upper())}!={frozenset(o+m),frozenset(a+b)}:return None
    h=goal[3].upper()
    if h not in spec["points"]:return None
    if not any(i["op"]=="intersection" and i["point"]==h for i in ops):return None
    return f"Ở câu {part}, theo tính chất hai tiếp tuyến cắt nhau tại {m}, em hãy so sánh {m}{a} và {m}{b}?"
