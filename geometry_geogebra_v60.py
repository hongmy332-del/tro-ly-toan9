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

def construction_options(problem, existing=None):
    """Conservative matching for explicit O, A, B and numeric cm cases."""
    n = _diagram_text(problem)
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
    R = float(spec["R"])
    if not math.isfinite(R) or not 0 < R <= 10000:
        raise ValueError("radius")
    f = lambda v: format(v, ".12f").rstrip("0").rstrip(".") or "0"
    out = ["O=(0,0)", f"c=Circle(O,{f(R)})"]
    if k == "two_circles":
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
    if spec["kind"] == "tangent":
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
   const name=cmd.split('=')[0], point=['O','A','B','P'].includes(name);
   api.setFixed(name,true,false);
   api.setLabelVisible(name,point);
   api.setColor(name,point?20:30,point?52:105,point?82:170);
   if(point){api.setPointSize(name,3);}
   else{api.setLineThickness(name,3);}
 }
 if(cmds.some(c=>c.startsWith('P='))){api.setCaption('P',"O′");api.setLabelStyle('P',3);}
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
    status.textContent=annotationsOK?'Hình theo dữ kiện đã nhận diện; không thay cho chứng minh.':'Hình đã dựng; một số nhãn chưa hiển thị. Xem dữ kiện phía trên.';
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
