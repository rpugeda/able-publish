"""S1000D Issue 4.1 change markup for each course of action (the architect's t18u, 2026-12-03 1:35 PM; deletions the architect's t19u).

Every COA that changes a BREX data module carries:
  1. in dmStatus (with existing reasonForUpdate siblings): a new <reasonForUpdate id="rfu-NNNN"
     updateReasonType="…" updateHighlight="…"> whose simplePara is plain COA / finding prose only —
     change-markup values live on the reasonForUpdate and changed-element attributes, not in the para text.
  2. on the changed element: changeMark="1" changeType="add|modify|delete" reasonForUpdateRefIds="rfu-NNNN"
     referencing that RFU after it has been declared.
Add, modify and delete all use changeMark="1" (the architect's t19u, correction 2:59 PM). When a COA deletes a rule, the
structureObjectRule and its required child objectPath are both tagged out; optional children are left as they are.
On apply, rfu-NNNN is assigned by reading the target file’s last reasonForUpdate id after the rfu- prefix and
using the next four-digit number in sequence (rfu-0000 is only the format example). Provisional snippet ids are
rewritten at apply. Other referential ids (acr-0000, etc.) are governed by the program BREX (Layer 2); see
able.brex_standards. ABLE writes updateReasonType urt02 and updateHighlight 1 for every change, including
objectUse-only (modify_use) changes. Plain-text objectUse / simplePara is single-spaced prose (no hard wraps
inside the element text).

Template markup actions follow DG 5.4 Table 5-7: delete rule, delete values, add values, modify flag,
modify objectPath, modify objectUse, none.
"""
import re
from xml.sax.saxutils import escape, quoteattr

from .snippet_format import format_snippet

LAYER_ORDER = {"L1": 0, "L2": 1, "L3": 2, "A": 0, "B": 1, "C": 2}
LAYER_NAMES = {"L1": "Layer 1", "L2": "Layer 2", "L3": "Layer 3", "A": "Iteration A", "B": "Iteration B",
                "C": "Iteration C"}
LAYER_NAME = {"L1": "Layer 1", "L2": "Layer 2", "L3": "Layer 3", "A": "Iteration A", "B": "Iteration B", "C": "Iteration C"}

# COA template per category: list of (template id, target side, markup action) in engine order.
TEMPLATES = {
    ("conflict", "partial"): [("CF-1", "lower", "delete_values"), ("CF-3", "upper", "add_values")],
    ("conflict", "full"): [("CF-1", "lower", "align_to_upper"), ("CF-2", "lower", "delete_rule")],
    "loosening": [("LO-1", "lower", "loosen_restore"), ("LO-2", "upper", "request_allow")],
    "widening": [("WI-1", None, "none"), ("WI-2", "lower", "modify_path")],
    "hardening": [("HA-1", None, "none")],
    "narrowing": [("NA-1", None, "none")],
    "overlap": [("OV-1", "lower", "delete_rule"), ("OV-2", "lower", "modify_path")],
    "duplicate": [("DU-1", "lower", "delete_rule")],
}

NONE_NOTES = {
    "WI-1": "No change markup: this course of action is a review only.",
    "HA-1": "No change markup: no change is needed when the strengthening is intentional.",
    "NA-1": "No change to the BREX, so no change markup is written.",
}


def templates_for(cat, scope):
    if cat == "conflict":
        return TEMPLATES[("conflict", "partial" if scope == "partial" else "full")]
    return TEMPLATES.get(cat, [])


def _mk(rfu, ct):
    return f'changeMark="1" changeType="{ct}" reasonForUpdateRefIds="{rfu}"'


def _form(value, form):
    if form:
        return form
    if (value or "").startswith("re:"):
        return "pattern"
    return "range" if "~" in (value or "") else "single"


def _esc(t):
    return escape(t or "")


def _list_phrase(vals):
    if len(vals) == 1:
        return f"{vals[0]} only"
    return ", ".join(vals[:-1]) + " or " + vals[-1]


def _rewrite_use_without(use, removed, kept, upper):
    """New objectUse text after values are removed, or None when the current text does not list a removed value.
    If the text enumerates the rule's values ("Classify 01 or 03."), the enumeration is rewritten to the kept values
    ("Classify 01 only."). Otherwise the text is replaced by a reference to the upper layer's allowed values
    ("Use information codes allowed by Layer 1.", as in the answer key AK-0006)."""
    import re
    use = use or ""
    if not any(re.search(rf"(?<!\w){re.escape(v)}(?!\w)", use) for v in removed):
        return None
    allv = sorted(kept + removed, key=len, reverse=True)
    alt = "|".join(re.escape(v) for v in allv)
    m = re.search(rf"(?<!\w)(?:{alt})(?!\w)(?:(?:\s*,\s*(?:or\s+|and\s+)?|\s+(?:or|and|to)\s+)(?:{alt})(?!\w))*", use)
    if m:
        listed = re.findall(rf"(?<!\w)(?:{alt})(?!\w)", m.group(0))
        tail = use[m.end():].strip()
        head = use[:m.start()]
        if set(listed) >= set(removed) and tail in (".", "") and head.strip():
            if kept:
                return head + _list_phrase(kept) + "."
    up = LAYER_NAMES.get(getattr(upper, "layer", None), "the upper layer") if upper is not None else "the upper layer"
    return f"Use the values allowed by {up}."


