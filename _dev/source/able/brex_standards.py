"""Referential-attribute standards from a program BREX (Layer 2), not baked into ABLE.

USAF / program BREX (e.g. DMC-USAF-…-022A-D) constrains many @id values as
prefix + hyphen + four digits, via structureObjectRule valueForm=\"pattern\", e.g.:

  //figure/@id          fig-[0-9]{4}
  //table/@id           tab-[0-9]{4}
  //levelledPara/@id    par-[0-9]{4}
  //proceduralStep/@id  stp-[0-9]{4}
  //crewDrillStep/@id   stp-[0-9]{4}

The same prefix-dash-four-digits form appears in program BREX plain text and in
in-document usage (reasonForUpdate id=\"rfu-0001\", acronymDefinition id=\"acr-0001\").
Those conventions live in the loaded program BREX; ABLE must not hard-code only rfu-.

When a path has no program rule, ABLE falls back to:
  - reasonForUpdate/@id and reasonForUpdateRefIds → rfu-[0-9]{4} (ABLE findings schema)
  - other referential ids → any discovered program prefix pattern, or [a-z]{2,8}-[0-9]{4}
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


ABLE_RFU_PATTERN = "rfu-[0-9]{4}"
ABLE_RFU_EXAMPLE = "rfu-0000"

_PREFIX_FOUR = re.compile(r"^([A-Za-z][A-Za-z0-9]{0,7})-\[0-9\]\{4\}$")
_PREFIX_FOUR_VALUE = re.compile(r"^([A-Za-z][A-Za-z0-9]{0,7})-([0-9]{4})$")
_ATTR_TAIL = re.compile(r"/@([A-Za-z_][\w.-]*)$")
_ELEMENT_OF_ATTR = re.compile(r"/([A-Za-z_][\w.-]*)/@([A-Za-z_][\w.-]*)$")
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_RFU_BLOCK = re.compile(r"<reasonForUpdate\b[^>]*>.*?</reasonForUpdate>", re.S | re.I)
_RULE_OPEN = re.compile(r"<structureObjectRule\b", re.I)
_RULE_CLOSE = re.compile(r"</structureObjectRule\s*>", re.I)
_ATTR_ID = re.compile(r'\bid\s*=\s*"([^"]*)"', re.I)
_RFU_REF = re.compile(r'\breasonForUpdateRefIds\s*=\s*"([^"]*)"', re.I)
_ANY_REF_ATTR = re.compile(
    r'\b(id|reasonForUpdateRefIds|internalRefId|applicRefId|footnoteMark)\s*=\s*"([^"]*)"',
    re.I,
)


class StandardsError(Exception):
    def __init__(self, message):
        super().__init__(message)
        self.message = message


@dataclass
class IdPattern:
    object_path: str
    element: str
    attribute: str
    value_pattern: str
    prefix: str = ""
    source: str = "program"  # program | usage | able_fallback


@dataclass
class ProgramStandards:
    layer_name: str = ""
    dmc: str = ""
    path: str = ""
    source: str = "able_fallback"  # program | mixed | able_fallback
    patterns: list = field(default_factory=list)
    prefixes: dict = field(default_factory=dict)

    def pattern_for(self, element=None, attribute="id"):
        attribute = (attribute or "id").lower()
        el = (element or "").lower()
        hits = [p for p in self.patterns if p.attribute.lower() == attribute]
        if el:
            exact = [p for p in hits if p.element.lower() == el]
            if exact:
                return exact[0]
        if attribute == "reasonforupdaterefids":
            for p in self.patterns:
                if p.element.lower() == "reasonforupdate" and p.attribute.lower() == "id":
                    return p
        return None

    def validate_id(self, value, element=None, attribute="id"):
        value = (value or "").strip()
        if not value:
            return False, f"Empty {attribute} is not allowed."
        p = self.pattern_for(element, attribute)
        if p is None and attribute.lower() in ("id", "reasonforupdaterefids"):
            if self.prefixes and _PREFIX_FOUR_VALUE.match(value):
                return True, ""
            if (element or "").lower() == "reasonforupdate" or attribute.lower() == "reasonforupdaterefids":
                p = IdPattern("//reasonForUpdate/@id", "reasonForUpdate", "id",
                              ABLE_RFU_PATTERN, "rfu", "able_fallback")
        if p is None:
            if _PREFIX_FOUR_VALUE.match(value):
                return True, ""
            return False, (
                f"{value!r} must use program BREX referential form prefix-0000 "
                f"(e.g. rfu-0000, acr-0000, fig-0000)."
            )
        rx = _compile_brex_pattern(p.value_pattern)
        if rx.fullmatch(value):
            return True, ""
        example = f"{p.prefix}-0000" if p.prefix else p.value_pattern
        return False, f"{value!r} must match {p.value_pattern} (e.g. {example})."

    def validate_referential_id(self, value, slot="reasonForUpdate_id", element=None, attribute=None):
        """Validate a referential id. Raises StandardsError on failure; returns value on success.

        slot shortcuts: reasonForUpdate_id, reasonForUpdateRefIds, or element/@attr.
        """
        el, attr = element, attribute
        if slot == "reasonForUpdate_id":
            el, attr = "reasonForUpdate", "id"
        elif slot == "reasonForUpdateRefIds":
            el, attr = "reasonForUpdate", "reasonForUpdateRefIds"
        elif slot and "/" in slot and el is None:
            # e.g. figure/@id
            parts = slot.split("/@")
            if len(parts) == 2:
                el, attr = parts[0].lstrip("/"), parts[1]
        ok, msg = self.validate_id(value, element=el, attribute=attr or "id")
        if not ok:
            raise StandardsError(msg)
        return value

    def format_id(self, prefix, n):
        prefix = (prefix or "").lower()
        n = int(n)
        if n < 0 or n > 9999:
            raise StandardsError(f"sequence {n} outside 0000..9999 for prefix {prefix!r}")
        return f"{prefix}-{n:04d}"

    def last_seq(self, prefix, existing_values):
        """Highest four-digit sequence already used for prefix (e.g. rfu-), or -1 if none."""
        prefix = (prefix or "rfu").lower()
        last = -1
        for v in existing_values or []:
            m = _PREFIX_FOUR_VALUE.match((v or "").strip())
            if m and m.group(1).lower() == prefix:
                last = max(last, int(m.group(2)))
        return last

    def next_id(self, prefix, existing_values, preferred=None, *, reuse_existing=False):
        """Next id in sequence after the last used prefix-NNNN in existing_values.

        preferred is honored only when reuse_existing is True and that id is already present
        (explicit reuse). New allocations always query last used + 1 — they do not fill gaps
        and do not start from 0000 unless the file has no ids yet.
        """
        prefix = (prefix or "rfu").lower()
        used = set()
        for v in existing_values or []:
            m = _PREFIX_FOUR_VALUE.match((v or "").strip())
            if m and m.group(1).lower() == prefix:
                used.add(v.strip())
        if preferred and reuse_existing:
            try:
                self.validate_referential_id(preferred, slot="reasonForUpdate_id")
            except StandardsError:
                preferred = None
            if preferred and preferred in used and preferred.lower().startswith(prefix + "-"):
                return preferred
        n = self.last_seq(prefix, existing_values) + 1
        if n > 9999:
            raise StandardsError(f"No free id left for prefix {prefix!r}")
        return self.format_id(prefix, n)

    def existing_ids_in_xml(self, xml, prefix=None):
        found = []
        for m in _ANY_REF_ATTR.finditer(xml or ""):
            val = m.group(2)
            if not _PREFIX_FOUR_VALUE.match(val):
                continue
            if prefix and not val.lower().startswith(prefix.lower() + "-"):
                continue
            found.append(val)
        return found

    def existing_rfu_ids_in_xml(self, xml):
        """reasonForUpdate/@id values only (authoritative for next rfu-NNNN assignment)."""
        found = []
        for m in _RFU_BLOCK.finditer(xml or ""):
            im = _ATTR_ID.search(m.group(0))
            if not im:
                continue
            val = im.group(1)
            if _PREFIX_FOUR_VALUE.match(val) and val.lower().startswith("rfu-"):
                found.append(val)
        return found


def _compile_brex_pattern(value_allowed):
    raw = (value_allowed or "").strip()
    if raw.startswith("re:"):
        raw = raw[3:]
    return re.compile(f"^(?:{raw})$")


def _path_element_attr(object_path):
    p = (object_path or "").strip()
    m = _ELEMENT_OF_ATTR.search(p)
    if m:
        return m.group(1), m.group(2)
    m = _ATTR_TAIL.search(p)
    if m:
        return "*", m.group(1)
    return None, None


def load_standards(program_layer, *, also_scan_file=True):
    """Build ProgramStandards from a loaded loader.Layer (typically L2 program BREX)."""
    std = ProgramStandards(
        layer_name=getattr(program_layer, "layer", "") or "",
        dmc=getattr(program_layer, "dmc", "") or "",
        path=getattr(program_layer, "path", "") or "",
        source="able_fallback",
    )
    if program_layer is None:
        return _with_able_rfu_fallback(std)

    saw_program = False
    for r in getattr(program_layer, "rules", None) or []:
        el, attr = _path_element_attr(r.object_path)
        if not attr:
            continue
        for value, form, _tail in r.values:
            form = form or ("" if not value else ("pattern" if "[" in (value or "") or (value or "").startswith("re:") else "single"))
            if form != "pattern" and not (value and ("[0-9]" in value or value.startswith("re:"))):
                continue
            raw = value[3:] if (value or "").startswith("re:") else (value or "")
            m = _PREFIX_FOUR.match(raw)
            # Keep non-prefix patterns (NSN etc.) out of referential-id map unless prefix-NNNN.
            if not m and attr.lower() == "id":
                continue
            prefix = m.group(1).lower() if m else ""
            if attr.lower() != "id" and not prefix:
                continue
            pat = IdPattern(
                object_path=r.object_path,
                element=el or "*",
                attribute=attr,
                value_pattern=raw,
                prefix=prefix,
                source="program",
            )
            std.patterns.append(pat)
            if prefix:
                std.prefixes[prefix] = pat
                saw_program = True

    if also_scan_file and std.path:
        try:
            with open(std.path, "r", encoding="utf-8", errors="replace") as fh:
                text = fh.read()
        except OSError:
            text = ""
        for m in re.finditer(r'\bid\s*=\s*"([A-Za-z][A-Za-z0-9]{0,7}-[0-9]{4})"', text):
            val = m.group(1)
            pm = _PREFIX_FOUR_VALUE.match(val)
            if not pm:
                continue
            prefix = pm.group(1).lower()
            if prefix in std.prefixes:
                continue
            start = max(0, m.start() - 80)
            window = text[start:m.start()]
            em = re.search(r"<([A-Za-z_][\w.-]*)\b[^<]*$", window)
            element = em.group(1) if em else "*"
            pat = IdPattern(
                object_path=f"//{element}/@id" if element != "*" else "//@id",
                element=element,
                attribute="id",
                value_pattern=f"{prefix}-[0-9]{{4}}",
                prefix=prefix,
                source="usage",
            )
            std.patterns.append(pat)
            std.prefixes[prefix] = pat
            saw_program = True

    std.source = "program" if saw_program else "able_fallback"
    if saw_program and "rfu" in std.prefixes and std.prefixes["rfu"].source == "able_fallback":
        std.source = "mixed"
    return _with_able_rfu_fallback(std)


def _with_able_rfu_fallback(std):
    if "rfu" not in std.prefixes:
        pat = IdPattern(
            object_path="//reasonForUpdate/@id",
            element="reasonForUpdate",
            attribute="id",
            value_pattern=ABLE_RFU_PATTERN,
            prefix="rfu",
            source="able_fallback",
        )
        std.patterns.append(pat)
        std.prefixes["rfu"] = pat
    else:
        rfu = std.prefixes["rfu"]
        if rfu.element in ("*",) or rfu.source == "usage":
            std.patterns.append(IdPattern(
                object_path="//reasonForUpdate/@id",
                element="reasonForUpdate",
                attribute="id",
                value_pattern=rfu.value_pattern,
                prefix="rfu",
                source=rfu.source,
            ))
    if std.source == "able_fallback" and any(p.source != "able_fallback" for p in std.patterns):
        std.source = "mixed"
    return std


def empty_standards():
    return _with_able_rfu_fallback(ProgramStandards())


def validate_markup_snippet(snippet, standards, existing_xml="", change_markup=None, *, reuse_existing=False):
    """Parse a markup snippet, allocate a unique reasonForUpdate id, rewrite refs.

    Returns (rfu_xml, rule_xml, rfu_id). Raises StandardsError.
    When reuse_existing is True, preferred may match an id already present in existing_xml
    (suitable RFU reuse during apply).
    """
    if not snippet or not str(snippet).strip():
        raise StandardsError("No change markup to apply.")
    body = _COMMENT.sub("", snippet).strip()
    m = _RFU_BLOCK.search(body)
    if not m:
        raise StandardsError("Change markup is missing reasonForUpdate.")
    rfu = m.group(0).strip()
    rest = (body[:m.start()] + body[m.end():]).strip()
    rule = _extract_first_rule(rest)
    if not rule:
        raise StandardsError("Change markup is missing structureObjectRule.")

    cm = change_markup or {}
    im = _ATTR_ID.search(rfu)
    declared = im.group(1) if im else None
    preferred = cm.get("rfu_id") or declared
    # Assign from reasonForUpdate/@id in the file: last used four-digit number + 1.
    existing = standards.existing_rfu_ids_in_xml(existing_xml)
    if not existing:
        existing = [v for v in standards.existing_ids_in_xml(existing_xml, prefix="rfu")
                    if v.lower().startswith("rfu-")]
    rfu_id = standards.next_id("rfu", existing, preferred=preferred, reuse_existing=reuse_existing)
    standards.validate_referential_id(rfu_id, slot="reasonForUpdate_id")

    if declared and declared != rfu_id:
        rfu = rfu.replace(declared, rfu_id)
        rule = rule.replace(declared, rfu_id)
    elif declared is None:
        rfu = re.sub(r"<reasonForUpdate\b", f'<reasonForUpdate id="{rfu_id}"', rfu, count=1, flags=re.I)

    for ref in _RFU_REF.findall(rule):
        for part in ref.split():
            standards.validate_referential_id(part if part == rfu_id else rfu_id, slot="reasonForUpdateRefIds")
            if part != rfu_id:
                rule = rule.replace(part, rfu_id)

    # Any other prefix-NNNN referential attrs in the rule fragment must match program form.
    for attr_name, val in _ANY_REF_ATTR.findall(rule):
        if attr_name.lower() in ("id",) and val == rfu_id:
            continue
        if not _PREFIX_FOUR_VALUE.match(val):
            continue
        ok, msg = standards.validate_id(val, attribute=attr_name)
        if not ok:
            raise StandardsError(msg)

    return rfu, rule, rfu_id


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
