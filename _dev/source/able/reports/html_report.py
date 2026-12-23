"""HTML report writer: a comparison report and a findings report, fonts embedded, verdict tiles,
category tables, finding detail, and the run record. The sheet is 17 in wide by 11 in tall
(tabloid landscape). Print CSS sits at the top level so the print dialog and PDF use that size.

LOCKED TEMPLATE. The page size, the column shares, and the BREX compared / Finding detail /
Expand / Collapse / PDF controls are the report contract. tests/test_app.py
test_html_spacing_tabloid_and_detail_controls rejects a drift.
"""
import base64
import difflib
import html
import json
import os
import sys

from .common import (APP, APP_VERSION, DIRECTION, DISPLAY_LABEL, LAYER_ROLE, MEANING, SESSION_COMPLIANCE,
                     SESSION_WORD_CLASS, TILES, TILE_LABEL, category_key, export_name, generated_text, layer_word,
                     recommended_coa, run_record_rows, session_border_class, session_category, severity_counts,
                     short_hash, tile_counts)
from .glyphs import glyph_key, svg

E = html.escape

LIGHT = dict(bg="#F8FAFC", surface="#FFFFFF", ink="#0F172A", muted="#475569", quiet="#64748B", line="#E2E8F0",
             primary="#1E3A5F", mono="#334155", conflict="#D3122F", conflict_tint="#FBD9DF", conflict_ink="#7A0E1F",
             loosening="#9A3412", widening="#1E5A8A", hardening="#0F766E", narrowing="#065F46", overlap="#475569",
             duplicate="#475569", rec="#065F46", diff_del_bg="#EEF2F6", diff_del_ink="#475569", diff_ins_bg="#E6F4F2",
             diff_ins_ink="#0F5F59")
ITER_COLOR = {"added": "#0F766E", "removed": "#475569", "tightened": "#1E3A5F", "relaxed": "#9A3412",
              "moved": "#1E3A5F"}


def cat_color(key):
    base = "conflict" if key.startswith("conflict") else key
    return LIGHT.get(base) or ITER_COLOR.get(base, LIGHT["overlap"])


def _font_dirs():
    """Folders searched for the Geist faces: next to the frozen exe, the one-file bundle, then the source tree."""
    dirs = []
    if getattr(sys, "frozen", False):
        dirs.append(os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "fonts"))
        meipass = getattr(sys, "_MEIPASS", "")
        if meipass:
            dirs.append(os.path.join(meipass, "fonts"))
    here = os.path.dirname(os.path.abspath(__file__))
    dirs.append(os.path.join(os.path.dirname(os.path.dirname(here)), "fonts"))
    return dirs


def _font_css():
    out = []
    for fam, fn, style in (("Geist", "Geist-Variable.ttf", "normal"), ("Geist", "Geist-Italic-Variable.ttf", "italic"),
                           ("Geist Mono", "GeistMono-Variable.ttf", "normal"),
                           ("Geist Mono", "GeistMono-Italic-Variable.ttf", "italic"),
                           ("Outfit", "Outfit-Variable.ttf", "normal")):
        p = next((q for q in (os.path.join(d, fn) for d in _font_dirs()) if os.path.exists(q)), None)
        if p:
            with open(p, "rb") as fh:
                b = base64.b64encode(fh.read()).decode("ascii")
            out.append(f"@font-face{{font-family:'{fam}';font-style:{style};font-weight:100 900;"
                       f"src:url(data:font/ttf;base64,{b}) format('truetype')}}")
    return "\n".join(out)