def _allow_use(use):
    """objectUse for an 'allow' change request on the upper rule (UG 6 example BA-0019 COA 2, answer key AK-0005 COA 2):
    a prohibition "Do not <verb> <rest>." becomes "<Rest> may be <past participle>." ("Do not release unverified DMs."
    -> "Unverified DMs may be released."). Returns None when the text is not a "Do not" prohibition."""
    t = " ".join((use or "").split())
    m = re.match(r"^do not ([a-z]+) (.+?)\.?$", t, re.I)
    if not m:
        return None
    verb, rest = m.group(1).lower(), m.group(2)
    irregular = {"release": "released", "use": "used", "apply": "applied", "include": "included", "change": "changed",
                 "delete": "deleted", "remove": "removed", "issue": "issued", "store": "stored", "reference": "referenced"}
    if verb in irregular:
        pp = irregular[verb]
    elif verb.endswith("e"):
        pp = verb + "d"
    elif re.search(r"[^aeiou]y$", verb):
        pp = verb[:-1] + "ied"
    else:
        pp = verb + "ed"
    rest = rest[0].upper() + rest[1:]
    return f"{rest} may be {pp}."


def _rule_lines(rule, rfu, action, upper=None, viol=None, new_path=None):
    """Render the changed structureObjectRule. rule: loader.Rule of the target side."""
    viol = viol or []
    rid = f' id={quoteattr(rule.rule_id)}' if rule.rule_id else ""
    if action == "delete_rule":
        head = f'<structureObjectRule{rid} {_mk(rfu, "delete")}>'
        path_at = f' allowedObjectFlag="{rule.flag}" {_mk(rfu, "delete")}'
    else:
        head = f"<structureObjectRule{rid}>"
        path_at = f' allowedObjectFlag="{rule.flag}"'
    lines = [head]

    if action == "modify_flag":
        path_at = f' allowedObjectFlag="{upper.flag}" {_mk(rfu, "modify")}'
    if action == "restore_iter" and upper is not None and getattr(rule, "_orig_flag", rule.flag) != upper.flag:
        path_at = f' allowedObjectFlag="{upper.flag}" {_mk(rfu, "modify")}'
    if action == "modify_path":
        path_at = f' allowedObjectFlag="{rule.flag}" {_mk(rfu, "modify")}'
        lines.append(f"  <objectPath{path_at}>{_esc(new_path)}</objectPath>")
    else:
        lines.append(f"  <objectPath{path_at}>{_esc(rule.object_path)}</objectPath>")

    # brex.xsd order inside structureObjectRule: objectPath, objectUse, objectValue
    new_use = None
    vals = rule.values
    if action in ("delete_values", "restore_upper"):
        removed = [v for v, _, _ in vals if v in viol]
        kept = [v for v, _, _ in vals if v not in viol]
        if removed:
            new_use = _rewrite_use_without(rule.object_use, removed, kept, upper)
    if new_use is not None:
        # DG 5.5 / audit_coa check 1: a removed value is tagged delete and objectUse is changed so it no longer allows it
        lines.append(f"  <objectUse {_mk(rfu, 'modify')}>{_esc(new_use)}</objectUse>")
    else:
        lines.append(f"  <objectUse>{_esc(rule.object_use)}</objectUse>")

    vals = rule.values
    if action == "delete_values":
        for v, form, tail in vals:
            at = f" {_mk(rfu, 'delete')}" if v in viol else ""
            t = f' valueTailoring="{tail}"' if tail else ""
            lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t}{at}/>')
    elif action == "add_values":
        for v, form, tail in vals:
            t = f' valueTailoring="{tail}"' if tail else ""
            lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t}/>')
        for v in viol:
            lines.append(f'  <objectValue valueForm="{_form(v, None)}" valueAllowed={quoteattr(v)} {_mk(rfu, "add")}/>')
    elif action == "align_to_upper":
        # replace the lower values and flag with the upper ones: lower values marked delete, upper values added
        for v, form, tail in vals:
            t = f' valueTailoring="{tail}"' if tail else ""
            lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t} {_mk(rfu, "delete")}/>')
        for v, form, tail in upper.values:
            t = f' valueTailoring="{tail}"' if tail else ""
            lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t} {_mk(rfu, "add")}/>')
    elif action == "restore_iter":
        # Iterations (DG 7.4): the newest issue's rule goes back to the older issue's flag and values.
        for v, form, tail in vals:
            t = f' valueTailoring="{tail}"' if tail else ""
            if v not in [w[0] for w in upper.values]:
                lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t} {_mk(rfu, "delete")}/>')
            else:
                lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t}/>')
        have = [v for v, _, _ in vals]
        for v, form, tail in upper.values:
            if v not in have:
                t = f' valueTailoring="{tail}"' if tail else ""
                lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t} {_mk(rfu, "add")}/>')
    elif action == "restore_upper":
        # Loosening: remove the values the lower rule adds beyond the upper set
        for v, form, tail in vals:
            at = f" {_mk(rfu, 'delete')}" if v in viol else ""
            t = f' valueTailoring="{tail}"' if tail else ""
            lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t}{at}/>')
    else:
        for v, form, tail in vals:
            t = f' valueTailoring="{tail}"' if tail else ""
            lines.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t}/>')
    lines.append("</structureObjectRule>")
    return lines


