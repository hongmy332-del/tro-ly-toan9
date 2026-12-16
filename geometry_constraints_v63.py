"""V6.3: bounded compositional Euclidean constraint engine.

No code, coordinates or constraints inferred from a proof goal are accepted
from a language model. All automatic constraints come from fully consumed
source clauses. Analytic branches and sampled free degrees of freedom are
searched with a fixed budget; no claim of complete nonlinear solving.
The final geometry is checked again against every original constraint.
"""
from dataclasses import dataclass
import math
import re
from geometry_diagram_v57 import _diagram_text
from geometry_extended_v61 import spec_base, label, number, fail
from geometry_plan_v61 import split_geometry_clauses

N=r"(\d+(?:[.,]\d+)?)"
C=r"\(\s*([a-z])(?:\s*;\s*(?:"+N+r"\s*cm|r))?\s*\)"
EPS=1e-7
MAX_STATES=5000

@dataclass(frozen=True)
class Relation:
    op:str
    names:tuple
    value:float|None
    evidence:str

def add(a,b):return (a[0]+b[0],a[1]+b[1])
def sub(a,b):return (a[0]-b[0],a[1]-b[1])
def mul(a,k):return (a[0]*k,a[1]*k)
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def perp(a):return (-a[1],a[0])
def norm(a):return math.hypot(*a)
def unit(a):
    d=norm(a)
    return mul(a,1/d) if d>1e-12 else None
def close(a,b,scale):
    return abs(a-b)<=EPS*max(scale,1e-12)
def point_close(a,b,scale):return close(norm(sub(a,b)),0,scale)
def direction(a,b):return unit(sub(b,a))

def circle_circle(a,r,b,s):
    u=direction(a,b);d=norm(sub(a,b))
    if u is None or d>r+s+EPS*max(r,s) or d<abs(r-s)-EPS*max(r,s):return []
    x=(d*d+r*r-s*s)/(2*d)
    h2=r*r-x*x
    if h2 < -EPS*max(r,s)**2:return []
    h=math.sqrt(max(0.,h2));c=add(a,mul(u,x));v=mul(perp(u),h)
    return [add(c,v)] if h<=EPS*max(r,s) else [add(c,v),sub(c,v)]

def line_circle(p,u,o,r):
    u=unit(u)
    if u is None:return []
    foot=add(p,mul(u,dot(sub(o,p),u)))
    h2=r*r-dot(sub(foot,o),sub(foot,o))
    if h2 < -EPS*r*r:return []
    h=math.sqrt(max(0.,h2))
    return [foot] if h<=EPS*r else [add(foot,mul(u,h)),sub(foot,mul(u,h))]

def line_line(a,u,b,v):
    u,v=unit(u),unit(v)
    if u is None or v is None:return []
    det=cross(u,v)
    if abs(det)<=EPS:return []
    return [add(a,mul(u,cross(sub(b,a),v)/det))]

def projection(p,a,b):
    u=direction(a,b)
    return [] if u is None else [add(a,mul(u,dot(sub(p,a),u)))]

