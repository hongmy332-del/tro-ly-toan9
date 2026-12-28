"""Conservative additive wording and compositional symmetry fallback.

Only entered after all established geometry routes have declined the input.
No AI output, exercise number lookup, guessed metric, or proof assumption.
"""
import itertools
import math
import re

from geometry_diagram_v57 import _diagram_text
from geometry_extended_v61 import spec_base, label, number
from geometry_plan_v61 import GeometryPlanError, split_geometry_clauses
from geometry_constraints_v63 import verified_constraint_geometry

_NUM = r"\d+(?:[.,]\d+)?"
_NAMES = r"[a-z](?:\s*(?:,\s*(?:va\s+)?|\s+va\s+)[a-z])*"
_PREFIX = re.compile(r"^\s*(?:Bài\s+)?5\.\d+\s*[.:]?\s+", re.I)


def _names(value):
    return re.findall(r"[a-z]", re.sub(r"\bva\b", "", value))


def _canonical_clause(clause):
    """Rewrite only complete, equivalent clauses consumed by the old solver."""
    n = _diagram_text(clause).strip(" .;")
    m = re.fullmatch(r"(?:cho|ve) duong tron tam ([a-z])(?:,? ban kinh (?:r\s*=\s*)?("+_NUM+r")\s*cm)?", n)
    if m:
        return "Cho đường tròn ("+m[1].upper()+("; "+m[2]+" cm" if m[2] else "")+")"
    m = re.fullmatch(r"(?:lay |cho )?(?:(?:hai|ba|bon|cac) diem |diem )?("+_NAMES+r")\s+(?:nam tren|thuoc)\s+(?:duong tron\s*)?\(([a-z])\)", n)
    if m:
        return "Trên đường tròn ("+m[2].upper()+") lấy các điểm "+", ".join(x.upper() for x in _names(m[1]))
    m = re.fullmatch(r"(?:goi )?([a-z]) la trung diem (?:cua )?(?:day |doan thang )?([a-z])\s*([a-z])", n)
    if m:
        return "Gọi "+m[1].upper()+" là trung điểm của "+(m[2]+m[3]).upper()
    m = re.fullmatch(r"(?:lay |cho )?(?:diem )?([a-z]) (?:o|nam) ngoai (?:duong tron\s*)?\(([a-z])\)", n)
    if m:
        return "Lấy điểm "+m[1].upper()+" nằm ngoài đường tròn ("+m[2].upper()+")"
    m = re.fullmatch(r"(?:goi )?([a-z]) la (?:chan duong vuong goc ha tu|hinh chieu vuong goc cua) ([a-z]) (?:xuong|len|tren) (?:duong thang )?([a-z])\s*([a-z])", n)
    if m:
        return "Gọi "+m[1].upper()+" là hình chiếu vuông góc của "+m[2].upper()+" trên đường thẳng "+(m[3]+m[4]).upper()
    m = re.fullmatch(r"([a-z])\s*([a-z]) la duong kinh (?:cua )?(?:duong tron\s*)?\(([a-z])\)", n)
    if m:
        return "Vẽ đường kính "+(m[1]+m[2]).upper()+" của đường tròn ("+m[3].upper()+")"
    return clause.rstrip(" .;")


def _wording(problem):
    givens, goals = split_geometry_clauses(problem)
    if not givens:
        return None
    # These are whole independent clauses. Commas inside numbers and
    # point lists are never treated as clause delimiters.
    pieces = [p for g in givens for p in re.split(r";(?![^()]*\))\s*|,\s*(?=(?:gọi|lấy|kẻ|vẽ|nối)\s)", g, flags=re.I)]
    normalized = [_canonical_clause(p) for p in pieces]
    if normalized == [g.rstrip(" .;") for g in givens]:
        return None
    try:
        spec = verified_constraint_geometry(". ".join(normalized+goals))
    except GeometryPlanError:
        return None
    if spec:
        # Evidence uses the original source clause, not a synthetic paraphrase.
        for row in spec["evidence"]:
            for original, canonical in zip(pieces, normalized):
                if _diagram_text(row["evidence"]).strip(" .;")==_diagram_text(canonical).strip(" .;"):
                    row.update(relation=original, evidence=original)
                    break
        spec["analysis_source"] = "Quy tắc hình học · chuẩn hóa giả thiết tổng quát"
        spec["general_fallback"] = "wording"
    return spec


