"""Loader and rule index for ABLE Layers mode (DG 3 Loading and Validation, DG 4 The Rule Index).

Reads S1000D Issue 4.1 BREX data modules with the standard library only (xml.parsers.expat), keeps the source
line of every rule, computes the SHA-256 of the file bytes, and raises ABLE-W001 for upper rules whose
objectValue elements omit valueTailoring. An element with changeType="delete", and everything inside it,
is not in force and is left out of the rule index.
"""
import hashlib
import re
import xml.parsers.expat
from dataclasses import dataclass, field


class InputError(Exception):
    def __init__(self, code, message, exit_code):
        super().__init__(message)
        self.code, self.message, self.exit_code = code, message, exit_code


@dataclass
class Rule:
    layer: str
    rule_id: str
    source_line: int
    rules_context: str
    kind: str
    object_path: str
    flag: str
    values: list = field(default_factory=list)        # [(valueAllowed, valueForm, valueTailoring-as-written or None)]
    object_use: str = ""
    excerpt: list = field(default_factory=list)       # [(line, text)]
    order: int = 0

    @property
    def value_pairs(self):
        return [(v[0], v[1]) for v in self.values]

    @property
    def tailoring(self):
        return [v[2] if v[2] is not None else "omitted" for v in self.values]

    def upper_closed(self):
        """DG 6.7: closed catalog only when at least one objectValue is written valueTailoring="closed"."""
        return any(v[2] == "closed" for v in self.values)

    def omits_tailoring(self):
        return bool(self.values) and all(v[2] is None for v in self.values)


@dataclass
class Layer:
    layer: str
    path: str
    sha256: str
    dmc: str
    issue: str
    issued: str
    marking: str
    rules: list
    other_kinds: dict


def _local(name):
    return name.split("}")[-1].split(":")[-1]


def _is_delete(attrs):
    """True when this element carries changeType delete (any case, any namespace prefix)."""
    for k, v in attrs.items():
        if _local(k).lower() == "changetype" and str(v).strip().lower() == "delete":
            return True
    return False


def _dmc(attrs):
    keys = ["modelIdentCode", "systemDiffCode", "systemCode", "subSystemCode", "subSubSystemCode", "assyCode",
            "disassyCode", "disassyCodeVariant", "infoCode", "infoCodeVariant", "itemLocationCode"]
    if not all(k in attrs for k in keys[:3]):
        return ""
    a = {k: attrs.get(k, "") for k in keys}
    return (f"DMC-{a['modelIdentCode']}-{a['systemDiffCode']}-{a['systemCode']}-{a['subSystemCode']}"
            f"{a['subSubSystemCode']}-{a['assyCode']}-{a['disassyCode']}{a['disassyCodeVariant']}-"
            f"{a['infoCode']}{a['infoCodeVariant']}-{a['itemLocationCode']}")


