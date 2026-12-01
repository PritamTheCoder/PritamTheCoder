"""Original pixel portrait: a man with a medium-long wolf cut and fair skin,
in a charcoal hoodie with ember drawstrings (the profile's accent).

Built from rasterised primitives on a 32x32 grid, then hand-placed features,
automatic outer outline, and emitted as merged <rect> runs (crisp edges).

Frames:
  open / nod   -> streak live: head nods to a beat, music note rises.
  blink        -> one blink per loop so he reads as alive.
  sleep        -> streak is 0: eyes shut, z's drift up.
"""

GW, GH = 32, 32

PALETTE = {
    "K": "#24150D",  # outline
    "h": "#2E211A",  # hair, deep
    "H": "#4B3427",  # hair, mid
    "L": "#7A5641",  # hair, highlight
    "s": "#F8DCC8",  # skin
    "S": "#EABBA2",  # skin shade
    "t": "#DCAA92",  # stubble
    "e": "#24150D",  # eyes / brows line
    "w": "#FFFFFF",  # eye glint
    "m": "#9C4A40",  # mouth
    "c": "#3A4250",  # hoodie
    "C": "#2A3039",  # hoodie shade
    "a": "#FF8A3D",  # drawstrings (accent)
    "n": "#FF8A3D",  # music note (accent)
    "z": "#8B949E",  # sleep z
}

HAIR = {"h", "H", "L"}


def _new():
    return [[None] * GW for _ in range(GH)]


def _inside(cx, cy, rx, ry, x, y):
    return ((x + 0.5 - cx) / rx) ** 2 + ((y + 0.5 - cy) / ry) ** 2 <= 1


def _ellipse(g, cx, cy, rx, ry, c, only=None, skip=None):
    for y in range(GH):
        for x in range(GW):
            if _inside(cx, cy, rx, ry, x, y):
                if only is not None and g[y][x] not in only:
                    continue
                if skip is not None and g[y][x] in skip:
                    continue
                g[y][x] = c


def _put(g, pts, c):
    for x, y in pts:
        if 0 <= x < GW and 0 <= y < GH:
            g[y][x] = c


def _outline(g, color="K", ignore=("n", "z")):
    out = [row[:] for row in g]
    for y in range(GH):
        for x in range(GW):
            if g[y][x] is None:
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nx, ny = x + dx, y + dy
                    if 0 <= nx < GW and 0 <= ny < GH and g[ny][nx] not in (None,) + tuple(ignore):
                        out[y][x] = color
                        break
    return out


def _shift(g, dy):
    """Move every pixel down by dy (head nod), clipping at the bottom."""
    out = _new()
    for y in range(GH):
        for x in range(GW):
            if g[y][x] is not None and 0 <= y + dy < GH:
                out[y + dy][x] = g[y][x]
    return out


def _body(g):
    # broad hoodie shoulders, hood collar ring, drawstrings in the accent
    _ellipse(g, 16, 34, 16, 9, "c")
    for y in range(GH):
        for x in range(GW):
            if g[y][x] == "c" and (x <= 4 or x >= 27 or y >= 30):
                g[y][x] = "C"
    _ellipse(g, 16, 26, 7.0, 2.2, "C", only={"c"})
    for y in range(20, 27):
        for x in range(12, 20):
            g[y][x] = "S" if y <= 22 else "s"
    _ellipse(g, 16, 26.6, 4.2, 1.3, "C")
    _put(g, [(13, 28), (13, 29), (13, 30), (18, 28), (18, 29), (18, 30)], "a")


