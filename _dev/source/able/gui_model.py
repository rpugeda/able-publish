"""View model for the ABLE GUI: filters, verdicts, labels. No tkinter here, so it can be tested headless."""
from .reports.common import DIRECTION, DISPLAY_LABEL, MEANING, session_category

CHIP_ORDER = ["conflict", "loosening", "widening", "hardening", "narrowing", "overlap", "duplicate"]
CHIP_LABEL = {c: c.capitalize() for c in CHIP_ORDER}
ITER_CHIPS = ["added", "removed", "tightened", "relaxed", "moved"]
PAIR_KEYS = ["L1-L2", "L1-L3", "L2-L3"]


def row_label(f):
    if f["category"] == "conflict":
        return "Conflict · " + (f.get("conflict_scope") or "full")
    steps = f.get("step_changes") or []
    if len(steps) > 1:
        # one row, one change label per issue step: "Added (A to B); Moved (B to C)"
        # "; " separates issue steps only (change types inside one step use ", "), so the GUI can wrap per step
        return "; ".join("{} ({})".format(", ".join(c.capitalize() for c in sc["change_types"]),
                                         sc["step"].replace("-", " to ")) for sc in steps)
    if f.get("change_types"):
        return "; ".join(c.capitalize() for c in f["change_types"])
    return CHIP_LABEL.get(f["category"], f["category"].capitalize())


def group_header(cat, n):
    lab = cat.capitalize()
    sev = DISPLAY_LABEL.get(cat, "")
    typ = DIRECTION.get(cat, "")
    meaning = MEANING.get(cat, "")
    text = f"{sev} · {typ}: {meaning}" if typ else sev
    return lab, text, f"{n} finding{'s' if n != 1 else ''}"


def filter_text_of(f):
    parts = [f["id"]]
    for r in f.get("rules", []):
        parts += [r.get("rule_id", ""), r.get("object_path", ""), r.get("object_use", "")]
    return " ".join(p for p in parts if p).lower()


def matches_contains(f, text):
    if not text:
        return True
    return text.lower() in filter_text_of(f)


def visible_findings(findings, category="all", pair="all", contains=""):
    out = []
    for f in findings:
        if category != "all":
            cats = f.get("change_types") or [f["category"]]
            if category not in cats and category != f["category"]:
                continue
        if pair != "all" and f.get("pair") != pair:
            continue
        if not matches_contains(f, contains):
            continue
        out.append(f)
    return out


def chip_counts(findings, pair="all", contains=""):
    base = visible_findings(findings, "all", pair, contains)
    counts = {"all": len(base)}
    for c in CHIP_ORDER + ITER_CHIPS:
        counts[c] = sum(1 for f in base if f["category"] == c)
    return counts


def pair_counts(findings):
    out = {k: 0 for k in PAIR_KEYS}
    for f in findings:
        out[f.get("pair")] = out.get(f.get("pair"), 0) + 1
    return out


def severity_counts(findings):
    out = {"error": 0, "warning": 0, "info": 0}
    for f in findings:
        out[f["severity"]] = out.get(f["severity"], 0) + 1
    return out


def verdict_state(state, mode, doc=None, problems=None, stopped=None):
    """Return (status_line, headline, summary, color_key). HANDOFF section 5 precedence."""
    if problems:
        n = len(problems)
        return (f"Fix or replace the file{'s' if n != 1 else ''} marked Can't use.", "Evaluation did not run",
                "No results were produced, so there is nothing to export. Nothing was skipped silently.", "couldnt")
    if state == "running":
        return ("Evaluating. You can stop at any time; nothing is written until you export.", "Evaluating…", "", "ink")
    if state == "stopped" and doc is None:
        k, n = stopped.get("done", 0), stopped.get("total", 0)
        unit = "issue" if mode == "iterations" else "layer"
        word = f"{unit} pair" if n == 1 else f"{unit} pairs"
        again = ("Select Compare to run again." if mode == "iterations"
                 else "Select Evaluate to run again.")
        return (f"Stopped by you after {stopped.get('elapsed', '0.0 s')}. {k} of {n} {word} finished; partial results are not kept.",
                "Stopped · partial results not kept", again, "amber")
    if doc is None:
        return ("", "", "", "ink")
    run = doc["run"]
    fs = doc["findings"]
    if stopped:
        unit = "issue" if mode == "iterations" else "layer"
        return (f"Stopped by you after {stopped['elapsed']}. Partial results: {stopped['done']} of {stopped['total']} {unit} pairs finished.",
                "Stopped · partial results",
                f"{len(fs)} findings from {stopped['done']} completed pairs", "amber")
    sev = severity_counts(fs)
    if mode == "iterations":
        if not fs:
            return (f"Done in {run.get('duration_s', 0)} s.", "No rule differences", "", "ink")
        status = f"Done in {run.get('duration_s', 0)} s."
        summary = f"{len(fs)} changed rules"
        if sev["error"]:
            n = sev["error"]
            return (status, f"{n} error{'s' if n != 1 else ''} to resolve", summary, "conflict")
        return (status, session_category(fs), summary, "ink")
    rules = run.get("_rules_compared")
    k = len(run["layers"])
    parts = []
    if rules is not None:
        parts.append(f"{rules} rules compared across {k} layers")
    parts.append(f"{len(fs)} findings")
    parts.append(f"{run.get('aligned_or_single', 0)} aligned or in one layer only")
    summary = " · ".join(parts)
    status = f"Done in {run.get('duration_s', 0)} s."
    if sev["error"]:
        return (status, f"{sev['error']} error{'s' if sev['error'] != 1 else ''} to resolve", summary, "conflict")
    if sev["info"] and not sev["warning"]:
        summary += ". Narrowing findings are listed for review."
    return (status, session_category(fs), summary, "ink")


# Log-panel scrollbars. Nominal width stays put; hover eases toward a wider thumb.
SB_HOVER_MS = 160.0
SB_GROW = 2.5


def scrollbar_ease(u):
    """Ease-out for the thumb width. u is 0..1 of the hover transition."""
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    t = 1.0 - u
    return 1.0 - t * t * t


def scrollbar_width(nominal, amount, grow=SB_GROW):
    """Pixel width at hover amount 0..1. The right edge stays fixed; this only grows left."""
    nominal = float(nominal)
    if nominal <= 0.0:
        return 0.0
    if amount <= 0.0:
        return nominal
    if amount >= 1.0:
        amount = 1.0
    return nominal + nominal * (float(grow) - 1.0) * amount


def thumb_scroll(pointer_y, grab, track_top, track_h, thumb_h, max_scroll):
    """Scroll offset when the thumb is dragged. Track top is 0, track bottom is max_scroll."""
    if max_scroll <= 0:
        return 0.0
    span = max(1.0, float(track_h) - float(thumb_h))
    travel = float(pointer_y) - float(grab) - float(track_top)
    if travel < 0.0:
        travel = 0.0
    elif travel > span:
        travel = span
    return travel / span * float(max_scroll)
