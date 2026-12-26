"""Repair missing constructions for the existing Chapter V exercise wording.

Only full, bounded patterns are recognized. The older engines have priority;
no invented measurements are printed, and proof goals never become marks.
Open-ended tasks without a specified configuration remain unsupported.
"""
import math
import re

from geometry_diagram_v57 import _diagram_text
from geometry_extended_v61 import spec_base, named_segment, dim, label, number, NUM

O = (0., 0.)
CM = r"\s*cm"
DEG = r"\s*(?:°|do)"
SEP = r"\s*[.;]\s*"
HELP = re.compile(r"[.;]\s*(?:ve hinh(?: minh hoa)?|hay ve hinh(?: minh hoa)?|em chua biet bat dau(?: tu dau)?)[.!?]*$")


def _fold(problem):
    if not isinstance(problem, str) or not 1 <= len(problem) <= 6000:
        return ""
    n = _diagram_text(problem).replace("⊥", " vuong goc ").replace("⟂", " vuong goc ")
    n = " ".join(n.split()).strip(" .!?")
    while (m := HELP.search(n)):
        n = n[:m.start()].strip(" .!?")
    return n


def _new(R, points=None, center="O", illustrative=False):
    spec = spec_base(center, R, points)
    spec.update(illustrative=illustrative, illustrative_dimensions=illustrative,
                analysis_source="Quy tắc hình học · sửa nhận diện Chương V",
                chapter_v_repair=True)
    return spec


def _radius(s, R):
    o = s["center"]
    x, y = s["points"][o]
    # No invented point name on an unspecified radius.
    dim(s, R, (x,y), (x,y+R), f"Bán kính ({o}) = {R:g} cm")


def _polar(R, deg):
    t = math.radians(deg)
    return R*math.cos(t), R*math.sin(t)


def _point_circle(o, R, p, d):
    if p == o or d <= 0:
        return None
    s = _new(R, {o:O, p:(d,0.)}, o)
    _radius(s, R)
    named_segment(s,o,p,d)
    return s


def _diameter(R, a="A", b="B", radius_given=True, diameter_given=False, illustrative=False):
    s = _new(R, {"O":O, a:(-R,0.), b:(R,0.)}, illustrative=illustrative)
    s["segments"] = [(a,b)]
    if radius_given:
        _radius(s,R)
    if diameter_given:
        # Label only the diameter explicitly supplied by the learner's task.
        label(s,f"{2*R:g} cm",O,f"{a}{b} = {2*R:g} cm",(s["points"][a],s["points"][b]))
    return s


def _arc(R, deg, a="A", o="O", b="B", radius_given=True, angle_given=True, sector=False, length_coeff=None):
    if not 0 < deg < 360 or len({a,o,b}) != 3:
        return None
    s = _new(R,{o:O,a:(R,0.),b:_polar(R,deg)},o,not radius_given)
    s["segments"] = [(o,a),(o,b)]
    if radius_given:
        label(s,f"{R:g} cm",(R/2,0.),f"{o}{a} = {R:g} cm",(O,(R,0.)))
    key = "central_angles" if deg <= 180 else "major_arcs"
    s[key] = [(a,o,b,deg)]
    if angle_given:
        label(s,f"{deg:g}°",_polar(.65*R,deg/2),f"Góc {a}{o}{b} = {deg:g}°")
    if length_coeff is not None:
        # Keep only the GIVEN arc length; no numeric degree annotation.
        label(s,f"{length_coeff:g}π cm",_polar(.8*R,deg/2),f"Độ dài cung {a}{b}")
    if sector:
        s["sector_highlights"] = [(a,o,b,deg)]
    return s


def _chord(R, length, a="A", b="B", h="H", *, radius_given=True, perpendicular=False, midpoint=False):
    if len({"O",a,b,h}) != 4 or not 0 < length < 2*R:
        return None
    height=math.sqrt((R-length/2)*(R+length/2))
    s=_new(R,{"O":O,a:(-length/2,height),b:(length/2,height),h:(0.,height)},illustrative=not radius_given)
    if radius_given:
        _radius(s,R)
    if not midpoint:
        named_segment(s,a,b,length)
    else:
        s["segments"].append((a,b))
    s["segments"].extend([("O",a),("O",b),("O",h)])
    if perpendicular:
        s["right_angles"]=[("O",h,b)]
    if midpoint:
        s["equal_segments"]=[[(a,h),(h,b)]]
    return s


