"""Open a BREX file in an editor on the finding's line.

Same contract as S1KV: Cursor and Visual Studio Code take --goto file:line:column,
Notepad++ takes -n and -c. Any other associated program opens the file at the top.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

# A formatted snippet puts each attribute on its own line, so the tag may span lines.
_RULE_OPEN = re.compile(r"<structureObjectRule\b([^>]*)>", re.I)
_ATTR = re.compile(r"""\b(id|changeType)\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)

_LOG = Path(r"C:\Projects\ABLE\.cursor\debug-c3da37.log")
# Cursor first: ABLE is developed in Cursor; then VS Code, then Notepad++.
_LINE_EDITORS = ("cursor.exe", "code.exe", "notepad++.exe")


def debug_log(location, message, data, hypothesis_id):
    # #region agent log
    # Off unless ABLE_DEBUG=1 — hot paths (theme frames, activate) were appending on every tick.
    if os.environ.get("ABLE_DEBUG") != "1":
        return
    try:
        _LOG.parent.mkdir(parents=True, exist_ok=True)
        rec = {"sessionId": "c3da37", "hypothesisId": hypothesis_id, "location": location,
               "message": message, "data": data, "timestamp": __import__("time").time()}
        with _LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
    except OSError:
        pass
    # #endregion


def focus_line(rule):
    """The excerpt line that holds the finding, else the rule's source line."""
    if not rule:
        return 0
    for entry in rule.get("excerpt") or []:
        if isinstance(entry, dict) and entry.get("focus"):
            try:
                return int(entry.get("line") or 0)
            except (TypeError, ValueError):
                return 0
    try:
        return int(rule.get("source_line") or 0)
    except (TypeError, ValueError):
        return 0


def _snippet_attrs(snippet):
    """id and changeType from the first structureObjectRule in a markup snippet."""
    match = _RULE_OPEN.search(snippet or "")
    if not match:
        return "", ""
    found = {}
    for attr in _ATTR.finditer(match.group(1)):
        name = attr.group(1).lower()
        found.setdefault(name, attr.group(2) if attr.group(2) is not None else attr.group(3))
    return found.get("id") or "", (found.get("changetype") or "").strip().lower()


def _coa_for_open(finding, coa=None):
    if coa is not None:
        return coa
    coas = (finding or {}).get("coa") or []
    for item in coas:
        if item.get("recommended"):
            return item
    for item in coas:
        if (item.get("change_markup") or {}).get("target_dm"):
            return item
    return None


def coa_for_markup(finding, change_markup):
    """The course of action that owns this markup, including a copied markup dict."""
    if not change_markup:
        return None
    for item in (finding or {}).get("coa") or []:
        if item.get("change_markup") is change_markup:
            return item
    snippet = change_markup.get("markup_snippet")
    target = change_markup.get("target_dm") or ""
    for item in (finding or {}).get("coa") or []:
        markup = item.get("change_markup") or {}
        if snippet and markup.get("markup_snippet") == snippet and (markup.get("target_dm") or "") == target:
            return item
    return None


def markup_rule(finding, coa=None):
    """The rule the course of action writes.

    The data-module code is not unique when two layers share a BREX. The rule id
    inside the markup snippet names the copy, and a generated id carries the layer
    (`L3-rule-4`). When the same id is still on more than one rule, a deleted
    structureObjectRule is the child copy: the rule that is not the governing layer.
    """
    rules = list((finding or {}).get("rules") or [])
    if not rules:
        return None
    coa = _coa_for_open(finding, coa)
    markup = (coa or {}).get("change_markup") or {}
    target_dm = markup.get("target_dm") or ""
    rule_id, change_type = _snippet_attrs(markup.get("markup_snippet") or "")

    def pick(cands):
        if not cands:
            return None
        if rule_id:
            named = [r for r in cands if r.get("rule_id") == rule_id]
            if len(named) == 1:
                return named[0]
            if len(named) > 1:
                cands = named
            else:
                prefixed = [r for r in cands
                            if r.get("layer") and str(rule_id).startswith(str(r.get("layer")) + "-rule-")]
                if len(prefixed) == 1:
                    return prefixed[0]
        if len(cands) == 1:
            return cands[0]
        if change_type == "delete" and len(cands) > 1:
            governing = (finding or {}).get("governing_layer")
            child = [r for r in cands if r.get("layer") != governing]
            if len(child) == 1:
                return child[0]
        return None

    if target_dm:
        chosen = pick([r for r in rules if r.get("brex_dmc") == target_dm])
        if chosen:
            return chosen
    if rule_id:
        chosen = pick([r for r in rules if r.get("rule_id") == rule_id])
        if chosen:
            return chosen
    if change_type == "delete":
        governing = (finding or {}).get("governing_layer")
        child = next((r for r in reversed(rules) if r.get("layer") != governing), None)
        if child:
            return child
    stronger = (finding or {}).get("stronger_rule")
    strong = stronger.get("layer") if isinstance(stronger, dict) else None
    return next((r for r in rules if r.get("layer") != strong), None) or rules[-1]


def correction_target(finding):
    """(layer, line) of the BREX the recommended change writes, and the finding's line in it."""
    rule = markup_rule(finding)
    if not rule:
        return None
    return rule.get("layer"), focus_line(rule)


def _command_exe(command):
    text = (command or "").strip()
    if text.startswith('"'):
        end = text.find('"', 1)
        return text[1:end] if end > 1 else ""
    return text.split(" ", 1)[0]


