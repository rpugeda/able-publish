"""Generate able/theme_switch_art.py — S1KV 3.0.2 mode-switch frames for the ABLE GUI.

Geometry and motion match S1KV web/app.css (.mode-switch): 33-unit-high art grid, 60×28 CSS px
track, sun left / moon right, clouds sink, stars fade in, randomized shooting-star overlays.

Run on the build box (needs Pillow):  python -B gen_theme_switch_art.py
The GUI itself stays standard-library only (pre-rendered PNGs).
"""
import base64
import io
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from able import theme_switch as TS

SS = 12                      # higher supersampling → sharper Lanczos downsample
MARGIN = 5
FRAMES = 25
IDLE_PHASES = 10             # denser phases; RGBA idle keeps moon/track bit-identical
SCALES = (1.0, 1.25, 1.5, 1.75, 2.0)

DAY_GRAD = ((58, 106, 146), (63, 111, 151), (68, 115, 155))
NIGHT_GRAD = ((44, 47, 102), (41, 44, 94), (35, 38, 79))
SUN_CORE = (255, 208, 46)
MOON_FACE = (214, 215, 217)
CRATER = (179, 179, 179)
CLOUD = (255, 255, 255)


def lerp(a, b, u):
    return tuple(int(round(a[i] + (b[i] - a[i]) * u)) for i in range(len(a)))


def smooth(a, b, u):
    if u <= a:
        return 0.0
    if u >= b:
        return 1.0
    t = (u - a) / (b - a)
    return t * t * (3.0 - 2.0 * t)


def unit(scale):
    """One art-grid unit in supersampled pixels (CSS: 1u = height/33, height = 28*scale)."""
    return (TS.TRACK_CSS_H * scale * SS) / TS.TRACK_H_U


def draw_cloud(d, x, y, w, h, a):
    """S1KV SVG clouds: overlapping circles + base rect (design units already in px)."""
    fill = CLOUD + (a,)
    # Normalize to the big-cloud SVG viewBox 18×10 proportions when w/h match.
    sx, sy = w / 18.0, h / 10.0
    for cx, cy, r in ((4, 7.5, 2.5), (8.8, 5.3, 4.7), (13.8, 7, 3)):
        px, py, pr = x + cx * sx, y + cy * sy, r * (sx + sy) / 2
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=fill)
    d.rectangle([x + 4 * sx, y + 7 * sy, x + 13.8 * sx, y + 10 * sy], fill=fill)


def draw_small_cloud(d, x, y, w, h, a):
    fill = CLOUD + (a,)
    sx, sy = w / 11.0, h / 6.5
    for cx, cy, r in ((2.6, 4.6, 1.9), (5.6, 3.6, 2.9), (8.6, 4.9, 1.6)):
        px, py, pr = x + cx * sx, y + cy * sy, r * (sx + sy) / 2
        d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=fill)
    d.rectangle([x + 2.6 * sx, y + 4.4 * sy, x + 8.6 * sx, y + 6.5 * sy], fill=fill)


def star_specs():
    # (x, y, d) in art-grid u — S1KV .ms-star.s1..s7
    return (
        (13.0, 11.0, 2.4),
        (30.5, 7.5, 1.4),
        (33.0, 20.5, 1.3),
        (7.5, 21.5, 1.3),
        (22.0, 25.5, 1.6),
        (20.5, 5.5, 1.0),
        (3.5, 12.0, 0.9),
    )


def twinkle_opacity(phase, i):
    """0..1 star opacity for idle phase; gentler than S1KV CSS so Tk swaps don't pop."""
    periods = (2.9, 1.7, 3.4, 2.3, 2.6, 1.9, 3.1)
    delays = (0.4, 1.1, 2.6, 0.9, 1.8, 0.7, 2.1)
    t = (phase / IDLE_PHASES) * periods[i] + delays[i]
    # Keep a solid floor so stars never blink out (that read as a glitch on PhotoImage).
    wave = 0.5 + 0.5 * math.sin(t * math.pi * 2 / periods[i])
    return 0.62 + 0.38 * wave