def parse(problem):
    if not isinstance(problem,str) or not 1<=len(problem)<=6000:fail()
    givens,goals=split_geometry_clauses(problem)
    pieces=[]
    for ev in givens:
        pieces.extend(re.split(r",\s*(?=biết\s+)",ev,flags=re.I))
    radii={};rels=[];novel=False
    def push(op,names,ev,v=None):
        rels.append(Relation(op,tuple(x.upper() for x in names),v,ev))
    def circle(o,r,ev):
        o=o.upper()
        if o in radii:fail("inconsistent_measure")
        radii[o]=number(r) if r else None
        push("circle",[o],ev,radii[o])
    for ev in pieces:
        n=_diagram_text(ev).strip(" .;")
        m=re.fullmatch(r"cho duong tron\s*"+C+r"(?:\s+co duong kinh\s+([a-z])([a-z]))?",n)
        if m:
            circle(m[1],m[2],ev)
            if m[3]:push("diameter",[m[3],m[4],m[1]],ev)
            if m[2] is None:novel=True
            continue
        m=re.fullmatch(r"(?:cho|ve) hai duong tron\s*"+C+r"\s+va\s*"+C,n)
        if m:
            circle(m[1],m[2],ev);circle(m[3],m[4],ev);continue
        if not radii:fail()
        m=re.fullmatch(r"tren duong tron\s*\(([a-z])\)\s+lay\s+(?:hai diem|ba diem|bon diem|cac diem|diem)\s+([a-z](?:\s*(?:,|va)\s*[a-z])*)",n)
        if m:
            novel=True
            for a in re.findall(r"[a-z]",re.sub(r"\bva\b","",m[2])):push("on",[a,m[1]],ev)
            continue
        m=re.fullmatch(r"lay(?: diem)?\s+([a-z])\s+thuoc\s+(?:duong tron\s*)?\(([a-z])\)",n)
        if m:push("on",[m[1],m[2]],ev);continue
        m=re.fullmatch(r"(?:ve|ke)\s+duong kinh\s+([a-z])([a-z])\s+cua\s*(?:duong tron\s*)?\(([a-z])\)",n)
        if m:push("diameter",[m[1],m[2],m[3]],ev);continue
        m=re.fullmatch(r"(?:ve|ke|cho)\s+day\s+([a-z])([a-z])\s+cua\s*(?:duong tron\s*)?\(([a-z])\)",n)
        if m:
            push("on",[m[1],m[3]],ev);push("on",[m[2],m[3]],ev);push("segment",[m[1],m[2]],ev);continue
        m=re.fullmatch(r"(?:biet\s+)?(?:do dai\s+)?(?:day\s+)?([a-z])([a-z])\s*(?:=|bang|la)\s*"+N+r"\s*cm",n)
        if m:push("length",[m[1],m[2]],ev,number(m[3]));continue
        m=re.fullmatch(r"(?:goi\s+)?([a-z])\s+la trung diem cua\s+(?:day\s+|doan thang\s+)?([a-z])([a-z])",n)
        if m:push("mid",[m[1],m[2],m[3]],ev);continue
        m=re.fullmatch(r"goi\s+([a-z])\s+la hinh chieu vuong goc cua\s+([a-z])\s+tren duong thang\s+([a-z])([a-z])",n)
        if m:novel=True;push("foot",[m[1],m[2],m[3],m[4]],ev);continue
        m=re.fullmatch(r"(?:ve|ke)\s+([a-z])([a-z])\s+vuong goc voi\s+([a-z])([a-z])\s+tai\s+\2",n)
        if m:push("foot",[m[2],m[1],m[3],m[4]],ev);continue
        m=re.fullmatch(r"goi\s+([a-z])\s+la giao diem cua\s+(hai duong thang|hai doan thang)\s+([a-z])([a-z])\s+va\s+([a-z])([a-z])",n)
        if m:
            novel=True;push("line_cross" if m[2]=="hai duong thang" else "seg_cross",[m[1],m[3],m[4],m[5],m[6]],ev);continue
        m=re.fullmatch(r"goi\s+([a-z])\s+la giao diem thu hai cua duong thang\s+([a-z])([a-z])\s+voi duong tron\s*\(([a-z])\)",n)
        if m:novel=True;push("second",[m[1],m[2],m[3],m[4]],ev);continue
        m=re.fullmatch(r"qua\s+([a-z])\s+ke duong thang\s+(song song voi|vuong goc voi)\s+([a-z])([a-z]),\s*cat duong tron\s*\(([a-z])\)\s+tai\s+([a-z])",n)
        if m:
            novel=True;push("parallel_cut" if m[2]=="song song voi" else "perp_cut",[m[6],m[1],m[3],m[4],m[5]],ev);continue
        m=re.fullmatch(r"hai tiep tuyen cua duong tron\s*\(([a-z])\)\s+tai\s+([a-z])\s+va\s+([a-z])\s+cat nhau tai\s+([a-z])",n)
        if m:novel=True;push("tangent_cross",[m[4],m[1],m[2],m[3]],ev);continue
        m=re.fullmatch(r"(?:lay|cho)\s+diem\s+([a-z])\s+nam ngoai duong tron\s*\(([a-z])\)(?:\s+sao cho\s+\2\1\s*=\s*"+N+r"\s*cm)?",n)
        if m:push("outside",[m[1],m[2]],ev,number(m[3]) if m[3] else None);continue
        m=re.fullmatch(r"tu\s+([a-z])\s+ke hai tiep tuyen\s+\1([a-z])\s*(?:,|va)\s*\1([a-z])\s+voi duong tron\s*\(([a-z])\)(?:,\s*\2\s+va\s+\3\s+la cac tiep diem)?",n)
        if m:push("tangent_pair",[m[1],m[2],m[3],m[4]],ev);continue
        m=re.fullmatch(r"lay diem\s+([a-z])\s+nam tren\s+(doan thang|tia)\s+([a-z])([a-z])",n)
        if m:novel=True;push("on_segment" if m[2]=="doan thang" else "on_ray",[m[1],m[3],m[4]],ev);continue
        m=re.fullmatch(r"hai duong tron\s*\(([a-z])\)\s+va\s+\(([a-z])\)\s+cat nhau tai\s+([a-z])\s+va\s+([a-z])",n)
        if m:novel=True;push("circle_cross",[m[3],m[4],m[1],m[2]],ev);continue
        m=re.fullmatch(r"goc o tam\s+([a-z])([a-z])([a-z])\s*(?:=|bang|co so do)\s*"+N+r"\s*(?:°|do)",n)
        if m:
            v=number(m[4])
            if v>180:fail("inconsistent_measure")
            push("angle",[m[1],m[3],m[2]],ev,v);continue
        m=re.fullmatch(r"(?:biet\s+)?([a-z])([a-z])\s*=\s*([a-z])([a-z])",n)
        if m:novel=True;push("equal",[m[1],m[2],m[3],m[4]],ev);continue
        m=re.fullmatch(r"noi\s+([a-z]{2}(?:(?:,\s*|\s+va\s+)[a-z]{2})*)",n)
        if m:
            for pair in re.findall(r"[a-z]{2}",m[1]):
                if pair!="va":push("segment",pair,ev)
            continue
        fail()
    novel=novel or (any(c.op=='angle' for c in rels) and any(c.op=='length' for c in rels))
    if not novel:return None
    if not radii or len(radii)>3 or len(rels)>60:fail()
    # No unnamed or inferred points can be introduced by a metric or goal.
    declared=set(radii);members={}
    for c in rels:
        a=c.names
        if c.op=="on":members.setdefault(a[0],set()).add(a[1]);declared.add(a[0])
        elif c.op in ("diameter","angle"):
            for p in a[:2]:members.setdefault(p,set()).add(a[2]);declared.add(p)
        elif c.op in ("mid","foot","line_cross","seg_cross","second","parallel_cut","perp_cut","tangent_cross","on_segment","on_ray","outside"):
            declared.add(a[0])
        elif c.op=="tangent_pair":
            declared.update(a[1:3])
            for p in a[1:3]:members.setdefault(p,set()).add(a[3])
        elif c.op=="circle_cross":
            declared.update(a[:2])
            for p in a[:2]:members.setdefault(p,set()).update(a[2:])
    if len(declared)>20 or any(not set(c.names)<=declared for c in rels):fail()
    for c in rels:
        a=c.names
        if c.op=="second":
            if len(set(a[:3]))!=3 or a[0]==a[3]:fail("inconsistent_measure")
        elif c.op in ("parallel_cut","perp_cut"):
            if a[0]==a[1] or a[2]==a[3] or a[0] in a[2:] or a[0]==a[4]:fail("inconsistent_measure")
        elif len(set(a))!=len(a) and c.op!="equal":fail("inconsistent_measure")
        if c.op=="equal" and (a[0]==a[1] or a[2]==a[3]):fail("inconsistent_measure")
        circles= a[1:2] if c.op in ("on","outside","tangent_cross") else a[2:3] if c.op in ("diameter","angle") else a[-1:] if c.op in ("second","parallel_cut","perp_cut","tangent_pair") else a[2:] if c.op=="circle_cross" else ()
        if not set(circles)<=set(radii):fail()
    if any(v is None for v in radii.values()) and any(c.op=="length" or c.op=="outside" and c.value is not None for c in rels):
        fail("missing_measure")
    # Goals never become constraints. Reject additional hidden constructions
    # or unrecognized named objects, including conditional proof goals.
    for ev in goals:
        n=_diagram_text(ev).strip(" .;?")
        m=re.fullmatch(r"(?:chung minh|so sanh)\s+([a-z]{2})\s*(?:=|va|vuong goc voi|song song voi)\s*([a-z]{2})(?:\s+tai\s+([a-z]))?",n)
        if m: names="".join(x for x in m.groups() if x)
        else:
            m=re.fullmatch(r"tinh(?:\s+do dai)?\s+([a-z]{2})(?:\s+va\s+([a-z]{2}))?",n)
            if m:names="".join(x for x in m.groups() if x)
            else:
                m=re.fullmatch(r"tinh dien tich tam giac\s+([a-z]{3})",n)
                if m:names=m[1]
                else:fail()
        if not set(names.upper())<=declared:fail()
    return radii,rels,declared,members,goals

