import textwrap

MAXC = 58

def _tok(s):
    """Split an XML fragment into tokens: comments and elements (with their raw inner text)."""
    import re
    toks = []
    i = 0
    while i < len(s):
        if s.startswith("<!--", i):
            j = s.index("-->", i) + 3
            toks.append(("c", s[i:j])); i = j; continue
        if s[i] == "<":
            j = s.index(">", i)
            tag = s[i:j+1]
            if tag.startswith("</"):
                toks.append(("e", tag))
            elif tag.endswith("/>"):
                toks.append(("s", tag))
            else:
                toks.append(("o", tag))
            i = j + 1; continue
        j = s.find("<", i)
        if j < 0: j = len(s)
        toks.append(("t", s[i:j])); i = j
    return toks

def _split_tag(tag, ind, close):
    """tag like <name a="1" b="2"> ; put each attribute on its own line if too long."""
    import re
    m = re.match(r"<([\w:]+)((?:\s+[\w:]+=\"[^\"]*\")*)\s*(/?)>", tag)
    name, attrs, selfc = m.group(1), m.group(2), m.group(3)
    pad = "  " * ind
    if len(pad + tag) <= MAXC:
        return [pad + tag]
    alist = re.findall(r'[\w:]+=\"[^\"]*\"', attrs)
    out = [f"{pad}<{name}"]
    for k, a in enumerate(alist):
        last = k == len(alist) - 1
        out.append(f"{pad}    {a}{'/' if (last and selfc) else ''}{'>' if last else ''}")
    return out

import re as _re
_XP_BREAK = _re.compile(r"(?<!:)/(?=[\w@*(.])")

def wrap_xpath(text, width):
    """Wrap an XPath only at step boundaries ('/' that starts a step, never inside '::' or a predicate's '::').
    If a single step is longer than the width it stays on one line (never broken inside a token)."""
    return [text]   # R3-5: the stored XPath is one line; display wrapping happens in the GUI at step boundaries only
    cuts = [m.start() for m in _XP_BREAK.finditer(text)]
    if not cuts:
        return [text]
    parts, prev = [], 0
    for c in cuts:
        if c > prev:
            parts.append(text[prev:c])
        prev = c
    parts.append(text[prev:])
    lines, cur = [], ""
    for part in parts:
        if cur and len(cur) + len(part) > width:
            lines.append(cur); cur = part
        else:
            cur += part
    if cur: lines.append(cur)
    return lines

def _tag_name(tag):
    m = _re.match(r"</?([\w:]+)", tag)
    return m.group(1) if m else ""

def format_snippet(s):
    out = []
    ind = 0
    toks = _tok(s)
    k = 0
    while k < len(toks):
        kind, val = toks[k]
        if kind == "c":
            out.append("  " * ind + val)
        elif kind == "t":
            if val.strip():
                pad = "  " * ind
                if k > 0 and _tag_name(toks[k-1][1]) == "objectPath":
                    for line in wrap_xpath(val.strip(), MAXC - len(pad)):
                        out.append(pad + line)
                else:
                    for line in textwrap.wrap(val.strip(), MAXC - len(pad), break_on_hyphens=False):
                        out.append(pad + line)
        elif kind == "s":
            out += _split_tag(val, ind, True)
        elif kind == "o":
            # element with text only?
            if k + 2 < len(toks) and toks[k+1][0] == "t" and toks[k+2][0] == "e":
                pad = "  " * ind
                one = pad + val + toks[k+1][1].strip() + toks[k+2][1]
                if len(one) <= MAXC:
                    out.append(one)
                else:
                    out += _split_tag(val, ind, False)
                    if _tag_name(val) == "objectPath":
                        for line in wrap_xpath(toks[k+1][1].strip(), MAXC - len(pad) - 2):
                            out.append(pad + "  " + line)
                    else:
                        for line in textwrap.wrap(toks[k+1][1].strip(), MAXC - len(pad) - 2, break_on_hyphens=False):
                            out.append(pad + "  " + line)
                    out.append(pad + toks[k+2][1])
                k += 2
            elif k + 1 < len(toks) and toks[k+1][0] == "e":
                out += _split_tag(val[:-1] + "/>", ind, True)
                k += 1
            else:
                out += _split_tag(val, ind, False)
                ind += 1
        elif kind == "e":
            ind -= 1
            out.append("  " * ind + val)
        k += 1
    # collapse blank lines between the two parts to one
    res = []
    for l in out:
        if l.strip() == "" and res and res[-1] == "":
            continue
        res.append(l)
    return "\n".join(res).strip("\n")