def _line(R,d,name, radius_given=True, distance_given=True):
    if d < 0:
        return None
    s=_new(R,illustrative=not radius_given)
    extent=1.25*R
    s["display_lines"]=[((-extent,d),(extent,d))]
    label(s,name,(extent,d))
    if radius_given:
        dim(s,R,O,(R,0.),f"Bán kính = {R:g} cm")
    if distance_given:
        dim(s,d,O,(0.,d),f"Khoảng cách từ tâm đến {name} = {d:g} cm")
    return s


def _tangents(R,d,o="O",m="M",a="A",b=None,*,given_radius=True,given_distance=True,first_length=None):
    if len({o,m,a} | ({b} if b else set())) != (4 if b else 3) or not 0<R<d<=10000 or d/R-1<1e-8:
        return None
    x=R*R/d;y=R*math.sqrt(1-(R/d)**2)
    points={o:O,m:(d,0.),a:(x,y)}
    if b:
        points[b]=(x,-y)
    s=_new(R,points,o,not(given_radius and given_distance))
    if given_radius:
        named_segment(s,o,a,R)
    else:
        s["segments"].append((o,a))
    if given_distance:
        named_segment(s,o,m,d)
    else:
        s["segments"].append((o,m))
    if first_length is not None:
        named_segment(s,m,a,first_length)
    else:
        s["segments"].append((m,a))
    s["right_angles"]=[(o,a,m)]
    if b:
        s["segments"].extend([(m,b),(o,b)])
        s["right_angles"].append((o,b,m))
    return s


