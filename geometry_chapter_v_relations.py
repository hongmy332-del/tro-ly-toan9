"""Additive, bounded constructions for Chapter V relation families.

No exercise number lookup. Each grammar consumes the complete statement,
binds point names and quantitative givens, then builds with Euclidean
operations. Symbolic dimensions are illustrative, never presented as data.
Unrecognized clauses or inconsistent parameters deliberately return no figure.
"""
import math
import re
from geometry_diagram_v57 import _diagram_text
from geometry_extended_v61 import spec_base, label

N=r"\d+(?:[.,]\d+)?"
S=r"[+-]?"+N
P=r"([a-z])"
Z=(0.,0.)
def val(n):
    x=float(n.replace(",","."))
    if not math.isfinite(x) or abs(x)>10000:raise ValueError
    return x
def positive(n):
    x=val(n)
    if x<=0:raise ValueError
    return x
def distinct(*a):
    if len(set(a))!=len(a):raise ValueError
def polar(r,d,c=Z):
    a=math.radians(d);return (c[0]+r*math.cos(a),c[1]+r*math.sin(a))
def mid(a,b):return tuple((x+y)/2 for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b,t=1):return tuple(x+t*y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def foot(p,a,b):
    u=sub(b,a);return add(a,u,dot(sub(p,a),u)/dot(u,u))
def reflect(p,a,b=None):
    q=a if b is None else foot(p,a,b)
    return sub(add(q,q),p)
def base(family,pts,circles=(),R=4,center=None,illustrative=True):
    center=center or next(iter(pts))
    if any(math.dist(a,b)<1e-8 for i,a in enumerate(pts.values()) for b in list(pts.values())[i+1:]):raise ValueError
    p={k.upper():tuple(v) for k,v in pts.items()}
    s=spec_base(center.upper(),R,p,[(o.upper(),r) for o,r in circles])
    s["circles"]=[(o.upper(),r) for o,r in circles]
    s.update(chapter_geometry=family,illustrative=illustrative,illustrative_dimensions=illustrative,
             analysis_source="Quy tắc hình học · quan hệ Chương V",review_required=False)
    return s
def seg(s,*pairs):s["segments"].extend(tuple(x.upper() for x in pair) for pair in pairs)
def line(s,a,b,name=None):
    if math.dist(a,b)<1e-8:raise ValueError
    s["display_lines"].append((a,b))
    if name:label(s,name,b)
def ds(s,a,b):s["display_segments"].append((a,b))
def right(s,a,h,b):s["right_angles"].append((a.upper(),h.upper(),b.upper()))
def measure(s,v,a,b,unit="cm"):
    if isinstance(a,str):a=s["points"][a.upper()]
    if isinstance(b,str):b=s["points"][b.upper()]
    if math.dist(a,b)>1e-9:ds(s,a,b)
    label(s,f"{v:g} {unit}" if isinstance(v,(float,int)) else v,mid(a,b),attachment=(a,b))
def available(*used):
    return next(x for x in "oihkmpqstuvwxyzabcdefgjlnr" if x not in used)
def one(s):return {"Hình theo giả thiết":s}
def many(ss):return {f"Trường hợp {i+1}":s for i,s in enumerate(ss)}
def matches(n,p):return re.fullmatch(p,n)
def canonical(text):
    n=_diagram_text(text).strip(" .!?")
    n=n.replace("∠","goc ").replace("′","'").replace("’","'").replace("−","-")
    n=re.sub(r"\s+"," ",n)
    n=re.sub(r"^(?:bai\s+)?5\.\d+\s*[:.]?\s+","",n)
    return n

def basic(n):
    # Diameter and midpoint use the same geometric primitive.
    m=matches(n,r"(?:goi )?([a-z]) la trung diem (?:cua )?(?:doan thang )?([a-z])([a-z])\. (?:ve duong tron \(\1; \1\2\) va doan \2\3|chung minh(?: rang)? duong tron \(\1; \1\2\) di qua \3)")
    if m:
        o,a,b=m.groups();distinct(o,a,b)
        s=base("midpoint_circle",{o:Z,a:(-4.,0),b:(4.,0)},[(o,4)],center=o);seg(s,a+b);return one(s)
    m=matches(n,r"cho tam giac ([a-z])([a-z])([a-z]) vuong tai \1\. (?:ve \2\3 va duong tron duong kinh \2\3|chung minh(?: rang)? \1 thuoc duong tron duong kinh \2\3)")
    if m:
        a,b,c=m.groups();distinct(a,b,c);o=available(a,b,c)
        s=base("right_triangle_diameter",{a:(0.,0),b:(6.,0),c:(0.,4),o:(3.,2)},[(o,math.sqrt(13))],math.sqrt(13),o);seg(s,a+b,b+c,c+a);right(s,b,a,c);return one(s)
    m=matches(n,r"trong (?:he|mat phang) toa do ([a-z])xy, (?:ve|cho cac diem) (.+) va duong tron \(\1;\s*("+N+r")\)")
    if m:
        o,raw,rr=m.groups();R=positive(rr);pts={o:Z}
        for item in raw.split(", "):
            q=matches(item,r"([a-z])\(("+S+r");\s*("+S+r")\)")
            if not q or q[1] in pts:return None
            pts[q[1]]=(val(q[2]),val(q[3]))
        if not 2<=len(pts)<=9:return None
        s=base("coordinate_circle",pts,[(o,R)],R,o,False)
        extent=max(R,*[abs(x) for q in pts.values() for x in q])*1.2
        line(s,(-extent,0),(extent,0),"x");line(s,(0,-extent),(0,extent),"y");return one(s)
    m=matches(n,r"cho duong tron \(([a-z])\) duong kinh ([a-z])([a-z])\. (?:lay|cho) ([a-z]) thuoc \(\1\)\. ([a-z]) (?:la diem )?doi xung (?:voi )?\4 qua \1\. ([a-z]) (?:la diem )?doi xung (?:voi )?\4 qua \2\3")
    if m:
        o,a,b,p,q,t=m.groups();distinct(o,a,b,p,q,t)
        A=(-4.,0);B=(4.,0);M=polar(4,42);Nn=reflect(M,Z);T=reflect(M,A,B)
        s=base("diameter_reflections",{o:Z,a:A,b:B,p:M,q:Nn,t:T},[(o,4)],center=o)
        seg(s,a+b,p+q,p+t);return one(s)
    m=matches(n,r"cho duong tron \(([a-z])\)\. (?:hai diem )?([a-z]), ?([a-z]) thuoc \(\1\)\. (?:ve|goi) duong trung truc ([a-z]) cua (?:doan )?\2\3")
    if m:
        o,a,b,d=m.groups();distinct(o,a,b);A=(-3.2,2.4);B=(3.2,2.4)
        s=base("chord_bisector",{o:Z,a:A,b:B},[(o,4)],center=o);seg(s,a+b);line(s,(0,-5),(0,5),d);return one(s)
    m=matches(n,r"cho duong tron \(([a-z]);\s*(r|"+N+r" cm)\)\. ve day ([a-z])([a-z]) khong di qua \1\. noi \1\3, ?\1\4")
    if m:
        o,rr,a,b=m.groups();distinct(o,a,b);R=4 if rr=="r" else positive(rr[:-3])
        s=base("chord_not_diameter",{o:Z,a:polar(R,35),b:polar(R,145)},[(o,R)],R,o,rr=="r");seg(s,a+b,o+a,o+b)
        if rr!="r":measure(s,R,o,polar(R,230))
        return one(s)
    m=matches(n,r"cho tu giac ([a-z])([a-z])([a-z])([a-z]) co goc \2\1\3 va \2\4\3 deu bang 90°\. ve \2\3")
    if m:
        a,b,c,d=m.groups();distinct(a,b,c,d)
        s=base("two_right_angles",{a:polar(4,120),b:(-4.,0),c:(4.,0),d:polar(4,55)},[],center=b)
        seg(s,a+b,b+c,c+d,d+a,a+c,b+d);right(s,b,a,c);right(s,b,d,c);return one(s)
    m=matches(n,r"cho duong tron duong kinh ([a-z])([a-z]) va ([a-z]) thuoc duong tron\. ve tam giac \3\1\2")
    if m:
        b,c,a=m.groups();distinct(a,b,c);o=available(a,b,c)
        s=base("triangle_on_diameter",{o:Z,a:polar(4,60),b:(-4.,0),c:(4.,0)},[(o,4)],center=o);seg(s,a+b,b+c,c+a);return one(s)
    m=matches(n,r"cho duong tron \(([a-z])\)\. tren duong tron lay ba diem ([a-z]), ?([a-z]), ?([a-z])\. noi \1\2, ?\1\3, ?\1\4, ?\2\3, ?\3\4, ?\4\2")
    if m:
        o,a,b,c=m.groups();distinct(o,a,b,c)
        s=base("three_circle_points",{o:Z,a:polar(4,65),b:polar(4,330),c:polar(4,155)},[(o,4)],center=o);seg(s,o+a,o+b,o+c,a+b,b+c,c+a);return one(s)
    m=matches(n,r"cho tam giac ([a-z])([a-z])([a-z]) vuong can tai \1 noi tiep duong tron \(([a-z])\)")
    if m:
        a,b,c,o=m.groups();distinct(o,a,b,c)
        s=base("right_isosceles",{o:Z,a:(0,4.),b:(-4.,0),c:(4.,0)},[(o,4)],center=o);seg(s,a+b,b+c,c+a);right(s,b,a,c);s["equal_segments"]=[[(a.upper(),b.upper()),(a.upper(),c.upper())]];return one(s)
    m=matches(n,r"cho duong tron \(([a-z])\) va diem ([a-z]) thuoc \(\1\)\. duong trung truc cua \1\2 cat \(\1\) tai ([a-z]) va ([a-z])")
    if m:
        o,c,a,b=m.groups();distinct(o,a,b,c)
        s=base("radius_bisector",{o:Z,c:(4.,0),a:(2.,math.sqrt(12)),b:(2.,-math.sqrt(12))},[(o,4)],center=o)
        seg(s,o+c);line(s,(2.,-5),(2.,5));return one(s)

def sector(family,o,a,b,R,deg,*,show=True,region=None,known=True):
    distinct(o,a,b)
    if not 0<deg<360:raise ValueError
    s=base(family,{o:Z,a:polar(R,0),b:polar(R,deg)},[(o,R)],R,o,not known)
    item=(a.upper(),o.upper(),b.upper(),deg)
    seg(s,o+a,o+b)
    if region=="segment":
        seg(s,a+b);s["sgk_polygons"]=[[polar(R,deg*i/96) for i in range(97)]]
    elif region=="sector":s["sector_highlights"]=[item]
    if show:
        s["central_angles" if deg<=180 else "major_arcs"]=[item]
        label(s,f"{deg:g}°",polar(.5*R,deg/2))
    else:s["sgk_arcs"]=[(Z,R,0,deg)]
    return s

def areas(n):
    m=matches(n,r"cho duong tron \(([a-z]);\s*("+N+r") cm\)\. ([a-z]) va ([a-z]) thuoc \(\1\)\. goc \3\1\4 = ("+N+r")°\. tinh do dai hai cung \3\4")
    if m:
        o,rr,a,b,dd=m.groups();R=positive(rr);d=positive(dd)
        if d>180:return None
        s=sector("central_angle",o,a,b,R,d);measure(s,R,o,polar(R,220));return one(s)
    m=matches(n,r"(?:ve|tinh do dai) cung (?:tron )?("+N+r")° cua duong tron ban kinh ("+N+r") cm")
    if m:
        d,R=map(positive,m.groups());s=sector("arc_measure","o","a","b",R,d);measure(s,R,"o",polar(R,220));return one(s)
    m=matches(n,r"(?:tinh dien tich (?:cua )?|ve )hinh vanh khuyen (?:nam )?giua hai duong tron dong tam (?:co )?ban kinh (?:la )?("+N+r") (cm|m|dm) va ("+N+r") \2")
    if m:
        r,R=sorted([positive(m[1]),positive(m[3])]);unit=m[2]
        if R<=r:return None
        s=base("annulus",{"o":Z},[("o",R),("o",r)],R,"o",False);s["annulus"]=[R,r]
        measure(s,R,Z,polar(R,130),unit);measure(s,r,Z,polar(r,300),unit);return one(s)
    m=matches(n,r"(?:ve|tinh dien tich) hinh quat tron ban kinh ("+N+r") cm, do dai cung ("+N+r")π cm")
    if m:
        R,L=map(positive,m.groups());d=180*L/R
        s=sector("arc_length_sector","o","a","b",R,d,show=False,region="sector")
        measure(s,R,"o",polar(R,220));label(s,f"{L:g}π cm",polar(R*1.1,d/2));return one(s)
    m=matches(n,r"ve hinh quat tron ung voi ("+N+r")% dien tich hinh tron")
    if m:
        percent=positive(m[1]);s=sector("percentage_sector","o","a","b",4,percent*3.6,show=False,region="sector",known=False);return one(s)
    m=matches(n,r"(?:ve|tinh dien tich) hinh quat tron ban kinh ("+N+r") cm (?:co goc o tam|ung voi cung) ("+N+r")°")
    if m:
        R,d=map(positive,m.groups());s=sector("sector_angle","o","a","b",R,d,region="sector");measure(s,R,"o",polar(R,220));return one(s)
    m=matches(n,r"ve (hai|ba|bon|nam|sau) duong tron dong tam ban kinh (.+)")
    if m:
        items=re.split(r",\s+| va ",m[2]);length=dict(hai=2,ba=3,bon=4,nam=5,sau=6)[m[1]]
        if len(items)!=length:return None
        radii=[]
        for item in items:
            z=matches(item,r"("+N+r") cm")
            if not z:return None
            radii.append(positive(z[1]))
        if len(set(radii))!=length:return None
        R=max(radii);s=base("concentric",{"o":Z},[("o",r) for r in radii],R,"o",False)
        # Closely spaced rings leave no room for five attached labels at
        # phone width. Use an ordered radius key inside the drawing, with
        # bounds reserved explicitly, rather than collision-prone spokes.
        for i,r in enumerate(sorted(radii)):
            label(s,f"R = {r:g} cm",(R*1.43,R*(.78-1.56*i/(length-1))),f"Bán kính đường tròn thứ {i+1} tính từ tâm")
        return one(s)
    m=matches(n,r"ve hinh vien phan cua duong tron \(([a-z]);\s*(r|"+N+r" cm)\) voi cung ("+N+r")°")
    if m:
        o,rr,dd=m.groups();R=4 if rr=="r" else positive(rr[:-3]);a,b=[v for v in "abc" if v!=o][:2];d=positive(dd)
        if d>180:return None
        s=sector("circular_segment",o,a,b,R,d,region="segment",known=rr!="r")
        if rr!="r":measure(s,R,o,polar(R,220))
        return one(s)

def lines_tangents(n):
    m=matches(n,r"cho tam giac ([a-z])([a-z])([a-z]) nhon can tai \1, goc \2\1\3 = ("+N+r")°\. ([a-z]), ?([a-z]) la chan duong cao tu \2, ?\3\. ve duong tron duong kinh \2\3")
    if m:
        a,b,c,dd,h,k=m.groups();distinct(a,b,c,h,k);d=positive(dd)
        if d>=90:return None
        o=available(a,b,c,h,k);A=(0,4/math.tan(math.radians(d/2)));B=(-4.,0);C=(4.,0);H=foot(B,A,C);K=foot(C,A,B)
        s=base("altitudes_isosceles",{o:Z,a:A,b:B,c:C,h:H,k:K},[(o,4)],center=o)
        seg(s,a+b,b+c,c+a,b+h,c+k);right(s,b,h,c);right(s,c,k,b);s["equal_segments"]=[[(a.upper(),b.upper()),(a.upper(),c.upper())]]
        label(s,f"{d:g}°",(0,A[1]*.75));return one(s)
    m=matches(n,r"cho duong thang ([a-z]), ([a-z]) la chan duong vuong goc tu ([a-z]) xuong \1\. ([a-z]) thuoc tia \3\2\. ve ba truong hop \3\2 nho hon, bang, lon hon \3\4")
    if m:
        line_name,h,o,a=m.groups();distinct(h,o,a)
        ss=[]
        for R in [5.,3.,2.]:
            pts={o:(0.,3),h:Z}
            if R==3: # exact coincident labels; avoid duplicate point objects
                pts[a]=Z;del pts[h]
            else:pts[a]=(0.,3-R)
            s=base("line_circle_cases",pts,[(o,R)],R,o)
            if R==3:s["sgk_label_aliases"]={a.upper():a.upper()+" = "+h.upper()}
            line(s,(-6.,0),(6.,0),line_name);seg(s,o+a);ss.append(s)
        return many(ss)
    m=matches(n,r"cho duong thang ([a-z]) cach ([a-z]) ("+N+r") cm\. ve lan luot cac duong tron (.+)")
    if m:
        line_name,o,dd,raw=m.groups();d=positive(dd)
        parts=re.split(r",\s+(?=\()| va (?=\()",raw);ss=[]
        if not 2<=len(parts)<=6:return None
        for p in parts:
            q=matches(p,r"\("+o+r";\s*("+N+r") cm\)")
            if not q:return None
            R=positive(q[1]);s=base("line_circle_distance",{o:Z},[(o,R)],R,o,False);span=1.2*max(R,d)
            line(s,(-span,-d),(span,-d),line_name);measure(s,d,Z,(0.,-d));ss.append(s)
        return many(ss)
    m=matches(n,r"cho day ([a-z])([a-z]) cua duong tron \(([a-z])\) khong qua tam\. duong thang qua \3 vuong goc \1\2 cat tiep tuyen tai \1 o ([a-z])")
    if m:
        a,b,o,c=m.groups();distinct(a,b,o,c);A=(-3.2,2.4);B=(3.2,2.4);C=(0.,16/2.4)
        s=base("chord_tangent_axis",{o:Z,a:A,b:B,c:C},[(o,4)],center=o)
        seg(s,a+b,o+a);line(s,Z,C);line(s,A,C);right(s,o,a,c);return one(s)
    m=matches(n,r"cho hinh vuong canh ("+N+r") cm, tam ([a-z])\. ve duong tron \(\2;\s*("+N+r") cm\)")
    if m:
        length,o,rr=m.groups();L=positive(length);R=positive(rr);v=L/2
        s=base("square_circle",{o:Z},[(o,R)],max(R,v),o,False)
        corners=[(-v,-v),(v,-v),(v,v),(-v,v)]
        for a,b in zip(corners,corners[1:]+corners[:1]):ds(s,a,b)
        measure(s,L,corners[0],corners[1]);measure(s,R,Z,polar(R,45));return one(s)
    m=matches(n,r"cho duong thang ([a-z]) va diem ([a-z]) ngoai \1\. ve duong tron tam \2 tiep xuc \1")
    if m:
        d,mn=m.groups();s=base("point_line_tangent",{mn:(0,3.)},[(mn,3)],3,mn);line(s,(-4.,0),(4.,0),d);ds(s,(0,3.),Z);return one(s)
    m=matches(n,r"cho duong tron \(([a-z])\)\. ([a-z]) o ngoai \(\1\)\. ve duong tron duong kinh \2\1 cat \(\1\) tai ([a-z]), ?([a-z])\. noi \2\3, ?\2\4")
    if m:
        o,mn,a,b=m.groups();distinct(o,mn,a,b);R=4.;d=7.;h=available(o,mn,a,b)
        x=R*R/d;y=math.sqrt(R*R-x*x)
        s=base("tangent_construction",{o:Z,mn:(d,0.),a:(x,y),b:(x,-y),h:(d/2,0.)},[(o,R),(h,d/2)],R,o)
        seg(s,o+mn,mn+a,mn+b);return one(s)
    m=matches(n,r"cho hai tiep tuyen ([a-z])([a-z]) va \1([a-z]) cua duong tron \(([a-z]);\s*("+N+r") cm\), \2 va \3 la tiep diem\. (?:\1\4|\4\1) = ("+N+r") cm")
    if m:
        mn,a,b,o,rr,dd=m.groups();distinct(mn,a,b,o);R=positive(rr);d=positive(dd)
        if d<=R:return None
        x=R*R/d;y=math.sqrt(R*R-x*x)
        s=base("two_tangents",{o:Z,mn:(d,0.),a:(x,y),b:(x,-y)},[(o,R)],R,o,False);seg(s,mn+a,mn+b,o+a,o+b,o+mn);right(s,o,a,mn);right(s,o,b,mn);measure(s,R,o,a);measure(s,d,o,mn);return one(s)
    m=matches(n,r"cho goc ([a-z])([a-z])([a-z]), ([a-z]) thuoc tia \2\1\. dung duong tron tam ([a-z]) tiep xuc hai canh goc, tiep diem tren \2\1 la \4")
    if m:
        x,mn,y,a,o=m.groups();distinct(x,mn,y,a,o);A=polar(4,35);O=(4/math.cos(math.radians(35)),0.)
        R=math.dist(A,O);s=base("angle_tangent_circle",{mn:Z,a:A,o:O},[(o,R)],R,o)
        for name,t in [(x,35),(y,-35)]:end=polar(8,t);ds(s,Z,end);label(s,name,end)
        seg(s,o+a);right(s,mn,a,o);return one(s)

def circle_pairs(n):
    name=r"([a-z]'?)"
    def pair(o,p,R,r,d,known=True,d_known=True,r_known=True):
        distinct(o,p)
        a=o[0];b=p[0] if p[0]!=a else available(a)
        s=base("circle_pair",{a:Z,b:(d,0.)},[(a,R),(b,r)],max(R,r),a,not known)
        aliases={}
        if o.endswith("'"):aliases[a.upper()]=o[0].upper()+"′"
        if p.endswith("'"):aliases[b.upper()]=p[0].upper()+"′"
        if aliases:s["sgk_label_aliases"]=aliases
        if r_known:measure(s,r,b,polar(r,320,(d,0.)))
        measure(s,R,a,polar(R,140))
        if d_known:measure(s,d,a,b)
        else:seg(s,a+b)
        return s
    m=matches(n,r"cho "+name+name+r" = ("+N+r") cm\. (?:so sanh vi tri cua|ve(?: hai duong tron)?) \(\1;\s*("+N+r") cm\)(?: voi |, )\(\2;\s*("+N+r") cm\)(?: va \(\2;\s*("+N+r") cm\))?")
    if m:
        o,p,dd,rr,ss,tt=m.groups();d=positive(dd);R=positive(rr);rs=[positive(ss)]+([positive(tt)] if tt else [])
        return many([pair(o,p,R,r,d) for r in rs]) if len(rs)>1 else one(pair(o,p,R,rs[0],d))
    m=matches(n,r"ve hai duong tron \("+name+r";\s*("+N+r") cm\), \("+name+r";\s*("+N+r") cm\) voi \1\3 > ("+N+r") cm")
    if m:
        o,rr,p,ss,dd=m.groups();R,r,d=map(positive,(rr,ss,dd))
        if d<R+r:return None
        return one(pair(o,p,R,r,d+max(R,r)*.35,False,False))
    m=matches(n,r"cho "+name+name+r" = ("+N+r") cm\. ve hai duong tron \(\1;\s*("+N+r") cm\), \(\2; r\) voi 0 < r < ("+N+r") cm")
    if m:
        o,p,dd,rr,limit=m.groups();d,R,L=map(positive,(dd,rr,limit))
        if d+L>R:return None
        return one(pair(o,p,R,L/2,d,False,True,False))
    m=matches(n,r"hai duong tron \(([a-z])\), \(([a-z]'?)\) cat nhau tai ([a-z]) va ([a-z])\. ([a-z]) doi xung \3 qua \1, ([a-z]) doi xung \3 qua \2\. noi \5, \4, \6")
    if m:
        o,p,a,b,mn,nn=m.groups();distinct(o,p,a,b,mn,nn)
        pc=p[0] if p[0]!=o else available(o,a,b,mn,nn);distinct(o,pc,a,b,mn,nn)
        O=(-2.,0);Q=(3.,0);A=(0.,3.);B=(0.,-3.);M=reflect(A,O);T=reflect(A,Q)
        s=base("intersecting_reflections",{o:O,pc:Q,a:A,b:B,mn:M,nn:T},[(o,math.dist(O,A)),(pc,math.dist(Q,A))],5,o)
        if p.endswith("'"):s["sgk_label_aliases"]={pc.upper():p[0].upper()+"′"}
        seg(s,mn+b,b+nn,mn+a,nn+a);return one(s)
    m=matches(n,r"hai duong tron \(([a-z])\), \(([a-z]'?)\) nam ngoai nhau, khong bang nhau\. ([a-z]) la tiep tuyen chung ngoai tai ([a-z]) va ([a-z]), cat \1\2 tai ([a-z])")
    if m:
        o,p,d,a,b,t=m.groups();distinct(o,p,a,b,t);pc=p[0] if p[0]!=o else available(o,a,b,t);distinct(o,pc,a,b,t)
        R,r,L=4.,2.,8.;O=Z;Q=(L,0.);u=((R-r)/L,math.sqrt(1-((R-r)/L)**2));A=add(O,u,R);B=add(Q,u,r);T=(R/u[0],0.)
        s=base("common_external_tangent",{o:O,pc:Q,a:A,b:B,t:T},[(o,R),(pc,r)],R,o)
        if p.endswith("'"):s["sgk_label_aliases"]={pc.upper():p[0].upper()+"′"}
        seg(s,o+a,pc+b);line(s,A,T,d);line(s,O,T);right(s,o,a,t);right(s,pc,b,t);return one(s)

def symbolic_figures(n):
    # These grammar families describe geometry, not an exercise identifier.
    m=matches(n,r"cho duong tron \(([a-z])\)\. ([a-z]) nam tren, ([a-z]) nam trong va ([a-z]) nam ngoai duong tron \(\1\)")
    if m:
        o,a,b,c=m.groups();distinct(o,a,b,c)
        s=base("point_positions",{o:Z,a:polar(4,43),b:polar(2.4,0),c:polar(5.6,0)},[(o,4)],center=o)
        seg(s,o+a,o+c);return one(s)
    m=matches(n,r"cho duong tron \(([a-z])\) duong kinh ([a-z])([a-z]) va day ([a-z])([a-z])")
    if m:
        o,a,b,c,d=m.groups();distinct(o,a,b,c,d)
        s=base("diameter_and_chord",{o:Z,a:(-4.,0),b:(4.,0),c:polar(4,145),d:polar(4,45)},[(o,4)],center=o);seg(s,a+b,c+d);return one(s)
    m=matches(n,r"cho duong tron \(([a-z])\) va duong thang ([a-z]) (cat nhau|tiep xuc|khong giao nhau)")
    if m:
        o,l,rel=m.groups();R=4.;d={"cat nhau":2.4,"tiep xuc":4.,"khong giao nhau":5.2}[rel]
        s=base("symbolic_line_circle",{o:Z},[(o,R)],R,o)
        line(s,(-5.3,-d),(5.3,-d),l);ds(s,Z,(0.,-d));return one(s)
    m=matches(n,r"cho hai duong tron \(([a-z]'?)\) va \(([a-z]'?)\) (cat nhau|tiep xuc ngoai|tiep xuc trong|nam ngoai nhau|khong giao nhau va mot duong tron nam trong duong tron kia)")
    if m:
        o,p,rel=m.groups();distinct(o,p);a=o[0];b=p[0] if p[0]!=a else available(a)
        R,r=4.,2.;d={"cat nhau":4.,"tiep xuc ngoai":6.,"tiep xuc trong":2.,"nam ngoai nhau":7.5,"khong giao nhau va mot duong tron nam trong duong tron kia":1.}[rel]
        s=base("symbolic_circle_pair",{a:Z,b:(d,0.)},[(a,R),(b,r)],R,a)
        s["sgk_label_aliases"]={k.upper():v[0].upper()+"′" for k,v in [(a,o),(b,p)] if v.endswith("'")}
        seg(s,a+b);return one(s)
    # Four-arc oval construction: centers are calculated from the named
    # rectangle, its two side midpoints and two intersections.
    m=matches(n,r"ve hinh chu nhat ([a-z])([a-z])([a-z])([a-z])\. ([a-z]) va ([a-z]) lan luot la trung diem \1\2 va \3\4\. ([a-z]) la giao diem cua \1\6 va \4\5; ([a-z]) la giao diem cua \2\6 va \3\5\. ve bon cung \1\2 tam \6, \2\3 tam \8, \3\4 tam \5, \4\1 tam \7")
    if m:
        a,b,c,d,i,k,e,f=m.groups();distinct(a,b,c,d,i,k,e,f)
        A=(-4.,-1.5);B=(4.,-1.5);C=(4.,1.5);D=(-4.,1.5)
        I=mid(A,B);K=mid(C,D);E=mid(A,K);F=mid(B,K)
        pts={a:A,b:B,c:C,d:D,i:I,k:K,e:E,f:F}
        s=base("four_joined_arcs",pts,[],5,k)
        seg(s,a+b,b+c,c+d,d+a,a+k,d+i,b+k,c+i)
        def arc(o,p,q):
            R=math.dist(o,p)
            if abs(R-math.dist(o,q))>1e-8:raise ValueError
            x,y=sub(p,o);x2,y2=sub(q,o)
            start=math.degrees(math.atan2(y,x));sweep=(math.degrees(math.atan2(y2,x2))-start)%360
            s.setdefault("sgk_arcs",[]).append((o,R,start,sweep))
        for o,p,q in [(K,A,B),(F,B,C),(I,C,D),(E,D,A)]:arc(o,p,q)
        return one(s)

def source_variants(n):
    """Equivalent complete formulations of the supported relations.
    Never remove arbitrary trailing constraints, figure descriptions or goals.
    """
    m = matches(n, r"trong mat phang toa do ([a-z])xy, cho cac diem (.+?)\. "
                r"ve hinh va cho biet trong cac diem da cho, diem nao nam tren, "
                r"diem nao nam trong, diem nao nam ngoai duong tron \(\1;\s*("+N+r")\)")
    if m:
        return f"trong he toa do {m[1]}xy, ve {m[2]} va duong tron ({m[1]};{m[3]})"
    m = matches(n, r"xet day ([a-z])([a-z]) tuy y khong di qua tam cua duong tron "
                r"\(([a-z]);\s*r\)(?: \(h\.\s*5\.7\))?\. dua vao quan he giua cac canh "
                r"cua tam giac \1\3\2, chung minh \1\2 < 2r")
    if m:
        a,b,o = m.groups()
        return f"cho duong tron ({o}; r). ve day {a}{b} khong di qua {o}. noi {o}{a}, {o}{b}"
    m = matches(n, r"tinh so do cua cac cung co cac dau mut la hai trong cac diem "
                r"([a-z]), ([a-z]), ([a-z]) trong hinh 5\.11, biet rang "
                r"\1\2\3 la tam giac vuong can tai dinh \1")
    if m:
        a,b,c = m.groups()
        return f"cho tam giac {a}{b}{c} vuong can tai {a} noi tiep duong tron (o)"
    m = matches(n, r"ta goi hinh gioi han boi mot cung nho cua mot duong tron va day cang "
                r"cung do la hinh vien phan\. lap cong thuc tinh dien tich hinh vien phan "
                r"ung voi cung ("+N+r")°, biet ban kinh cua duong tron la r")
    if m and val(m[1]) < 180:
        return f"ve hinh vien phan cua duong tron (o; r) voi cung {m[1]}°"
    m = matches(n, r"cho duong thang ([a-z]) va diem ([a-z]) cach \1 mot khoang bang ("+N+r") cm\. "
                r"khong ve hinh, hay du doan xem moi duong tron sau cat, tiep xuc hay khong cat "
                r"duong thang \1\. tai sao\? a\) \(\2; ("+N+r") cm\); b\) \(\2; ("+N+r") cm\); c\) \(\2; ("+N+r") cm\)")
    if m:
        a,o,d,x,y,z = m.groups()
        return f"cho duong thang {a} cach {o} {d} cm. ve lan luot cac duong tron ({o}; {x} cm), ({o}; {y} cm), ({o}; {z} cm)"
    m = matches(n, r"cho diem ([a-z]) o ben ngoai mot duong tron tam ([a-z])\. hay dung thuoc va compa "
                r"thuc hien cac buoc ve hinh nhu sau: (?:[-–] )?ve duong tron duong kinh \1\2 "
                r"cat duong tron \(\2\) tai ([a-z]) va ([a-z]); (?:[-–] )?ve va chung to cac duong thang "
                r"\1\3 va \1\4 la hai tiep tuyen cua \(\2\)")
    if m:
        t,o,a,b = m.groups()
        return f"cho duong tron ({o}). {t} o ngoai ({o}). ve duong tron duong kinh {t}{o} cat ({o}) tai {a}, {b}. noi {t}{a}, {t}{b}"
    m = matches(n, r"cho goc ([a-z])([a-z])([a-z]) va diem ([a-z]) thuoc tia \2\1\. "
                r"hay ve duong tron tam ([a-z]) tiep xuc voi ca hai canh cua goc \1\2\3 "
                r"sao cho \4 la mot trong hai tiep diem")
    if m:
        x,t,y,a,o = m.groups()
        return f"cho goc {x}{t}{y}, {a} thuoc tia {t}{x}. dung duong tron tam {o} tiep xuc hai canh goc, tiep diem tren {t}{x} la {a}"
    m=matches(n,r"cho tam giac ([a-z])([a-z])([a-z]) vuong tai \1\. chung minh(?: rang)? diem \1 thuoc duong tron duong kinh \2\3")
    if m:
        a,b,c=m.groups();return f"cho tam giac {a}{b}{c} vuong tai {a}. ve {b}{c} va duong tron duong kinh {b}{c}"
    m=matches(n,r"cho diem ([a-z]) nam tren duong tron \(([a-z])\) duong kinh ([a-z])([a-z])\. su dung tinh doi xung cua \(\2\), hay neu cach tim: a\) diem ([a-z]) doi xung voi diem \1 qua tam \2; b\) diem ([a-z]) doi xung voi diem \1 qua duong thang \3\4")
    if m:
        x,o,a,b,y,z=m.groups();return f"cho duong tron ({o}) duong kinh {a}{b}. lay {x} thuoc ({o}). {y} doi xung voi {x} qua {o}. {z} doi xung voi {x} qua {a}{b}"
    m=matches(n,r"cho duong tron tam ([a-z]) va hai diem ([a-z]), ?([a-z]) thuoc \(\1\)\. goi ([a-z]) la duong trung truc cua doan \2\3\. chung minh(?: rang)? \4 la mot truc doi xung cua \(\1\)")
    if m:
        o,a,b,d=m.groups();return f"cho duong tron ({o}). hai diem {a}, {b} thuoc ({o}). ve duong trung truc {d} cua doan {a}{b}"
    m=matches(n,r"cho ([a-z]) va ([a-z]) la hai diem tren duong tron \(([a-z]);\s*("+N+r") cm\) sao cho (?:goc )?\1\3\2 = ("+N+r")°\. tinh so do va do dai cac cung co hai mut \1, ?\2")
    if m:
        a,b,o,r,d=m.groups();return f"cho duong tron ({o}; {r} cm). {a} va {b} thuoc ({o}). goc {a}{o}{b} = {d}°. tinh do dai hai cung {a}{b}"
    m=matches(n,r"tinh dien tich (?:cua )?hinh quat tron ban kinh ("+N+r") cm (?:va co )?do dai cung (?:tuong ung voi no )?bang ("+N+r")π cm")
    if m:return f"ve hinh quat tron ban kinh {m[1]} cm, do dai cung {m[2]}π cm"
    m=matches(n,r"cho mot hinh vuong co do dai moi canh bang ("+N+r") cm va hai duong cheo cat nhau tai ([a-z])\. chung minh(?: rang)? duong tron \(\2;\s*("+N+r") cm\) tiep xuc voi ca bon canh cua hinh vuong")
    if m:return f"cho hinh vuong canh {m[1]} cm, tam {m[2]}. ve duong tron ({m[2]}; {m[3]} cm)"
    m=matches(n,r"cho duong thang ([a-z]) va diem ([a-z]) khong thuoc \1\. hay ve duong tron tam \2 tiep xuc voi \1")
    if m:return f"cho duong thang {m[1]} va diem {m[2]} ngoai {m[1]}. ve duong tron tam {m[2]} tiep xuc {m[1]}"
    m=matches(n,r"cho hai diem ([a-z]'?) va ([a-z]'?) sao cho \1\2 = ("+N+r") cm\. (?:hay )?giai thich tai sao hai duong tron \(\1;\s*("+N+r") cm\) va \(\2;\s*("+N+r") cm\) (cat nhau|tiep xuc voi nhau)(?:\. chung tiep xuc trong hay tiep xuc ngoai)?")
    if m:
        o,p,d,R,r,relation = m.groups()
        # Do not draw a tangent pair when the supplied dimensions contradict it.
        distance, large, small = (float(x.replace(",", ".")) for x in (d,R,r))
        low, high = abs(large-small), large+small
        tangent = any(math.isclose(distance, bound, rel_tol=1e-12) for bound in (low, high))
        if relation == "cat nhau" and (tangent or not low < distance < high):
            return n
        if relation != "cat nhau" and not tangent:
            return n
        return f"cho {o}{p} = {d} cm. ve hai duong tron ({o}; {R} cm), ({p}; {r} cm)"
    m=matches(n,r"(?:cho )?tu giac (?:loi )?([a-z])([a-z])([a-z])([a-z]) co (?:goc )?\2\1\3\s*=\s*(?:goc )?\2\4\3\s*=\s*90°\. chung minh(?: rang)? bon diem \1, ?\2, ?\3, ?\4 cung nam tren mot duong tron va \1\4\s*<\s*\2\3")
    if m:
        a,b,c,d=m.groups();return f"cho tu giac {a}{b}{c}{d} co goc {b}{a}{c} va {b}{d}{c} deu bang 90°. ve {b}{c}"
    m=matches(n,r"cho duong tron duong kinh ([a-z])([a-z])\. chung minh(?: rang)? voi (?:moi )?diem ([a-z]) bat ki \(khac \1 va \2\) nam tren duong tron, ta deu co \1\2\s*<\s*\3\1\s*\+\s*\3\2\s*<\s*2\1\2")
    if m:
        b,c,a=m.groups();return f"cho duong tron duong kinh {b}{c} va {a} thuoc duong tron. ve tam giac {a}{b}{c}"
    m=matches(n,r"cho ba diem ([a-z]), ?([a-z]) va ([a-z]) thuoc duong tron \(([a-z])\)(?: nhu hinh 5\.10)?\. a\) tim cac goc o tam co hai canh di qua hai trong ba diem \1, ?\2, ?\3\. b\) tim cac cung co hai mut la hai trong ba diem \1, ?\2, ?\3")
    if m:
        a,b,c,o=m.groups();return f"cho duong tron ({o}). tren duong tron lay ba diem {a}, {b}, {c}. noi {o}{a}, {o}{b}, {o}{c}, {a}{b}, {b}{c}, {c}{a}"
    m=matches(n,r"cho diem ([a-z]) nam tren duong tron \(([a-z])\)\. duong trung truc cua doan \2\1 cat \(\2\) tai ([a-z]) va ([a-z])\. tinh so do cua cac cung \3\1\4 va \3\4\1")
    if m:
        c,o,a,b=m.groups();return f"cho duong tron ({o}) va diem {c} thuoc ({o}). duong trung truc cua {o}{c} cat ({o}) tai {a} va {b}"
    m=matches(n,r"cho ([a-z])([a-z]) la mot day khong di qua tam cua duong tron \(([a-z])\)\. duong thang qua \3 va vuong goc voi \1\2 cat tiep tuyen tai \1 cua \(\3\) o diem ([a-z])\. chung minh(?: rang)? \4\2 la mot tiep tuyen cua \(\3\)")
    if m:
        a,b,o,c=m.groups();return f"cho day {a}{b} cua duong tron ({o}) khong qua tam. duong thang qua {o} vuong goc {a}{b} cat tiep tuyen tai {a} o {c}"
    m=matches(n,r"cho hai tiep tuyen ([a-z])([a-z]) va \1([a-z]) cua duong tron \(([a-z]);\s*r\) \(\2 va \3 la hai tiep diem\)\. a\) chung minh(?: rang)? \4\1\s*(?:⊥|⟂|vuong goc voi)\s*\2\3\. b\) tinh \1\2 va \1\3, biet r = ("+N+r") cm va \1\4 = ("+N+r") cm")
    if m:
        mn,a,b,o,r,d=m.groups();return f"cho hai tiep tuyen {mn}{a} va {mn}{b} cua duong tron ({o}; {r} cm), {a} va {b} la tiep diem. {mn}{o} = {d} cm"
    m=matches(n,r"cho duong tron \(([a-z]);\s*("+N+r") cm\) va diem ([a-z]) cach \1 mot khoang ("+N+r") cm\. xac dinh vi tri tuong doi cua duong tron da cho va duong tron \(\3; r\) trong moi truong hop sau: a\) r = ("+N+r") cm; b\) r = ("+N+r") cm")
    if m:
        o,R,p,d,r,t=m.groups();return f"cho {o}{p} = {d} cm. so sanh vi tri cua ({o}; {R} cm) voi ({p}; {r} cm) va ({p}; {t} cm)"
    m=matches(n,r"xac dinh vi tri tuong doi cua hai duong tron \(([a-z]'?);\s*("+N+r") cm\) va \(([a-z]'?);\s*("+N+r") cm\), biet rang \1\3 > ("+N+r") cm")
    if m:
        o,R,p,r,d=m.groups();return f"ve hai duong tron ({o}; {R} cm), ({p}; {r} cm) voi {o}{p} > {d} cm"
    m=matches(n,r"cho hai diem ([a-z]'?) va ([a-z]'?) sao cho \1\2 = ("+N+r") cm\. xac dinh vi tri tuong doi cua hai duong tron \(\1;\s*("+N+r") cm\) va \(\2; r\), biet rang (?:0 < )?r < ("+N+r") cm")
    if m:
        o,p,d,R,r=m.groups();return f"cho {o}{p} = {d} cm. ve hai duong tron ({o}; {R} cm), ({p}; r) voi 0 < r < {r} cm"
    return n

def altitude_circle(n):
    """Two named altitudes in an acute isosceles triangle, with a diameter
    through the base vertices. Bind the angle in the last part to the apex.
    """
    n = re.sub(r"^(?:vi du|bai tap|bai)\s*\d+\s*[.:)]?\s+", "", n)
    n = n.replace(r"\(", "").replace(r"\)", "").replace("$", "")
    n = re.sub(r"\\(?:widehat|angle|hat)\s*\{?([a-z]{3})\}?", r"goc \1", n)
    n = re.sub(r"\s*\^\s*\{?\\circ\}?", "°", n)
    n = re.sub(r"(?<!\d)[.,;:]|[.,;:](?!\d)", " ", n)
    n = re.sub(r"\(([abc])\)", r"\1)", n) if "(a)" in n and "(b)" in n and "(c)" in n else n
    n = " ".join(n.split())
    m = re.fullmatch(
        r"(?:cho )?tam giac (?:nhon )?(?P<a>[a-z])(?P<b>[a-z])(?P<c>[a-z]) "
        r"(?:nhon )?can tai (?P=a) (?:tu (?P=b) va (?P=c) )?"
        r"(?:ke |ve |ha )?(?:lan luot )?(?:hai |cac )?duong cao "
        r"(?P=b)(?P<h>[a-z]) (?:va )?(?P=c)(?P<k>[a-z]) "
        r"(?:cua tam giac (?P=a)(?P=b)(?P=c) )?"
        r"a\)? (?:hay )?chung minh (?:rang )?duong tron (?:tam )?\(?(?P<o>[a-z])\)? "
        r"(?:co )?duong kinh (?P=b)(?P=c) di qua (?:hai diem |cac diem )?"
        r"(?:(?P=k) (?:va )?(?P=h)|(?P=h) (?:va )?(?P=k)) "
        r"b\)? (?:hay )?chung minh (?:rang )?(?:hai )?cung nho "
        r"(?P=b)(?P=h) va (?:cung nho )?(?P=c)(?P=k) bang nhau "
        r"c\)? (?:hay )?tinh so do (?:cua )?cung nho (?:(?P=k)(?P=h)|(?P=h)(?P=k)) "
        r"(?:neu|biet|khi) (?:goc )?(?P=b)(?P=a)(?P=c)\s*(?:=|bang)\s*"
        r"(?P<angle>"+N+r")\s*(?:°|do)", n)
    if not m:
        return None
    a,b,c,h,k,o = m.group("a","b","c","h","k","o")
    distinct(a,b,c,h,k,o)
    d = positive(m["angle"])
    if d >= 90:
        return None
    A = (0.,4/math.tan(math.radians(d/2)))
    if not math.isfinite(A[1]) or A[1] > 10000:
        return None
    B,C = (-4.,0.),(4.,0.)
    H,K = foot(B,A,C),foot(C,A,B)
    s = base("altitudes_base_diameter", {o:Z,a:A,b:B,c:C,h:H,k:K}, [(o,4)], center=o)
    seg(s,a+b,b+c,c+a,b+h,c+k,o+h,o+k)
    right(s,b,h,c)
    right(s,c,k,b)
    label(s,f"{d:g}°",(0.,A[1]*.76))
    return one(s)


def relation_options(problem):
    if not isinstance(problem,str) or not 1<=len(problem)<=6000:return {}
    n=source_variants(canonical(problem))
    try:
        for fn in (basic,areas,lines_tangents,circle_pairs,symbolic_figures,altitude_circle):
            out=fn(n)
            if out:return out
    except (ValueError,ArithmeticError,StopIteration):return {}
    return {}
