"""CSV report writer (CSV-SPEC.md): UTF-8 with BOM, CRLF, RFC 4180, one row per finding, 47 columns.
A CSV export always writes <name>.run.json and <name>.json beside it (HANDOFF round 6, R5-11)."""
import csv
import io
import json

from .common import cm_rank_list, coa_all, guard, recommended_coa, run_record_rows, side, stronger_text

COLUMNS = ["finding_id", "category", "conflict_scope", "category_export", "severity", "pair", "l2_silent",
           "governing_layer", "inheritance_path", "violating_values", "layer_a", "layer_b", "input_marking_a",
           "input_marking_b", "highest_marking", "object", "object_path_a", "object_path_b", "allowed_object_flag_a",
           "allowed_object_flag_b", "object_value_a", "object_value_b", "value_tailoring_a", "value_tailoring_b",
           "object_use_a", "object_use_b", "rule_id_a", "rule_id_b", "line_a", "line_b", "brex_dmc_a", "brex_dmc_b",
           "rules_context", "stronger_layer", "stronger_reason", "finding", "coa_count", "coa_recommended_rating",
           "coa_recommended", "coa_all", "coa_rfu_ids", "coa_urts", "coa_change_types", "coa_recommended_target_dm",
           "coa_recommended_markup_snippet", "run_record_hash", "sample_note"]


def _join(xs):
    return "|".join(xs or [])


def row_for(f, doc):
    run = doc["run"]
    marks = {L["layer"]: L.get("marking", "") for L in run["layers"]}
    a, b = side(f, 0), side(f, -1)
    a = a or {}
    b = b or {}
    rec = recommended_coa(f) or {}
    rcm = rec.get("change_markup") or {}
    vals = [
        f["id"], f["category"], f.get("conflict_scope") or "", f.get("category_export", ""), f["severity"],
        f.get("pair", ""), "true" if f.get("l2_silent") else "false", f.get("governing_layer", ""),
        f.get("inheritance_path", ""), _join(f.get("violating_values")), a.get("layer", ""), b.get("layer", ""),
        marks.get(a.get("layer"), ""), marks.get(b.get("layer"), ""), run.get("highest_marking", ""),
        f.get("object", ""), a.get("object_path", ""), b.get("object_path", ""), a.get("allowed_object_flag", ""),
        b.get("allowed_object_flag", ""), _join(a.get("object_value")), _join(b.get("object_value")),
        _join(a.get("value_tailoring")), _join(b.get("value_tailoring")), a.get("object_use", ""), b.get("object_use", ""),
        a.get("rule_id", ""), b.get("rule_id", ""), a.get("source_line", ""), b.get("source_line", ""),
        a.get("brex_dmc", ""), b.get("brex_dmc", ""), a.get("rules_context", ""), stronger_text(f),
        f.get("rationale", ""), f.get("summary", ""), len(f["coa"]), rec.get("rating", ""), rec.get("text", ""),
        coa_all(f), cm_rank_list(f, "rfu_id"), cm_rank_list(f, "urt"), cm_rank_list(f, "change_type"),
        rcm.get("target_dm") or "", rcm.get("markup_snippet") or "", run["record"]["record_hash"],
        run.get("sample_note", ""),
    ]
    return [guard(v) for v in vals]


def csv_bytes(doc, include_aligned=False):
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    w.writerow(COLUMNS)
    for f in doc["findings"]:
        w.writerow(row_for(f, doc))
    if include_aligned:
        # aligned and single-layer rules follow the findings in the same 47 columns; the status goes in "category"
        for r in doc["run"].get("aligned_rules") or []:
            row = [""] * len(COLUMNS)
            vals = dict(layer_a=r.get("layer", ""), object_path_a=r.get("object_path", ""),
                        allowed_object_flag_a=r.get("allowed_object_flag", ""),
                        object_value_a=_join(r.get("object_value")), value_tailoring_a=_join(r.get("value_tailoring")),
                        object_use_a=r.get("object_use", ""), rule_id_a=r.get("rule_id", ""),
                        line_a=r.get("source_line", ""), brex_dmc_a=r.get("brex_dmc", ""),
                        rules_context=r.get("rules_context", ""), category=r.get("status", ""),
                        run_record_hash=doc["run"]["record"]["record_hash"])
            for k, v in vals.items():
                row[COLUMNS.index(k)] = v
            w.writerow([guard(v) for v in row])
    w.writerow([])
    w.writerow([guard("Run record")])
    for label, value in run_record_rows(doc):
        w.writerow([guard(label), guard(value)])
    w.writerow([guard("Record hash check"),
                guard('Evaluate-cli verify <report.json>: SHA-256 of the canonical JSON (RFC 8785) of '
                      '{"run": run without its record member, "findings": findings}')])
    return b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8")


def ordered_doc(doc):
    """Findings document with the run record last."""
    out = {}
    if "schema" in doc:
        out["schema"] = doc["schema"]
    for key, value in doc.items():
        if key not in ("schema", "findings", "run"):
            out[key] = value
    if "findings" in doc:
        out["findings"] = doc["findings"]
    if "run" in doc:
        out["run"] = doc["run"]
    return out


def run_json_bytes(doc):
    return (json.dumps({"schema": doc["schema"], "run": doc["run"]}, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def json_bytes(doc):
    return (json.dumps(ordered_doc(doc), indent=2, ensure_ascii=False) + "\n").encode("utf-8")
