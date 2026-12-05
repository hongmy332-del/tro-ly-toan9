"""Conservative Chapter V KNTT diagram builder (V5.7 pilot).

Only explicit and validated construction patterns produce a figure.
A diagram illustrates GIVEN information, not mathematical proof.
"""
from __future__ import annotations
from math import sqrt, isfinite, sin, cos, radians
import unicodedata
import re
from circle_curriculum import normalize

CHORD_TANGENT_STEPS=(
 "Vẽ đường tròn tâm O, không tự đặt độ dài bán kính.",
 "Lấy P, Q trên đường tròn, kẻ dây PQ không qua tâm.",
 "Xác định trung điểm I của PQ, kẻ đường thẳng OI.",
 "Kẻ tiếp tuyến tại P, xác định M là giao điểm với OI.",
 "Nối M với Q: đây là đường CẦN CHỨNG MINH là tiếp tuyến.",
)
CHORD_STEPS=(
 "Vẽ đường tròn tâm O.",
 "Lấy A, B trên đường tròn rồi kẻ dây AB.",
 "Nếu đề cho H là trung điểm của AB thì xác định H.",
 "Nối OH, không tự suy ra OH vuông góc AB.",
)
TANGENT_STEPS=(
 "Vẽ đường tròn tâm O và A trên đường tròn.",
 "Nối OA để thể hiện bán kính.",
 "Vẽ tiếp tuyến a tại A theo giả thiết.",
)

def _number(problem: str, symbol: str) -> float | None:
    """Read one explicit, nonconflicting quantity. No numerical guessing."""
    terms=re.findall(r"(?<![A-Za-z])"+re.escape(symbol)+
                     r"\s*=\s*(\d+(?:[.,]\d+)?)",problem)
    if not terms and symbol=="R":
        terms=re.findall(r"\(\s*O\s*;\s*(\d+(?:[.,]\d+)?)\s*cm\s*\)",problem)
    if not terms:
        return None
    try:
        v=[float(x.replace(",",".")) for x in terms]
    except ValueError:
        return None
    if any(not isfinite(x) or abs(x)>10000 for x in v):
        return None
    if any(abs(x-v[0])>1e-8 for x in v):
        return None
    return v[0]



def _two_circle_measurements(problem: str) -> tuple[float, float, float] | None:
    """Extract only mutually consistent, explicit data for two named circles.

    Recognizes R/r/d notation, (O; 5 cm), (O′; 3 cm), OO′=7 cm,
    'bán kính ... và ...', and đồng tâm. It does NOT infer unknown lengths.
    """
    text=(problem or "").split("\n[",1)[0]
    text=text.replace("′", "'").replace("’", "'").replace("‘", "'")
    values={"R":_number(text,"R"),"r":_number(text,"r"),"d":_number(text,"d")}

    def assign(key, raw):
        value=float(raw.replace(",","."))
        if not isfinite(value) or abs(value)>10000:
            return False
        if values[key] is not None and abs(values[key]-value)>1e-8:
            return False
        values[key]=value
        return True

    for label,number in re.findall(
        r"\(\s*(O\s*'?)\s*;\s*(\d+(?:[.,]\d+)?)\s*cm\s*\)",
        text,flags=re.I,
    ):
        if not assign("r" if "'" in label else "R",number):
            return None

    # Explicitly stated pair (no named centers).
    if values["R"] is None or values["r"] is None:
        pair=re.search(
            r"bán kính(?:\s+lần lượt)?\s*(?:là|:)?\s*"
            r"(\d+(?:[.,]\d+)?)\s*cm\s*(?:và|,|;)\s*"
            r"(\d+(?:[.,]\d+)?)\s*cm",text,flags=re.I,
        )
        if pair and (not assign("R",pair.group(1)) or
                     not assign("r",pair.group(2))):
            return None

    # Check ALL mentions of OO′ to prevent drawing contradictory givens.
    for dist in re.findall(
        r"OO'\s*=\s*(\d+(?:[.,]\d+)?)",text,flags=re.I,
    ):
        if not assign("d",dist):
            return None
    if values["d"] is None:
        m=re.search(
            r"khoảng cách hai tâm\s*(?:là|bằng|:)\s*(\d+(?:[.,]\d+)?)",
            text,flags=re.I,
        )
        if m and not assign("d",m.group(1)):
            return None
    if values["d"] is None and (
        "dong tam" in normalize(text) or "cung tam" in normalize(text)
    ):
        values["d"]=0.0

    R,r,d=values["R"],values["r"],values["d"]
    if any(v is None or not isfinite(v) for v in (R,r,d)):
        return None
    if not (0<R<=10000 and 0<r<=10000 and 0<=d<=10000):
        return None
    return R,r,d


