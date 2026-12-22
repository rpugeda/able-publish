"""Apply S1000D Issue 4.1 change markup snippets to BREX data modules.

Referential id shapes (rfu-NNNN, acr-NNNN, …) come from the program BREX via able.brex_standards.
On apply: query the target file for the last reasonForUpdate id after the rfu- prefix, assign the
next four-digit number in sequence, insert that RFU with the existing RFUs (simplePara = COA prose
only — change markup lives on element attributes), then reference it on the changed elements.
issueType new→changed on first apply; plain-text objectUse / simplePara normalized to single spaces.
"""
import os
import re
import shutil
from xml.sax.saxutils import unescape as xml_unescape

from .brex_standards import StandardsError, load_standards, validate_markup_snippet
from .markup import _rfu_prose


class ApplyError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


ALLOWED_URT = frozenset({"urt02", "urt04", "urt05"} | {f"urt{n}" for n in range(51, 100)})
ALLOWED_CHANGE_TYPE = frozenset({"add", "modify", "delete"})

_COMMENT = re.compile(r"<!--.*?-->", re.S)
_RFU = re.compile(r"<reasonForUpdate\b[^>]*>.*?</reasonForUpdate>", re.S | re.I)
_RULE_OPEN = re.compile(r"<structureObjectRule\b", re.I)
_RULE_CLOSE = re.compile(r"</structureObjectRule\s*>", re.I)
_ATTR_ID = re.compile(r'\bid\s*=\s*"([^"]*)"', re.I)
_DMSTATUS_CLOSE = re.compile(r"</dmStatus\s*>", re.I)
_ISSUETYPE_NEW = re.compile(r'(<dmStatus\b[^>]*\bissueType\s*=\s*")new(")', re.I)
_SIMPLE_PARA = re.compile(r"(<simplePara\b[^>]*>)(.*?)(</simplePara\s*>)", re.S | re.I)
_OBJECT_USE = re.compile(r"(<objectUse\b[^>]*>)(.*?)(</objectUse\s*>)", re.S | re.I)
_CHANGE_MARK = re.compile(r'\bchangeMark\s*=\s*"([^"]*)"', re.I)
_CHANGE_TYPE = re.compile(r'\bchangeType\s*=\s*"([^"]*)"', re.I)
_URT_ATTR = re.compile(r'\bupdateReasonType\s*=\s*"([^"]*)"', re.I)
_UH_ATTR = re.compile(r'\bupdateHighlight\s*=\s*"([^"]*)"', re.I)


def format_rfu_id(n):
    """ABLE default rfu-NNNN (four digits); used when no program layer is loaded."""
    return load_standards(None).format_id("rfu", n)


def validate_rfu_id(rfu_id):
    try:
        return load_standards(None).validate_referential_id(rfu_id, slot="reasonForUpdate_id")
    except StandardsError as e:
        raise ApplyError(e.message) from e


def normalize_plain_text(text):
    return " ".join((text or "").split())


def _norm_path(text):
    """Compare object paths after entity decoding so `&lt;=` in the file matches `<=` from the loader."""
    return normalize_plain_text(xml_unescape(text or ""))


def _normalize_plain_in_xml(fragment, pattern):
    def repl(m):
        return m.group(1) + normalize_plain_text(m.group(2)) + m.group(3)
    return pattern.sub(repl, fragment)


def _rewrite_rfu_id(fragment, old_id, new_id):
    if old_id == new_id:
        return fragment
    return fragment.replace(old_id, new_id)


