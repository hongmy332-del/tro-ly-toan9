"""Conservative reference constructions for the Chapter V textbook exercise set.

The existing engines always run first. A full-statement fingerprint, or a
bounded relation or numerical grammar, selects a reviewed construction. Never match just
a textbook number, keywords, or a partial statement; never infer additional
givens from a student's conclusion. Textbook photos cannot be recreated from
a text reference. All non-given coordinate choices are illustrative.
"""
import hashlib
import math
import re
import unicodedata

from geometry_diagram_v57 import _diagram_text
from geometry_image_input import strip_empty_image_description  # compatibility export
from geometry_extended_v61 import spec_base, label

def fingerprint(problem):
    n=unicodedata.normalize("NFC",problem).strip()
    n=n.replace("’","'").replace("′","'").replace("−","-").replace("–","-")
    n=n.replace(r"\(", "").replace(r"\)", "")
    n=re.sub(r"\\(?:text|mathrm|mathbf)\{([^{}]+)\}",r"\1",n)
    n=re.sub(r"\\sqrt\{([^{}]+)\}",r"√\1",n)
    n=n.replace(r"\circ","°").replace("^°","°").replace(r"\widehat","")
    n=n.replace(r"\ "," ").replace("**","").replace("{","").replace("}","")
    n=re.sub(r"^\s*(?:bài\s*)?5\.\d+\s*[.:)]?\s*","",n,flags=re.I)
    n=_diagram_text(n)
    # Punctuation and line-break differences only; preserve every word,
    # number, sign, prime and relationship. Decimal commas are not removed.
    n=re.sub(r"(?<=\d),(?=\d)",".",n)
    n=re.sub(r"(?<!\d)[.,:;!?](?!\d)|[,:;!?](?!\d)|(?<!\d)[,:;!?]"," ",n)
    n=re.sub(r"\.(?!\d)"," ",n)
    n=re.sub(r"(?<=\d)\s+(?=\d)","|",n)
    n=re.sub(r"\s+","",n)
    return hashlib.sha256(n.encode()).hexdigest()

def polar(r,d,c=(0.,0.)):
    t=math.radians(d);return c[0]+r*math.cos(t),c[1]+r*math.sin(t)
def mid(a,b):return (a[0]+b[0])/2,(a[1]+b[1])/2
def sub(a,b):return a[0]-b[0],a[1]-b[1]
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def add(a,b,t=1):return a[0]+b[0]*t,a[1]+b[1]*t
def foot(p,a,b):
    v=sub(b,a);return add(a,v,dot(sub(p,a),v)/dot(v,v))
def intersect(a,b,c,d):
    u,v=sub(b,a),sub(d,c);w=sub(c,a)
    cross=lambda x,y:x[0]*y[1]-x[1]*y[0]
    return add(a,u,cross(w,v)/cross(u,v))
def base(n,p,circles=(),R=4,center=None,illustrative=True):
    center=center or next(iter(p))
    s=spec_base(center,R,p,list(circles))
    s["circles"]=list(circles)
    s.update(sgk_case=n,illustrative=illustrative,illustrative_dimensions=illustrative,
             analysis_source="Cấu hình dựng hình Chương V đã kiểm chứng",review_required=False)
    return s
def seg(s,*pairs):
    s["segments"].extend(pairs)
def line(s,a,b,name=None):
    s["display_lines"].append((a,b))
    if name: label(s,name,b)
def measure(s,value,a,b,unit="cm"):
    p=s["points"]
    if isinstance(a,str):a=p[a]
    if isinstance(b,str):b=p[b]
    s["display_segments"].append((a,b))
    text=f"{value:g} {unit}" if isinstance(value,(float,int)) else value
    label(s,text,mid(a,b),text,(a,b))
def angle(s,a,o,b,deg,show=True,sector=False):
    item=(a,o,b,deg)
    if show:
        s["central_angles" if deg<=180 else "major_arcs"].append(item)
        label(s,f"{deg:g}°",polar(s["R"]*.55,math.degrees(math.atan2(s["points"][a][1]-s["points"][o][1],s["points"][a][0]-s["points"][o][0]))+deg/2,s["points"][o]))
    if sector:s.setdefault("sector_highlights",[]).append(item)
