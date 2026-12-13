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
  function clear(r){
    const expanded={x:r.x-pad,y:r.y-pad,w:r.w+2*pad,h:r.h+2*pad};
    return inside(expanded)&&!pointBoxes.some(b=>overlap(expanded,b))
      &&!boxes.some(b=>overlap(expanded,b))
      &&!obstacles.lines.some(([a,b])=>lineHitsBox(a,b,expanded));
  }
  const results=[];
  for(const item of items){
    const [ax,ay]=item.anchor;
    let best=null,bestScore=Infinity;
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
if(typeof module!=="undefined" && module.exports){module.exports={layoutMeasurementLabels};}
