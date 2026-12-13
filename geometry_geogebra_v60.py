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


def construction_options(problem, existing=None):
    """Conservative matching for validated numeric and symbolic families."""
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

def commands(spec):
    k = spec["kind"]
    if k == "structured":
        from geometry_plan_v61 import structured_commands
        return structured_commands(spec)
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
        return [min([-R]+[p[0] for p in pts]),max([R]+[p[0] for p in pts]),min([-R]+[p[1] for p in pts]),max([R]+[p[1] for p in pts])]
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


def render_geogebra(spec):
    cmds = commands(spec)
    # No student text, code or identifiers enter the iframe.
    payload = json.dumps(cmds, ensure_ascii=True)
    bounds = json.dumps(drawing_bounds(spec), allow_nan=False)
    annotations = json.dumps(given_annotations(spec), ensure_ascii=True)
    summary = json.dumps(given_summary(spec), ensure_ascii=True)
    return """<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{margin:0;font:13px system-ui,sans-serif}#status{padding:5px 0;min-height:24px}#ggb{width:100%;overflow:hidden}#fit{margin:4px 0}</style>
<div id="status" role="status">Đang tải GeoGebra…</div><div id="givens" style="font-weight:600;color:#173a59;padding:0 0 5px"></div><div id="ggb"></div>
<button id="fit" type="button" disabled>Đưa hình về đúng tỉ lệ</button>
<script src="https://www.geogebra.org/apps/deployggb.js"></script>
<script>
const status=document.getElementById('status'), fit=document.getElementById('fit');
const cmds=PAYLOAD, bounds=BOUNDS, labels=ANNOTATIONS, kind=KIND;
document.getElementById("givens").textContent=GIVENS;
const timer=setTimeout(()=>{status.textContent='Chưa tải được GeoGebra. Hãy dùng hình tĩnh hoặc tự vẽ.'},15000);
function viewport(api){
 const raw=api.getViewProperties(1);
 return typeof raw==='string'?JSON.parse(raw):raw;
}
function fitDrawing(api){
 const v=viewport(api), w=Number(v.width), h=Number(v.height);
 if(!(w>40&&h>40)) throw Error('graphics view not ready');
 const [xmin,xmax,ymin,ymax]=bounds;
 const cx=(xmin+xmax)/2,cy=(ymin+ymax)/2;
 const unitsPerPixel=Math.max((xmax-xmin)/w,(ymax-ymin)/h)*1.28;
 api.setCoordSystem(cx-w*unitsPerPixel/2,cx+w*unitsPerPixel/2,
                    cy-h*unitsPerPixel/2,cy+h*unitsPerPixel/2);
 const actual=viewport(api);
 const sx=Number(actual.invXscale), sy=Number(actual.invYscale);
 if(!(sx>0&&sy>0&&Math.abs(sx/sy-1)<0.02)) throw Error('unequal axes');
}
try {
const params={appName:'classic',perspective:'G',
width:Math.max(220,Math.min(650,document.documentElement.clientWidth-4)),height:300,
showToolBar:false,showAlgebraInput:false,showMenuBar:false,allowStyleBar:false,
showFullscreenButton:false,showStartTooltip:false,enableRightClick:false,
enableShiftDragZoom:true,language:'vi',
appletOnLoad:function(api){
 try{
 for(const cmd of cmds){if(!api.evalCommand(cmd)) throw Error('construction');}
 api.setAxesVisible(false,false); api.setGridVisible(false);
 for(const cmd of cmds){
   const name=cmd.split('=')[0], point=/^[A-Z]$/.test(name);
   api.setFixed(name,true,false);
   api.setLabelVisible(name,point);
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
    fitDrawing(api);
    clearTimeout(timer);fit.disabled=false;
    status.textContent=annotationsOK?(kind==='double_tangent'?'Hình chung theo giả thiết ký hiệu; kích thước minh họa, không thay cho chứng minh.':'Hình theo dữ kiện đã nhận diện; không thay cho chứng minh.'):'Hình đã dựng; một số nhãn chưa hiển thị. Xem dữ kiện phía trên.';
   }catch(e){
    if(attempt<5){setTimeout(()=>tryFit(attempt+1),250);}
    else{clearTimeout(timer);status.textContent='Chưa xác minh được tỉ lệ hình. Không dùng hình này để suy luận.';fit.disabled=false;}
   }
 }
 fit.onclick=()=>tryFit(0);
 setTimeout(()=>tryFit(0),350);
 }catch(e){clearTimeout(timer);document.getElementById('ggb').style.display='none';status.textContent='Không dựng được hình. Dùng hình tĩnh hoặc tự vẽ.';}
}};
 new GGBApplet(params,true).inject('ggb');
}catch(e){clearTimeout(timer);status.textContent='Không tải được GeoGebra. Dùng hình tĩnh hoặc tự vẽ.';}
</script>""".replace("PAYLOAD",payload).replace("BOUNDS",bounds).replace("ANNOTATIONS",annotations).replace("GIVENS",summary).replace("KIND",json.dumps(spec["kind"]))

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
