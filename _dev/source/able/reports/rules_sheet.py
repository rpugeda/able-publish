"""Reader-friendly HTML of the BREX rules loaded for a Layers run.

One tab per layer pair (Layer 1 with Layer 2, Layer 1 with Layer 3, Layer 2 with Layer 3).
On each tab the two rules sit side by side. Sections follow the sheet order, not the
severity order used by the comparison report. The only line citation is the line where
the structureObjectRule starts. Excerpts are not written.

The sheet, type, and PDF button come from the evaluation report stylesheet. This file
does not change that report. On screen the rules left header uses the black banner,
tracked cyan eyebrow, white title, and cyan values. Print and PDF use a
printer-friendly light header to conserve ink. Pair names in the header are links
to the matching pair section, including in the printed PDF.
"""
import html

from .common import CAT_LABEL, export_name, generated_text, session_border_class

RULES_TITLE = "ABLE  |  Current Layering Integrity Tableau"
RULES_EYEBROW = "BREX Layering Assessment Report"

E = html.escape

SECTION_ORDER = ("duplicate", "overlap", "conflict", "loosening", "widening", "hardening", "narrowing")
TAB_ORDER = ("L1-L2", "L1-L3", "L2-L3")
LAYER_NAME = {"L1": "Layer 1", "L2": "Layer 2", "L3": "Layer 3"}

# Paired-rules left header on screen follows the black evaluation banner:
# tracked cyan eyebrow, white title, white labels, and cyan values.
# Pair links sit in the header and stay in the printed PDF.
# Print and PDF drop the black fill and use a light, ink-conserving header.
_CSS = """
body.rules-report header.top{background:#000000;color:#FFFFFF;border-left:0;padding:16px 22px;font-family:'Segoe UI',SegoeUI,Calibri,Arial,sans-serif}
body.rules-report header.top .eyebrow{color:#0093F5;letter-spacing:5.5px;font-size:18px;font-weight:600;line-height:1;font-family:'Segoe UI',SegoeUI,Arial,sans-serif;text-transform:uppercase}
body.rules-report header.top h1{white-space:pre-wrap;font-size:24pt;margin:calc(16px * 4 / 7) 0 calc(20px * 4 / 7);color:#FFFFFF;font-weight:700;line-height:1;font-family:'Segoe UI',SegoeUI,Arial,sans-serif}
body.rules-report header.top .meta{color:#FFFFFF;font-size:18px;line-height:1.25;font-weight:600;font-family:'Segoe UI',SegoeUI,Arial,sans-serif}
body.rules-report header.top .meta + .meta{margin-top:3px}
body.rules-report header.top .meta .k{color:#FFFFFF;font-weight:600}
body.rules-report header.top .meta .v{color:#00CCFF;font-weight:600}
body.rules-report header.top .meta .sep{font-size:1em;font-weight:400;line-height:1;padding:0 0.2em;vertical-align:baseline;color:#FFFFFF}
header.top .result .lbl{font-size:calc(11px + 1pt)}
header.top .result .word{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:calc(40px + 1pt)}
header.top .result .counts{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:calc(15px + 5pt)}
body.rules-report header.top button.pdf{font-size:calc(12.5px + 1pt);color:#FFFFFF;border-color:#94A3B8;background:transparent}
body.rules-report header.top button.pdf:hover{background:#1E293B;border-color:#FFFFFF;color:#FFFFFF}
header.top .r-rules{color:#CCFBF1;font-family:Outfit,'Segoe UI',Arial,sans-serif}
header.top .r-rules .lbl{font-family:'Geist Mono',Consolas,'Courier New',monospace;font-weight:600;letter-spacing:0.14em;color:#E08A52;opacity:1}
header.top .r-rules .word{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-weight:600;color:#FFFFFF}
.bar{justify-content:flex-end}
.pair-jumps{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:8px}
.pair-jumps>input{position:absolute;opacity:0;width:1px;height:1px}
body.rules-report a.pair-jump{display:inline-block;font:600 calc(9pt + 1pt)/1.2 Calibri,Carlito,'Segoe UI','Liberation Sans',Geist,Arial,sans-serif;color:#E0F2FE;background:transparent;border:1px solid #38BDF8;border-radius:6px;padding:5px 12px;text-decoration:none;cursor:pointer}
body.rules-report a.pair-jump:hover{background:#1A8CFF;border-color:#1A8CFF;color:#FFFFFF}
.pair-jumps>input:focus+a.pair-jump{outline:2px solid #0EA5E9;outline-offset:2px}
body.rules-report:has(#tab-L1-L2:checked) a.pair-jump[href="#panel-L1-L2"],body.rules-report:has(#tab-L1-L3:checked) a.pair-jump[href="#panel-L1-L3"],body.rules-report:has(#tab-L2-L3:checked) a.pair-jump[href="#panel-L2-L3"]{background:#1A8CFF;border-color:#1A8CFF;color:#FFFFFF}
#rules-detail .pair-panel{display:none}
.pair-print{display:none}
.scope,.silent{margin:0 0 8px;color:#475569}
table.rules-pair{table-layout:fixed;width:100%;margin-top:8px}
table.rules-pair col.lab{width:7.5em}
table.rules-pair th,table.rules-pair thead th{color:#0F172A;font-weight:700}
.empty{color:#64748B}
@media print{
  body.rules-report header.top{background:#fff;color:#111827;border:1px solid #cbd5e1;border-left:5px solid #0284c7;border-radius:4px;padding:8px 12px}
  body.rules-report header.top h1{font-size:19pt;margin:2px 0 6px;color:#111827}
  body.rules-report header.top .eyebrow{color:#0369a1;font-size:8pt;letter-spacing:1px}
  body.rules-report header.top .meta{color:#334155;font-size:8.5pt;line-height:1.35}
  body.rules-report header.top .meta .k{color:#0f172a}
  body.rules-report header.top .meta .v{color:#0369a1}
  body.rules-report header.top .meta .sep{color:#0f172a;font-size:1em}
  header.top .result .lbl{font-size:8pt}
  header.top .result .word{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:21pt}
  body.gui-light header.top .r-rules .word{color:#F1EFEE}
  body.gui-dark header.top .r-rules .word{color:#1A253D}
  header.top .result .counts{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:13.5pt}
  header.top .r-rules .lbl{color:#E08A52}
  body.rules-report a.pair-jump{color:#0f172a;background:#fff;border-color:#0284c7;font-size:10pt}
  body.rules-report a.pair-jump:hover,body.rules-report:has(#tab-L1-L2:checked) a.pair-jump[href="#panel-L1-L2"],body.rules-report:has(#tab-L1-L3:checked) a.pair-jump[href="#panel-L1-L3"],body.rules-report:has(#tab-L2-L3:checked) a.pair-jump[href="#panel-L2-L3"]{background:#e0f2fe;border-color:#0284c7;color:#0f172a}
  #rules-detail .pair-panel{display:block !important}
  .pair-print{display:block}
  details:not([open]) > :not(summary){display:block !important}
}
"""

