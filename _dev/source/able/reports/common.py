"""Shared helpers for the ABLE report writers (file names, category order, row model)."""
import datetime

APP = "Analytic BREX Layer Evaluator"
APP_VERSION = "1.0.0"
APP_REVISION = "F"
RELEASE_DATE = "December 22, 2026"

CATEGORIES = ["conflict", "loosening", "widening", "hardening", "narrowing", "overlap", "duplicate"]
TILES = ["conflict_full", "conflict_partial", "loosening", "widening", "hardening", "narrowing", "overlap", "duplicate"]
TILE_LABEL = {"conflict_full": "Conflict · full", "conflict_partial": "Conflict · partial", "loosening": "Loosening",
              "widening": "Widening", "hardening": "Hardening", "narrowing": "Narrowing", "overlap": "Overlap",
              "duplicate": "Duplicate"}
CAT_LABEL = dict(conflict="Conflict", loosening="Loosening", widening="Widening", hardening="Hardening",
                 narrowing="Narrowing", overlap="Overlap", duplicate="Duplicate", added="Added", removed="Removed",
                 tightened="Tightened", relaxed="Relaxed", moved="Moved")
DISPLAY_LABEL = {"conflict": "Critical", "loosening": "Warning", "widening": "Warning / Info",
                 "hardening": "Info / Positive", "narrowing": "Info / Positive", "overlap": "Neutral",
                 "duplicate": "Low / Cleanup", "conflict_full": "Critical", "conflict_partial": "Critical, on the values added"}
DIRECTION = {"conflict": "Mutually Exclusive", "loosening": "Governance Weakening", "widening": "Scope Expansion",
             "hardening": "Governance Strengthening", "narrowing": "Scope Restriction", "overlap": "Partial Intersection",
             "duplicate": "1:1 Redundancy"}
MEANING = {"conflict": "Requires immediate resolution", "loosening": "Review for unintended rule erosion",
           "widening": "Review for permissive drift", "hardening": "Intentional tightening",
           "narrowing": "Intentional refinement", "overlap": "Candidate for rule consolidation",
           "duplicate": "Safe to prune from child layer"}
LAYER_ROLE = {"L1": "S1000D default", "L2": "Program BREX", "L3": "Project BREX",
              "A": "Oldest", "B": "Middle", "C": "Newest"}


def export_name(doc, stamp=None, ext="html"):
    """Analytic-BREX-Layer-Evaluator_<scope>_<yyyymmddThhmm>.<ext>"""
    run = doc["run"]
    names = [L["layer"] for L in run["layers"]]
    scope = "-".join(names)
    if stamp is None:
        g = run.get("generated") or ""
        try:
            dt = datetime.datetime.fromisoformat(g)
        except ValueError:
            dt = datetime.datetime.now().astimezone()
        stamp = dt.strftime("%Y%m%dT%H%M")
    return f"Analytic-BREX-Layer-Evaluator_{scope}_{stamp}.{ext}"


def category_key(f):
    if f["category"] == "conflict":
        return "conflict_" + (f.get("conflict_scope") or "full")
    return f["category"]


def tile_counts(doc):
    c = doc["run"].get("counts", {})
    if doc["run"].get("mode") == "iterations":
        return {k: c.get(k, 0) for k in ("added", "removed", "tightened", "relaxed", "moved")}
    return {k: c.get(k, 0) for k in TILES}


def severity_counts(doc):
    out = {"error": 0, "warning": 0, "info": 0}
    for f in doc["findings"]:
        out[f["severity"]] = out.get(f["severity"], 0) + 1
    return out


# Exclusive worst-wins order. Normalized is defined and never emitted: the engine has no reconciliation record.
SESSION_ORDER = (
    "Fractured",
    "Fragmented",
    "Disjointed",
    "Permissive",
    "Overlapping",
    "Coherent",
    "Cohesive",
)
_SESSION_RANK = {name: i for i, name in enumerate(SESSION_ORDER)}

