"""Step 8: The Kind Galley favicon set (kg_make_favicon.py).

Needs kg_mark.py in the same folder. Writes into Logos\\favicon\\:
  favicon.ico            16, 32 and 48 px in one file (browser tabs)
  favicon.svg            scalable version for modern browsers
  favicon-16.png         16 px
  favicon-32.png         32 px
  apple-touch-icon.png   180 px, square, for iPhone/iPad home screens
  icon-192.png           192 px, for Android home screens
  icon-512.png           512 px, for Android splash screens and app listings

The navy tile is kept (outside its rounded corners is transparent) so the icon
stays visible on both light and dark browser tabs. At 16 px the twisting vine
turns to mush, so that one size uses the same anchor with only the sprouting
leaves; every other size shows the full ivy.
"""
import io
from pathlib import Path

import cairosvg
from PIL import Image

from kg_mark import NAVY, svg_document, symbol

OUT = Path("Logos") / "favicon"
OUT.mkdir(parents=True, exist_ok=True)

FULL = symbol()                      # navy tile, cream anchor, deep green ivy
SIMPLE = symbol(with_vine=False)     # same, sprouting leaves only (for 16 px)


def render(inner, px):
    png = cairosvg.svg2png(bytestring=svg_document(inner, px).encode("utf-8"))
    return Image.open(io.BytesIO(png)).convert("RGBA")


# Scalable icon
(OUT / "favicon.svg").write_text(svg_document(FULL, 512), encoding="utf-8")

# Small PNGs
render(SIMPLE, 16).save(OUT / "favicon-16.png")
render(FULL, 32).save(OUT / "favicon-32.png")

# Multi-size .ico: draw each size separately so every one is sharp
sizes = {16: render(SIMPLE, 16), 32: render(FULL, 32), 48: render(FULL, 48)}
sizes[48].save(
    OUT / "favicon.ico",
    format="ICO",
    sizes=[(16, 16), (32, 32), (48, 48)],
    append_images=[sizes[16], sizes[32]],
)

# Home-screen icons
render(FULL, 192).save(OUT / "icon-192.png")
render(FULL, 512).save(OUT / "icon-512.png")

# Apple rounds the corners itself and shows black behind transparency,
# so fill the corners with navy to make a full square.
apple = render(FULL, 180)
square = Image.new("RGBA", apple.size, NAVY)
square.alpha_composite(apple)
square.convert("RGB").save(OUT / "apple-touch-icon.png")

for f in sorted(OUT.iterdir()):
    print(f)
