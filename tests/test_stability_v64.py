"""V6.4 release gate: narrow-view layout, exact givens and production integration.
The JS tests execute the production layout code, not the external applet.
"""
import json
import math
import re
import shutil
import subprocess
import unittest
from pathlib import Path
from geometry_geogebra_v60 import construction_options, measurement_layout_geometry, drawing_bounds, render_geogebra
from geometry_plan_v61 import verified_local_geometry
from circle_tutor import ask_tutor

ROOT=Path(__file__).resolve().parents[1]
TWO="Cho hai đường tròn (K; 6 cm) và (I; 6 cm). Biết KI = 6 cm. Hai đường tròn (K) và (I) cắt nhau tại A và B. Gọi H là giao điểm của hai đoạn thẳng KI và AB. Chứng minh KI vuông góc với AB tại H."
TANGENT="Trên đường tròn (K) lấy hai điểm A và B. Góc ở tâm AKB bằng 60°. Hai tiếp tuyến của đường tròn (K) tại A và B cắt nhau tại M. Gọi H là giao điểm của hai đoạn thẳng KM và AB. Chứng minh KM vuông góc với AB tại H."

class StabilityV64(unittest.TestCase):
    def node(self,tail):
        node=shutil.which("node")
        self.assertIsNotNone(node,"Node required for release layout gate")
        js=ROOT.joinpath("geometry_label_layout_v61.js").read_text(encoding="utf-8")
        r=subprocess.run([node,"-"],input=js+"\n"+tail,text=True,capture_output=True,timeout=90)
        self.assertEqual(r.returncode,0,r.stderr[-5000:])
    def test_viewport_selection_and_failure_recovery(self):
        self.node(r"""
const assert=require('assert');
for(const [scores,factor,missing] of [
 [[0,2,1,3],1.28,0],[[2,0,1,3],1.20,0],
 [[2,1,0,3],1.14,0],[[2,2,2,0],1.08,0],
 [[1,2,2,2],1.28,1],[[2,1,2,2],1.20,1],
 [[null,1,null,2],1.20,1],[[null,null,0,2],1.14,0]
]){
 let last=null;
 const r=chooseFitLayout(f=>{last=f;const n=scores[[1.28,1.20,1.14,1.08].indexOf(f)];if(n===null)throw Error('unavailable');return n;});
 assert.deepStrictEqual(r,{factor,missing});
 assert.strictEqual(last,factor);
}
assert.throws(()=>chooseFitLayout(()=>{throw Error('failed')}));
assert.throws(()=>chooseFitLayout(()=>NaN));
let calls=0;assert.deepStrictEqual(chooseFitLayout(()=>{calls++;return 2;},false),{factor:1.28,missing:2});assert.strictEqual(calls,1);
""")
    def test_narrow_viewport_layout_and_safe_named_fallback(self):
        problems=[TWO,"Cho đường tròn (K; 6 cm). "+TANGENT,"Cho đường tròn (K). "+TANGENT]
        data=[]
        for p in problems:
            s=next(iter(construction_options(p).values()))
            self.assertEqual(s["constraint_engine"],"v63")
            data.append(dict(bounds=drawing_bounds(s),geo=measurement_layout_geometry(s)))
        self.node("const data="+json.dumps(data)+r""";
const assert=require('assert');
const overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
function hits(a,b,r){
 let lo=0,hi=1;const dx=b[0]-a[0],dy=b[1]-a[1];
 for(const [p,q] of [[-dx,a[0]-r.x],[dx,r.x+r.w-a[0]],[-dy,a[1]-r.y],[dy,r.y+r.h-a[1]]]){
  if(Math.abs(p)<1e-10){if(q<0)return false;continue;}
  const t=q/p;if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);if(lo>hi)return false;
 }return true;
}
for(const [index,{bounds,geo}] of data.entries())for(const w of [220,260,270,280,300,344,360,600]){
 const h=300,[xmin,xmax,ymin,ymax]=bounds;
 let latest=null;
 const result=chooseFitLayout(padding=>{
   const scale=Math.max((xmax-xmin)/w,(ymax-ymin)/h)*padding;
   const project=([x,y])=>[w/2+(x-(xmin+xmax)/2)/scale,h/2-(y-(ymin+ymax)/2)/scale];
   const obs={points:geo.points.map(project),lines:geo.lines.map(l=>l.map(project))};
   obs.nameBoxes=layoutPointNames(obs.points.map(point=>({point,w:13,h:20})),obs,w,h);
   if(obs.nameBoxes.some(x=>!x))throw Error('names');
   const items=geo.measurements.map(m=>({anchor:project(m.anchor),attachment:m.attachment?m.attachment.map(project):null,arcAttachment:m.arc_attachment?{...m.arc_attachment,center:project(m.arc_attachment.center),start:project(m.arc_attachment.start)}:null,w:m.text.endsWith('°')?26:35,h:20}));
   const small=items.map(m=>({...m,w:m.w-5,h:15}));
   const retry=layoutCompactMeasurements(items,small,obs,w,h);
   const pos=layoutTightMeasurements(small,retry.positions,obs,w,h);
   latest={obs,items,pos};
   return pos.filter(x=>!x).length;
 });
 const {obs,items,pos}=latest;
 assert.strictEqual(result.missing,pos.filter(x=>!x).length);
 if(w>=344)assert.strictEqual(result.missing,0);
 if(index===0&&w>=270)assert.strictEqual(result.missing,0,'two-circle distance must fit');
 for(const [i,r] of pos.entries()){
  if(!r){assert.ok(geo.measurements[i].description);continue;}
  assert.ok(r.x>=0&&r.y>=0&&r.x+r.w<=w&&r.y+r.h<=h);
  assert.ok(!obs.nameBoxes.some(b=>overlap(r,b)));
  assert.ok(!obs.lines.some(([a,b])=>hits(a,b,r)));
  for(const [j,s] of pos.entries())if(s&&i!==j)assert.ok(!overlap(r,s));
  const a=items[i].arcAttachment;
  if(a&&a.central_angle){
   const theta=Math.atan2(a.start[1]-a.center[1],a.start[0]-a.center[0]);
   for(const [x,y] of [[r.x,r.y],[r.x+r.w,r.y],[r.x,r.y+r.h],[r.x+r.w,r.y+r.h]]){
    const d=(theta-Math.atan2(y-a.center[1],x-a.center[0])+4*Math.PI)%(2*Math.PI);
    assert.ok(d<=a.sweep+1e-9);
   }
  }
 }
}
""")
    def test_symbolic_status_and_safe_failure_wired_in_render(self):
        for p,expected in [("Cho đường tròn (K). "+TANGENT,True),("Cho đường tròn (K; 6 cm). "+TANGENT,False),(TWO,False)]:
            with self.subTest(p=p):
                s=verified_local_geometry(p)
                self.assertEqual(s["illustrative_dimensions"],expected)
                html=render_geogebra(s)
                self.assertIn('"illustrative_dimensions": '+str(expected).lower(),html)
                self.assertIn("chooseFitLayout(padding=>placeMeasurements(fitDrawing(api,padding))",html)
                self.assertIn("overflow.textContent=missing.join",html)
                self.assertIn("style.visibility='hidden'",html)
                self.assertNotIn(p,html)
    def test_production_geometry_and_tutor_consistency(self):
        for R in [4,5,6,7,8,9]:
            for name in ["K","N"]:
                for case in ["inside","outside"]:
                    d=R-1 if case=="inside" else R+1
                    p=f"Cho đường tròn ({name}; {R} cm). Lấy điểm M sao cho {name}M = {d} cm. Xác định vị trí của điểm M đối với đường tròn ({name})."
                    with self.subTest(R=R,name=name,case=case):
                        s=next(iter(construction_options(p).values()))
                        self.assertAlmostEqual(math.dist(s["points"][name],s["points"]["M"]),d)
                        state="trong" if case=="inside" else "ngoài"
                        wrong="ngoài" if case=="inside" else "trong"
                        for val,expected in [(wrong,False),(state,True)]:
                            step=f"Em kết luận điểm M nằm {val} đường tròn ({name})."
                            reply,source,meta=ask_tutor(p,step,"b13",[{"role":"student","text":step}],1,False)
                            self.assertEqual(meta["learning"]["v62_result_verified"],expected)
                            self.assertFalse(meta["lesson_completed"])
                            self.assertFalse(meta["session_closed"])
                            self.assertEqual(reply.count("?"),1)
if __name__=="__main__":unittest.main()