# Engine tokens. Disjointed is the iterations "moved" change only. Gap and orphan findings are not invented.
# A remaining duplicate stays Overlapping.
_FINDING_SESSION = {
    "conflict": "Fractured",
    "conflict_full": "Fractured",
    "conflict_partial": "Fractured",
    "loosening": "Fragmented",
    "relaxed": "Fragmented",
    "removed": "Fragmented",
    "moved": "Disjointed",
    "widening": "Permissive",
    "overlap": "Overlapping",
    "duplicate": "Overlapping",
    "hardening": "Coherent",
    "narrowing": "Coherent",
    "added": "Coherent",
    "tightened": "Coherent",
}

SESSION_COMPLIANCE = {
    "Fractured": "Non-Compliant",
    "Fragmented": "Non-Compliant",
    "Disjointed": "Non-Compliant",
    "Permissive": "Compliant",
    "Overlapping": "Compliant",
    "Coherent": "Compliant",
    "Cohesive": "Optimal",
    "Normalized": "Compliant",
}

# One border class per category. rb-normalized is defined for the stylesheet and is never applied.
SESSION_BORDER_CLASS = {
    "Fractured": "rb-fractured",
    "Fragmented": "rb-fragmented",
    "Disjointed": "rb-disjointed",
    "Permissive": "rb-permissive",
    "Overlapping": "rb-overlapping",
    "Coherent": "rb-coherent",
    "Cohesive": "rb-cohesive",
    "Normalized": "rb-normalized",
}

# Fractured and Fragmented keep the red word. Every other category uses the pass word.
SESSION_WORD_CLASS = {
    "Fractured": "r-fail",
    "Fragmented": "r-review",
    "Disjointed": "r-pass",
    "Permissive": "r-pass",
    "Overlapping": "r-pass",
    "Coherent": "r-pass",
    "Cohesive": "r-pass",
    "Normalized": "r-pass",
}


def _change_tokens(names):
    """One stored change list. Moved counts only when it is the only name in that list."""
    names = list(names or ())
    if "moved" in names and any(name != "moved" for name in names):
        return [name for name in names if name != "moved"]
    return names


def _session_tokens(finding):
    tokens = []
    stored = list(finding.get("change_types") or ())
    category = finding.get("category")
    # category is the first stored change type. A moved category does not count
    # when that same list also stores another iterations change.
    if category and not (category == "moved" and any(name != "moved" for name in stored)):
        tokens.append(category)
        if category == "conflict":
            scope = finding.get("conflict_scope")
            if scope:
                tokens.append("conflict_" + scope)
    tokens.extend(_change_tokens(stored))
    for step in finding.get("step_changes") or ():
        tokens.extend(_change_tokens(step.get("change_types")))
    return tokens


def session_category(findings):
    """Return the exclusive worst-wins session result for these findings.

    Empty findings are Cohesive. Normalized is never returned. Full and partial
    conflicts are Fractured. A duplicate that remains is Overlapping. An
    iterations change list is Disjointed only when it is moved alone. Moved
    with tightened is Coherent. Moved with relaxed is Fragmented.
    """
    worst = _SESSION_RANK["Cohesive"]
    for finding in findings or ():
        for token in _session_tokens(finding):
            name = _FINDING_SESSION.get(token)
            if name is None:
                continue
            rank = _SESSION_RANK[name]
            if rank < worst:
                worst = rank
    return SESSION_ORDER[worst]


def session_border_class(findings):
    """Border class for the session card, the findings-report header, and the paired-rules card.

    The worst category present sets the class. Empty findings are Cohesive.
    Normalized is never applied.
    """
    return SESSION_BORDER_CLASS[session_category(findings)]


