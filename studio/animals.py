"""Animals drawn the way they really look: a side view on four legs, with the right body shape, fur colours,
ears, tail, mane, horns or trunk. Original vector art (pycairo), no copied designs.

draw_animal(ctx, kind, x, y, s, t, facing=1, walking=False, baby=False, mood="happy", blink=0.0, mouth=0.0)
  (x, y) = the point on the ground under the middle of the animal, s = its size in px (about its shoulder height).
Used for animal props (studio/draw_more.py) and for animal characters such as Mano the cat (studio/engine.py)."""
import math

import cairo

from draw import ellipse, fill_stroke, hexc

TAU = 2 * math.pi
DARK = hexc("#1E1410")

# body: length (rx), depth (ry), height of the back; legs: thickness, length; head: radius, snout length
SPECIES = {
    "cat": dict(fur="#E9A04B", belly="#F7D9AE", line="#9C5A1E", stripes="#B8661F", rx=0.46, ry=0.2, leg=0.075, legl=0.5,
                head=0.2, snout=0.08, ears="point", tail="long", whiskers=True, eye="#7CB342"),
    "dog": dict(fur="#B97A45", belly="#EED3B1", line="#6E4424", rx=0.5, ry=0.24, leg=0.09, legl=0.55,
                head=0.21, snout=0.16, ears="floppy", tail="up", eye="#3B2412"),
    "lion": dict(fur="#D8A24F", belly="#EFD29C", line="#8A5A20", rx=0.56, ry=0.27, leg=0.11, legl=0.58,
                 head=0.25, snout=0.12, ears="round", tail="tuft", mane="#9A4E16", eye="#7A4A12"),
    "cow": dict(fur="#FAFAF6", belly="#FAFAF6", line="#5A5A5A", rx=0.62, ry=0.32, leg=0.1, legl=0.58,
                head=0.2, snout=0.17, ears="side", tail="tuft", spots="#2B2B2B", horns=True, muzzle="#F2B8B8", eye="#2B1B14"),
    "elephant": dict(fur="#9AA3AE", belly="#AEB6C0", line="#5D6670", rx=0.64, ry=0.38, leg=0.17, legl=0.52,
                     head=0.27, snout=0.0, ears="elephant", tail="thin", trunk=True, eye="#2B1B14"),
    "pig": dict(fur="#F4B3BF", belly="#F9CCD4", line="#B66A7A", rx=0.5, ry=0.27, leg=0.09, legl=0.36,
                head=0.2, snout=0.08, ears="point_down", tail="curl", disc="#EC8FA1", eye="#2B1B14"),
    "bear": dict(fur="#7A5034", belly="#A77A55", line="#43291A", rx=0.56, ry=0.32, leg=0.14, legl=0.48,
                 head=0.23, snout=0.11, ears="round_small", tail="stub", muzzle="#C9A17A", eye="#1E1410"),
    "panda": dict(fur="#F6F6F2", belly="#F6F6F2", line="#3A3A3A", rx=0.54, ry=0.32, leg=0.14, legl=0.46,
                  head=0.24, snout=0.09, ears="round_small", tail="stub", dark="#262626", eye="#1E1410"),
    "goat": dict(fur="#EDE6DA", belly="#F7F2EA", line="#7A6E60", rx=0.46, ry=0.22, leg=0.07, legl=0.58,
                 head=0.17, snout=0.14, ears="side", tail="stub", horns=True, beard=True, eye="#6B4A1C"),
}
ALIASES = {"kitten": "cat", "puppy": "dog", "cub": "lion", "calf": "cow"}


def _shade(c, k):
    return (c[0] * k, c[1] * k, c[2] * k, c[3] if len(c) > 3 else 1.0)


