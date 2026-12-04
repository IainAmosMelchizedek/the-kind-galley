"""The Kind Galley type: turns text into SVG outlines so logos look identical everywhere.

Fonts match the website: Georgia Bold for the name (the site's heading font) and
Segoe UI for the tagline (what the site's system-ui text uses on Windows).
"""
import os
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FONT_DIR = Path(os.environ.get("KG_FONT_DIR", r"C:\Windows\Fonts"))
NAME_FONT = FONT_DIR / os.environ.get("KG_NAME_FONT", "georgiab.ttf")
TAGLINE_FONT = FONT_DIR / os.environ.get("KG_TAGLINE_FONT", "segoeui.ttf")

_cache = {}


def _font(path):
    if path not in _cache:
        _cache[path] = TTFont(str(path))
    return _cache[path]


def text_outline(text, font_path, size, x=0.0, baseline=0.0, tracking=0.0):
    """Return (svg_path_d, width) for text set at `size` px, starting at x on `baseline`.

    tracking is extra space between letters, in em (0.02 = 2% of the size).
    """
    font = _font(font_path)
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    scale = size / font["head"].unitsPerEm
    kern = _kerning(font)

    pen = SVGPathPen(glyphs)
    cursor = 0.0
    previous = None
    for ch in text:
        name = cmap.get(ord(ch))
        if name is None:
            continue
        if previous is not None:
            cursor += kern.get((previous, name), 0)
        # font units are y-up; SVG is y-down, so flip and move to the baseline
        tpen = TransformPen(pen, (scale, 0, 0, -scale, x + cursor * scale, baseline))
        glyphs[name].draw(tpen)
        cursor += glyphs[name].width + tracking * font["head"].unitsPerEm
        previous = name
    return pen.getCommands(), cursor * scale


def cap_height(font_path, size):
    font = _font(font_path)
    os2 = font["OS/2"]
    capital = getattr(os2, "sCapHeight", 0) or int(font["head"].unitsPerEm * 0.7)
    return capital * size / font["head"].unitsPerEm


def _kerning(font):
    """Simple pair kerning from the legacy 'kern' table, if the font has one."""
    pairs = {}
    if "kern" in font:
        for table in font["kern"].kernTables:
            pairs.update(getattr(table, "kernTable", {}))
    return pairs