def validate_and_prepare_snippet(snippet, change_markup=None, existing_xml="", standards=None,
                                 *, reuse_existing=False):
    """Parse snippet, enforce program referential ids and S1000D change markup. Returns (rfu, rule, rfu_id)."""
    std = standards or load_standards(None)
    try:
        rfu, rule, rfu_id = validate_markup_snippet(
            snippet, std, existing_xml, change_markup, reuse_existing=reuse_existing,
        )
    except StandardsError as e:
        raise ApplyError(e.message) from e

    cm = change_markup or {}
    urt_m = _URT_ATTR.search(rfu)
    urt = (cm.get("urt") or (urt_m.group(1) if urt_m else None) or "urt02")
    if urt not in ALLOWED_URT:
        raise ApplyError(f"updateReasonType {urt!r} is not permitted.")
    if urt_m:
        rfu = _URT_ATTR.sub(f'updateReasonType="{urt}"', rfu, count=1)
    else:
        rfu = re.sub(r"<reasonForUpdate\b", f'<reasonForUpdate updateReasonType="{urt}"', rfu, count=1, flags=re.I)

    uh_m = _UH_ATTR.search(rfu)
    if uh_m:
        if uh_m.group(1) != "1":
            rfu = _UH_ATTR.sub('updateHighlight="1"', rfu, count=1)
    else:
        rfu = re.sub(r"(<reasonForUpdate\b[^>]*)(>)", r'\1 updateHighlight="1"\2', rfu, count=1, flags=re.I)

    rfu = _normalize_plain_in_xml(rfu, _SIMPLE_PARA)

    marks = _CHANGE_MARK.findall(rule)
    if not marks:
        raise ApplyError("Change markup must tag at least one element with changeMark.")
    for mk in marks:
        if mk != "1":
            raise ApplyError(f'changeMark must be "1" (add, modify and delete); got {mk!r}.')

    for ct in _CHANGE_TYPE.findall(rule):
        if ct not in ALLOWED_CHANGE_TYPE:
            raise ApplyError(f"changeType {ct!r} is not permitted.")

    open_end = rule.find(">")
    open_tag = rule[: open_end + 1] if open_end >= 0 else rule
    if re.search(r'\bchangeType\s*=\s*"delete"', open_tag, re.I):
        pm = re.search(r"<objectPath\b[^>]*>", rule, re.I)
        if not pm or not re.search(r'\bchangeType\s*=\s*"delete"', pm.group(0), re.I):
            raise ApplyError("Whole-rule delete must tag both structureObjectRule and objectPath.")

    rule = _normalize_plain_in_xml(rule, _OBJECT_USE)
    return rfu, rule, rfu_id


def parse_snippet(snippet):
    if not snippet or not str(snippet).strip():
        raise ApplyError("No change markup to apply.")
    body = _COMMENT.sub("", snippet).strip()
    m = _RFU.search(body)
    if not m:
        raise ApplyError("Change markup is missing reasonForUpdate.")
    rfu = m.group(0).strip()
    rest = (body[:m.start()] + body[m.end():]).strip()
    rule = _extract_first_rule(rest)
    if not rule:
        raise ApplyError("Change markup is missing structureObjectRule.")
    return rfu, rule


def _extract_first_rule(text):
    m = _RULE_OPEN.search(text)
    if not m:
        return None
    start = m.start()
    depth = 0
    i = start
    while True:
        o = _RULE_OPEN.search(text, i)
        c = _RULE_CLOSE.search(text, i)
        if c is None:
            return None
        if o is not None and o.start() < c.start():
            depth += 1
            i = o.end()
            continue
        depth -= 1
        i = c.end()
        if depth == 0:
            return text[start:i].strip()


def _match_rule_span(xml, start):
    depth = 0
    i = start
    while True:
        o = _RULE_OPEN.search(xml, i)
        c = _RULE_CLOSE.search(xml, i)
        if c is None:
            return None
        if o is not None and o.start() < c.start():
            depth += 1
            i = o.end()
            continue
        depth -= 1
        i = c.end()
        if depth == 0:
            return start, i