CSS = """
*{box-sizing:border-box}
body{margin:0;padding:1in 0.33in;background:#F8FAFC;color:#0F172A;font:400 9pt/1.45 Geist,'Segoe UI',Arial,sans-serif;font-variant-numeric:tabular-nums}
/* Screen margins are 1in top and bottom and 0.33in left and right.
   The wrap stays the 16in sheet width. On screen the page launches at 90% zoom. */
.wrap{width:16in;margin:0;padding:0}
@media screen{body{zoom:0.9}}
.mono,code,pre,.m{font-family:'Geist Mono',Consolas,'Courier New',monospace}
/* Header follows the S1KV report: dark bar, sky accent, meta lines, result card, PDF control. */
header.top{background:#0B0F14;color:#F1F5F9;padding:16px 22px;border-left:6px solid #0EA5E9;margin:0 0 14px;display:flex;align-items:stretch;gap:24px;flex-wrap:wrap;row-gap:12px;font-family:Calibri,Carlito,'Segoe UI','Liberation Sans',Geist,Arial,sans-serif}
header.top .id{flex:1 1 560px;min-width:0}
header.top .eyebrow{color:#38BDF8;letter-spacing:2px;font-size:12px;text-transform:uppercase;font-weight:600;font-family:inherit}
header.top h1{font-size:24px;margin:2px 0 6px;color:#F8FAFC;font-weight:700;line-height:1.15;font-family:inherit}
header.top .meta{color:#94A3B8;font-size:13px;line-height:1.5;text-align:left;max-width:none;overflow-wrap:anywhere}
header.top .meta b{color:#CBD5E1;font-weight:600}
header.top .meta .sep{font-size:2.15em;font-weight:800;line-height:1;padding:0 0.28em;vertical-align:-0.08em;color:#E2E8F0}
header.top .actions{margin-top:8px}
header.top .result{position:relative;flex:0 0 auto;min-width:270px;max-width:380px;border-radius:8px;padding:10px 18px 12px;text-align:right;display:flex;flex-direction:column;justify-content:center;border:2px solid transparent}
header.top .result .lbl{font-size:11px;letter-spacing:2px;text-transform:uppercase;opacity:.85;font-weight:600}
header.top .result .word{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:calc(15px + 4pt);line-height:1.35;font-weight:400;letter-spacing:0;margin:2px 0 4px;white-space:normal}
header.top .result .word b,header.top .result .counts b{font-weight:700}
header.top .result .counts{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:calc(15px + 2pt);line-height:1.35;font-weight:400}
header.top .result .counts span{white-space:nowrap}
header.top .result .compliance{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:40px;line-height:1.05;font-weight:700;font-style:normal;letter-spacing:1px;margin:2px 0 4px;white-space:nowrap}
header.top .r-pass{background:#0B3B36;border-color:#14B8A6;color:#CCFBF1}
header.top .r-fail{background:#3B0D10;border-color:#EF4444;color:#FEE2E2}
header.top .r-review{background:#1E1B4B;border-color:#818CF8;color:#E0E7FF}
/* Session result card: line 1 is dark-mode Evaluate orange. Line 2 is the compliance result.
   Fractured and Fragmented keep the red posture word. Findings count is green, errors and
   warnings are yellow, and the aligned line is light green. */
header.top .r-pass,header.top .r-fail,header.top .r-review{font-family:Geist,'Segoe UI',Arial,sans-serif}
header.top .r-pass .lbl,header.top .r-fail .lbl,header.top .r-review .lbl{font-family:'Geist Mono',Consolas,'Courier New',monospace;font-weight:600;letter-spacing:0.14em;color:#E08A52;opacity:1}
header.top .r-pass .word,header.top .r-fail .word,header.top .r-review .word{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-weight:400}
header.top .r-pass .compliance,header.top .r-fail .compliance,header.top .r-review .compliance{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-weight:600;font-style:normal}
header.top .r-pass .word{color:#FFFFFF}
header.top .r-fail .word,header.top .r-review .word{color:#F41D25}
header.top .result .n-find{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-weight:400;color:#21AC4B}
header.top .result .n-sev{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-weight:400;color:#FFCF0E}
header.top .result .n-aligned{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-weight:400;color:#BCEF1E}
/* Session result block: background is the opposite of the GUI mode.
   Except the session category word, text is white on the dark block and black on the light block.
   Line 1 stays dark-mode Evaluate orange. Line 2 is the upright Evaluation Session Result.
   Line 3 uses Outfit at the line 3 size. Lines 4, 5, and 6 are 2pt smaller than line 3.
   Lines 2 and 3 use a light-to-dark gradient of the assigned result color, from the
   bottom right of the conformance posture line to the top left of the evaluation result.
   Conformance Posture, findings, errors, warnings, and aligned or single-layer are bold.
   The count values stay regular. The border is 2pt and follows the Evaluation Session Result. */
body.gui-light header.top .result,body.gui-dark header.top .result{border:2pt solid transparent;background-origin:border-box;background-clip:padding-box,border-box}
body.gui-light header.top .result{background-color:#101820;background-image:linear-gradient(#101820,#101820),var(--result-border);color:#FFFFFF}
body.gui-light header.top .result .compliance,body.gui-light header.top .result .counts,body.gui-light header.top .result .n-find,body.gui-light header.top .result .n-sev,body.gui-light header.top .result .n-aligned,body.gui-light header.top .r-rules .word,body.gui-light header.top .r-rules .counts{color:#FFFFFF}
body.gui-light header.top .r-pass .word{color:#F1EFEE}
body.gui-light header.top .r-fail .word,body.gui-light header.top .r-review .word{color:#F16D80}
body.gui-light header.top .r-pass .compliance{color:#F1EFEE}
body.gui-light header.top .r-fail .compliance,body.gui-light header.top .r-review .compliance{color:#F16D80}
body.gui-dark header.top .result{background-color:#F7F4EF;background-image:linear-gradient(#F7F4EF,#F7F4EF),var(--result-border);color:#000000}
body.gui-dark header.top .result .compliance,body.gui-dark header.top .result .counts,body.gui-dark header.top .result .n-find,body.gui-dark header.top .result .n-sev,body.gui-dark header.top .result .n-aligned,body.gui-dark header.top .r-rules .word,body.gui-dark header.top .r-rules .counts{color:#000000}
body.gui-dark header.top .r-pass .word{color:#1A253D}
body.gui-dark header.top .r-fail .word,body.gui-dark header.top .r-review .word{color:#D3122F}
body.gui-dark header.top .r-pass .compliance{color:#1A253D}
body.gui-dark header.top .r-fail .compliance,body.gui-dark header.top .r-review .compliance{color:#D3122F}
body.gui-light header.top .result .lbl,body.gui-dark header.top .result .lbl,body.gui-light header.top .r-rules .lbl,body.gui-dark header.top .r-rules .lbl{color:#E08A52}
/* Lines 2 and 3: light at the bottom right of the posture line, dark at the top left of the evaluation result. */
header.top .result .result-lines{background-image:linear-gradient(to top left,var(--result-grad-light),var(--result-grad-dark));-webkit-background-clip:text;background-clip:text;-webkit-print-color-adjust:exact;print-color-adjust:exact}
body.gui-light header.top .r-pass .result-lines{--result-grad-light:#F7F6F6;--result-grad-dark:#9D9B9B}
body.gui-light header.top .r-fail .result-lines,body.gui-light header.top .r-review .result-lines{--result-grad-light:#F7AFB9;--result-grad-dark:#CD5D6D}
body.gui-dark header.top .r-pass .result-lines{--result-grad-light:#535C6E;--result-grad-dark:#111828}
body.gui-dark header.top .r-fail .result-lines,body.gui-dark header.top .r-review .result-lines{--result-grad-light:#D3122F;--result-grad-dark:#940D21}
body.gui-light header.top .result .result-lines .compliance,body.gui-light header.top .result .result-lines .word,body.gui-light header.top .result .result-lines .word b,body.gui-dark header.top .result .result-lines .compliance,body.gui-dark header.top .result .result-lines .word,body.gui-dark header.top .result .result-lines .word b{color:transparent;-webkit-text-fill-color:transparent;font-style:normal}
/* Result borders follow Optimal, Compliant, or Non-Compliant. The stops are feathered.
   Optimal beams with a light-blue edge, a blue band, white and silver hints, and gold rays.
   Compliant is mostly vibrant light green, with a reddish-burnt-brown feather.
   Non-Compliant is bright red with maroon and a small black accent, and the path is broken. */
header.top .result.rb-optimal{box-shadow:0 0 0 1px rgba(255,255,255,.45),0 0 12px 2px rgba(126,200,240,.95),0 0 26px 7px rgba(246,196,69,.62)}
header.top .result.rb-noncompliant{background-clip:padding-box,padding-box}
body.gui-light header.top .result.rb-noncompliant{background-image:linear-gradient(#101820,#101820)}
body.gui-dark header.top .result.rb-noncompliant{background-image:linear-gradient(#F7F4EF,#F7F4EF)}
header.top .result.rb-noncompliant::before{content:"";position:absolute;inset:-2pt;border:2pt solid transparent;border-image:var(--result-border) 1;pointer-events:none;-webkit-mask-image:conic-gradient(from 18deg,#000 0 24deg,transparent 24deg 31deg,#000 31deg 63deg,transparent 63deg 69deg,#000 69deg 108deg,transparent 108deg 117deg,#000 117deg 154deg,transparent 154deg 160deg,#000 160deg 201deg,transparent 201deg 209deg,#000 209deg 248deg,transparent 248deg 254deg,#000 254deg 297deg,transparent 297deg 306deg,#000 306deg 338deg,transparent 338deg 344deg,#000 344deg 360deg);mask-image:conic-gradient(from 18deg,#000 0 24deg,transparent 24deg 31deg,#000 31deg 63deg,transparent 63deg 69deg,#000 69deg 108deg,transparent 108deg 117deg,#000 117deg 154deg,transparent 154deg 160deg,#000 160deg 201deg,transparent 201deg 209deg,#000 209deg 248deg,transparent 248deg 254deg,#000 254deg 297deg,transparent 297deg 306deg,#000 306deg 338deg,transparent 338deg 344deg,#000 344deg 360deg)}
h2{font-size:9pt;margin:0 0 10px}
.bar{display:flex;align-items:center;justify-content:space-between;gap:16px;width:100%;margin:0 0 10px}
button.brex-home,a.brex-home,a.detail-jump{display:inline-block;font:600 9pt/1 Geist,'Segoe UI',Arial,sans-serif;color:#1E3A5F;background:#fff;border:1px solid #1E3A5F;border-radius:6px;padding:4px 12px;text-decoration:none}
button.brex-home{cursor:default}
a.brex-home,a.detail-jump{cursor:pointer}
button.pdf{display:inline-block;font:600 12.5px/1.2 Calibri,Carlito,'Segoe UI','Liberation Sans',Geist,Arial,sans-serif;color:#E0F2FE;background:transparent;border:1px solid #38BDF8;border-radius:6px;padding:5px 12px;cursor:pointer}
button.pdf:hover{background:#0EA5E9;border-color:#0EA5E9;color:#0B0F14}
table{border-collapse:collapse;width:100%;background:#fff;table-layout:auto}
thead{display:table-header-group}
tfoot{display:table-footer-group}
th{font-size:9pt;font-weight:700;color:#64748B;text-align:left;padding:8px 10px;border-bottom:1px solid #E2E8F0;vertical-align:bottom;overflow-wrap:break-word;hyphens:manual}
/* Table body is the Stronger-rule cell: Geist at 9pt, one size for the layer name and the sentence under it. */
td{padding:8px 10px;border-bottom:1px solid #EEF2F6;vertical-align:top;overflow-wrap:break-word;word-break:normal;hyphens:manual;font-family:Geist,'Segoe UI',Arial,sans-serif;font-size:9pt;font-weight:400;line-height:1.45;color:#1c2636}
td .m,td span,td b{font-family:Geist,'Segoe UI',Arial,sans-serif;font-size:9pt;font-weight:400}
td b{font-weight:700;color:#0F172A}
td .note{color:#334155}
.card{background:#fff;border:1px solid #E2E8F0;border-radius:8px}
.tiles{display:grid;grid-template-columns:repeat(4,1fr) minmax(180px,300px);gap:12px;margin-top:16px}
.tiles .grid{grid-column:1/5;display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.tile{background:#fff;border:1px solid #E2E8F0;border-radius:8px;padding:10px 14px;border-top:3px solid var(--tc)}
.tile .lab{font-weight:600;font-size:12px;overflow-wrap:anywhere}
.tile .n{font-size:26px;font-weight:600;margin:2px 0}
.tile .sev{color:#475569;font-size:11px}
.matrix td,.matrix th{text-align:center;padding:6px}
.legend{color:#475569;font-size:12px;margin-top:14px;line-height:1.7;overflow-wrap:anywhere}
.cath{display:flex;align-items:baseline;flex-wrap:wrap;gap:10px;margin:0 0 8px;font-size:9pt;font-weight:600}
.cath .sub{font-weight:400;color:#475569;font-size:9pt}
.nw{white-space:nowrap}
.rt{white-space:nowrap}
.rec{color:#065F46;font-weight:700;font-style:italic}
.rtag{display:inline-block;margin-left:6px;padding:0 6px;border:1px solid #065F46;border-radius:10px;color:#065F46;font-size:10px;font-style:normal}
details{background:#fff;border:1px solid #E2E8F0;border-radius:8px;margin:8px 0;padding:8px 14px}
details summary{cursor:pointer;font-weight:600;overflow-wrap:anywhere}
.sbs{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:8px}
.rule{border:1px solid #E2E8F0;border-radius:6px;padding:8px 10px;min-width:0}
.rule h4{margin:0 0 6px;font-size:12px;overflow-wrap:anywhere}
.kv{display:grid;grid-template-columns:110px minmax(0,1fr);gap:2px 8px;font-size:12px}
.kv .k{color:#64748B}
.kv span{min-width:0;overflow-wrap:anywhere;word-break:break-word}
pre{margin:6px 0;padding:8px;background:#F8FAFC;border:1px solid #EEF2F6;border-radius:6px;font-size:11px;white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;overflow:auto}
pre .focus{font-weight:700}
.del{background:#EEF2F6;color:#475569;text-decoration:line-through}
.ins{background:#E6F4F2;color:#0F5F59;text-decoration:underline}
.mk{margin:4px 0 8px 0}
.mk .h{font-size:11px;color:#475569;overflow-wrap:anywhere}
.fix{margin-top:4px;overflow-wrap:anywhere}
.report-section{margin:0 0 8px}
table.sheet{width:100%;border-collapse:collapse;background:transparent;margin:0}
table.sheet > thead > tr > td,table.sheet > tbody > tr > td{padding:0;border:0;background:transparent}
.finding-pages{margin-top:0}
.finding-pages h2.detail-head{margin-top:18px}
h2.detail-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.detail-actions{display:flex;align-items:center;gap:8px;margin-left:auto}
.detail-actions button{font:600 9pt/1 Geist,'Segoe UI',Arial,sans-serif;background:#fff;border-radius:6px;padding:4px 12px;cursor:pointer}
.detail-actions .expand{border:1px solid #1E3A5F;color:#1E3A5F}
.detail-actions .collapse{border:1px solid #065F46;color:#065F46}
table.findings,table.rules-spaced{table-layout:fixed;width:100%}
table.findings{min-width:16in}
table.findings col.finding{width:11%}
table.findings col.pair{width:9%}
table.findings col.object{width:20%}
table.findings col.governing{width:13%}
table.findings col.stronger{width:14%}
table.findings col.summary{width:16%}
table.findings col.coa{width:17%}
table.findings td.id,table.findings td.pair{white-space:nowrap}
table.rules-spaced col.layer{width:8%}
table.rules-spaced col.rule{width:12%}
table.rules-spaced col.context{width:14%}
table.rules-spaced col.path{width:28%}
table.rules-spaced col.flag{width:6%}
table.rules-spaced col.value{width:16%}
table.rules-spaced col.line{width:6%}
table.rules-spaced col.status{width:10%}
/* Identity row: fixed shares so a DMC, issue, or hash keeps its width and marking wraps. */
table.layers{table-layout:fixed;width:100%;min-width:16in}
table.layers col.layer{width:16%}
table.layers col.dmc{width:26%}
table.layers col.issue{width:8%}
table.layers col.issued{width:10%}
table.layers col.rules{width:14%}
table.layers col.marking{width:14%}
table.layers col.hash{width:12%}
table.layers th,table.layers td{padding:10px 12px;line-height:1.45}
table.layers td.code,table.layers td.issue,table.layers td.issued,table.layers td.rules,table.layers td.hash{white-space:nowrap}
table.findings th,table.findings td,table.rules-spaced th,table.rules-spaced td{word-break:normal;overflow-wrap:break-word;hyphens:manual;padding:10px 12px;line-height:1.45}
table.findings td.path,table.findings td.path .m,table.rules-spaced td.path,table.rules-spaced td.path .m{overflow-wrap:anywhere}
footer{margin-top:32px;border-top:1px solid #E2E8F0;padding-top:10px;color:#475569;font-size:11px;display:flex;justify-content:space-between;gap:12px;overflow-wrap:anywhere}
/* 17in wide by 11in tall: tabloid landscape. Top-level so the print dialog and PDF use it. */
@page{size:17in 11in;margin:0.5in}
@media print{
  html,body{background:#fff;color:#0F172A;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body{padding:0}
  .wrap{width:auto;max-width:none;margin:0;padding:0}
  header.top{background:#fff;color:#111827;border:1px solid #cbd5e1;border-left:5px solid #0284c7;border-radius:4px;padding:8px 12px}
  header.top h1{font-size:15pt;color:#111827}
  header.top .eyebrow{color:#0369a1;font-size:7pt}
  header.top .meta{color:#334155;font-size:7.5pt}
  header.top .meta b{color:#0f172a}
  header.top .meta .sep{color:#0f172a}
  body.session-sheet .wrap > .report-section{break-before:auto;page-break-before:auto}
  body.session-sheet .tiles{display:grid;grid-template-columns:repeat(4,1fr) minmax(180px,300px);gap:8px;margin-top:8px}
  body.session-sheet .tiles .grid{grid-column:1/5;display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
  header.top .result{max-width:280px;padding:6px 12px 8px;border-width:2pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  header.top .result.rb-noncompliant::before{inset:-2pt;padding:2pt;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body.gui-light header.top .result{background-color:#101820;background-image:linear-gradient(#101820,#101820),var(--result-border);color:#FFFFFF}
  body.gui-dark header.top .result{background-color:#F7F4EF;background-image:linear-gradient(#F7F4EF,#F7F4EF),var(--result-border);color:#000000}
  header.top .result .lbl{font-size:7pt;color:#E08A52}
  header.top .result .word{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:12.5pt;font-weight:400}
  header.top .result .counts{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:10.5pt;font-weight:400}
  header.top .result .compliance{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-size:20pt;font-style:normal}
  header.top .r-pass .compliance,header.top .r-fail .compliance,header.top .r-review .compliance{font-family:Outfit,'Segoe UI',Arial,sans-serif;font-weight:600;font-style:normal}
  body.gui-light header.top .result.rb-noncompliant{background-image:linear-gradient(#101820,#101820)}
  body.gui-dark header.top .result.rb-noncompliant{background-image:linear-gradient(#F7F4EF,#F7F4EF)}
  body.gui-light header.top .result .compliance,body.gui-light header.top .result .counts,body.gui-light header.top .result .n-find,body.gui-light header.top .result .n-sev,body.gui-light header.top .result .n-aligned{color:#FFFFFF}
  body.gui-light header.top .r-pass .word,body.gui-light header.top .r-pass .compliance{color:#F1EFEE}
  body.gui-light header.top .r-fail .word,body.gui-light header.top .r-review .word,body.gui-light header.top .r-fail .compliance,body.gui-light header.top .r-review .compliance{color:#F16D80}
  body.gui-dark header.top .result .compliance,body.gui-dark header.top .result .counts,body.gui-dark header.top .result .n-find,body.gui-dark header.top .result .n-sev,body.gui-dark header.top .result .n-aligned{color:#000000}
  body.gui-dark header.top .r-pass .word,body.gui-dark header.top .r-pass .compliance{color:#1A253D}
  body.gui-dark header.top .r-fail .word,body.gui-dark header.top .r-review .word,body.gui-dark header.top .r-fail .compliance,body.gui-dark header.top .r-review .compliance{color:#D3122F}
  body.gui-light header.top .result .lbl,body.gui-dark header.top .result .lbl{color:#E08A52}
  header.top .result .result-lines{background-image:linear-gradient(to top left,var(--result-grad-light),var(--result-grad-dark));-webkit-background-clip:text;background-clip:text;-webkit-print-color-adjust:exact;print-color-adjust:exact}
  body.gui-light header.top .r-pass .result-lines{--result-grad-light:#F7F6F6;--result-grad-dark:#9D9B9B}
  body.gui-light header.top .r-fail .result-lines,body.gui-light header.top .r-review .result-lines{--result-grad-light:#F7AFB9;--result-grad-dark:#CD5D6D}
  body.gui-dark header.top .r-pass .result-lines{--result-grad-light:#535C6E;--result-grad-dark:#111828}
  body.gui-dark header.top .r-fail .result-lines,body.gui-dark header.top .r-review .result-lines{--result-grad-light:#D3122F;--result-grad-dark:#940D21}
  body.gui-light header.top .result .result-lines .compliance,body.gui-light header.top .result .result-lines .word,body.gui-light header.top .result .result-lines .word b,body.gui-dark header.top .result .result-lines .compliance,body.gui-dark header.top .result .result-lines .word,body.gui-dark header.top .result .result-lines .word b{color:transparent;-webkit-text-fill-color:transparent;font-style:normal}
  td,td .m,td span,td b{font-size:9pt}
  .wrap > .report-section{break-before:page;page-break-before:always}
  .wrap > .report-section:first-child{break-before:auto;page-break-before:auto}
  .finding-pages{margin-top:0}
  table.sheet,table.sheet > tbody > tr,table.sheet > tbody > tr > td{break-inside:auto;page-break-inside:auto}
  /* Keep a section on one sheet when it fits; long tables may continue onto following sheets. */
  .report-section.keep{break-inside:avoid;page-break-inside:avoid}
  table{break-inside:auto;page-break-inside:auto;width:100%}
  thead{display:table-header-group}
  tfoot{display:table-footer-group}
  tr{break-inside:avoid;page-break-inside:avoid}
  th{font-weight:700}
  th,td{overflow-wrap:break-word;word-break:normal;hyphens:manual;white-space:normal}
  table.findings td.id,table.findings td.pair{white-space:nowrap}
  table.layers td.code,table.layers td.issue,table.layers td.issued,table.layers td.rules,table.layers td.hash{white-space:nowrap}
  table.findings td.path,table.findings td.path .m,table.rules-spaced td.path,table.rules-spaced td.path .m,pre{overflow-wrap:anywhere}
  .nw,.rt{white-space:normal}
  .tiles{display:block}
  .tiles .grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;grid-column:auto}
  .sbs{grid-template-columns:repeat(auto-fit,minmax(0,1fr))}
  details{break-inside:avoid;page-break-inside:avoid}
  details[open]{break-inside:auto;page-break-inside:auto}
  pre{white-space:pre-wrap;overflow:visible;overflow-wrap:anywhere;word-break:break-word}
  a[href]::after{content:""}
  /* Expand, Collapse, and PDF are screen controls. A printed PDF does not show them. */
  .detail-actions .expand,.detail-actions .collapse,button.pdf{display:none !important}
}
"""


