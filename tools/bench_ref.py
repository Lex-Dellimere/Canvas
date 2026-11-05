#!/usr/bin/env python3
"""The work of bench/main.mettle, done with cairo, for comparison.
Times are the best of 5 runs. Needs pycairo."""
import time
import cairo

W, H = 1024, 768
seed = 1


def rnd():
    global seed
    seed = (seed * 1664525 + 1013904223) & 0xFFFFFFFF
    return (seed >> 8) / 16777216.0


def circles(cr):
    global seed
    seed = 1
    for _ in range(2000):
        x, y, r = rnd() * 1024, rnd() * 768, 5 + rnd() * 45
        cr.new_path()
        cr.arc(x, y, r, 0, 6.283185307179586)
        cr.set_source_rgba(rnd(), rnd(), rnd(), 0.6)
        cr.fill()


def polyline(cr):
    global seed
    seed = 2
    cr.new_path()
    y = 384.0
    for i in range(20000):
        y = min(758.0, max(10.0, y + (rnd() - 0.5) * 20))
        x = i * 1024 / 20000
        if i == 0:
            cr.move_to(x, y)
        else:
            cr.line_to(x, y)
    cr.set_line_width(1.5)
    cr.set_line_join(cairo.LINE_JOIN_MITER)
    cr.set_line_cap(cairo.LINE_CAP_BUTT)
    cr.set_source_rgba(0x20 / 255, 0x60 / 255, 0xC0 / 255, 1)
    cr.stroke()


def curves(cr):
    global seed
    seed = 3
    cr.set_line_width(4)
    cr.set_line_join(cairo.LINE_JOIN_ROUND)
    cr.set_line_cap(cairo.LINE_CAP_ROUND)
    for _ in range(200):
        cr.new_path()
        cr.move_to(rnd() * 1024, rnd() * 768)
        cr.curve_to(rnd() * 1024, rnd() * 768, rnd() * 1024, rnd() * 768, rnd() * 1024, rnd() * 768)
        cr.set_source_rgba(rnd(), rnd(), rnd(), 1)
        cr.stroke()


def gradients(cr):
    g = cairo.LinearGradient(0, 0, 1024, 768)
    g.add_color_stop_rgba(0, 1, 0, 0, 1)
    g.add_color_stop_rgba(0.5, 0, 1, 0, 1)
    g.add_color_stop_rgba(1, 0, 0, 1, 1)
    r = cairo.RadialGradient(400, 300, 10, 512, 384, 500)
    r.add_color_stop_rgba(0, 1, 1, 1, 1)
    r.add_color_stop_rgba(1, 0, 0, 0, 0.5)
    for _ in range(10):
        cr.rectangle(0, 0, 1024, 768)
        cr.set_source(g)
        cr.fill()
        cr.rectangle(0, 0, 1024, 768)
        cr.set_source(r)
        cr.fill()


def run(name, fn):
    best = 1e9
    for _ in range(5):
        s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        cr = cairo.Context(s)
        cr.set_source_rgb(1, 1, 1)
        cr.paint()
        t0 = time.perf_counter()
        fn(cr)
        s.flush()
        best = min(best, time.perf_counter() - t0)
    print("%s: %.1f ms" % (name, best * 1000))


print("cairo %s, 1024 x 768:" % cairo.cairo_version_string())
run("2000 circles, filled", circles)
run("20000-point polyline, stroked", polyline)
run("200 cubics, stroked round", curves)
run("20 full gradient fills", gradients)