def constraints_satisfied(rels,pts,radii,scale,partial=False):
    """Independent residual checks, also used to prune search branches."""
    for c in rels:
        a=c.names;k=c.op
        if not set(a)<=pts.keys():
            if partial:continue
            return False
        q=[pts[x] for x in a]
        if k=="circle":continue
        if k=="on":ok=close(norm(sub(q[0],q[1])),radii[a[1]],scale)
        elif k=="length":ok=close(norm(sub(q[0],q[1])),c.value,scale)
        elif k=="segment":ok=norm(sub(*q))>EPS*scale
        elif k=="diameter":ok=point_close(mul(add(q[0],q[1]),.5),q[2],scale) and close(norm(sub(q[0],q[2])),radii[a[2]],scale)
        elif k=="mid":ok=point_close(q[0],mul(add(q[1],q[2]),.5),scale)
        elif k=="foot":
            u=direction(q[2],q[3]);ok=u is not None and close(cross(sub(q[0],q[2]),u),0,scale) and close(dot(sub(q[1],q[0]),u),0,scale)
        elif k in ("line_cross","seg_cross"):
            u,v=direction(q[1],q[2]),direction(q[3],q[4])
            ok=u is not None and v is not None and abs(cross(u,v))>EPS and close(cross(sub(q[0],q[1]),u),0,scale) and close(cross(sub(q[0],q[3]),v),0,scale)
            if ok and k=="seg_cross":
                ok=all(dot(sub(q[0],q[i]),sub(q[0],q[i+1]))<=EPS*scale**2 for i in (1,3))
        elif k=="second":
            u=direction(q[1],q[2]);r=radii[a[3]]
            ok=u is not None and close(cross(sub(q[0],q[1]),u),0,scale) and close(norm(sub(q[0],q[3])),r,scale) and any(close(norm(sub(q[i],q[3])),r,scale) for i in (1,2))
        elif k in ("parallel_cut","perp_cut"):
            u,v=direction(q[0],q[1]),direction(q[2],q[3])
            ok=u is not None and v is not None and close(cross(u,v) if k=="parallel_cut" else dot(u,v),0,1) and close(norm(sub(q[0],q[4])),radii[a[4]],scale)
        elif k=="tangent_cross":
            ok=all(close(norm(sub(q[i],q[1])),radii[a[1]],scale) and close(dot(sub(q[0],q[i]),sub(q[i],q[1])),0,scale**2) for i in (2,3))
            ok=ok and norm(sub(q[0],q[1]))>radii[a[1]]
        elif k=="tangent_pair":
            ok=all(close(norm(sub(q[i],q[3])),radii[a[3]],scale) and close(dot(sub(q[0],q[i]),sub(q[i],q[3])),0,scale**2) for i in (1,2))
            ok=ok and norm(sub(q[0],q[3]))>radii[a[3]]
        elif k=="outside":
            d=norm(sub(q[0],q[1]));ok=d>radii[a[1]]+EPS*scale and (c.value is None or close(d,c.value,scale))
        elif k in ("on_segment","on_ray"):
            u=direction(q[1],q[2]);ok=u is not None and close(cross(sub(q[0],q[1]),u),0,scale) and dot(sub(q[0],q[1]),u)>0
            if ok and k=="on_segment":ok=dot(sub(q[0],q[1]),u)<norm(sub(q[2],q[1]))
        elif k=="circle_cross":
            ok=all(close(norm(sub(q[i],q[j])),radii[a[j]],scale) for i in (0,1) for j in (2,3))
        elif k=="angle":
            u,v=direction(q[2],q[0]),direction(q[2],q[1]);ok=u is not None and v is not None and close(dot(u,v),math.cos(math.radians(c.value)),1) and all(close(norm(sub(q[i],q[2])),radii[a[2]],scale) for i in (0,1))
        elif k=="equal":ok=close(norm(sub(q[0],q[1])),norm(sub(q[2],q[3])),scale)
        else:return False
        if not ok:return False
    return True