def _find_rule_span(xml, rule_id=None, object_path=None, source_line=None, object_use=None):
    candidates = []
    for m in _RULE_OPEN.finditer(xml):
        span = _match_rule_span(xml, m.start())
        if span is None:
            continue
        start, end = span
        block = xml[start:end]
        open_tag_end = block.find(">")
        open_tag = block[: open_tag_end + 1] if open_tag_end >= 0 else block
        rid = ""
        im = _ATTR_ID.search(open_tag)
        if im:
            rid = im.group(1)
        path = ""
        pm = re.search(r"<objectPath\b[^>]*>(.*?)</objectPath\s*>", block, re.S | re.I)
        if pm:
            path = _norm_path(pm.group(1))
        use = ""
        um = re.search(r"<objectUse\b[^>]*>(.*?)</objectUse\s*>", block, re.S | re.I)
        if um:
            use = _norm_path(um.group(1))
        line = xml.count("\n", 0, start) + 1
        candidates.append(dict(start=start, end=end, rule_id=rid, object_path=path, object_use=use, line=line))

    if not candidates:
        raise ApplyError("No structureObjectRule elements found in the BREX.")

    if rule_id:
        hits = [c for c in candidates if c["rule_id"] == rule_id]
        if hits:
            if source_line and len(hits) > 1:
                hits.sort(key=lambda c: abs(c["line"] - source_line))
            return hits[0]["start"], hits[0]["end"]

    if object_path:
        want = _norm_path(object_path)
        hits = [c for c in candidates if c["object_path"] == want]
        if hits:
            if object_use and len(hits) > 1:
                want_use = _norm_path(object_use)
                same = [c for c in hits if c["object_use"] == want_use]
                if same:
                    hits = same
            if source_line and len(hits) > 1:
                hits.sort(key=lambda c: abs(c["line"] - source_line))
            return hits[0]["start"], hits[0]["end"]

    if source_line:
        candidates.sort(key=lambda c: abs(c["line"] - source_line))
        return candidates[0]["start"], candidates[0]["end"]

    raise ApplyError("Could not locate the target structureObjectRule in the BREX.")


def _indent_of(xml, pos):
    line_start = xml.rfind("\n", 0, pos) + 1
    m = re.match(r"[ \t]*", xml[line_start:pos])
    return m.group(0) if m else ""


def _reindent_block(block, indent):
    lines = block.strip("\n").splitlines()
    if not lines:
        return indent + block.strip()
    first = lines[0]
    base = len(first) - len(first.lstrip(" \t"))
    out = []
    for ln in lines:
        if not ln.strip():
            out.append("")
            continue
        cur = len(ln) - len(ln.lstrip(" \t"))
        rel = max(0, cur - base)
        out.append(indent + (" " * rel) + ln.lstrip(" \t"))
    return "\n".join(out)


def _rfu_blocks(xml):
    return list(_RFU.finditer(xml or ""))


def _simple_para_text(rfu_block):
    m = _SIMPLE_PARA.search(rfu_block or "")
    return normalize_plain_text(m.group(2)) if m else ""


def _ensure_rfu_prose(rfu_xml, finding_id=None, coa_prose=""):
    """Ensure simplePara is plain COA/finding prose only (no change-markup attribute text)."""
    para = _simple_para_text(rfu_xml)
    prose = normalize_plain_text(coa_prose) if coa_prose else para
    # Strip any legacy annotation sentence left over from older snippets.
    if prose.startswith("Change markup attributes:"):
        parts = prose.split(". ", 1)
        prose = parts[1].strip() if len(parts) > 1 else ""
    new_para = _rfu_prose(prose, finding_id, False)

    def repl(m):
        return m.group(1) + new_para + m.group(3)

    if _SIMPLE_PARA.search(rfu_xml):
        return _SIMPLE_PARA.sub(repl, rfu_xml, count=1)
    return re.sub(
        r"(<reasonForUpdate\b[^>]*>)(\s*)(</reasonForUpdate\s*>)",
        rf"\1\2<simplePara>{new_para}</simplePara>\2\3",
        rfu_xml,
        count=1,
        flags=re.I | re.S,
    )


