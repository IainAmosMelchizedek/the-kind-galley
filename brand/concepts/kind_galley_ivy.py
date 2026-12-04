"""The Kind Galley - anchor with green ivy, concept sheet 2.

Writes kind_galley_ivy.svg and kind_galley_ivy.png in the current folder.
Three variants, each shown large and at favicon sizes (32 px and 16 px):
  A  green sprouting leaves only (no vine)
  B  ivy vine twisting around the shank and arms, leaves sprouting from the flukes
  C  same as B in a deeper, cooler green
"""
import math
import cairosvg

NAVY = "#182b35"
SLATE = "#40545a"
CREAM = "#faf6ee"

# Greens: the one exception to the site palette, chosen to sit with
# the navy, cream and terracotta (warm, slightly olive, not neon).
GREENS = {
    "fresh": dict(leaf="#7fae5b", vein="#4f7a37", vine="#6a9a4a"),
    "deep": dict(leaf="#5f9a6a", vein="#3b6b47", vine="#4f8a5c"),
}

STROKE = 6  # anchor line width on the 100 x 100 grid


# ---------- geometry helpers ----------
def cubic(p0, p1, p2, p3, t):
    u = 1 - t
    x = u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0]
    y = u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]
    return x, y


def anchor_path(side):
    """Points down the shank then along one arm (side = -1 left, +1 right)."""
    pts = [(50, 26 + i * (84 - 26) / 40) for i in range(41)]
    p0, p1, p2, p3 = (50, 84), (50 + side * 14, 84), (50 + side * 24, 76), (50 + side * 26, 63)
    pts += [cubic(p0, p1, p2, p3, i / 30) for i in range(1, 31)]
    return pts


def helix(side, phase, amplitude=4.2, turns=4.5):
    """Offset the anchor path sideways by a sine wave to make a twining vine.
    Returns a list of (x, y, in_front) points."""
    pts = anchor_path(side)
    # cumulative length for an even twist
    lengths = [0.0]
    for a, b in zip(pts, pts[1:]):
        lengths.append(lengths[-1] + math.dist(a, b))
    total = lengths[-1]
    out = []
    for i, (x, y) in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, len(pts) - 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1
        nx, ny = -dy / n, dx / n
        theta = 2 * math.pi * turns * lengths[i] / total + phase
        off = amplitude * math.sin(theta)
        out.append((x + nx * off, y + ny * off, math.cos(theta) > 0))
    return out


def polyline(points):
    return "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in points)


def vine_segments(points, front):
    """Split the helix into runs that are in front of (or behind) the anchor."""
    runs, run = [], []
    for x, y, f in points:
        if f == front:
            run.append((x, y))
        elif run:
            runs.append(run)
            run = []
    if run:
        runs.append(run)
    return [r for r in runs if len(r) > 1]


# ---------- leaf shapes ----------
LEAF = "M0 0 C 7 -6, 8 -18, 0 -27 C -8 -18, -7 -6, 0 0 Z"
IVY = (
    "M0 0 C -1 -2, -6 -2, -6 -5 C -6 -7, -3 -7, -2 -6 "
    "C -3 -9, 0 -11, 0 -11 C 0 -11, 3 -9, 2 -6 "
    "C 3 -7, 6 -7, 6 -5 C 6 -2, 1 -2, 0 0 Z"
)


def leaf(x, y, angle, scale, fill, vein):
    return (
        f'<g transform="translate({x:.2f} {y:.2f}) rotate({angle}) scale({scale})">'
        f'<path d="{LEAF}" fill="{fill}"/>'
        f'<path d="M0 -2 L0 -22" stroke="{vein}" stroke-width="1.6" '
        f'stroke-linecap="round" fill="none"/></g>'
    )


def ivy_leaf(x, y, angle, fill):
    return (
        f'<g transform="translate({x:.2f} {y:.2f}) rotate({angle})">'
        f'<path d="{IVY}" fill="{fill}"/></g>'
    )


