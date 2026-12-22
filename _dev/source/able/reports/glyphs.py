"""Category glyphs: copies of the Design SVG shapes (store tools/glyphs.py), 10 x 10 viewBox, 1.5 stroke.
Also drawable on a tkinter Canvas for the GUI (drawn at any size by scaling)."""
SHAPES = {
    "conflict": '<circle cx="5" cy="5" r="4.25" fill="currentColor"/>',
    "conflict_full": '<circle cx="5" cy="5" r="4.25" fill="currentColor"/>',
    "conflict_partial": '<circle cx="5" cy="5" r="4" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M5 1a4 4 0 0 0 0 8Z" fill="currentColor"/>',
    "loosening": '<path d="M1 8.25h8L5 1.25Z" fill="currentColor"/>',
    "narrowing": '<path d="M1 1.75h8L5 8.75Z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
    "overlap": '<circle cx="5" cy="5" r="4" fill="none" stroke="currentColor" stroke-width="1.5"/>',
    "duplicate": '<rect x=".75" y=".75" width="6" height="6" fill="none" stroke="currentColor" stroke-width="1.5"/><rect x="3.25" y="3.25" width="6" height="6" fill="none" stroke="currentColor" stroke-width="1.5"/>',
    "widening": '<path d="M3.6 1.8 0.9 5l2.7 3.2Z" fill="currentColor"/><path d="M6.4 1.8 9.1 5 6.4 8.2Z" fill="currentColor"/>',
    "hardening": '<path d="M5 0.9 9.1 5 5 9.1 0.9 5Z" fill="currentColor"/>',
    "added": '<rect x="1" y="1" width="8" height="8" fill="currentColor"/>',
    "removed": '<rect x="1.25" y="1.25" width="7.5" height="7.5" fill="none" stroke="currentColor" stroke-width="1.5"/>',
    "tightened": '<path d="M1 1.75h8L5 8.75Z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
    "relaxed": '<path d="M1 8.25h8L5 1.25Z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
    "moved": '<path d="M5 1.1 8.9 5 5 8.9 1.1 5Z" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>',
}


def svg(key, color, size=10):
    inner = SHAPES.get(key, SHAPES["overlap"])
    return (f'<svg class="g" width="{size}" height="{size}" viewBox="0 0 10 10" aria-hidden="true" '
            f'style="color:{color};vertical-align:-1px">{inner}</svg>')


def glyph_key(f):
    if f["category"] == "conflict" and f.get("conflict_scope") == "partial":
        return "conflict_partial"
    if f["category"] == "conflict":
        return "conflict_full"
    return f["category"]
