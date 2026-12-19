"""400 generated end-to-end constraint cases. Not a claim of SGK coverage.
All valid cases check source relations via independent vector/distance oracles;
rejected cases cannot be replaced by an arbitrary verified figure.
"""
import math
import unittest
import re
import shutil
import subprocess
from geometry_constraints_v63 import verified_constraint_geometry,parse,solve
from geometry_plan_v61 import verified_local_geometry,GeometryPlanError
from geometry_geogebra_v60 import measurement_layout_geometry,commands,render_geogebra,construction_options
from geometry_extended_v61 import geometry_for_part

def d(a,b):return math.dist(a,b)
def vec(a,b):return (b[0]-a[0],b[1]-a[1])
def dot(u,v):return u[0]*v[0]+u[1]*v[1]
def cross(u,v):return u[0]*v[1]-u[1]*v[0]
def head(R,o="K"):return f"Cho đường tròn ({o}; {R} cm)."
def on(o="K",a="A",b="B"):return f"Trên đường tròn ({o}) lấy hai điểm {a} và {b}."
def segs(spec):return {frozenset(x) for x in spec["segments"]}

class ConstraintEngineTests(unittest.TestCase):
    def checked(self,p):
        s=verified_constraint_geometry(p)
        self.assertIsNotNone(s,p)
        self.assertFalse(s["review_required"])
        self.assertEqual(s["constraint_engine"],"v63")
        self.assertTrue(s["illustrative"])
        self.assertTrue(all(math.isfinite(x) for pt in s["points"].values() for x in pt))
        geo=measurement_layout_geometry(s)
        self.assertEqual(len(geo["measurements"]),len(s["annotations"]))
        self.assertTrue(commands(s))
        return s
    def on_circle(self,s,p,o="K",R=None):
        self.assertAlmostEqual(d(s["points"][p],s["points"][o]),s["R"] if R is None else R,places=6)
    def mid(self,s,m,a,b):
        p=s["points"]
        for i in range(2):self.assertAlmostEqual(p[m][i],(p[a][i]+p[b][i])/2,places=6)
    def foot(self,s,h,p,a,b):
        x=s["points"]
        self.assertAlmostEqual(cross(vec(x[a],x[b]),vec(x[a],x[h])),0,places=5)
        self.assertAlmostEqual(dot(vec(x[h],x[p]),vec(x[a],x[b])),0,places=5)

    def test_50_primitives(self):
        for R in range(3,13):
            for typ in range(5):
                with self.subTest(R=R,typ=typ):
                    p=head(R)+" "+on()
                    if typ==0:
                        p+=" Nối AB."
                    elif typ==1:
                        p+=" Gọi H là trung điểm của AB."
                    elif typ==2:
                        p+=" Gọi H là hình chiếu vuông góc của K trên đường thẳng AB."
                    elif typ==3:
                        p+=" Lấy điểm H nằm trên đoạn thẳng AB."
                    else:
                        p+=" Lấy điểm H nằm trên tia AB."
                    s=self.checked(p)
                    for a in "AB":self.on_circle(s,a)
                    x=s["points"]
                    if typ==1:self.mid(s,"H","A","B")
                    if typ==2:self.foot(s,"H","K","A","B")
                    if typ>=3:
                        u,v=vec(x["A"],x["B"]),vec(x["A"],x["H"])
                        self.assertAlmostEqual(cross(u,v),0,places=5)
                        self.assertGreater(dot(u,v),0)
                        if typ==3:self.assertLess(d(x["A"],x["H"]),d(x["A"],x["B"]))

    def test_50_relations(self):
        for R in range(4,14):
            for typ in range(5):
                with self.subTest(R=R,typ=typ):
                    p=head(R)+" "+on()
                    if typ==0:
                        p+=f" Biết AB = {R} cm."
                    elif typ==1:
                        p+=" Góc ở tâm AKB bằng 60°."
                    elif typ==2:
                        p+=" Vẽ đường kính AB của đường tròn (K)."
                    elif typ==3:
                        p+=" Lấy điểm C thuộc đường tròn (K). Biết AB = AC."
                    else:
                        p+=f" Lấy điểm H nằm trên đoạn thẳng AB. Biết AH = {R/2} cm."
                    s=self.checked(p);x=s["points"]
                    for a in "AB":self.on_circle(s,a)
                    if typ==0:self.assertAlmostEqual(d(x["A"],x["B"]),R,places=6)
                    if typ==1:self.assertAlmostEqual(dot(vec(x["K"],x["A"]),vec(x["K"],x["B"]))/R**2,.5,places=6)
                    if typ==2:self.mid(s,"K","A","B")
                    if typ==3:self.assertAlmostEqual(d(x["A"],x["B"]),d(x["A"],x["C"]),places=6)
                    if typ==4:
                        self.assertAlmostEqual(d(x["A"],x["H"]),R/2,places=6)
                        self.assertAlmostEqual(d(x["A"],x["H"])+d(x["H"],x["B"]),d(x["A"],x["B"]),places=6)

    def test_100_combinations(self):
        for R in range(3,23):
            for typ in range(5):
                with self.subTest(R=R,typ=typ):
                    if typ==0:
                        p=head(R)+" "+on()+f" Biết AB = {R} cm. Gọi H là trung điểm của AB. Gọi P là hình chiếu vuông góc của H trên đường thẳng KA. Nối HP. Chứng minh HP vuông góc với KA."
                    elif typ==1:
                        p=head(R)+" "+on()+" Góc ở tâm AKB bằng 60°. Hai tiếp tuyến của đường tròn (K) tại A và B cắt nhau tại M. Gọi H là giao điểm của hai đoạn thẳng KM và AB. Chứng minh KM vuông góc với AB tại H."
                    elif typ==2:
                        p=head(R)+" "+on()+" Góc ở tâm AKB bằng 60°. Vẽ đường kính AC của đường tròn (K). Qua B kẻ đường thẳng song song với AC, cắt đường tròn (K) tại D. Chứng minh BD song song với AC."
                    elif typ==3:
                        p=head(R)+" "+on()+" Góc ở tâm AKB bằng 60°. Gọi H là trung điểm của AB. Gọi D là giao điểm thứ hai của đường thẳng AK với đường tròn (K). Nối DH."
                    else:
                        p=f"Cho hai đường tròn (K; {R} cm) và (I; {R} cm). Biết KI = {R} cm. Hai đường tròn (K) và (I) cắt nhau tại A và B. Gọi H là giao điểm của hai đoạn thẳng KI và AB. Chứng minh KI vuông góc với AB tại H."
                    s=self.checked(p);x=s["points"]
                    for a in "AB":self.on_circle(s,a)
                    if typ==0:
                        self.mid(s,"H","A","B");self.foot(s,"P","H","K","A")
                    if typ==1:
                        for a in "AB":self.assertAlmostEqual(dot(vec(x[a],x["K"]),vec(x[a],x["M"])),0,places=5)
                        self.assertAlmostEqual(cross(vec(x["K"],x["M"]),vec(x["K"],x["H"])),0,places=5)
                        self.assertFalse(s["right_angles"]) # proof target not marked
                    if typ==2:
                        self.on_circle(s,"D")
                        self.assertAlmostEqual(cross(vec(x["B"],x["D"]),vec(x["A"],x["C"])),0,places=5)
                    if typ==3:self.mid(s,"K","A","D")
                    if typ==4:
                        for a in "AB":self.on_circle(s,a,"I",R)
                        self.mid(s,"H","K","I")
                        self.assertFalse(s["right_angles"])

    def test_100_names_and_variants(self):
        for R in range(3,13):
            for o,a,b,h,m in [("K","A","B","H","M"),("I","C","D","E","P"),("N","E","F","G","Q"),("O","A","D","J","T"),("S","U","V","W","X")]:
                for typ in range(2):
                    with self.subTest(R=R,o=o,typ=typ):
                        if typ==0:
                            p=head(R,o)+" "+on(o,a,b)+f" Biết {a}{b} = {R} cm. Gọi {h} là trung điểm của {a}{b}. Nối {o}{h}."
                        else:
                            p=head(R,o)+f" Trên đường tròn ({o}) lấy hai điểm {a}, {b}. Góc ở tâm {a}{o}{b} bằng 60°. Hai tiếp tuyến của đường tròn ({o}) tại {a} và {b} cắt nhau tại {m}."
                        s=self.checked(p);x=s["points"]
                        self.assertEqual(set(x),{o,a,b,h if typ==0 else m})
                        for n in (a,b):self.on_circle(s,n,o)
                        if typ==0:
                            self.mid(s,h,a,b)
                            self.assertAlmostEqual(d(x[a],x[b]),R,places=6)
                        else:
                            for n in (a,b):self.assertAlmostEqual(dot(vec(x[n],x[o]),vec(x[n],x[m])),0,places=5)
                        # Normalized graph construction must also be reachable
                        # from the real legacy-first production entry point.
                        actual=verified_local_geometry(p)
                        self.assertEqual(actual["points"],s["points"])

    def test_50_rejections(self):
        for R in range(3,13):
            for typ in range(5):
                with self.subTest(R=R,typ=typ):
                    p=head(R)+" "+on()
                    if typ==0:p+=f" Biết AB = {3*R} cm."
                    elif typ==1:p+=f" Biết AB = {R} cm. Biết AB = {R+1} cm."
                    elif typ==2:p+=" Gọi H là hình chiếu vuông góc của K trên đường thẳng AX."
                    elif typ==3:p+=" Chứng minh AB song song với CX."
                    else:p+=" Biết AB song song với CD." # unknown unconsumed clause
                    with self.assertRaises(GeometryPlanError):verified_constraint_geometry(p)
                    with self.assertRaises(GeometryPlanError):verified_local_geometry(p)

    def test_50_staging_and_regression(self):
        for R in range(3,28):
            for typ in range(2):
                with self.subTest(R=R,typ=typ):
                    if typ==0:
                        p=head(R)+" "+on()+f" Biết AB = {R} cm. a) Tính AB. b) Gọi H là trung điểm của AB. Tính KH."
                        s=verified_local_geometry(p)
                        a=geometry_for_part(p,s,"a");b=geometry_for_part(p,s,"b")
                        self.assertNotIn("H",a["points"])
                        self.assertIn("H",b["points"])
                        self.assertEqual(a["points"],{k:v for k,v in b["points"].items() if k!="H"})
                        self.assertFalse(a["equal_segments"])
                        self.assertTrue(b["equal_segments"])
                        self.assertFalse(any("KH =" in desc for desc in b["annotation_names"]))
                    else:
                        p=head(R)+" Cung lớn AB có số đo 240°. Tính diện tích hình quạt tròn ứng với cung lớn AB."
                        s=verified_local_geometry(p)
                        self.assertNotIn("constraint_engine",s) # preserve accepted renderer
                        geo=measurement_layout_geometry(s)
                        self.assertEqual(len(geo["sweep_markers"]),1)
                        self.assertAlmostEqual(d(geo["sweep_markers"][0][0],s["points"]["K"]),.19*R)
                        self.assertEqual([x["text"] for x in geo["measurements"] if x["text"].endswith("°")],["240°"])

    def test_10_symbolic_and_mixed_exact_constraints(self):
        for radius in [3,4,5,6,8]:
            for symbolic in [False,True]:
                with self.subTest(radius=radius,symbolic=symbolic):
                    h="Cho đường tròn (K)." if symbolic else head(radius)
                    p=h+" "+on()+" Góc ở tâm AKB bằng 60°."
                    if not symbolic:p+=f" Biết AB = {radius} cm."
                    p+=" Hai tiếp tuyến của đường tròn (K) tại A và B cắt nhau tại M. Gọi H là giao điểm của hai đoạn thẳng KM và AB. Chứng minh KM vuông góc với AB tại H."
                    s=self.checked(p)
                    x=s["points"]
                    self.mid(s,"H","A","B")
                    self.assertAlmostEqual(d(x["A"],x["B"]),s["R"],places=6)
                    self.assertFalse(s["right_angles"])
                    if symbolic:self.assertFalse(any("cm" in m[0] for m in s["annotations"]))
                    actual=next(iter(construction_options(p).values()))
                    self.assertEqual(actual["constraint_engine"],"v63")
                    self.assertEqual(actual["points"],s["points"])

    def test_v631_composite_angle_and_two_circle_layout(self):
        import json
        from pathlib import Path
        from geometry_geogebra_v60 import drawing_bounds
        cases=[
            head(6)+" "+on()+" Góc ở tâm AKB bằng 60°. Hai tiếp tuyến của đường tròn (K) tại A và B cắt nhau tại M. Gọi H là giao điểm của hai đoạn thẳng KM và AB. Chứng minh KM vuông góc với AB tại H.",
            "Cho đường tròn (K). "+on()+" Góc ở tâm AKB bằng 60°. Hai tiếp tuyến của đường tròn (K) tại A và B cắt nhau tại M. Gọi H là giao điểm của hai đoạn thẳng KM và AB. Chứng minh KM vuông góc với AB tại H.",
            "Cho hai đường tròn (K; 6 cm) và (I; 6 cm). Biết KI = 6 cm. Hai đường tròn (K) và (I) cắt nhau tại A và B. Gọi H là giao điểm của hai đoạn thẳng KI và AB. Chứng minh KI vuông góc với AB tại H."
        ]
        data=[]
        for i,p in enumerate(cases):
            s=self.checked(p);geo=measurement_layout_geometry(s)
            if i<2:
                angle=next(m for m in geo["measurements"] if m["text"]=="60°")
                self.assertTrue(angle["arc_attachment"]["central_angle"])
            else:
                self.assertAlmostEqual(s["points"]["I"][1],s["points"]["K"][1])
                self.assertEqual(len(geo["measurements"]),3)
                self.assertEqual(len(s["display_segments"]),2)
                self.assertGreater(s["display_segments"][0][1][1],0)
                self.assertLess(s["display_segments"][1][1][1],0)
            data.append(dict(bounds=drawing_bounds(s),geo=geo))
        if not shutil.which("node"):self.skipTest("node required for label simulation")
        js=Path(__file__).resolve().parents[1].joinpath("geometry_label_layout_v61.js").read_text()
        script=js+"\nconst data="+json.dumps(data)+r""";
const assert=require('assert');
for(const {bounds,geo} of data)for(const w of [344,360,600]){
 const h=300,[xmin,xmax,ymin,ymax]=bounds;
 const scale=Math.max((xmax-xmin)/w,(ymax-ymin)/h)*1.28;
 const project=([x,y])=>[w/2+(x-(xmin+xmax)/2)/scale,h/2-(y-(ymin+ymax)/2)/scale];
 const obs={points:geo.points.map(project),lines:geo.lines.map(l=>l.map(project))};
 obs.nameBoxes=layoutPointNames(obs.points.map(point=>({point,w:13,h:20})),obs,w,h);
 assert.ok(obs.nameBoxes.every(Boolean));
 const items=geo.measurements.map(m=>({anchor:project(m.anchor),attachment:m.attachment?m.attachment.map(project):null,arcAttachment:m.arc_attachment?{...m.arc_attachment,center:project(m.arc_attachment.center),start:project(m.arc_attachment.start)}:null,w:m.text.endsWith('°')?26:35,h:20}));
 const compact=items.map(m=>({...m,w:m.w-5,h:15}));
 const retry=layoutCompactMeasurements(items,compact,obs,w,h);
 const placed=retry.positions;
 assert.ok(placed.every(Boolean),JSON.stringify({w,placed,geo:geo.measurements}));
 for(let i=0;i<items.length;i++){
   const a=items[i].arcAttachment,r=placed[i];
   if(!a||!a.central_angle)continue;
   const theta=Math.atan2(a.start[1]-a.center[1],a.start[0]-a.center[0]);
   for(const [x,y] of [[r.x,r.y],[r.x+r.w,r.y],[r.x,r.y+r.h],[r.x+r.w,r.y+r.h]]){
     const d=(theta-Math.atan2(y-a.center[1],x-a.center[0])+4*Math.PI)%(2*Math.PI);
     assert.ok(d<=a.sweep+1e-9,'angle label outside wedge');
   }
 }
}
"""
        subprocess.run(["node","-"],input=script,text=True,check=True,capture_output=True)

    def test_browser_script_syntax(self):
        p=head(6)+" "+on()+" Góc ở tâm AKB bằng 60°. Hai tiếp tuyến của đường tròn (K) tại A và B cắt nhau tại M."
        html=render_geogebra(self.checked(p))
        self.assertIn("deployggb.js",html)
        if shutil.which("node"):
            subprocess.run(["node","--check"],input=re.findall(r"<script>(.*?)</script>",html,re.S)[-1],text=True,check=True,capture_output=True)

if __name__=="__main__":unittest.main()
