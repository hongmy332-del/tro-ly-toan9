"""One conservative grammar shared by the B13 tutor and given-only drawing."""
import re
import unicodedata

_HELP_TAIL = re.compile(
    r"(?:[.;]\s*(?:ve hinh minh hoa|hay ve hinh minh hoa|ve hinh|"
    r"em chua biet bat dau tu dau|em chua biet bat dau|hay goi mo de em tu giai)[.!?]*)$"
)
_GIVENS = re.compile(
    r"cho hai diem (?P<a>[a-z])\s*(?:,| va)\s*(?P<b>[a-z]) cung cach "
    r"(?:diem |tam )?(?P<o>[a-z]) (?:mot khoang |khoang cach )?"
    r"(?P<radius>\d+(?:[.,]\d+)?)\s*cm\s*[.;]\s*"
    r"(?:lay|goi) (?P<z>[a-z]) (?:la diem )?doi xung (?:voi )?(?:diem )?"
    r"(?P=a) qua (?:diem )?(?P=o)\s*[.;]\s*(?P<goal>.+)"
)
_GOAL_POINTS = (
    r"(?:ba diem |3 diem )?(?P<x>[a-z])\s*,\s*(?P<y>[a-z])"
    r"\s*(?:,| va)\s*(?P<w>[a-z])\s+"
)
_CIRCLE = r"(?:thuoc|nam tren) (?:mot |1 )?duong tron tam (?P<center>[a-z])"
_RADIUS_GOAL = (
    r"\s*(?:[,;.]\s*|\s+va\s+)(?:neu|tinh|xac dinh) ban kinh"
    r"(?: cua duong tron(?: do)?)?"
)
_QUESTIONS = (
    re.compile(r"(?:hay )?giai thich " + _GOAL_POINTS
               + r"co cung " + _CIRCLE + r" khong" + _RADIUS_GOAL),
    re.compile(r"(?:hay )?chung minh " + _GOAL_POINTS
               + r"(?:cung |deu )" + _CIRCLE + _RADIUS_GOAL),
)


def parse_b13_symmetry(problem):
    """Accept only all givens and both goals, with matching labels.

    Return (first point, second point, center, reflected point, radius_cm)
    in lowercase, or None. Never strip extra mathematics or accept a
    partial match; the tutor and geometry renderer use the same scope.
    """
    if not isinstance(problem, str) or not 1 <= len(problem) <= 6000:
        return None
    p = unicodedata.normalize("NFD", problem.lower().replace("đ", "d"))
    p = " ".join("".join(c for c in p if unicodedata.category(c) != "Mn").split())
    while match := _HELP_TAIL.search(p):
        p = p[:match.start()].strip()
    m = _GIVENS.fullmatch(p.rstrip(" .!?"))
    if not m:
        return None
    a,b,o,z = (m[k] for k in ("a","b","o","z"))
    radius = float(m["radius"].replace(",", "."))
    if len({a,b,o,z}) != 4 or not 0 < radius <= 10000:
        return None
    for pattern in _QUESTIONS:
        goal = pattern.fullmatch(m["goal"])
        if goal and goal["center"] == o and {goal[k] for k in ("x","y","w")} == {a,b,z}:
            return a,b,o,z,radius
    return None