def _head(g, eyes):
    # back hair: crown volume plus long shaggy layers behind the shoulders
    _ellipse(g, 16, 10.5, 10.6, 8.4, "h")
    _ellipse(g, 7.6, 18.5, 3.6, 7.6, "h")
    _ellipse(g, 24.4, 18.5, 3.6, 7.6, "h")
    # broken wolf-cut silhouette: crown tufts and outward flicks at the ends
    _put(g, [(9, 2), (10, 1), (13, 1), (14, 0), (15, 1), (19, 1), (20, 0), (22, 2), (23, 3),
             (5, 6), (26, 6), (4, 20), (3, 21), (27, 20), (28, 21), (4, 25), (5, 26),
             (27, 25), (26, 26), (8, 26), (23, 26)], "h")
    for x, y in ((11, 2), (12, 2), (17, 2), (18, 2), (5, 23), (26, 23), (6, 25), (25, 25),
                 (7, 26), (24, 26), (4, 15), (27, 15)):
        if g[y][x] in HAIR:
            g[y][x] = None

    # face: narrower brow, squarer jaw, real chin
    _ellipse(g, 16, 14.8, 6.3, 6.9, "s")
    for y in range(17, 22):
        for x in range(11, 21):
            g[y][x] = "s"
    _put(g, [(x, 22) for x in range(13, 19)], "s")
    for y in range(GH):
        for x in range(GW):
            if g[y][x] == "s" and (y >= 21 or x >= 20):
                g[y][x] = "S"
    # light stubble along jaw and chin
    _put(g, [(14, 22), (15, 22), (16, 22), (17, 22)], "t")

    # front hair: crown cap and a choppy curtain fringe parted right of centre
    _ellipse(g, 15.6, 7.4, 9.8, 5.4, "H")
    fringe = {
        11: [9, 10, 11, 12, 13, 14, 15, 18, 19, 20, 21, 22],
        12: [9, 10, 12, 13, 14, 19, 20, 22],
        13: [9, 13, 20, 22],
    }
    for y, xs in fringe.items():
        _put(g, [(x, y) for x in xs], "H")
    # side layers framing the face, shorter at the cheek, flicking out at the jaw
    _put(g, [(9, y) for y in range(12, 19)] + [(10, 12)], "H")
    _put(g, [(22, y) for y in range(12, 19)] + [(21, 12)], "H")
    _put(g, [(8, 19), (8, 20), (7, 21), (23, 19), (23, 20), (24, 21)], "H")
    # strand highlights that follow the flow of the cut
    # one continuous mass: crown and upper layers share the mid tone (no "cap" edge)
    for y in range(0, 14):
        for x in range(GW):
            if g[y][x] == "h":
                g[y][x] = "H"
    _put(g, [(11, 5), (12, 4), (15, 3), (16, 3), (19, 4), (20, 5), (12, 8), (19, 8), (7, 12), (24, 12)], "L")
    # deep tone where hair meets skin, and the skin shadow beneath it
    for y in range(GH - 1):
        for x in range(GW):
            if g[y][x] == "H" and g[y + 1][x] in ("s", "S", "t"):
                g[y][x] = "h"
    for y in range(GH - 1):
        for x in range(GW):
            if g[y][x] in HAIR and g[y + 1][x] == "s":
                g[y + 1][x] = "S"

    # brows: thick, slightly angled
    _put(g, [(10, 14), (11, 13), (12, 13), (13, 13), (18, 13), (19, 13), (20, 13), (21, 14)], "h")
    # eyes
    if eyes == "open":
        _put(g, [(12, 15), (13, 15), (12, 16), (13, 16), (18, 15), (19, 15), (18, 16), (19, 16)], "e")
        _put(g, [(12, 15), (18, 15)], "w")
    else:
        _put(g, [(11, 16), (12, 16), (13, 16), (18, 16), (19, 16), (20, 16)], "e")
    # nose: shadow side only
    _put(g, [(16, 17), (16, 18), (15, 18)], "S")
    # mouth: an easy half-smirk; a neutral line while asleep
    if eyes == "sleep":
        _put(g, [(15, 20), (16, 20)], "m")
    else:
        _put(g, [(14, 20), (15, 20), (16, 20), (17, 20)], "m")
        _put(g, [(18, 19)], "S")


def _note(g, x, y):
    """Pixel eighth note, top-left at (x, y)."""
    _put(g, [(x + 2, y), (x + 3, y), (x + 2, y + 1), (x + 4, y + 1), (x + 2, y + 2),
             (x + 2, y + 3), (x, y + 4), (x + 1, y + 4), (x + 2, y + 4), (x, y + 5), (x + 1, y + 5)], "n")


def frame(name):
    head = _new()
    _head(head, {"open": "open", "nod": "open", "blink": "closed", "sleep": "sleep"}[name])
    if name == "nod":
        head = _shift(head, 1)
    g = _new()
    _body(g)
    for y in range(GH):
        for x in range(GW):
            if head[y][x] is not None:
                # hair layers fall in front of the shoulders, face sits above the neck
                g[y][x] = head[y][x]
    g = _outline(g)
    if name == "open":
        _note(g, 27, 1)
    elif name == "nod":
        _note(g, 28, 0)
    return g


def rects(g, px, ox, oy, colors=PALETTE):
    out = []
    for y in range(GH):
        x = 0
        while x < GW:
            c = g[y][x]
            if c is None:
                x += 1
                continue
            x1 = x
            while x1 + 1 < GW and g[y][x1 + 1] == c:
                x1 += 1
            out.append(
                f'<rect x="{ox + x * px:g}" y="{oy + y * px:g}" width="{(x1 - x + 1) * px:g}" '
                f'height="{px:g}" fill="{colors[c]}"/>'
            )
            x = x1 + 1
    return "".join(out)


def sleep_z(px, ox, oy, color):
    z_big = ["XXX", "..X", ".X.", "X..", "XXX"]
    z_small = ["XX", ".X", "XX"]
    parts = []
    for glyph, gx, gy in ((z_big, 27, 3), (z_small, 30, -1)):
        for r, row in enumerate(glyph):
            for c, ch in enumerate(row):
                if ch == "X":
                    parts.append(
                        f'<rect x="{ox + (gx + c) * px:g}" y="{oy + (gy + r) * px:g}" '
                        f'width="{px:g}" height="{px:g}" fill="{color}"/>'
                    )
    return parts