def draw_frame(u, scale, *, direction="fwd", idle_phase=None, meteor=None, meteor_t=0.0):
    """One RGBA frame. u=0 day (sun left), u=1 night (moon right)."""
    u = TS.clamp01(u)
    U = unit(scale)
    tw = TS.TRACK_W_U * U / SS   # display px (pre-SS we work in SS px below)
    th = TS.TRACK_H_U * U / SS
    # Work in supersampled pixels throughout.
    W = int(round((TS.TRACK_W_U * U / SS + 2 * MARGIN * scale)))
    H = int(round((TS.TRACK_H_U * U / SS + 2 * MARGIN * scale)))
    img = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))

    def R(v_u):
        return v_u * U

    mx = MARGIN * scale * SS
    my = MARGIN * scale * SS
    tw_ss = R(TS.TRACK_W_U)
    th_ss = R(TS.TRACK_H_U)
    rad = R(TS.TRACK_H_U / 2.0)

    # Soft drop shadow under the track (S1KV box-shadow). Kept separate so sunk clouds
    # clipped by the pill do not reappear in the exterior.
    shadow_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow_layer)
    sd.rounded_rectangle([mx, my + R(1.2), mx + tw_ss, my + th_ss + R(1.2)], rad,
                         fill=(15, 23, 42, 90))
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(R(1.6)))
    img.alpha_composite(shadow_layer)

    # Day track gradient (wide strips — avoids 1px banding after 256-colour quantize).
    day = Image.new("RGBA", (max(1, int(tw_ss)), max(1, int(th_ss))), (0, 0, 0, 0))
    gd = ImageDraw.Draw(day)
    strips = max(24, int(tw_ss) // 4)
    for si in range(strips):
        f = si / max(1, strips - 1)
        if f < 0.45:
            col = lerp(DAY_GRAD[0], DAY_GRAD[1], f / 0.45)
        else:
            col = lerp(DAY_GRAD[1], DAY_GRAD[2], (f - 0.45) / 0.55)
        x0 = int(si * tw_ss / strips)
        x1 = int((si + 1) * tw_ss / strips)
        gd.rectangle([x0, 0, x1, int(th_ss)], fill=col + (255,))
    mask = Image.new("L", (max(1, int(tw_ss)), max(1, int(th_ss))), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, int(tw_ss) - 1, int(th_ss) - 1], int(th_ss / 2), fill=255)
    track = Image.new("RGBA", img.size, (0, 0, 0, 0))
    track.paste(day, (int(mx), int(my)), mask)
    img.alpha_composite(track)

    # Night overlay opacity follows theme ease (smooth fill — avoid 1px gradient banding).
    night_a = TS.ease_in_out(u)
    if night_a > 0:
        night = Image.new("RGBA", (max(1, int(tw_ss)), max(1, int(th_ss))), (0, 0, 0, 0))
        nd = ImageDraw.Draw(night)
        # Horizontal gradient via wider strips so quantization stays smooth.
        strips = max(24, int(tw_ss) // 4)
        for si in range(strips):
            f = si / max(1, strips - 1)
            if f < 0.5:
                col = lerp(NIGHT_GRAD[0], NIGHT_GRAD[1], f / 0.5)
            else:
                col = lerp(NIGHT_GRAD[1], NIGHT_GRAD[2], (f - 0.5) / 0.5)
            x0 = int(si * tw_ss / strips)
            x1 = int((si + 1) * tw_ss / strips)
            nd.rectangle([x0, 0, x1, int(th_ss)], fill=col + (int(255 * night_a),))
        nt = Image.new("RGBA", img.size, (0, 0, 0, 0))
        nt.paste(night, (int(mx), int(my)), mask)
        img.alpha_composite(nt)

    d = ImageDraw.Draw(img, "RGBA")

    # Stars (left half). Fade with theme; idle_phase twinkles them.
    star_a = night_a
    if star_a > 0.01:
        for i, (sx, sy, sdia) in enumerate(star_specs()):
            tw = twinkle_opacity(idle_phase, i) if idle_phase is not None and u >= 0.98 else 1.0
            a = int(255 * star_a * tw)
            if a <= 0:
                continue
            r = R(sdia / 2.0)
            x = mx + R(sx)
            y = my + R(sy)
            d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
            # Soft bloom.
            if sdia >= 2.0 and a > 80:
                bloom = Image.new("RGBA", img.size, (0, 0, 0, 0))
                ImageDraw.Draw(bloom).ellipse(
                    [x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2],
                    fill=(255, 255, 255, a // 3))
                img.alpha_composite(bloom.filter(ImageFilter.GaussianBlur(R(0.8))))
                d = ImageDraw.Draw(img, "RGBA")
            # Occasional four-point flare on s1 and s3 during idle.
            if idle_phase is not None and i in (0, 2) and u >= 0.98:
                flare_wave = (math.sin((idle_phase / IDLE_PHASES) * math.pi * 2 + i) + 1) * 0.5
                if flare_wave > 0.72:
                    fa = int(a * (flare_wave - 0.72) / 0.28)
                    arm = R(sdia * 2.1)
                    d.line([x - arm, y, x + arm, y], fill=(255, 255, 255, fa), width=max(1, int(R(0.35))))
                    d.line([x, y - arm, x, y + arm], fill=(255, 255, 255, fa), width=max(1, int(R(0.35))))

    # Clouds (right half). Sink based on direction.
    sink = TS.cloud_sink_fwd(u) if direction == "fwd" else TS.cloud_sink_rev(u)
    cloud_a = int(255 * (1.0 - sink * 0.15))  # stay opaque while sliding out
    if sink < 0.999:
        drift = 0.0
        if idle_phase is not None and u <= 0.02:
            drift = R(0.9) * math.sin((idle_phase / IDLE_PHASES) * math.pi * 2)
        dy = sink * R(28.5)
        # small cloud
        draw_small_cloud(d, mx + R(47.2143) + drift * 0.6, my + R(5.5) + dy,
                         R(11), R(6.5), cloud_a)
        # big cloud
        draw_cloud(d, mx + R(48.7143) + drift, my + R(17.5) + dy,
                   R(18), R(10), cloud_a)

    # Shooting star (dark idle only).
    if meteor is not None and u >= 0.95:
        op, tip, scale_x = TS.meteor_pose(meteor, meteor_t)
        if op > 0.02:
            ang = math.radians(meteor["ma"])
            length = R(meteor["ml"] * scale_x)
            # Tip starts at (mx, my) + meteor origin, then travels along angle.
            ox = mx + R(meteor["mx"]) + math.cos(ang) * R(tip)
            oy = my + R(meteor["my"]) + math.sin(ang) * R(tip)
            # Streak points toward travel direction; head at far end.
            hx = ox + math.cos(ang) * length
            hy = oy + math.sin(ang) * length
            # Draw tapered streak as many ellipses.
            steps = max(8, int(length / max(1, R(0.6))))
            for s in range(steps):
                f = s / max(1, steps - 1)
                px = ox + (hx - ox) * f
                py = oy + (hy - oy) * f
                # Tail transparent → head bright.
                a = int(255 * op * (0.15 + 0.85 * f))
                rr = R(0.45) * (0.35 + 0.65 * f)
                d.ellipse([px - rr, py - rr, px + rr, py + rr],
                          fill=(220, 230, 255, a) if f < 0.85 else (255, 255, 255, a))
            # Head glow.
            hr = R(0.9)
            d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=(255, 255, 255, int(255 * op)))

    # Knob wrap: left 3u, top 3u, size 27u; slides 37.7143u when dark.
    kx = mx + R(3.0 + 13.5) + TS.ease_in_out(u) * R(37.7143)
    ky = my + R(3.0 + 13.5)
    kr = R(13.5)

    # Sun glow / rays (fade out as night arrives).
    sun_a = 1.0 - night_a
    if sun_a > 0.02:
        glow = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse(
            [kx - kr * 2.4, ky - kr * 2.4, kx + kr * 2.4, ky + kr * 2.4],
            fill=(255, 214, 150, int(70 * sun_a)))
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(R(3.2))))
        d = ImageDraw.Draw(img, "RGBA")
        # Short rays.
        for ang_deg in range(0, 360, 30):
            ang = math.radians(ang_deg)
            r0, r1 = kr * 1.05, kr * 1.35
            d.line([kx + math.cos(ang) * r0, ky + math.sin(ang) * r0,
                    kx + math.cos(ang) * r1, ky + math.sin(ang) * r1],
                   fill=(255, 224, 170, int(140 * sun_a)), width=max(1, int(R(0.55))))

    # Knob disc: white → moon grey.
    knob_col = lerp((255, 255, 255), MOON_FACE, night_a)
    d.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=knob_col + (255,),
              outline=(255, 255, 255, int(40 + 80 * sun_a)), width=max(1, int(R(0.4))))

    # Sun face — soft radial (many discs + slight blur) matching S1KV .ms-sun gradient.
    if sun_a > 0.02:
        sun = Image.new("RGBA", img.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(sun)
        a = int(255 * sun_a)
        stops = (
            (1.00, (255, 194, 26)),
            (0.90, (255, 208, 46)),
            (0.78, (255, 216, 55)),
            (0.64, (255, 225, 77)),
            (0.48, (255, 235, 120)),
            (0.32, (255, 244, 176)),
            (0.16, (255, 250, 220)),
            (0.06, (255, 253, 240)),
        )
        for fr, col in stops:
            rr = kr * fr
            sd.ellipse([kx - rr, ky - rr, kx + rr, ky + rr], fill=col + (a,))
        # Soften the banding, then re-clip to the knob.
        sun = sun.filter(ImageFilter.GaussianBlur(max(1, int(R(0.55)))))
        clip = Image.new("L", img.size, 0)
        ImageDraw.Draw(clip).ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=int(255 * sun_a))
        out = Image.new("RGBA", img.size, (0, 0, 0, 0))
        out.paste(sun, (0, 0), clip)
        img.alpha_composite(out)
        d = ImageDraw.Draw(img, "RGBA")

    # Moon face + craters (S1KV SVG crater positions on 27×27).
    moon_a = night_a
    if moon_a > 0.02:
        moon = Image.new("RGBA", img.size, (0, 0, 0, 0))
        md = ImageDraw.Draw(moon)
        a = int(255 * moon_a)
        md.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=MOON_FACE + (a,))
        # Craters: (15.6,18.4,r4.3), (8.4,10.8,r2.4), (17.4,7.6,r1.7) on 27×27 → offset from center.
        for cx, cy, cr in ((15.6 - 13.5, 18.4 - 13.5, 4.3),
                           (8.4 - 13.5, 10.8 - 13.5, 2.4),
                           (17.4 - 13.5, 7.6 - 13.5, 1.7)):
            x, y, rr = kx + R(cx), ky + R(cy), R(cr)
            md.ellipse([x - rr, y - rr, x + rr, y + rr], fill=CRATER + (a,))
        # Soft terminator (inset lower-right).
        term = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(term).ellipse(
            [kx - kr * 0.2, ky - kr * 0.1, kx + kr * 1.1, ky + kr * 1.1],
            fill=(29, 31, 66, int(60 * moon_a)))
        moon.alpha_composite(term.filter(ImageFilter.GaussianBlur(R(2.0))))
        # Clip moon to knob circle.
        clip = Image.new("L", img.size, 0)
        ImageDraw.Draw(clip).ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=255)
        out = Image.new("RGBA", img.size, (0, 0, 0, 0))
        out.paste(moon, (0, 0), clip)
        img.alpha_composite(out)
        d = ImageDraw.Draw(img, "RGBA")

    # Inner top shade (S1KV .ms-shade inset) — soft, no hard horizon band.
    band = Image.new("RGBA", (max(1, int(tw_ss)), max(1, int(th_ss))), (0, 0, 0, 0))
    ImageDraw.Draw(band).rectangle([0, 0, int(tw_ss), max(1, int(th_ss * 0.22))], fill=(0, 0, 0, 40))
    band = band.filter(ImageFilter.GaussianBlur(max(2, int(R(2.4)))))
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sh.paste(band, (int(mx), int(my)), mask)
    img.alpha_composite(sh)

    # Clip track contents to the pill (S1KV overflow:hidden); restore only the shadow outside.
    track_mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(track_mask).rounded_rectangle(
        [mx, my, mx + tw_ss - 1, my + th_ss - 1], rad, fill=255)
    clipped = Image.new("RGBA", img.size, (0, 0, 0, 0))
    clipped.paste(img, (0, 0), track_mask)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(shadow_layer)
    out.alpha_composite(clipped)
    img = out
    d = ImageDraw.Draw(img, "RGBA")
    # Night rim.
    if night_a > 0.05:
        d.rounded_rectangle([mx, my, mx + tw_ss - 1, my + th_ss - 1], rad,
                            outline=(190, 200, 255, int(40 * night_a)), width=max(1, int(R(0.75))))

    return img.resize((W, H), Image.LANCZOS)


