"""V7.6.3: bounded natural-language constructions; no AI or student data.

Full statements, not keyword matches. The two new symbolic families use
representative coordinates and only mark explicitly supplied relationships.
Unconsumed conditions are rejected. Older verified parsers remain unchanged.
"""
import html
import math
import re
import unicodedata

from geometry_diagram_v57 import _diagram_text
from geometry_extended_v61 import spec_base, label

SEP = r"\s*[.,;]\s*"
GOAL = r"(?:hay )?(?:chung minh(?: rang)?|cmr)\s+"
HELP = re.compile(
    r"[.;]\s*(?:hay ve hinh(?: minh hoa)?|ve hinh(?: minh hoa)?|"
    r"em chua biet bat dau(?: tu dau)?|hay goi mo de em tu giai)$"
)

def _fold(problem):
    n = _diagram_text(problem).strip(" .!?")
    n = n.replace("∠", "goc ").replace("⊥", " vuong goc voi ").replace("⟂", " vuong goc voi ").replace("∥", " song song voi ")
    n = " ".join(n.split())
    while (m := HELP.search(n)):
        n = n[:m.start()].rstrip(" .;")
    return n

def _mark(spec, family, rows, caption):
    spec.update(natural_family=family, illustrative=True,
                illustrative_dimensions=True, review_required=False,
                analysis_source="Quy tắc hình học V7.6.3",
                evidence=[{"relation":r, "evidence":e} for r,e in rows],
                natural_caption=caption)
    return {"Hình theo giả thiết (kích thước minh họa)": spec}

def _bisector(n):
    # Named backreferences enforce all relationships including target circle.
    p = (
        r"cho goc\s*(?P<x>[a-z])\s*(?P<o>[a-z])\s*(?P<y>[a-z])\s+"
        r"(?:voi (?:duong |tia )?phan giac|co (?:duong |tia )?phan giac(?: la)?)\s+"
        r"(?P=o)\s*(?P<t>[a-z])(?:\s+va\s+|"+SEP+r"(?:lay|cho)\s+)"
        r"(?:diem\s+)?(?P<a>[a-z])\s+(?:nam\s+)?(?:tren|thuoc)\s+(?:(?:canh|tia)\s+)?(?P=o)(?P=x)"
        r"\s*(?:,|va)\s*(?:diem\s+)?(?P<b>[a-z])\s+(?:nam\s+)?(?:tren|thuoc)\s+(?:(?:canh|tia)\s+)?(?P=o)(?P=y)"
        r"\s*,?\s*sao cho\s+(?P=o)(?P=a)\s*=\s*(?P=o)(?P=b)"
        +SEP+
        r"(?:duong thang|ke duong thang|ve duong thang)\s+(?:di\s+)?qua\s+(?P=a)\s+(?:va\s+)?vuong goc voi\s+(?P=o)(?P=x)"
        r"\s*,?\s*cat\s+(?:(?:tia|duong phan giac)\s+)?(?P=o)(?P=t)\s+tai\s+(?P<m>[a-z])"
        +SEP+GOAL+
        r"(?P=o)(?P=a)\s+va\s+(?P=o)(?P=b)\s+la\s+hai tiep tuyen(?: cat nhau)?\s+(?:cua|voi)\s+duong tron\s*"
        r"\(\s*(?P=m)\s*;\s*(?P=m)(?P=a)\s*\)"
    )
    m = re.fullmatch(p, n)
    if not m or len(set(m.groupdict().values())) != len(m.groupdict()):
        return None
    o,a,b,c = (m[k].upper() for k in ("o","a","b","m"))
    x,y,t = (m[k] for k in ("x","y","t"))
    # Non-degenerate representative angle; equal distances and the given
    # perpendicular determine M by intersection with the angle bisector.
    theta = math.radians(36)
    u,v = math.cos(theta),math.sin(theta)
    d = 4.
    O,A,B,M = (0.,0.),(d*u,d*v),(d*u,-d*v),(d/u,0.)
    radius = math.dist(A,M)
    spec = spec_base(c,radius,{o:O,a:A,b:B,c:M})
    X,Y,T = (7.3*u,7.3*v),(7.3*u,-7.3*v),(7.7,0.)
    spec["display_segments"] = [(O,X),(O,Y),(O,T)]
    # The given perpendicular line, not a second perpendicular/radius.
    perp = (v,-u)
    spec["display_lines"] = [((A[0]-1.0*perp[0],A[1]-1.0*perp[1]),
                              (M[0]+.55*perp[0],M[1]+.55*perp[1]))]
    spec["right_angles"] = [(o,a,c)]
    spec["equal_segments"] = [[(o,a),(o,b)]]
    for name,anchor in [(x,X),(y,Y),(t,T)]:
        label(spec,name,anchor,f"Tia {o}{name}")
    return _mark(spec,"bisector_perpendicular",[
        ("Hai cạnh của góc và tia phân giác",f"{x}{o}{y}; {o}{t}"),
        ("Hai đoạn bằng nhau",f"{o}{a} = {o}{b}"),
        ("Đường thẳng qua điểm, vuông góc cạnh, cắt phân giác",f"Qua {a}, vuông góc {o}{x}, cắt {o}{t} tại {c}"),
        ("Đường tròn được nêu trong yêu cầu",f"({c}; {c}{a})"),
    ],"Dấu vuông chỉ tại điểm đã cho; chưa đánh dấu tiếp tuyến thứ hai.")