def solve(radii,rels,declared,members):
    rs={p:(r if r is not None else 4.) for p,r in radii.items()}
    metrics=[*rs.values(),*(c.value for c in rels if c.op in ("length","outside") and c.value is not None)]
    scale=max(metrics)
    if min(metrics)<.001 or scale/min(metrics)>10000:fail("unsupported")
    first=next(iter(rs));count=0
    # Candidate proposals: exact finite constructions outrank free placements.
    # When several constraints apply to the same point, all are checked.
    angles=[0,45,90,135,180,225,270,315,30,60,120,150,210,240,300,330,15,75,165,255]
    def ring(o,r):return [add(o,(r*math.cos(math.radians(t)),r*math.sin(math.radians(t)))) for t in angles]
    def candidates(p,pts):
        def known(*names):return all(n in pts for n in names)
        def get(*names):return [pts[n] for n in names]
        domains=[];rings=[];supports=[]
        for o in sorted(members.get(p,set())):
            if known(o):rings.append((pts[o],rs[o]))
        for c in rels:
            a=c.names;k=c.op
            if p not in a:continue
            if k=="length":
                q=a[1] if p==a[0] else a[0]
                if known(q):rings.append((pts[q],c.value))
            elif k=="outside" and p==a[0] and known(a[1]):
                if c.value is not None:rings.append((pts[a[1]],c.value))
                else:domains.append((3,ring(pts[a[1]],2*rs[a[1]])))
            elif k=="diameter" and p in a[:2]:
                b=a[1] if p==a[0] else a[0]
                if known(b,a[2]):domains.append((0,[sub(mul(pts[a[2]],2),pts[b])]))
            elif k=="angle" and p in a[:2]:
                b=a[1] if p==a[0] else a[0];o=a[2]
                if known(b,o):
                    t=math.atan2(*reversed(sub(pts[b],pts[o])))
                    domains.append((0,[add(pts[o],(rs[o]*math.cos(t+s*math.radians(c.value)),rs[o]*math.sin(t+s*math.radians(c.value)))) for s in (1,-1)]))
            elif k=="mid" and p==a[0] and known(*a[1:]):domains.append((0,[mul(add(*get(*a[1:])),.5)]))
            elif k=="foot" and p==a[0] and known(*a[1:]):domains.append((0,projection(*get(*a[1:]))))
            elif k in ("line_cross","seg_cross") and p==a[0] and known(*a[1:]):
                x,y,z,w=get(*a[1:]);domains.append((0,line_line(x,sub(y,x),z,sub(w,z))))
            elif k=="second" and p==a[0] and known(*a[1:]):
                x,y,o=get(*a[1:]);domains.append((0,line_circle(x,sub(y,x),o,rs[a[3]])))
            elif k in ("parallel_cut","perp_cut") and p==a[0] and known(*a[1:]):
                x,y,z,o=get(*a[1:]);v=sub(z,y)
                domains.append((0,line_circle(x,perp(v) if k=="perp_cut" else v,o,rs[a[4]])))
            elif k=="tangent_cross" and p==a[0] and known(*a[1:]):
                o,x,y=get(*a[1:]);domains.append((0,line_line(x,perp(sub(x,o)),y,perp(sub(y,o)))))
            elif k=="tangent_pair" and p in a[1:3] and known(a[0],a[3]):
                x,o=get(a[0],a[3]);d=norm(sub(x,o));r=rs[a[3]]
                if d>r:rings.append((x,math.sqrt((d-r)*(d+r))))
                else:domains.append((0,[]))
            elif k in ("on_segment","on_ray") and p==a[0] and known(*a[1:]):
                x,y=get(*a[1:]);supports.append((x,sub(y,x)))
                domains.append((3,[add(x,mul(sub(y,x),t)) for t in ((.35,.65,.2,.8) if k=="on_segment" else (1.5,2,.35,.65,3))]))
            elif k=="circle_cross" and p in a[:2] and known(*a[2:]):
                o,z=get(*a[2:]);domains.append((0,circle_circle(o,rs[a[2]],z,rs[a[3]])))
            elif k=="equal":
                if p in a[:2] and a[0]!=a[1]:
                    b=a[1] if p==a[0] else a[0]
                    if known(b,*a[2:]):rings.append((pts[b],norm(sub(*get(*a[2:])))))
                if p in a[2:] and a[2]!=a[3]:
                    b=a[3] if p==a[2] else a[2]
                    if known(b,*a[:2]):rings.append((pts[b],norm(sub(*get(*a[:2])))))
        unique=[]
        for o,r in rings:
            if r<=EPS*scale:return (0,[])
            if not any(point_close(o,q,scale) and close(r,s,scale) for q,s in unique):unique.append((o,r))
        for x,u in supports:
            for o,r in unique:domains.append((0,line_circle(x,u,o,r)))
        if len(unique)>=2:
            for i,(o,r) in enumerate(unique):
                for z,s in unique[i+1:]:
                    if not point_close(o,z,scale):
                        domains.append((0,circle_circle(o,r,z,s)))
                    elif not close(r,s,scale):return (0,[])
        elif unique:domains.append((2,ring(*unique[0])))
        # Unrelated circle centers may have arbitrary separation ONLY if
        # explicitly tied to an already known center by a length or relation.
        if not domains:return None
        rank,values=min(domains,key=lambda x:(x[0],len(x[1])))
        out=[]
        for q in values:
            if max(map(abs,q))>100000 or any(point_close(q,v,scale) for v in pts.values()):continue
            if not any(point_close(q,v,scale) for v in out):out.append(q)
        return rank,out
    def search(pts):
        nonlocal count
        count+=1
        if count>MAX_STATES:fail("unsupported")
        if not constraints_satisfied(rels,pts,rs,scale,partial=True):return None
        if len(pts)==len(declared):return pts
        options=[]
        for p in sorted(declared-pts.keys()):
            c=candidates(p,pts)
            if c is not None:options.append((c[0],len(c[1]),p,c[1]))
        if not options:return None
        # A sampled domain is not complete. Try other available dependency
        # orders too; cap the search rather than pretending completeness.
        # At equal constraint rank, orient known circle centers first.
        # The first exact center distance can then lie on the horizontal axis.
        options.sort(key=lambda x:(x[0],x[2] not in rs,x[1],x[2]))
        for rank,_,p,values in options:
            for q in values:
                solution=search({**pts,p:q})
                if solution is not None:return solution
            if rank==0:break
        return None
    pts=search({first:(0.,0.)})
    if pts is None or not constraints_satisfied(rels,pts,rs,scale):fail("unsupported")
    return pts,rs