def _diagram_text(text: str) -> str:
    """Accent-fold while preserving symbols (=, (), comma, degrees, etc.)."""
    value = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    return " ".join(
        "".join(c for c in value if unicodedata.category(c) != "Mn").split()
    )


def _explicit_unique_number(text: str, patterns: tuple[str, ...]) -> float | None:
    """Return only a unique, finite, non-negative explicit numeric value.

    Read all compatible expressions to reject contradictory data. The diagram
    renderer never infers radius, central angle or line distance from labels.
    """
    numbers = []
    for pattern in patterns:
        for raw in re.findall(pattern, text, flags=re.I):
            if isinstance(raw, tuple):
                raw = raw[0]
            v = float(raw.replace(",", "."))
            if not isfinite(v) or v < 0 or v > 10000:
                return None
            numbers.append(v)
    if not numbers or any(abs(v-numbers[0]) > 1e-8 for v in numbers[1:]):
        return None
    return numbers[0]


_DIAGRAM_NUM = r"(\d+(?:[.,]\d+)?)"
_RADIUS_GIVEN = (
    r"\(\s*O\s*;\s*" + _DIAGRAM_NUM + r"\s*cm\s*\)",
    r"\bR\s*=\s*" + _DIAGRAM_NUM + r"\s*(?:cm)?",
    r"\bban kinh(?:\s+(?:hinh quat|duong tron))?\s*(?:R\s*=\s*|bang\s*|la\s*)?" + _DIAGRAM_NUM + r"\s*cm",
)
_ANGLE_GIVEN = (
    r"\bgoc\s+o\s+tam\s*(?:la\s*|bang\s*|n\s*=\s*)?" + _DIAGRAM_NUM + r"\s*(?:°|do\b)",
    r"\bn\s*=\s*" + _DIAGRAM_NUM + r"\s*(?:°|do\b)",
)
_LINE_DISTANCE_GIVEN = (
    r"\bduong thang\s+\w+\s+cach\s+tam\s+o\s+(?:mot\s+khoang\s+)?(?:bang\s*|la\s*)?" + _DIAGRAM_NUM + r"\s*cm",
    r"\bkhoang cach\s+tu\s+tam\s+o\s+den\s+duong thang\s+\w+\s*(?:bang\s*|la\s*|=\s*)" + _DIAGRAM_NUM + r"\s*cm",
    r"\bd\s*\(\s*o\s*,\s*\w+\s*\)\s*=\s*" + _DIAGRAM_NUM + r"\s*cm",
    r"\bh\s*=\s*" + _DIAGRAM_NUM + r"\s*cm",
)


def _sector_measurements(problem: str) -> tuple[float, float] | None:
    n = _diagram_text(problem or "")
    if "hinh quat" not in n or "goc o tam" not in n:
        return None
    R = _explicit_unique_number(n, _RADIUS_GIVEN)
    angle = _explicit_unique_number(n, _ANGLE_GIVEN)
    if R is None or angle is None or not (0 < R <= 10000 and 0 < angle <= 360):
        return None
    return R, angle


def _line_circle_measurements(problem: str) -> tuple[float, float] | None:
    n = _diagram_text(problem or "")
    if "duong tron" not in n or "duong thang" not in n or "tam o" not in n:
        return None
    R = _explicit_unique_number(n, _RADIUS_GIVEN)
    d = _explicit_unique_number(n, _LINE_DISTANCE_GIVEN)
    if R is None or d is None or not (0 < R <= 10000 and 0 <= d <= 10000):
        return None
    return R, d

