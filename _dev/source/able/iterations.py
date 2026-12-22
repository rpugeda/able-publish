"""Iterations mode (DG chapter 7): compare two or three issues of the same BREX data module.

7.1 Matching: pass 1 matches rules by the Layers key (rulesContext, rule kind, equivalent normalized path). Pass 2 takes
    the unmatched rules and pairs an older rule with a newer rule on related paths (same rulesContext and kind), in
    document order of the older issue. Candidate preference: same flag and equal value sets first, then the path sharing
    the most steps, then the first in the newer issue. Each newer rule is paired at most once.
7.2 Change-type decision order (first test that applies):
    1 newer only -> Added; 2 older only -> Removed;
    3 equivalent paths, flag and allowed set equal, objectUse differs -> no change, not reported (Design 3:53 AM:
      Iterations change types are Added, Removed, Tightened, Relaxed and Moved; 1.0.0 does not report Reworded);
    4 related paths, flag and allowed set equal (Overlap) -> Moved;
    5 equivalent paths, flag, allowed set and objectUse equal -> no change, not reported;
    6 Layers classifier returns Narrowing, or Hardening (newer stricter presence) -> Tightened;
    7 Layers classifier returns Loosening, Conflict full or partial -> Relaxed.
    Widening (broader newer path with no relaxation) is mapped by scope: treated as Relaxed only if the classifier
    says the newer rule is more permissive; a broader scope with equal values is a scope expansion and is Relaxed.
    (Engine default; see APP gaps.)
Three issues: rules are aligned across A, B and C into one row per rule (7.3). The row's change type is the newest
change (B to C); A to B changes are kept in the row's steps.
"""
import copy

from .engine import classify as C
from .engine import paths as P
from .engine import report as R
from .engine import values as V

CHANGE_TYPES = ["added", "removed", "tightened", "relaxed", "moved"]
CHANGE_SEVERITY = {"added": "info", "removed": "warning", "tightened": "info", "relaxed": "warning",
                   "moved": "info"}
CHANGE_LABEL = {"added": "Added", "removed": "Removed", "tightened": "Tightened", "relaxed": "Relaxed",
                "moved": "Moved"}


class IterationsError(Exception):
    def __init__(self, code, message, exit_code):
        super().__init__(message)
        self.code, self.message, self.exit_code = code, message, exit_code


def _key_compat(a, b, per_context):
    return a.kind == b.kind and ((not per_context) or a.rules_context == b.rules_context)


def _shared_steps(a, b, normalize):
    sa = [s for s in P.norm(a, normalize).replace("//", "/").split("/") if s]
    sb = [s for s in P.norm(b, normalize).replace("//", "/").split("/") if s]
    n = 0
    for x, y in zip(reversed(sa), reversed(sb)):
        if x == y:
            n += 1
        else:
            break
    return n


def match_issues(old, new, per_context=True, normalize=True):
    """Return (pairs, added, removed): pairs = [(old_rule, new_rule, relation)]."""
    used_new = set()
    pairs = []
    unmatched_old = []
    # pass 1: equivalent
    for o in old.rules:
        hit = None
        for i, n in enumerate(new.rules):
            if i in used_new or not _key_compat(o, n, per_context):
                continue
            if P.relation(o.object_path, n.object_path, normalize) == "equivalent":
                hit = i
                break
        if hit is None:
            unmatched_old.append(o)
        else:
            used_new.add(hit)
            pairs.append((o, new.rules[hit], "equivalent"))
    # pass 2: related
    still_old = []
    for o in unmatched_old:
        cands = []
        for i, n in enumerate(new.rules):
            if i in used_new or not _key_compat(o, n, per_context):
                continue
            if P.relation(o.object_path, n.object_path, normalize) == "related":
                cands.append(i)
        if not cands:
            still_old.append(o)
            continue

        def pref(i):
            n = new.rules[i]
            r = C.classify(o, n, normalize)
            same = r.category in ("overlap", "duplicate")
            return (0 if same else 1, -_shared_steps(o.object_path, n.object_path, normalize), i)

        best = sorted(cands, key=pref)[0]
        used_new.add(best)
        pairs.append((o, new.rules[best], "related"))
    added = [n for i, n in enumerate(new.rules) if i not in used_new]
    return pairs, added, still_old