def verified_constraint_geometry(problem):
    graph=parse(problem)
    if graph is None:return None
    radii,rels,declared,members,goals=graph
    pts,rs=solve(radii,rels,declared,members)
    first=next(iter(rs));R=rs[first]
    spec=spec_base(first,R,pts,list(rs.items()))
    spec["illustrative"]=True
    spec["illustrative_dimensions"]=any(v is None for v in radii.values())
    spec["analysis_source"]="Geometry Constraint Engine V6.3"
    spec["constraint_engine"]="v63"
    def seg(a,b):
        if a!=b and not any(set(s)=={a,b} for s in spec["segments"]):spec["segments"].append((a,b))
    from decimal import Decimal
    fmt=lambda x:format(Decimal(str(x)).normalize(),"f")
    seen=set()
    for c in rels:
        a=c.names;k=c.op
        if (k,a,c.value) in seen:continue
        seen.add((k,a,c.value))
        spec["evidence"].append({"relation":c.evidence,"evidence":c.evidence})
        if k=="circle" and c.value is not None:
            o=pts[a[0]]
            # Opposite radius directions keep the two center/radius labels distinct.
            sign=-1 if len(rs)>1 and list(rs).index(a[0])%2 else 1
            target=add(o,(0.,sign*rs[a[0]]))
            spec["display_segments"].append((o,target))
            label(spec,f"{fmt(c.value)} cm",mul(add(o,target),.5),f"Bán kính ({a[0]}) = {fmt(c.value)} cm",(o,target))
        if k in ("length","outside") and c.value is not None:
            seg(*a);u,v=(pts[p] for p in a)
            label(spec,f"{fmt(c.value)} cm",mul(add(u,v),.5),f"{a[0]}{a[1]} = {fmt(c.value)} cm",(u,v))
        elif k=="segment":seg(*a)
        elif k=="diameter":seg(*a[:2])
        elif k=="mid":
            p,x,y=a;seg(x,y)
            spec["equal_segments"].append(((x,p),(p,y)))
        elif k=="foot":
            h,p,x,y=a;seg(p,h);seg(x,y)
            # A foot may lie outside the segment. Show the supporting line.
            if dot(sub(pts[h],pts[x]),sub(pts[h],pts[y]))>0:
                seg(h,x);seg(h,y)
            endpoint=x if norm(sub(pts[h],pts[x]))>EPS*R else y
            spec["right_angles"].append((p,h,endpoint))
        elif k in ("line_cross","seg_cross"):
            h,x,y,z,w=a;seg(x,y);seg(z,w)
            if k=="line_cross":
                if dot(sub(pts[h],pts[x]),sub(pts[h],pts[y]))>0:seg(h,x);seg(h,y)
                if dot(sub(pts[h],pts[z]),sub(pts[h],pts[w]))>0:seg(h,z);seg(h,w)
        elif k=="second":seg(a[1],a[2]);seg(a[0],a[1])
        elif k in ("parallel_cut","perp_cut"):seg(a[0],a[1]);seg(a[2],a[3])
        elif k=="tangent_cross":seg(a[0],a[2]);seg(a[0],a[3]);seg(a[1],a[2]);seg(a[1],a[3])
        elif k=="tangent_pair":
            for p in a[1:3]:seg(a[0],p);seg(a[3],p)
        elif k in ("on_segment","on_ray"):seg(a[1],a[2]);seg(a[0],a[1])
        elif k=="equal":
            seg(*a[:2]);seg(*a[2:]);spec["equal_segments"].append((a[:2],a[2:]))
        elif k=="angle":
            x,y,o=a
            # Current renderer supports angles of the primary circle only.
            if o!=first:fail()
            if cross(sub(pts[x],pts[o]),sub(pts[y],pts[o]))<0:x,y=y,x
            seg(o,x);seg(o,y);spec["central_angles"].append((x,o,y,c.value))
            t=math.atan2(*reversed(sub(pts[x],pts[o])))+math.radians(c.value)/2
            label(spec,f"{fmt(c.value)}°",add(pts[o],(.48*R*math.cos(t),.48*R*math.sin(t))),f"Góc {x}{o}{y} = {fmt(c.value)}°")
    # Display goals only as unmarked segments if they are explicitly named
    # calculation targets. No derived measures or proof marks are emitted.
    for ev in goals:
        m=re.fullmatch(r"tinh(?:\s+do dai)?\s+([a-z]{2})(?:\s+va\s+([a-z]{2}))?",_diagram_text(ev).strip(" .;?"))
        if m:
            for pair in m.groups():
                if pair:seg(*pair.upper())
    return spec
