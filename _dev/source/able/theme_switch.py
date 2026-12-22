"""Pure helpers for the day/night header switch and the light<->dark GUI transition.

Timing and easing match S1KV 3.0.2 (app.css / app.js): 350 ms cubic-bezier(0.4, 0, 0.2, 1)
for the main GUI and the knob; Layer/Iteration slot panels lag one beat (delay 350 ms).
No Tk imports here so the helpers stay unit-testable without a display.
"""

import math
import random

# Main GUI (everything except the Layer/Iteration slot cards) crossfades over this long.
THEME_FADE_MS = 350.0
# Slot panels (theme_slot) start this long after the rest, then fade over the same duration.
PANEL_DELAY_MS = 350.0
PANEL_FADE_MS = 350.0
FRAME_MS = 16

# Idle loop (dark shooting star + star twinkle / light cloud drift).
# ~90 ms keeps twinkle smooth without hammering Tk PhotoImage swaps.
IDLE_MS = 90
METEOR_FIRST_LO, METEOR_FIRST_HI = 1.5, 5.0
METEOR_LO, METEOR_HI = 4.0, 11.0
METEOR_QUIET_MS = 400.0
METEOR_SEEDS = 8
METEOR_STEPS = 8

# S1KV mode-switch art grid: 33 units tall, track 70.7143u wide → 60 x 28 CSS px.
TRACK_W_U = 70.7143
TRACK_H_U = 33.0
TRACK_CSS_H = 28.0


def clamp01(v):
    return 0.0 if v < 0.0 else (1.0 if v > 1.0 else float(v))


def _bezier_x(t, x1, x2):
    # Cubic Bezier X with P0=0, P3=1.
    u = 1.0 - t
    return 3.0 * u * u * t * x1 + 3.0 * u * t * t * x2 + t * t * t


def _bezier_y(t, y1, y2):
    u = 1.0 - t
    return 3.0 * u * u * t * y1 + 3.0 * u * t * t * y2 + t * t * t


def _bezier_dx(t, x1, x2):
    u = 1.0 - t
    return 3.0 * u * u * x1 + 6.0 * u * t * (x2 - x1) + 3.0 * t * t * (1.0 - x2)


def cubic_bezier(u, x1, y1, x2, y2):
    """CSS cubic-bezier(x1,y1,x2,y2) progress for linear input u in 0..1."""
    u = clamp01(u)
    if u <= 0.0:
        return 0.0
    if u >= 1.0:
        return 1.0
    t = u
    for _ in range(10):
        x = _bezier_x(t, x1, x2) - u
        d = _bezier_dx(t, x1, x2)
        if abs(d) < 1e-7:
            break
        t = clamp01(t - x / d)
    return _bezier_y(t, y1, y2)


def ease_in_out(u):
    """S1KV --theme-ease / --ms-ease: cubic-bezier(0.4, 0, 0.2, 1)."""
    return cubic_bezier(u, 0.4, 0.0, 0.2, 1.0)


def main_progress(elapsed_ms):
    """Eased progress 0..1 for the main GUI at elapsed_ms into the transition."""
    return ease_in_out(elapsed_ms / THEME_FADE_MS) if THEME_FADE_MS > 0 else 1.0


def panel_progress(elapsed_ms):
    """Eased progress 0..1 for the trailing Browse/Filter chrome."""
    return ease_in_out((elapsed_ms - PANEL_DELAY_MS) / PANEL_FADE_MS) if PANEL_FADE_MS > 0 else 1.0


def total_ms():
    return PANEL_DELAY_MS + PANEL_FADE_MS