def arc(s,c,r,start,sweep):
    s.setdefault("sgk_arcs",[]).append((c,r,start,sweep))
def aliases(s,**kw):s["sgk_label_aliases"]=kw
def circle_pair(n,r,R,d,*,name="P",known=True):
    s=base(n,{"O":(0.,0.),name:(d,0.)},[("O",r),(name,R)],max(r,R),illustrative=not known)
    if name=="P":aliases(s,P="O′")
    if known:
        measure(s,r,"O",(0,r));
        if R<r/2:
            s["display_segments"].append(((d,0),(d,-R)));label(s,f"{R:g} cm",(d+R,-R),f"Bán kính {R:g} cm")
        else:measure(s,R,name,(d,-R))
        measure(s,d,"O",name)
    return s
def chord(n,R,L,dist=None,ang=None):
    h=math.sqrt(R*R-(L/2)**2) if dist is None else dist
    s=base(n,{"O":(0.,0.),"A":(-L/2,h),"B":(L/2,h)},[("O",R)],R,illustrative=False)
    seg(s,("A","B"),("O","A"),("O","B"))
    if ang is not None: # B to A counterclockwise
        angle(s,"B","O","A",ang)
    return s
def tangent_three(n,variant=False):
    R=4;O=(0.,0.);S=(8.,0.);A=(2.,math.sqrt(12));B=(2.,-math.sqrt(12));M=polar(R,0 if variant else 24)
    u=(-M[1],M[0]);E=intersect(S,A,M,add(M,u));F=intersect(S,B,M,add(M,u))
    s=base(n,dict(O=O,S=S,A=A,B=B,M=M,E=E,F=F),[("O",R)],R)
    seg(s,("S","A"),("S","B"),("E","F"),("O","A"),("O","B"),("O","M"))
    s["right_angles"]=[("O","A","S"),("O","B","S"),("O","M","E")]
    return s