def match_diagram(problem: str, related_lessons=None) -> dict | None:
    n=normalize(problem)
    related=set(related_lessons or ())
    if ({"b14","b16"}.issubset(related) and
        all(x in n for x in ("day pq","trung diem","tiep tuyen tai p",
                             "duong thang oi","mq")) and
        ("i la trung diem" in n or "goi i la trung diem" in n)):
        return {"kind":"pq","title":"Dây PQ và tiếp tuyến tại P",
                "steps":CHORD_TANGENT_STEPS,"exact_given":True}
    # Dựng hình khi chính văn bản đề có đủ ba dữ kiện hai đường tròn.
    # Không phụ thuộc hoàn toàn vào nhãn bài học của lượt học: phiên đang mở
    # trước khi nâng cấp có thể thiếu related_lessons mặc dù đề là Bài 17.
    if "hai duong tron" in n:
        measurements=_two_circle_measurements(problem)
        R,r,d=measurements if measurements else (None,None,None)
        if R is not None and r is not None and d is not None and R>0 and r>0 and d>=0:
            return {"kind":"two_circles","title":"Hai đường tròn từ R, r, d",
                    "steps":("Vẽ đường tròn tâm O bán kính R.",
                             "Đặt O′ sao cho OO′ = d.",
                             "Vẽ đường tròn tâm O′ bán kính r."),
                    "R":R,"r":r,"d":d,"exact_given":True}
    # Only exact numerical text produces these diagrams. Do not infer the
    # answer (e.g. number of intersections) from a placeholder illustration.
    sector = _sector_measurements(problem)
    if sector is not None:
        R, angle = sector
        return {"kind": "sector", "title": "Hình quạt theo bán kính và góc ở tâm",
                "steps": ("Vẽ đường tròn tâm O với bán kính theo đề.",
                          "Xác định hai bán kính tạo thành góc ở tâm theo đề.",
                          "Tô vùng hình quạt để quan sát phần diện tích cần xét."),
                "R": R, "angle": angle, "exact_given": True}
    line_circle = _line_circle_measurements(problem)
    if line_circle is not None:
        R, d = line_circle
        return {"kind": "line_circle", "title": "Đường thẳng và đường tròn",
                "steps": ("Vẽ đường tròn tâm O với bán kính R theo đề.",
                          "Vẽ đường thẳng a cách tâm O một khoảng đúng dữ kiện.",
                          "Xác định H là hình chiếu vuông góc của O lên a để biểu diễn khoảng cách."),
                "R": R, "d": d, "exact_given": True}
    if "b15" in related and "vanh khuyen" in n:
        R,r=_number(problem,"R"),_number(problem,"r")
        if R is not None and r is not None and R>r>0:
            return {"kind":"annulus","title":"Hình vành khuyên R, r",
                    "steps":("Vẽ đường tròn tâm O bán kính R.",
                             "Vẽ đường tròn đồng tâm có bán kính r.",
                             "Quan sát phần giữa hai đường tròn."),
                    "R":R,"r":r,"exact_given":True}
    if "b13" in related and "duong tron" in n and "diem m" in n:
        R,om=_number(problem,"R"),_number(problem,"OM")
        if R is not None and om is not None and R>0 and om>=0:
            return {"kind":"point_circle","title":"Điểm M so với đường tròn (O)",
                    "steps":("Vẽ đường tròn tâm O bán kính R.",
                             "Đặt M với khoảng cách OM đúng dữ kiện.",
                             "So sánh OM với R, không suy đoán bằng mắt."),
                    "R":R,"om":om,"exact_given":True}
    if "b14" in related and ("day ab" in n or "day cung ab" in n):
        mid=any(x in n for x in ("h la trung diem","goi h la trung diem"))
        return {"kind":"ab_mid" if mid else "ab",
                "title":"Dây AB" + (" với trung điểm H" if mid else ""),
                "steps":CHORD_STEPS if mid else CHORD_STEPS[:2],
                "exact_given":False}
    if ("b16" in related
        and any(x in n for x in ("ke tiep tuyen tai a",
                                  "tiep tuyen tai a cat"))
        and "chung minh la tiep tuyen tai a" not in n):
        return {"kind":"tangent","title":"Tiếp tuyến tại A",
                "steps":TANGENT_STEPS,"exact_given":False}
    return None

