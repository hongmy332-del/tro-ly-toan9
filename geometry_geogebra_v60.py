"""V6 experimental GeoGebra adapter. Only validated numeric data, never AI commands."""
import json
import math
import re
from geometry_diagram_v57 import _diagram_text, _two_circle_measurements

NUM = r"(\d+(?:[.,]\d+)?)"

def number(s):
    x = float(s.replace(",", "."))
    if not math.isfinite(x) or not 0 < x <= 10000:
        raise ValueError("Invalid dimension")
    return x

def _one(text, pattern):
    found = re.findall(pattern, text)
    if not found:
        return None
    values = [number(x) for x in found]
    return values[0] if all(x == values[0] for x in values) else None

def parse_double_tangent_problem(problem):
    """GGB08.1: conservative symbolic O/M/A/B/H family, not free-form AI.
    Parse the hypothesis separately from proof goals; reject extra conditions
    instead of silently omitting them. Coordinates are illustrative only.
    """
    n = _diagram_text(problem)
    n = n.replace("·", "*").replace("×", "*").replace("²", "^2")
    n = re.sub(r"\s*([;,.=()*^])\s*", r"\1", n)
    # Restore spaces after sentence punctuation for the controlled grammar.
    n = re.sub(r"([.,])(?=[a-z])", r"\1 ", n)
    parts = re.split(r"(?<![a-z0-9])([a-d])\)\s*", n)
    if len(parts) not in (7,9) or parts[1::2] != list("abc" if len(parts)==7 else "abcd"):
        return None
    hypothesis = parts[0].strip(" .;")
    pattern = (
        r"cho duong tron\s*\(o;r\)\s*va diem m nam ngoai(?: duong tron)?(?:\s*\(o\))?"
        r"\.\s*tu m ke hai tiep tuyen ma,\s*mb voi duong tron\s*\(o\)"
        r",\s*(?:trong do )?a va b la cac tiep diem"
        r"\.\s*goi h la giao diem cua om va ab"
    )
    if not re.fullmatch(pattern,hypothesis):
        return None
    goals = {parts[i]:parts[i+1].strip(" .;") for i in range(1,len(parts),2)}
    if goals["a"] != "chung minh ma=mb":
        return None
    if goals["b"] != "chung minh om vuong goc voi ab tai h":
        return None
    if not re.fullmatch(r"chung minh oh(?:\*|\.)om=r\^2",goals["c"]):
        return None
    if "d" in goals and not re.fullmatch(
        r"ke duong kinh ac cua duong tron\s*\(o\)\.\s*chung minh bc song song voi om",
        goals["d"]):
        return None
    return {
        "kind":"double_tangent", "R":4, "d":8,
        "symbolic":True, "diameter": "d" in goals,
        "points": ["O","M","A","B","H"] + (["C"] if "d" in goals else []),
        "givens": ["circle_O_R","M_outside","MA_tangent_at_A","MB_tangent_at_B","H_intersection_OM_AB"] + (["AC_diameter_at_part_d"] if "d" in goals else []),
        "parts": list(goals),
    }


