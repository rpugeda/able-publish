"""ABLE classifier: seven Layers-mode categories.

Base order: DG 5.2 (round 8), as implemented literally in Design tools/dg_literal_r8.py.
Seven-category extension (the architect, 2026-12-04 1:56 AM): Widening and Hardening are inserted at fixed positions.
See CATEGORY_RULES.md for the decision rules and the proof that the order is total.
"""
from . import values as V
from . import paths as P

CATEGORIES = ("conflict", "loosening", "widening", "hardening", "narrowing", "overlap", "duplicate")

# Stored severity keeps the able.findings/1 enum (error, warning, info). The display label is the architect's t52u map.
STORED_SEVERITY = {
    "conflict": "error", "loosening": "error", "widening": "warning", "hardening": "info",
    "narrowing": "info", "overlap": "warning", "duplicate": "warning",
}
SEVERITY_LABEL = {
    "conflict": "Critical", "loosening": "Warning", "widening": "Warning / Info", "hardening": "Info / Positive",
    "narrowing": "Info / Positive", "overlap": "Neutral", "duplicate": "Low / Cleanup",
}
DIRECTION_TYPE = {
    "conflict": "Mutually Exclusive", "loosening": "Governance Weakening", "widening": "Scope Expansion",
    "hardening": "Governance Strengthening", "narrowing": "Scope Restriction", "overlap": "Partial Intersection",
    "duplicate": "1:1 Redundancy",
}

RECOMMENDED_FIX = {
    "conflict": "Resolve the conflict. Change the {lower} rule so that its allowed values are within the {upper} set and its "
                "allowedObjectFlag does not contradict the {upper} flag, or delete the {lower} rule and inherit {upper}. If {lower} "
                "must keep its values, raise a change request with the {upper} owner.",
    "loosening": "Restore the {upper} restriction in {lower}. Remove the values {lower} adds beyond the {upper} set, set the {lower} "
                 "allowedObjectFlag back to the {upper} flag, or delete the {lower} rule.",
    "widening": "Review the wider {lower} objectPath for permissive drift. If the wider scope was not intended, narrow the {lower} "
                "objectPath to the {upper} objectPath.",
    "hardening": "No change needed if the strengthening is intentional. Keep the stricter {lower} allowedObjectFlag. If it was not "
                 "intended, set the {lower} allowedObjectFlag back to the {upper} flag.",
    "narrowing": "No change needed. Keep the {lower} restriction; it is legitimate tailoring within what {upper} allows.",
    "overlap": "Candidate for rule consolidation. Delete the {lower} restatement, which {upper} already covers, or align the {lower} "
               "objectPath to the {upper} objectPath.",
    "duplicate": "Safe to prune from the child layer. Delete the {lower} copy; {lower} inherits {upper}.",
}


def presence(fu, fl):
    """'same' | 'stricter' (lower adds a requirement or prohibition) | 'relaxed' | 'conflict' (0 vs 1)."""
    if fu == fl:
        return "same"
    if {fu, fl} == {"0", "1"}:
        return "conflict"
    if fl == "2":
        return "relaxed"
    return "stricter"


def lower_is_additive(upper, lower, U, L0):
    """DG 6.7: lower flag 2, lists values, every listed value outside U, upper list written valueTailoring="closed"."""
    if lower.flag != "2" or not lower.values:
        return False
    if isinstance(L0, V.AnySet) or isinstance(U, V.AnySet):
        return False
    if not upper.values or not upper.upper_closed():
        return False
    if isinstance(L0, V.Pattern) or isinstance(U, V.Pattern):
        return False
    return all(v not in U for v in L0)


def effective_lower_set(upper, lower, U, L0):
    if lower_is_additive(upper, lower, U, L0):
        return frozenset(U) | frozenset(L0)
    return L0


class Result:
    def __init__(self, category, scope, step, reason, U, L, presence, path_relation, scope_relation, additive, undecided=False):
        self.category = category
        self.conflict_scope = scope
        self.step = step
        self.reason = reason
        self.U, self.L = U, L
        self.presence = presence
        self.path_relation = path_relation
        self.scope_relation = scope_relation
        self.additive = additive
        self.undecided = undecided


def classify(upper, lower, normalize=True):
    """Classify a lower rule against an upper rule. Returns Result; category None when the paths are Other."""
    rel = P.relation(upper.object_path, lower.object_path, normalize)
    srel = P.scope_relation(upper.object_path, lower.object_path, normalize)
    if rel == "other":
        return Result(None, None, "0", "paths Other: not paired", None, None, None, rel, srel, False)
    U = V.allowed_set(upper.flag, upper.value_pairs)
    L0 = V.allowed_set(lower.flag, lower.value_pairs)
    Pr = presence(upper.flag, lower.flag)
    additive = lower_is_additive(upper, lower, U, L0)
    L = effective_lower_set(upper, lower, U, L0)

    def res(cat, scope, step, reason, undecided=False):
        return Result(cat, scope, step, reason, U, L, Pr, rel, srel, additive, undecided)

    # Step 1: related paths, same flag, equal value sets. Split by the scope relation.
    if rel == "related" and Pr == "same" and U == L0:
        if srel == "lower_broader":
            return res("widening", None, "1W", "related paths, lower path broader, same flag, equal value sets")
        return res("overlap", None, "1", "related paths, same flag, equal value sets")
    # Step 2
    if rel == "equivalent" and Pr == "same" and U == L0:
        return res("duplicate", None, "2", "equivalent paths, same flag, equal value sets")
    if Pr == "conflict":
        return res("conflict", "full", "2", "prohibited (flag 0) against required (flag 1)")
    # Step 3
    if Pr == "relaxed":
        return res("loosening", None, "3", f"flag relaxation: upper flag {upper.flag}, lower flag {lower.flag}")
    # Step 3W (new): the lower path is broader and nothing is relaxed -> Widening
    if srel == "lower_broader":
        sub = V.subset(L, U)
        dj = V.disjoint(L, U)
        if sub is True:
            return res("widening", None, "3W", "lower path broader; allowed values and presence not relaxed")
        if sub is V.UNDECIDED and dj is not True:
            return res("conflict", "partial", "8", "lower path broader; pattern containment undecided", undecided=True)
        # the lower values go beyond U or are disjoint: the value tests decide (steps 6 to 8)
    # Step 3H (new): presence stricter, effective lower set inside U -> Hardening (was Narrowing at step 4 or 5)
    if Pr == "stricter" and V.subset(L, U) is True:
        return res("hardening", None, "3H", f"presence stricter: upper flag {upper.flag}, lower flag {lower.flag}; values not relaxed")
    # Step 4
    if L == U:
        return res("duplicate", None, "4", "equal value sets, related paths") if rel == "related" else res("duplicate", None, "4", "equal")
    # Step 5
    if V.subset(L, U) is True:
        return res("narrowing", None, "5", "L inside U")
    # Step 6
    if V.subset(U, L) is True:
        return res("loosening", None, "6", "U inside L" + (" (additive lower rule, DG 6.7)" if additive else ""))
    # undecided patterns (DG 6.4)
    if (V.subset(L, U) is V.UNDECIDED or V.subset(U, L) is V.UNDECIDED) and not (isinstance(U, V.AnySet) or isinstance(L, V.AnySet)):
        if V.disjoint(L, U) is not True:
            return res("conflict", "partial", "8", "pattern containment undecided (DG 6.4)", undecided=True)
    # Step 7
    if V.disjoint(L, U) is True:
        return res("conflict", "full", "7", "L and U disjoint")
    # Step 8
    return res("conflict", "partial", "8", "share values, neither inside the other")
