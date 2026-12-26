"""Deterministic drawings for the existing, teacher-authored Chapter V bank.

Exact complete statement matching (including punctuation/symbols/numbers).
Do not use a guessed exercise ID or silently reuse a diagram after an edit.
Only explicitly given measurements are labelled. Unspecified geometry is
representative and marked as such; variable/contradictory exercises have no
single fixed construction and retain the existing observation controls.
"""
import math
import re
import unicodedata
from circle_curriculum import EXERCISES
from geometry_extended_v61 import spec_base, named_segment, dim, label


def _key(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split()).rstrip(" .?!")

# Pin full statements to the currently approved bank, not just the lesson ID.
# Fingerprints are checked against the initial problem text to prevent reuse if
# a teacher subsequently changes a problem (e.g. a numerical value).
import hashlib
def _digest(text):
    return hashlib.sha256(_key(text).encode("utf-8")).hexdigest()

def _same_problem(text, exercise):
    return _digest(text) == _digest(exercise["problem"]) == FINGERPRINTS.get(exercise["id"])

def matched_exercise(problem):
    if not isinstance(problem, str) or len(problem)>6000:
        return None
    return next((e for e in EXERCISES if _same_problem(problem, e)), None)


def _circle(R, center="O", *, illustrative=False, radius=True):
    s=spec_base(center,R)
    s["illustrative_dimensions"]=illustrative
    if radius: dim(s,R,(0.,0.),(0.,R),f"R = {R:g} cm")
    return s

def _point(R,d,center,point):
    s=_circle(R,center)
    s["points"][point]=(d,0.)
    named_segment(s,center,point,d)
    return s

def _arc(R,deg,a="A",o="O",b="B", *, radius=True, sector=False, given_angle=True):
    s=_circle(R,o,illustrative=not radius,radius=radius)
    t=math.radians(deg)
    s["points"].update({a:(R,0.),b:(R*math.cos(t),R*math.sin(t))})
    s["segments"]=[(o,a),(o,b)]
    if given_angle:
        item=(a,o,b,deg)
        s["central_angles"]=[item]
        label(s,f"{deg:g}°",(.36*R*math.cos(t/2),.36*R*math.sin(t/2)),f"Góc {a}{o}{b} = {deg:g}°")
        if sector:s["sector_highlights"]=[item]
    return s

def _chord(R,length,*,radius=True,midpoint=None,perpendicular=False,names=("A","B"),length_given=True):
    s=_circle(R,illustrative=not radius,radius=radius)
    h=math.sqrt(R*R-length*length/4)
    a,b=names
    s["points"].update({a:(-length/2,h),b:(length/2,h)})
    if length_given: named_segment(s,a,b,length)
    else: s["segments"].append((a,b))
    if midpoint:
        s["points"][midpoint]=(0.,h)
        s["segments"] += [("O",midpoint)]
        if perpendicular:s["right_angles"]=[("O",midpoint,b)]
        else:s["equal_segments"]=[[(a,midpoint),(midpoint,b)]]
    return s

def _line(R,d,name,center="O", *, radius=True):
    s=_circle(R,center,radius=radius)
    p,q=(-1.35*R,d),(1.35*R,d)
    s["display_lines"]=[(p,q)]
    label(s,name,q,f"Đường thẳng {name}")
    dim(s,d,(0.,0.),(0.,d),f"Khoảng cách từ {center} đến {name}")
    # The foot need not be named. Only mark right angle in a figure of distance.
    if d>0:
        size=min(.12*R,d/3)
        s["display_segments"] += [((0.,d-size),(size,d-size)),((size,d-size),(size,d))]
    return s

def _tangents(R,d, *, both=False, given_length=None, radius=True, distance=True):
    s=_circle(R,illustrative=not radius,radius=radius)
    x=R*R/d;y=R*math.sqrt(1-(R/d)**2)
    s["points"].update(M=(d,0.),A=(x,y))
    s["segments"] += [("O","A"),("M","A")]
    s["right_angles"]=[("O","A","M")]
    if distance:named_segment(s,"O","M",d)
    if given_length is not None:
        s["segments"].remove(("M","A"))
        named_segment(s,"M","A",given_length)
    if both:
        s["points"]["B"]=(x,-y)
        s["segments"] += [("O","B"),("M","B")]
        s["right_angles"].append(("O","B","M"))
    return s

def _annulus(R,r,diameters=False):
    s=spec_base("O",R,circles=[("O",R),("O",r)])
    s["annulus"]=[R,r]
    if diameters:
        dim(s,2*R,(-R,0.),(R,0.),"Đường kính ngoài")
        dim(s,2*r,(0.,-r),(0.,r),"Đường kính trong")
    else:
        dim(s,R,(0.,0.),(R,0.))
        dim(s,r,(0.,0.),(0.,-r))
    return s

