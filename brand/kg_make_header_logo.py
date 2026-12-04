"""Step 11: The Kind Galley header logo (kg_make_header_logo.py).

The short lockup (symbol + "The Kind Galley") for the website header, on the
navy header background: no tile, cream anchor and name, and NO margin around
it, so its left edge lines up exactly with the byline text underneath.
Needs kg_mark.py and kg_type.py in the same folder.
Writes Logos\\web\\kind-galley-header.svg
"""
import io
from pathlib import Path

import cairosvg
from PIL import Image

from kg_mark import CREAM, symbol
from kg_type import NAME_FONT, cap_height, text_outline

NAME = "The Kind Galley"
SYMBOL = 200      # symbol drawn at 200 x 200 before trimming
GAP = 30          # space between the visible edge of the symbol and the name
NAME_SIZE = 104
MARK = dict(tile=None, anchor=CREAM)

OUT = Path("Logos") / "web"
OUT.mkdir(parents=True, exist_ok=True)


def visible_box(mark):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="1000" '
        f'viewBox="0 0 100 100">{symbol(**mark)}</svg>'
    )
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"))
    left, top, right, bottom = Image.open(io.BytesIO(png)).getbbox()
    return left / 10, top / 10, right / 10, bottom / 10


k = SYMBOL / 100
bx0, by0, bx1, by1 = visible_box(MARK)
art_w, art_h = (bx1 - bx0) * k, (by1 - by0) * k
name_cap = cap_height(NAME_FONT, NAME_SIZE)
text_x = art_w + GAP
name_d, name_w = text_outline(NAME, NAME_FONT, NAME_SIZE, text_x, (art_h - name_cap) / 2 + name_cap)
width, height = text_x + name_w, art_h

svg = (
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height:.0f}" '
    f'viewBox="0 0 {width:.2f} {height:.2f}">'
    f'<g transform="translate({-bx0 * k:.2f} {-by0 * k:.2f}) scale({k})">{symbol(**MARK)}</g>'
    f'<path d="{name_d}" fill="{CREAM}"/>'
    f"</svg>"
)
path = OUT / "kind-galley-header.svg"
path.write_text(svg, encoding="utf-8")
print(path, f"({width:.0f} x {height:.0f})")