def _xp_diff(a, b):
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    oa, ob = [], []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            oa.append(E(a[i1:i2])); ob.append(E(b[j1:j2]))
        else:
            if i2 > i1:
                oa.append(f'<span class="del">{E(a[i1:i2])}</span>')
            if j2 > j1:
                ob.append(f'<span class="ins">{E(b[j1:j2])}</span>')
    return "".join(oa), "".join(ob)


def _excerpt(rule):
    lines = []
    for ex in rule.get("excerpt") or []:
        t = E(ex["text"])
        cls = ' class="focus"' if ex.get("focus") else ""
        lines.append(f'<span{cls}>{ex["line"]:>5}  {t}</span>')
    return "<pre>" + "\n".join(lines) + "</pre>" if lines else ""


def _markup_block(c):
    cm = c.get("change_markup") or {}
    if not cm.get("markup_snippet"):
        return f'<div class="mk"><div class="h">Change markup · {E(cm.get("note") or "No change markup")}</div></div>'
    head = f'Change markup {E(cm.get("rfu_id") or "")} · {E(cm.get("urt") or "")} · {E(cm.get("change_type") or "")}'
    return (f'<div class="mk"><div class="h">{head} &nbsp; target <span class="m">{E(cm.get("target_dm") or "")}</span></div>'
            f'<pre>{E(cm["markup_snippet"])}</pre></div>')