def _circle(x,y,r):
    return f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="none" stroke="#2675aa" stroke-width="2.8"/>'

def _line(x,y,u,v,color="#34546e",dash=False):
    dd=' stroke-dasharray="7 5"' if dash else ""
    return (f'<line x1="{x:.2f}" y1="{y:.2f}" x2="{u:.2f}" y2="{v:.2f}"'
            f' stroke="{color}" stroke-width="2.5"{dd}/>')

def _point(x,y,name,dx=8,dy=-10):
    return (f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3.5" fill="#18364f"/>'
            f'<text x="{x+dx:.2f}" y="{y+dy:.2f}" font-family="Arial,sans-serif"'
            f' font-size="17" fill="#18364f" font-weight="bold">{name}</text>')

def _pq(stage,aux):
    ox,oy=153.0,165.0
    r,dist=125.0,85.0
    ix=ox+dist
    offset=sqrt(r*r-dist*dist)
    py,qy=oy-offset,oy+offset
    mx=ox+r*r/dist
    s=[_circle(ox,oy,r),_point(ox,oy,"O",-19,-11)]
    if stage>=1:
        s += [_line(ix,py,ix,qy),_point(ix,py,"P",-20,-9),
              _point(ix,qy,"Q",-20,21)]
    if stage>=2:
        s += [_line(ox,oy,mx+10,oy),_point(ix,oy,"I",-18,-10)]
    if stage>=3:
        # Tangent direction (offset, dist) is perpendicular to OP=(dist,-offset).
        x0,x1=ix-25,mx+35
        y0=py+(x0-ix)*dist/offset
        y1=py+(x1-ix)*dist/offset
        s += [_line(x0,y0,x1,y1,"#c17a20"),_point(mx,oy,"M")]
    if stage>=4:
        # MQ: candidate to prove tangent; NO right-angle mark at Q.
        s.append(_line(mx,oy,ix,qy,"#6f7f90",True))
    if aux and stage>=4:
        s += [_line(ox,oy,ix,py,"#8063a3",True),
              _line(ox,oy,ix,qy,"#8063a3",True)]
    return "".join(s)

def _ab(stage,mid):
    ox,oy,r=168.0,165.0,118.0
    ax=240.0
    dy=sqrt(r*r-(ax-ox)**2)
    s=[_circle(ox,oy,r),_point(ox,oy,"O",-17,-10)]
    if stage>=1:
        s += [_line(ax,oy-dy,ax,oy+dy),_point(ax,oy-dy,"A"),
              _point(ax,oy+dy,"B",8,21)]
    if mid and stage>=2:
        s.append(_point(ax,oy,"H"))
    if mid and stage>=3:
        s.append(_line(ox,oy,ax,oy,"#8063a3",True))
    return "".join(s)

def _tangent(stage):
    ox,oy,r=170.0,165.0,116.0
    ax=ox+r
    s=[_circle(ox,oy,r),_point(ox,oy,"O",-18,-11)]
    if stage>=1:
        s += [_line(ox,oy,ax,oy),_point(ax,oy,"A")]
    if stage>=2:
        s += [_line(ax,35,ax,294,"#c17a20"),
              '<text x="300" y="48" fill="#a26115" font-size="18">a</text>']
    return "".join(s)