def sprouts(g):
    """Two leaves fanning out of each fluke tip."""
    out = []
    for side in (-1, 1):
        tx, ty = 50 + side * 26, 63
        out.append(leaf(tx, ty, side * 25, 0.95, g["leaf"], g["vein"]))
        out.append(leaf(tx, ty + 1, side * 70, 0.6, g["leaf"], g["vein"]))
    return "".join(out)


# ---------- the symbol ----------
def symbol(tile, anchor, green, with_vine):
    g = GREENS[green]
    stroke = (
        f'stroke="{anchor}" stroke-width="{STROKE}" stroke-linecap="round" '
        f'stroke-linejoin="round" fill="none"'
    )
    vine_style = (
        f'stroke="{g["vine"]}" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round" fill="none"'
    )
    parts = [f'<rect x="0" y="0" width="100" height="100" rx="22" fill="{tile}"/>']

    strands = [helix(-1, 0.0), helix(1, math.pi)] if with_vine else []

    # vine runs behind the anchor
    for s in strands:
        for run in vine_segments(s, front=False):
            parts.append(f'<path d="{polyline(run)}" {vine_style}/>')

    # the anchor
    parts += [
        f'<circle cx="50" cy="17" r="7" {stroke}/>',
        f'<path d="M35 32 L65 32" {stroke}/>',
        f'<path d="M50 24 L50 84" {stroke}/>',
        f'<path d="M50 84 C 36 84, 26 76, 24 63" {stroke}/>',
        f'<path d="M50 84 C 64 84, 74 76, 76 63" {stroke}/>',
    ]

    # vine runs in front of the anchor, with small ivy leaves
    for s in strands:
        for run in vine_segments(s, front=True):
            parts.append(f'<path d="{polyline(run)}" {vine_style}/>')
        for i in range(10, len(s) - 8, 13):
            x, y, front = s[i]
            if front:
                nx = s[i + 1][0] - s[i - 1][0]
                ny = s[i + 1][1] - s[i - 1][1]
                angle = math.degrees(math.atan2(ny, nx)) + 90 + (35 if i % 2 else -35)
                parts.append(ivy_leaf(x, y, angle, g["leaf"]))

    parts.append(sprouts(g))
    return "".join(parts)


VARIANTS = [
    ("A  Sprouts only", dict(tile=NAVY, anchor=CREAM, green="fresh", with_vine=False)),
    ("B  Ivy, fresh green", dict(tile=NAVY, anchor=CREAM, green="fresh", with_vine=True)),
    ("C  Ivy, deep green", dict(tile=NAVY, anchor=CREAM, green="deep", with_vine=True)),
]

COL_W, PAD = 300, 40
WIDTH = PAD * 2 + COL_W * len(VARIANTS)
HEIGHT = 470

sheet = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
    f'viewBox="0 0 {WIDTH} {HEIGHT}">',
    f'<rect width="100%" height="100%" fill="{CREAM}"/>',
    f'<text x="{PAD}" y="52" font-family="Georgia, serif" font-size="28" '
    f'fill="{NAVY}">The Kind Galley - anchor and ivy concepts</text>',
]
for i, (label, opts) in enumerate(VARIANTS):
    x = PAD + i * COL_W
    sym = symbol(**opts)
    sheet.append(f'<g transform="translate({x + 20} 90) scale(2.2)">{sym}</g>')
    sheet.append(f'<g transform="translate({x + 20} 350) scale(0.32)">{sym}</g>')
    sheet.append(f'<g transform="translate({x + 72} 358) scale(0.16)">{sym}</g>')
    sheet.append(
        f'<text x="{x + 20}" y="420" font-family="Georgia, serif" font-size="20" '
        f'fill="{NAVY}">{label}</text>'
    )
    sheet.append(
        f'<text x="{x + 20}" y="446" font-family="Georgia, serif" font-size="14" '
        f'fill="{SLATE}">favicon sizes: 32 px, 16 px</text>'
    )
sheet.append("</svg>")

svg = "\n".join(sheet)
with open("kind_galley_ivy.svg", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to="kind_galley_ivy.png")
print("Wrote kind_galley_ivy.svg and kind_galley_ivy.png")
