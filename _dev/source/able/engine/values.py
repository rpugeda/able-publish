"""Value sets for ABLE (DG 6.1 flag model, 6.2 value forms, 6.4 set tests, 6.7 effective lower set).

A value set is one of:
  ANY                 flag 1 or 2 with no objectValue
  frozenset()         flag 0 (prohibited)
  frozenset(str)      listed single values and expanded ranges
  Pattern(regex)      one objectValue with valueForm="pattern" (or a value written "re:...")
Patterns are compared only where the result is decidable; otherwise the comparison is UNDECIDED (DG 6.4).
"""
import re
import string

ANY_KIND = "any"
UNDECIDED = "undecided"


class AnySet:
    """The set of all values (DG 6.1: flag 1 or 2 with no objectValue)."""
    kind = ANY_KIND

    def __eq__(self, other):
        return isinstance(other, AnySet)

    def __hash__(self):
        return hash("ABLE-ANY")

    def __repr__(self):
        return "{any value}"


ANY = AnySet()


class Pattern:
    kind = "pattern"

    def __init__(self, regex):
        self.regex = regex
        try:
            self.rx = re.compile(regex)
        except re.error:
            self.rx = None

    def matches(self, value):
        return self.rx is not None and self.rx.fullmatch(value) is not None

    def __eq__(self, other):
        return isinstance(other, Pattern) and other.regex == self.regex

    def __hash__(self):
        return hash(("pat", self.regex))

    def __repr__(self):
        return "{values matching " + self.regex + "}"


_RANGE_NUM = re.compile(r"^(.*?)(\d+)~(.*?)(\d+)$")
_RANGE_ALPHA = re.compile(r"^([A-Z])~([A-Z])$")


def expand_value(value, form=None):
    """Return a set of strings for a single/range value, or a Pattern."""
    v = (value or "").strip()
    if form == "pattern" or v.startswith("re:"):
        return Pattern(v[3:] if v.startswith("re:") else v)
    if form == "range" or "~" in v:
        m = _RANGE_NUM.match(v)
        if m and m.group(1) == m.group(3) and len(m.group(2)) == len(m.group(4)):
            pre, a, b = m.group(1), int(m.group(2)), int(m.group(4))
            w = len(m.group(2))
            if a <= b and b - a <= 100000:
                return {f"{pre}{i:0{w}d}" for i in range(a, b + 1)}
        m = _RANGE_ALPHA.match(v)
        if m and m.group(1) <= m.group(2):
            letters = string.ascii_uppercase
            return set(letters[letters.index(m.group(1)):letters.index(m.group(2)) + 1])
    return {v}


def allowed_set(flag, values):
    """DG 6.1: the VALUE dimension only. values = list of (valueAllowed, valueForm)."""
    if flag == "0":
        return frozenset()
    if not values:
        return ANY
    out = set()
    pats = []
    for val, form in values:
        e = expand_value(val, form)
        if isinstance(e, Pattern):
            pats.append(e)
        else:
            out |= e
    if pats:
        if len(pats) == 1 and not out:
            return pats[0]
        return PatternUnion(pats, out)
    return frozenset(out)


class PatternUnion:
    """A pattern combined with listed values or other patterns. Only equality and literal membership are decided."""
    kind = "pattern_union"

    def __init__(self, pats, finite):
        self.pats = tuple(sorted(p.regex for p in pats))
        self.finite = frozenset(finite)

    def __eq__(self, other):
        return isinstance(other, PatternUnion) and other.pats == self.pats and other.finite == self.finite

    def __hash__(self):
        return hash((self.pats, self.finite))

    def __repr__(self):
        return "{pattern union}"


def _is_pattern(s):
    return isinstance(s, (Pattern, PatternUnion))


def equal(a, b):
    return a == b


def subset(a, b):
    """True / False / UNDECIDED: is a inside b (proper or equal)?"""
    if a == b:
        return True
    if isinstance(b, AnySet):
        return True
    if isinstance(a, AnySet):
        return False
    if isinstance(a, frozenset) and not a:
        return True
    if isinstance(b, frozenset) and not b:
        return False
    if isinstance(a, frozenset) and isinstance(b, frozenset):
        return a <= b
    if isinstance(a, frozenset) and isinstance(b, Pattern):
        if b.rx is None:
            return UNDECIDED
        return all(b.matches(v) for v in a)
    return UNDECIDED


def disjoint(a, b):
    """True / False / UNDECIDED: do a and b share no value?"""
    if a == b:
        if isinstance(a, frozenset) and not a:
            return True
        return False if not _is_pattern(a) else UNDECIDED
    if isinstance(a, AnySet) or isinstance(b, AnySet):
        other = b if isinstance(a, AnySet) else a
        return isinstance(other, frozenset) and not other
    if (isinstance(a, frozenset) and not a) or (isinstance(b, frozenset) and not b):
        return True
    if isinstance(a, frozenset) and isinstance(b, frozenset):
        return not (a & b)
    if isinstance(a, frozenset) and isinstance(b, Pattern) or isinstance(b, frozenset) and isinstance(a, Pattern):
        fin, pat = (a, b) if isinstance(a, frozenset) else (b, a)
        if pat.rx is None:
            return UNDECIDED
        return not any(pat.matches(v) for v in fin)
    return UNDECIDED


def show(s):
    if isinstance(s, AnySet):
        return "{any value}"
    if isinstance(s, Pattern):
        return repr(s)
    if isinstance(s, PatternUnion):
        return repr(s)
    v = sorted(s)
    if not v:
        return "{}"
    if len(v) > 6:
        return "{" + ", ".join(v[:3]) + ", ... " + v[-1] + f" ({len(v)} values)" + "}"
    return "{" + ", ".join(v) + "}"


def difference_listed(lower, upper):
    """Values listed by the lower rule that are not in the upper set (violating values, DG 6.6)."""
    if isinstance(lower, AnySet) or _is_pattern(lower):
        return []
    if isinstance(upper, AnySet):
        return []
    if isinstance(upper, frozenset):
        return sorted(v for v in lower if v not in upper)
    if isinstance(upper, Pattern) and upper.rx is not None:
        return sorted(v for v in lower if not upper.matches(v))
    return []