def parse_hex(color):
    """'#RGB' / '#RRGGBB' -> (r, g, b) ints, or None for anything else ('', named colours...)."""
    if not color or not isinstance(color, str) or not color.startswith("#"):
        return None
    h = color[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    if len(h) != 6:
        return None
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        return None


def blend_rgb(a, b, u):
    """Blend two (r, g, b) tuples; u is clamped and the result is rounded to whole steps."""
    u = clamp01(u)
    return (int(round(a[0] + (b[0] - a[0]) * u)),
            int(round(a[1] + (b[1] - a[1]) * u)),
            int(round(a[2] + (b[2] - a[2]) * u)))


def to_hex(rgb):
    return "#%02X%02X%02X" % rgb


def blend_hex(a, b, u):
    """Blend two hex colours, or None when either side cannot be parsed."""
    pa, pb = parse_hex(a), parse_hex(b)
    if pa is None or pb is None:
        return None
    return to_hex(blend_rgb(pa, pb, u))


def switch_frame(u, frames_n):
    """Nearest pre-rendered switch frame index for knob position u (0 = sun, 1 = moon)."""
    if frames_n <= 1:
        return 0
    return int(round(clamp01(u) * (frames_n - 1)))


def header_switch_u(knob_from, knob_to, elapsed_ms, fade_ms):
    """Header-switch frame parameter. Linear in the clip clock.

    Each pre-rendered frame already eases the knob and the night fill, so the
    GUI fade's eased progress must not be applied again. The rest of the
    crossfade still uses main_progress / panel_progress.
    """
    if not fade_ms or fade_ms <= 0:
        linear = 1.0
    else:
        linear = clamp01(float(elapsed_ms) / float(fade_ms))
    return knob_from + (knob_to - knob_from) * linear


def cloud_sink_fwd(u):
    """Cloud sink 0..1 while going light→dark (S1KV: sunk by ~55% of the 350 ms)."""
    u = clamp01(u)
    if u <= 0.0:
        return 0.0
    if u >= 0.55:
        return 1.0
    t = u / 0.55
    # Matches the early-weighted linear() used on .ms-clouds in dark.
    return t * t * (3.0 - 2.0 * t)


def cloud_sink_rev(u):
    """Cloud sink 0..1 while going dark→light (S1KV: stay sunk until ~45%, then rise).

    u is still 0=light .. 1=dark on the baked axis, so sink = 1 - rise(1-u).
    """
    u = clamp01(u)
    # Progress of the light-bound transition (0 at dark, 1 at light).
    p = 1.0 - u
    if p <= 0.45:
        return 1.0
    if p >= 1.0:
        return 0.0
    t = (p - 0.45) / 0.55
    rise = t * t * (3.0 - 2.0 * t)
    return 1.0 - rise


def between(lo, hi, rng=None):
    r = rng if rng is not None else random
    return lo + r.random() * (hi - lo)


def meteor_plan(seed=None):
    """One randomized shooting-star pass (S1KV app.js fireMeteor), values in art-grid u."""
    rng = random.Random(seed) if seed is not None else random
    return {
        "mx": between(2.0, 14.0, rng),
        "my": between(2.5, 8.0, rng),
        "ma": between(18.0, 30.0, rng),
        "ml": between(10.0, 15.0, rng),
        "mt": between(20.0, 30.0, rng),
        "mdur": between(0.60, 0.90, rng),
    }


def meteor_pose(plan, t):
    """Opacity and tip offset (in u) for a meteor at eased progress t 0..1."""
    t = clamp01(t)
    # CSS keyframes: 0% op0, 18% op1, 70% op0.85, 100% op0; translate -6u → mt.
    if t < 0.18:
        opacity = t / 0.18
    elif t < 0.70:
        opacity = 1.0 - (1.0 - 0.85) * ((t - 0.18) / (0.70 - 0.18))
    else:
        opacity = 0.85 * (1.0 - (t - 0.70) / 0.30)
    # Travel uses cubic-bezier(0.22, 0.61, 0.36, 1) on the element; approximate with ease.
    travel = cubic_bezier(t, 0.22, 0.61, 0.36, 1.0)
    scale_x = 0.35 + 0.65 * travel
    tip = -6.0 + (plan["mt"] + 6.0) * travel
    return opacity, tip, scale_x
