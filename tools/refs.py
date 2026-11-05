#!/usr/bin/env python3
"""Draws tests/data/scenes.txt with cairo and writes the reference images
tests/data/ref/<scene>.png. Each PNG holds cairo's premultiplied RGBA bytes
as they are (so the test can compare bytes exactly), not straight alpha.

Needs pycairo, numpy and Pillow:  python3 tools/refs.py
"""
import math, os, re, sys
import cairo
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "tests", "data")

OPS = {
    "source-over": cairo.OPERATOR_OVER, "clear": cairo.OPERATOR_CLEAR,
    "copy": cairo.OPERATOR_SOURCE, "destination-over": cairo.OPERATOR_DEST_OVER,
    "source-atop": cairo.OPERATOR_ATOP, "destination-out": cairo.OPERATOR_DEST_OUT,
    "xor": cairo.OPERATOR_XOR, "lighter": cairo.OPERATOR_ADD,
    "multiply": cairo.OPERATOR_MULTIPLY, "screen": cairo.OPERATOR_SCREEN,
    "overlay": cairo.OPERATOR_OVERLAY, "darken": cairo.OPERATOR_DARKEN,
    "lighten": cairo.OPERATOR_LIGHTEN, "color-dodge": cairo.OPERATOR_COLOR_DODGE,
    "color-burn": cairo.OPERATOR_COLOR_BURN, "hard-light": cairo.OPERATOR_HARD_LIGHT,
    "soft-light": cairo.OPERATOR_SOFT_LIGHT, "difference": cairo.OPERATOR_DIFFERENCE,
    "exclusion": cairo.OPERATOR_EXCLUSION, "hue": cairo.OPERATOR_HSL_HUE,
    "saturation": cairo.OPERATOR_HSL_SATURATION, "color": cairo.OPERATOR_HSL_COLOR,
    "luminosity": cairo.OPERATOR_HSL_LUMINOSITY,
}
JOINS = {"miter": cairo.LINE_JOIN_MITER, "round": cairo.LINE_JOIN_ROUND, "bevel": cairo.LINE_JOIN_BEVEL}
CAPS = {"butt": cairo.LINE_CAP_BUTT, "round": cairo.LINE_CAP_ROUND, "square": cairo.LINE_CAP_SQUARE}
SPREAD = {"pad": cairo.EXTEND_PAD, "repeat": cairo.EXTEND_REPEAT, "reflect": cairo.EXTEND_REFLECT}


def hexcol(s):
    v = int(s, 16)
    return ((v >> 24) & 255) / 255, ((v >> 16) & 255) / 255, ((v >> 8) & 255) / 255, (v & 255) / 255