_RULES_SCRIPT = (
    '<script>(function(){var root=document.getElementById("rules-detail");if(!root)return;'
    'function setOpen(v){root.querySelectorAll("details").forEach(function(d){d.open=v;});}'
    'var expand=document.getElementById("expand-rules");'
    'var collapse=document.getElementById("collapse-rules");'
    'if(expand)expand.addEventListener("click",function(){setOpen(true);});'
    'if(collapse)collapse.addEventListener("click",function(){setOpen(false);});'
    'window.addEventListener("beforeprint",function(){root.querySelectorAll("details").forEach(function(d){'
    'd.setAttribute("data-was-open",d.open?"1":"0");d.open=true;});});'
    'window.addEventListener("afterprint",function(){root.querySelectorAll("details").forEach(function(d){'
    'd.open=d.getAttribute("data-was-open")==="1";});});'
    'function showPair(hash){if(!hash||hash.indexOf("#panel-")!==0)return;'
    'var tab=document.getElementById("tab-"+hash.slice(7));if(tab)tab.checked=true;}'
    'document.querySelectorAll("a.pair-jump").forEach(function(a){'
    'a.addEventListener("click",function(){showPair(a.getAttribute("href"));});});'
    'showPair(location.hash);'
    'window.addEventListener("hashchange",function(){showPair(location.hash);});'
    '})();</script>'
)


def rules_sheet_name(doc, stamp=None):
    """Analytic-BREX-Layer-Evaluator_<scope>_<yyyymmddThhmm>.rules.html"""
    return export_name(doc, stamp=stamp, ext="rules.html")