def _leg(ctx, x0, y0, ln, w, swing, color, line, hoof=None):
    x1 = x0 + math.sin(swing) * ln * 0.5
    y1 = y0 + ln * 0.5
    x2 = x1 + math.sin(swing * 0.4) * ln * 0.5
    y2 = y0 + ln
    ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    for c, ww in ((line, w * 1.25), (color, w)):
        ctx.set_source_rgba(*c); ctx.set_line_width(ww)
        ctx.move_to(x0, y0); ctx.line_to(x1, y1); ctx.line_to(x2, y2 - w * 0.4); ctx.stroke()
    if hoof:
        ctx.rectangle(x2 - w * 0.55, y2 - w * 0.55, w * 1.1, w * 0.55); ctx.set_source_rgba(*hoof); ctx.fill()
    else:
        ellipse(ctx, x2 + w * 0.15, y2 - w * 0.3, w * 0.62, w * 0.32); fill_stroke(ctx, color, line, w * 0.18)


def draw_animal(ctx, kind, x, y, s, t, facing=1, walking=False, baby=False, mood="happy", blink=0.0, mouth=0.0, lift=0.0):
    kind = ALIASES.get(kind, kind)
    sp = SPECIES.get(kind)
    if sp is None:
        return False
    fur, belly, line = hexc(sp["fur"]), hexc(sp["belly"]), hexc(sp["line"])
    far = _shade(fur, 0.82)
    lw = s * 0.018
    # babies: bigger head, shorter legs, no mane / horns
    hk = 1.3 if baby else 1.0
    legl = sp["legl"] * (0.85 if baby else 1.0)
    rx, ry = sp["rx"], sp["ry"]
    breathe = 1 + 0.015 * math.sin(t * 2.2)
    # ground shadow
    ellipse(ctx, x, y, s * rx * 1.05, s * 0.06); ctx.set_source_rgba(0, 0, 0, 0.15); ctx.fill()
    ctx.save()
    ctx.translate(x, y - lift)
    ctx.scale(facing * s, s)
    by = -(legl + ry * 0.55)  # body centre height
    ph = t * 7.0
    sw = (lambda k: math.sin(ph + k) * 0.42) if walking else (lambda k: 0.0)
    hoof = hexc("#3A2E28") if kind in ("cow", "goat", "pig") else None
    legw = sp["leg"] * (1.1 if baby else 1.0)
    lx = rx * 0.62
    # far legs (darker, behind the body)
    for k, px in ((math.pi, lx), (0.0, -lx)):
        _leg(ctx, px + 0.1, by + ry * 0.3, legl + ry * 0.25, legw, sw(k) if walking else (0.1 if px > 0 else -0.08), far, line, hoof)
    # tail
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    tx, ty = -rx * 0.95, by - ry * 0.35
    wag = math.sin(t * (6 if kind == "dog" else 2.2)) * 0.12
    tail = sp["tail"]
    ctx.new_path()
    if tail == "long":  # cat: long, curving up
        ctx.move_to(tx, ty); ctx.curve_to(tx - 0.3, ty + 0.05, tx - 0.35 + wag, ty - 0.35, tx - 0.18 + wag, ty - 0.45)
        w = 0.06
    elif tail == "up":
        ctx.move_to(tx, ty); ctx.curve_to(tx - 0.15, ty - 0.08, tx - 0.22 + wag, ty - 0.2, tx - 0.2 + wag * 1.5, ty - 0.32)
        w = 0.06
    elif tail in ("tuft", "thin"):
        ctx.move_to(tx, ty); ctx.curve_to(tx - 0.12, ty + 0.1, tx - 0.18 + wag, ty + 0.3, tx - 0.15 + wag, ty + 0.45)
        w = 0.035
    elif tail == "curl":
        ctx.move_to(tx, ty); ctx.curve_to(tx - 0.12, ty - 0.12, tx - 0.02, ty - 0.18, tx - 0.08, ty - 0.08)
        w = 0.03
    else:  # stub
        ctx.move_to(tx, ty); ctx.line_to(tx - 0.06, ty - 0.02)
        w = 0.08
    p = ctx.copy_path()
    ctx.set_source_rgba(*line); ctx.set_line_width(w * 1.4); ctx.stroke()
    ctx.append_path(p); ctx.set_source_rgba(*fur); ctx.set_line_width(w); ctx.stroke()
    if tail == "tuft":
        ellipse(ctx, tx - 0.15 + wag, ty + 0.47, 0.05, 0.08); ctx.set_source_rgba(*hexc(sp.get("mane", "#3A2E28"))); ctx.fill()
    # body
    ctx.save(); ctx.translate(0, by); ctx.scale(1, breathe)
    ctx.move_to(-rx, 0)
    ctx.curve_to(-rx, -ry * 1.05, rx * 0.2, -ry * 1.15, rx * 0.85, -ry * 0.85)  # back
    ctx.curve_to(rx * 1.1, -ry * 0.5, rx * 1.05, ry * 0.6, rx * 0.7, ry * 0.85)  # chest
    ctx.curve_to(rx * 0.2, ry * 1.1, -rx * 0.5, ry * 1.05, -rx * 0.85, ry * 0.7)  # belly
    ctx.curve_to(-rx * 1.05, ry * 0.4, -rx * 1.02, ry * 0.15, -rx, 0); ctx.close_path()
    body = ctx.copy_path()
    fill_stroke(ctx, fur, line, lw / s)
    ctx.save(); ctx.append_path(body); ctx.clip()
    ellipse(ctx, 0, ry * 0.95, rx * 0.8, ry * 0.45); ctx.set_source_rgba(*belly); ctx.fill()  # lighter belly
    if sp.get("stripes"):
        ctx.set_source_rgba(*hexc(sp["stripes"], 0.75)); ctx.set_line_width(0.035)
        for k in range(5):
            xx = -rx * 0.7 + k * rx * 0.3
            ctx.move_to(xx, -ry * 1.1); ctx.curve_to(xx + 0.03, -ry * 0.6, xx - 0.02, -ry * 0.3, xx + 0.02, -ry * 0.05); ctx.stroke()
    if sp.get("spots"):
        ctx.set_source_rgba(*hexc(sp["spots"]))
        for (sx_, sy_, r) in ((-0.35, -0.12, 0.14), (0.15, -0.2, 0.11), (0.38, 0.05, 0.08), (-0.05, 0.12, 0.07)):
            ctx.save(); ctx.translate(sx_ * rx / 0.62, sy_); ctx.rotate(0.4); ellipse(ctx, 0, 0, r * 1.3, r); ctx.restore(); ctx.fill()
    if kind == "panda":
        ellipse(ctx, rx * 0.45, -ry * 0.2, rx * 0.38, ry * 1.2); ctx.set_source_rgba(*hexc(sp["dark"])); ctx.fill()  # shoulder band
    ctx.restore()
    ctx.restore()
    # near legs
    nleg = hexc(sp["dark"]) if kind == "panda" else fur
    for k, px in ((0.0, lx), (math.pi, -lx)):
        _leg(ctx, px, by + ry * 0.35, legl + ry * 0.2, legw, sw(k), nleg, line, hoof)
    # neck + head
    hr = sp["head"] * hk
    bob = math.sin(t * 2.0) * 0.01 + (math.sin(ph * 2) * 0.015 if walking else 0)
    hx, hy = rx * 0.98, by - ry * 1.0 - hr * 0.55 + bob
    if kind == "elephant":
        hx, hy = rx * 0.95, by - ry * 0.45 + bob
    ctx.move_to(rx * 0.55, by - ry * 0.85); ctx.line_to(hx - hr * 0.3, hy - hr * 0.5); ctx.line_to(hx + hr * 0.2, hy + hr * 0.6)
    ctx.line_to(rx * 0.9, by + ry * 0.1); ctx.close_path(); fill_stroke(ctx, fur, line, lw / s)
    if sp.get("mane") and not baby:  # lion's mane: a ring of thick, shaggy tufts
        mc = hexc(sp["mane"])
        # the mane also covers the neck and chest
        ellipse(ctx, hx - hr * 0.5, hy + hr * 0.9, hr * 1.1, hr * 1.4); ctx.set_source_rgba(*mc); ctx.fill()
        n = 22
        for i in range(n):
            a = i * TAU / n + math.sin(t * 1.5 + i) * 0.02
            rr = hr * (1.85 + 0.2 * math.sin(i * 2.3))
            ctx.move_to(hx - 0.02, hy + 0.02)
            ctx.line_to(hx + math.cos(a - 0.2) * rr * 0.75, hy + math.sin(a - 0.2) * rr * 0.75)
            ctx.curve_to(hx + math.cos(a - 0.05) * rr * 0.95, hy + math.sin(a - 0.05) * rr * 0.95,
                         hx + math.cos(a + 0.08) * rr * 1.02, hy + math.sin(a + 0.08) * rr * 1.02,
                         hx + math.cos(a + 0.12) * rr, hy + math.sin(a + 0.12) * rr)
            ctx.line_to(hx + math.cos(a + 0.2) * rr * 0.75, hy + math.sin(a + 0.2) * rr * 0.75)
            ctx.close_path()
        ctx.set_source_rgba(*mc); ctx.fill()
        ellipse(ctx, hx - 0.02, hy + 0.02, hr * 1.45, hr * 1.5); ctx.set_source_rgba(*_shade(mc, 1.2)); ctx.fill()
    # ears (behind the head)
    ears = sp["ears"]
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    if ears == "elephant":
        flap = math.sin(t * 2.5) * 0.04
        ctx.move_to(hx - hr * 0.3, hy - hr * 0.7)
        ctx.curve_to(hx - hr * 1.6 - flap, hy - hr * 1.0, hx - hr * 1.7 - flap, hy + hr * 0.9, hx - hr * 0.7, hy + hr * 1.1)
        ctx.curve_to(hx - hr * 0.4, hy + hr * 0.4, hx - hr * 0.2, hy, hx - hr * 0.3, hy - hr * 0.7); ctx.close_path()
        fill_stroke(ctx, _shade(fur, 0.95), line, lw / s)
    elif ears in ("point", "round", "round_small"):
        ec = hexc(sp["dark"]) if kind == "panda" else fur
        for dx in (-0.35, 0.15):
            if ears == "point":
                ctx.move_to(hx + dx * hr - hr * 0.25, hy - hr * 0.6); ctx.line_to(hx + dx * hr, hy - hr * 1.35); ctx.line_to(hx + dx * hr + hr * 0.3, hy - hr * 0.55)
                ctx.close_path(); fill_stroke(ctx, ec, line, lw / s)
                ctx.move_to(hx + dx * hr - hr * 0.12, hy - hr * 0.68); ctx.line_to(hx + dx * hr, hy - hr * 1.1); ctx.line_to(hx + dx * hr + hr * 0.15, hy - hr * 0.65)
                ctx.close_path(); ctx.set_source_rgba(*hexc("#F2A7A7")); ctx.fill()
            else:
                er = hr * (0.3 if ears == "round" else 0.32)
                ctx.arc(hx + dx * hr, hy - hr * 0.8, er, 0, TAU); fill_stroke(ctx, ec, line, lw / s)
    elif ears == "point_down":
        for dx in (-0.3, 0.2):
            ctx.move_to(hx + dx * hr - hr * 0.2, hy - hr * 0.7); ctx.line_to(hx + dx * hr + hr * 0.4, hy - hr * 1.15); ctx.line_to(hx + dx * hr + hr * 0.35, hy - hr * 0.5)
            ctx.close_path(); fill_stroke(ctx, _shade(fur, 0.95), line, lw / s)
    # head
    ctx.save(); ctx.translate(hx, hy)
    if kind in ("cow", "goat", "dog"):
        ctx.rotate(0.35 if kind != "dog" else 0.15)  # long faces point down a bit
    ellipse(ctx, 0, 0, hr * 1.05, hr); fill_stroke(ctx, fur, line, lw / s)
    if kind == "panda":
        for dx in (0.05, 0.5):
            ctx.save(); ctx.translate(dx * hr, -hr * 0.1); ctx.rotate(-0.5); ellipse(ctx, 0, 0, hr * 0.2, hr * 0.28); ctx.restore()
            ctx.set_source_rgba(*hexc(sp["dark"])); ctx.fill()
    if sp.get("stripes"):
        ctx.set_source_rgba(*hexc(sp["stripes"], 0.75)); ctx.set_line_width(0.02)
        for dx in (-0.25, 0.0, 0.25):
            ctx.move_to(dx * hr, -hr * 0.95); ctx.line_to(dx * hr * 0.8, -hr * 0.6); ctx.stroke()
    # snout / muzzle
    sn = sp["snout"] * hk ** 0.3
    if kind == "pig":
        ellipse(ctx, hr * 0.95, hr * 0.15, hr * 0.22, hr * 0.3); fill_stroke(ctx, hexc(sp["disc"]), line, lw / s)
        for dy in (0.05, 0.25):
            ellipse(ctx, hr * 1.0, hr * dy, hr * 0.05, hr * 0.07); ctx.set_source_rgba(*_shade(hexc(sp["disc"]), 0.5)); ctx.fill()
    elif sn > 0:
        mc = hexc(sp.get("muzzle", sp["belly"]))
        ellipse(ctx, hr * 0.7 + sn * 0.5, hr * 0.3, hr * 0.38 + sn * 0.6, hr * 0.38); fill_stroke(ctx, mc, line, lw / s)
        ellipse(ctx, hr * 0.7 + sn * 1.05, hr * 0.12, hr * 0.13, hr * 0.09); ctx.set_source_rgba(*(hexc("#E58A8A") if kind == "cat" else DARK)); ctx.fill()  # nose
        ctx.set_source_rgba(*_shade(line, 0.8)); ctx.set_line_width(0.012)
        mo = 0.12 * mouth if mood != "sad" else 0.0
        ctx.move_to(hr * 0.7 + sn * 1.0, hr * 0.22); ctx.line_to(hr * 0.7 + sn * 0.9, hr * 0.42)
        ctx.curve_to(hr * 0.6 + sn * 0.6, hr * (0.5 + mo), hr * 0.5, hr * (0.48 + mo), hr * 0.45, hr * 0.42); ctx.stroke()
    if sp.get("whiskers"):
        ctx.set_source_rgba(1, 1, 1, 0.9); ctx.set_line_width(0.007)
        for k in (-1, 0, 1):
            ctx.move_to(hr * 0.75 + sn * 0.6, hr * 0.32); ctx.line_to(hr * 1.45 + sn, hr * (0.25 + k * 0.12)); ctx.stroke()
    if sp.get("beard") and not baby:
        ctx.move_to(hr * 0.6, hr * 0.6); ctx.line_to(hr * 0.75, hr * 1.1); ctx.line_to(hr * 0.9, hr * 0.6); ctx.close_path()
        ctx.set_source_rgba(*_shade(fur, 0.85)); ctx.fill()
    # trunk
    if sp.get("trunk"):
        swing = math.sin(t * 1.8) * 0.06
        ctx.move_to(hr * 0.7, hr * 0.0)
        ctx.curve_to(hr * 1.3, hr * 0.4, hr * 1.1 + swing, hr * 1.6, hr * 1.35 + swing, hr * 2.2)
        p = ctx.copy_path()
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_source_rgba(*line); ctx.set_line_width(hr * 0.42); ctx.stroke()
        ctx.append_path(p); ctx.set_source_rgba(*fur); ctx.set_line_width(hr * 0.34); ctx.stroke()
        if not baby:  # small tusk
            ctx.move_to(hr * 0.75, hr * 0.5); ctx.curve_to(hr * 1.0, hr * 0.8, hr * 1.2, hr * 0.8, hr * 1.3, hr * 0.65)
            ctx.set_source_rgba(*hexc("#FFF8E6")); ctx.set_line_width(hr * 0.1); ctx.stroke()
    # eye (one, side view): coloured iris, dark pupil, light catch
    ex, ey = hr * 0.42, -hr * 0.18
    er = hr * (0.16 if baby else 0.13)
    if mood == "sleep" or blink > 0.85:
        ctx.set_source_rgba(*DARK); ctx.set_line_width(0.012)
        ctx.arc(ex, ey, er, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
    else:
        ellipse(ctx, ex, ey, er, er * 1.05 * (1 - blink * 0.9)); fill_stroke(ctx, hexc("#FFFFFF"), _shade(line, 0.7), 0.006)
        ellipse(ctx, ex + er * 0.15, ey, er * 0.75, er * 0.8 * (1 - blink * 0.9)); ctx.set_source_rgba(*hexc(sp.get("eye", "#3B2412"))); ctx.fill()
        ellipse(ctx, ex + er * 0.2, ey, er * (0.22 if kind == "cat" else 0.4), er * 0.6 * (1 - blink * 0.9)); ctx.set_source_rgba(*DARK); ctx.fill()
        ctx.arc(ex + er * 0.35, ey - er * 0.35, er * 0.18, 0, TAU); ctx.set_source_rgba(1, 1, 1, 0.95); ctx.fill()
        if mood == "sad":
            ctx.set_source_rgba(*_shade(line, 0.7)); ctx.set_line_width(0.012)
            ctx.move_to(ex - er * 1.2, ey - er * 1.1); ctx.line_to(ex + er * 0.8, ey - er * 1.6); ctx.stroke()
    ctx.restore()
    # side ears (cow, goat) and floppy ears (dog) go over the head
    if ears == "side":
        ctx.save(); ctx.translate(hx - hr * 0.35, hy - hr * 0.45); ctx.rotate(-0.4 + math.sin(t * 3) * 0.08)
        ellipse(ctx, -hr * 0.35, 0, hr * 0.38, hr * 0.15); fill_stroke(ctx, fur, line, lw / s); ctx.restore()
    elif ears == "floppy":
        ctx.save(); ctx.translate(hx - hr * 0.3, hy - hr * 0.6); ctx.rotate(0.25 + math.sin(t * 4) * 0.08)
        ellipse(ctx, -hr * 0.1, hr * 0.45, hr * 0.22, hr * 0.5); fill_stroke(ctx, _shade(fur, 0.7), line, lw / s); ctx.restore()
    if sp.get("horns") and not baby:
        hc = hexc("#E9DDBF") if kind == "cow" else hexc("#B8A98F")
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for dx in (-0.25, 0.1):
            ctx.move_to(hx + dx * hr, hy - hr * 0.85)
            if kind == "goat":
                ctx.curve_to(hx + dx * hr - hr * 0.2, hy - hr * 1.5, hx + dx * hr - hr * 0.8, hy - hr * 1.5, hx + dx * hr - hr * 0.9, hy - hr * 1.0)
            else:
                ctx.curve_to(hx + dx * hr, hy - hr * 1.3, hx + dx * hr + hr * 0.3, hy - hr * 1.4, hx + dx * hr + hr * 0.35, hy - hr * 1.3)
            ctx.set_source_rgba(*_shade(hc, 0.75)); ctx.set_line_width(hr * 0.2); ctx.stroke_preserve()
            ctx.set_source_rgba(*hc); ctx.set_line_width(hr * 0.14); ctx.stroke()
    ctx.restore()
    return True


def draw_character(ctx, x, ground, s, st, look):
    """An animal as a story character (Mano the cat, the neighbour's dog...). Uses the engine's pose dict:
    'step' > 0 means walking, 'lift' a jump, 'facing', 'blink', 'mood', 'mouth'."""
    kind = look.get("animal", "cat")
    walking = abs(st.get("step", 0.0)) > 1e-6
    size = s * float(look.get("scale", 0.62))
    draw_animal(ctx, kind, x, ground, size, st.get("_T", 0.0), facing=1 if st.get("facing", 1) >= 0 else -1, walking=walking,
                baby=bool(look.get("baby")), mood=st.get("mood", "happy"), blink=st.get("blink", 0.0), mouth=st.get("mouth", 0.0),
                lift=st.get("lift", 0.0) * 0.5)
