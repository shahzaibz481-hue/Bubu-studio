"""More things to learn about: animals, vehicles, shapes, letters and habits props.
Every drawing is original vector art. (x, y) is the bottom-centre on the ground, s the size in px."""
import math

import cairo

from draw import CHEEK, EYE_DARK, col, ellipse, fill_stroke, hexc, heart_path, rounded_rect, star_path

TAU = 2 * math.pi


def _eyes(ctx, x, y, s, gap=0.16, r=0.07):
    for side in (-1, 1):
        ex = x + side * s * gap
        ellipse(ctx, ex, y, s * r, s * r * 1.15); fill_stroke(ctx, hexc("#FFFFFF"), EYE_DARK, s * 0.012)
        ellipse(ctx, ex + s * 0.01, y + s * 0.01, s * r * 0.6, s * r * 0.7); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
        ellipse(ctx, ex - s * r * 0.15, y - s * r * 0.3, s * r * 0.22, s * r * 0.22); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()


def _cheeks(ctx, x, y, s, gap=0.27):
    for side in (-1, 1):
        ellipse(ctx, x + side * s * gap, y, s * 0.06, s * 0.04); ctx.set_source_rgba(*CHEEK); ctx.fill()


def _smile(ctx, x, y, s, w=0.1, open_=0.0):
    ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.02); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    if open_ > 0.1:
        ellipse(ctx, x, y + s * 0.02, s * w * 0.8, s * w * 0.6 * open_); ctx.fill()
    else:
        ctx.arc(x, y - s * w * 0.4, s * w, 0.2 * math.pi, 0.8 * math.pi); ctx.stroke()


def _feet(ctx, x, y, s, c, gap=0.2):
    for side in (-1, 1):
        ellipse(ctx, x + side * s * gap, y - s * 0.05, s * 0.11, s * 0.06); fill_stroke(ctx, c, (0, 0, 0, 0.25), s * 0.015)


