"""Layer pairing for ABLE Layers mode (DG 4.5 Layer pairs and L2-silent test).

L1-L2: every L2 rule is paired with the L1 rules whose paths are equivalent or related (same rulesContext and kind).
L3 rules get at most one upper layer:
  - L2 has an equivalent rule  -> L2-L3 with the equivalent L2 rule(s)
  - otherwise, L1 has an equivalent or related rule -> L1-L3 (L2 silent) with those L1 rule(s);
    related L2 rules are listed in the Layer 2 silent evidence
  - otherwise, L2 has a related rule -> L2-L3 with the related L2 rule(s)
Pairs are restricted to the requested --pairs.

Matching is indexed by (kind, rulesContext, final path step) so large program BREX files
(L1×L2 ≈ tens of thousands of naive comparisons) stay interactive.
"""
from . import paths as P


def _same_key_context(a, b, per_context):
    return (not per_context) or a.rules_context == b.rules_context


def _final_step(path, normalize):
    _lead, steps = P._steps(path, normalize)
    return steps[-1][0] if steps else ""


def _index_rules(rules, per_context, normalize):
    """Map (kind, context, final_step) -> [rules] for candidate filtering before relation()."""
    idx = {}
    for r in rules:
        ctx = r.rules_context if per_context else ""
        key = (r.kind, ctx, _final_step(r.object_path, normalize))
        idx.setdefault(key, []).append(r)
    return idx


def _matches(upper_rules, lower, kind_rel, per_context, normalize, upper_index=None):
    if upper_index is not None:
        ctx = lower.rules_context if per_context else ""
        candidates = upper_index.get((lower.kind, ctx, _final_step(lower.object_path, normalize)), ())
    else:
        candidates = upper_rules
    out = []
    for u in candidates:
        if upper_index is None:
            if u.kind != lower.kind or not _same_key_context(u, lower, per_context):
                continue
        if P.relation(u.object_path, lower.object_path, normalize) in kind_rel:
            out.append(u)
    return out


def build_pairs(layers, pairs="all", per_context=True, normalize=True):
    """layers: dict name -> Layer for included layers. Returns (pair list, aligned_or_single count).
    Each pair: dict(pair, upper, lower, l2_silent, l2_evidence)."""
    inc = set(layers)
    want = {"L1-L2", "L2-L3", "L1-L3"} if pairs == "all" else set(pairs)
    out = []
    matched_rules = set()

    def add(pair, u, l, silent=False, evidence=None):
        out.append(dict(pair=pair, upper=u, lower=l, l2_silent=silent, l2_evidence=evidence))
        matched_rules.add(id(u))
        matched_rules.add(id(l))

    idx = {}
    for name in ("L1", "L2", "L3"):
        if name in layers:
            idx[name] = _index_rules(layers[name].rules, per_context, normalize)

    if "L1" in inc and "L2" in inc and "L1-L2" in want:
        for l in layers["L2"].rules:
            for u in _matches(layers["L1"].rules, l, ("equivalent", "related"), per_context, normalize,
                              upper_index=idx["L1"]):
                add("L1-L2", u, l)

    if "L3" in inc:
        for l in layers["L3"].rules:
            l2_eq, l2_rel, l1_any = [], [], []
            if "L2" in inc:
                l2_eq = _matches(layers["L2"].rules, l, ("equivalent",), per_context, normalize,
                                 upper_index=idx["L2"])
                l2_rel = _matches(layers["L2"].rules, l, ("related",), per_context, normalize,
                                  upper_index=idx["L2"])
            if "L1" in inc:
                l1_any = _matches(layers["L1"].rules, l, ("equivalent", "related"), per_context, normalize,
                                  upper_index=idx["L1"])
            if "L2" in inc and l2_eq:
                if "L2-L3" in want:
                    for u in l2_eq:
                        add("L2-L3", u, l)
            elif "L1" in inc and l1_any:
                if "L1-L3" in want:
                    ev = None
                    if "L2" in inc:
                        ev = dict(l2_issue=layers["L2"].issue, l2_rules_searched=len(layers["L2"].rules),
                                  related_l2_rules=[r.rule_id for r in l2_rel])
                    for u in l1_any:
                        add("L1-L3", u, l, silent=("L2" in inc), evidence=ev)
            elif "L2" in inc and l2_rel:
                if "L2-L3" in want:
                    for u in l2_rel:
                        add("L2-L3", u, l)

    if "L1" in inc and "L3" in inc and "L2" not in inc and "L1-L3" in want:
        pass  # handled above (l2_eq empty, l1_any used)

    rank = {"L1-L2": 0, "L2-L3": 1, "L1-L3": 2}
    out.sort(key=lambda p: rank[p["pair"]])          # stable: keeps document order within a pair
    total = sum(len(L.rules) for L in layers.values())
    aligned = total - len(matched_rules)
    return out, aligned