def _line_editor_key(name):
    low = Path(name or "").name.lower()
    if low in ("code.exe", "code.cmd"):
        return "code.exe"
    if low in ("cursor.exe", "cursor.cmd"):
        return "cursor.exe"
    if low == "notepad++.exe":
        return "notepad++.exe"
    return ""


def editor_args(command, path, line, column):
    """Args that open path at a line, or None when this program cannot."""
    if line < 1:
        return None
    exe = _command_exe(command)
    if not exe:
        return None
    name = Path(exe).name.lower()
    target = str(path)
    col = column if column > 0 else 1
    if name in ("code.exe", "code.cmd", "cursor.exe", "cursor.cmd"):
        return [exe, "--goto", "%s:%d:%d" % (target, line, col)]
    if name == "notepad++.exe":
        return [exe, "-n%d" % line, "-c%d" % col, target]
    return None


def _open_command(path):
    if sys.platform != "win32":
        return ""
    import winreg
    ext = Path(path).suffix.lower()
    if not ext:
        return ""
    progid = ""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\%s\UserChoice" % ext) as key:
            progid = winreg.QueryValueEx(key, "ProgId")[0] or ""
    except OSError:
        progid = ""
    if not progid:
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, ext) as key:
                progid = winreg.QueryValue(key, "") or ""
        except OSError:
            return ""
    for root, sub in (
        (winreg.HKEY_CURRENT_USER, r"Software\Classes\%s\shell\open\command" % progid),
        (winreg.HKEY_CLASSES_ROOT, r"%s\shell\open\command" % progid),
    ):
        try:
            with winreg.OpenKey(root, sub) as key:
                return winreg.QueryValue(key, "") or ""
        except OSError:
            continue
    return ""


def _open_with_names(ext):
    if sys.platform != "win32" or not ext:
        return []
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Explorer\FileExts\%s\OpenWithList" % ext) as key:
            try:
                order = winreg.QueryValueEx(key, "MRUList")[0] or ""
            except OSError:
                order = ""
            names = []
            if not order:
                index = 0
                while True:
                    try:
                        label, value, _kind = winreg.EnumValue(key, index)
                    except OSError:
                        break
                    index += 1
                    if label != "MRUList" and value:
                        names.append(str(value))
                return names
            for letter in order:
                try:
                    value = winreg.QueryValueEx(key, letter)[0] or ""
                except OSError:
                    continue
                if value:
                    names.append(str(value))
            return names
    except OSError:
        return []


def _app_path(exe_name):
    if sys.platform != "win32" or not exe_name:
        return ""
    import winreg
    sub = r"SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\%s" % exe_name
    for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(root, sub) as key:
                value = winreg.QueryValue(key, "") or ""
        except OSError:
            continue
        if value and Path(value).is_file():
            return str(Path(value))
    return ""


def _known_editor_paths(exe_name):
    local = os.environ.get("LOCALAPPDATA", "")
    program = os.environ.get("ProgramFiles", "")
    program_x86 = os.environ.get("ProgramFiles(x86)", "")
    known = {
        "cursor.exe": [Path(local) / "Programs" / "cursor" / "Cursor.exe"],
        "code.exe": [Path(local) / "Programs" / "Microsoft VS Code" / "Code.exe",
                     Path(program) / "Microsoft VS Code" / "Code.exe"],
        "notepad++.exe": [Path(program) / "Notepad++" / "notepad++.exe",
                          Path(program_x86) / "Notepad++" / "notepad++.exe"],
    }
    return known.get(exe_name, [])


def _resolve_editor(exe_name):
    found = _app_path(exe_name)
    if found:
        return found
    for candidate in (exe_name, Path(exe_name).stem):
        which = shutil.which(candidate)
        if which and Path(which).is_file():
            return which
    for candidate in _known_editor_paths(exe_name):
        if candidate.is_file():
            return str(candidate)
    return ""


def line_editor(ext):
    order = []
    for name in _open_with_names(ext):
        key = _line_editor_key(name)
        if key and key not in order:
            order.append(key)
    for name in _LINE_EDITORS:
        if name not in order:
            order.append(name)
    for name in order:
        resolved = _resolve_editor(name)
        if resolved:
            return resolved
    return ""


def goto_args(path, line, column=1):
    path = Path(path)
    args = editor_args(_open_command(path), path, line, column)
    if args or line < 1:
        return args
    editor = line_editor(path.suffix.lower())
    if not editor:
        return None
    return editor_args('"%s"' % editor, path, line, column)


def launch_file(path, line=0, column=1):
    """Open path. Returns a note when a requested line could not be used."""
    try:
        line = int(line or 0)
        column = int(column or 1)
    except (TypeError, ValueError):
        line, column = 0, 1
    args = goto_args(path, line, column)
    dry = os.environ.get("ABLE_OPEN_DRY") == "1"
    # #region agent log
    debug_log("open_at.py:launch_file", "open", {
        "line": line, "column": column, "goto": bool(args),
        "argv0": (args[0] if args else ""), "gotoSpec": (args[2] if args and len(args) > 2 else ""),
        "dry": dry,
    }, "H2")
    # #endregion
    if args and not dry:
        try:
            subprocess.Popen(args)
            return ""
        except OSError:
            pass
    if args and dry:
        return ""
    if not dry:
        if sys.platform == "win32":
            os.startfile(path)  # noqa: S606
        else:
            subprocess.Popen(["xdg-open", str(path)])
    if line >= 1:
        return "The program associated with this file can't open at a line. The file was opened at the top."
    return ""