def _insert_rfu(xml, rfu, rfu_id, standards):
    try:
        standards.validate_referential_id(rfu_id, slot="reasonForUpdate_id")
    except StandardsError as e:
        raise ApplyError(e.message) from e
    if re.search(rf'<reasonForUpdate\b[^>]*\bid\s*=\s*"{re.escape(rfu_id)}"', xml, re.I):
        return xml, False
    # Insert with existing RFUs (after the last reasonForUpdate). If none, before </dmStatus>.
    peers = _rfu_blocks(xml)
    if peers:
        last = peers[-1]
        indent = _indent_of(xml, last.start())
        block = _reindent_block(rfu, indent)
        return xml[: last.end()] + "\n" + block + xml[last.end() :], True
    m = _DMSTATUS_CLOSE.search(xml)
    if not m:
        raise ApplyError("BREX has no dmStatus section for reasonForUpdate.")
    indent = _indent_of(xml, m.start())
    child_indent = indent + "  "
    block = _reindent_block(rfu, child_indent)
    insert = block + "\n" + indent
    return xml[: m.start()] + insert + xml[m.start() :], True


def _set_issue_changed(xml):
    return _ISSUETYPE_NEW.sub(r"\1changed\2", xml, count=1)


_CHANGE_ATTRS = ("changeMark", "changeType", "reasonForUpdateRefIds")
_ELEM = re.compile(r"<([A-Za-z_][\w.\-]*)\b([^>]*?)(/?)\s*>", re.S)


def _change_attrs(attr_text):
    out = {}
    for name in _CHANGE_ATTRS:
        m = re.search(rf'\b{name}\s*=\s*"([^"]*)"', attr_text or "", re.I)
        if m:
            out[name] = m.group(1)
    return out


def _attr_value(attr_text, name):
    m = re.search(rf'\b{name}\s*=\s*"([^"]*)"', attr_text or "", re.I)
    return m.group(1) if m else None


def _set_attr(open_tag, name, value):
    if value is None:
        return open_tag
    piece = f'{name}="{value}"'
    if re.search(rf'\b{name}\s*=\s*"', open_tag, re.I):
        return re.sub(rf'\b{name}\s*=\s*"[^"]*"', piece, open_tag, count=1, flags=re.I)
    if re.search(r"/\s*>$", open_tag):
        return re.sub(r"/\s*>$", " " + piece + "/>", open_tag, count=1)
    return re.sub(r">$", " " + piece + ">", open_tag, count=1)


def _inject_change_attrs(open_tag, attrs):
    """Put change markup on an existing start tag, on the same line."""
    if not attrs:
        return open_tag
    for name in _CHANGE_ATTRS:
        open_tag = re.sub(rf'\s*\b{name}\s*=\s*"[^"]*"', "", open_tag, flags=re.I)
    extra = "".join(f' {name}="{attrs[name]}"' for name in _CHANGE_ATTRS if name in attrs)
    if re.search(r"/\s*>$", open_tag):
        return re.sub(r"/\s*>$", extra + "/>", open_tag, count=1)
    return re.sub(r">$", extra + ">", open_tag, count=1)


def _elements(xml, name):
    """Start-tag spans for `name` inside xml. Paired elements include their inner text."""
    out = []
    for m in _ELEM.finditer(xml or ""):
        if m.group(1).lower() != name.lower():
            continue
        self_closing = m.group(3) == "/"
        if self_closing:
            out.append(dict(attrs=m.group(2), inner=None, open_start=m.start(), open_end=m.end(),
                            end=m.end(), self_closing=True, raw=m.group(0)))
            continue
        close = re.search(rf"</{re.escape(m.group(1))}\s*>", xml[m.end():], re.I)
        if not close:
            continue
        inner_end = m.end() + close.start()
        end = m.end() + close.end()
        out.append(dict(attrs=m.group(2), inner=xml[m.end():inner_end], open_start=m.start(),
                        open_end=m.end(), end=end, self_closing=False, raw=xml[m.start():end]))
    return out


def _element_text(inner):
    if inner is None:
        return ""
    if "\n" in inner:
        return normalize_plain_text(inner)
    return inner.strip()


def _flatten_element(raw):
    return re.sub(r"\s+", " ", (raw or "").strip()).replace(" />", "/>")