def practice_bank_options(problem):
    e=matched_exercise(problem)
    if not e:return {}
    i=e["id"]
    # No single fixed relative position is supplied for these three questions.
    # A fabricated distance would turn a general claim into a different problem.
    if i in {"16-08","17-07","17-08"}:return {}
    s=None
    if i=="13-01":s=_point(5,3,"O","M")
    elif i=="13-02":s=_point(4,4,"I","A")
    elif i=="13-03":
        s=_circle(6.5);s["display_segments"].append(((-6.5,0.),(6.5,0.)))
    elif i=="13-04":
        s=_point(3,5,"O","A");s["points"]["B"]=(-3.,0.);named_segment(s,"O","B",3)
    elif i=="13-05":
        s=_circle(4,illustrative=True,radius=False);s["points"].update(A=(4.,0.),B=(-4.,0.))
        s["segments"]=[("A","B")];s["equal_segments"]=[[("O","A"),("O","B")]]
    elif i=="13-06":
        s=_circle(4,illustrative=True,radius=False)
        s["display_lines"]=[((-5.,0.),(5.,0.))];label(s,"d",(5.,0.))
    elif i=="13-07":s=_point(5,2,"O","P")
    elif i=="13-08":
        s=_circle(6,radius=False);s["points"].update(A=(-6.,0.),B=(6.,0.),M=(0.,7.))
        named_segment(s,"A","B",12);named_segment(s,"O","M",7)
    elif i=="14-01":s=_arc(4,80,radius=False)
    elif i=="14-02":s=_arc(4,110,radius=False)
    elif i=="14-03":s=_chord(10,12,radius=False,midpoint="H",perpendicular=True)
    elif i=="14-04":s=_chord(10,16,midpoint="H",perpendicular=True)
    elif i=="14-05":s=_chord(5,8)
    elif i=="14-06":s=_circle(7)
    elif i=="14-07":s=_chord(5,8,radius=False,midpoint="K",names=("M","N"),length_given=False)
    elif i=="14-08":s=_arc(4,135,"M","O","N",radius=False)
    elif i=="15-01":s=_arc(8,90)
    elif i=="15-02":s=_arc(6,90,sector=True)
    elif i=="15-03":s=_arc(12,60)
    elif i=="15-04":s=_arc(9,120,sector=True)
    elif i=="15-05":s=_annulus(5,3)
    elif i=="15-06":
        s=_arc(6,60,given_angle=False)
        label(s,"2π cm",(6*math.cos(math.pi/6),6*math.sin(math.pi/6)),"Độ dài cung đã cho")
    elif i=="15-07":s=_arc(35,180)
    elif i=="15-08":s=_annulus(10,6,diameters=True)
    elif i=="16-01":s=_line(5,3,"a")
    elif i=="16-02":s=_line(4,4,"b")
    elif i=="16-03":s=_line(6,8,"m")
    elif i=="16-04":
        s=_circle(4,illustrative=True,radius=False)
        s["points"]["A"]=(0.,4.)
        # Right-angle mark without inventing a named point on the line.
        s["segments"]=[("O","A")];s["display_lines"]=[((-5.,4.),(5.,4.))]
        s["display_segments"]=[((0.,3.6),(.4,3.6)),((.4,3.6),(.4,4.))]
        label(s,"d",(5.,4.))
    elif i=="16-05":s=_tangents(4,math.hypot(4,7),both=True,given_length=7,radius=False,distance=False)
    elif i=="16-06":s=_tangents(5,13)
    elif i=="16-07":s=_line(7,7,"t",radius=False)
    # Existing two-circle cases take precedence in the public dispatcher.
    elif i in {"17-01","17-02","17-03","17-04","17-05","17-06"}:
        vals={"17-01":(5,3,2),"17-02":(6,2,5),"17-03":(4,3,7),"17-04":(2,5,10),"17-05":(8,3,2),"17-06":(4,6,0)}
        R,r,d=vals[i]
        if d==0:
            s=spec_base("O",R,circles=[("O",R),("O",r)])
        else:
            s=spec_base("O",R,{"O":(0.,0.),"I":(d,0.)},[("O",R),("I",r)])
            named_segment(s,"O","I",d)
        dim(s,R,(0.,0.),(0.,R));dim(s,r,(d,0.),(d,-r))
    if s is None:return {}
    s.update(natural_family="chapter_practice",practice_bank_id=i,
             analysis_source="Quy tắc hình học · bài luyện đã kiểm chứng",
             natural_caption="Chỉ ghi số đo đã cho; kích thước không cho chỉ minh họa. Hình không thay lời giải.",
             review_required=False)
    return {"Hình theo giả thiết":s}