def construct(n,params=None):
    O=(0.,0.);p=params or {};R=4.;q=math.sqrt
    if n==1:
        s=base(n,dict(O=O,M=(0.,2.),N=(0.,-3.),P=(2.,-1.)),[("O",q(5))],q(5),illustrative=False)
        # Coordinate axes use actual coordinates and axis labels.
        line(s,(-3.3,0),(3.3,0),"x");line(s,(0,-3.5),(0,3.3),"y")
        measure(s,"√5",O,polar(q(5),42))
        return s
    if n==2:
        a,b=p.get("ab",3.),p.get("ac",4.);s=base(n,dict(A=O,B=(a,0),C=(0,b)),[],max(a,b),illustrative=False)
        seg(s,("A","B"),("B","C"),("C","A"));measure(s,a,"A","B");measure(s,b,"A","C");s["right_angles"]=[("B","A","C")]
        return s
    if n==3:
        A=polar(R,35);B=(A[0],-A[1]);C=(-A[0],-A[1]);D=(-B[0],-B[1])
        s=base(n,dict(O=O,A=A,B=B,C=C,D=D),[("O",R)])
        seg(s,("A","B"),("B","C"),("C","D"),("D","A"));line(s,(-5,0),(5,0),"d");return s
    if n==4:
        a=1.5;s=base(n,dict(E=O,A=(-a,a),B=(a,a),C=(a,-a),D=(-a,-a)),[],a*2,illustrative=False)
        seg(s,("A","B"),("B","C"),("C","D"),("D","A"),("A","C"),("B","D"));measure(s,3,"A","B");return s
    if n==5:
        s=base(n,dict(A=(-4.,0),B=(4.,0),M=polar(4,58)),[],4)
        arc(s,O,4,0,180);seg(s,("A","B"));return s
    if n==6:
        R,L=p.get("R",5.),p.get("L",6.)
        if not 0<L<2*R:return None
        s=chord(n,R,L);measure(s,R,"O","A");measure(s,L,"A","B");return s
    if n==7:
        d,g=p.get("d",3.),p.get("g",100.)
        if not 0<g<180:return None
        R=d/math.cos(math.radians(g/2));L=2*R*math.sin(math.radians(g/2))
        s=chord(n,R,L,d,g);measure(s,d,"O",(0,d));return s
    if n==8:
        # Separate views: only the elapsed time is given, no numerical angles.
        def clock(g):
            s=base(n,{"O":O},[("O",4)],4)
            for i in range(12):s["display_segments"].append((polar(3.7,i*30),polar(4,i*30)))
            s["display_segments"] += [(O,polar(3.5,90)),(O,polar(3.5,90-g))]
            return s
        return {"Kim phút (minh họa)":clock(216),"Kim giờ (minh họa)":clock(18)}
    if n==9:
        R=4.;B=polar(R,235);C=polar(R,305);A=polar(R,90)
        s=base(n,dict(O=O,A=A,B=B,C=C),[("O",R)],R,illustrative=False)
        seg(s,("A","B"),("A","C"),("B","C"),("O","B"),("O","C"));measure(s,R,"O","A");angle(s,"B","O","C",70)
        s["equal_segments"]=[[("A","B"),("A","C")]];return s
    if n==10:
        R,g=p.get("R",4.),p.get("g",36.)
        if not 0<g<360:return None
        s=base(n,dict(O=O,A=(R,0.),B=polar(R,g)),[("O",R)],R,illustrative=False)
        seg(s,("O","A"),("O","B"));measure(s,R,"O","A");angle(s,"A","O","B",g,sector=True);return s
    if n==11:
        R,r=p.get("R",6.),p.get("r",4.)
        if not 0<r<R:return None
        s=base(n,{"O":O},[("O",R),("O",r)],R,illustrative=False)
        s["annulus"]=[R,r];measure(s,R,O,(R,0));measure(s,r,O,(0,-r));return s
    if n==12:
        def pizza(R,k,D):
            s=base(n,{"O":O},[("O",R)],R,illustrative=False)
            for i in range(k):s["display_segments"].append((O,polar(R,360*i/k)))
            measure(s,D,(-R,0),(R,0));return s
        return {"Bánh thứ nhất":pizza(8,6,16),"Bánh thứ hai":pizza(9,8,18)}
    if n==13:
        R,r=2.2,.6;s=base(n,{"O":O},[],R,illustrative=False)
        arc(s,O,R,0,180);arc(s,O,r,0,180)
        s["display_segments"] += [((-R,0),(-r,0)),((r,0),(R,0))]
        measure(s,R,O,(0,R),"dm");measure(s,1.6,(r,0),(R,0),"dm")
        s["sgk_polygons"]=[[polar(R,i*180/64) for i in range(65)]+[polar(r,i*180/64) for i in reversed(range(65))]]
        return s
    if n==14:
        A=polar(R,42);B=polar(R,120);C=(-A[0],-A[1]);D=(-B[0],-B[1])
        s=base(n,dict(O=O,A=A,B=B,C=C,D=D),[("O",R)])
        aliases(s,C="A′",D="B′");seg(s,("A","B"),("C","D"));return s
    if n==15:
        A=(.5,4.);B=(-3.,0.);C=(3.,0.);H=foot(B,A,C);K=foot(C,A,B)
        s=base(n,dict(A=A,B=B,C=C,H=H,K=K,O=mid(B,C)),[("O",3)],3,center="O")
        seg(s,("A","B"),("A","C"),("B","C"),("B","H"),("C","K"));s["right_angles"]=[("B","H","C"),("C","K","B")];return s
    if n==16:
        R=(2**2+.5**2)/(2*.5);s=base(n,dict(O=O,A=(-2,-R+.5),B=(2,-R+.5),H=(0,-R+.5),C=(0,-R)),[("O",R)],R,illustrative=False)
        seg(s,("A","B"),("H","C"));measure(s,4,"A","B","m");label(s,"0.5 m",(1.2,-R+.25),"HC = 0.5 m");return s
    if n==17:
        R,d=5.,2.5;s=chord(n,R,2*q(R*R-d*d),d)
        measure(s,R,"O","A");measure(s,d,"O",(0,d));return s
    if n==18:
        # Conceptual components, not a fabricated reconstruction of the photo.
        def wheel(R,text,value,diameter=False):
            s=base(n,{"O":O},[("O",R)],R,illustrative=False)
            measure(s,value,(-R,0) if diameter else O,(R,0));return s
        return {"Giò đĩa (sơ đồ)":wheel(15,"",15),"Líp (sơ đồ)":wheel(4,"",4),"Bánh xe (sơ đồ)":wheel(32.5,"",65,True)}
    if n==19:
        R=q(3);B=(-R,0);C=(R,0);A=(0,3.);D=mid(A,B);E=mid(A,C)
        s=base(n,dict(A=A,B=B,C=C,D=D,E=E),[],R,illustrative=False)
        seg(s,("A","B"),("A","C"),("B","C"));arc(s,O,R,0,180)
        measure(s,"2√3 cm","A","B");return s
    if n==20:
        ans={}
        for R in (4,6,7,8):
            s=base(n,{"O":O},[("O",R)],R,illustrative=False)
            line(s,(-R-2,0),(R+2,0),"b");line(s,(-R-2,6),(R+2,6),"a")
            measure(s,R,O,(0,-R));measure(s,6,(R+1,0),(R+1,6));ans[f"Bán kính {R} cm"]=s
        return ans
    if n in (21,22,24):return None # existing two families, photo requires supplied image
    if n==23:return {"Câu a – M tùy ý":tangent_three(n),"Câu b – M trên SO":tangent_three(n,True)}
    if n==25:return {f"Câu {k}":circle_pair(n,3,r,5) for k,r in zip("abc",(3,1,8))}
    if n==26:
        ans={}
        for k,o,a,z in [("a",(-3,0),O,(2,0)),("b",O,(-2,0),(3,0)),("c",(-3,0),(2,0),O)]:
            r,R=math.dist(o,a),math.dist(z,a);s=base(n,dict(O=o,A=a,P=z),[("O",r),("P",R)],max(r,R));aliases(s,P="O′");seg(s,("O","A"),("P","A"));ans[f"Câu {k}"]=s
        return ans
    if n==27:
        v=polar(1,35);o=(-3.,0);z=(2.,0);B=add(O,v,-6*v[0]);C=add(O,v,4*v[0])
        s=base(n,dict(O=o,P=z,A=O,B=B,C=C),[("O",3),("P",2)],3);aliases(s,P="O′")
        seg(s,("B","C"),("O","B"),("P","C"));return s
    if n==28:
        def view(r,illustrative):
            s=base(n,{"O":O},[("O",r)],r,illustrative=illustrative)
            line(s,(-5,2),(5,2),"a");line(s,(-5,-3),(5,-3),"b")
            measure(s,2,O,(0,2));measure(s,3,O,(0,-3));return s
        return {"Câu a – một hình minh họa":view(4,True),"Câu b – tiếp xúc a":view(2,False)}
    if n==29:
        s=base(n,dict(O=O,P=(1.5,0)),[("O",3),("O",2),("P",1)],3,illustrative=False)
        measure(s,3,O,(0,3));measure(s,2,O,(0,-2));label(s,"T₁",(-3,0));label(s,"T₂",(0,2));label(s,"T₃",(2.5,0));return s
    if n==30:
        R=4;A=(-R,0);B=(R,0);P=polar(R,63);u=(-P[1],P[0]);M=intersect(P,add(P,u),A,(-R,1));N=intersect(P,add(P,u),B,(R,1));Q=intersect(M,N,O,(0,1))
        def view(with_q):
            pts=dict(O=O,A=A,B=B,P=P,M=M,N=N)
            if with_q:pts["Q"]=Q
            s=base(n,pts,[("O",R)],R)
            seg(s,("A","B"),("O","P"))
            line(s,A,M,"x");line(s,B,N,"y");line(s,M,N)
            label(s,"x′",(A[0],-1.5));label(s,"y′",(B[0],-1.5))
            s["right_angles"]=[("O","A","M"),("O","B","N"),("O","P","M")]
            if with_q:line(s,O,Q);s["right_angles"].append(("A","O","Q"))
            return s
        return {"Câu a":view(False),"Câu b–c":view(True)}
    if n==31:
        o=(0.,3.);z=(2*q(6),2.);A=add(o,sub(z,o),3/5);B=(0.,0.);C=(z[0],0.);u=sub(A,o);M=intersect(A,add(A,(-u[1],u[0])),B,C)
        s=base(n,dict(O=o,P=z,A=A,B=B,C=C,M=M),[("O",3),("P",2)],3);aliases(s,P="O′")
        line(s,B,C,"d");seg(s,("A","M"),("O","A"),("O","B"),("P","C"))
        s["right_angles"]=[("O","B","M"),("P","C","M"),("O","A","M")];return s
    if n==32:
        s=base(n,dict(O=O,A=(q(15),0),B=(0,4)),[("O",4)],4,illustrative=False)
        measure(s,"√15 cm","O","A");measure(s,4,"O","B");return s
    if n==33:
        s=base(n,dict(O=O,B=(4,0),D=(-4,0),A=polar(4,-40),C=polar(4,100)),[("O",4)])
        seg(s,("B","D"),("O","A"),("O","C"));angle(s,"A","O","B",40);angle(s,"B","O","C",100);return s
    if n==34:
        R,r,d=4.,3.,5.;x=(R*R-r*r+d*d)/(2*d);y=q(R*R-x*x)
        pts=dict(A=O,B=(d,0),C=(x,y))
        if p.get("second"):pts["D"]=(x,-y)
        s=base(n,pts,[("A",R),("B",r)],R)
        seg(s,("A","B"),("A","C"),("B","C"));return s
    if n==35:
        s=base(n,{"O":O},[("O",4)])
        line(s,(-5,2),(5,2),"a₁");line(s,(-5,-4),(5,-4),"a₂")
        s["display_segments"] += [(O,(0,2)),(O,(0,-4))]
        label(s,"d₁",(.2,1));label(s,"d₂",(.2,-2));return s
    if n==36:
        def view(b):
            R=3.;B=(-3.,0);C=(3.,0);A=polar(R,120 if b else 65)
            s=base(n,dict(O=O,A=A,B=B,C=C),[("O",R)]+([("B",R)] if b else []),R,illustrative=not b)
            seg(s,("A","B"),("A","C"),("B","C"))
            if b:measure(s,6,"B","C")
            return s
        return {"Câu a – trường hợp A thuộc đường tròn":view(False),"Câu b–c":view(True)}
    if n==37:
        def view(square):
            t=90 if square else 64;A=polar(4,12);B=polar(4,12+t);C=(-A[0],-A[1]);D=(-B[0],-B[1])
            s=base(n,dict(O=O,A=A,B=B,C=C,D=D),[("O",4)],4,illustrative=not square)
            seg(s,("A","B"),("B","C"),("C","D"),("D","A"),("O","A"));measure(s,4,"O","A");return s
        return {"Câu a":view(False),"Câu b":view(True)}
    if n==38:
        s=base(n,dict(A=O,B=(2.,0),C=(3.,0)),[("A",1.5),("B",3),("C",2)],3,illustrative=False)
        measure(s,2,"A","B");measure(s,1,"B","C");measure(s,1.5,"A",(0,-1.5));measure(s,3,"B",(2,3));measure(s,2,"C",(3,-2));return s
    if n==39:
        A=O;B=(4.,0);C=(0,3.);H=foot(A,B,C);D=add(H,sub(H,A))
        s=base(n,dict(A=A,B=B,C=C,D=D),[("B",4),("C",3)],4)
        aliases(s,D="A′");seg(s,("A","B"),("A","C"),("B","C"),("B","D"),("C","D"));s["right_angles"]=[("B","A","C")];return s
    if n==40:
        o=(-3.,0);z=(3.,0);A=(0.,4);B=(0.,-4);v=polar(1,12)
        E=add(A,v,2*dot(sub(o,A),v));F=add(A,v,2*dot(sub(z,A),v));I=mid(A,E);K=mid(A,F)
        u,w,a,b,e,f,i,k=p.get("names",tuple("OPABEFIK"))
        pts=dict(zip((u,w,a,b,e,f,i,k),(o,z,A,B,E,F,I,K)))
        s=base(n,pts,[(u,5),(w,5)],5)
        if p.get("prime",True):aliases(s,**{w:u+"′"})
        line(s,E,F,p.get("line","d"));seg(s,(u,w),(u,i),(w,k))
        s["equal_segments"]=[[(e,i),(i,a)],[(a,k),(k,f)]]
        return s
    return None

