// GGB08.3.4. Pure screen-space layout: no geometry changes, no external input.
function layoutMeasurementLabels(items, obstacles, width, height) {
  const margin=5, pad=3;
  const boxes=[];
  function overlap(a,b) {
    return a.x < b.x+b.w && a.x+a.w > b.x && a.y < b.y+b.h && a.y+a.h > b.y;
  }
  function lineHitsBox(a,b,r) {
    // Liang-Barsky segment/rectangle clipping, including the clearance margin.
    let lo=0,hi=1;
    const dx=b[0]-a[0],dy=b[1]-a[1];
    for(const [p,q] of [[-dx,a[0]-r.x],[dx,r.x+r.w-a[0]],[-dy,a[1]-r.y],[dy,r.y+r.h-a[1]]]){
      if(Math.abs(p)<1e-10){if(q<0)return false;continue;}
      const t=q/p;
      if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);
      if(lo>hi)return false;
    }
    return true;
  }
  const pointBoxes=obstacles.points.map(([x,y])=>({x:x-21,y:y-24,w:49,h:45}));
  const inside=r=>r.x>=margin&&r.y>=margin&&r.x+r.w<=width-margin&&r.y+r.h<=height-margin;
  const linkedPointBoxes=obstacles.points.map(([x,y])=>({x:x-10,y:y-24,w:38,h:34}));
  function clear(r,linked=false,tight=false){
    const clearance=tight?2:pad;
    const expanded={x:r.x-clearance,y:r.y-clearance,w:r.w+2*clearance,h:r.h+2*clearance};
    // Structured drawings already provide actual point-name rectangles.
    // Do not reserve a second, fictitious label area around every point.
    // Legacy GeoGebra labels still use the conservative estimated boxes.
    const reserved=Array.isArray(obstacles.nameBoxes)
      ? obstacles.points.map(([x,y])=>({x:x-4,y:y-4,w:8,h:8}))
      : (linked?linkedPointBoxes:pointBoxes);
    return inside(expanded)&&!reserved.some(b=>overlap(expanded,b))
      &&!(obstacles.nameBoxes||[]).some(b=>overlap(expanded,b))
      &&!boxes.some(b=>overlap(expanded,b))
      &&!obstacles.lines.some(([a,b])=>lineHitsBox(a,b,expanded));
  }
  const results=[];
  for(const item of items){
    const [ax,ay]=item.anchor;
    let best=null,bestScore=Infinity;
    // For named segment measurements, search parallel to that segment.
    // The edge-to-line gap is bounded, not the distance to the text center.
    // Never relocate a measurement to an unrelated segment.
    if(item.attachment){
      const [a,b]=item.attachment,dx=b[0]-a[0],dy=b[1]-a[1];
      const len=Math.hypot(dx,dy);
      if(len>1e-7){
        const ux=dx/len,uy=dy/len,nx=-uy,ny=ux;
        const support=Math.abs(nx)*item.w/2+Math.abs(ny)*item.h/2;
        const preferred=((ax-a[0])*nx+(ay-a[1])*ny)>=0?1:-1;
        const fractions=item.tight ? [.5,...Array.from({length:77},(_,i)=>(i+12)/100)] : item.compact
          ? [.5,...Array.from({length:19},(_,i)=>(i+3)/25)]
          : [.5,.42,.58,.34,.66,.26,.74,.18,.82];
        for(const t of fractions){
          for(const side of [preferred,-preferred]){
            const gaps=item.tight?[3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18]:item.compact?[4,5,6,7,8,9,10,11,12,13,14,15,16,17,18]
              :(Array.isArray(obstacles.nameBoxes)?[6,8,9,10,12,13,14,15,16,18]:[6,9,12,15,18]);
            for(const gap of gaps){
              const d=side*(support+gap);
              const cx=a[0]+t*dx+d*nx,cy=a[1]+t*dy+d*ny;
              const rect={x:cx-item.w/2,y:cy-item.h/2,w:item.w,h:item.h};
              if(!clear(rect,true,item.tight))continue;
              const anchorT=((ax-a[0])*dx+(ay-a[1])*dy)/(len*len);
              const score=gap+Math.abs(t-(item.tight?anchorT:.5))*len*.6+(side===preferred?0:2);
              if(score<bestScore){best=rect;bestScore=score;}
            }
          }
        }
      }
      if(best){boxes.push({x:best.x-pad,y:best.y-pad,w:best.w+2*pad,h:best.h+2*pad});}
      // A cramped label becomes a named measurement below the drawing.
      // It must not silently float far away from the measured segment.
      results.push(best);
      continue;
    }
    // Major-arc sweep labels belong immediately outside the compact inner
    // marker, not at the circumference. Account for the actual text box.
    // Never place them in the excluded (minor) sector.
    if(item.arcAttachment && item.arcAttachment.marker_ratio){
      const {center,start,sweep,marker_ratio,preferred}=item.arcAttachment;
      const R=Math.hypot(start[0]-center[0],start[1]-center[1]);
      const theta=Math.atan2(start[1]-center[1],start[0]-center[0]);
      for(const t of [.5,.475,.525,.45,.55,.425,.575,.4,.6,.35,.65,.3,.7]){
        const a=theta-t*sweep,ux=Math.cos(a),uy=Math.sin(a);
        const support=Math.abs(ux)*item.w/2+Math.abs(uy)*item.h/2;
        for(const gap of [4,5,6,7,8,10,12]){
          const distance=marker_ratio*R+support+gap;
          if(distance>.48*R)continue;
          const cx=center[0]+distance*ux,cy=center[1]+distance*uy;
          const rect={x:cx-item.w/2,y:cy-item.h/2,w:item.w,h:item.h};
          if(!clear(rect))continue;
          const score=gap+Math.abs(t-.5)*sweep*marker_ratio*R*2+Math.abs(distance/R-preferred)*R*.15;
          if(score<bestScore){best=rect;bestScore=score;}
        }
      }
      if(best)boxes.push({x:best.x-pad,y:best.y-pad,w:best.w+2*pad,h:best.h+2*pad});
      results.push(best);
      continue;
    }
    // A central-angle label belongs inside the marked angle. In a
    // composite figure, its bisector may itself be an obstacle; search
    // both halves of the wedge without allowing a label outside it.
    if(item.arcAttachment && item.arcAttachment.central_angle){
      const {center,start,sweep,preferred}=item.arcAttachment;
      const R=Math.hypot(start[0]-center[0],start[1]-center[1]);
      const theta=Math.atan2(start[1]-center[1],start[0]-center[0]);
      const corners=r=>[[r.x,r.y],[r.x+r.w,r.y],[r.x,r.y+r.h],[r.x+r.w,r.y+r.h]];
      for(const t of [.5,.3,.7,.25,.75,.2,.8,.4,.6,.15,.85])for(const ratio of [.48,.54,.60,.66,.72,.78,.84,.42,.36]){
        const a=theta-t*sweep;
        const cx=center[0]+R*ratio*Math.cos(a),cy=center[1]+R*ratio*Math.sin(a);
        const rect={x:cx-item.w/2,y:cy-item.h/2,w:item.w,h:item.h};
        if(corners(rect).some(([x,y])=>{
          const dx=x-center[0],dy=y-center[1];
          const d=(theta-Math.atan2(dy,dx)+4*Math.PI)%(2*Math.PI);
          return d>sweep+1e-9||Math.hypot(dx,dy)>R-3;
        }))continue;
        if(!clear(rect))continue;
        const score=R*Math.abs(ratio-preferred)+R*sweep*Math.abs(t-.5)*.25;
        if(score<bestScore){best=rect;bestScore=score;}
      }
      if(best)boxes.push({x:best.x-pad,y:best.y-pad,w:best.w+2*pad,h:best.h+2*pad});
      results.push(best);
      continue;
    }
    // An explicitly given arc measure must stay near its own arc, not
    // drift into a different sector. The projection reverses the y-axis.
    if(item.arcAttachment){
      const {center,start,sweep,preferred}=item.arcAttachment;
      const R=Math.hypot(start[0]-center[0],start[1]-center[1]);
      const theta=Math.atan2(start[1]-center[1],start[0]-center[0]);
      const fractions=[.5,.475,.525,.45,.55,.425,.575,.4,.6,.35,.65,.3,.7];
      const radii=preferred>.8?[.88,.90,.86,.92,.84,.82,.80,.78]:[.76,.78,.74,.80,.82,.72,.84,.86];
      for(const t of fractions)for(const ratio of radii){
        const a=theta-t*sweep;
        const cx=center[0]+R*ratio*Math.cos(a),cy=center[1]+R*ratio*Math.sin(a);
        const rect={x:cx-item.w/2,y:cy-item.h/2,w:item.w,h:item.h};
        // Require the whole text box to be inside the circle with clearance.
        if([[rect.x,rect.y],[rect.x+rect.w,rect.y],[rect.x,rect.y+rect.h],[rect.x+rect.w,rect.y+rect.h]]
          .some(([x,y])=>Math.hypot(x-center[0],y-center[1])>R-3))continue;
        if(!clear(rect))continue;
        const score=R*Math.abs(ratio-preferred)+R*sweep*Math.abs(t-.5)*.65;
        if(score<bestScore){best=rect;bestScore=score;}
      }
      if(best)boxes.push({x:best.x-pad,y:best.y-pad,w:best.w+2*pad,h:best.h+2*pad});
      results.push(best);
      continue;
    }
    // Candidate center positions near the intended label anchor, not near
    // arbitrary points. Use both sides and multiple distances.
    const maxDist=Math.min(90,Math.max(42,Math.min(width,height)*.32));
    for(let radius=0;radius<=maxDist;radius+=6){
      const count=radius===0?1:Math.max(12,Math.ceil(radius*2*Math.PI/9));
      for(let i=0;i<count;i++){
        const theta=2*Math.PI*i/count;
        const cx=ax+radius*Math.cos(theta),cy=ay+radius*Math.sin(theta);
        const rect={x:cx-item.w/2,y:cy-item.h/2,w:item.w,h:item.h};
        if(!clear(rect))continue;
        const score=radius+0.02*Math.abs(cy-height/2);
        if(score<bestScore){best=rect;bestScore=score;}
      }
      if(best)break;
    }
    if(best){boxes.push({x:best.x-pad,y:best.y-pad,w:best.w+2*pad,h:best.h+2*pad});}
    results.push(best);
  }
  return results;
}
// Place point names before measurement labels. All given marks and line
// segments are already included in obstacles.lines.
function layoutPointNames(items, obstacles, width, height) {
  const boxes=[];
  const overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
  function hits(a,b,r){
    let lo=0,hi=1;
    const dx=b[0]-a[0],dy=b[1]-a[1];
    for(const [p,q] of [[-dx,a[0]-r.x],[dx,r.x+r.w-a[0]],[-dy,a[1]-r.y],[dy,r.y+r.h-a[1]]]){
      if(Math.abs(p)<1e-10){if(q<0)return false;continue;}
      const t=q/p;
      if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);
      if(lo>hi)return false;
    }
    return true;
  }
  const results=[];
  for(const item of items){
    const [x,y]=item.point;
    let best=null,bestScore=Infinity;
    // Extra search distances are used only after all prior positions fail.
    for(const gap of [4,7,10,13,16,20,24,28,32,36]){
      for(let i=0;i<16;i++){
        const theta=-Math.PI/4+i*Math.PI/8;
        const ux=Math.cos(theta),uy=Math.sin(theta);
        const d=Math.abs(ux)*item.w/2+Math.abs(uy)*item.h/2+gap;
        const r={x:x+ux*d-item.w/2,y:y+uy*d-item.h/2,w:item.w,h:item.h};
        const expanded={x:r.x-2,y:r.y-2,w:r.w+4,h:r.h+4};
        if(expanded.x<3||expanded.y<3||expanded.x+expanded.w>width-3||expanded.y+expanded.h>height-3)continue;
        if(boxes.some(b=>overlap(expanded,b)))continue;
        if(obstacles.points.some(([px,py])=>overlap(expanded,{x:px-3,y:py-3,w:6,h:6})))continue;
        if(obstacles.lines.some(([a,b])=>hits(a,b,expanded)))continue;
        const score=gap+.03*i;
        if(score<bestScore){best=r;bestScore=score;}
      }
      if(best)break;
    }
    results.push(best);
    if(best)boxes.push(best);
  }
  return results;
}
// Retry with measured compact font only when ordinary placement fails.
// Try constrained labels first without sacrificing the collision checks.
function layoutCompactMeasurements(items, compactItems, obstacles, width, height){
  const normal=layoutMeasurementLabels(items,obstacles,width,height);
  if(normal.every(Boolean))return {positions:normal,compact:false};
  const order=items.map((_,i)=>i).sort((a,b)=>Number(!!normal[a])-Number(!!normal[b])||a-b);
  const retry=layoutMeasurementLabels(order.map(i=>({...compactItems[i],compact:true})),obstacles,width,height);
  const positions=Array(items.length).fill(null);
  order.forEach((i,j)=>{positions[i]=retry[j];});
  if(positions.filter(Boolean).length>normal.filter(Boolean).length)
    return {positions,compact:true};
  return {positions:normal,compact:false};
}
// Last in-figure fallback: named dimensions with short, dashed leaders.
// Keep direct placements intact. Prefer leaders without crossing geometry;
// if unavoidable, allow the leader (never the text) to cross a single line.
function layoutLeaderMeasurements(items, positions, obstacles, width, height) {
  const out=positions.slice();
  const pad=3, overlap=(a,b)=>a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y;
  const expand=(r,p=pad)=>({x:r.x-p,y:r.y-p,w:r.w+2*p,h:r.h+2*p});
  const pointBoxes=obstacles.points.map(([x,y])=>({x:x-4,y:y-4,w:8,h:8}));
  const reserved=[...pointBoxes,...(obstacles.nameBoxes||[]),...positions.filter(Boolean)];
  function hits(a,b,r){
    let lo=0,hi=1;
    const dx=b[0]-a[0],dy=b[1]-a[1];
    for(const [p,q] of [[-dx,a[0]-r.x],[dx,r.x+r.w-a[0]],[-dy,a[1]-r.y],[dy,r.y+r.h-a[1]]]){
      if(Math.abs(p)<1e-10){if(q<0)return false;continue;}
      const t=q/p;if(p<0)lo=Math.max(lo,t);else hi=Math.min(hi,t);
      if(lo>hi)return false;
    }
    return true;
  }
  function crosses(a,b,c,d){
    const dx=b[0]-a[0],dy=b[1]-a[1],ex=d[0]-c[0],ey=d[1]-c[1];
    const det=dx*ey-dy*ex;
    if(Math.abs(det)<1e-8)return false;
    const t=((c[0]-a[0])*ey-(c[1]-a[1])*ex)/det;
    const u=((c[0]-a[0])*dy-(c[1]-a[1])*dx)/det;
    return t>0.035&&t<.99&&u>=0&&u<=1;
  }
  const leaders=[];
  for(let i=0;i<items.length;i++){
    const item=items[i];if(out[i]||!item.attachment)continue;
    const [a,b]=item.attachment,dx=b[0]-a[0],dy=b[1]-a[1],L=Math.hypot(dx,dy);
    if(L<1e-7)continue;
    const ux=dx/L,uy=dy/L,nx=-uy,ny=ux;
    let best=null,score=Infinity;
    for(const t of [.5,.35,.65,.2,.8,.12,.88,.28,.72,.42,.58]){
      const target=[a[0]+t*dx,a[1]+t*dy];
      if(obstacles.points.some(p=>Math.hypot(p[0]-target[0],p[1]-target[1])<9))continue;
      // Avoid starting a leader at the intersection of two distinct lines.
      if(obstacles.lines.some(([p,q])=>{
        const lx=q[0]-p[0],ly=q[1]-p[1],ll=Math.hypot(lx,ly);
        if(ll<1e-7||Math.abs(lx*uy-ly*ux)/ll<.04)return false;
        const s=((target[0]-p[0])*lx+(target[1]-p[1])*ly)/(ll*ll);
        return s>=0&&s<=1&&Math.hypot(target[0]-p[0]-s*lx,target[1]-p[1]-s*ly)<5;
      }))continue;
      for(const side of [1,-1])for(const skew of [0,-.35,.35,-.7,.7])for(const gap of [20,26,32,40,48,56,64,72]){
        const vx=nx*side+ux*skew,vy=ny*side+uy*skew,vl=Math.hypot(vx,vy),vx1=vx/vl,vy1=vy/vl;
        const support=Math.abs(vx1)*item.w/2+Math.abs(vy1)*item.h/2;
        const cx=target[0]+vx1*(support+gap),cy=target[1]+vy1*(support+gap);
        const r={x:cx-item.w/2,y:cy-item.h/2,w:item.w,h:item.h},e=expand(r);
        if(e.x<5||e.y<5||e.x+e.w>width-5||e.y+e.h>height-5)continue;
        if(reserved.some(n=>overlap(e,n))||obstacles.lines.some(([p,q])=>hits(p,q,e))||leaders.some(([p,q])=>hits(p,q,e)))continue;
        const edge=Math.min(Math.abs(vx1)>1e-8?item.w/2/Math.abs(vx1):Infinity,Math.abs(vy1)>1e-8?item.h/2/Math.abs(vy1):Infinity);
        const end=[cx-vx1*(edge+2),cy-vy1*(edge+2)];
        if(reserved.some(n=>hits(target,end,expand(n,1))))continue;
        if(leaders.some(([p,q])=>crosses(target,end,p,q)))continue;
        const crossing=obstacles.lines.filter(([p,q])=>crosses(target,end,p,q)).length;
        if(crossing>1)continue;
        const cost=crossing*180+Math.hypot(end[0]-target[0],end[1]-target[1])+Math.abs(t-.5)*L*.25+Math.abs(skew)*5;
        if(cost<score){score=cost;best={...r,leader:[target,end]};}
      }
    }
    if(best){out[i]=best;reserved.push(best);leaders.push(best.leader);}
  }
  return out;
}
// Tight direct labels are tried only after standard placement fails.
// Preserve existing labels and collision checks. Never draw a leader.
function layoutTightMeasurements(items, positions, obstacles, width, height){
  const out=positions.slice();
  for(let i=0;i<items.length;i++){
    if(out[i]||!items[i].attachment)continue;
    const reserved={...obstacles,nameBoxes:[...(obstacles.nameBoxes||[]),...out.filter(Boolean)]};
    const [candidate]=layoutMeasurementLabels([{...items[i],tight:true}],reserved,width,height);
    if(candidate)out[i]=candidate;
  }
  return out;
}
// Try a modest viewport expansion only when the original layout cannot
// place every measurement. Preserve the first successful full layout.
// A failed candidate must not replace a previous valid drawing.
function chooseFitLayout(attempt,adaptive=true){
  const factors=adaptive?[1.28,1.20,1.14,1.08]:[1.28];
  let best=null,last=null;
  for(const factor of factors){
    last=factor;
    try{
      const missing=attempt(factor);
      if(!Number.isInteger(missing)||missing<0)throw Error("invalid layout result");
      if(!best||missing<best.missing)best={factor,missing};
      if(missing===0)return best;
    }catch(e){if(!adaptive)throw e;}
  }
  if(!best)throw Error("no valid label layout");
  if(last!==best.factor){
    const missing=attempt(best.factor);
    if(missing!==best.missing)throw Error("unstable layout");
  }
  return best;
}
if(typeof module!=="undefined" && module.exports){module.exports={layoutMeasurementLabels,layoutPointNames,layoutCompactMeasurements,layoutLeaderMeasurements,layoutTightMeasurements,chooseFitLayout};}