def rules_xlsx_name(doc, stamp=None):
    """Same stamp as the HTML, with the evaluation workbook extension."""
    return export_name(doc, stamp=stamp, ext="rules.xlsx")


def _ordered_findings(findings):
    """Pair order, then the sheet category order. Ties keep the engine order."""
    pair_rank = {pair: i for i, pair in enumerate(TAB_ORDER)}
    cat_rank = {cat: i for i, cat in enumerate(SECTION_ORDER)}
    indexed = list(enumerate(findings or []))
    indexed.sort(key=lambda item: (
        pair_rank.get(item[1].get("pair"), len(TAB_ORDER)),
        cat_rank.get(item[1].get("category"), len(SECTION_ORDER)),
        item[0],
    ))
    return [finding for _, finding in indexed]


def rules_workbook_bytes(doc, layer_objs=None):
    """Rules-button workbook (Summary, Findings, COA, Rules, Run) from template_able2.xlsx.

    Findings follow the HTML order. The on-screen document is not reordered.
    """
    from .xlsx_report import RULES_LAYOUT, rules_template_path, xlsx_bytes
    ordered = dict(doc)
    ordered["findings"] = _ordered_findings(doc.get("findings") or [])
    return xlsx_bytes(ordered, layer_objs=layer_objs, template=rules_template_path(), layout=RULES_LAYOUT)


def _loaded(doc):
    names = []
    for layer in (doc.get("run") or {}).get("layers") or []:
        name = layer.get("layer")
        if name in LAYER_NAME and name not in names:
            names.append(name)
    return names


def _pair_label(pair):
    a, b = pair.split("-")
    return f"{LAYER_NAME[a]} and {LAYER_NAME[b]}"


def _values(rule):
    vals = rule.get("object_value") or []
    return " · ".join(str(v) for v in vals) if vals else "any value"


def _tailoring(rule):
    vals = [str(v) for v in (rule.get("value_tailoring") or []) if v]
    return " · ".join(vals)


# One row per field, one column per compared layer, so every pair lines up the same way.
_FIELDS = (
    ("issue", lambda rule: rule.get("brex_issue") or "", True),
    ("rule id", lambda rule: rule.get("rule_id") or "", True),
    ("objectPath", lambda rule: rule.get("object_path") or "", True),
    ("flag", lambda rule: str(rule.get("allowed_object_flag") or ""), True),
    ("objectValue", _values, True),
    ("valueTailoring", _tailoring, True),
    ("objectUse", lambda rule: rule.get("object_use") or "", False),
    ("Line", lambda rule: f"Line {rule.get('source_line')}" if rule.get("source_line") not in (None, "") else "", True),
)


def _finding_table(f):
    rules = list(f.get("rules") or [])
    notes = []
    if f.get("category") == "conflict":
        scope = f.get("conflict_scope") or "full"
        notes.append(f'<p class="scope">Conflict · {E(scope)}</p>')
    if f.get("l2_silent"):
        notes.append('<p class="silent">Layer 2 silent on this rule</p>')
    heads = "".join(
        f"<th>{E(LAYER_NAME.get(rule.get('layer'), rule.get('layer') or ''))}</th>" for rule in rules
    )
    rows = []
    for label, getter, mono in _FIELDS:
        cls = ' class="m"' if mono else ""
        cells = "".join(f"<td{cls}>{E(getter(rule))}</td>" for rule in rules)
        rows.append(f'<tr><th scope="row">{E(label)}</th>{cells}</tr>')
    cols = '<colgroup><col class="lab">' + "<col>" * len(rules) + "</colgroup>"
    return (
        "".join(notes)
        + f'<table class="card rules-pair">{cols}<thead><tr><th></th>{heads}</tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table>'
    )


def _panel(pair, findings):
    buckets = {cat: [] for cat in SECTION_ORDER}
    for f in findings:
        cat = f.get("category")
        if cat in buckets:
            buckets[cat].append(f)
    parts = [f'<h2 class="pair-print">{E(_pair_label(pair))}</h2>']
    any_row = False
    for cat in SECTION_ORDER:
        rows = buckets[cat]
        if not rows:
            continue
        any_row = True
        body = "".join(_finding_table(f) for f in rows)
        parts.append(
            f'<details><summary>{E(CAT_LABEL[cat])} · {len(rows)}</summary>{body}</details>'
        )
    if not any_row:
        parts.append('<p class="empty">No paired rules.</p>')
    return "".join(parts)