def _coa_list(f):
    multi = len(f["coa"]) >= 2
    out = []
    for c in f["coa"]:
        rec = c.get("recommended") and multi
        cls = ' class="rec"' if rec else ""
        tag = '<span class="rtag">Recommended</span>' if rec else ""
        out.append(f'<div><span class="m rt"{cls}>{E(c["rating"])}</span> <span{cls}>{E(c["text"])}</span>{tag}</div>')
    return "".join(out)


def _fix_line(f):
    rf = f.get("recommended_fix")
    return f'<div class="fix"><b>Recommended fix:</b> {E(rf)}</div>' if rf else ""


def _pair_label(f):
    p = f.get("pair", "")
    if f.get("l2_silent"):
        return p.replace("-", "↔") + " (L2 silent)"
    return p.replace("-", "↔")


def _rules_lines(f):
    return " · ".join(f'{r["layer"]} line {r["source_line"]}' for r in f["rules"])


def _cat_label(f):
    if f["category"] == "conflict":
        return "Conflict · " + (f.get("conflict_scope") or "full")
    if f.get("change_types"):
        return "; ".join(TILE_LABEL.get(c, c.capitalize()) for c in f["change_types"])
    return TILE_LABEL.get(f["category"], f["category"].capitalize())


def nowrap_dmc(s):
    """Escape a DMC/code for HTML. Hyphens remain normal break opportunities so print can wrap."""
    return E(s or "")