# ------------------------------------------------------------------ animals
def animal(ctx, kind, x, y, s, t):
    bob = abs(math.sin(t * 4)) * s * 0.03
    y = y - bob
    lw = s * 0.02
    o = (0, 0, 0, 0.3)
    if kind == "cat":
        c = hexc("#FFB35C")
        _feet(ctx, x, y, s, c)
        for side in (-1, 1):  # ears
            ctx.move_to(x + side * s * 0.12, y - s * 0.8); ctx.line_to(x + side * s * 0.36, y - s * 1.02); ctx.line_to(x + side * s * 0.36, y - s * 0.68); ctx.close_path()
            fill_stroke(ctx, c, o, lw)
        ellipse(ctx, x, y - s * 0.45, s * 0.4, s * 0.4); fill_stroke(ctx, c, o, lw)
        ctx.set_source_rgba(0.6, 0.35, 0.1, 0.6); ctx.set_line_width(s * 0.03)
        for k in (-1, 0, 1):
            ctx.move_to(x + k * s * 0.08, y - s * 0.84); ctx.line_to(x + k * s * 0.08, y - s * 0.74); ctx.stroke()
        _eyes(ctx, x, y - s * 0.5, s); _cheeks(ctx, x, y - s * 0.38, s)
        ellipse(ctx, x, y - s * 0.4, s * 0.04, s * 0.03); ctx.set_source_rgba(*hexc("#FF7EB6")); ctx.fill()
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.012)
        for side in (-1, 1):
            for k in (-1, 1):
                ctx.move_to(x + side * s * 0.12, y - s * 0.38); ctx.line_to(x + side * s * 0.36, y - s * 0.38 + k * s * 0.05); ctx.stroke()
        _smile(ctx, x, y - s * 0.32, s, 0.06)
    elif kind == "dog":
        c = hexc("#C68B59")
        _feet(ctx, x, y, s, c)
        ellipse(ctx, x, y - s * 0.45, s * 0.4, s * 0.4); fill_stroke(ctx, c, o, lw)
        for side in (-1, 1):
            ctx.save(); ctx.translate(x + side * s * 0.36, y - s * 0.6); ctx.rotate(side * (0.3 + 0.1 * math.sin(t * 6)))
            ellipse(ctx, 0, s * 0.12, s * 0.12, s * 0.24); fill_stroke(ctx, hexc("#8A5A35"), o, lw); ctx.restore()
        ellipse(ctx, x, y - s * 0.32, s * 0.2, s * 0.14); fill_stroke(ctx, hexc("#F1D3B5"))
        _eyes(ctx, x, y - s * 0.55, s, 0.15)
        ellipse(ctx, x, y - s * 0.38, s * 0.06, s * 0.045); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
        _smile(ctx, x, y - s * 0.27, s, 0.06)
        ellipse(ctx, x + s * 0.03, y - s * 0.2, s * 0.04, s * 0.06); ctx.set_source_rgba(*hexc("#FF7EB6")); ctx.fill()
    elif kind == "cow":
        c = hexc("#FFFFFF")
        _feet(ctx, x, y, s, hexc("#555555"))
        for side in (-1, 1):
            ctx.move_to(x + side * s * 0.2, y - s * 0.8); ctx.curve_to(x + side * s * 0.3, y - s * 1.0, x + side * s * 0.4, y - s * 0.95, x + side * s * 0.38, y - s * 0.88)
            ctx.set_source_rgba(*hexc("#E8D9A8")); ctx.set_line_width(s * 0.06); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
            ellipse(ctx, x + side * s * 0.44, y - s * 0.62, s * 0.12, s * 0.06); fill_stroke(ctx, c, o, lw)
        ellipse(ctx, x, y - s * 0.45, s * 0.38, s * 0.42); fill_stroke(ctx, c, o, lw)
        ctx.save(); ellipse(ctx, x, y - s * 0.45, s * 0.38, s * 0.42); ctx.clip()
        for (dx, dy, r) in ((-0.25, -0.7, 0.12), (0.22, -0.5, 0.1), (-0.3, -0.3, 0.08)):
            ellipse(ctx, x + dx * s, y + dy * s, r * s, r * s * 0.8); ctx.set_source_rgba(0.15, 0.15, 0.15, 1); ctx.fill()
        ctx.restore()
        _eyes(ctx, x, y - s * 0.56, s, 0.14)
        ellipse(ctx, x, y - s * 0.26, s * 0.24, s * 0.14); fill_stroke(ctx, hexc("#FFB3C6"), o, lw * 0.6)
        for side in (-1, 1):
            ellipse(ctx, x + side * s * 0.08, y - s * 0.27, s * 0.03, s * 0.04); ctx.set_source_rgba(0.5, 0.2, 0.3, 1); ctx.fill()
    elif kind == "lion":
        n = 14
        for i in range(n):
            a = i * TAU / n + t * 0.3
            ellipse(ctx, x + math.cos(a) * s * 0.4, y - s * 0.5 + math.sin(a) * s * 0.4, s * 0.15, s * 0.15)
            ctx.set_source_rgba(*hexc("#E07B24")); ctx.fill()
        _feet(ctx, x, y, s, hexc("#F4C04E"))
        ellipse(ctx, x, y - s * 0.5, s * 0.36, s * 0.36); fill_stroke(ctx, hexc("#F4C04E"), o, lw)
        _eyes(ctx, x, y - s * 0.56, s, 0.13); _cheeks(ctx, x, y - s * 0.42, s, 0.22)
        ctx.move_to(x - s * 0.06, y - s * 0.44); ctx.line_to(x + s * 0.06, y - s * 0.44); ctx.line_to(x, y - s * 0.38); ctx.close_path(); ctx.set_source_rgba(*hexc("#7A3E12")); ctx.fill()
        _smile(ctx, x, y - s * 0.32, s, 0.07)
    elif kind == "elephant":
        c = hexc("#A9B8D0")
        _feet(ctx, x, y, s, c, 0.22)
        for side in (-1, 1):
            ellipse(ctx, x + side * s * 0.4, y - s * 0.55, s * 0.24, s * 0.28); fill_stroke(ctx, c, o, lw)
            ellipse(ctx, x + side * s * 0.4, y - s * 0.55, s * 0.15, s * 0.18); ctx.set_source_rgba(*hexc("#FFB3C6")); ctx.fill()
        ellipse(ctx, x, y - s * 0.5, s * 0.34, s * 0.38); fill_stroke(ctx, c, o, lw)
        sw = math.sin(t * 3) * s * 0.08
        ctx.move_to(x, y - s * 0.4); ctx.curve_to(x, y - s * 0.15, x + sw, y - s * 0.05, x + s * 0.12 + sw, y - s * 0.12)
        ctx.set_source_rgba(*c); ctx.set_line_width(s * 0.12); ctx.set_line_cap(cairo.LINE_CAP_ROUND); ctx.stroke()
        _eyes(ctx, x, y - s * 0.6, s, 0.13); _cheeks(ctx, x, y - s * 0.45, s, 0.22)
    elif kind == "frog":
        c = hexc("#6CCB4E")
        _feet(ctx, x, y, s, c, 0.25)
        ellipse(ctx, x, y - s * 0.35, s * 0.42, s * 0.3); fill_stroke(ctx, c, o, lw)
        for side in (-1, 1):
            ellipse(ctx, x + side * s * 0.2, y - s * 0.62, s * 0.13, s * 0.13); fill_stroke(ctx, c, o, lw)
        _eyes(ctx, x, y - s * 0.63, s, 0.2, 0.08)
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.02)
        ctx.arc(x, y - s * 0.45, s * 0.22, 0.15 * math.pi, 0.85 * math.pi); ctx.stroke()
        _cheeks(ctx, x, y - s * 0.38, s, 0.28)
    elif kind == "pig":
        c = hexc("#FFB3C6")
        _feet(ctx, x, y, s, hexc("#F08CAA"))
        for side in (-1, 1):
            ctx.move_to(x + side * s * 0.12, y - s * 0.78); ctx.line_to(x + side * s * 0.34, y - s * 0.9); ctx.line_to(x + side * s * 0.32, y - s * 0.68); ctx.close_path()
            fill_stroke(ctx, c, o, lw)
        ellipse(ctx, x, y - s * 0.45, s * 0.4, s * 0.38); fill_stroke(ctx, c, o, lw)
        _eyes(ctx, x, y - s * 0.56, s, 0.16)
        ellipse(ctx, x, y - s * 0.38, s * 0.13, s * 0.09); fill_stroke(ctx, hexc("#FF8FB1"), o, lw * 0.6)
        for side in (-1, 1):
            ellipse(ctx, x + side * s * 0.045, y - s * 0.38, s * 0.025, s * 0.035); ctx.set_source_rgba(0.6, 0.2, 0.35, 1); ctx.fill()
        _smile(ctx, x, y - s * 0.24, s, 0.06)
    elif kind == "chick":
        c = hexc("#FFE14D")
        _feet(ctx, x, y, s * 0.8, hexc("#FF9F2E"))
        ellipse(ctx, x, y - s * 0.32, s * 0.3, s * 0.3); fill_stroke(ctx, c, o, lw)
        flap = math.sin(t * 12) * 0.4
        for side in (-1, 1):
            ctx.save(); ctx.translate(x + side * s * 0.28, y - s * 0.32); ctx.rotate(side * flap)
            ellipse(ctx, side * s * 0.06, 0, s * 0.1, s * 0.06); fill_stroke(ctx, c, o, lw); ctx.restore()
        _eyes(ctx, x, y - s * 0.38, s, 0.1, 0.05)
        ctx.move_to(x - s * 0.05, y - s * 0.3); ctx.line_to(x + s * 0.05, y - s * 0.3); ctx.line_to(x, y - s * 0.24); ctx.close_path(); ctx.set_source_rgba(*hexc("#FF8A2B")); ctx.fill()
    elif kind == "fish":
        sw = math.sin(t * 6) * 0.2
        ctx.save(); ctx.translate(x, y - s * 0.45)
        ctx.move_to(s * 0.3, 0); ctx.line_to(s * 0.55, -s * 0.18 + sw * s * 0.1); ctx.line_to(s * 0.55, s * 0.18 + sw * s * 0.1); ctx.close_path()
        fill_stroke(ctx, hexc("#FF7A33"), o, lw)
        ellipse(ctx, 0, 0, s * 0.36, s * 0.24); fill_stroke(ctx, hexc("#FFA24D"), o, lw)
        ctx.restore()
        _eyes(ctx, x - s * 0.18, y - s * 0.5, s, 0.0, 0.07)
        _smile(ctx, x - s * 0.28, y - s * 0.38, s, 0.05)
    elif kind == "bird":
        c = hexc("#5BB8FF")
        ellipse(ctx, x, y - s * 0.4, s * 0.28, s * 0.26); fill_stroke(ctx, c, o, lw)
        flap = math.sin(t * 14) * 0.5
        ctx.save(); ctx.translate(x - s * 0.15, y - s * 0.4); ctx.rotate(-0.5 + flap)
        ellipse(ctx, -s * 0.12, 0, s * 0.16, s * 0.08); fill_stroke(ctx, hexc("#3A8FD6"), o, lw); ctx.restore()
        _eyes(ctx, x + s * 0.08, y - s * 0.46, s, 0.0, 0.06)
        ctx.move_to(x + s * 0.26, y - s * 0.42); ctx.line_to(x + s * 0.4, y - s * 0.38); ctx.line_to(x + s * 0.26, y - s * 0.34); ctx.close_path(); ctx.set_source_rgba(*hexc("#FF9F2E")); ctx.fill()