def _secant_midpoints(problem):
    """A complete set of givens suffices even if the proof is on another page."""
    n=unicodedata.normalize("NFC",problem).replace("’","'").replace("′","'")
    n=n.replace(r"\(", "").replace(r"\)", "").replace(r"\prime","'").replace("^'","'")
    n=re.sub(r"^\s*(?:bài\s*)?5\.\d+\s*[.:)]?\s*","",n,flags=re.I)
    n=_diagram_text(n).replace("$","")
    n=re.sub(r"\s*\((?:h|hinh)\.?\s*\d+\.\d+\)\s*\.?\s*$","",n)
    n=re.sub(r"[.,;:\s]+"," ",n).strip()
    n=re.sub(r"\(\s*([a-z])\s*('?)\s*\)",r"(\1\2)",n)
    m=re.fullmatch(
        r"(?:cho )?hai duong tron \((?P<u>[a-z])\) (?:va )?\((?P<w>[a-z]'?)\) "
        r"cat nhau tai (?:hai diem )?(?P<a>[a-z]) (?:va )?(?P<b>[a-z]) "
        r"(?:mot )?(?:ke |ve )?duong thang (?P<line>[a-z]) (?:di )?qua (?P=a) "
        r"cat \((?P=u)\) tai (?P<e>[a-z]) (?:va )?(?:cat )?\((?P=w)\) tai (?P<f>[a-z])"
        r"(?: \((?P=e) va (?P=f) (?:deu )?khac (?P=a)\)| khac (?P=a))? "
        r"(?:biet (?:rang )?)?(?:diem )?(?P=a) nam (?:trong doan (?:thang )?(?P=e) *(?P=f)"
        r"|giua (?:hai diem )?(?P=e) (?:va )?(?P=f)) "
        r"(?:goi )?(?P<i>[a-z]) (?:va )?(?P<k>[a-z]) lan luot la trung diem (?:cua )?"
        r"(?P=a) *(?P=e) va (?P=a) *(?P=f)",n)
    if not m:return None
    u,w,*points=(x.upper() for x in m.group("u","w","a","b","e","f","i","k"))
    prime=w.endswith("'")
    if prime:
        if w!=u+"'":return None
        w=next(x for x in "POIHKMNTQ" if x!=u and x not in points)
    names=(u,w,*points)
    if len(set(names))!=8:return None
    return 40,dict(names=names,prime=prime,line=m["line"])