def verdict(doc, stopped=False):
    """Headline for the window and the command line.

    An error count leads when any finding is an error. With no error, the headline
    is the session category. Stopped, and iterations with no findings, stay as they are.
    """
    if stopped:
        return "Stopped · partial results"
    findings = doc.get("findings") or []
    if doc["run"].get("mode") == "iterations" and not findings:
        return "No rule differences"
    sev = severity_counts(doc)
    if sev["error"]:
        return f"{sev['error']} error{'s' if sev['error'] != 1 else ''} to resolve"
    return session_category(findings)


def side(f, i):
    rules = f.get("rules") or []
    return rules[i] if i < len(rules) else None


def recommended_coa(f):
    for c in f["coa"]:
        if c.get("recommended"):
            return c
    return f["coa"][0] if f["coa"] else None


def stronger_text(f):
    s = f.get("stronger_rule")
    if s == "Equal":
        return "Equal"
    if isinstance(s, dict):
        return s.get("layer", "")
    return ""


def cm_rank_list(f, key):
    parts = []
    for c in f["coa"]:
        v = (c.get("change_markup") or {}).get(key)
        parts.append(f"{c['rank']}: {v if v else 'none'}")
    return " | ".join(parts)


def coa_all(f):
    out = []
    for c in f["coa"]:
        mark = " [recommended=true]" if (c.get("recommended") and len(f["coa"]) >= 2) else ""
        out.append(f"{c['rating']}{mark} {c['text']}")
    return "; ".join(out)


def short_hash(h):
    return f"{h[:12]}…{h[-6:]}" if h and len(h) > 18 else (h or "")


def guard(v):
    """Formula-injection guard (F14): prefix cells that start with = + - @ tab or CR with an apostrophe."""
    s = "" if v is None else str(v)
    if s[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + s
    return s


def layer_word(mode, n):
    if mode == "iterations":
        return f"Iteration {n}"
    return {"L1": "Layer 1", "L2": "Layer 2", "L3": "Layer 3"}.get(n, n)


def run_record_rows(doc, mode=None):
    """Run-record rows shown at the end of a report. Labels match the HTML run record."""
    run = doc["run"]
    mode = mode or run.get("mode", "layers")
    options = run.get("options") or {}
    rows = [
        ("Application", run.get("app") or APP),
        ("Application Version", run.get("app_version") or APP_VERSION),
        ("Revision", run.get("revision") or APP_REVISION),
        ("Release Date", run.get("release_date") or RELEASE_DATE),
        ("S1000D issue", run.get("issue", "")),
        ("Mode", str(mode).capitalize()),
        ("Generated", run.get("generated", "")),
        ("Duration (s)", run.get("duration_s", "")),
        ("Compare (rule kinds)", ", ".join(options.get("rule_kinds", []))),
        ("Matching", ", ".join(x for x, on in (("Normalize XPath", options.get("normalize_xpath")),
                                               ("Per rulesContext", options.get("per_rules_context"))) if on)),
    ]
    for layer in run.get("layers") or []:
        label = layer_word(mode, layer.get("layer", ""))
        rows.append((f"{label} file", layer.get("file", "")))
        rows.append((f"{label} SHA-256", layer.get("sha256", "")))
        rows.append((f"{label} marking", layer.get("marking", "")))
    record = run.get("record") or {}
    rows += [
        ("Highest marking", run.get("highest_marking", "")),
        ("Record hash (SHA-256)", record.get("record_hash", "")),
        ("Record hash covers", record.get("canonicalization", "")),
    ]
    if run.get("sample_note"):
        rows.append(("Sample", run["sample_note"]))
    return rows


def generated_text(run):
    g = run.get("generated") or ""
    try:
        dt = datetime.datetime.fromisoformat(g)
    except ValueError:
        return g
    tz = dt.tzname() or ""
    h = dt.strftime("%I").lstrip("0") or "12"
    return f"{dt.day} {dt.strftime('%B %Y')}, {h}:{dt.strftime('%M %p')} {tz}".strip()