def _numeric_drawing(spec,stage):
    kind=spec["kind"]
    if kind=="two_circles":
        R,r,d=spec["R"],spec["r"],spec["d"]
        xmin,xmax=min(-R,d-r),max(R,d+r)
        span=max(xmax-xmin,0.001)
        scale=min(405/span,250/(2*max(R,r)))
        shift=(490-scale*span)/2-scale*xmin
        oy=165.0
        ox,zx=shift,shift+d*scale
        shapes=[_circle(ox,oy,R*scale),_point(ox,oy,"O",-18,-10)]
        if stage>=1:
            if d==0:
                shapes.append(_point(zx,oy,"O′",8,22))
            else:
                shapes.extend((_line(ox,oy,zx,oy,"#64748b",True),
                               _point(zx,oy,"O′",8,-10)))
        if stage>=2:
            shapes.append(_circle(zx,oy,r*scale))
        return "".join(shapes)
    if kind=="annulus":
        R,r=spec["R"],spec["r"]
        x,y=230.0,165.0
        scale=120/R
        shapes=[_circle(x,y,R*scale),_point(x,y,"O",-18,-11)]
        if stage>=1:
            shapes.append(_circle(x,y,r*scale))
        return "".join(shapes)
    if kind=="sector":
        R,angle=spec["R"],spec["angle"]
        x,y,r=230.0,165.0,117.0
        start=radians(-90.0)
        end=radians(-90.0+angle)
        x0,y0=x+r*cos(start),y+r*sin(start)
        x1,y1=x+r*cos(end),y+r*sin(end)
        s=[_circle(x,y,r),_point(x,y,"O",-20,-10)]
        if stage>=1:
            s.extend((_line(x,y,x0,y0),_line(x,y,x1,y1)))
            if stage>=2:
                if abs(angle-360)<1e-8:
                    s.insert(0,f'<circle cx="{x}" cy="{y}" r="{r}" fill="#dbeafe"/>')
                else:
                    large=1 if angle>180 else 0
                    sector=(f'<path d="M {x:.2f} {y:.2f} L {x0:.2f} {y0:.2f} '
                            f'A {r:.2f} {r:.2f} 0 {large} 1 {x1:.2f} {y1:.2f} Z" '
                            'fill="#dbeafe" stroke="none"/>')
                    s.insert(0,sector)
            txt=f'{angle:g}°'
            s.append(f'<text x="{x+22:.1f}" y="{y-18:.1f}" font-family="Arial,sans-serif" '
                     f'font-size="16" fill="#34546e">{txt}</text>')
        return "".join(s)
    if kind=="line_circle":
        R,d=spec["R"],spec["d"]
        # Same scale for both R and center-to-line distance.
        # Do not mark a tangency or classify the relation for the student.
        scale=110.0/max(R,d,1e-6)
        x,y=145.0,165.0
        radius=R*scale
        xx=x+d*scale
        s=[_circle(x,y,radius),_point(x,y,"O",-19,-12)]
        if stage>=1:
            s.extend((_line(xx,30.0,xx,300.0,"#c17a20"),
                      f'<text x="{xx+8:.2f}" y="45" fill="#a26115" '
                      'font-size="17">a</text>'))
        if stage>=2:
            if d>1e-8:
                s.append(_line(x,y,xx,y,"#64748b",True))
            s.append(_point(xx,y,"H",9,-12))
        return "".join(s)
    if kind=="point_circle":
        R,d=spec["R"],spec["om"]
        ox,oy=160.0,165.0
        scale=117/max(R,d,0.001)
        shapes=[_circle(ox,oy,R*scale),_point(ox,oy,"O",-18,-10)]
        if stage>=1:
            if d>1e-9:
                shapes.append(_line(ox,oy,ox+d*scale,oy,"#64748b",True))
                shapes.append(_point(ox+d*scale,oy,"M"))
            else:
                shapes.append(_point(ox,oy,"M",8,24))
        return "".join(shapes)
    raise ValueError("Unknown numeric construction")


def render_diagram(spec:dict,stage:int|None=None,auxiliary=False)->str:
    kind=spec.get("kind")
    if kind not in ("pq","ab","ab_mid","tangent","two_circles","annulus","point_circle","sector","line_circle"):
        raise ValueError("No approved construction")
    steps=spec["steps"]
    if stage is None: stage=len(steps)-1
    if not isinstance(stage,int) or not 0<=stage<len(steps):
        raise ValueError("Invalid drawing step")
    drawing=(_pq(stage,bool(auxiliary)) if kind=="pq" else
             _ab(stage,kind=="ab_mid") if kind.startswith("ab") else
             _tangent(stage) if kind=="tangent" else
             _numeric_drawing(spec,stage))
    return ('<!doctype html><html lang="vi"><meta charset="utf-8">'
            '<style>html,body{margin:0;background:#f8fbff}'
            'svg{width:100%;height:auto;display:block}</style>'
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 490 330"'
            ' role="img" aria-label="Hình vẽ giả thiết, không phải lời giải">'
            '<rect x="1" y="1" width="488" height="328" rx="12"'
            ' fill="#f8fbff" stroke="#d5e3f1"/>'
            +drawing+'</svg></html>')