def _kind_counts(L):
    ok = L.get("_other_kinds") or {}
    return f'{L.get("_rules", "")} · {ok.get("notationRule", 0)} · {ok.get("snsRules", 0)} · {ok.get("nonContextRule", 0)}'


def _gui_theme(theme):
    return "dark" if str(theme or "").lower() == "dark" else "light"


def _share_gradient(parts, angle=128):
    """Hold each color across its share of the border, then feather into the next color."""
    total = sum(weight for _color, weight in parts) or 1
    stops = []
    cursor = 0.0
    last = len(parts) - 1
    for i, (color, weight) in enumerate(parts):
        start = 100.0 * cursor / total
        cursor += weight
        end = 100.0 * cursor / total
        span = end - start
        hold_start = start if i == 0 else start + span * 0.22
        hold_end = end if i == last else end - span * 0.22
        stops.append("{} {:.2f}%".format(color, hold_start))
        stops.append("{} {:.2f}%".format(color, hold_end))
    return "linear-gradient({}deg,{})".format(angle, ",".join(stops))


# Shares follow the Evaluation Session Result. The remainder is the feather between those colors.
_BORDER_SHARES = {
    "optimal": (
        ("#B9E6FF", 18), ("#FFFFFF", 2), ("#8ED0F5", 16), ("#F6C445", 2),
        ("#A9DDF8", 16), ("#C5CDD6", 2), ("#7EC8F0", 16), ("#1E4F86", 5),
        ("#3D7EAE", 5), ("#9AD4F4", 14), ("#F8D56B", 2), ("#D7EEF9", 2),
    ),
    "compliant": (
        ("#34D37A", 20), ("#4ADE80", 23), ("#6EE7A0", 22), ("#C4A574", 8),
        ("#A3472A", 5), ("#8B3A22", 5), ("#D7C4A3", 7), ("#8FDBA8", 10),
    ),
    "noncompliant": (
        ("#FF2A2A", 18), ("#FF1A1A", 20), ("#FF3B30", 17), ("#7A0019", 8),
        ("#000000", 1), ("#9B1B30", 7), ("#C43A3A", 14), ("#000000", 2),
        ("#8A2430", 13),
    ),
}
CSS += "".join(
    "header.top .result.rb-{}{{--result-border:{}}}\n".format(name, _share_gradient(parts))
    for name, parts in _BORDER_SHARES.items()
)


def _page_open(theme="light", sheet=""):
    body = "gui-" + _gui_theme(theme) + ((" " + sheet) if sheet else "")
    return ["<!DOCTYPE html>", '<html lang="en"><head><meta charset="utf-8"/>',
            '<meta name="viewport" content="width=device-width, initial-scale=1"/>',
            f"<title>{APP} report</title>", "<style>", _font_css(), CSS,
            '</style></head><body class="' + body + '"><div class="wrap">']


def _sep():
    """Larger header separator so each meta field has a visible start and end."""
    return ' <span class="sep">·</span> '


def _count_phrase(n, word):
    """Count value in regular style, with the unit word in bold."""
    unit = word if n == 1 else word + "s"
    return f'<span class="n-val">{n}</span> <b>{unit}</b>'