def _resolve_action(action, lower, upper, viol):
    """Turn template actions into concrete markup actions for this pair."""
    if action == "loosen_restore":
        # LO-1 reads "Delete the {lower} rule, or restore ...". The answer key (AK-0005 COA 1) writes the delete:
        # structureObjectRule and its objectPath are both tagged changeType="delete".
        return "delete_rule"
    if action == "align_to_upper":
        # flag 0 against 1: modify the lower flag; otherwise replace the lower values with the upper set
        if lower.flag != upper.flag:
            return "modify_flag"
        return "align_to_upper"
    if action == "request_allow":
        if upper.flag == "0" or upper.flag == "1":
            return "modify_flag_upper"
        return "add_values"
    return action


def _value_allowed_set(rule):
    return {v for v, _, _ in (rule.values or [])}


def _declared_extras(from_rule, into_rule):
    """valueAllowed strings on from_rule that into_rule does not declare.

    Used when set-difference of expanded values is empty (pattern vs pattern, DG 6.4 undecided)
    but the declared objectValue strings still differ — CF-1 / CF-3 must tag those with changeMark.
    """
    into = _value_allowed_set(into_rule)
    return [v for v, _, _ in (from_rule.values or []) if v not in into]


def _ensure_viol_for_action(act, target_rule, other_rule, viol):
    """Fill viol for delete_values / add_values when classify left violating_values empty."""
    viol = list(viol or [])
    if viol:
        return act, viol
    if act == "delete_values":
        # Remove what the target (lower) declares beyond the upper rule.
        extras = _declared_extras(target_rule, other_rule)
        if extras:
            return act, extras
        # No discrete values to strip (e.g. empty value list): whole-rule delete is applyable.
        return "delete_rule", viol
    if act == "add_values":
        # Add onto the target (upper) what the other side (lower) declares beyond it.
        extras = _declared_extras(other_rule, target_rule)
        if extras:
            return act, extras
        # Nothing concrete to add; fall back to relaxing the upper flag when that is meaningful.
        if other_rule is not None and target_rule.flag != "2":
            return "modify_flag_upper", viol
        return "delete_rule", viol
    return act, viol


def _rfu_prose(coa_text, fid, change_request):
    t = (coa_text or "").strip()
    if t and not t.endswith("."):
        t += "."
    if fid and f"Finding {fid}." not in t:
        t = (t + " " if t else "") + f"Finding {fid}."
    if change_request and "Proposed markup; apply only if the owner approves." not in t:
        t += " Proposed markup; apply only if the owner approves."
    return t.strip()


def build_snippet(action, target_rule, upper_rule, viol, rfu, urt, rfu_text, new_path=None,
                  fid=None, change_request=False):
    """Build RFU + changed-element snippet. simplePara is COA prose only (no change-markup text)."""
    uh = "1"
    para = _rfu_prose(rfu_text or "", fid, change_request)
    if action == "modify_flag_upper":
        # change request on the upper rule: relax its flag to 2 (proposed)
        rid = f' id={quoteattr(target_rule.rule_id)}' if target_rule.rule_id else ""
        new_use = _allow_use(target_rule.object_use)
        use_line = (f"  <objectUse {_mk(rfu, 'modify')}>{_esc(new_use)}</objectUse>" if new_use is not None
                    else f"  <objectUse>{_esc(target_rule.object_use)}</objectUse>")
        body = [f"<structureObjectRule{rid}>",
                f'  <objectPath allowedObjectFlag="2" {_mk(rfu, "modify")}>{_esc(target_rule.object_path)}</objectPath>',
                use_line]
        for v, form, tail in target_rule.values:
            t = f' valueTailoring="{tail}"' if tail else ""
            body.append(f'  <objectValue valueForm="{_form(v, form)}" valueAllowed={quoteattr(v)}{t}/>')
        body.append("</structureObjectRule>")
    else:
        body = _rule_lines(target_rule, rfu, action, upper=upper_rule, viol=viol, new_path=new_path)
    el = "<!-- 2. Changed element in the same BREX (references the RFU above) -->\n" + "\n".join(body)
    cts = re.findall(r'changeType="(\w+)"', "\n".join(body))
    # the rule/objectPath double tag for deletions is one logical delete
    order = [c for c in ("modify", "delete", "add") if c in cts]
    decl = (f'<!-- 1. dmStatus: add RFU where existing reasonForUpdate declarations live -->\n'
            f'<reasonForUpdate id="{rfu}" updateReasonType="{urt}" updateHighlight="{uh}">\n'
            f'  <simplePara>{_esc(para)}</simplePara>\n'
            f'</reasonForUpdate>')
    snip = format_snippet(decl + "\n\n" + el)
    return snip, "+".join(order)