def _sharpen_plate(img):
    """Light edge restore after the Lanczos downsample. Header plates only."""
    return img.filter(ImageFilter.UnsharpMask(radius=0.8, percent=70, threshold=2))


def _png_b64(img, *, keep_rgba=False):
    """Encode a PNG. Idle/meteor use full RGBA so only changed star pixels differ between
    phases (256-colour re-quantize was remapping the moon and causing the twinkle glitch)."""
    buf = io.BytesIO()
    if keep_rgba:
        img.save(buf, format="PNG", optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii"), img.width, img.height
    q = img.quantize(colors=256, method=2, dither=Image.NONE)
    q.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii"), q.width, q.height


def _chunks(b64):
    return "\n".join(f"        {b64[j:j + 118]!r}" for j in range(0, len(b64), 118))


def _load_switch_art(theme, scale):
    from able import switch_art as SA
    raw = base64.b64decode("".join(SA.ART[f"theme_{theme}@{scale:g}"]))
    return Image.open(io.BytesIO(raw)).convert("RGBA"), SA.META[f"theme_{theme}@{scale:g}"]


def _pad_to(img, w, h):
    if img.size == (w, h):
        return img
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(img, ((w - img.width) // 2, (h - img.height) // 2))
    return out


def main():
    out = ['''"""Pre-rendered S1KV 3.0.2 day/night header-switch frames for the ABLE GUI.
Generated by gen_theme_switch_art.py (Pillow, supersampled %dx, Lanczos). Do not edit by hand.
Transition keys: "fwd:{i}@{scale}" and "rev:{i}@{scale}" (i=0 sun .. %d moon).
Idle keys: "idle:light:{p}@{scale}" / "idle:dark:{p}@{scale}" (p=0..%d).
Meteor keys: "meteor:{seed}:{step}@{scale}" (seed 0..%d, step 0..%d).
Header transition and idle plates are full RGBA with a light unsharp mask.
Meteor frames stay on the unsharpened dark plate. Footer checks stay 256-colour.
META[key] = (shadow margin px, track width px, track height px, image width, image height)."""
''' % (SS, FRAMES - 1, IDLE_PHASES - 1, TS.METEOR_SEEDS - 1, TS.METEOR_STEPS - 1)]

    meta, art = [], []

    def store(key, img, scale, *, keep_rgba=False):
        b64, w, h = _png_b64(img, keep_rgba=keep_rgba)
        m = int(round(MARGIN * scale))
        tw = TS.TRACK_CSS_H * scale * (TS.TRACK_W_U / TS.TRACK_H_U)
        th = TS.TRACK_CSS_H * scale
        meta.append(f"    {key!r}: ({m}, {tw:g}, {th:g}, {w}, {h}),")
        art.append(f"    {key!r}: (\n{_chunks(b64)}\n    ),")

    for scale in SCALES:
        # High-quality endpoints from able.switch_art (same S1KV bake as the footer look).
        sa_light, _sa_meta_l = _load_switch_art("light", scale)
        sa_dark, _sa_meta_d = _load_switch_art("dark", scale)
        canon = draw_frame(0.0, scale, direction="fwd")
        cw, ch = canon.size
        light_base = _pad_to(sa_light, cw, ch)
        dark_base = _pad_to(sa_dark, cw, ch)
        # Same geometry as the plates above. The mask only restores the pill and knob edge.
        light_sharp = _sharpen_plate(light_base)
        dark_sharp = _sharpen_plate(dark_base)

        for direction in ("fwd", "rev"):
            for i in range(FRAMES):
                u = i / (FRAMES - 1)
                if i == 0:
                    img = light_sharp
                elif i == FRAMES - 1:
                    img = dark_sharp
                else:
                    img = _sharpen_plate(draw_frame(u, scale, direction=direction))
                # Full RGBA so a 256-colour remap cannot jitter the opening clip.
                store(f"{direction}:{i}@{scale:g}", img, scale, keep_rgba=True)

        # Light idle: identical high-quality frames (no cloud re-bake shimmer).
        for p in range(IDLE_PHASES):
            store(f"idle:light:{p}@{scale:g}", light_sharp, scale, keep_rgba=True)

        # Dark idle: sharpened plate + soft twinkle; full RGBA so moon/track pixels are
        # bit-identical across phases (only star alphas change).
        dark_idle = dark_sharp.copy()
        u_px = (TS.TRACK_CSS_H * scale) / TS.TRACK_H_U
        mx = (dark_base.width - TS.TRACK_CSS_H * scale * (TS.TRACK_W_U / TS.TRACK_H_U)) / 2
        my = (dark_base.height - TS.TRACK_CSS_H * scale) / 2
        for p in range(IDLE_PHASES):
            frame = dark_idle.copy()
            d = ImageDraw.Draw(frame, "RGBA")
            for i, (sx, sy, sdia) in enumerate(star_specs()):
                tw = twinkle_opacity(p, i)
                a = int(220 * tw)
                r = max(0.55, (sdia / 2.0) * u_px * 0.85)
                x = mx + sx * u_px
                y = my + sy * u_px
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
                if i in (0, 2) and tw > 0.90:
                    arm = r * 1.8
                    fa = int(140 * (tw - 0.90) / 0.10)
                    d.line([x - arm, y, x + arm, y], fill=(255, 255, 255, fa),
                           width=max(1, int(round(u_px * 0.3))))
                    d.line([x, y - arm, x, y + arm], fill=(255, 255, 255, fa),
                           width=max(1, int(round(u_px * 0.3))))
            store(f"idle:dark:{p}@{scale:g}", frame, scale, keep_rgba=True)

        for seed in range(TS.METEOR_SEEDS):
            plan = TS.meteor_plan(seed)
            for step in range(TS.METEOR_STEPS):
                t = step / max(1, TS.METEOR_STEPS - 1)
                frame = dark_base.copy()
                op, tip, scale_x = TS.meteor_pose(plan, t)
                if op > 0.02:
                    d = ImageDraw.Draw(frame, "RGBA")
                    ang = math.radians(plan["ma"])
                    length = plan["ml"] * scale_x * u_px
                    ox = mx + plan["mx"] * u_px + math.cos(ang) * tip * u_px
                    oy = my + plan["my"] * u_px + math.sin(ang) * tip * u_px
                    hx = ox + math.cos(ang) * length
                    hy = oy + math.sin(ang) * length
                    steps_n = max(8, int(length / max(1.0, 0.6 * u_px)))
                    for s in range(steps_n):
                        f = s / max(1, steps_n - 1)
                        px = ox + (hx - ox) * f
                        py = oy + (hy - oy) * f
                        a = int(255 * op * (0.15 + 0.85 * f))
                        rr = 0.45 * u_px * (0.35 + 0.65 * f)
                        d.ellipse([px - rr, py - rr, px + rr, py + rr],
                                  fill=(220, 230, 255, a) if f < 0.85 else (255, 255, 255, a))
                    hr = 0.9 * u_px
                    d.ellipse([hx - hr, hy - hr, hx + hr, hy + hr],
                              fill=(255, 255, 255, int(255 * op)))
                store(f"meteor:{seed}:{step}@{scale:g}", frame, scale, keep_rgba=True)

    # Footer check switches: blend light/dark endpoints at even frame steps.
    from able import switch_art as SA
    check_art = []
    for scale in SCALES:
        for state in ("on", "off"):
            def _load(theme_name, st=state, sc=scale):
                raw = base64.b64decode("".join(SA.ART[f"check_{theme_name}_{st}@{sc:g}"]))
                return Image.open(io.BytesIO(raw)).convert("RGBA")
            day, night = _load("light"), _load("dark")
            for i in range(0, FRAMES, 2):
                u = i / (FRAMES - 1)
                img = Image.blend(day, night, u).quantize(colors=256, method=2, dither=Image.NONE)
                buf = io.BytesIO()
                img.save(buf, format="PNG", optimize=True)
                b64 = base64.b64encode(buf.getvalue()).decode("ascii")
                key = f"check_{state}:{i}@{scale:g}"
                check_art.append(f"    {key!r}: (\n{_chunks(b64)}\n    ),")

    body = (
        "FRAMES_N = %d\nIDLE_PHASES = %d\nMETEOR_SEEDS = %d\nMETEOR_STEPS = %d\n"
        "SCALES = %r\nMETA = {\n%s\n}\nFRAMES = {\n%s\n}\nCHECK_FRAMES = {\n%s\n}\n"
        % (FRAMES, IDLE_PHASES, TS.METEOR_SEEDS, TS.METEOR_STEPS, SCALES,
           "\n".join(meta), "\n".join(art), "\n".join(check_art))
    )
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "able", "theme_switch_art.py")
    with open(path, "w", encoding="ascii") as fh:
        fh.write("".join(out) + body)
    print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