NUM = re.compile(r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?")


def tokens(d):
    i = 0
    while i < len(d):
        c = d[i]
        if c in " \t\r\n,":
            i += 1
        elif c.isalpha():
            yield c
            i += 1
        else:
            m = NUM.match(d, i)
            if not m:
                raise ValueError("bad path " + d[i:])
            yield float(m.group())
            i = m.end()


def arc(cr, x1, y1, rx, ry, phi, fa, fs, x2, y2):
    """SVG 1.1 F.6.5: endpoint to center parameterization."""
    if (x1, y1) == (x2, y2):
        return
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        cr.line_to(x2, y2)
        return
    p = math.radians(phi)
    c, s = math.cos(p), math.sin(p)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    xp, yp = c * dx + s * dy, -s * dx + c * dy
    lam = xp * xp / (rx * rx) + yp * yp / (ry * ry)
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * yp * yp - ry * ry * xp * xp
    den = rx * rx * yp * yp + ry * ry * xp * xp
    k = math.sqrt(max(0.0, num / den)) if den else 0.0
    if fa == fs:
        k = -k
    cxp, cyp = k * rx * yp / ry, -k * ry * xp / rx
    cx = c * cxp - s * cyp + (x1 + x2) / 2
    cy = s * cxp + c * cyp + (y1 + y2) / 2
    a1 = math.atan2((yp - cyp) / ry, (xp - cxp) / rx)
    a2 = math.atan2((-yp - cyp) / ry, (-xp - cxp) / rx)
    da = a2 - a1
    if fs and da < 0:
        da += 2 * math.pi
    if not fs and da > 0:
        da -= 2 * math.pi
    cr.save()
    cr.translate(cx, cy)
    cr.rotate(p)
    cr.scale(rx, ry)
    if da > 0:
        cr.arc(0, 0, 1, a1, a1 + da)
    else:
        cr.arc_negative(0, 0, 1, a1, a1 + da)
    cr.restore()


def path(cr, d):
    t = list(tokens(d))
    i = 0
    cmd = None
    cx = cy = sx = sy = 0.0
    lc = None
    last = None
    cr.new_path()

    def n(k):
        nonlocal i
        v = t[i:i + k]
        i += k
        return v

    while i < len(t):
        if isinstance(t[i], str):
            cmd = t[i]
            i += 1
        u = cmd.upper()
        rel = cmd.islower()
        ox, oy = (cx, cy) if rel else (0.0, 0.0)
        if u == "Z":
            cr.close_path()
            cx, cy = sx, sy
            last = "Z"
            continue
        if u == "M":
            x, y = n(2)
            cx, cy = x + ox, y + oy
            cr.move_to(cx, cy)
            sx, sy = cx, cy
            cmd = "l" if rel else "L"
        elif u == "L":
            x, y = n(2)
            cx, cy = x + ox, y + oy
            cr.line_to(cx, cy)
        elif u == "H":
            (x,) = n(1)
            cx = x + ox
            cr.line_to(cx, cy)
        elif u == "V":
            (y,) = n(1)
            cy = y + oy
            cr.line_to(cx, cy)
        elif u == "C":
            a = n(6)
            cr.curve_to(a[0] + ox, a[1] + oy, a[2] + ox, a[3] + oy, a[4] + ox, a[5] + oy)
            lc = (a[2] + ox, a[3] + oy)
            cx, cy = a[4] + ox, a[5] + oy
        elif u == "S":
            a = n(4)
            k = (2 * cx - lc[0], 2 * cy - lc[1]) if last in ("C", "S") else (cx, cy)
            cr.curve_to(k[0], k[1], a[0] + ox, a[1] + oy, a[2] + ox, a[3] + oy)
            lc = (a[0] + ox, a[1] + oy)
            cx, cy = a[2] + ox, a[3] + oy
        elif u in ("Q", "T"):
            if u == "Q":
                a = n(4)
                q = (a[0] + ox, a[1] + oy)
                e = (a[2] + ox, a[3] + oy)
            else:
                a = n(2)
                q = (2 * cx - lc[0], 2 * cy - lc[1]) if last in ("Q", "T") else (cx, cy)
                e = (a[0] + ox, a[1] + oy)
            # a quadratic as a cubic
            cr.curve_to(cx + 2 / 3 * (q[0] - cx), cy + 2 / 3 * (q[1] - cy),
                        e[0] + 2 / 3 * (q[0] - e[0]), e[1] + 2 / 3 * (q[1] - e[1]), e[0], e[1])
            lc = q
            cx, cy = e
        elif u == "A":
            a = n(7)
            arc(cr, cx, cy, a[0], a[1], a[2], a[3] != 0, a[4] != 0, a[5] + ox, a[6] + oy)
            cx, cy = a[5] + ox, a[6] + oy
        last = u


def stops(g, spec):
    for part in spec.split(","):
        o, c = part.split(":")
        g.add_color_stop_rgba(float(o), *hexcol(c))


def render(name, w, h, lines):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, w, h)
    cr = cairo.Context(surf)
    cr.set_antialias(cairo.ANTIALIAS_GRAY)
    cr.set_tolerance(0.1)
    grad = None
    op = cairo.OPERATOR_OVER
    alpha = 1.0
    for ln in lines:
        f = ln.split()
        k = f[0]
        if k == "bg":
            cr.save()
            cr.identity_matrix()
            cr.reset_clip()
            cr.set_source_rgba(*hexcol(f[1]))
            cr.set_operator(cairo.OPERATOR_SOURCE)
            cr.paint()
            cr.restore()
        elif k == "tf":
            cr.set_matrix(cairo.Matrix(*[float(v) for v in f[1:7]]))
        elif k == "alpha":
            alpha = float(f[1])
        elif k == "blend":
            op = OPS[f[1]]
        elif k == "solid":
            grad = None
        elif k == "lin":
            grad = ("lin", [float(v) for v in f[1:5]], f[5], f[6])
        elif k == "rad":
            grad = ("rad", [float(v) for v in f[1:7]], f[7], f[8])
        elif k == "save":
            cr.save()
        elif k == "restore":
            cr.restore()
        elif k in ("fill", "stroke", "clip"):
            if k == "fill":
                rule, col, d = f[1], f[2], ln.split(None, 3)[3]
            elif k == "clip":
                rule, d = f[1], ln.split(None, 2)[2]
            else:
                wd, jn, cp, ml, col, dash, off = f[1:8]
                d = ln.split(None, 8)[8]
            path(cr, d)
            if k == "clip":
                cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD if rule == "eo" else cairo.FILL_RULE_WINDING)
                cr.clip()
                continue
            if grad:
                if grad[0] == "lin":
                    g = cairo.LinearGradient(*grad[1])
                else:
                    g = cairo.RadialGradient(*grad[1])
                g.set_extend(SPREAD[grad[2]])
                stops(g, grad[3])
                cr.set_source(g)
            else:
                cr.set_source_rgba(*hexcol(col))
            cr.set_operator(op)
            if k == "fill":
                cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD if rule == "eo" else cairo.FILL_RULE_WINDING)
                if alpha < 1.0:
                    cr.push_group()
                    cr.set_operator(cairo.OPERATOR_OVER)
                    cr.fill()
                    cr.pop_group_to_source()
                    cr.set_operator(op)
                    cr.paint_with_alpha(alpha)
                else:
                    cr.fill()
            else:
                cr.set_line_width(float(wd))
                cr.set_line_join(JOINS[jn])
                cr.set_line_cap(CAPS[cp])
                cr.set_miter_limit(float(ml))
                cr.set_dash([float(v) for v in dash.split(",")] if dash != "-" else [], float(off))
                cr.stroke()
    surf.flush()
    buf = np.frombuffer(surf.get_data(), np.uint8).reshape(h, surf.get_stride())[:, : w * 4].reshape(h, w, 4)
    rgba = buf[:, :, [2, 1, 0, 3]].copy()  # BGRA (little endian ARGB32) to RGBA
    Image.fromarray(rgba, "RGBA").save(os.path.join(DATA, "ref", name + ".png"), optimize=True)


def main():
    lines = open(os.path.join(DATA, "scenes.txt")).read().splitlines()
    cur = None
    count = 0
    for ln in lines:
        ln = ln.strip()
        if not ln or ln.startswith("#"):
            continue
        f = ln.split()
        if f[0] == "scene":
            cur = (f[1], int(f[2]), int(f[3]), [])
        elif f[0] == "end":
            render(*cur)
            count += 1
            cur = None
        else:
            cur[3].append(ln)
    print("wrote", count, "reference images")


if __name__ == "__main__":
    sys.exit(main())