ANIMALS = ["cow", "dog", "cat", "duck", "pig", "chick", "lion", "elephant", "frog", "fish", "bird"]


# ------------------------------------------------------------------ vehicles
def vehicle(ctx, kind, x, y, s, t, color=None):
    lw = s * 0.025
    o = (0, 0, 0, 0.3)
    bob = abs(math.sin(t * 10)) * s * 0.015

    def wheel(cx, cy, r):
        ctx.save(); ctx.translate(cx, cy); ctx.rotate(t * 8)
        ctx.arc(0, 0, r, 0, TAU); fill_stroke(ctx, hexc("#333333"))
        ctx.arc(0, 0, r * 0.45, 0, TAU); fill_stroke(ctx, hexc("#CCCCCC"))
        ctx.rectangle(-r * 0.08, -r * 0.9, r * 0.16, r * 0.5); ctx.set_source_rgba(0.85, 0.85, 0.85, 1); ctx.fill()
        ctx.restore()

    if kind == "bus":
        y2 = y - bob
        rounded_rect(ctx, x - s * 0.75, y2 - s * 0.75, s * 1.5, s * 0.6, s * 0.1); fill_stroke(ctx, col(color or "yellow"), o, lw)
        for i in range(4):
            rounded_rect(ctx, x - s * 0.65 + i * s * 0.33, y2 - s * 0.68, s * 0.25, s * 0.22, s * 0.04); ctx.set_source_rgba(0.8, 0.95, 1, 1); ctx.fill()
        ctx.rectangle(x - s * 0.75, y2 - s * 0.36, s * 1.5, s * 0.05); ctx.set_source_rgba(0.2, 0.2, 0.2, 0.6); ctx.fill()
        _eyes(ctx, x + s * 0.55, y2 - s * 0.55, s * 0.6, 0.12, 0.08)
        wheel(x - s * 0.45, y - s * 0.14, s * 0.14); wheel(x + s * 0.45, y - s * 0.14, s * 0.14)
    elif kind == "train":
        y2 = y - bob
        rounded_rect(ctx, x - s * 0.7, y2 - s * 0.55, s * 0.9, s * 0.4, s * 0.06); fill_stroke(ctx, col(color or "red"), o, lw)
        rounded_rect(ctx, x - s * 0.7, y2 - s * 0.85, s * 0.4, s * 0.32, s * 0.05); fill_stroke(ctx, col(color or "red"), o, lw)
        rounded_rect(ctx, x - s * 0.63, y2 - s * 0.78, s * 0.26, s * 0.18, s * 0.03); ctx.set_source_rgba(0.8, 0.95, 1, 1); ctx.fill()
        ctx.rectangle(x + s * 0.0, y2 - s * 0.8, s * 0.12, s * 0.25); fill_stroke(ctx, hexc("#333333"))
        for k in range(3):  # smoke puffs
            ph = (t * 0.8 + k / 3) % 1
            ctx.arc(x + s * 0.06 - ph * s * 0.3, y2 - s * 0.85 - ph * s * 0.5, s * (0.06 + 0.08 * ph), 0, TAU)
            ctx.set_source_rgba(0.9, 0.9, 0.95, 1 - ph); ctx.fill()
        rounded_rect(ctx, x + s * 0.25, y2 - s * 0.5, s * 0.5, s * 0.35, s * 0.05); fill_stroke(ctx, col("blue"), o, lw)
        _eyes(ctx, x + s * 0.1, y2 - s * 0.4, s * 0.5, 0.12, 0.08)
        for wx in (-0.55, -0.2, 0.35, 0.65):
            wheel(x + wx * s, y - s * 0.1, s * 0.1)
    elif kind == "plane":
        y2 = y - s * 0.4 + math.sin(t * 2) * s * 0.04
        ctx.move_to(x - s * 0.1, y2); ctx.line_to(x - s * 0.35, y2 + s * 0.35); ctx.line_to(x + s * 0.05, y2 + s * 0.05); ctx.close_path(); fill_stroke(ctx, col("blue"), o, lw)
        ellipse(ctx, x, y2, s * 0.7, s * 0.16); fill_stroke(ctx, col(color or "white"), o, lw)
        ctx.move_to(x - s * 0.55, y2); ctx.line_to(x - s * 0.72, y2 - s * 0.3); ctx.line_to(x - s * 0.45, y2 - s * 0.05); ctx.close_path(); fill_stroke(ctx, col("red"), o, lw)
        ctx.move_to(x - s * 0.1, y2); ctx.line_to(x - s * 0.35, y2 - s * 0.35); ctx.line_to(x + s * 0.05, y2 - s * 0.05); ctx.close_path(); fill_stroke(ctx, col("blue"), o, lw)
        for i in range(4):
            ctx.arc(x - s * 0.25 + i * s * 0.15, y2 - s * 0.03, s * 0.04, 0, TAU); ctx.set_source_rgba(0.6, 0.85, 1, 1); ctx.fill()
        _eyes(ctx, x + s * 0.5, y2 - s * 0.02, s * 0.5, 0.0, 0.09)
    elif kind == "truck":
        y2 = y - bob
        rounded_rect(ctx, x - s * 0.75, y2 - s * 0.7, s * 0.95, s * 0.55, s * 0.05); fill_stroke(ctx, col(color or "green"), o, lw)
        rounded_rect(ctx, x + s * 0.22, y2 - s * 0.6, s * 0.5, s * 0.45, s * 0.1); fill_stroke(ctx, col("orange"), o, lw)
        rounded_rect(ctx, x + s * 0.4, y2 - s * 0.55, s * 0.24, s * 0.18, s * 0.04); ctx.set_source_rgba(0.8, 0.95, 1, 1); ctx.fill()
        wheel(x - s * 0.5, y - s * 0.14, s * 0.14); wheel(x + s * 0.5, y - s * 0.14, s * 0.14)
    elif kind == "boat":
        y2 = y - s * 0.15 + math.sin(t * 2.5) * s * 0.04
        ctx.move_to(x - s * 0.6, y2 - s * 0.25); ctx.line_to(x + s * 0.6, y2 - s * 0.25); ctx.line_to(x + s * 0.4, y2); ctx.line_to(x - s * 0.4, y2); ctx.close_path()
        fill_stroke(ctx, col(color or "red"), o, lw)
        ctx.rectangle(x - s * 0.02, y2 - s * 0.95, s * 0.04, s * 0.7); ctx.set_source_rgba(0.45, 0.3, 0.2, 1); ctx.fill()
        ctx.move_to(x + s * 0.03, y2 - s * 0.92); ctx.line_to(x + s * 0.45, y2 - s * 0.35); ctx.line_to(x + s * 0.03, y2 - s * 0.35); ctx.close_path(); fill_stroke(ctx, hexc("#FFFFFF"), o, lw)
        for i in range(-3, 4):
            ctx.arc(x + i * s * 0.2, y2 + s * 0.02, s * 0.1, math.pi, TAU); ctx.set_source_rgba(0.35, 0.65, 1, 0.9); ctx.fill()