def change_type(old_rule, new_rule, relation, normalize=True):
    """DG 7.2 steps 3 to 7 for a matched pair. Returns (change_types list, layers_category) or ([], None) for no change."""
    r = C.classify(old_rule, new_rule, normalize)
    flag_equal = old_rule.flag == new_rule.flag
    sets_equal = V.equal(r.U, r.L)
    if relation == "equivalent" and flag_equal and sets_equal:
        return [], r.category                        # steps 3 and 5: objectUse-only differences are not reported
    if relation == "related" and r.category in ("overlap", "duplicate"):
        return ["moved"], r.category   # step 4
    # Design 3:34 AM: Widening (a path-scope change, 1W/3W) is not Relaxed. It is Moved, with a dot on the objectPath
    # cell. If the flag or values also changed, add Tightened or Relaxed for that part.
    if r.category == "widening":
        return ["moved"], r.category
    if r.category in ("narrowing", "hardening"):
        return (["moved", "tightened"] if relation == "related" else ["tightened"]), r.category   # step 6
    if r.category in ("loosening", "conflict"):
        return (["moved", "relaxed"] if relation == "related" else ["relaxed"]), r.category       # step 7
    if relation == "related":
        return ["moved"], r.category
    return [], r.category


def _rule_rec(rule, issue_name, issue_obj):
    rec = R.rule_record(rule, issue_obj)
    rec["layer"] = issue_name
    return rec


def _coa(text, c, v):
    return dict(rank=1, text=text, complexity=c, value=v, rating=f"c{c}|v{v}", recommended=False,
                change_markup=dict(rfu_id=None, urt=None, rfu_text=None, change_type=None, target_dm=None,
                                   markup_snippet=None, note="No change markup is generated for Iterations mode in this build."))


def iteration_coas(ctypes, newest, older):
    N, O = f"issue {newest}", f"issue {older}"
    t = ctypes[0]
    if t == "relaxed":
        return [_coa(f"Confirm with the BREX owner that the relaxation in the {N} was intended.", 1, 5),
                _coa(f"If it was not intended, restore the {O} constraint in the {N}.", 2, 4)]
    if t == "removed":
        return [_coa(f"Confirm with the BREX owner that removing this rule in the {N} was intended.", 1, 4)]
    if t == "added":
        return [_coa(f"Review the rule added in the {N}.", 1, 2)]
    if t == "tightened":
        return [_coa("No change needed if the tightening is intentional.", 1, 1)]
    if t == "moved":
        return [_coa(f"Check that the moved objectPath in the {N} still addresses the intended nodes.", 1, 3)]
    raise ValueError(f"unknown Iterations change type {t}")


def _iteration_markup(f, coas, cells, a, b, issues, ct):
    """DG 7.4: Iteration COAs follow the change-markup rules of Layers COAs. A COA that changes nothing gets a note and
    no snippet. The 'restore the older constraint' COA of a Relaxed change writes the newest issue's rule with the older
    issue's flag and values, marked modify (and delete/add for values)."""
    from . import markup as M
    older, newer = cells.get(a), cells.get(b)
    for coa in coas:
        text = coa["text"]
        if "restore the" in text and older is not None and newer is not None:
            target = copy.copy(newer)
            target._orig_flag = newer.flag
            target.flag = older.flag
            viol = [v[0] for v in newer.values if v[0] not in [w[0] for w in older.values]]
            # Provisional id; apply reassigns from the target file’s last rfu-NNNN + 1.
            rfu = "rfu-0001"
            prose = M._rfu_prose(text, f["id"], False)
            snip, ctype = M.build_snippet(
                "restore_iter", target, older, viol, rfu, "urt02", prose,
                fid=f["id"], change_request=False,
            )
            coa["change_markup"] = dict(rfu_id=rfu, urt="urt02", rfu_text=prose, change_type=ctype,
                                        target_dm=issues[b].dmc, markup_snippet=snip, note=None)
        else:
            coa["change_markup"] = dict(rfu_id=None, urt=None, rfu_text=None, change_type=None, target_dm=None,
                                        markup_snippet=None,
                                        note="No change to the BREX, so no change markup is written.")