def _patch_named(live, snippet, name, *, text=False, flag=False):
    """Copy change markup (and a changed flag or text) onto the live element's start tag."""
    src = _elements(snippet, name)
    dst = _elements(live, name)
    if not src or not dst:
        return live, 0
    src, dst = src[0], dst[0]
    attrs = _change_attrs(src["attrs"])
    extra = {}
    if flag:
        want = _attr_value(src["attrs"], "allowedObjectFlag")
        have = _attr_value(dst["attrs"], "allowedObjectFlag")
        if want is not None and want != have:
            extra["allowedObjectFlag"] = want
    new_inner = None
    if text and not src["self_closing"] and not dst["self_closing"]:
        if _norm_path(_element_text(src["inner"])) != _norm_path(_element_text(dst["inner"])):
            new_inner = _element_text(src["inner"])
    if not attrs and not extra and new_inner is None:
        return live, 0
    open_tag = live[dst["open_start"]:dst["open_end"]]
    if extra:
        for k, v in extra.items():
            open_tag = _set_attr(open_tag, k, v)
    open_tag = _inject_change_attrs(open_tag, attrs)
    if new_inner is None:
        live = live[:dst["open_start"]] + open_tag + live[dst["open_end"]:]
    else:
        close_m = re.search(rf"</{re.escape(name)}\s*>$", live[dst["open_end"]:dst["end"]], re.I)
        close = close_m.group(0) if close_m else f"</{name}>"
        live = live[:dst["open_start"]] + open_tag + new_inner + close + live[dst["end"]:]
    return live, 1 if attrs else 0


def _patch_values(live, snippet):
    """Tag each changed objectValue on its own line. Added values are inserted before the rule close."""
    n = 0
    srcs = _elements(snippet, "objectValue")
    dsts = _elements(live, "objectValue")
    by_value = {}
    for el in dsts:
        key = _norm_path(_attr_value(el["attrs"], "valueAllowed") or "")
        by_value.setdefault(key, el)
    replacements = []
    inserts = []
    for src in srcs:
        attrs = _change_attrs(src["attrs"])
        if not attrs:
            continue
        key = _norm_path(_attr_value(src["attrs"], "valueAllowed") or "")
        dst = by_value.get(key)
        if dst is not None:
            open_tag = _inject_change_attrs(live[dst["open_start"]:dst["open_end"]], attrs)
            replacements.append((dst["open_start"], dst["open_end"], open_tag))
            n += 1
        elif attrs.get("changeType") == "add":
            inserts.append(_flatten_element(src["raw"]))
            n += 1
    for start, end, repl in sorted(replacements, key=lambda r: r[0], reverse=True):
        live = live[:start] + repl + live[end:]
    if inserts:
        close = re.search(r"\n?([ \t]*)</structureObjectRule\s*>\s*$", live, re.I)
        if close:
            indent = close.group(1) or ""
            block = "\n" + "\n".join(indent + line for line in inserts)
            live = live[:close.start()] + block + live[close.start():]
        else:
            live = live + "\n" + "\n".join(inserts)
    return live, n


def _patch_live_rule(live, snippet_rule):
    """Write change markup onto the existing rule lines instead of replacing the rule.

    The element that the course of action changes keeps its line. changeMark, changeType
    and reasonForUpdateRefIds are added to that element's start tag.
    Returns (patched_rule, number_of_marked_elements).
    """
    n = 0
    src_rule = _elements(snippet_rule, "structureObjectRule")
    dst_rule = _elements(live, "structureObjectRule")
    if src_rule and dst_rule:
        attrs = _change_attrs(src_rule[0]["attrs"])
        if attrs:
            open_tag = _inject_change_attrs(live[dst_rule[0]["open_start"]:dst_rule[0]["open_end"]], attrs)
            live = live[:dst_rule[0]["open_start"]] + open_tag + live[dst_rule[0]["open_end"]:]
            n += 1
    live, c = _patch_named(live, snippet_rule, "objectPath", text=True, flag=True)
    n += c
    live, c = _patch_named(live, snippet_rule, "objectUse", text=True)
    n += c
    live, c = _patch_values(live, snippet_rule)
    n += c
    return live, n