VEHICLES = ["car", "bus", "train", "plane", "truck", "boat"]


# ------------------------------------------------------------------ shapes with faces
def shape(ctx, kind, x, y, s, t, color=None):
    cy = y - s * 0.5
    r = s * 0.45
    lw = s * 0.03
    o = (0, 0, 0, 0.35)
    c = col(color or "blue")
    ctx.save(); ctx.translate(x, cy); ctx.rotate(math.sin(t * 2) * 0.08)
    if kind == "circle":
        ctx.arc(0, 0, r, 0, TAU)
    elif kind == "square":
        rounded_rect(ctx, -r, -r, 2 * r, 2 * r, r * 0.12)
    elif kind == "triangle":
        ctx.move_to(0, -r * 1.05); ctx.line_to(r * 1.05, r * 0.85); ctx.line_to(-r * 1.05, r * 0.85); ctx.close_path()
    elif kind == "rectangle":
        rounded_rect(ctx, -r * 1.3, -r * 0.7, 2.6 * r, 1.4 * r, r * 0.1)
    elif kind == "star":
        star_path(ctx, 0, 0, r * 1.1, 5, 0.48)
    elif kind == "heart":
        heart_path(ctx, 0, r * 0.15, r * 1.2)
    elif kind == "oval":
        ellipse(ctx, 0, 0, r * 1.25, r * 0.8)
    elif kind == "diamond":
        ctx.move_to(0, -r * 1.1); ctx.line_to(r * 0.8, 0); ctx.line_to(0, r * 1.1); ctx.line_to(-r * 0.8, 0); ctx.close_path()
    fill_stroke(ctx, c, o, lw)
    ctx.restore()
    _eyes(ctx, x, cy - s * 0.02, s, 0.13, 0.07)
    _smile(ctx, x, cy + s * 0.12, s, 0.07)