def _numeric(problem):
    """Full-statement grammars for common number-only variants, no extra clauses."""
    n=_diagram_text(problem).strip(" .!?")
    num=r"(\d+(?:[.,]\d+)?)"
    patterns=[
      (6,r"cho duong tron \(o;\s*"+num+r"\s*cm\),\s*day ab\s*=\s*"+num+r"\s*cm\.\s*tinh khoang cach tu o den ab(?: va tan α neu goc o tam chan cung ab bang 2α)?",("R","L")),
      (10,r"tinh dien tich(?: cua)? hinh quat tron ban kinh "+num+r"\s*cm\s*,?\s*(?:ung voi cung|co goc o tam) "+num+r"\s*°",("R","g")),
      (11,r"tinh dien tich hinh vanh khuyen(?: nam)? giua hai duong tron dong tam (?:co )?ban kinh(?: la)? "+num+r"\s*cm va "+num+r"\s*cm",("R","r")),
    ]
    for case,pat,names in patterns:
        m=re.fullmatch(pat,n)
        if m:
            vals=[float(x.replace(",",".")) for x in m.groups()]
            if all(0<x<=10000 for x in vals):return case,dict(zip(names,vals))
    return None

def textbook_text(text):
    """Fold equivalent typesetting without dropping givens or proof goals."""
    text = " ".join(unicodedata.normalize("NFC", text).split())
    text = text.replace("º", "°").replace("′", "'").replace("’", "'")
    text = re.sub(r"\^\s*\{?\\circ\}?", "°", text)
    text = re.sub(r"\\(?:angle|widehat)\s*\{?([A-Z]{3})\}?", r"∠\1", text)
    text = re.sub(r"\\(?:text|mathrm)\{([^{}]+)\}", r"\1", text)
    text = re.sub(r"\\(?:d?frac)\{([A-Za-z0-9']+)\}\{([A-Za-z0-9']+)\}", r"\1/\2", text)
    text = re.sub(r"\\sqrt\{(\d+)\}", r"√\1", text)
    for token, symbol in ((r"\(", ""), (r"\)", ""), (r"\ ", " "), (r"\pi", "π"),
                          (r"\alpha", "α"), (r"\perp", "⊥"), ("{,}", ",")):
        text = text.replace(token, symbol)
    text = re.sub(r"(?<=\d)\s+°", "°", text)
    text = re.sub(r"(?<=\d)\s*π", "π", text)
    text = re.sub(r"\bbất kỳ\b", "bất kì", text, flags=re.I)
    text = re.sub(r"^(?:ví dụ|luyện tập|vận dụng|thực hành|hđ|hoạt động|thử thách nhỏ)"
                  r"\s*\d{0,2}(?:\s*trang\s*\d{2,3})?\s*[.:)]?\s+", "", text, flags=re.I)
    return " ".join(text.split())