def load_layer(layer, path):
    try:
        with open(path, "rb") as fh:
            data = fh.read()
    except OSError:
        raise InputError("ABLE-E001", f"error: {layer}: file not found", 2)
    sha = hashlib.sha256(data).hexdigest()
    lines = data.decode("utf-8", errors="replace").splitlines()

    p = xml.parsers.expat.ParserCreate()
    stack = []
    state = {
        "root": None, "schema": None, "content_brex": False, "dmc": "", "issue": "", "issued": "",
        "marking": "", "rules": [], "ctx": "", "cur": None, "text_target": None, "in_dmident": False,
        "other": {}, "order": 0, "skip": [],
    }

    def start(name, attrs):
        ln = _local(name)
        parent_skip = bool(state["skip"] and state["skip"][-1])
        state["skip"].append(parent_skip or _is_delete(attrs))
        stack.append(ln)
        if state["skip"][-1]:
            return
        if state["root"] is None:
            state["root"] = ln
            for k, v in attrs.items():
                if _local(k) == "noNamespaceSchemaLocation" or _local(k) == "schemaLocation":
                    state["schema"] = v
        if ln == "dmIdent":
            state["in_dmident"] = True
        if ln == "dmCode" and state["in_dmident"] and not state["dmc"] and len(stack) >= 2 and stack[-2] == "dmIdent":
            state["dmc"] = _dmc(attrs)
        if ln == "issueInfo" and state["in_dmident"] and not state["issue"]:
            state["issue"] = f"{attrs.get('issueNumber', '')}-{attrs.get('inWork', '')}"
        if ln == "issueDate" and not state["issued"]:
            try:
                state["issued"] = f"{int(attrs['year']):04d}-{int(attrs['month']):02d}-{int(attrs['day']):02d}"
            except (KeyError, ValueError):
                pass
        if ln == "security" and "dmStatus" in stack and not state["marking"]:
            parts = []
            for k in ("securityClassification", "caveat", "commercialClassification"):
                if k in attrs:
                    parts.append(f"{k}={attrs[k]}")
            state["marking"] = "; ".join(parts)
        if ln == "brex" and "content" in stack:
            state["content_brex"] = True
        if ln == "contextRules":
            state["ctx"] = attrs.get("rulesContext", "")
        if ln == "structureObjectRule":
            state["order"] += 1
            state["cur"] = Rule(layer=layer, rule_id=attrs.get("id", ""), source_line=p.CurrentLineNumber,
                                rules_context=state["ctx"], kind="structureObjectRule", object_path="", flag="2",
                                order=state["order"])
        if ln == "objectPath" and state["cur"] is not None:
            state["cur"].flag = attrs.get("allowedObjectFlag", "2")
            state["text_target"] = "path"
            state["buf"] = []
        if ln == "objectUse" and state["cur"] is not None:
            state["text_target"] = "use"
            state["buf"] = []
        if ln == "objectValue" and state["cur"] is not None:
            state["cur"].values.append((attrs.get("valueAllowed", ""), attrs.get("valueForm"), attrs.get("valueTailoring")))
        if ln in ("notationRule", "snsRules", "nonContextRule"):
            state["other"][ln] = state["other"].get(ln, 0) + 1

    def chars(text):
        if state["skip"] and state["skip"][-1]:
            return
        if state.get("text_target"):
            state["buf"].append(text)

    def end(name):
        ln = _local(name)
        skipping = state["skip"].pop() if state["skip"] else False
        if skipping:
            if stack:
                stack.pop()
            return
        if ln == "dmIdent":
            state["in_dmident"] = False
        if ln == "objectPath" and state["cur"] is not None and state.get("text_target") == "path":
            state["cur"].object_path = "".join(state["buf"]).strip()
            state["text_target"] = None
        if ln == "objectUse" and state["cur"] is not None and state.get("text_target") == "use":
            state["cur"].object_use = " ".join("".join(state["buf"]).split())
            state["text_target"] = None
        if ln == "structureObjectRule" and state["cur"] is not None:
            r = state["cur"]
            if not r.rule_id:
                r.rule_id = f"{layer}-rule-{r.order}"
            end_line = p.CurrentLineNumber
            r.excerpt = [(i, lines[i - 1]) for i in range(r.source_line, min(end_line, len(lines)) + 1)]
            state["rules"].append(r)
            state["cur"] = None
        if stack:
            stack.pop()

    p.StartElementHandler = start
    p.EndElementHandler = end
    p.CharacterDataHandler = chars
    try:
        p.Parse(data, True)
    except xml.parsers.expat.ExpatError as e:
        raise InputError("ABLE-E002", f"error: {layer}: XML not well formed at line {e.lineno}, column {e.offset}", 2)

    if state["root"] != "dmodule" or not state["content_brex"]:
        raise InputError("ABLE-E004", f"error: {layer}: not a BREX data module", 2)
    schema = state["schema"] or ""
    m = re.search(r"S1000D_(\d)-(\d)", schema)
    if not m or (m.group(1), m.group(2)) != ("4", "1"):
        issue = f"{m.group(1)}.{m.group(2)}" if m else "unknown"
        raise InputError("ABLE-E003", f"error: {layer}: wrong S1000D issue ({issue}); Analytic BREX Layer Evaluator reads Issue 4.1 (4.1.A) only", 2)

    return Layer(layer=layer, path=str(path), sha256=sha, dmc=state["dmc"], issue=state["issue"],
                 issued=state["issued"], marking=state["marking"], rules=state["rules"], other_kinds=state["other"])
