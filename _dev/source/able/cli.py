"""Evaluate-cli: Analytic BREX Layer Evaluator (ABLE) command-line tool (HANDOFF section 9).

Evaluate-cli compare    [--l1 <file|builtin>] [--l2 <file>] [--l3 <file>] [--pairs all|1-2,1-3,2-3]
                          [--no-normalize-xpath] [--include-aligned]
                          [--format html,xlsx,csv,json] [--out <reports folder>] [--fail-on error|warning|info|never]
                          [--quiet|--json-stdout] [--log-level error|warn|info|debug]
Evaluate-cli iterations --a <file> --b <file> [--c <file>] [same output options]
Evaluate-cli verify     <report.json|report.run.json>

Exit codes: 0 ran, nothing at or above --fail-on; 1 ran, findings at or above --fail-on (verify: mismatch);
2 input problem; 3 usage error; 4 stopped; 5 could not write output; 70 internal error.
Standard library only, offline. Log level: --log-level, else ABLE_LOG_LEVEL, else info.
"""
import argparse
import datetime
import json
import os
import sys
import traceback

from .engine import report as R
from .reports.common import short_hash, verdict
from .session import (FORMATS, RunError, open_reports, report_launch_paths, reports_dir, run_iterations,
                      run_layers, write_reports)

APP = "Analytic BREX Layer Evaluator"
LEVELS = {"error": 40, "warn": 30, "info": 20, "debug": 10}
CAT_ORDER = ["conflict_full", "conflict_partial", "loosening", "widening", "hardening", "narrowing", "overlap", "duplicate"]
LABEL = {"conflict_full": "conflict (full)", "conflict_partial": "conflict (partial)", "loosening": "loosening",
         "widening": "widening", "hardening": "hardening", "narrowing": "narrowing", "overlap": "overlap",
         "duplicate": "duplicate"}
SEV_OF = {"conflict_full": "error", "conflict_partial": "error", "loosening": "error", "widening": "warning",
          "hardening": "info", "narrowing": "info", "overlap": "warning", "duplicate": "warning"}
ITER_ORDER = ["added", "removed", "tightened", "relaxed", "moved"]
ITER_SEV = {"added": "info", "removed": "warning", "tightened": "info", "relaxed": "warning", "moved": "info"}


class UsageError(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise UsageError(message)


def usage_line(message):
    """Format a usage error. Unknown options use ABLE-E011 and keep argparse's argument list."""
    msg = str(message)
    if msg.startswith("unrecognized arguments:"):
        detail = msg.split(":", 1)[1].strip()
        return f"error: unknown option {detail} (ABLE-E011)"
    return f"error: {msg}"


def _pairs_arg(s):
    if s == "all":
        return "all"
    m = {"1-2": "L1-L2", "2-3": "L2-L3", "1-3": "L1-L3"}
    out = []
    for part in s.split(","):
        part = part.strip()
        if part not in m:
            raise argparse.ArgumentTypeError(f"unknown pair {part}")
        out.append(m[part])
    return out


def _formats_arg(s):
    out = []
    for part in s.split(","):
        part = part.strip().lower()
        if not part:
            continue
        if part not in FORMATS:
            raise argparse.ArgumentTypeError(f"unknown format {part} (html, xlsx, csv, json)")
        if part not in out:
            out.append(part)
    return out


class Log:
    def __init__(self, level):
        self.level = LEVELS.get(level, 20)

    def __call__(self, level, stage, msg):
        if LEVELS[level] >= self.level:
            t = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
            print(f"{t} {level.upper():<5} {stage:<10} {msg}", file=sys.stderr)


def log_dir():
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "ABLE", "logs")
    return os.path.join(os.path.expanduser("~"), ".able", "logs")


def _common(p):
    p.add_argument("--no-normalize-xpath", action="store_true")
    p.add_argument("--include-aligned", action="store_true",
                   help="also list the aligned and single-layer rules in the HTML, XLSX and CSV exports")
    p.add_argument("--format", type=_formats_arg, default=None,
                   help="report formats to write in the reports folder beside the program (html,xlsx,csv,json)")
    p.add_argument("--out", help="reports folder beside the program; reports are written there")
    p.add_argument("--fail-on", choices=["error", "warning", "info", "never"], default="error")
    p.add_argument("--quiet", action="store_true")
    p.add_argument("--json-stdout", action="store_true")
    p.add_argument("--log-level", choices=list(LEVELS))


def build_parser():
    p = Parser(prog="Evaluate-cli", description=f"{APP} (ABLE) command-line tool")
    sub = p.add_subparsers(dest="cmd")
    layer_help = "BREX data module path, or 'builtin' for the bundled S1000D default"
    c = sub.add_parser("compare", help="compare two or three BREX layers")
    c.add_argument("--l1", help=layer_help)
    c.add_argument("--l2", help="BREX data module path")
    c.add_argument("--l3", help="BREX data module path")
    c.add_argument("--pairs", type=_pairs_arg, default="all")
    _common(c)
    i = sub.add_parser("iterations", help="compare two or three issues of the same BREX")
    i.add_argument("--a", help="oldest issue BREX path")
    i.add_argument("--b", help="middle or newest issue BREX path")
    i.add_argument("--c", help="newest issue BREX path (optional)")
    _common(i)
    v = sub.add_parser("verify", help="recompute the record hash of a report")
    v.add_argument("report")
    return p