def compare_iterations(issues, per_context=True, normalize=True, generated=None, duration=0.0, stop=None):
    """issues: dict 'A'|'B'[|'C'] -> loader.Layer, A oldest. Returns (document, warnings)."""
    names = [k for k in ("A", "B", "C") if k in issues]
    if len(names) < 2:
        raise IterationsError("ABLE-E010", "error: at least two issues are required", 3)
    dmcs = {issues[k].dmc for k in names}
    if len(dmcs) > 1:
        raise IterationsError("ABLE-E005", "error: the issues are not the same BREX data module (DMC mismatch)", 2)

    steps = list(zip(names, names[1:]))
    # align rules into rows: rows keyed by the rule object of the newest issue it appears in
    rows = []          # list of dict(cells={name: rule}, steps={step: [ctypes]}, rel={step: relation})
    row_of = {}        # (name, id(rule)) -> row

    done_units = 0
    total_units = sum(len(issues[a].rules) + len(issues[b].rules) for a, b in steps)

    def check_stop():
        # cooperative Stop (same contract as Layers): checked between rule pairs and rows
        if stop is not None and stop():
            raise R.Stopped(dict(done=done_units, total=total_units))

    for old_n, new_n in steps:
        pairs, added, removed = match_issues(issues[old_n], issues[new_n], per_context, normalize)
        for o, n, rel in pairs:
            check_stop()
            done_units += 1
            row = row_of.get((old_n, id(o)))
            if row is None:
                row = dict(cells={}, steps={}, rel={})
                rows.append(row)
                row_of[(old_n, id(o))] = row
            row["cells"][old_n] = o
            row["cells"][new_n] = n
            row_of[(new_n, id(n))] = row
            ct, cat = change_type(o, n, rel, normalize)
            row["steps"][f"{old_n}-{new_n}"] = ct
            row["rel"][f"{old_n}-{new_n}"] = (rel, cat)
        for o in removed:
            row = row_of.get((old_n, id(o)))
            if row is None:
                row = dict(cells={}, steps={}, rel={})
                rows.append(row)
            row["cells"][old_n] = o
            row["steps"][f"{old_n}-{new_n}"] = ["removed"]
        for n in added:
            row = dict(cells={new_n: n}, steps={f"{old_n}-{new_n}": ["added"]}, rel={})
            rows.append(row)
            row_of[(new_n, id(n))] = row

    findings = []
    unchanged_rows = []
    step_counts = {f"{a}-{b}": 0 for a, b in steps}
    counts = {k: 0 for k in CHANGE_TYPES}
    k = 0
    for row in rows:
        check_stop()
        # the row's reported change: newest step with a change; else the latest step with a change
        chosen = None
        for a, b in reversed(steps):
            ct = row["steps"].get(f"{a}-{b}")
            if ct:
                chosen = (a, b, ct)
                break
        for a, b in steps:
            if row["steps"].get(f"{a}-{b}"):
                step_counts[f"{a}-{b}"] += 1
        if chosen is None:
            unchanged_rows.append(row)
            continue
        a, b, ct = chosen
        k += 1
        cells = row["cells"]
        order = [n for n in names if n in cells]
        newest_name = order[-1]
        older_name = order[0]
        rules = [_rule_rec(cells[n], n, issues[n]) for n in order]
        obj = P.norm(cells[newest_name].object_path, normalize)
        label = "; ".join(CHANGE_LABEL[c] for c in ct)
        summary = _summary(ct, a, b, cells, issues, normalize)
        coas = iteration_coas(ct, issues[b].issue, issues[a].issue)
        if len(coas) > 1:
            coas[0]["recommended"] = True
        f = dict(
            id=f"IT-{k:04d}",
            category=ct[0],
            category_export=ct[0],
            change_types=list(ct),
            severity=CHANGE_SEVERITY[ct[0]],
            layers=order,
            pair=f"{a}-{b}",
            l2_silent=False,
            governing_layer=a,
            inheritance_path=f"Iteration {a} {issues[a].issue} is the older issue",
            violating_values=[],
            object=obj,
            rules=rules,
            xpath_diff=dict(a=cells[order[0]].object_path, b=cells[newest_name].object_path,
                            equivalent_target=(row["rel"].get(f"{a}-{b}", ("equivalent", None))[0] == "equivalent")),
            stronger_rule=None,
            rationale=f"DG 7.2: {label}.",
            summary=summary,
            coa=coas,
        )
        step_changes = [dict(step=f"{x}-{y}", change_types=list(row["steps"][f"{x}-{y}"]))
                        for x, y in steps if row["steps"].get(f"{x}-{y}")]
        if len(step_changes) > 1 or any(len(sc["change_types"]) > 1 for sc in step_changes):
            f["step_changes"] = step_changes
        counts[ct[0]] += 1
        _iteration_markup(f, coas, cells, a, b, issues, ct)
        findings.append(f)

    matched_total = sum(len(issues[n].rules) for n in names)
    run = dict(
        generated=generated, app=R.APP, app_version=R.APP_VERSION, revision=R.APP_REVISION,
        release_date=R.RELEASE_DATE, issue="S1000D Issue 4.1.A",
        duration_s=round(duration, 3),
        options=dict(rule_kinds=["structureObjectRule"], normalize_xpath=normalize, per_rules_context=per_context),
        mode="iterations",
        layers=[dict(layer=n, dmc=issues[n].dmc, issue=issues[n].issue, issued=issues[n].issued,
                     file=issues[n].path, sha256=issues[n].sha256, marking=issues[n].marking) for n in names],
        highest_marking=issues[names[-1]].marking,
        counts=counts, pairs=step_counts, aligned_or_single=len(rows) - len(findings), sample_note="",
    )
    aligned_rules = []
    for row in unchanged_rows:
        for n in names:
            if n in row["cells"]:
                rec = _rule_rec(row["cells"][n], n, issues[n])
                rec.pop("excerpt", None)
                rec["status"] = "Aligned"
                aligned_rules.append(rec)
    if aligned_rules:
        run["aligned_rules"] = aligned_rules
    import datetime, os
    if not run["generated"]:
        run["generated"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    for L in run["layers"]:
        L["file"] = os.path.abspath(L["file"])
    doc = dict(schema=R.SCHEMA_ID, run=run, findings=findings)
    doc["run"]["record"] = dict(algorithm="sha256", canonicalization=R.CANON, record_hash="")
    doc["run"]["record"]["record_hash"] = R.record_hash(doc)
    return doc, []


def _summary(ct, a, b, cells, issues, normalize):
    label = "; ".join(CHANGE_LABEL[c] for c in ct)
    ia, ib = issues[a].issue, issues[b].issue
    if ct == ["added"]:
        return f"Rule present in Iteration {b} ({ib}) only."
    if ct == ["removed"]:
        return f"Rule present in Iteration {a} ({ia}) only."
    o, n = cells.get(a), cells.get(b)
    if o is None or n is None:
        return f"{label} between Iteration {a} ({ia}) and Iteration {b} ({ib})."
    parts = []
    if o.flag != n.flag:
        parts.append(f"allowedObjectFlag {o.flag} to {n.flag}")
    ov = "|".join(v[0] for v in o.values) or "any value"
    nv = "|".join(v[0] for v in n.values) or "any value"
    if ov != nv:
        parts.append(f"values {ov} to {nv}")
    if P.norm(o.object_path, normalize) != P.norm(n.object_path, normalize):
        parts.append(f"objectPath {o.object_path} to {n.object_path}")
    tail = (": " + ", ".join(parts) + ".") if parts else "."
    return f"{label} from Iteration {a} ({ia}) to Iteration {b} ({ib}){tail}"