def _symmetry(problem):
    # A bounded relation graph; derive points in dependency order, not by
    # literal exercise text. Single-circle symmetry with a named axis
    # through its center, central reflection, midpoint and explicit segments.
    # Distinguish a lowercase named axis d from an uppercase point D.
    # Rename only explicit axis references to unused internal symbols.
    axis_labels = {}
    axis_names = re.findall(r"(?i:đường thẳng|duong thang)\s+([a-z])\s+(?i:(?:đi |di )?qua)",problem)
    for axis in dict.fromkeys(axis_names):
        if not re.search(r"(?<!\w)"+axis.upper()+r"(?!\w)",problem):
            continue
        used=set(re.findall(r"(?<!\w)[a-z](?!\w)",_diagram_text(problem)))
        replacement=next((x for x in "zyxwvutsrqponmlkjihgfedcb" if x not in used and x not in axis_labels),None)
        if replacement is None:return None
        axis_labels[replacement]=axis
        problem=re.sub(r"((?i:đường thẳng|duong thang|qua|thuộc|thuoc|trên|tren)\s+)"+axis+r"(?!\w)",lambda m:m[1]+replacement,problem)
    n = _diagram_text(problem).strip(" .")
    n = re.sub(r"\s+(?=[a-z]\)\s*)", " | ", n)
    n = re.sub(r"\s*\|\s*[a-z]\)\s*", " | ", n)
    parts = re.split(r"\s*\|\s*|(?<=[.!?])\s+|;(?![^()]*\))\s*|,\s*(?=(?:duong thang|diem|goi|lay|noi)\s|[a-z] (?:thuoc|nam tren))|\s+va\s+(?=diem [a-z] (?:thuoc|nam tren))", n)
    center = None
    radius = None
    axes = {}
    members = set()
    off = []
    definitions = {}
    segments = []
    goals = []
    evidence = []
    typed_targets = []
    def define(p, op, args):
        if p in definitions or p == center or p in args:
            raise ValueError("duplicate or cyclic definition")
        definitions[p] = (op, args)
    try:
        for raw in parts:
            c = raw.strip(" .!?")
            if not c:
                continue
            if c == "vi sao" and goals and "co thuoc" in goals[-1]:
                continue
            # Goals are audited separately and never enter the graph.
            if re.match(r"^(?:chung minh(?: rang)?|so sanh|(?:ba|bon|hai|cac) diem|[a-z](?: va [a-z])? co thuoc)\b", c) and ("chung minh" in c or "co thuoc" in c or "so sanh" in c):
                goals.append(c); continue
            m = re.fullmatch(r"(?:cho|ve) duong tron\s*(?:\(\s*([a-z])\s*(?:;\s*("+_NUM+r")\s*cm)?\)|tam ([a-z])(?:,? ban kinh (?:r\s*=\s*)?("+_NUM+r")\s*cm)?)", c)
            if m:
                if center is not None: return None
                center = m[1] or m[3]; radius = m[2] or m[4]
            elif (m := re.fullmatch(r"(?:(?:ve|ke|cho) )?duong thang ([a-z]) (?:di )?qua ([a-z])", c)):
                if m[1] in axes: return None
                axes[m[1]]=m[2]
            elif (m := re.fullmatch(r"(?:(?:lay|cho) )?(?:diem )?("+_NAMES+r") (?:thuoc|nam tren) (?:duong tron\s*)?\(([a-z])\)(?: (?:nhung )?khong (?:thuoc|nam tren) (?:duong thang )?([a-z]))?", c)):
                if m[2]!=center: return None
                for p in _names(m[1]):
                    members.add(p)
                    if m[3]: off.append((p,m[3]))
            elif (m := re.fullmatch(r"(?:goi )?([a-z]) (?:la (?:diem |anh )?doi xung (?:voi|cua)|doi xung(?: voi)?) ([a-z]) qua (?:(?:tam|diem|duong thang|truc) )?([a-z])", c)):
                define(m[1],"reflect",(m[2],m[3]))
                typed_targets.append((c,m[3]))
            elif (m := re.fullmatch(r"(?:goi )?([a-z])(?: va |,\s*)([a-z]) lan luot (?:la (?:cac )?diem )?doi xung(?: voi| cua)? ([a-z])(?: va |,\s*)([a-z]) qua (?:(?:tam|diem|duong thang|truc) )?([a-z])", c)):
                define(m[1],"reflect",(m[3],m[5])); define(m[2],"reflect",(m[4],m[5]))
                typed_targets.append((c,m[5]))
            elif (m := re.fullmatch(r"(?:goi )?([a-z]) la trung diem (?:cua )?(?:doan thang |day )?([a-z])([a-z])", c)):
                define(m[1],"mid",(m[2],m[3])); segments.append((m[2],m[3]))
            elif (m := re.fullmatch(r"(?:noi|ve doan thang) ([a-z]{2}(?:(?:,\s*| va )[a-z]{2})*)", c)):
                segments.extend(tuple(s) for s in re.findall(r"[a-z]{2}",m[1]) if s!="va")
            else:
                return None
            evidence.append({"relation": c,"evidence":c})
        if not center or not definitions or not any(op=="reflect" for op,_ in definitions.values()):
            return None
        declared = {center}|members|set(definitions)
        if len(declared)>12 or set(axes)&declared or any(o!=center for o in axes.values()):
            return None
        for clause,target in typed_targets:
            if re.search(r"qua (?:duong thang|truc) ",clause) and target not in axes:return None
            if re.search(r"qua (?:tam|diem) ",clause) and target not in declared:return None
        for op,args in definitions.values():
            if args[0] not in declared or args[1] not in (declared|set(axes) if op=="reflect" else declared):
                return None
        if any(p not in declared or a not in axes for p,a in off): return None
        # Only known simple proof goals, no implicit new construction.
        for g in goals:
            m = re.fullmatch(r"(?:chung minh(?: rang)? )?(?:hai |ba |bon |cac )?diem ("+_NAMES+r") co thuoc \(([a-z])\)(?: khong)?(?: vi sao)?",g)
            if m:
                if m[2]!=center or not set(_names(m[1]))<=declared: return None
                continue
            m = re.fullmatch(r"chung minh(?: rang)? (?:tu giac )?([a-z]{4}) la hinh (?:chu nhat|vuong|thoi|binh hanh)",g)
            if m:
                if not set(m[1])<=declared or len(set(m[1]))!=4:return None
                segments.extend(zip(m[1],m[1][1:]+m[1][0]));continue
            m = re.fullmatch(r"chung minh(?: rang)? ([a-z]) va ([a-z]) doi xung voi nhau qua (?:(?:tam|diem|duong thang|truc) )?([a-z])",g)
            if m and {m[1],m[2]}<=declared and m[3] in declared|set(axes):continue
            m = re.fullmatch(r"(?:chung minh(?: rang)?|so sanh) ([a-z]{2}) (?:=|va|vuong goc voi|song song voi) ([a-z]{2})",g)
            if m and set(m[1]+m[2])<=declared:continue
            return None
        if any(a==b or not {a,b}<=declared for a,b in segments):return None
        R = number(radius) if radius else 4.
        free = sorted(members-set(definitions))
        if center in free or len(free)>3 or not free or len(axes)>2:return None
        directions = {a:(math.cos(i*.59),math.sin(i*.59)) for i,a in enumerate(sorted(axes))}
        def reflected(q, axis):
            if axis in directions:
                u = directions[axis]
                t = q[0]*u[0]+q[1]*u[1]
                return (2*t*u[0]-q[0],2*t*u[1]-q[1])
            o = pts[axis]
            return (2*o[0]-q[0],2*o[1]-q[1])
        def dist_line(q,a):
            u=directions[a]; return abs(q[0]*u[1]-q[1]*u[0])
        for angles in itertools.product((31,67,103,149,197,239,283,337), repeat=len(free)):
            pts = {center:(0.,0.)}
            pts.update({p:(R*math.cos(math.radians(t)), R*math.sin(math.radians(t))) for p,t in zip(free,angles)})
            pending = dict(definitions)
            for _ in range(len(pending)):
                for p,(op,(a,b)) in list(pending.items()):
                    if a not in pts or (b not in pts and b not in directions):continue
                    if op=="mid":
                        if b not in pts:continue
                        pts[p]=tuple((x+y)/2 for x,y in zip(pts[a],pts[b]))
                    else:pts[p]=reflected(pts[a],b)
                    del pending[p]
            if pending:continue
            # Independent checks of every parsed relation and nondegeneracy.
            eps=R*1e-7
            if any(math.dist(a,b)<=eps for a,b in itertools.combinations(pts.values(),2)):continue
            if any(abs(math.hypot(*pts[p])-R)>eps for p in members):continue
            if any(dist_line(pts[p],a)<=eps for p,a in off):continue
            valid=True
            for p,(op,(a,b)) in definitions.items():
                x,y=pts[p],pts[a]; mid=tuple((v+w)/2 for v,w in zip(x,y))
                if op=="mid":ok=math.dist(x,tuple((v+w)/2 for v,w in zip(y,pts[b])))<=eps
                elif b in directions:
                    u=directions[b];ok=dist_line(mid,b)<=eps and abs((x[0]-y[0])*u[0]+(x[1]-y[1])*u[1])<=eps
                else:ok=math.dist(mid,pts[b])<=eps
                if not ok:valid=False;break
            if not valid:continue
            spec=spec_base(center.upper(),R,{p.upper():q for p,q in pts.items()})
            spec.update(illustrative=True, illustrative_dimensions=radius is None, general_fallback="symmetry",
                        analysis_source="Quy tắc hình học · quan hệ đối xứng", evidence=evidence)
            for a,u in directions.items():
                ends=[tuple(s*1.25*R*x for x in u) for s in (-1,1)]
                spec["display_lines"].append(tuple(ends))
                label(spec,axis_labels.get(a,a),ends[1],f"Đường thẳng {axis_labels.get(a,a)}")
            for a,b in segments:
                seg=(a.upper(),b.upper())
                if not any(set(s)==set(seg) for s in spec["segments"]):spec["segments"].append(seg)
            if radius:
                end=(0.,R);spec["display_segments"].append(((0.,0.),end))
                label(spec,f"{R:g} cm",(0.,R/2),f"Bán kính ({center.upper()})",((0.,0.),end))
            return spec
    except (ValueError, GeometryPlanError):
        return None
    return None


def general_options(problem):
    if not isinstance(problem,str) or not 1<=len(problem)<=6000:return {}
    problem=_PREFIX.sub("",problem.strip(),count=1)
    spec=_wording(problem) or _symmetry(problem)
    if spec:return {"Hình theo giả thiết":spec}
    from geometry_chapter_v_relations import relation_options
    return relation_options(problem)
