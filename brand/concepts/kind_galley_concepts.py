"""The Kind Galley - anchor sprout concept sheet.

Writes kind_galley_concepts.svg and kind_galley_concepts.png in the current folder.
Four colour variants, each shown large and at favicon sizes (32 px and 16 px).
"""
import cairosvg

NAVY = "#182b35"
SLATE = "#40545a"
RUST = "#85442d"
SAGE_GREY = "#aebdb9"
TERRACOTTA = "#c56b48"
PALE_SAGE = "#dde9e6"
CREAM = "#faf6ee"

# One leaf, drawn pointing straight up from its base at (0, 0).
LEAF = "M0 0 C 7 -6, 8 -18, 0 -27 C -8 -18, -7 -6, 0 0 Z"


def leaf(x, y, angle, fill, vein):
    return (
        f'<g transform="translate({x} {y}) rotate({angle})">'
        f'<path d="{LEAF}" fill="{fill}"/>'
        f'<path d="M0 -2 L0 -22" stroke="{vein}" stroke-width="1.6" '
        f'stroke-linecap="round" fill="none"/>'
        f"</g>"
    )


def symbol(tile, anchor, leaf_fill, vein):
    """Return the symbol as SVG markup on a 100 x 100 grid."""
    stroke = (
        f'stroke="{anchor}" stroke-width="6" stroke-linecap="round" '
        f'stroke-linejoin="round" fill="none"'
    )
    return (
        f'<rect x="0" y="0" width="100" height="100" rx="22" fill="{tile}"/>'
        # ring
        f'<circle cx="50" cy="17" r="7" {stroke}/>'
        # stock (cross bar)
        f'<path d="M35 32 L65 32" {stroke}/>'
        # shank
        f'<path d="M50 24 L50 84" {stroke}/>'
        # arms curving up from the crown
        f'<path d="M50 84 C 36 84, 26 76, 24 63" {stroke}/>'
        f'<path d="M50 84 C 64 84, 74 76, 76 63" {stroke}/>'
        # leaves sprouting from the arm tips
        + leaf(24, 64, -28, leaf_fill, vein)
        + leaf(76, 64, 28, leaf_fill, vein)
    )


VARIANTS = [
    ("A  Terracotta leaves", dict(tile=NAVY, anchor=CREAM, leaf_fill=TERRACOTTA, vein=RUST)),
    ("B  Sage leaves", dict(tile=NAVY, anchor=CREAM, leaf_fill=PALE_SAGE, vein=SAGE_GREY)),
    ("C  Cream tile", dict(tile=CREAM, anchor=NAVY, leaf_fill=TERRACOTTA, vein=RUST)),
    ("D  Slate tile", dict(tile=SLATE, anchor=CREAM, leaf_fill=TERRACOTTA, vein=RUST)),
]

COL_W, PAD = 300, 40
WIDTH = PAD * 2 + COL_W * len(VARIANTS)
HEIGHT = 470

parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
    f'viewBox="0 0 {WIDTH} {HEIGHT}">',
    f'<rect width="100%" height="100%" fill="{CREAM}"/>',
    f'<text x="{PAD}" y="52" font-family="Georgia, serif" font-size="28" '
    f'fill="{NAVY}">The Kind Galley - anchor sprout concepts</text>',
]
for i, (label, colours) in enumerate(VARIANTS):
    x = PAD + i * COL_W
    sym = symbol(**colours)
    parts.append(f'<g transform="translate({x + 20} 90) scale(2.2)">{sym}</g>')
    parts.append(f'<g transform="translate({x + 20} 350) scale(0.32)">{sym}</g>')
    parts.append(f'<g transform="translate({x + 72} 358) scale(0.16)">{sym}</g>')
    parts.append(
        f'<text x="{x + 20}" y="420" font-family="Georgia, serif" font-size="20" '
        f'fill="{NAVY}">{label}</text>'
    )
    parts.append(
        f'<text x="{x + 20}" y="446" font-family="Georgia, serif" font-size="14" '
        f'fill="{SLATE}">favicon sizes: 32 px, 16 px</text>'
    )
parts.append("</svg>")

svg = "\n".join(parts)
with open("kind_galley_concepts.svg", "w", encoding="utf-8") as f:
    f.write(svg)
cairosvg.svg2png(bytestring=svg.encode("utf-8"), write_to="kind_galley_concepts.png")
print("Wrote kind_galley_concepts.svg and kind_galley_concepts.png")