SHAPES = ["circle", "square", "triangle", "rectangle", "star", "heart", "oval", "diamond"]


# ------------------------------------------------------------------ habits props
def habit_prop(ctx, kind, x, y, s, t, color=None):
    lw = s * 0.03
    if kind == "toothbrush":
        ctx.save(); ctx.translate(x, y - s * 0.5); ctx.rotate(-0.6 + math.sin(t * 12) * 0.15)
        rounded_rect(ctx, -s * 0.06, -s * 0.1, s * 0.12, s * 0.8, s * 0.05); fill_stroke(ctx, col(color or "blue"), (0, 0, 0, 0.3), lw)
        rounded_rect(ctx, -s * 0.08, -s * 0.35, s * 0.16, s * 0.25, s * 0.03); fill_stroke(ctx, hexc("#FFFFFF"), (0, 0, 0, 0.3), lw)
        ctx.restore()
    elif kind == "soap":
        rounded_rect(ctx, x - s * 0.35, y - s * 0.3, s * 0.7, s * 0.3, s * 0.12); fill_stroke(ctx, col(color or "pink"), (0, 0, 0, 0.3), lw)
        for i in range(3):
            ph = (t * 0.7 + i / 3) % 1
            ctx.arc(x - s * 0.2 + i * s * 0.2, y - s * 0.35 - ph * s * 0.6, s * (0.05 + 0.05 * ph), 0, TAU)
            ctx.set_source_rgba(0.8, 0.9, 1, 1 - ph); ctx.fill()
    elif kind == "toybox":
        rounded_rect(ctx, x - s * 0.6, y - s * 0.6, s * 1.2, s * 0.6, s * 0.08); fill_stroke(ctx, col(color or "orange"), (0, 0, 0, 0.3), lw)
        ctx.rectangle(x - s * 0.6, y - s * 0.45, s * 1.2, s * 0.08); ctx.set_source_rgba(1, 1, 1, 0.6); ctx.fill()
        star_path(ctx, x, y - s * 0.25, s * 0.12); ctx.set_source_rgba(*col("yellow")); ctx.fill()