def _result_card(doc, run):
    """Right-hand session card. The word is the exclusive worst-wins category, with its compliance line."""
    findings = doc["findings"]
    word = session_category(findings)
    compliance = SESSION_COMPLIANCE[word]
    css = SESSION_WORD_CLASS[word]
    band = session_border_class(findings)
    sev = severity_counts(doc)
    aligned = run.get("aligned_or_single", 0)
    counts = (
        f'<span class="n-find">{_count_phrase(len(findings), "finding")}</span><br/>'
        f'<span class="n-sev">{_count_phrase(sev["error"], "error")} · {_count_phrase(sev["warning"], "warning")}</span><br/>'
        f'<span class="n-aligned"><span class="n-val">{E(str(aligned))}</span> <b>aligned or single-layer</b></span>')
    label = f"Session result: {compliance}, Conformance Posture: {word}"
    return (f'<div class="result {css} {band}" role="status" aria-label="{E(label)}">'
            '<div class="lbl">Session result</div>'
            '<div class="result-lines">'
            f'<div class="compliance">{E(compliance)}</div>'
            f'<div class="word"><b>Conformance Posture:</b> {E(word)}</div></div>'
            f'<div class="counts">{counts}</div></div>')


def _report_header(doc, layer_stats):
    run = doc["run"]
    mode = run.get("mode", "layers")
    names = [L["layer"] for L in run["layers"]]
    title = " ↔ ".join(layer_word(mode, n) for n in names)
    rules_total = sum((layer_stats or {}).get(n, {}).get("rules", 0) for n in names) if layer_stats else None
    nf = len(doc["findings"])
    rules_bit = f"{rules_total} compared in {run.get('duration_s', 0)} s" if rules_total is not None else "not recorded"
    header = (
        '<header class="top"><div class="id"><div class="eyebrow">BREX layer evaluation</div>'
        '<h1>Analytic BREX Layer Evaluator Report</h1>'
        f'<div class="meta"><b>Generated</b> {E(generated_text(run))}{_sep()}<b>Version</b> {E(APP_VERSION)}</div>'
        f'<div class="meta"><b>Compared</b> {E(title)}{_sep()}<b>Issue</b> {E(run.get("issue", ""))}</div>'
        f'<div class="meta"><b>Rules</b> {E(rules_bit)}{_sep()}<b>Findings</b> {nf}{_sep()}'
        f'<b>Aligned or single-layer</b> {run.get("aligned_or_single", 0)}</div>'
        '<div class="actions"><button type="button" class="pdf" '
        'title="Print to PDF at tabloid landscape, 17 in by 11 in, and save beside this HTML file.">PDF</button></div>'
        f'</div>{_result_card(doc, run)}</header>')
    return run, mode, header


def _category_model(doc, mode):
    counts = tile_counts(doc)
    if mode == "iterations":
        keys = ["added", "removed", "tightened", "relaxed", "moved"]
        labels = {k: k.capitalize() for k in keys}
        sev = {k: {"added": "Info", "removed": "Warning", "tightened": "Info", "relaxed": "Warning",
                   "moved": "Info"}[k] for k in keys}
    else:
        keys, labels, sev = TILES, TILE_LABEL, DISPLAY_LABEL
    return counts, keys, labels, sev


def _brex_table(run, mode, layer_stats):
    layer_th = "Iteration" if mode == "iterations" else "Layer"
    rows = ['<table class="card layers"><colgroup>'
            '<col class="layer"/><col class="dmc"/><col class="issue"/><col class="issued"/>'
            '<col class="rules"/><col class="marking"/><col class="hash"/></colgroup>'
            f'<thead><tr><th>{layer_th}</th><th>Data module code</th><th>Issue</th><th>Issued</th>'
            '<th>Rules (structure · notation · SNS · non-context)</th><th>Marking</th><th>File hash</th>'
            '</tr></thead><tbody>']
    for L in run["layers"]:
        st = (layer_stats or {}).get(L["layer"], {})
        ok = st.get("other_kinds", {})
        kc = f'{st.get("rules", "")} · {ok.get("notationRule", 0)} · {ok.get("snsRules", 0)} · {ok.get("nonContextRule", 0)}'
        role = LAYER_ROLE.get(L["layer"], "")
        rows.append(f'<tr><td><b>{E(layer_word(mode, L["layer"]))}</b> · {E(role)}</td>'
                    f'<td class="m code">{nowrap_dmc(L["dmc"])}</td>'
                    f'<td class="m issue">{E(L["issue"])}</td><td class="m issued">{E(L.get("issued", ""))}</td>'
                    f'<td class="m rules">{kc}</td>'
                    f'<td class="marking">{E(L.get("marking", ""))}</td><td class="m hash">{E(short_hash(L["sha256"]))}</td></tr>')
    rows.append("</tbody></table>")
    return "".join(rows)


def _comparison_bar(findings_href, findings_pdf):
    return ('<div class="bar"><button type="button" class="brex-home">BREX compared</button>'
            '<span class="detail-actions"><a class="detail-jump" href="' + E(findings_href) +
            '" data-pdf-href="' + E(findings_pdf) + '">Finding detail</a></span></div>')


def _findings_bar(report_href):
    return ('<div class="bar"><a class="brex-home" href="' + E(report_href) + '">BREX compared</a>'
            '<span class="detail-actions">'
            '<button type="button" id="expand-findings" class="expand">Expand</button>'
            '<button type="button" id="collapse-findings" class="collapse">Collapse</button>'
            '</span></div>')


def _summary_parts(doc, mode):
    counts, keys, labels, sev = _category_model(doc, mode)
    tiles = []
    for k in keys:
        col = cat_color(k)
        top = LIGHT["conflict"] if k.startswith("conflict") else col
        tiles.append(f'<div class="tile" style="--tc:{top}"><div class="lab" style="color:{col}">{svg(k, col)} {E(labels[k])}</div>'
                     f'<div class="n">{counts.get(k, 0)}</div><div class="sev">{E(sev.get(k, ""))}</div></div>')
    if mode == "iterations":
        grid_cols = "repeat(3,1fr)"
        side_html = ""
    else:
        grid_cols = "repeat(4,1fr)"
        pm = {}
        for f in doc["findings"]:
            pm[f.get("pair")] = pm.get(f.get("pair"), 0) + 1

        def cell(k):
            return str(pm.get(k, 0))

        side_html = (
            '<div class="card" style="padding:10px 14px"><div style="font-weight:600;font-size:12px">Findings by layer pair</div>'
            '<table class="matrix"><thead><tr><th></th><th>L1</th><th>L2</th><th>L3</th></tr></thead><tbody>'
            f'<tr><th scope="row">L1</th><td></td><td>{cell("L1-L2")}</td><td>{cell("L1-L3")}</td></tr>'
            f'<tr><th scope="row">L2</th><td></td><td></td><td>{cell("L2-L3")}</td></tr>'
            '<tr><th scope="row">L3</th><td></td><td></td><td></td></tr></tbody></table></div>')
    return [
        '<section class="report-section keep"><h2>Findings summary</h2>',
        f'<div class="tiles"><div class="grid" style="grid-template-columns:{grid_cols}">{"".join(tiles)}</div>{side_html}</div>',
        '<div class="legend">Layer precedence: a lower layer may define or add to an upper rule, never override it. '
        'L3 is paired with L1 only where L2 is silent.<br/>Stronger rule = more restrictive within what the governing '
        '(upper) layer allows.<br/>COA rating <span class="m">c#|v#</span>: c = complexity 1–5 (5 most complex), '
        'v = value added 1–5 (5 most value). &nbsp; <span class="rec">Bold italic green = recommended COA</span></div>',
        "</section>",
    ], keys, labels