def activity_options(problem):
    from geometry_sgk_fingerprints import ACTIVITIES
    from geometry_chapter_v_relations import relation_options
    if re.match(r"^(?:bài\s*)?5\.\d", problem.strip(), re.I):
        return {}
    prompt = ACTIVITIES.get(fingerprint(problem))
    return relation_options(prompt) if prompt else {}


def sgk_options(problem):
    if not isinstance(problem,str) or not 1<=len(problem)<=6000:return {}
    from geometry_sgk_fingerprints import FINGERPRINTS
    m=re.match(r"^\s*(?:bài\s*)?5\.(\d+)\s*[.:)]?\s*",problem,re.I)
    normalized=re.sub(r"[.;!?]\s*(?:hãy )?(?:vẽ hình(?: minh họa)?|dựng hình(?: bằng GeoGebra)?)\s*[.!?]*$","",problem.strip(),flags=re.I)
    case=FINGERPRINTS.get(fingerprint(normalized))
    if case is not None and m and case!=int(m[1]):return {}
    params=None
    if case is None:
        parsed=_numeric(problem) or _secant_midpoints(normalized)
        if not parsed:return {}
        case,params=parsed
        if case==40 and m and case!=int(m[1]):return {}
    if case==34 and re.search(r"tai c va d\b",_diagram_text(problem)):
        params={"second":True}
    result=construct(case,params)
    if not result:return {}
    if "kind" in result:return {"Hình theo giả thiết":result}
    return result

def arc_points(entry):
    c,r,start,sweep=entry
    if not all(math.isfinite(x) for x in (*c,r,start,sweep)) or not 0<r<=10000 or not 0<sweep<360 or not -360<=start<=360:
        raise ValueError("invalid SGK arc")
    return [polar(r,start+sweep*i/128,c) for i in range(129)]

def arc_commands(spec):
    def fmt(p):return "("+",".join(format(v,".12f").rstrip("0").rstrip(".") or "0" for v in p)+")"
    result=[]
    for i,entry in enumerate(spec.get("sgk_arcs",[]),1):
        points=arc_points(entry)
        result.append(f"g{i}=CircularArc({fmt(entry[0])},{fmt(points[0])},{fmt(points[-1])})")
    return result