def abc_prop(ctx, kind, x, y, s, t, color=None):
    """Extra props so A-Z has a picture for every letter. (x, y) = bottom centre, s = size px."""
    lw = s * 0.03
    edge = (0, 0, 0, 0.3)
    if kind == "ice_cream":
        ctx.move_to(x - s * 0.22, y - s * 0.55); ctx.line_to(x + s * 0.22, y - s * 0.55); ctx.line_to(x, y); ctx.close_path()
        fill_stroke(ctx, hexc("#E0A458"), edge, lw)
        ctx.set_source_rgba(0.6, 0.35, 0.1, 0.5); ctx.set_line_width(lw)
        for k in (-1, 0, 1):
            ctx.move_to(x + k * s * 0.12 - s * 0.08, y - s * 0.5); ctx.line_to(x + k * s * 0.12 + s * 0.08, y - s * 0.25); ctx.stroke()
        for dx, dy, c in ((-0.12, 0.62, "pink"), (0.12, 0.62, "mint"), (0, 0.8, "yellow")):
            ctx.arc(x + dx * s, y - dy * s, s * 0.17, 0, TAU); fill_stroke(ctx, col(c), edge, lw)
        ctx.arc(x, y - s * 1.0, s * 0.06, 0, TAU); ctx.set_source_rgba(*col("red")); ctx.fill()
    elif kind == "juice":
        ctx.move_to(x - s * 0.22, y - s * 0.75); ctx.line_to(x + s * 0.22, y - s * 0.75); ctx.line_to(x + s * 0.17, y); ctx.line_to(x - s * 0.17, y); ctx.close_path()
        fill_stroke(ctx, (0.85, 0.95, 1, 0.9), edge, lw)
        ctx.move_to(x - s * 0.2, y - s * 0.55); ctx.line_to(x + s * 0.2, y - s * 0.55); ctx.line_to(x + s * 0.17, y - s * 0.02); ctx.line_to(x - s * 0.17, y - s * 0.02); ctx.close_path()
        ctx.set_source_rgba(*col(color or "orange")); ctx.fill()
        ctx.set_source_rgba(*col("pink")); ctx.set_line_width(s * 0.05); ctx.move_to(x + s * 0.05, y - s * 0.4); ctx.line_to(x + s * 0.2, y - s * 1.0); ctx.stroke()
        _eyes(ctx, x, y - s * 0.32, s * 0.7); _smile(ctx, x, y - s * 0.2, s * 0.7)
    elif kind == "kite":
        cx, cy = x + math.sin(t * 2) * s * 0.05, y - s * 0.9
        ctx.move_to(cx, cy - s * 0.4); ctx.line_to(cx + s * 0.3, cy); ctx.line_to(cx, cy + s * 0.45); ctx.line_to(cx - s * 0.3, cy); ctx.close_path()
        fill_stroke(ctx, col(color or "red"), edge, lw)
        ctx.set_source_rgba(1, 1, 1, 0.7); ctx.set_line_width(lw)
        ctx.move_to(cx, cy - s * 0.4); ctx.line_to(cx, cy + s * 0.45); ctx.move_to(cx - s * 0.3, cy); ctx.line_to(cx + s * 0.3, cy); ctx.stroke()
        ctx.set_source_rgba(0.3, 0.3, 0.3, 0.8); ctx.move_to(cx, cy + s * 0.45)
        ctx.curve_to(cx - s * 0.2, cy + s * 0.6, cx + s * 0.2, cy + s * 0.75, cx, cy + s * 0.9); ctx.stroke()
        for k, c in enumerate(("yellow", "blue", "green")):
            ctx.arc(cx + (0.08 if k % 2 else -0.08) * s, cy + s * (0.58 + 0.12 * k), s * 0.05, 0, TAU); ctx.set_source_rgba(*col(c)); ctx.fill()
    elif kind == "moon":
        cx, cy = x, y - s * 0.55
        ctx.push_group()
        ctx.arc(cx, cy, s * 0.45, 0, TAU); ctx.set_source_rgba(*col("yellow")); ctx.fill_preserve()
        ctx.set_source_rgba(0.85, 0.6, 0, 1); ctx.set_line_width(lw * 2); ctx.stroke()
        ctx.set_operator(cairo.OPERATOR_CLEAR); ctx.arc(cx + s * 0.25, cy - s * 0.12, s * 0.38, 0, TAU); ctx.fill()
        ctx.pop_group_to_source(); ctx.paint()
        ctx.arc(cx - s * 0.25, cy - s * 0.02, s * 0.04, 0, TAU); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
        ctx.arc(cx - s * 0.3, cy + s * 0.15, s * 0.07, 0.3, 2.2); ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(lw); ctx.stroke()
    elif kind == "nest":
        for k, c in enumerate(("sky", "white", "sky")):
            ellipse(ctx, x + (k - 1) * s * 0.18, y - s * 0.42, s * 0.12, s * 0.16); fill_stroke(ctx, col(c), edge, lw)
        ellipse(ctx, x, y - s * 0.18, s * 0.5, s * 0.2); fill_stroke(ctx, hexc("#9C6B3E"), edge, lw)
        ctx.set_source_rgba(0.45, 0.28, 0.12, 0.8); ctx.set_line_width(lw)
        for k in range(7):
            ctx.move_to(x - s * 0.45 + k * s * 0.15, y - s * 0.3); ctx.line_to(x - s * 0.35 + k * s * 0.12, y - s * 0.02); ctx.stroke()
    elif kind == "orange_fruit":
        ctx.arc(x, y - s * 0.42, s * 0.42, 0, TAU); fill_stroke(ctx, col("orange"), (0.6, 0.3, 0, 0.6), lw)
        ellipse(ctx, x + s * 0.12, y - s * 0.88, s * 0.14, s * 0.06); ctx.set_source_rgba(*col("green")); ctx.fill()
        ellipse(ctx, x - s * 0.15, y - s * 0.58, s * 0.08, s * 0.05); ctx.set_source_rgba(1, 1, 1, 0.5); ctx.fill()
    elif kind == "crown":
        ctx.move_to(x - s * 0.45, y); ctx.line_to(x - s * 0.45, y - s * 0.55); ctx.line_to(x - s * 0.22, y - s * 0.3)
        ctx.line_to(x, y - s * 0.7); ctx.line_to(x + s * 0.22, y - s * 0.3); ctx.line_to(x + s * 0.45, y - s * 0.55); ctx.line_to(x + s * 0.45, y); ctx.close_path()
        fill_stroke(ctx, col("yellow"), (0.8, 0.55, 0, 1), lw)
        for k, c in enumerate(("red", "blue", "green")):
            ctx.arc(x + (k - 1) * s * 0.25, y - s * 0.15, s * 0.07, 0, TAU); ctx.set_source_rgba(*col(c)); ctx.fill()
        for dx, dy in ((-0.45, 0.55), (0, 0.7), (0.45, 0.55)):
            ctx.arc(x + dx * s, y - dy * s, s * 0.06, 0, TAU); ctx.set_source_rgba(*col("pink")); ctx.fill()
    elif kind == "van":
        vehicle(ctx, "bus", x, y, s * 0.8, t, color or "teal")
    elif kind == "xylophone":
        cols = ["red", "orange", "yellow", "green", "blue", "purple"]
        for k, c in enumerate(cols):
            h = s * (0.75 - k * 0.08)
            rounded_rect(ctx, x - s * 0.55 + k * s * 0.19, y - s * 0.15 - h / 2 - s * 0.2, s * 0.15, h, s * 0.03); fill_stroke(ctx, col(c), edge, lw)
        ctx.set_source_rgba(0.45, 0.28, 0.12, 1); ctx.set_line_width(s * 0.04)
        ctx.move_to(x - s * 0.55, y - s * 0.1); ctx.line_to(x + s * 0.6, y - s * 0.25); ctx.stroke()
        bx = x + math.sin(t * 8) * s * 0.3
        ctx.move_to(bx, y - s * 0.95); ctx.line_to(bx + s * 0.2, y - s * 0.65); ctx.stroke()
        ctx.arc(bx, y - s * 0.95, s * 0.07, 0, TAU); ctx.set_source_rgba(*col("red")); ctx.fill()
    elif kind == "yoyo":
        bob = (math.sin(t * 4) * 0.5 + 0.5) * s * 0.5
        ctx.set_source_rgba(0.3, 0.3, 0.3, 0.9); ctx.set_line_width(lw)
        ctx.move_to(x, y - s * 1.1); ctx.line_to(x, y - s * 0.6 + bob - s * 0.25); ctx.stroke()
        cy = y - s * 0.6 + bob
        ctx.arc(x, cy, s * 0.25, 0, TAU); fill_stroke(ctx, col(color or "purple"), edge, lw)
        ctx.arc(x, cy, s * 0.1, 0, TAU); ctx.set_source_rgba(1, 1, 1, 0.8); ctx.fill()
    elif kind == "zebra":
        ellipse(ctx, x, y - s * 0.45, s * 0.42, s * 0.24); fill_stroke(ctx, hexc("#FFFFFF"), (0, 0, 0, 0.6), lw)
        for k in range(4):  # legs
            rounded_rect(ctx, x - s * 0.3 + k * s * 0.18, y - s * 0.3, s * 0.08, s * 0.3, s * 0.03); fill_stroke(ctx, hexc("#FFFFFF"), (0, 0, 0, 0.6), lw)
        ctx.save(); ellipse(ctx, x, y - s * 0.45, s * 0.42, s * 0.24); ctx.clip()
        ctx.set_source_rgba(0.15, 0.15, 0.15, 1)
        for k in range(6):
            xx = x - s * 0.35 + k * s * 0.14
            ctx.move_to(xx, y - s * 0.7); ctx.curve_to(xx + s * 0.05, y - s * 0.5, xx - s * 0.05, y - s * 0.4, xx + s * 0.02, y - s * 0.2)
            ctx.set_line_width(s * 0.05); ctx.stroke()
        ctx.restore()
        hx, hy = x + s * 0.42, y - s * 0.72
        ctx.move_to(x + s * 0.25, y - s * 0.55); ctx.line_to(hx, hy); ctx.set_line_width(s * 0.14); ctx.set_source_rgba(1, 1, 1, 1); ctx.stroke()
        ellipse(ctx, hx + s * 0.06, hy, s * 0.16, s * 0.12); fill_stroke(ctx, hexc("#FFFFFF"), (0, 0, 0, 0.6), lw)
        ellipse(ctx, hx + s * 0.17, hy + s * 0.04, s * 0.07, s * 0.06); ctx.set_source_rgba(0.3, 0.3, 0.3, 1); ctx.fill()
        ctx.arc(hx + s * 0.04, hy - s * 0.04, s * 0.03, 0, TAU); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
        ctx.move_to(hx - s * 0.12, hy - s * 0.12); ctx.line_to(hx - s * 0.2, hy - s * 0.02); ctx.set_line_width(s * 0.05); ctx.set_source_rgba(0.15, 0.15, 0.15, 1); ctx.stroke()


