"""Step 7: The Kind Galley short lockup (kg_make_lockup_short.py).

Symbol + "The Kind Galley" (no tagline), for headers and tight spaces.
Needs kg_mark.py and kg_type.py in the same folder, and fonttools installed.
Writes into Logos\\lockup-short\\:
  kind-galley-lockup-short-light   for light backgrounds: navy tile symbol, navy name
  kind-galley-lockup-short-dark    for dark backgrounds: no tile, cream anchor and name
each as .svg and .png (2400 and 1200 px wide, transparent) and .jpg (2400 px wide).
"""
import io
from pathlib import Path

import cairosvg
from PIL import Image

from kg_mark import CREAM, NAVY, symbol
from kg_type import NAME_FONT, cap_height, text_outline

NAME = "The Kind Galley"

OUT = Path("Logos") / "lockup-short"
OUT.mkdir(parents=True, exist_ok=True)

# Layout, in SVG units
SYMBOL = 200      # symbol is 200 x 200
GAP = 30          # space between the visible edge of the symbol and the text
NAME_SIZE = 104
PAD = 40          # margin around everything

VERSIONS = {
    "light": dict(
        mark=dict(tile=NAVY, anchor=CREAM),
        name=NAVY, page="#ffffff",
    ),
    "dark": dict(
        mark=dict(tile=None, anchor=CREAM),
        name=CREAM, page=NAVY,
    ),
}


def visible_box(mark):
    """Measure where the symbol's drawing actually is inside its 100 x 100 grid,
    so a symbol without a tile doesn't leave empty space beside the text."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" '
        f'viewBox="0 0 100 100">{symbol(**mark)}</svg>'
    )
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"))
    left, top, right, bottom = Image.open(io.BytesIO(png)).getbbox()
    return left / 10, top / 10, right / 10, bottom / 10


def build(colours):
    k = SYMBOL / 100
    bx0, by0, bx1, by1 = visible_box(colours["mark"])
    art_w, art_h = (bx1 - bx0) * k, (by1 - by0) * k
    sym_x, sym_y = PAD - bx0 * k, PAD - by0 * k    # place the visible drawing at the margin

    name_cap = cap_height(NAME_FONT, NAME_SIZE)
    top = PAD + (art_h - name_cap) / 2             # centre the name on the drawing
    text_x = PAD + art_w + GAP

    name_d, name_w = text_outline(NAME, NAME_FONT, NAME_SIZE, text_x, top + name_cap)
    width = text_x + name_w + PAD
    height = art_h + 2 * PAD

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
        f'viewBox="0 0 {width:.2f} {height:.2f}">'
        f'<g transform="translate({sym_x:.2f} {sym_y:.2f}) scale({k})">'
        f'{symbol(**colours["mark"])}</g>'
        f'<path d="{name_d}" fill="{colours["name"]}"/>'
        f"</svg>"
    )
    return svg, width


for version, colours in VERSIONS.items():
    svg, width = build(colours)
    base = OUT / f"kind-galley-lockup-short-{version}"
    base.with_suffix(".svg").write_text(svg, encoding="utf-8")

    for px in (2400, 1200):
        cairosvg.svg2png(
            bytestring=svg.encode("utf-8"), output_width=px,
            write_to=str(OUT / f"kind-galley-lockup-short-{version}-{px}.png"),
        )

    png = Image.open(OUT / f"kind-galley-lockup-short-{version}-2400.png").convert("RGBA")
    page = Image.new("RGBA", png.size, colours["page"])
    page.alpha_composite(png)
    page.convert("RGB").save(base.with_suffix(".jpg"), quality=95)

for f in sorted(OUT.iterdir()):
    print(f)