def _category_parts(doc, mode, keys, labels):
    groups = {}
    for f in doc["findings"]:
        groups.setdefault(category_key(f), []).append(f)
    parts = []
    for k in keys:
        fs = groups.get(k, [])
        if not fs:
            continue
        col = cat_color(k)
        lab = labels[k]
        sub = f'{len(fs)} finding{"s" if len(fs) != 1 else ""}'
        if mode != "iterations":
            sub += f' · {E(DISPLAY_LABEL.get(k, ""))} · export value <span class="m">{k}</span>'
        keep = " keep" if len(fs) <= 12 else ""
        parts.append(f'<section class="report-section{keep}">')
        parts.append(f'<div class="cath" style="color:{col}">{svg(k, col)} {E(lab)}<span class="sub">{sub}</span></div>')
        parts.append(
            '<table class="card findings findings-spaced"><colgroup><col class="finding"><col class="pair"><col class="object">'
            '<col class="governing"><col class="stronger"><col class="summary"><col class="coa"></colgroup><thead><tr>'
            '<th>Finding</th><th>Pair</th><th>Object · source lines</th><th>Governing layer</th>'
            '<th>Stronger rule</th><th>Summary</th><th>Courses of action</th>'
            '</tr></thead><tbody>')
        for f in fs:
            s = f.get("stronger_rule")
            st = "Equal" if s == "equal" else (s.get("layer", "") if isinstance(s, dict) else "")
            parts.append(
                f'<tr><td class="m id">{E(f["id"])}</td><td class="m pair">{E(_pair_label(f))}</td>'
                f'<td class="path"><span class="m">{E(f["object"])}</span><br/><span class="note">{E(_rules_lines(f))}</span></td>'
                f'<td>{E(f.get("inheritance_path", ""))}</td>'
                f'<td><b>{E(st)}</b><br/><span class="note">{E(f.get("rationale", ""))}</span></td>'
                f'<td>{E(f.get("summary", ""))}{_fix_line(f)}</td><td>{_coa_list(f)}</td></tr>')
        parts.append("</tbody></table></section>")
    return parts


def _finding_blocks(doc, mode):
    blocks = []
    for f in doc["findings"]:
        col = cat_color(category_key(f))
        blocks.append(f'<details><summary>{svg(glyph_key(f), col)} <span class="m">{E(f["id"])}</span> · {E(_cat_label(f))} · '
                      f'{E(_pair_label(f))} · {E(f["object"])}</summary>')
        blocks.append(f'<p>{E(f.get("summary", ""))}</p>')
        if f.get("direction_type"):
            blocks.append(f'<p><b>{E(f["direction_type"])}</b> · {E(MEANING.get(f["category"], ""))}</p>')
        blocks.append(_fix_line(f))
        blocks.append(f'<p>Governing layer: <b>{E(f.get("inheritance_path", ""))}</b></p>')
        cols = len(f["rules"])
        blocks.append(f'<div class="sbs" style="grid-template-columns:repeat({max(cols, 1)},minmax(0,1fr))">')
        for r in f["rules"]:
            vals = " · ".join(r.get("object_value") or []) or "any value"
            tail = " · ".join(r.get("value_tailoring") or [])
            tl = f'<span class="k">valueTailoring</span><span class="m">{E(tail)}</span>' if tail else ""
            blocks.append(f'<div class="rule"><h4>{E(layer_word(mode, r["layer"]))} · <span class="m">{E(r.get("brex_issue", ""))}</span> '
                          f'<span style="color:#64748B;font-weight:400">line {r["source_line"]}</span></h4><div class="kv">'
                          f'<span class="k">rule id</span><span class="m">{E(r["rule_id"])}</span>'
                          f'<span class="k">rulesContext</span><span class="m">{E(r.get("rules_context", ""))}</span>'
                          f'<span class="k">objectPath</span><span class="m">{E(r["object_path"])} <span style="color:#64748B">flag {E(r["allowed_object_flag"])}</span></span>'
                          f'<span class="k">objectValue</span><span class="m">{E(vals)}</span>{tl}'
                          f'<span class="k">objectUse</span><span>{E(r.get("object_use", ""))}</span></div>{_excerpt(r)}</div>')
        blocks.append("</div>")
        ev = f.get("l2_silent_evidence")
        if ev:
            rel = ev.get("related_l2_rules") or []
            blocks.append(f'<p><b>Layer 2 silent: evidence.</b> Searched all {ev.get("l2_rules_searched", 0)} Layer 2 rules '
                          f'(issue {E(ev.get("l2_issue", ""))}) for <span class="m">{E(f["object"])}</span>: 0 equivalent rules. '
                          f'{"Related Layer 2 rules: " + E(", ".join(rel)) if rel else "No related Layer 2 rule."}</p>')
        xd = f.get("xpath_diff") or {}
        if xd:
            da, db = _xp_diff(xd.get("a", ""), xd.get("b", ""))
            la = f["rules"][0]["layer"]
            lb = f["rules"][-1]["layer"]
            blocks.append(f'<div class="card" style="padding:8px 10px;margin-top:8px"><b style="font-size:12px">objectPath difference</b>'
                          f'<div class="m" style="font-size:12px">{E(la)} {da}</div><div class="m" style="font-size:12px">{E(lb)} {db}</div></div>')
        blocks.append('<p style="margin-bottom:4px"><b>Courses of action</b> <span style="color:#64748B">c = complexity 1 to 5 · v = value 1 to 5</span></p>')
        multi = len(f["coa"]) >= 2
        for c in f["coa"]:
            rec = c.get("recommended") and multi
            cls = ' class="rec"' if rec else ""
            tag = '<span class="rtag">Recommended</span>' if rec else ""
            blocks.append(f'<div>{c["rank"]}. <span class="m rt"{cls}>{E(c["rating"])}</span> <span{cls}>{E(c["text"])}</span>{tag}</div>')
            blocks.append(_markup_block(c))
        blocks.append("</details>")
    return blocks