def _isosceles(n):
    p = (
        r"cho duong tron\s*\(\s*(?P<o>[a-z])\s*\)\s+"
        r"di qua\s+(?:ba dinh\s+)?(?P<a>[a-z])\s*,\s*(?P<b>[a-z])\s*(?:,\s*(?:va\s+)?|\s+va\s+)(?P<c>[a-z])\s+"
        r"cua\s+(?:mot\s+)?tam giac(?:\s+(?P=a)(?P=b)(?P=c))?\s+can tai\s+(?P=a)"
        +SEP+GOAL+
        r"duong thang\s+(?:di\s+)?qua\s+(?P=a)\s+(?:va\s+)?song song voi\s+(?P=b)(?P=c)"
        r"\s+la\s+(?:mot\s+)?tiep tuyen\s+(?:cua|voi)\s+(?:duong tron\s*)?\(\s*(?P=o)\s*\)"
    )
    # Common equivalent statement: triangle inscribed in given circle.
    q = (
        r"cho tam giac\s+(?P<a>[a-z])(?P<b>[a-z])(?P<c>[a-z])\s+can tai\s+(?P=a)"
        r"\s*,?\s+noi tiep\s+(?:duong tron\s*)?\(\s*(?P<o>[a-z])\s*\)"
        +SEP+GOAL+
        r"duong thang\s+(?:di\s+)?qua\s+(?P=a)\s+(?:va\s+)?song song voi\s+(?P=b)(?P=c)"
        r"\s+la\s+(?:mot\s+)?tiep tuyen\s+(?:cua|voi)\s+(?:duong tron\s*)?\(\s*(?P=o)\s*\)"
    )
    m=re.fullmatch(p,n) or re.fullmatch(q,n)
    if not m or len(set(m.groupdict().values())) != 4:
        return None
    o,a,b,c=(m[k].upper() for k in ("o","a","b","c"))
    R=4.
    # Three distinct points on a circle; two equal sides by symmetry.
    O,A,B,C=(0.,0.),(0.,R),(-R*math.sqrt(15)/4,-R/4),(R*math.sqrt(15)/4,-R/4)
    spec=spec_base(o,R,{o:O,a:A,b:B,c:C})
    spec["segments"]=[(a,b),(b,c),(c,a)]
    spec["equal_segments"]=[[(a,b),(a,c)]]
    # Draw the candidate line exactly as described, without OA or a right
    # angle mark, which would give away the proof.
    spec["display_lines"]=[((-1.27*R,R),(1.27*R,R))]
    return _mark(spec,"isosceles_inscribed",[
        ("Đường tròn đi qua ba đỉnh",f"({o}) qua {a}, {b}, {c}"),
        ("Tam giác cân tại đỉnh đã cho",f"Tam giác {a}{b}{c} cân tại {a}"),
        ("Đường cần chứng minh là tiếp tuyến",f"Qua {a}, song song {b}{c}"),
    ],"Đường thẳng cần xét được vẽ theo mô tả; chưa đánh dấu vuông góc hay khẳng định tiếp tuyến.")

def _canonical(problem):
    # Transform only well-scoped equivalent notation. Never delete a
    # condition or insert a measurement, and preserve original decimal units.
    n=unicodedata.normalize("NFC",problem).strip()
    n=re.sub(r"^cho\s+đường tròn\s+(?:tâm\s+([A-Za-z])|\(\s*([A-Za-z])\s*\))\s+(?:có\s+)?bán kính\s*(?:R\s*=\s*|bằng\s+|là\s+)?(\d+(?:[.,]\d+)?)\s*cm\b",
             lambda m:f"Cho đường tròn ({m[1] or m[2]}; {m[3]} cm)",n,flags=re.I)
    n=re.sub(r"(?<!\w)Hãy\s+(?=(?:tính|xác định|chứng minh)\b)","",n,flags=re.I)
    n=re.sub(r"\s*[⊥⟂]\s*"," vuông góc với ",n)
    n=re.sub(r"\s*∥\s*"," song song với ",n)
    return n