def _header(doc, loaded, missing, paired, jumps):
    run = doc.get("run") or {}
    from .html_report import _eval_sep
    if loaded:
        layer_text = _eval_sep().join(f'<span class="v">{E(LAYER_NAME[n])}</span>' for n in loaded)
    else:
        layer_text = '<span class="v">None</span>'
    missing_html = ""
    if missing:
        note = "; ".join(f"{name} is not loaded." for name in missing)
        missing_html = f'<div class="meta"><span class="k">Not loaded</span> {E(note)}</div>'
    band = session_border_class(doc.get("findings"))
    return (
        '<header class="top"><div class="id"><div class="eyebrow">' + E(RULES_EYEBROW) + '</div>'
        f'<h1>{E(RULES_TITLE)}</h1>'
        f'<div class="meta"><span class="k">Generated</span> <span class="v">{E(generated_text(run))}</span></div>'
        f'<div class="meta"><span class="k">Layers</span> {layer_text}</div>'
        f'{missing_html}'
        '<div class="actions"><button type="button" class="pdf" '
        'title="Print to PDF at tabloid landscape, 17 in by 11 in, and save beside this HTML file.">PDF</button></div>'
        f'{jumps}'
        '</div>'
        f'<div class="result r-rules {band}" role="status" aria-label="Paired rules">'
        '<div class="lbl">Paired rules</div>'
        f'<div class="word">{paired}</div>'
        '<div class="counts"><span>Loaded pairs</span></div></div></header>'
    )


def build_rules_html(doc, pdf_post=None, pdf_token=None, theme="light"):
    """Self-contained HTML. Categories start closed. Print and PDF show every pair, expanded."""
    from .html_report import CSS, _font_css, _gui_theme, _pdf_script, _run_parts
    loaded = _loaded(doc)
    present = set(loaded)
    missing = [LAYER_NAME[n] for n in ("L1", "L2", "L3") if n not in present]
    by_pair = {pair: [] for pair in TAB_ORDER}
    for f in doc.get("findings") or []:
        pair = f.get("pair")
        if pair in by_pair:
            by_pair[pair].append(f)
    tabs = [pair for pair in TAB_ORDER if set(pair.split("-")) <= present]
    controls = []
    panels = []
    show = ["#rules-detail .pair-panel{display:none}"]
    for i, pair in enumerate(tabs):
        count = len(by_pair[pair])
        checked = " checked" if i == 0 else ""
        controls.append(
            f'<input type="radio" name="pair" id="tab-{pair}" tabindex="-1"{checked}>'
            f'<a class="pair-jump" href="#panel-{pair}">{E(_pair_label(pair))} ({count})</a>'
        )
        panels.append(f'<section class="pair-panel" id="panel-{pair}">{_panel(pair, by_pair[pair])}</section>')
        show.append(f"body:has(#tab-{pair}:checked) #panel-{pair}{{display:block}}")
    paired = sum(len(by_pair[pair]) for pair in tabs)
    jumps = '<div class="pair-jumps">' + "".join(controls) + "</div>" if controls else ""
    bar = (
        '<div class="bar"><span class="detail-actions">'
        '<button type="button" id="expand-rules" class="expand">Expand</button>'
        '<button type="button" id="collapse-rules" class="collapse">Collapse</button>'
        "</span></div>"
    )
    body = (
        _header(doc, loaded, missing, paired, jumps)
        + bar
        + f'<div id="rules-detail">{"".join(panels)}</div>'
        + "\n".join(_run_parts(doc, (doc.get("run") or {}).get("mode", "layers")))
    )
    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"/>\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1"/>\n'
        f"<title>{E(RULES_TITLE)}</title>\n<style>\n{_font_css()}\n{CSS}\n{_CSS}\n{''.join(show)}\n"
        "</style></head><body class=\"gui-" + _gui_theme(theme) + " session-sheet rules-report\"><div class=\"wrap\">\n"
        f"{body}\n{_RULES_SCRIPT}\n{_pdf_script(pdf_post, pdf_token)}\n</div></body></html>"
    )