def _aligned_parts(run, mode):
    al = run.get("aligned_rules") or []
    keep = " keep" if len(al) <= 20 else ""
    parts = [f'<section class="report-section{keep}">'
             f'<h2>Aligned and single-layer rules <span class="count">{len(al)}</span></h2>']
    if al:
        parts.append('<table class="card rules-list rules-spaced"><colgroup>'
                     '<col class="layer"><col class="rule"><col class="context"><col class="path">'
                     '<col class="flag"><col class="value"><col class="line"><col class="status">'
                     '</colgroup><thead><tr><th>Layer</th><th>Rule ID</th><th>rulesContext</th>'
                     '<th>objectPath</th><th>Flag</th><th>objectValue</th><th>Line</th><th>Status</th>'
                     '</tr></thead><tbody>')
        for r in al:
            vals = " · ".join(r.get("object_value") or []) or "any value"
            parts.append('<tr>' + ''.join(f'<td class="{cls}">{E(str(v))}</td>' for cls, v in (
                ("", layer_word(mode, r["layer"])), ("m", r.get("rule_id", "")), ("m", r.get("rules_context", "")),
                ("m path", r.get("object_path", "")), ("m", r.get("allowed_object_flag", "")), ("m path", vals),
                ("m", r.get("source_line", "")), ("", r.get("status", "")))))
            parts[-1] += '</tr>'
        parts.append('</tbody></table>')
    else:
        parts.append('<p class="legend">Every compared rule is in a finding.</p>')
    parts.append("</section>")
    return parts


def _run_parts(doc, mode):
    run = doc["run"]
    rh = (run.get("record") or {}).get("record_hash", "")
    parts = ['<section class="report-section keep"><h2>Run record</h2><table class="card"><tbody>']
    for k, v in run_record_rows(doc, mode):
        parts.append(f'<tr><th scope="row" style="width:28%">{E(str(k))}</th>'
                     f'<td class="m" style="overflow-wrap:anywhere;word-break:break-word">{E(str(v))}</td></tr>')
    parts.append('</tbody></table><p class="legend">Recompute the record hash with '
                 '<span class="m">Evaluate-cli verify &lt;report.json&gt;</span>: '
                 'SHA-256 of the canonical JSON (RFC 8785) of {"run": run without its record member, "findings": findings}.</p>')
    parts.append(f'<footer><span>{APP} {APP_VERSION}</span><span>Record {E(str(rh)[:16])}</span></footer>')
    parts.append("</section>")
    return parts


_DETAIL_SCRIPT = (
    '<script>(function(){var root=document.getElementById("finding-detail");if(!root)return;'
    'function setOpen(v){root.querySelectorAll("details").forEach(function(d){d.open=v;});}'
    'var expand=document.getElementById("expand-findings");'
    'var collapse=document.getElementById("collapse-findings");'
    'if(expand)expand.addEventListener("click",function(){setOpen(true);});'
    'if(collapse)collapse.addEventListener("click",function(){setOpen(false);});'
    'window.addEventListener("beforeprint",function(){root.querySelectorAll("details").forEach(function(d){'
    'd.setAttribute("data-was-open",d.open?"1":"0");d.open=true;});});'
    'window.addEventListener("afterprint",function(){root.querySelectorAll("details").forEach(function(d){'
    'd.open=d.getAttribute("data-was-open")==="1";});});})();</script>'
)

_LINK_SCRIPT = (
    '<script>(function(){var a=document.querySelector("a.detail-jump");if(!a)return;'
    'var screen=a.getAttribute("href");'
    'window.addEventListener("beforeprint",function(){var pdf=a.getAttribute("data-pdf-href");'
    'if(pdf)a.setAttribute("href",pdf);});'
    'window.addEventListener("afterprint",function(){a.setAttribute("href",screen);});})();</script>'
)


def _pdf_script(pdf_post=None, pdf_token=None):
    """PDF button: ask ABLE to write the sibling PDF, and open the print dialog if that is unavailable.

    The stylesheet already sets the page to tabloid landscape (17in by 11in). Headless print uses
    that same page. A successful save opens the PDF and the reports folder. window.print() is the
    fallback when the report is opened after ABLE has exited.
    """
    save = ""
    if pdf_post and pdf_token:
        save = (
            "var xhr=new XMLHttpRequest();"
            f"xhr.open('POST',{json.dumps(pdf_post)},true);"
            "xhr.setRequestHeader('Content-Type','text/plain');"
            "var label=b.textContent;b.textContent='Saving\\u2026';"
            "xhr.onload=function(){if(xhr.status===200){b.textContent='Saved';return;}"
            "b.textContent=label;window.print();};"
            "xhr.onerror=function(){b.textContent=label;window.print();};"
            "var name=decodeURIComponent((location.pathname||'').split('/').pop()||'');"
            f"xhr.send({json.dumps(pdf_token)}+'\\n'+name);return;"
        )
    return (
        '<script>(function(){document.querySelectorAll("button.pdf").forEach(function(b){'
        'b.addEventListener("click",function(){' + save + "window.print();});});})();</script>"
    )


def build_html(doc, layer_stats=None, include_aligned=False, findings_href=None, findings_pdf=None,
               pdf_post=None, pdf_token=None, theme="light"):
    """Comparison report: BREX table, summary, category tables, and the run record."""
    if findings_href is None:
        findings_href = export_name(doc, ext="findings.html")
    if findings_pdf is None:
        findings_pdf = export_name(doc, ext="findings.pdf")
    run, mode, header = _report_header(doc, layer_stats)
    parts = _page_open(theme, "session-sheet")
    parts.append('<section class="report-section keep">')
    parts.append(header)
    parts.append(_comparison_bar(findings_href, findings_pdf))
    parts.append(_brex_table(run, mode, layer_stats))
    parts.append("</section>")
    summary, keys, labels = _summary_parts(doc, mode)
    parts.extend(summary)
    parts.extend(_category_parts(doc, mode, keys, labels))
    if include_aligned:
        parts.extend(_aligned_parts(run, mode))
    parts.extend(_run_parts(doc, mode))
    parts.append(_LINK_SCRIPT)
    parts.append(_pdf_script(pdf_post, pdf_token))
    parts.append("</div></body></html>")
    return "\n".join(parts)


def build_findings_html(doc, layer_stats=None, report_href=None, pdf_post=None, pdf_token=None, theme="light"):
    """Findings report: one header, then one closed detail block per finding."""
    if report_href is None:
        report_href = export_name(doc, ext="html")
    run, mode, header = _report_header(doc, layer_stats)
    parts = _page_open(theme)
    parts.append('<section class="report-section keep">')
    parts.append(header)
    parts.append(_findings_bar(report_href))
    parts.append(_brex_table(run, mode, layer_stats))
    parts.append("</section>")
    summary, _keys, _labels = _summary_parts(doc, mode)
    parts.extend(summary)
    parts.append('<section class="report-section finding-pages" id="finding-detail">')
    parts.append('<table class="sheet"><tbody><tr><td>')
    parts.append('<h2 class="detail-head">Findings detail</h2>')
    parts.extend(_finding_blocks(doc, mode))
    parts.append('</td></tr></tbody></table></section>')
    parts.extend(_run_parts(doc, mode))
    parts.append(_DETAIL_SCRIPT)
    parts.append(_pdf_script(pdf_post, pdf_token))
    parts.append("</div></body></html>")
    return "\n".join(parts)
