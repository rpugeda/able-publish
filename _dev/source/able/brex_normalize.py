"""Normalize BREX data-module layout without changing rule intent.

Removes word-wrapping inside tags, indentation, blank lines, and trailing /
non-visible line endings. Keeps each DOCTYPE entity declaration on its own
line when present, and keeps element tags on their own lines when mixed
content does not require otherwise. Validates with expat before writing.
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import xml.parsers.expat

# Trailing junk: ordinary whitespace plus common invisibles.
_TRAIL_INVISIBLE = re.compile(
    r"[ \t\f\v\r\u00a0\u1680\u2000-\u200d\u2028\u2029\u202f\u205f\u3000\ufeff]+$",
    re.MULTILINE,
)
_DOCTYPE_RE = re.compile(
    r"<!DOCTYPE\s+(\w+)(\s+[^[\s>][^>]*)?(\s*\[\s*(.*?)\s*\])?\s*>",
    re.IGNORECASE | re.DOTALL,
)
_ENTITY_DECL_RE = re.compile(
    r"<!ENTITY\b.*?>",
    re.IGNORECASE | re.DOTALL,
)
_OTHER_MARKUPDECL_RE = re.compile(
    r"<!((?:ELEMENT|ATTLIST|NOTATION)\b.*?)>",
    re.IGNORECASE | re.DOTALL,
)
_PI_OR_COMMENT_OR_CDATA = re.compile(
    r"(<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>)",
    re.DOTALL,
)
# Start / empty / end tags, including attribute values that contain '>'.
_TAG_RE = re.compile(
    r"<(/?[A-Za-z_][\w:.-]*)"
    r"((?:\s+[A-Za-z_][\w:.-]*(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s\"'<>/=]+))?)*\s*)"
    r"(/?)>",
    re.DOTALL,
)
_ATTR_WS_RE = re.compile(r"\s+", re.DOTALL)
_BETWEEN_TAGS_RE = re.compile(r">\s+<")


class NormalizeError(Exception):
    """Raised when a BREX file cannot be normalized into well-formed XML."""


def _validate_xml(data: bytes) -> None:
    p = xml.parsers.expat.ParserCreate()
    try:
        p.Parse(data, True)
    except xml.parsers.expat.ExpatError as e:
        raise NormalizeError(
            f"XML not well formed after normalize at line {e.lineno}, column {e.offset}"
        ) from e


def _normalize_doctype(match: re.Match) -> str:
    name = match.group(1)
    ext = (match.group(2) or "").strip()
    subset = match.group(4)
    head = f"<!DOCTYPE {name}" + (f" {ext}" if ext else "")
    if subset is None:
        return head + ">"
    decls: list[str] = []
    rest = subset
    for rx in (_ENTITY_DECL_RE, _OTHER_MARKUPDECL_RE):
        found = list(rx.finditer(rest))
        for m in found:
            decls.append(_ATTR_WS_RE.sub(" ", m.group(0).strip()))
        rest = rx.sub(" ", rest)
    leftover = " ".join(rest.split())
    if leftover:
        decls.append(leftover)
    if not decls:
        return head + ">"
    return f"{head} [\n" + "\n".join(decls) + "\n]>"


def _unwrap_tag(match: re.Match) -> str:
    name, attrs, slash = match.group(1), match.group(2) or "", match.group(3) or ""
    attrs = attrs.strip()
    if attrs:
        attrs = " " + _ATTR_WS_RE.sub(" ", attrs).strip()
    if slash:
        return f"<{name}{attrs}/>"
    return f"<{name}{attrs}>"


def _protect(text: str):
    held: list[str] = []

    def stash(m: re.Match) -> str:
        held.append(m.group(0))
        return f"\x00PH{len(held) - 1}\x00"

    return _PI_OR_COMMENT_OR_CDATA.sub(stash, text), held


def _restore(text: str, held: list[str]) -> str:
    def unstash(m: re.Match) -> str:
        return held[int(m.group(1))]

    return re.sub(r"\x00PH(\d+)\x00", unstash, text)


def normalize_brex_text(text: str) -> str:
    """Return layout-normalized BREX XML text. Raises NormalizeError if invalid."""
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _TRAIL_INVISIBLE.sub("", text)

    text = _DOCTYPE_RE.sub(_normalize_doctype, text, count=1)

    protected, held = _protect(text)
    protected = _TAG_RE.sub(_unwrap_tag, protected)
    # One element per line when possible: collapse markup-only gaps, then split tight >< pairs.
    # Mixed content (text between tags) is left on the same line so rule/prose intent stays intact.
    protected = _BETWEEN_TAGS_RE.sub(">\n<", protected)
    protected = protected.replace("><", ">\n<")

    lines = []
    for line in protected.split("\n"):
        line = _TRAIL_INVISIBLE.sub("", line)
        stripped = line.lstrip(" \t\f\v\u00a0")
        if stripped == "":
            continue
        if stripped.startswith("<") or stripped.startswith("\x00PH"):
            lines.append(stripped)
        else:
            lines.append(line.rstrip(" \t\f\v\u00a0"))
    protected = "\n".join(lines)
    if not protected.endswith("\n"):
        protected += "\n"

    out = _restore(protected, held)
    _validate_xml(out.encode("utf-8"))
    return out


def normalize_brex_file(path: str, *, write: bool = True) -> bool:
    """Normalize a BREX file in place.

    Returns True when the file content changed. Raises NormalizeError / OSError.
    Never writes a result that fails expat well-formedness checks.
    """
    with open(path, "rb") as fh:
        raw = fh.read()

    encoding = "utf-8"
    head = raw[:200].decode("utf-8", errors="replace")
    m = re.search(r"encoding\s*=\s*['\"]([^'\"]+)['\"]", head, re.I)
    if m:
        encoding = m.group(1)
    try:
        text = raw.decode(encoding)
    except LookupError:
        encoding = "utf-8"
        text = raw.decode("utf-8")

    # Refuse to rewrite a source file that is already malformed.
    _validate_xml(text.encode("utf-8"))

    normalized = normalize_brex_text(text)
    if encoding.lower().replace("-", "") not in ("utf8", "utf-8"):
        normalized = re.sub(
            r"(<\?xml\b[^>]*encoding\s*=\s*['\"])([^'\"]+)(['\"])",
            r"\1utf-8\3",
            normalized,
            count=1,
            flags=re.I,
        )
        _validate_xml(normalized.encode("utf-8"))

    original = text.replace("\r\n", "\n").replace("\r", "\n")
    if original.startswith("\ufeff"):
        original = original[1:]
    if normalized == original:
        return False
    if not write:
        return True

    new_raw = normalized.encode("utf-8")
    _validate_xml(new_raw)
    tmp = f"{path}.able-normalize.tmp"
    with open(tmp, "wb") as fh:
        fh.write(new_raw)
    os.replace(tmp, path)
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Normalize BREX XML layout (unwrap, de-indent, trim).")
    ap.add_argument("paths", nargs="+", help="BREX XML file(s)")
    ap.add_argument("--dry-run", action="store_true", help="Report changes without writing")
    args = ap.parse_args(argv)
    status = 0
    for path in args.paths:
        try:
            changed = normalize_brex_file(path, write=not args.dry_run)
        except (OSError, NormalizeError) as e:
            print(f"error: {path}: {e}", file=sys.stderr)
            status = 1
            continue
        print(f"{'changed' if changed else 'unchanged'}: {path}")
    return status


if __name__ == "__main__":
    raise SystemExit(main())