def _natural_options_existing(problem):
    if not isinstance(problem,str) or not 1<=len(problem)<=6000:
        return {}
    n=_fold(problem)
    for parser in (_bisector,_isosceles):
        result=parser(n)
        if result:
            return result
    canonical=_canonical(problem)
    if canonical==problem.strip():
        from geometry_chapter_v_hotfix import chapter_v_options
        return chapter_v_options(problem)
    # Only independently verified parsers; no permissive legacy matching.
    from geometry_plan_v61 import _verified_local_geometry_existing, GeometryPlanError
    from geometry_practice_v758 import practice_options
    try:
        options=practice_options(canonical)
        if not options:
            options={"Hình theo giả thiết":_verified_local_geometry_existing(canonical)}
    except GeometryPlanError:
        from geometry_chapter_v_hotfix import chapter_v_options
        return chapter_v_options(canonical)
    for spec in options.values():
        spec["analysis_source"]="Quy tắc hình học · chuẩn hóa cách diễn đạt"
        spec["normalized_wording"]=True
    return options

def natural_options(problem):
    # Preserve every accepted construction first; SGK templates are fallback only.
    options = _natural_options_existing(problem)
    if options:
        return options
    from geometry_sgk_chapter_v import sgk_options, strip_empty_image_description
    # The vision workflow appends a verified description even when the image
    # contains only text. Retry the established rules on the unchanged problem
    # statement before the SGK fallback; never discard a real diagram.
    cleaned = strip_empty_image_description(problem)
    if cleaned != problem:
        options = _natural_options_existing(cleaned)
        if options:
            return options
    options = sgk_options(cleaned)
    if options:
        return options
    from geometry_general_fallback import general_options
    options = general_options(cleaned)
    if options or not isinstance(cleaned, str) or not 1 <= len(cleaned) <= 6000:
        return options
    from geometry_sgk_chapter_v import activity_options, textbook_text
    normalized = textbook_text(cleaned)
    # These two symbolic families have no numbered template.
    numbered = re.fullmatch(r"(?:bài\s*)?5\.(21|22)\s*[.:)]?\s+(.+)", normalized, re.I)
    if numbered:
        parser = _isosceles if numbered[1] == "21" else _bisector
        spec = parser(_fold(numbered[2]))
        if spec:
            return spec
    if normalized != cleaned:
        options = (_natural_options_existing(normalized) or sgk_options(normalized)
                   or general_options(normalized))
        if options:
            return options
    return activity_options(cleaned) or activity_options(normalized)

def render_natural_static(spec):
    """A local, self-contained SVG for the two new symbolic constructions."""
    if spec.get("natural_family") not in ("bisector_perpendicular","isosceles_inscribed"):
        raise ValueError("not a supported static family")
    from geometry_geogebra_v60 import drawing_bounds, measurement_layout_geometry
    xmin,xmax,ymin,ymax=drawing_bounds(spec)
    w,h=360,300
    s=min((w-58)/(xmax-xmin),(h-58)/(ymax-ymin))
    cx,cy=(xmin+xmax)/2,(ymin+ymax)/2
    def project(p): return (w/2+(p[0]-cx)*s,h/2-(p[1]-cy)*s)
    def line(a,b,color="#17649c",width=1.9,dash=""):
        x,y=project(a);u,v=project(b)
        return f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{u:.3f}" y2="{v:.3f}" stroke="{color}" stroke-width="{width}" {dash}/>'
    def txt(p,name,dx=0,dy=-9):
        x,y=project(p)
        return f'<text x="{x+dx:.2f}" y="{y+dy:.2f}" font-size="15" text-anchor="middle" fill="#173452">{html.escape(name)}</text>'
    pts=spec["points"]
    fig=['<svg xmlns="http://www.w3.org/2000/svg" width="360" height="300" viewBox="0 0 360 300" role="img" aria-label="Hình minh họa theo giả thiết" style="display:block;margin:auto;max-width:100%;max-height:320px;background:white;border-radius:8px;font-family:Arial,sans-serif">']
    for name,R in spec["circles"]:
        x,y=project(pts[name])
        fig.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{R*s:.3f}" fill="none" stroke="#17649c" stroke-width="1.9"/>')
    for a,b in spec["display_segments"]:
        fig.append(line(a,b))
    for a,b in spec["display_lines"]:
        fig.append(line(a,b,"#486079",1.8,'stroke-dasharray="6 3"' if spec["natural_family"]=="isosceles_inscribed" else ""))
    for a,b in spec["segments"]:
        fig.append(line(pts[a],pts[b]))
    layout=measurement_layout_geometry(spec)
    for mark in layout["right_markers"]+layout["equal_markers"]:
        for a,b in zip(mark,mark[1:]):
            fig.append(line(a,b,"#173452",1.6))
    for name,p in pts.items():
        x,y=project(p)
        fig.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="3" fill="#173452"/>')
        # Place labels consistently relative to the template orientation.
        dx=-11 if p[0]==xmin or (spec["natural_family"]=="bisector_perpendicular" and p==(0.,0.)) else 0
        if spec["natural_family"]=="isosceles_inscribed" and p[1]<0:
            dx=-12 if p[0]<0 else 12
        dy=17 if p[1]<0 else -10
        fig.append(txt(p,name,dx,dy))
    for item in layout["measurements"]:
        fig.append(txt(item["anchor"],item["text"],8,-7))
    fig.append("</svg>")
    return "".join(fig)