def _human(doc, stats, written):
    run = doc["run"]
    it = run.get("mode") == "iterations"
    print(f"{APP} {run.get('app_version', '1.0.0')} · S1000D Issue 4.1.A")
    for L in run["layers"]:
        n = (stats or {}).get(L["layer"], {}).get("rules", 0)
        print(f"{L['layer']:<3} {L['dmc']:<38} {L['issue']:<7} {n:>4} rules  sha256 {short_hash(L['sha256'])}")
    rules = sum((stats or {}).get(L["layer"], {}).get("rules", 0) for L in run["layers"])
    word = "changed rules" if it else "findings"
    print(f"Compared {rules} rules in {run.get('duration_s', 0)} s · {len(doc['findings'])} {word}")
    counts = run.get("counts", {})
    order, sev_of = (ITER_ORDER, ITER_SEV) if it else (CAT_ORDER, SEV_OF)
    for sev in ("error", "warning", "info"):
        ks = [k for k in order if sev_of[k] == sev and counts.get(k)]
        n = sum(counts.get(k, 0) for k in order if sev_of[k] == sev)
        if it and sev == "error":
            continue
        parts = " · ".join(f"{LABEL.get(k, k)} {counts.get(k, 0)}" for k in ks)
        print(f"  {sev.capitalize():<8} {n:>3}  {parts}")
    print(f"Verdict: {verdict(doc)}")
    for w in written:
        print(f"Wrote  {w}")
    print(f"Record {run['record']['record_hash']}")


def _fail_code(doc, fail_on):
    sev = [f["severity"] for f in doc["findings"]]
    if fail_on == "never":
        return 0
    if fail_on == "error":
        return 1 if "error" in sev else 0
    if fail_on == "warning":
        return 1 if ("error" in sev or "warning" in sev) else 0
    return 1 if sev else 0


def cmd_verify(a):
    try:
        with open(a.report, encoding="utf-8") as fh:
            d = json.load(fh)
    except OSError:
        print(f"error: file not found: {a.report}", file=sys.stderr)
        return 2
    except ValueError as e:
        print(f"error: not valid JSON: {e}", file=sys.stderr)
        return 2
    if "findings" not in d:
        side = a.report[:-9] + ".json" if a.report.endswith(".run.json") else None
        if side and os.path.exists(side):
            with open(side, encoding="utf-8") as fh:
                d["findings"] = json.load(fh).get("findings", [])
        else:
            print("error: the run record has no findings; put the findings JSON beside it", file=sys.stderr)
            return 2
    got = R.record_hash(d)
    want = d.get("run", {}).get("record", {}).get("record_hash")
    bad_inputs = []
    for L in d.get("run", {}).get("layers", []):
        p = L.get("file")
        if p and os.path.exists(p):
            import hashlib
            with open(p, "rb") as fh:
                h = hashlib.sha256(fh.read()).hexdigest()
            if h != L.get("sha256"):
                bad_inputs.append(L["layer"])
    if got == want and not bad_inputs:
        print(f"OK: record hash {got}")
        return 0
    if got != want:
        print(f"ABLE-V001 FAIL: record hash mismatch (stored {want}, recomputed {got})")
    for b in bad_inputs:
        print(f"ABLE-V001 FAIL: input {b} changed since the run")
    return 1


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if argv and argv[0] in ("-h", "--help"):
            build_parser().print_help()
            return 0
        a = build_parser().parse_args(argv)
        if not a.cmd:
            raise UsageError("a command is required: compare, iterations or verify")
    except UsageError as e:
        print(usage_line(e), file=sys.stderr)
        return 3
    except SystemExit as e:
        return 3 if e.code else 0

    level = a.log_level if getattr(a, "log_level", None) else os.environ.get("ABLE_LOG_LEVEL", "info")
    log = Log(level)
    try:
        if a.cmd == "verify":
            return cmd_verify(a)
        out_dir = reports_dir()
        if a.out and os.path.normcase(os.path.abspath(a.out)) != os.path.normcase(os.path.abspath(out_dir)):
            print(f"error: reports are written to {out_dir}", file=sys.stderr)
            return 3
        normalize = not a.no_normalize_xpath
        if a.cmd == "compare":
            files = {"L1": a.l1, "L2": a.l2, "L3": a.l3}
            if sum(1 for v in files.values() if v) < 2:
                print("error: at least two layers are required", file=sys.stderr)
                return 3
            doc, warns, stats, layers = run_layers(files, pairs=a.pairs, normalize=normalize)
        else:
            files = {"A": a.a, "B": a.b, "C": a.c}
            if not (a.a and a.b):
                print("error: iterations needs --a and --b", file=sys.stderr)
                return 3
            doc, warns, stats, layers = run_iterations(files, normalize=normalize)
        for w in warns:
            print(w["message"], file=sys.stderr)
        formats = a.format if a.format is not None else (["json"] if a.out else [])
        written = []
        if formats:
            written = write_reports(doc, out_dir, formats, stats, include_aligned=a.include_aligned, layer_objs=layers)
            open_reports(report_launch_paths(written, formats))
        if a.json_stdout:
            from .reports.csv_report import json_bytes
            sys.stdout.write(json_bytes(doc).decode("utf-8"))
        elif not a.quiet:
            _human(doc, stats, written)
        return _fail_code(doc, a.fail_on)
    except RunError as e:
        print(e.message, file=sys.stderr)
        log("error", "run", f"{e.code} {e.message}")
        return e.exit_code
    except KeyboardInterrupt:
        print("error: stopped (ABLE-E020)", file=sys.stderr)
        return 4
    except Exception:
        tb = traceback.format_exc()
        try:
            d = log_dir()
            os.makedirs(d, exist_ok=True)
            p = os.path.join(d, "crash-" + datetime.datetime.now().strftime("%Y%m%dT%H%M%S") + ".log")
            with open(p, "w", encoding="utf-8") as fh:
                fh.write(tb)
            print(f"error: internal error (ABLE-E070); crash log {p}", file=sys.stderr)
        except OSError:
            print("error: internal error (ABLE-E070)", file=sys.stderr)
        return 70


if __name__ == "__main__":
    sys.exit(main())
