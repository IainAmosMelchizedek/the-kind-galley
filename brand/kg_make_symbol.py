"""Step 5: The Kind Galley symbol files (kg_make_symbol.py).

Needs kg_mark.py in the same folder. Writes into Logos\\symbol\\:
  kind-galley-symbol-dark   navy tile, cream anchor (main version)
  kind-galley-symbol-light  cream tile, navy anchor
each as .svg, .png (1024 and 512 px) and .jpg (1024 px).
"""
from pathlib import Path

import cairosvg
from PIL import Image

from kg_mark import CREAM, NAVY, svg_document, symbol

OUT = Path("Logos") / "symbol"
OUT.mkdir(parents=True, exist_ok=True)

VERSIONS = {
    "dark": dict(tile=NAVY, anchor=CREAM),
    "light": dict(tile=CREAM, anchor=NAVY),
}

for name, colours in VERSIONS.items():
    base = OUT / f"kind-galley-symbol-{name}"
    inner = symbol(**colours)

    svg = svg_document(inner, 1024)
    base.with_suffix(".svg").write_text(svg, encoding="utf-8")

    for px in (1024, 512):
        cairosvg.svg2png(
            bytestring=svg_document(inner, px).encode("utf-8"),
            write_to=str(OUT / f"kind-galley-symbol-{name}-{px}.png"),
        )

    # JPG has no transparency: flatten the rounded corners onto white.
    png = Image.open(OUT / f"kind-galley-symbol-{name}-1024.png").convert("RGBA")
    page = Image.new("RGBA", png.size, "#ffffff")
    page.alpha_composite(png)
    page.convert("RGB").save(base.with_suffix(".jpg"), quality=95)

for f in sorted(OUT.iterdir()):
    print(f)