def parse_parametric_double_tangent(problem):
    """GGB08.2: extract a constrained family of geometric relations.
    Labels and measures are parameters, not hard-coded exercise identifiers.
    Unrecognized construction clauses are rejected rather than invented.
    """
    n = _diagram_text(problem)
    # Consume balanced simple parenthesized givens before looking for
    # subpart markers. In particular (O; R) must not split at R).
    parts = []
    start = 0
    for marker in re.finditer(r"\([^()]*\)|(?<!\S)([a-z])\)\s*", n):
        if marker.group(1) is None:
            continue
        parts.extend([n[start:marker.start()], marker.group(1)])
        start = marker.end()
    parts.append(n[start:])
    if len(parts) < 3 or len(parts) > 13 or parts[1::2] != list("abcdef"[:(len(parts)-1)//2]):
        return None
    hypothesis = parts[0].strip(" .;")
    pattern = (
        r"cho duong tron\s*\(\s*(?P<o>[a-z])\s*;\s*(?P<radius>r|\d+(?:[.,]\d+)?\s*cm)\s*\)"
        r"\s*va diem (?P<m>[a-z]) nam ngoai(?: duong tron)?(?:\s*\((?P=o)\))?"
        r"(?:\s*(?:sao cho|biet)\s*(?P=o)(?P=m)\s*=\s*(?P<distance>\d+(?:[.,]\d+)?)\s*cm)?"
        r"\.\s*(?:tu|qua) (?P=m) ke hai tiep tuyen (?P=m)(?P<a>[a-z])\s*,\s*(?P=m)(?P<b>[a-z])"
        r"\s*voi duong tron\s*\((?P=o)\)\s*,\s*(?:trong do )?(?P=a) va (?P=b) la cac tiep diem"
        r"\.\s*goi (?P<h>[a-z]) la giao diem cua (?P=o)(?P=m) va (?P=a)(?P=b)"
    )
    match = re.fullmatch(pattern, hypothesis)
    if not match:
        return None
    g = match.groupdict()
    names = {k:g[k].upper() for k in ("o","m","a","b","h")}
    if len(set(names.values())) != 5:
        return None
    symbolic = g["radius"] == "r"
    try:
        R = 4.0 if symbolic else number(re.sub(r"\s*cm$","",g["radius"]))
        if symbolic and g["distance"]:
            return None
        distance_given = g["distance"] is not None
        d = number(g["distance"]) if distance_given else 2*R
        if not R < d <= 10000 or d/R-1 < 1e-8:
            return None
    except (ValueError, TypeError, OverflowError):
        return None
    goals = {parts[i]:parts[i+1].strip(" .;") for i in range(1,len(parts),2)}
    diameter_part = None
    for part, goal in goals.items():
        # A diameter may be introduced in a subpart; never infer it from a
        # proof conclusion. The other statements are goals, not constraints.
        diam = re.fullmatch(r"ke duong kinh "+g["a"]+r"([a-z]) cua duong tron\s*\("+g["o"]+r"\)\.\s*(.+)", goal)
        if diam:
            if diameter_part is not None or diam[1].upper() in names.values():
                return None
            names["c"] = diam[1].upper()
            diameter_part = part
            goal = diam[2]
        if not re.fullmatch(r"(?:chung minh|tinh(?: do dai)?|so sanh|xac dinh)\s+[^.;!?]+",goal):
            return None
        if re.search(r"\b(?:ke|goi|lay|biet|sao cho|cat|ve them|gia su)\b",goal):
            return None
    return {"kind":"double_tangent_param","R":R,"d":d,
            "symbolic":symbolic,"distance_given":distance_given,
            "names":names,"diameter":diameter_part is not None,
            "diameter_part":diameter_part,"parts":list(goals)}


def _parametric_points(spec):
    R,d = float(spec["R"]),float(spec["d"])
    names = spec["names"]
    keys = {"o","m","a","b","h"} | ({"c"} if spec["diameter"] else set())
    if set(names) != keys or len(set(names.values())) != len(keys) or any(
        not isinstance(v,str) or not re.fullmatch(r"[A-Z]",v) for v in names.values()):
        raise ValueError("point names")
    if not (math.isfinite(R) and math.isfinite(d) and 0 < R < d <= 10000 and d/R-1 >= 1e-8):
        raise ValueError("dimensions")
    if type(spec["symbolic"]) is not bool or type(spec["distance_given"]) is not bool:
        raise ValueError("given flags")
    if spec["symbolic"] and spec["distance_given"]:
        raise ValueError("unsupported symbolic dimensions")
    x=R*(R/d)
    y=R*math.sqrt(1-(R/d)**2)
    if not math.isclose(math.hypot(x,y),R,rel_tol=1e-10) or not math.isclose(
        (x/R)*((d-x)/d)-(y/R)*(y/d),0,abs_tol=1e-10):
        raise ValueError("tangency")
    return names,x,y


def _construction_options_existing(problem, existing=None):
    """Conservative matching for validated numeric and symbolic families."""
    from geometry_practice_v758 import practice_options
    practice = practice_options(problem)
    if practice:
        return practice
    from geometry_extended_v61 import parse_extended_geometry
    from geometry_plan_v61 import GeometryPlanError
    from geometry_constraints_v63 import verified_constraint_geometry
    try:
        extended=parse_extended_geometry(problem,include_arcs=False)
        if extended is not None:
            return {"Hình theo giả thiết":extended}
    except GeometryPlanError:
        try:
            general=verified_constraint_geometry(problem)
            if general is not None:
                return {"Hình theo giả thiết":general}
        except GeometryPlanError:
            pass
        return {}
    # A complete new constraint graph must take precedence over partial
    # legacy illustration matching, but never replace exact V6.1 families.
    try:
        general=verified_constraint_geometry(problem)
        if general is not None:
            return {"Hình theo giả thiết":general}
    except GeometryPlanError:
        pass
    complex_spec = parse_double_tangent_problem(problem)
    if complex_spec:
        return {"Hình chung hai tiếp tuyến (các câu a–d)" if complex_spec["diameter"] else "Hình chung hai tiếp tuyến (các câu a–c)": complex_spec}
    parametric = parse_parametric_double_tangent(problem)
    if parametric:
        return {"Hình chung hai tiếp tuyến (theo giả thiết)": parametric}
    n = _diagram_text(problem)
    if "hai tiep tuyen" in n:
        return {}  # do not substitute a simpler unrelated figure
    options = {}
    try:
        if existing and existing.get("kind") == "two_circles":
            R, r, d = _two_circle_measurements(problem) or (None, None, None)
            if R is not None and r is not None and d is not None and 0 < R <= 10000 and 0 < r <= 10000 and 0 <= d <= 10000:
                is_annulus = "vanh khuyen" in n and "dong tam" in n and "ban kinh" in n and R != r
                if is_annulus and d == 0 and "vi tri tuong doi" not in n:
                    options["Hình vành khuyên (hai bán kính đã cho)"] = {"kind":"annulus","R":max(R,r),"r":min(R,r)}
                else:
                    options["Hai đường tròn"] = {"kind":"two_circles","R":R,"r":r,"d":d}
                    if is_annulus:
                        options["Hình vành khuyên (hai bán kính đã cho)"] = {"kind":"annulus","R":max(R,r),"r":min(R,r)}
            return options
        # Explicit labels only. Avoid guessing a point from an unrelated clause.
        R = _one(n, r"\(\s*o\s*;\s*" + NUM + r"\s*cm\s*\)")
        if R is None:
            return options
        d = _one(n, r"\boa\s*=\s*" + NUM + r"\s*cm\b")
        if d is not None and d > R and "diem a nam ngoai" in n and "tiep tuyen ab" in n and "b la tiep diem" in n:
            options["Tiếp tuyến AB tại B"] = {"kind":"tangent","R":R,"d":d}
        angle = _one(n, r"\bcung\s+ab\s+co\s+so\s+do\s+" + NUM + r"\s*(?:°|do\b)")
        if angle is not None and angle < 360 and ("hinh quat" in n or "do dai cung" in n):
            options["Cung AB và hình quạt OAB"] = {"kind":"sector","R":R,"angle":angle}
    except (ValueError, TypeError, OverflowError):
        return {}
    return options

def construction_options(problem, existing=None):
    """Use established constructions before new fully matched variants."""
    options = _construction_options_existing(problem, existing)
    if options:
        # The legacy numeric pair uses fixed labels O/P. Replace only that
        # generic result when a complete explicit-named pair has been parsed;
        # the other established constructions are preserved byte-for-byte.
        if len(options)==1 and next(iter(options.values())).get("kind")=="two_circles":
            from geometry_chapter_v_relations import relation_options
            from geometry_sgk_chapter_v import strip_empty_image_description, textbook_text
            cleaned = strip_empty_image_description(problem)
            named = relation_options(cleaned)
            if not named and isinstance(cleaned, str) and len(cleaned) <= 6000:
                named = relation_options(textbook_text(cleaned))
            if len(named)==1 and next(iter(named.values())).get("chapter_geometry")=="circle_pair":
                return named
        return options
    from geometry_natural_v763 import natural_options
    return natural_options(problem)


def commands(spec):
    k = spec["kind"]
    if k == "structured":
        from geometry_plan_v61 import structured_commands
        result = structured_commands(spec)
        if (spec.get("sgk_case") or spec.get("chapter_geometry")):
            from geometry_sgk_chapter_v import arc_commands
            result += arc_commands(spec)
        return result
    R = float(spec["R"])
    if not math.isfinite(R) or not 0 < R <= 10000:
        raise ValueError("radius")
    f = lambda v: format(v, ".12f").rstrip("0").rstrip(".") or "0"
    out = ["O=(0,0)", f"c=Circle(O,{f(R)})"]
    if k == "double_tangent_param":
        n,x,y = _parametric_points(spec)
        o,m,a,b,h = (n[k] for k in ("o","m","a","b","h"))
        ds,rs = f(float(spec["d"])),f(R)
        xe,ye = f"({rs}^2/{ds})",f"({rs}*sqrt(1-({rs}/{ds})^2))"
        out = [f"{o}=(0,0)", f"c=Circle({o},{rs})", f"{m}=({ds},0)",
               f"{a}=({xe},{ye})",f"{b}=({xe},-{ye})",
               f"s=Segment({m},{a})",f"u=Segment({m},{b})",
               f"v=Segment({o},{m})",f"w=Segment({a},{b})",f"{h}=({xe},0)"]
        if spec["diameter"]:
            z=n["c"]
            out += [f"{z}=(-{xe},-{ye})",f"j=Segment({a},{z})",f"k=Segment({b},{z})"]
        else:
            out += [f"j=Segment({o},{a})"]
    elif k == "double_tangent":
        # Fixed representative layout for symbolic givens, never interpreted
        # as measured data. Exact coordinates retain the tangent constraints.
        if R != 4 or spec.get("d") != 8 or spec.get("symbolic") is not True or type(spec.get("diameter")) is not bool:
            raise ValueError("unsupported symbolic layout")
        out += ["M=(8,0)","A=(2,2*sqrt(3))","B=(2,-2*sqrt(3))",
                "s=Segment(M,A)","u=Segment(M,B)","v=Segment(O,M)",
                "w=Segment(A,B)","H=(2,0)"]
        if spec["diameter"]:
            out += ["C=(-2,-2*sqrt(3))","j=Segment(A,C)","k=Segment(B,C)"]
    elif k == "two_circles":
        r,d = float(spec["r"]),float(spec["d"])
        if not (0 < r <= 10000 and 0 <= d <= 10000): raise ValueError("dimensions")
        out += [f"P=({f(d)},0)",f"e=Circle(P,{f(r)})"]
    elif k == "annulus":
        r = float(spec["r"])
        if not 0 < r < R: raise ValueError("inner radius")
        out += [f"e=Circle(O,{f(r)})",f"f=Circle(O,{f(r)})"]
    elif k == "tangent":
        d = float(spec["d"])
        if not R < d <= 10000: raise ValueError("distance")
        x=R*R/d
        y=R*math.sqrt(max(0,1-(R/d)**2))
        out += [f"A=({f(d)},0)", f"B=({f(x)},{f(y)})","s=Segment(A,B)","u=Segment(O,A)"]
    elif k == "sector":
        a = float(spec["angle"])
        if not 0 < a < 360: raise ValueError("angle")
        t=math.radians(a)
        out += [f"A=({f(R)},0)",f"B=({f(R*math.cos(t))},{f(R*math.sin(t))})","u=Segment(O,A)","v=Segment(O,B)","w=CircularSector(O,A,B)"]
    else:
        raise ValueError("unsupported")
    return out

def drawing_bounds(spec):
    """Bounds of actual given geometry, independent of screen aspect ratio."""
    commands(spec)  # validate dimensions and kind
    R = float(spec["R"])
    xmin, xmax = -R, R
    if spec["kind"] == "structured":
        pts=list(spec["points"].values())
        for name,radius in spec.get("circles",[(spec["center"],R)]):
            x,y=spec["points"][name]
            pts.extend([(x-radius,y-radius),(x+radius,y+radius)])
        for a,b in spec.get("display_lines",[])+spec.get("display_segments",[]):
            pts.extend((a,b))
        if (spec.get("sgk_case") or spec.get("chapter_geometry")):
            from geometry_sgk_chapter_v import arc_points
            for entry in spec.get("sgk_arcs",[]):
                pts.extend(arc_points(entry))
        if spec.get("chapter_geometry")=="concentric":
            # Reserve space for the ordered radius key, without adding fake objects.
            pts.extend((x+R*.35,y) for _,x,y in spec["annotations"])
        return [min(p[0] for p in pts),max(p[0] for p in pts),min(p[1] for p in pts),max(p[1] for p in pts)]
    if spec["kind"] in ("tangent","double_tangent","double_tangent_param"):
        xmax = float(spec["d"])
    elif spec["kind"] == "two_circles":
        d, r = float(spec["d"]), float(spec["r"])
        xmin, xmax = min(xmin, d-r), max(xmax, d+r)
        R = max(R,r)
    return [xmin, xmax, -R, R]


def given_annotations(spec):
    """Only input givens, never calculated answers. Fixed automatic drawings."""
    commands(spec)
    R = float(spec["R"])
    fmt = lambda v: format(v, ".12g")
    pos = lambda x,y: f"({fmt(x)},{fmt(y)})"
    def label(name, value, x, y):
        return f'{name}=Text("{value}",{pos(x,y)})'
    kind = spec["kind"]
    if kind == "structured":
        from geometry_plan_v61 import structured_annotations
        return structured_annotations(spec)
    if kind == "double_tangent_param":
        n,x,y = _parametric_points(spec)
        d=float(spec["d"])
        result=[label("t1","R" if spec["symbolic"] else f"{fmt(R)} cm",x/2-.40*R,y/2+.07*R)]
        if spec["distance_given"]:
            result.append(label("t2",f"{fmt(d)} cm",.48*d,-.16*R))
        return result
    if kind == "two_circles":
        r, d = float(spec["r"]), float(spec["d"])
        scale = max(R, r)
        result = [
            f"q1=Segment(O,{pos(0,R)})",
            f"q2=Segment(P,{pos(d,-r)})",
            label("t1",f"{fmt(R)} cm",-.48*R,.53*R),
            label("t2",f"{fmt(r)} cm",d+.08*r,-.55*r),
        ]
        # A zero-length center segment would be misleading for concentric circles.
        if d > 0:
            result += [
                "q3=Segment(O,P)",
                label("t3",f"{fmt(d)} cm",.23*d,-.12*scale),
            ]
        return result
    if kind == "annulus":
        r = float(spec["r"])
        return [
            f"q1=Segment(O,{pos(R,0)})",
            f"q2=Segment(O,{pos(0,-r)})",
            label("t1",f"{fmt(R)} cm",.46*R,.07*R),
            label("t2",f"{fmt(r)} cm",.07*R,-.58*r),
        ]
    if kind == "sector":
        angle = float(spec["angle"])
        t = math.radians(angle)
        # Radius below OA; angle inside sector along its bisector.
        return [
            label("t1",f"{fmt(R)} cm",.32*R,-.13*R),
            label("t2",f"{fmt(angle)}°",.40*R*math.cos(t/2)-.08*R,.40*R*math.sin(t/2)),
            "a1=CircularArc(O,A,B)",
            f"a2=CircularArc(O,{pos(.22*R,0)},{pos(.22*R*math.cos(t),.22*R*math.sin(t))})",
        ]
    if kind == "tangent":
        d = float(spec["d"])
        return [
            label("t1",f"OA = {fmt(d)} cm",.30*d,-.13*R),
            label("t2",f"R = {fmt(R)} cm",-.65*R,-.50*R),
        ]
    return []


def given_summary(spec):
    commands(spec)
    fmt = lambda v: format(float(v), ".12g")
    R = fmt(spec["R"])
    kind = spec["kind"]
    if kind == "structured":
        return "Hình theo giả thiết đã đối chiếu; " + ("vị trí hoặc kích thước chưa cho chỉ minh họa." if spec["illustrative"] else "dữ kiện số theo đề.")
    if kind == "double_tangent_param":
        n,_,_ = _parametric_points(spec)
        o,m,a,b,h=(n[k] for k in ("o","m","a","b","h"))
        result = f"Tâm {o} · Bán kính " + ("R (chưa cho số đo)" if spec["symbolic"] else f"{R} cm")
        result += f" · {m} nằm ngoài ({o})"
        if spec["distance_given"]:
            result += f" · {o}{m} = {fmt(spec['d'])} cm"
        result += f" · {h} là giao điểm {o}{m} và {a}{b}"
        if spec["diameter"]:
            result += f" · {a}{n['c']} là đường kính (câu {spec['diameter_part']})"
        if not spec["distance_given"]:
            result += " · Vị trí điểm ngoài chỉ minh họa."
        return result
    if kind == "double_tangent":
        return "Bán kính R (chưa cho số đo) · M nằm ngoài (O) · H là giao điểm OM và AB" + (" · AC là đường kính (câu d)" if spec["diameter"] else "") + " · Hình minh họa, không có số đo giả định trên hình."
    if kind == "sector":
        return f"Bán kính: {R} cm · Số đo cung AB: {fmt(spec['angle'])}°"
    if kind == "tangent":
        return f"Bán kính: {R} cm · OA = {fmt(spec['d'])} cm"
    r = fmt(spec["r"])
    if kind == "annulus":
        return f"Hai bán kính: {R} cm và {r} cm"
    return f"R = {R} cm · r = {r} cm · OO′ = {fmt(spec['d'])} cm"


def measurement_layout_geometry(spec):
    """Validated geometry primitives for screen-space measurement labels."""
    k=spec["kind"]
    R=float(spec["R"])
    pts={"O":(0.,0.)}
    circles=[((0.,0.),R)]
    if k=="structured":
        pts={p:tuple(v) for p,v in spec["points"].items()}
        circles=[(pts[o],radius) for o,radius in spec.get("circles",[(spec["center"],R)])]
    elif k in ("double_tangent","double_tangent_param"):
        if k=="double_tangent":
            n={"o":"O","m":"M","a":"A","b":"B","h":"H","c":"C"}
            x,y=2.,2*math.sqrt(3)
        else:
            n,x,y=_parametric_points(spec)
        pts={n["o"]:(0.,0.),n["m"]:(float(spec["d"]),0.),n["a"]:(x,y),n["b"]:(x,-y),n["h"]:(x,0.)}
        if spec["diameter"]:
            pts[n["c"]]=(-x,-y)
    elif k=="tangent":
        d=float(spec["d"])
        pts.update(A=(d,0.),B=(R*R/d,R*math.sqrt(1-(R/d)**2)))
    elif k=="sector":
        t=math.radians(float(spec["angle"]))
        pts.update(A=(R,0.),B=(R*math.cos(t),R*math.sin(t)))
    elif k=="two_circles":
        pts["P"]=(float(spec["d"]),0.)
        circles.append((pts["P"],float(spec["r"])))
    elif k=="annulus":
        circles.append(((0.,0.),float(spec["r"])))
    lines=[]
    for (x,y),r in circles:
        # Polyline approximates the circumference for collision detection.
        poly=[(x+r*math.cos(i*math.tau/128),y+r*math.sin(i*math.tau/128)) for i in range(129)]
        lines.extend(zip(poly,poly[1:]))
    if k=="sector":
        t=math.radians(float(spec["angle"]))
        poly=[(.22*R*math.cos(i*t/64),.22*R*math.sin(i*t/64)) for i in range(65)]
        lines.extend(zip(poly,poly[1:]))
    annotations=given_annotations(spec)
    nums=r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
    endpoint=r"(?:[A-Z]|\("+nums+r","+nums+r"\))"
    def point(token):
        if token in pts:
            return pts[token]
        return tuple(float(v) for v in token[1:-1].split(","))
    for cmd in commands(spec)+annotations:
        m=re.fullmatch(r"[a-z]\w*=Segment\(("+endpoint+r"),("+endpoint+r")\)",cmd)
        if m:
            lines.append((point(m[1]),point(m[2])))
    if k=="structured":
        lines.extend(spec.get("display_lines",[]))
    angle_markers=[]; sweep_markers=[]; sector_polygons=[]; arc_highlights=[]; annulus_rings=[]
    if k=="structured" and (spec.get("sgk_case") or spec.get("chapter_geometry")):
        from geometry_sgk_chapter_v import arc_points
        for entry in spec.get("sgk_arcs",[]):
            poly=arc_points(entry)
            lines.extend(zip(poly,poly[1:]))
        sector_polygons.extend(spec.get("sgk_polygons",[]))
    if k=="structured":
        sectors=spec.get("sector_highlights",[])
        for a,o,b,deg in spec.get("central_angles",[]):
            x,y=pts[o]
            start=math.atan2(pts[a][1]-y,pts[a][0]-x)
            sweep=math.radians(deg)
            def arc(radius):
                return [(x+radius*math.cos(start+sweep*i/64),y+radius*math.sin(start+sweep*i/64)) for i in range(65)]
            inner=arc(.22*R)
            outer=arc(R)
            angle_markers.append(inner)
            lines.extend(zip(inner,inner[1:]))
            arc_highlights.append(outer)
            if (a,o,b,deg) in sectors:
                sector_polygons.append([pts[o],*outer])
        # A major arc measure is not an ordinary central angle. The compact
        # concentric sweep indicator illustrates the given major arc only.
        # Keep its geometry and semantics separate from angle_markers.
        for a,o,b,deg in spec.get("major_arcs",[]):
            x,y=pts[o]
            start=math.atan2(pts[a][1]-y,pts[a][0]-x)
            sweep=math.radians(deg)
            outer=[(x+R*math.cos(start+sweep*i/128),y+R*math.sin(start+sweep*i/128)) for i in range(129)]
            inner=[(x+.19*R*math.cos(start+sweep*i/128),y+.19*R*math.sin(start+sweep*i/128)) for i in range(129)]
            sweep_markers.append(inner)
            lines.extend(zip(inner,inner[1:]))
            arc_highlights.append(outer)
            if (a,o,b,deg) in sectors:
                sector_polygons.append([pts[o],*outer])
        # A complementary sector may be requested, but its derived number
        # is not an annotation. Only the actual requested region is shaded.
        given=spec.get("central_angles",[])+spec.get("major_arcs",[])
        for a,o,b,deg in sectors:
            if (a,o,b,deg) in given: continue
            x,y=pts[o];start=math.atan2(pts[a][1]-y,pts[a][0]-x)
            sweep=math.radians(deg)
            outer=[(x+R*math.cos(start+sweep*i/128),y+R*math.sin(start+sweep*i/128)) for i in range(129)]
            sector_polygons.append([pts[o],*outer])
        if spec.get("annulus"):
            o=spec["center"];x,y=pts[o]
            for radius in spec["annulus"]:
                annulus_rings.append([(x+radius*math.cos(i*math.tau/128),y+radius*math.sin(i*math.tau/128)) for i in range(129)])
    right_markers=[]
    if k=="structured":
        triples=[(pts[p],pts[h],pts[q]) for p,h,q in spec.get("right_angles",[])]
        triples.extend(spec.get("given_right_angle_coords",[]))
        for P,H,Q in triples:
            a,b=math.dist(P,H),math.dist(Q,H)
            if min(a,b)<=0: continue
            size=min(.13*R,.25*a,.25*b)
            u=tuple((P[i]-H[i])*size/a for i in range(2))
            v=tuple((Q[i]-H[i])*size/b for i in range(2))
            first=tuple(H[i]+u[i] for i in range(2))
            corner=tuple(H[i]+u[i]+v[i] for i in range(2))
            last=tuple(H[i]+v[i] for i in range(2))
            right_markers.append([first,corner,last])
            lines.extend([(first,corner),(corner,last)])
    equal_markers=[]
    if k=="structured":
        for group_index, group in enumerate(spec.get("equal_segments",[])):
            # Distinct tick counts distinguish independent equality groups.
            # Limit to three groups to keep small diagrams readable.
            if group_index>=3: break
            for a,b in group:
                P,Q=pts[a],pts[b]
                length=math.dist(P,Q)
                if length<=0: continue
                ux,uy=(Q[0]-P[0])/length,(Q[1]-P[1])/length
                half=min(.035*R,.09*length)
                for j in range(group_index+1):
                    shift=(j-group_index/2)*half*1.3
                    mx=(P[0]+Q[0])/2+shift*ux
                    my=(P[1]+Q[1])/2+shift*uy
                    tick=[(mx-half*uy,my+half*ux),(mx+half*uy,my-half*ux)]
                    equal_markers.append(tick);lines.append(tuple(tick))
    names=[]
    if k=="structured":
        names=spec.get("annotation_names",[])
    elif k=="two_circles":
        names=[f"R = {R:g} cm",f"r = {float(spec['r']):g} cm",f"OO′ = {float(spec['d']):g} cm"]
    elif k=="annulus":
        names=[f"R = {R:g} cm",f"r = {float(spec['r']):g} cm"]
    elif k=="sector":
        names=[f"R = {R:g} cm",f"Cung AB = {float(spec['angle']):g}°"]
    elif k=="double_tangent_param":
        names=["R" if spec["symbolic"] else f"R = {R:g} cm",f"{n['o']}{n['m']} = {float(spec['d']):g} cm"]
    measurements=[]
    for cmd in annotations:
        m=re.fullmatch(r't\d+=Text\("([^"]+)",\(('+nums+r'),('+nums+r')\)\)',cmd)
        if m:
            i=len(measurements)
            anchor=[float(m[2]),float(m[3])]
            attachment=None
            description=names[i] if i<len(names) else m[1]
            if k=="structured" and m[1].startswith("R = "):
                center=pts[spec["center"]]
                radial=[]
                for a,b in spec["segments"]:
                    u,v=pts[a],pts[b]
                    if math.dist(u,center)<1e-9*R and math.isclose(math.dist(v,center),R,rel_tol=1e-8):
                        radial.append(v)
                    elif math.dist(v,center)<1e-9*R and math.isclose(math.dist(u,center),R,rel_tol=1e-8):
                        radial.append(u)
                    elif math.isclose(math.dist(u,v),2*R,rel_tol=1e-8) and math.dist(((u[0]+v[0])/2,(u[1]+v[1])/2),center)<1e-8*R:
                        radial.extend((u,v))
                if radial:
                    target=max(radial,key=lambda p:min((math.dist(((p[0]+center[0])/2,(p[1]+center[1])/2),q) for q in pts.values() if q!=center and q!=p),default=R))
                    anchor=[(target[0]+center[0])/2,(target[1]+center[1])/2]
                    attachment=[center,target]
            if k=="structured" and attachment is None:
                # Measurements carry the exact named segment from the compiler.
                match=re.fullmatch(r"([A-Z])([A-Z]) = .+ cm",description)
                if match and match[1] in pts and match[2] in pts and any(
                    {a,b}=={match[1],match[2]} for a,b in spec["segments"]):
                    attachment=[pts[match[1]],pts[match[2]]]
            if k=="structured" and i<len(spec.get("measurement_attachments",[])):
                attachment=spec["measurement_attachments"][i] or attachment
            arc_attachment=None
            if k=="structured":
                match=re.fullmatch(r"Cung (lớn|nhỏ) ([A-Z])([A-Z]) = .+°",description)
                if match:
                    is_major=match[1]=="lớn"
                    source=spec.get("major_arcs" if is_major else "central_angles",[])
                    for a,o,b,deg in source:
                        if (a,b)==(match[2],match[3]):
                            arc_attachment={"center":pts[o],"start":pts[a],
                                "sweep":math.radians(deg),"preferred":.30 if is_major else .76,
                                "marker_ratio":.19 if is_major else None}
                            break
            if k=="structured" and spec.get("constraint_engine")=="v63" and arc_attachment is None:
                match=re.fullmatch(r"Góc ([A-Z])([A-Z])([A-Z]) = .+°",description)
                if match:
                    for a,o,b,deg in spec.get("central_angles",[]):
                        if (a,o,b)==tuple(match.groups()):
                            arc_attachment={"center":pts[o],"start":pts[a],
                                "sweep":math.radians(deg),"preferred":.48,
                                "central_angle":True}
                            break
            measurements.append({"text":m[1],"anchor":anchor,
                "description":description,"attachment":attachment,"arc_attachment":arc_attachment})
    layout={"points":list(pts.values()),"named_points":pts,"lines":lines,"measurements":measurements,"right_markers":right_markers,"equal_markers":equal_markers,"angle_markers":angle_markers,"sweep_markers":sweep_markers,"annulus_rings":annulus_rings,"sector_polygons":sector_polygons,"arc_highlights":arc_highlights}
    if k=="structured" and (spec.get("sgk_case") or spec.get("chapter_geometry")):
        aliases=spec.get("sgk_label_aliases",{})
        if any(k not in pts or not re.fullmatch(r"[A-Z]′?" if not spec.get("chapter_geometry") else r"[A-Z]′?|[A-Z] = [A-Z]",v) for k,v in aliases.items()):
            raise ValueError("invalid SGK point label")
        layout["point_aliases"]=aliases
    return layout


def render_geogebra(spec):
    cmds = commands(spec)
    # No student text, code or identifiers enter the iframe.
    payload = json.dumps(cmds, ensure_ascii=True)
    bounds = json.dumps(drawing_bounds(spec), allow_nan=False)
    annotations = json.dumps([cmd for cmd in given_annotations(spec) if "=Text(" not in cmd], ensure_ascii=True)
    layout=measurement_layout_geometry(spec)
    layout["illustrative_dimensions"]=(bool(spec.get("illustrative_dimensions",False)) or spec["kind"]=="double_tangent" or
        (spec["kind"]=="double_tangent_param" and not spec["distance_given"]) or
        (spec["kind"]=="structured" and not spec.get("circles") and not any(item["text"].startswith("R = ") for item in layout["measurements"])))
    layout_data = json.dumps(layout, ensure_ascii=True, allow_nan=False)
    from pathlib import Path
    layout_js = Path(__file__).with_name("geometry_label_layout_v61.js").read_text(encoding="utf-8")
    return """<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{margin:0;font:13px system-ui,sans-serif}#status:not([hidden]){padding:5px 0}#stage{position:relative;display:inline-block;max-width:100%;vertical-align:top}#ggb{overflow:hidden;pointer-events:none}#measurements{position:absolute;inset:0;pointer-events:none;overflow:hidden} .point-name,.measurement{position:absolute;white-space:nowrap;font:14px Arial,sans-serif;color:#143452;line-height:18px}#givens{color:#173a59;padding:4px 0;line-height:1.35}#fit{margin:4px 0}</style>
<div id="status" role="status">Đang tải GeoGebra…</div><div id="stage"><div id="ggb"></div><div id="local-fallback" hidden></div><div id="measurements" aria-label="Số đo trên hình"></div></div><div id="givens" hidden></div>
<button id="fit" type="button" disabled>Đưa hình về đúng tỉ lệ</button>
<script src="https://www.geogebra.org/apps/deployggb.js"></script>
<script>
const status=document.getElementById('status'), fit=document.getElementById('fit');
const cmds=PAYLOAD, bounds=BOUNDS, labels=ANNOTATIONS, kind=KIND, layoutData=LAYOUTDATA;
LAYOUTSCRIPT
const overlay=document.getElementById("measurements"), overflow=document.getElementById("givens");
function placeMeasurements(view){
 overlay.replaceChildren(); overflow.replaceChildren(); overflow.hidden=true;
 const {w,h,cx,cy,unitsPerPixel}=view;
 const project=([x,y])=>[w/2+(x-cx)/unitsPerPixel,h/2-(y-cy)/unitsPerPixel];
 const obstacles={points:layoutData.points.map(project),lines:layoutData.lines.map(line=>line.map(project))};
 const marks=document.createElementNS("http://www.w3.org/2000/svg","svg");
 marks.setAttribute("width",String(w));marks.setAttribute("height",String(h));
 marks.style.position="absolute";marks.style.inset="0";overlay.appendChild(marks);
 if(layoutData.annulus_rings.length){
   const ring=document.createElementNS("http://www.w3.org/2000/svg","path");
   ring.setAttribute("d",layoutData.annulus_rings.map(poly=>"M "+poly.map(p=>project(p).join(",")).join(" L ")+" Z").join(" "));
   ring.setAttribute("fill","#397ab9");ring.setAttribute("fill-opacity","0.12");
   ring.setAttribute("fill-rule","evenodd");marks.appendChild(ring);
 }
 for(const sector of layoutData.sector_polygons){
   const poly=document.createElementNS("http://www.w3.org/2000/svg","polygon");
   poly.setAttribute("points",sector.map(p=>project(p).join(",")).join(" "));
   poly.setAttribute("fill","#397ab9");poly.setAttribute("fill-opacity","0.12");
   poly.setAttribute("stroke","none");marks.appendChild(poly);
 }
 for(const [arcs,color,thickness] of [[layoutData.arc_highlights,"#1e69aa","2.5"],[layoutData.angle_markers,"#173a59","1.4"],[layoutData.sweep_markers,"#2866a0","1.4"]]){
   for(const arc of arcs){
     const line=document.createElementNS("http://www.w3.org/2000/svg","polyline");
     line.setAttribute("points",arc.map(p=>project(p).join(",")).join(" "));
     line.setAttribute("fill","none");line.setAttribute("stroke",color);
     line.setAttribute("stroke-width",thickness);marks.appendChild(line);
   }
 }
 for(const marker of [...layoutData.right_markers,...layoutData.equal_markers]){
   const line=document.createElementNS("http://www.w3.org/2000/svg","polyline");
   line.setAttribute("points",marker.map(p=>project(p).join(",")).join(" "));
   line.setAttribute("fill","none");line.setAttribute("stroke","#173a59");
   line.setAttribute("stroke-width","1.4");
   // Keep all given geometry; a thin white outline separates the marker
   // from an intersecting chord rather than erasing the chord itself.
   const halo=line.cloneNode(true);
   halo.setAttribute("stroke","white");halo.setAttribute("stroke-width","3.8");
   halo.setAttribute("stroke-linejoin","round");marks.appendChild(halo);
   marks.appendChild(line);
 }
 if(kind==='structured'){
   const pointNames=Object.entries(layoutData.named_points);
   const nameElements=pointNames.map(([name])=>{
     const span=document.createElement("span");span.className="point-name";span.textContent=layoutData.point_aliases?.[name]??name;
     span.style.visibility="hidden";overlay.appendChild(span);return span;
   });
   const nameItems=pointNames.map(([name,p],i)=>({
     point:project(p),w:Math.ceil(nameElements[i].getBoundingClientRect().width)+2,
     h:Math.ceil(nameElements[i].getBoundingClientRect().height)+2
   }));
   let namePositions=layoutPointNames(nameItems,obstacles,w,h);
   if(namePositions.some(p=>!p)){
     for(const el of nameElements){el.style.fontSize="12px";el.style.lineHeight="15px";}
     const smaller=nameItems.map((item,i)=>({...item,w:Math.ceil(nameElements[i].getBoundingClientRect().width)+2,h:Math.ceil(nameElements[i].getBoundingClientRect().height)+2}));
     namePositions=layoutPointNames(smaller,obstacles,w,h);
   }
   if(namePositions.some(p=>!p))throw Error("point label placement");
   namePositions.forEach((p,i)=>{
     const el=nameElements[i];el.style.left=p.x+"px";el.style.top=p.y+"px";el.style.visibility="visible";
   });
   obstacles.nameBoxes=namePositions;
 }
 const elements=layoutData.measurements.map(item=>{
   const span=document.createElement("span");span.className="measurement";span.textContent=item.text;span.setAttribute("aria-label",item.description);
   // Keep the given major-arc label compact beside its center sweep.
   // Keep the usual size for central angles and segment measurements.
   if(item.arc_attachment && item.arc_attachment.marker_ratio){
     span.style.fontSize="12px";span.style.lineHeight="13px";
   }
   span.style.visibility="hidden";overlay.appendChild(span);return span;
 });
 const items=layoutData.measurements.map((item,i)=>({anchor:project(item.anchor),attachment:item.attachment?item.attachment.map(project):null,arcAttachment:item.arc_attachment?{center:project(item.arc_attachment.center),start:project(item.arc_attachment.start),sweep:item.arc_attachment.sweep,preferred:item.arc_attachment.preferred,marker_ratio:item.arc_attachment.marker_ratio,central_angle:item.arc_attachment.central_angle}:null,w:Math.ceil(elements[i].getBoundingClientRect().width)+2,h:Math.ceil(elements[i].getBoundingClientRect().height)+2}));
 let positions=layoutMeasurementLabels(items,obstacles,w,h);
 if(kind==='structured' && positions.some(p=>!p)){
   for(const el of elements){el.style.fontSize="12px";el.style.lineHeight="15px";}
   const compactItems=items.map((item,i)=>({...item,w:Math.ceil(elements[i].getBoundingClientRect().width)+2,h:Math.ceil(elements[i].getBoundingClientRect().height)+2}));
   const retry=layoutCompactMeasurements(items,compactItems,obstacles,w,h);
   positions=retry.positions;
   if(!retry.compact)elements.forEach((el,i)=>{
     const arc=layoutData.measurements[i].arc_attachment;
     el.style.fontSize=arc&&arc.marker_ratio?"12px":"14px";
     el.style.lineHeight=arc&&arc.marker_ratio?"13px":"18px";
   });
 }
 if(kind==='structured' && positions.some(p=>!p)){
   const tightItems=items.map((item,i)=>{
     const el=elements[i];
     if(!positions[i]){
       el.style.fontSize="12px";el.style.lineHeight="13px";
     }
     const rect=el.getBoundingClientRect();
     return {...item,w:Math.ceil(rect.width)+1,h:Math.ceil(rect.height)+1};
   });
   positions=layoutTightMeasurements(tightItems,positions,obstacles,w,h);
 }
 const missing=[];
 positions.forEach((p,i)=>{const el=elements[i];if(!p){el.remove();missing.push(layoutData.measurements[i].description);return;}
   el.style.left=p.x+"px";el.style.top=p.y+"px";el.style.visibility="visible";
 });
 if(missing.length){overflow.textContent=missing.join(" · ");overflow.hidden=false;}
 return missing.length;
}
// Keep the already verified structured figure available if the external
// script or applet fails. Reuse the same geometry and label-placement code;
// never render a guessed or unreviewed plan as a success.
const localFallback=document.getElementById("local-fallback");
// GeoGebra may shrink a minimum-size logical graphics view to fit its host.
// Project once in logical units, then map the entire annotation layer to
// the visible canvas in CSS pixels (never the HiDPI backing-store size).
let stopTracking=()=>{};
function resetOverlay(){
 stopTracking();stopTracking=()=>{};
 for(const prop of ['width','height','transform','transform-origin'])overlay.style.removeProperty(prop);
}
function trackGraphics(view){
 resetOverlay();
 const host=document.getElementById('ggb'),stage=document.getElementById('stage');
 const {w,h}=view;
 function align(){
   const frame=stage.getBoundingClientRect();
   const boxes=Array.from(host.querySelectorAll('canvas'),el=>el.getBoundingClientRect())
     .filter(r=>r.width>40 && r.height>40 && Math.abs(r.width*h/(r.height*w)-1)<.025)
     .sort((a,b)=>b.width*b.height-a.width*a.height);
   const box=boxes[0]||host.getBoundingClientRect();
   if(!frame.width||!box.width||!box.height)return;
   const sx=box.width/w,sy=box.height/h;
   if(!boxes.length && Math.abs(sx/sy-1)>.025)return;
   overlay.style.width=w+'px';overlay.style.height=h+'px';
   overlay.style.transformOrigin='0 0';
   overlay.style.transform='translate('+(box.left-frame.left)+'px,'+(box.top-frame.top)+'px) scale('+sx+','+sy+')';
 }
 align();
 let pending=0;
 const schedule=()=>{if(!pending)pending=requestAnimationFrame(()=>{pending=0;align();});};
 const resize=new ResizeObserver(schedule);
 resize.observe(host);resize.observe(stage);
 const changes=new MutationObserver(schedule);
 changes.observe(host,{subtree:true,childList:true,attributes:true,attributeFilter:['style','class','width','height']});
 window.addEventListener('resize',schedule);
 stopTracking=()=>{
   changes.disconnect();resize.disconnect();cancelAnimationFrame(pending);
   window.removeEventListener('resize',schedule);
 };
}
function showLocalFallback(message){
 resetOverlay();
 status.hidden=false;status.textContent=message;
 if(kind!=='structured')return;
 const stage=document.getElementById('stage'), ggb=document.getElementById('ggb');
 try{
   ggb.style.display='none';localFallback.hidden=false;stage.style.visibility='visible';
   const w=Math.max(220,Math.min(650,document.documentElement.clientWidth-4)),h=300;
   localFallback.style.width=w+'px';localFallback.style.height=h+'px';
   const [xmin,xmax,ymin,ymax]=bounds,cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
   const ns="http://www.w3.org/2000/svg";
   const draw=(padding)=>{
      const unitsPerPixel=Math.max((xmax-xmin)/w,(ymax-ymin)/h)*padding;
      if(!(unitsPerPixel>0))throw Error('fallback scale');
      const project=([x,y])=>[w/2+(x-cx)/unitsPerPixel,h/2-(y-cy)/unitsPerPixel];
      const svg=document.createElementNS(ns,'svg');svg.setAttribute('width',w);svg.setAttribute('height',h);
      svg.setAttribute('role','img');svg.setAttribute('aria-label','Hình tĩnh theo giả thiết đã dựng');
      const path=document.createElementNS(ns,'path');
      path.setAttribute('d',layoutData.lines.map(([a,b])=>'M '+project(a).join(',')+' L '+project(b).join(',')).join(' '));
      path.setAttribute('fill','none');path.setAttribute('stroke','#1e69aa');path.setAttribute('stroke-width','1.7');svg.appendChild(path);
      for(const p of layoutData.points){const [x,y]=project(p),dot=document.createElementNS(ns,'circle');dot.setAttribute('cx',x);dot.setAttribute('cy',y);dot.setAttribute('r',3);dot.setAttribute('fill','#143452');svg.appendChild(dot);}
      localFallback.replaceChildren(svg);
      return placeMeasurements({w,h,cx,cy,unitsPerPixel});
   };
   const layout=chooseFitLayout(draw,true);
   status.textContent='GeoGebra chưa tải hoặc chưa dựng xong. Đang hiển thị hình tĩnh dự phòng theo giả thiết.'+(layoutData.illustrative_dimensions?' Kích thước chưa cho chỉ minh họa.':'');
   if(layout.missing)status.textContent+=' Một số nhãn chưa đặt được trên hình.';
   // Keep the existing scale button usable for the fallback too.
   fit.disabled=false;fit.onclick=()=>chooseFitLayout(draw,true);
 }catch(e){localFallback.hidden=true;overlay.replaceChildren();overflow.replaceChildren();overflow.hidden=true;stage.style.visibility='hidden';status.textContent=message;}
}
const timer=setTimeout(()=>showLocalFallback('Chưa tải được GeoGebra. Hãy dùng hình tĩnh hoặc tự vẽ.'),15000);
function viewport(api){
 const raw=api.getViewProperties(1);
 return typeof raw==='string'?JSON.parse(raw):raw;
}
function fitDrawing(api,padding=1.28){
 const v=viewport(api), w=Number(v.width), h=Number(v.height);
 if(!(w>40&&h>40)) throw Error('graphics view not ready');
 const [xmin,xmax,ymin,ymax]=bounds;
 const cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
 const unitsPerPixel=Math.max((xmax-xmin)/w,(ymax-ymin)/h)*padding;
 api.setCoordSystem(cx-w*unitsPerPixel/2,cx+w*unitsPerPixel/2,
                    cy-h*unitsPerPixel/2,cy+h*unitsPerPixel/2);
 const actual=viewport(api);
 const sx=Number(actual.invXscale), sy=Number(actual.invYscale);
 if(!(sx>0&&sy>0&&Math.abs(sx/sy-1)<0.02)) throw Error('unequal axes');
 return {w,h,cx,cy,unitsPerPixel};
}
try {
const params={appName:'classic',perspective:'G',
width:Math.max(220,Math.min(650,document.documentElement.clientWidth-4)),height:300,
showToolBar:false,showAlgebraInput:false,showMenuBar:false,allowStyleBar:false,
showFullscreenButton:false,showStartTooltip:false,enableRightClick:false,
enableShiftDragZoom:false,language:'vi',
appletOnLoad:function(api){
 try{
 for(const cmd of cmds){if(!api.evalCommand(cmd)) throw Error('construction');}
 // A successful evalCommand is not sufficient: confirm the actual applet
 // parsed each named coordinate and created the requested segment objects.
 if(kind==='structured'){
   const tolerance=Math.max(bounds[1]-bounds[0],bounds[3]-bounds[2])*1e-8;
   for(const [name,[x,y]] of Object.entries(layoutData.named_points)){
     if(api.getObjectType(name)!=='point' ||
        !Number.isFinite(api.getXcoord(name)) || !Number.isFinite(api.getYcoord(name)) ||
        Math.hypot(api.getXcoord(name)-x,api.getYcoord(name)-y)>tolerance)
       throw Error('point coordinate mismatch');
   }
   for(const cmd of cmds.filter(c=>c.includes('=Segment('))){
     if(api.getObjectType(cmd.split('=')[0])!=='segment') throw Error('segment mismatch');
   }
   for(const cmd of cmds.filter(c=>c.includes('=Line('))){
     if(api.getObjectType(cmd.split('=')[0])!=='line') throw Error('line mismatch');
   }
 }
 api.setAxesVisible(false,false); api.setGridVisible(false);
 for(const cmd of cmds){
   const name=cmd.split('=')[0], point=/^[A-Z]$/.test(name);
   api.setFixed(name,true,false);
   api.setLabelVisible(name,point && kind!=='structured');
   api.setColor(name,point?20:30,point?52:105,point?82:170);
   if(point){api.setPointSize(name,3);}
   else{api.setLineThickness(name,3);}
 }
 if(kind==='two_circles' && cmds.some(c=>c.startsWith('P='))){api.setCaption('P',"O′");api.setLabelStyle('P',3);}
 if(kind==='annulus'){
   // Light outer disk, opaque inner cutout, separate inner boundary.
   api.setFilling('c',0.18); api.setLayer('c',0);
   api.setColor('e',255,255,255); api.setFilling('e',1); api.setLayer('e',1);
   api.setFilling('f',0); api.setLayer('f',2);
   api.setLayer('O',4);
 }
 let annotationsOK=true;
 for(const cmd of labels){
   try{
     if(!api.evalCommand(cmd)) throw Error('annotation');
     const name=cmd.split('=')[0];
     api.setFixed(name,true,false); api.setLabelVisible(name,false);
     api.setColor(name,20,52,82);
     if(name.startsWith('a')){api.setLineThickness(name,name==='a1'?5:2);}
     if(kind==='annulus'){api.setLayer(name,3); if(name.startsWith('q')) api.setLineThickness(name,2);}
     if(kind==='two_circles' && name.startsWith('q')){
       api.setLineThickness(name,2);
       if(name==='q3') api.setLineStyle(name,1);
     }
   }catch(e){annotationsOK=false;}
 }
 function tryFit(attempt){
   try{
    localFallback.hidden=true;document.getElementById('ggb').style.display='';
    document.getElementById('stage').style.visibility='visible';
    resetOverlay();
    chooseFitLayout(padding=>placeMeasurements(fitDrawing(api,padding)),kind==='structured');
    if(kind==='structured'){
      const v=viewport(api);
      trackGraphics({w:Number(v.width),h:Number(v.height)});
    }
    clearTimeout(timer);fit.disabled=false;fit.onclick=()=>tryFit(0);
    status.hidden=annotationsOK&&!layoutData.illustrative_dimensions;
    status.textContent=annotationsOK?"Hình minh họa (kích thước chưa cho không phải số đo thực).":"Một số nét hỗ trợ chưa hiển thị."
   }catch(e){
    if(attempt<5){setTimeout(()=>tryFit(attempt+1),250);}
    else{clearTimeout(timer);status.hidden=false;overlay.replaceChildren();overflow.replaceChildren();overflow.hidden=true;document.getElementById('stage').style.visibility='hidden';showLocalFallback('Chưa xác minh được tỉ lệ hoặc vị trí nhãn. Em có thể đưa hình về đúng tỉ lệ hoặc tự dựng hình.');fit.disabled=false;}
   }
 }
 fit.onclick=()=>tryFit(0);
 setTimeout(()=>tryFit(0),350);
 }catch(e){clearTimeout(timer);document.getElementById('ggb').style.display='none';showLocalFallback('Hình chưa vượt qua kiểm tra dựng hình. Em có thể tự dựng hoặc báo giáo viên.');}
}};
 new GGBApplet(params,true).inject('ggb');
}catch(e){clearTimeout(timer);showLocalFallback('Không tải được GeoGebra. Dùng hình tĩnh hoặc tự vẽ.');}
</script>""".replace("PAYLOAD",payload).replace("BOUNDS",bounds).replace("ANNOTATIONS",annotations).replace("KIND",json.dumps(spec["kind"])).replace("LAYOUTDATA",layout_data).replace("LAYOUTSCRIPT",layout_js)

def render_manual_geogebra():
    """Blank independent canvas; drawings are not yet sent to the tutor."""
    return """<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<div id="status">Đang tải GeoGebra…</div><div id="ggb"></div>
<script src="https://www.geogebra.org/apps/deployggb.js"></script>
<script>
const status=document.getElementById('status');
const timer=setTimeout(()=>{status.textContent='Chưa tải được GeoGebra. Hãy vẽ trên giấy.'},15000);
try{
new GGBApplet({appName:'geometry',width:Math.max(260,Math.min(650,window.innerWidth-12)),height:390,
showToolBar:true,showAlgebraInput:false,showMenuBar:false,language:'vi',
appletOnLoad:function(){clearTimeout(timer);status.textContent='Em tự dựng hình theo giả thiết. Hình chưa được gia sư kiểm chứng.';}},true).inject('ggb');
}catch(e){clearTimeout(timer);status.textContent='Không tải được GeoGebra. Hãy vẽ trên giấy.';}
</script>"""