FINGERPRINTS = {'13-01': 'c944a670a16d4002963daf8cee80e4d959ba9339a25fab5d7ef64fb8caf57685', '13-02': '18ceb533be3e7a84031f130f3ec2c4cf42d205634a0b8c100417ecfa1a89ae46', '13-03': 'de3edbaf4375504090f87cf360f8a42ff415bcf2bf7172d14625f261420b7925', '13-04': '382d74810cf41d2b50c5c6ecf3e1f7727de47cdee51397e8966dec23be066540', '13-05': 'a922c04d389b0a2c7dd7b5b6a8ed908b5cff34eceb23229cdc8c24c0dd63fc9c', '13-06': '56104b43d007b4781dc9c8b8ffc32601387f24af3f73c2b3fafd2a7b483be182', '13-07': '67cceda505f760faa557a3e8c5c619646b9c6cd7725c0be013cee69ec9f94ac8', '13-08': '87ef615de3e0f1a401f283f1670045ba912321e7a64867d2327dc86b1af8a3e0', '14-01': '7150b5f331fb2915e90c4baefe7b50adafa8273274d7f78a3870813dcf49b8e5', '14-02': '797c78361f2c0411bfd9a1a58230333defb0a57aaf2dfe33fa0e60248c3b8fcb', '14-03': '5d0aaec0b46264acf8fb9a3b4df5de015df34f0a911630d0baf1fa6eb4c76dd9', '14-04': 'c3fdf79e32e2b31566705088eb509c40f6f2fa68f1c253b2ce7d33cc97059c67', '14-05': '1aa62e1f922c92492edabdc92e8d61ffe7e4112e2cb9d45a688f068e56d6c8b9', '14-06': 'f803c29d41d1c1973c3edea4e2941f1e9c443b576e9b9ec474238fb38b754ffd', '14-07': '259229f83215039c2e3fa0c1361e18c1570da2731d27b020593eb657b21fca74', '14-08': 'ed61c8d87b16c15b1abc46f7203c79bc390f46a8e9c5a0af6f2672c268733b7b', '15-01': '5170ded36dcfec6037403fc79f2efa203b389020c33b8c6f9cf6ce019d59c80d', '15-02': 'ce5229d626a61fa0af514ab62a95f8a7fd1876f3bead73aa31cd18990b6c0a34', '15-03': '4cd15a1c79954311a6b93c078b105c5081f196b48f05e9ff13b1496666acb7fe', '15-04': '322f5e4db44870bc7169e1c2d01dbcbb4e8acbc5fedafb861629b628aa4af76d', '15-05': '798a683ab314a19b8f478631bb050843f9e19eb79d477a33f8858900a4bfb766', '15-06': '4a8433c5e6e7d2665c1b56e1ee842a1c6f53209df5be53a73bd51e4653f13768', '15-07': '35aab62f53c2aab68e771b894b5d26e491e767101602e8a5fcbf2e34af459c4d', '15-08': '0b15a37079e59b18c75a9d1a9d5277e4064f34c9f249e834ab3e1155712a13e0', '16-01': '708ed80ef3860974d690f79faccdcd56899e037c599b50daf4a9bb39c2d9ca94', '16-02': '25941d5b1bafe9d5b421670aa6c40184d2e9fce31f470556c23d9083776f49df', '16-03': '3c7074cf464e32e3caf9fbaa7fb2d5ddf9d9bb2d4511f0de251372ab809c5e41', '16-04': '9fa658110108a6919703116a9b0566f3197e9254c45d43bdc5f4ac246582e18f', '16-05': 'a54eaf3cda2bc9e22cffe214cd635c65637b590bce76b5666b026bda48417307', '16-06': 'ad6a13f5a802bb1f16dbb4033231c7fd8305e76f47586df395271635ab77812d', '16-07': 'a58a36eb0c8b64446e6d530b835ab5b805d64fab40822163d8e5020176d387a3', '16-08': 'a02582a62a2321786d79cb700e11c3e80a277be125152cb73f5a12a813e899bf', '17-01': '4b0652b19fd7c815a6297198b3cc961236f2247bbdee3a9a66c01890be0a0117', '17-02': '8f26dcd015d37df8b27f768317420e1b358cbad35471e6cd6394b3b710aef31c', '17-03': '3c2cdbdd4d9c947053e6205dfc5878bcb3cb8c2e8f6b413875a8933d1da24eb1', '17-04': '8acbb94c44ec4eca108d3434671ecfb0d45d9e7ed57e6aa712da4c2b0eb4cdd1', '17-05': 'de38d51a63946f06a68f7c9d24a6f3d47aa347eacc5e2b1265845ce36c3744f9', '17-06': 'fbbeb795043789294a80289b0bb62396854a59fe3a6a478b9f1743a419eecf95', '17-07': '838cc46fdb1eee7be160f29f2da95bfef2f6a211fc05d766b91cc6f8fcd0d160', '17-08': 'd9baa8f4fe8960f077bf5aaabbc4080a59322878bac65fa4a2912a54a7c8d943'}
