#!/usr/bin/env python3
"""Standalone BREX / XML layout normalizer (stdlib only).

Removes word-wrapping inside tags, indentation, blank lines, and trailing /
non-visible characters. Keeps each DOCTYPE <!ENTITY> on its own line, and puts
element tags on their own lines when mixed content allows. Validates with
expat before writing so output is never malformed XML.

Usage:
  python normalize_brex_xml.py file.xml [more.xml ...]
  python normalize_brex_xml.py --dry-run file.xml
  python normalize_brex_xml.py -o out.xml in.xml
  python normalize_brex_xml.py --stdin < in.xml > out.xml
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import xml.parsers.expat

_TRAIL_INVISIBLE = re.compile(
    r"[ \t\f\v\r\u00a0\u1680\u2000-\u200d\u2028\u2029\u202f\u205f\u3000\ufeff]+$",
    re.MULTILINE,
)
_DOCTYPE_RE = re.compile(
    r"<!DOCTYPE\s+(\w+)(\s+[^[\s>][^>]*)?(\s*\[\s*(.*?)\s*\])?\s*>",
    re.IGNORECASE | re.DOTALL,
)
_ENTITY_DECL_RE = re.compile(r"<!ENTITY\b.*?>", re.IGNORECASE | re.DOTALL)
_OTHER_MARKUPDECL_RE = re.compile(
    r"<!((?:ELEMENT|ATTLIST|NOTATION)\b.*?)>",
    re.IGNORECASE | re.DOTALL,
)
_PI_OR_COMMENT_OR_CDATA = re.compile(
    r"(<!--.*?-->|<!\[CDATA\[.*?\]\]>|<\?.*?\?>)",
    re.DOTALL,
)
_TAG_RE = re.compile(
    r"<(/?[A-Za-z_][\w:.-]*)"
    r"((?:\s+[A-Za-z_][\w:.-]*(?:\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s\"'<>/=]+))?)*\s*)"
    r"(/?)>",
    re.DOTALL,
)
_ATTR_WS_RE = re.compile(r"\s+", re.DOTALL)
_BETWEEN_TAGS_RE = re.compile(r">\s+<")


class NormalizeError(Exception):
    pass


def _validate_xml(data: bytes) -> None:
    p = xml.parsers.expat.ParserCreate()
    try:
        p.Parse(data, True)
    except xml.parsers.expat.ExpatError as e:
        raise NormalizeError(
            f"XML not well formed at line {e.lineno}, column {e.offset}"
        ) from e


def _normalize_doctype(match: re.Match) -> str:
    name = match.group(1)
    ext = (match.group(2) or "").strip()
    subset = match.group(4)
    head = f"<!DOCTYPE {name}" + (f" {ext}" if ext else "")
    if subset is None:
        return head + ">"
    decls = []
    rest = subset
    for rx in (_ENTITY_DECL_RE, _OTHER_MARKUPDECL_RE):
        for m in rx.finditer(rest):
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
    held = []

    def stash(m: re.Match) -> str:
        held.append(m.group(0))
        return f"\x00PH{len(held) - 1}\x00"

    return _PI_OR_COMMENT_OR_CDATA.sub(stash, text), held


def _restore(text: str, held: list) -> str:
    return re.sub(r"\x00PH(\d+)\x00", lambda m: held[int(m.group(1))], text)


def normalize_text(text: str) -> str:
    if text.startswith("\ufeff"):
        text = text[1:]
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _TRAIL_INVISIBLE.sub("", text)
    text = _DOCTYPE_RE.sub(_normalize_doctype, text, count=1)

    protected, held = _protect(text)
    protected = _TAG_RE.sub(_unwrap_tag, protected)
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


def normalize_file(path: str, *, write: bool = True, output: str | None = None) -> bool:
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

    _validate_xml(text.encode("utf-8"))
    normalized = normalize_text(text)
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
    changed = normalized != original
    if not write and output is None:
        return changed

    dest = output or path
    if not changed and output is None:
        return False

    new_raw = normalized.encode("utf-8")
    _validate_xml(new_raw)
    tmp = f"{dest}.able-normalize.tmp"
    with open(tmp, "wb") as fh:
        fh.write(new_raw)
    os.replace(tmp, dest)
    return changed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        description="Normalize BREX/XML layout (unwrap tags, remove indent/trailing junk)."
    )
    ap.add_argument("paths", nargs="*", help="XML file(s) to normalize in place")
    ap.add_argument("-o", "--output", help="Write result to this path (single input only)")
    ap.add_argument("--dry-run", action="store_true", help="Report changes; do not write")
    ap.add_argument("--stdin", action="store_true", help="Read XML from stdin; write to stdout")
    args = ap.parse_args(argv)

    if args.stdin:
        raw = sys.stdin.buffer.read()
        text = raw.decode("utf-8-sig")
        try:
            out = normalize_text(text)
        except NormalizeError as e:
            print(f"error: stdin: {e}", file=sys.stderr)
            return 1
        sys.stdout.buffer.write(out.encode("utf-8"))
        return 0

    if not args.paths:
        ap.error("provide file path(s), or use --stdin")

    if args.output and len(args.paths) != 1:
        ap.error("--output requires exactly one input path")

    status = 0
    for path in args.paths:
        try:
            if args.dry_run:
                changed = normalize_file(path, write=False)
            elif args.output:
                changed = normalize_file(path, write=True, output=args.output)
            else:
                changed = normalize_file(path, write=True)
        except (OSError, NormalizeError) as e:
            print(f"error: {path}: {e}", file=sys.stderr)
            status = 1
            continue
        print(f"{'changed' if changed else 'unchanged'}: {path}"
              + (f" -> {args.output}" if args.output else ""))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
