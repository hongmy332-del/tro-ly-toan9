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
                options["Hai đường tròn"] = {"kind":"two_circles","R":R,"r":r,"d":d}
                if "vanh khuyen" in n and "dong tam" in n and "ban kinh" in n and R != r:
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
        out += [f"e=Circle(O,{f(r)})"]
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

def render_geogebra(spec):
    cmds = commands(spec)
    # No student text, code or identifiers enter the iframe. Only fixed labels and finite numbers.
    extent = max(float(spec["R"]), float(spec.get("d",0))+float(spec.get("r",0)), float(spec.get("d",0)), 1)*1.25
    payload = json.dumps(cmds, ensure_ascii=True)
    return """<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<div id="status" role="status">Đang tải GeoGebra…</div><div id="ggb"></div>
<script src="https://www.geogebra.org/apps/deployggb.js"></script>
<script>
const status=document.getElementById('status');
const cmds=PAYLOAD;
const timer=setTimeout(()=>{status.textContent='Chưa tải được GeoGebra. Hãy dùng hình tĩnh hoặc tự vẽ.'},15000);
try {
const params={appName:'geometry',width:Math.max(260,Math.min(650,window.innerWidth-12)),height:340,
showToolBar:false,showAlgebraInput:false,showMenuBar:false,language:'vi',
appletOnLoad:function(api){try{
 for(const cmd of cmds){if(!api.evalCommand(cmd)) throw Error('construction');}
 api.setAxesVisible(false,false); api.setGridVisible(false);
 api.setCoordSystem(-EXT,EXT,-EXT,EXT);
 for(const cmd of cmds){const name=cmd.split('=')[0]; api.setFixed(name,true,false); api.setLabelVisible(name,['O','A','B','P'].includes(name));}
 if(cmds.some(c=>c.startsWith('P='))){api.setCaption('P',"O′");api.setLabelStyle('P',3);}
 clearTimeout(timer);status.textContent='Hình theo dữ kiện đã nhận diện; không thay cho chứng minh.';
 }catch(e){clearTimeout(timer);document.getElementById('ggb').style.display='none';status.textContent='Không dựng được hình. Dùng hình tĩnh hoặc tự vẽ.';}}};
 new GGBApplet(params,true).inject('ggb');
}catch(e){clearTimeout(timer);status.textContent='Không tải được GeoGebra. Dùng hình tĩnh hoặc tự vẽ.';}
</script>""".replace("PAYLOAD",payload).replace("EXT",str(extent))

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
