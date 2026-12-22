"""RFC 8785 (JSON Canonicalization Scheme) serialization.

- Object keys are sorted by their UTF-16 code units (RFC 8785 section 3.2.3).
- Numbers are serialized as ECMAScript Number::toString (RFC 8785 section 3.2.2.3): the shortest round-trip
  digits, plain notation for decimal exponents -6..20, exponential notation with an explicit sign otherwise,
  and -0 as 0. Integers outside the IEEE 754 safe range are rejected, as RFC 8785 requires I-JSON numbers.
- Strings use the JSON escapes of RFC 8785 section 3.2.2.2 (control characters as \\b \\t \\n \\f \\r or \\u00xx;
  everything else literal UTF-8).
"""
import json, math
from decimal import Decimal

def es_number(x):
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, int):
        if abs(x) > 2**53:
            raise ValueError(f"integer {x} is outside the IEEE 754 safe range; RFC 8785 does not define its serialization")
        x = float(x)
    if math.isnan(x) or math.isinf(x):
        raise ValueError("NaN and Infinity are not allowed in JSON")
    if x == 0:
        return "0"
    sign = "-" if x < 0 else ""
    # repr() gives the shortest round-trip decimal for a Python float, which is the same digit string ECMAScript uses.
    d = Decimal(repr(abs(x)))
    t = d.as_tuple()
    raw = "".join(map(str, t.digits))
    digits = raw.rstrip("0") or "0"
    n = len(digits) + t.exponent + (len(raw) - len(digits))   # value = 0.digits x 10^n
    k = len(digits)
    if k <= n <= 21:
        s = digits + "0" * (n - k)
    elif 0 < n <= 21:
        s = digits[:n] + "." + digits[n:]
    elif -6 < n <= 0:
        s = "0." + "0" * (-n) + digits
    else:
        e = n - 1
        mant = digits[0] + ("." + digits[1:] if k > 1 else "")
        s = f"{mant}e{'+' if e >= 0 else '-'}{abs(e)}"
    return sign + s

_ESC = {'"': '\\"', "\\": "\\\\", "\b": "\\b", "\t": "\\t", "\n": "\\n", "\f": "\\f", "\r": "\\r"}

def es_string(s):
    out = ['"']
    for ch in s:
        if ch in _ESC:
            out.append(_ESC[ch])
        elif ord(ch) < 0x20:
            out.append("\\u%04x" % ord(ch))
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)

def _utf16_key(k):
    return k.encode("utf-16-be")

def jcs(o):
    if o is None:
        return "null"
    if isinstance(o, bool):
        return "true" if o else "false"
    if isinstance(o, (int, float)):
        return es_number(o)
    if isinstance(o, str):
        return es_string(o)
    if isinstance(o, list):
        return "[" + ",".join(jcs(v) for v in o) + "]"
    if isinstance(o, dict):
        for k in o:
            if not isinstance(k, str):
                raise ValueError("JSON object keys must be strings")
        return "{" + ",".join(es_string(k) + ":" + jcs(o[k]) for k in sorted(o, key=_utf16_key)) + "}"
    raise TypeError(f"not a JSON value: {type(o).__name__}")

def canonical(o):
    return jcs(o).encode("utf-8")
