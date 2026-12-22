"""objectPath normalization, path relations (DG 5.1) and the structural scope relation used for Widening.

Relations (DG 5.1): equivalent | related | other.
Scope relation (new, see CATEGORY_RULES.md): is the lower path broader or narrower than the upper path?
It is decided syntactically and only for location paths (child and descendant-or-self axes, no unions,
no axes other than child). Otherwise the scope relation is "incomparable".
"""
import re
from functools import lru_cache

# ---------------------------------------------------------------- DG 5.1 normalization (as in Design tools/dg_literal_r8.py)
@lru_cache(maxsize=8192)
def _norm_cached(p):
    p = re.sub(r"\s+", " ", p.strip())
    p = p.replace("attribute::", "@").replace("child::", "")
    p = re.sub(r"^/descendant-or-self::node\(\)/", "//", p)
    p = re.sub(r"^/descendant-or-self::", "//", p)
    p = p.replace("/descendant-or-self::node()/", "//")
    p = re.sub(r"\s*([\[\]=()])\s*", r"\1", p)
    return p


def norm(p, normalize=True):
    p = p or ""
    if not normalize:
        return p.strip()
    return _norm_cached(p)


def _steps(p, normalize=True):
    """Split into (lead, [(bare_step, [predicates])])."""
    p = norm(p, normalize)
    lead = "//" if p.startswith("//") else ("/" if p.startswith("/") else "")
    body = p[len(lead):]
    out, cur, depth = [], "", 0
    for ch in body:
        if ch == "[":
            depth += 1
        if ch == "]":
            depth -= 1
        if ch == "/" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    res = []
    for s in out:
        preds = re.findall(r"\[.*\]", s)
        bare = re.sub(r"\[.*\]", "", s)
        res.append((bare, preds))
    return lead, res


def equivalent(a, b, normalize=True):
    return norm(a, normalize) == norm(b, normalize)


def related(a, b, normalize=True):
    if equivalent(a, b, normalize):
        return False
    (la, sa), (lb, sb) = _steps(a, normalize), _steps(b, normalize)
    if not sa or not sb:
        return False
    fa, fb = sa[-1][0], sb[-1][0]
    if fa != fb:
        return False
    pa = sa[-2][0] if len(sa) > 1 else ("*" if la == "//" else "")
    pb = sb[-2][0] if len(sb) > 1 else ("*" if lb == "//" else "")
    if fa.startswith("@"):
        return pa == pb or pa in ("", "*") or pb in ("", "*")
    ta = [x[0] for x in sa]
    tb = [x[0] for x in sb]
    return ta[-len(tb):] == tb or tb[-len(ta):] == ta


def relation(a, b, normalize=True):
    if equivalent(a, b, normalize):
        return "equivalent"
    return "related" if related(a, b, normalize) else "other"


# ---------------------------------------------------------------- structural scope relation
_NAME = r"(?:\*|[A-Za-z_][\w.-]*(?::[A-Za-z_][\w.-]*)?)"
_STEP = re.compile(r"^(//?)(" + _NAME + r"|@[A-Za-z_][\w.-]*(?::[A-Za-z_][\w.-]*)?|\*)((?:\[[^\]]*\])*)$")
_PRED = re.compile(r"\[([^\[\]]*)\]")
_UNSUPPORTED = re.compile(r"\||\b(?:ancestor|ancestor-or-self|following|following-sibling|preceding|preceding-sibling|parent|self|descendant|namespace)::")


def _outside_predicates(p):
    out, depth = [], 0
    for ch in p:
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        elif depth == 0:
            out.append(ch)
    return "".join(out)


class _Step:
    __slots__ = ("desc", "name", "preds")

    def __init__(self, desc, name, preds):
        self.desc, self.name, self.preds = desc, name, preds   # desc: True for // axis


def parse_location_path(p, normalize=True):
    """Return a list of _Step or None when the path is not a plain location path."""
    p = norm(p, normalize)
    if not p or _UNSUPPORTED.search(_outside_predicates(p)):
        return None
    # check balanced brackets
    if p.count("[") != p.count("]"):
        return None
    lead = "//" if p.startswith("//") else ("/" if p.startswith("/") else "")
    if not lead:
        return None          # relative paths: not compared structurally
    body = p[len(lead):]
    # split on '/' outside brackets
    parts, cur, depth, seps = [], "", 0, []
    i = 0
    cur_sep = lead
    while i < len(body):
        ch = body[i]
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        if ch == "/" and depth == 0:
            parts.append((cur_sep, cur))
            cur = ""
            if i + 1 < len(body) and body[i + 1] == "/":
                cur_sep = "//"
                i += 2
                continue
            cur_sep = "/"
            i += 1
            continue
        cur += ch
        i += 1
    parts.append((cur_sep, cur))
    steps = []
    for k, (sep, txt) in enumerate(parts):
        m = re.match(r"^(" + _NAME + r"|@[A-Za-z_][\w.-]*(?::[A-Za-z_][\w.-]*)?|\*)((?:\[[^\[\]]*\])*)$", txt)
        if not m:
            return None
        name = m.group(1)
        preds = _PRED.findall(m.group(2) or "")
        if name.startswith("@") and k != len(parts) - 1:
            return None
        steps.append(_Step(sep == "//", name, preds))
    return steps


def _name_generalizes(broad, narrow):
    return broad == narrow or broad == "*"


def _step_generalizes(b, n):
    """Step b imposes no more constraint than step n: same or wildcard name, predicates of b included in n,
    and b on the descendant axis whenever n is."""
    if not _name_generalizes(b.name, n.name):
        return False
    if not set(b.preds) <= set(n.preds):
        return False
    if n.desc and not b.desc:
        return False
    return True


def _is_broader(broad, narrow):
    """Syntactic test: does 'broad' select every node 'narrow' selects, by relaxing steps only?
    broad, narrow: lists of _Step. Matching runs from the target step backwards; a '//' axis on the broad
    side may skip steps of the narrow side."""
    if broad[-1].name != narrow[-1].name:
        return False
    i, j = len(broad) - 1, len(narrow) - 1
    while i >= 0 and j >= 0:
        b, n = broad[i], narrow[j]
        if _step_generalizes(b, n):
            i -= 1
            j -= 1
            continue
        # broad step does not match this narrow step: a descendant axis before broad[i+1] lets it skip
        if i + 1 < len(broad) and broad[i + 1].desc:
            j -= 1
            continue
        return False
    if i >= 0:
        return False                      # broad has extra leading steps: narrower, not broader
    if j >= 0:
        # narrow has extra leading steps; broad may skip them only if its first step uses //
        return broad[0].desc
    return True


def scope_relation(upper_path, lower_path, normalize=True):
    """'lower_broader' | 'lower_narrower' | 'equal' | 'incomparable'."""
    if equivalent(upper_path, lower_path, normalize):
        return "equal"
    u = parse_location_path(upper_path, normalize)
    l = parse_location_path(lower_path, normalize)
    if u is None or l is None:
        return "incomparable"
    lb = _is_broader(l, u)
    ln = _is_broader(u, l)
    if lb and not ln:
        return "lower_broader"
    if ln and not lb:
        return "lower_narrower"
    return "incomparable"
