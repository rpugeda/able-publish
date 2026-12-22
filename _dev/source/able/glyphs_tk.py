"""Draw the category glyphs (store tools/glyphs.py shapes, 10 x 10 viewBox, 1.5 stroke) on a tkinter Canvas."""


def _s(x, y, ox, oy, k):
    return ox + x * k, oy + y * k


def draw_glyph(c, key, x, y, size, color, bg=None):
    """Draw glyph `key` with its top-left at (x, y), `size` px square."""
    k = size / 10.0
    P = lambda px, py: _s(px, py, x, y, k)
    sw = max(1.0, 1.5 * k)
    if key in ("conflict", "conflict_full"):
        c.create_oval(*P(0.75, 0.75), *P(9.25, 9.25), fill=color, outline=color)
    elif key == "conflict_partial":
        c.create_oval(*P(1, 1), *P(9, 9), fill="", outline=color, width=sw)
        c.create_arc(*P(1, 1), *P(9, 9), start=90, extent=180, fill=color, outline=color, style="pieslice")
    elif key == "loosening":
        c.create_polygon(*P(1, 8.25), *P(9, 8.25), *P(5, 1.25), fill=color, outline=color)
    elif key == "relaxed":
        c.create_polygon(*P(1, 8.25), *P(9, 8.25), *P(5, 1.25), fill="", outline=color, width=sw, joinstyle="round")
    elif key in ("narrowing", "tightened"):
        c.create_polygon(*P(1, 1.75), *P(9, 1.75), *P(5, 8.75), fill="", outline=color, width=sw, joinstyle="round")
    elif key in ("overlap",):
        c.create_oval(*P(1, 1), *P(9, 9), fill="", outline=color, width=sw)
    elif key == "duplicate":
        c.create_rectangle(*P(0.75, 0.75), *P(6.75, 6.75), fill="", outline=color, width=sw)
        c.create_rectangle(*P(3.25, 3.25), *P(9.25, 9.25), fill=bg or "", outline=color, width=sw)
    elif key == "widening":
        c.create_polygon(*P(3.6, 1.8), *P(0.9, 5), *P(3.6, 8.2), fill=color, outline=color)
        c.create_polygon(*P(6.4, 1.8), *P(9.1, 5), *P(6.4, 8.2), fill=color, outline=color)
    elif key == "hardening":
        c.create_polygon(*P(5, 0.9), *P(9.1, 5), *P(5, 9.1), *P(0.9, 5), fill=color, outline=color)
    elif key == "moved":
        c.create_polygon(*P(5, 1.1), *P(8.9, 5), *P(5, 8.9), *P(1.1, 5), fill="", outline=color, width=sw,
                         joinstyle="round")
    elif key == "added":
        c.create_rectangle(*P(1, 1), *P(9, 9), fill=color, outline=color)
    elif key == "removed":
        c.create_rectangle(*P(1.25, 1.25), *P(8.75, 8.75), fill="", outline=color, width=sw)
    else:
        c.create_oval(*P(1, 1), *P(9, 9), fill="", outline=color, width=sw)


def glyph_key(f):
    if f["category"] == "conflict":
        return "conflict_partial" if f.get("conflict_scope") == "partial" else "conflict_full"
    return f["category"]