def _parse(n):
    # B13: alternate phrasing of point position, diameter and symmetry.
    m=re.fullmatch(r"cho duong tron\s*\(\s*([a-z])\s*;\s*"+NUM+CM+r"\s*\)\s*,\s*diem ([a-z]) thoa man ([a-z]{2})\s*=\s*"+NUM+CM+SEP+r"([a-z]) o vi tri nao so voi duong tron",n)
    if m and m[3]==m[6] and set(m[4])=={m[1],m[3]}:
        return _point_circle(m[1].upper(),number(m[2]),m[3].upper(),number(m[5],zero=True))
    m=re.fullmatch(r"duong tron tam ([a-z]) ban kinh "+NUM+CM+r",\s*diem ([a-z]) cach ([a-z]) dung "+NUM+CM+SEP+r"([a-z]) nam trong,\s*tren hay ngoai duong tron",n)
    if m and m[1]==m[4] and m[3]==m[6]:
        return _point_circle(m[1].upper(),number(m[2]),m[3].upper(),number(m[5],zero=True))
    m=re.fullmatch(r"mot duong tron co ban kinh "+NUM+CM+SEP+r"tinh do dai duong kinh",n)
    if m:
        return _diameter(number(m[1]))
    m=re.fullmatch(r"cho \(o;\s*"+NUM+CM+r"\),\s*oa\s*=\s*"+NUM+CM+r",\s*ob\s*=\s*"+NUM+CM+SEP+r"trong hai diem a,\s*b,\s*diem nao nam ngoai duong tron",n)
    if m:
        R,a,b=map(number,m.groups());s=_new(R,{"O":O,"A":(a,0.),"B":(0.,-b)},illustrative=True)
        _radius(s,R);named_segment(s,"O","A",a);named_segment(s,"O","B",b);return s
    m=re.fullmatch(r"duong tron tam ([a-z]) co diem ([a-z]) thuoc duong tron"+SEP+r"lay ([a-z]) doi xung voi \2 qua \1"+SEP+r"\3 co thuoc duong tron khong(?:\?\s*vi sao)?",n)
    if m and len(set(m.groups()))==3:
        o,a,b=(v.upper() for v in m.groups());s=_new(4,{o:O,a:(-4.,0.),b:(4.,0.)},o,True)
        s["segments"]=[(a,b)];return s
    m=re.fullmatch(r"duong thang ([a-z]) di qua tam o cua duong tron"+SEP+r"\1 co phai truc doi xung cua duong tron khong(?:\?\s*giai thich ngan gon)?",n)
    if m:
        return _line(4,0,m[1],False,False)
    m=re.fullmatch(r"diem ([a-z]) cach tam ([a-z]) "+NUM+CM+r",\s*duong tron co ban kinh "+NUM+CM+SEP+r"\1 thuoc hinh tron hay thuoc duong tron",n)
    if m:
        return _point_circle(m[2].upper(),number(m[4]),m[1].upper(),number(m[3],zero=True))
    m=re.fullmatch(r"duong tron \(o\) co duong kinh ab\s*=\s*"+NUM+CM+r",\s*diem m cach tam o mot khoang "+NUM+CM+SEP+r"xac dinh vi tri m so voi \(o\)",n)
    if m:
        R,d=number(m[1])/2,number(m[2]);s=_diameter(R,radius_given=False,diameter_given=True)
        s["points"]["M"]=(0.,d);named_segment(s,"O","M",d);return s
    # B14: given angle/chord without a numeric radius; avoid computed marks.
    m=re.fullmatch(r"duong tron \(([a-z])\) co goc o tam ([a-z])\1([a-z])\s*=\s*"+NUM+DEG+SEP+r"so do cung nho \2\3 la bao nhieu",n)
    if m:
        deg=number(m[4]);return _arc(4,deg,m[2].upper(),m[1].upper(),m[3].upper(),False) if deg<=180 else None
    m=re.fullmatch(r"mot cung nho ([a-z])([a-z]) co so do "+NUM+DEG+SEP+r"tinh so do cung lon \1\2 cung hai dau mut",n)
    if m:
        deg=number(m[3]);return _arc(4,deg,m[1].upper(),"O",m[2].upper(),False) if deg<180 else None
    m=re.fullmatch(r"day ab dai "+NUM+CM+r" trong \(o\)"+SEP+r"biet oh vuong goc(?: voi)? ab tai h"+SEP+r"tinh ah va giai thich",n)
    if m:
        L=number(m[1]);return _chord(L*.65,L,radius_given=False,perpendicular=True)
    m=re.fullmatch(r"trong duong tron ban kinh "+NUM+CM+r",\s*day ab\s*=\s*"+NUM+CM+r";\s*oh vuong goc(?: voi)? ab tai h"+SEP+r"tinh oh",n)
    if m:
        return _chord(number(m[1]),number(m[2]),perpendicular=True)
    m=re.fullmatch(r"cho duong tron \(o;\s*"+NUM+CM+r"\) va day ab\s*=\s*"+NUM+CM+r" khong di qua tam"+SEP+r"so sanh do dai ab voi mot duong kinh cua duong tron",n)
    if m:
        R,L=map(number,m.groups())
        if L>=2*R:return None
        height=math.sqrt((R-L/2)*(R+L/2));s=_new(R,{"O":O,"A":(-L/2,height),"B":(L/2,height),"C":(-R,0.),"D":(R,0.)})
        named_segment(s,"A","B",L);s["segments"].append(("C","D"));_radius(s,R);return s
    m=re.fullmatch(r"trong duong tron ban kinh "+NUM+CM+r",\s*do dai day lon nhat co the la bao nhieu",n)
    if m:
        # Illustrate one ordinary chord and the separately visible diameter,
        # but do not label the requested maximum or identify it in the figure.
        R=number(m[1]);s=_diameter(R);s["points"].update(C=(-.8*R,.6*R),D=(.8*R,.6*R));s["segments"].append(("C","D"));return s
    m=re.fullmatch(r"trong duong tron \(o\),\s*day ([a-z])([a-z]) khong qua tam va ([a-z]) la trung diem \1\2"+SEP+r"giai thich vi sao o\3 vuong goc \1\2",n)
    if m:
        return _chord(4,6,*[v.upper() for v in m.groups()],radius_given=False,midpoint=True)
    m=re.fullmatch(r"goc o tam ([a-z])([a-z])([a-z])\s*=\s*"+NUM+DEG+SEP+r"(?:hay )?tinh so do cung nho \1\3 va cung lon \1\3",n)
    if m:
        deg=number(m[4]);return _arc(4,deg,*[v.upper() for v in m.groups()[:3]],radius_given=False) if deg<180 else None
    # B15: arc/sector word order, inverse arc-length task, annulus diameters.
    patterns=[
        (r"tinh do dai cung "+NUM+DEG+r" cua duong tron ban kinh "+NUM+CM+r"\s*\(lay π theo ky hieu\)",True,False),
        (r"tinh dien tich hinh quat goc o tam "+NUM+DEG+r",\s*ban kinh "+NUM+CM,True,True),
        (r"duong tron r\s*=\s*"+NUM+CM+r" co cung nho so do "+NUM+DEG+SEP+r"tinh do dai cung ay",False,False),
        (r"mot hinh quat tron ban kinh "+NUM+CM+r" co goc o tam "+NUM+DEG+SEP+r"tinh dien tich",False,True),
        (r"mot banh xe co ban kinh "+NUM+CM+SEP+r"tinh do dai cung tren vanh tuong ung voi goc o tam "+NUM+DEG,False,False),
    ]
    for pat,reversed_order,sector in patterns:
        m=re.fullmatch(pat,n)
        if m:
            R,deg=map(number,m.groups()[::-1] if reversed_order else m.groups());return _arc(R,deg,sector=sector)
    m=re.fullmatch(r"duong tron ban kinh "+NUM+CM+r" co cung dai "+NUM+r"\s*π\s*cm"+SEP+r"cung do co so do bao nhieu do",n)
    if m:
        R,k=map(number,m.groups());return _arc(R,180*k/R,angle_given=False,length_coeff=k)
    m=re.fullmatch(r"mot vanh khuyen co duong kinh ngoai "+NUM+CM+r",\s*duong kinh trong "+NUM+CM+SEP+r"tinh dien tich",n)
    if m:
        D,d=map(number,m.groups());R,r=D/2,d/2
        if r>=R:return None
        s=_new(R);s["circles"]=[("O",R),("O",r)];s["annulus"]=[R,r]
        dim(s,D,(-R,0.),(R,0.),"Đường kính ngoài");dim(s,d,(0.,-r),(0.,r),"Đường kính trong");return s
    # B16: distance-to-line phrasing and known tangency calculation.
    m=re.fullmatch(r"duong tron \(o;\s*"+NUM+CM+r"\),\s*khoang cach tu o den duong thang ([a-z]) bang "+NUM+CM+SEP+r"\2 co bao nhieu diem chung voi duong tron",n)
    if m:return _line(number(m[1]),number(m[3],zero=True),m[2])
    m=re.fullmatch(r"duong tron ban kinh "+NUM+CM+r",\s*duong thang ([a-z]) cach tam dung "+NUM+CM+SEP+r"\2 co vi tri nao voi duong tron",n)
    if m:return _line(number(m[1]),number(m[3],zero=True),m[2])
    m=re.fullmatch(r"duong tron \(o;\s*"+NUM+CM+r"\),\s*duong thang ([a-z]) cach tam o mot khoang "+NUM+CM+SEP+r"tim so diem chung",n)
    if m:return _line(number(m[1]),number(m[3],zero=True),m[2])
    m=re.fullmatch(r"a thuoc \(o;\s*r\)"+SEP+r"duong thang ([a-z]) di qua a va vuong goc oa"+SEP+r"chung minh \1 tiep xuc \(o\)",n)
    if m:
        s=_new(4,{"O":O,"A":(0.,4.)},illustrative=True);s["segments"]=[("O","A")];s["display_lines"]=[((-5.,4.),(5.,4.))]
        label(s,m[1],(5.,4.));s["given_right_angle_coords"]=[(O,(0.,4.),(5.,4.))];return s
    m=re.fullmatch(r"tu diem m ngoai \(o\) ke hai tiep tuyen ma,\s*mb \(a,\s*b la tiep diem\)"+SEP+r"ma\s*=\s*"+NUM+CM+SEP+r"tinh mb",n)
    if m:
        L=number(m[1]);R=L/2;d=math.hypot(R,L)
        return _tangents(R,d,b="B",given_radius=False,given_distance=False,first_length=L)
    m=re.fullmatch(r"cho \(o;\s*"+NUM+CM+r"\),\s*m o ngoai sao cho om\s*=\s*"+NUM+CM+SEP+r"ma la tiep tuyen tai a"+SEP+r"tinh ma",n)
    if m:return _tangents(number(m[1]),number(m[2]))
    m=re.fullmatch(r"khoang cach tu o den duong thang ([a-z]) la "+NUM+CM+r";\s*\1 la tiep tuyen cua duong tron tam o"+SEP+r"tim ban kinh",n)
    if m:
        d=number(m[2]);return _line(d,d,m[1],False,True)
    return None


def chapter_v_options(problem):
    from geometry_plan_v61 import GeometryPlanError
    try:
        s=_parse(_fold(problem))
    except (GeometryPlanError, ValueError, OverflowError, ZeroDivisionError):
        return {}
    if not s or not 0<s["R"]<=10000:
        return {}
    return {"Hình theo giả thiết":s}