ABC_PROPS = ["ice_cream", "juice", "kite", "moon", "nest", "orange_fruit", "crown", "van", "xylophone", "yoyo", "zebra"]


def _sheet(ctx, x, y, s, top, wob):
    """A white bed-sheet shape from `top` (y of the head's top) down to y, with a wavy hem."""
    w = s * 0.42
    ctx.move_to(x - w, y)
    ctx.curve_to(x - w * 1.05, top + s * 0.5, x - w * 0.95, top, x, top)
    ctx.curve_to(x + w * 0.95, top, x + w * 1.05, top + s * 0.5, x + w, y)
    for i in range(4):  # the hem: four soft waves
        x0 = x + w - (i + 0.5) * (w / 2)
        ctx.curve_to(x0 + w * 0.2, y - s * 0.12 + wob, x0 - w * 0.05, y - s * 0.12 + wob, x0 - w * 0.25, y)
    ctx.close_path()
    fill_stroke(ctx, hexc("#FFFFFF"), (0.55, 0.6, 0.75, 1), s * 0.025)


def spooky(ctx, kind, x, y, s, t):
    """Owner (9 Dec 2026, the haunted-school story): a friendly cartoon ghost (big eyes, wide toothy grin), and the
    same sheet pulled down to show the sleepy school chowkidar (moustache, cap) who was under it."""
    wob = math.sin(t * 3) * s * 0.02
    if kind == "ghost":
        _sheet(ctx, x, y, s, y - s * 1.2, wob)
        for side in (-1, 1):  # big expressive eyes
            ex, ey = x + side * s * 0.14, y - s * 0.82
            ellipse(ctx, ex, ey, s * 0.1, s * 0.13); fill_stroke(ctx, hexc("#FFFFFF"), EYE_DARK, s * 0.02)
            ellipse(ctx, ex + side * s * 0.02, ey + s * 0.02, s * 0.06, s * 0.08); ctx.set_source_rgba(*EYE_DARK); ctx.fill()
            ellipse(ctx, ex - s * 0.01, ey - s * 0.03, s * 0.022, s * 0.022); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()
        ctx.move_to(x - s * 0.2, y - s * 0.6)  # wide grin
        ctx.curve_to(x - s * 0.12, y - s * 0.42, x + s * 0.12, y - s * 0.42, x + s * 0.2, y - s * 0.6); ctx.close_path()
        fill_stroke(ctx, hexc("#3A2030"), EYE_DARK, s * 0.015)
        ctx.rectangle(x - s * 0.12, y - s * 0.6, s * 0.24, s * 0.05); ctx.set_source_rgba(1, 1, 1, 1); ctx.fill()  # teeth
        _cheeks(ctx, x, y - s * 0.66, s, gap=0.26)
        for side in (-1, 1):  # little arms
            ellipse(ctx, x + side * s * 0.45, y - s * 0.55, s * 0.09, s * 0.06); fill_stroke(ctx, hexc("#FFFFFF"), (0.55, 0.6, 0.75, 1), s * 0.02)
    else:  # ghost_uncle: the chowkidar's head out of the sheet
        _sheet(ctx, x, y, s, y - s * 0.75, wob)
        hx, hy = x, y - s * 0.95
        ellipse(ctx, hx, hy, s * 0.22, s * 0.24); fill_stroke(ctx, hexc("#E8B48A"), (0, 0, 0, 0.3), s * 0.02)
        rounded_rect(ctx, hx - s * 0.24, hy - s * 0.3, s * 0.48, s * 0.12, s * 0.04); fill_stroke(ctx, hexc("#3B4A7A"), (0, 0, 0, 0.3), s * 0.02)  # cap
        ctx.rectangle(hx - s * 0.28, hy - s * 0.2, s * 0.56, s * 0.04); ctx.set_source_rgba(*hexc("#2A3560")); ctx.fill()  # peak
        ctx.set_source_rgba(*EYE_DARK); ctx.set_line_width(s * 0.025); ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        for side in (-1, 1):  # sleepy, half-shut eyes
            ctx.arc(hx + side * s * 0.09, hy - s * 0.03, s * 0.045, 0.1 * math.pi, 0.9 * math.pi); ctx.stroke()
        for side in (-1, 1):  # big moustache
            ctx.move_to(hx, hy + s * 0.08)
            ctx.curve_to(hx + side * s * 0.08, hy + s * 0.02, hx + side * s * 0.2, hy + s * 0.06, hx + side * s * 0.2, hy + s * 0.14)
            ctx.curve_to(hx + side * s * 0.14, hy + s * 0.11, hx + side * s * 0.06, hy + s * 0.13, hx, hy + s * 0.11); ctx.close_path()
            ctx.set_source_rgba(*hexc("#3A2A20")); ctx.fill()
        ellipse(ctx, hx, hy + s * 0.16, s * 0.05, s * 0.03); ctx.set_source_rgba(*hexc("#7A3030")); ctx.fill()  # mouth


def draw(ctx, kind, x, y, s, t, color=None, extra=None):
    """Fallback for draw.draw_prop: returns True if it drew something."""
    if kind in ("ghost", "ghost_uncle"):
        spooky(ctx, kind, x, y, s, t); return True
    import animals
    if animals.ALIASES.get(kind, kind) in animals.SPECIES:  # real-looking, four legs
        ex = extra or {}
        animals.draw_animal(ctx, kind, x, y, s * 1.5, t, facing=ex.get("facing", 1), walking=ex.get("walking", False),
                            baby=bool(ex.get("baby")))
        return True
    if kind in ANIMALS and kind != "duck":
        animal(ctx, kind, x, y, s, t); return True
    if kind in VEHICLES and kind != "car":
        vehicle(ctx, kind, x, y, s, t, color); return True
    if kind.startswith("shape_"):
        shape(ctx, kind[6:], x, y, s, t, color); return True
    if kind in ABC_PROPS:
        abc_prop(ctx, kind, x, y, s, t, color); return True
    if kind in ("toothbrush", "soap", "toybox"):
        habit_prop(ctx, kind, x, y, s, t, color); return True
    return False