def resolve_target_path(finding, change_markup, slots=None, layer_objs=None):
    target_dm = (change_markup or {}).get("target_dm")
    if not target_dm:
        raise ApplyError("Change markup has no target data module.")

    rule = target_rule_info(finding, change_markup)
    layer_name = (rule or {}).get("layer")
    if layer_name and layer_objs and layer_name in layer_objs:
        layer = layer_objs[layer_name]
        if getattr(layer, "path", None):
            return layer.path, getattr(layer, "layer", None) or layer_name
    if layer_name and slots and layer_name in slots:
        slot = slots[layer_name]
        if slot.layer is not None and slot.path:
            return slot.path, slot.name

    if layer_objs:
        for layer in layer_objs.values():
            if getattr(layer, "dmc", None) == target_dm and getattr(layer, "path", None):
                return layer.path, getattr(layer, "layer", None)

    if slots:
        for slot in slots.values():
            if slot.layer is not None and slot.layer.dmc == target_dm and slot.path:
                return slot.path, slot.name

    for item in (finding or {}).get("rules") or []:
        if item.get("brex_dmc") == target_dm and item.get("file"):
            return item["file"], item.get("layer")

    raise ApplyError(f"Could not resolve the file for {target_dm}.")


def target_rule_info(finding, change_markup):
    from .open_at import coa_for_markup, markup_rule
    coa = coa_for_markup(finding, change_markup)
    if coa is not None:
        return markup_rule(finding, coa)
    target_dm = (change_markup or {}).get("target_dm")
    for item in (finding or {}).get("rules") or []:
        if item.get("brex_dmc") == target_dm:
            return item
    return None


def line_shift_event(before, after):
    """(threshold, delta) for one text edit, in the line numbers of `before`.

    A line moves only when it is strictly below the first changed line. A zero
    newline delta leaves every number alone. Returns None when the line count
    does not change.
    """
    before = before or ""
    after = after or ""
    delta = after.count("\n") - before.count("\n")
    if delta == 0:
        return None
    limit = min(len(before), len(after))
    n = 0
    while n < limit and before[n] == after[n]:
        n += 1
    line = before.count("\n", 0, n) + 1
    # The change starts at the beginning of `line` (the line itself moves) when
    # the common prefix ends on a newline, and part-way through `line` otherwise.
    if n == 0 or before[n - 1] == "\n":
        threshold = line - 1
    else:
        threshold = line
    return threshold, delta


def shift_line(original_line, events):
    """Current line for an original line, given (threshold, delta) events in original coordinates.

    Each event is tested against the original line. A running total would treat a later
    edit above this line as if it were below it.
    """
    try:
        original = int(original_line or 0)
    except (TypeError, ValueError):
        return 0
    if original <= 0:
        return 0
    line = original
    for item in events or ():
        threshold, delta = item[0], item[1]
        if original > int(threshold):
            line += int(delta)
    return line if line > 0 else 1


def original_of_current(current, events):
    """Smallest original line that `shift_line` maps onto `current`.

    Used when a new edit is measured in the file as it stands, so it can be
    stored beside earlier events that are all in original-file coordinates.
    """
    try:
        current = int(current)
    except (TypeError, ValueError):
        return 0
    events = list(events or ())
    if not events:
        return current
    slack = sum(abs(int(item[1])) for item in events) + 1
    lo = current - slack
    if lo < 0:
        lo = 0
    for original in range(lo, current + slack + 1):
        if shift_line(original, events) == current:
            return original
    return current