def attach_markup(findings, rule_pairs, layers):
    """findings: list of finding dicts (engine order). rule_pairs: list of (upper Rule, lower Rule) aligned with findings.
    layers: dict name -> loader.Layer. Mutates each coa['change_markup'] and sets coa['template']."""
    plans = []   # (dm_order, fi, rank, finding, coa, template, side, action)
    for fi, (f, (u, l)) in enumerate(zip(findings, rule_pairs)):
        tpls = templates_for(f["category"], f.get("conflict_scope"))
        # engine coas are ranked; map template index to rank by the same sort (v desc, c asc, engine order)
        for ci, coa in enumerate(f["coa"]):
            ti = coa.get("_template_index", ci)
            tpl = tpls[ti] if ti < len(tpls) else (None, None, "none")
            plans.append((fi, coa, tpl, u, l))

    # assign rfu ids
    items = []
    for fi, coa, tpl, u, l in plans:
        tid, side, action = tpl
        if action == "none" or side is None:
            continue
        tgt = l if side == "lower" else u
        items.append((LAYER_ORDER.get(tgt.layer, 9), fi, coa["rank"], tgt.layer))
    items.sort(key=lambda x: (x[0], x[1], x[2]))
    # Provisional ids: continue after each target file’s last reasonForUpdate rfu-NNNN.
    from .brex_standards import load_standards
    std = load_standards(layers.get("L2") if isinstance(layers, dict) else None)
    counters, ids = {}, {}
    for _, fi, rank, lay in items:
        if lay not in counters:
            start = 0
            layer = layers.get(lay) if isinstance(layers, dict) else None
            path = getattr(layer, "path", None) if layer is not None else None
            if path:
                try:
                    with open(path, "r", encoding="utf-8", errors="replace") as fh:
                        existing = std.existing_rfu_ids_in_xml(fh.read())
                    start = std.last_seq("rfu", existing) + 1
                except OSError:
                    start = 0
            counters[lay] = start
        n = counters[lay]
        ids[(fi, rank)] = f"rfu-{n:04d}"
        counters[lay] = n + 1

    for fi, coa, tpl, u, l in plans:
        tid, side, action = tpl
        coa["template"] = tid
        if action == "none" or side is None:
            coa["change_markup"] = dict(rfu_id=None, urt=None, rfu_text=None, change_type=None, target_dm=None,
                                        markup_snippet=None, note=NONE_NOTES.get(tid, "No change to the BREX, so no change markup is written."))
            continue
        viol = findings[fi].get("violating_values") or []
        act = _resolve_action(action, l, u, viol)
        target_rule = l if side == "lower" else u
        upper_for_action = u if side == "lower" else l
        act, viol = _ensure_viol_for_action(act, target_rule, upper_for_action, viol)
        rfu = ids[(fi, coa["rank"])]
        urt = "urt02"
        cr = side == "upper"
        fid = findings[fi]["id"]
        prose = _rfu_prose(coa["text"], fid, cr)
        new_path = u.object_path if act == "modify_path" else None
        snip, ct = build_snippet(
            act, target_rule, upper_for_action, viol, rfu, urt, prose,
            new_path=new_path, fid=fid, change_request=cr,
        )
        # Apply requires at least one changeMark="1" on the changed element fragment.
        if "changeMark=" not in (snip or ""):
            # Last resort: whole-rule delete on the target always carries changeMark.
            snip, ct = build_snippet(
                "delete_rule", target_rule, upper_for_action, [], rfu, urt, prose,
                fid=fid, change_request=cr,
            )
        coa["change_markup"] = dict(rfu_id=rfu, urt=urt, rfu_text=prose, change_type=ct,
                                    target_dm=layers[target_rule.layer].dmc, markup_snippet=snip, note=None)
