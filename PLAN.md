# canvas plan

Goal: a CPU 2D rasteriser into RGBA buffers. Ideas taken from tiny-skia
(API shape, pipeline split), Blend2D (fast analytic coverage, spans),
Skia's raster backend (stroker, gradients, blend modes) and stb_truetype
(signed-area accumulation). MythicUI's `mythic_raster_path` accumulator is
the starting point for coverage.

## Modules

Prefix `canvas_` on every public name.

| Path | What it holds |
|------|---------------|
| src/canvas.mettle | facade, re-exports the public API |
| src/core/color.mettle | colors, premultiplied RGBA, sRGB helpers |
| src/core/pixmap.mettle | RGBA buffer (owned or borrowed), stride, sub-views |
| src/geom/point.mettle | point, rect, size |
| src/geom/transform.mettle | 2x3 affine matrix: identity, translate, scale, rotate, skew, invert |
| src/geom/path.mettle | path builder: move, line, quad, cubic, arc, close; bounds |
| src/geom/flatten.mettle | curve flattening to lines with a tolerance |
| src/geom/stroke.mettle | stroker: width, joins (miter, round, bevel), caps (butt, round, square), dashes |
| src/geom/svg_path.mettle | SVG path data parser (all commands, relative and absolute) |
| src/raster/coverage.mettle | signed-area accumulator, non-zero and even-odd fill rules |
| src/raster/mask.mettle | alpha masks for clipping (rect fast path, path masks) |
| src/raster/spans.mettle | span blitter: coverage to pixels |
| src/paint/shader.mettle | solid, linear, radial (two-point conical) gradients, image patterns with spread modes |
| src/paint/blend.mettle | Porter-Duff and separable/non-separable blend modes |
| src/paint/paint.mettle | paint state: shader, blend mode, opacity, anti-alias flag |
| src/canvas/draw.mettle | the drawing context: save/restore, transform, clip, fill_path, stroke_path, draw_pixmap |
| src/canvas/text.mettle | text through `font` glyph outlines |
| src/io/png.mettle | PNG export through Etch |

## Build order

1. core: color, pixmap. Tests: premultiply round trips.
2. geom: point, transform, path, flatten. Tests: bounds, transform algebra, flatness.
3. raster: coverage with both fill rules, span blitter, solid fill.
   First visible result: filled shapes in a pixmap.
4. io/png via Etch, so tests can compare against reference images.
5. stroke: joins, caps, dashes. Tests against reference renders.
6. paint: gradients, image patterns, blend modes.
7. mask: clipping by rect and path.
8. svg_path parser, with fuzzing.
9. canvas/draw context tying it together; then text via `font`.
10. Benchmarks against tiny-skia, docs, examples (mistplot export, MythicUI use).

## Testing

- Reference images rendered by tiny-skia / resvg, compared with a small
  per-pixel tolerance.
- Fuzz the SVG path parser and the rasteriser with random paths; never crash.
- All tests pass in debug, release and the `safe` profile.

## Users

mistplot (PNG export), MythicUI.