def apply_change_markup(path, change_markup, finding=None, *, backup=True, program_layer=None, standards=None,
                        line_shift=0):
    cm = change_markup or {}
    snippet = cm.get("markup_snippet")
    std = standards or load_standards(program_layer)

    path = os.path.abspath(path)
    if not os.path.isfile(path):
        raise ApplyError(f"BREX file not found: {path}")
    if not os.access(path, os.W_OK):
        raise ApplyError(f"BREX file is not writable: {path}")

    try:
        with open(path, "r", encoding="utf-8") as fh:
            xml = fh.read()
    except OSError as e:
        raise ApplyError(f"Could not read BREX: {e}") from e

    if cm.get("rfu_id"):
        try:
            std.validate_referential_id(cm["rfu_id"], slot="reasonForUpdate_id")
        except StandardsError as e:
            raise ApplyError(e.message) from e

    # Always allocate the next rfu-NNNN from the file’s last reasonForUpdate id (not the snippet’s provisional id).
    cm = dict(cm)
    cm.pop("rfu_id", None)
    finding_id = (finding or {}).get("id")
    rfu, rule, rfu_id = validate_and_prepare_snippet(snippet, cm, xml, standards=std)

    coa_prose = cm.get("rfu_text") or ""
    rfu = _ensure_rfu_prose(rfu, finding_id=finding_id, coa_prose=coa_prose)
    rfu = _normalize_plain_in_xml(rfu, _SIMPLE_PARA)

    info = target_rule_info(finding or {}, cm) or {}
    rule_id = info.get("rule_id")
    if not rule_id:
        im = _ATTR_ID.search(rule)
        rule_id = im.group(1) if im else None
    object_path = info.get("object_path")
    object_use = info.get("object_use")
    source_line = info.get("source_line")

    # Declare the RFU first (with existing RFUs). The insert is above every rule, so line
    # numbers below dmStatus shift by the lines added here.
    before_nl = xml.count("\n")
    xml_rfu, inserted = _insert_rfu(xml, rfu, rfu_id, std)
    rfu_event = line_shift_event(xml, xml_rfu)
    xml2 = _set_issue_changed(xml_rfu) if inserted else xml_rfu
    # issueType new→changed stays on the same line, so it does not move later lines.
    issue_event = line_shift_event(xml_rfu, xml2) if inserted else None
    added_nl = xml2.count("\n") - before_nl
    # line_shift is this finding's own earlier delta (adjusted line minus original source_line).
    # Findings above an edit do not pick up a file-wide total.
    base = source_line + int(line_shift or 0) if source_line else None
    adj_line = (base + added_nl) if base else None

    # A loader-only id (L3-rule-12) is not in the file. Matching it would miss and must not
    # steal a real id, so ignore ids the file does not already declare on a rule.
    reported_rule_id = rule_id or ""
    file_ids = set(re.findall(r'<structureObjectRule\b[^>]*\bid\s*=\s*"([^"]*)"', xml2, re.I))
    if rule_id and rule_id not in file_ids:
        rule_id = None

    start, end = _find_rule_span(
        xml2, rule_id=rule_id, object_path=object_path, source_line=adj_line, object_use=object_use,
    )
    live = xml2[start:end]
    patched, marked = _patch_live_rule(live, rule)
    if marked <= 0:
        # Snippet did not identify an element to tag; keep the previous whole-rule write.
        indent = _indent_of(xml2, start)
        patched = _reindent_block(rule, indent)
    rule_before = xml2
    xml2 = xml2[:start] + patched + xml2[end:]
    rule_event = line_shift_event(rule_before, xml2)
    line_events = []
    for ev in (rfu_event, issue_event, rule_event):
        if ev and ev[1]:
            line_events.append({"threshold": ev[0], "delta": ev[1]})

    bak = None
    if backup:
        bak = path + ".bak"
        try:
            shutil.copy2(path, bak)
        except OSError as e:
            raise ApplyError(f"Could not write backup: {e}") from e

    try:
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(xml2)
    except OSError as e:
        if bak and os.path.isfile(bak):
            try:
                shutil.copy2(bak, path)
            except OSError:
                pass
        raise ApplyError(f"Could not write BREX: {e}") from e

    return dict(path=path, backup=bak, rfu_id=rfu_id, rfu_inserted=inserted,
                rule_id=reported_rule_id, target_dm=cm.get("target_dm"), standards_source=std.source,
                lines_inserted=added_nl, line_events=line_events)