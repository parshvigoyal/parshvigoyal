"""Small toolkit for hand-built SVG assets.

Text is converted to vector paths with fontTools, so every asset renders
identically on GitHub (no web fonts are loaded inside <img> SVGs).
Fonts live in /fonts (SIL Open Font License): Bricolage Grotesque,
JetBrains Mono and Figtree — the same families as the portfolio.
"""
import os
from functools import lru_cache
from xml.sax.saxutils import escape

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "fonts")
ASSETS = os.path.join(ROOT, "assets")

# Portfolio palette (parshvigoyal.github.io/parshvi-portfolio)
INK = "#04050c"
INK2 = "#0b0d1f"
INK3 = "#181b36"
PAPER = "#eef0ff"
MUTED = "#9ba1c4"
NEBULA = "#b49bff"
AURORA = "#7af0d2"
PINK = "#ff8fc8"
LINE = "#2a2f57"


class Font:
    def __init__(self, name):
        self.tt = TTFont(os.path.join(FONTS, f"{name}.ttf"))
        self.gs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.upm = self.tt["head"].unitsPerEm
        self.hmtx = self.tt["hmtx"]
        self.kern = self._load_kerning()

    def _load_kerning(self):
        # Pair kerning from GPOS PairPos format 1 (good enough for display text).
        pairs = {}
        if "GPOS" not in self.tt:
            return pairs
        for lookup in self.tt["GPOS"].table.LookupList.Lookup:
            for sub in lookup.SubTable:
                st = getattr(sub, "ExtSubTable", sub)
                if getattr(st, "LookupType", None) != 2 or st.Format != 1:
                    continue
                for i, first in enumerate(st.Coverage.glyphs):
                    for rec in st.PairSet[i].PairValueRecord:
                        v = getattr(rec.Value1, "XAdvance", 0) if rec.Value1 else 0
                        if v:
                            pairs[(first, rec.SecondGlyph)] = v
        return pairs

    def glyph(self, ch):
        return self.cmap.get(ord(ch)) or self.cmap.get(ord("?"))

    def width(self, text, size, tracking=0.0):
        names = [self.glyph(c) for c in text]
        w = 0
        for i, g in enumerate(names):
            w += self.hmtx[g][0]
            if i + 1 < len(names):
                w += self.kern.get((g, names[i + 1]), 0)
        return w * size / self.upm + tracking * size * max(0, len(text) - 1)

    def path(self, text, size, x=0.0, y=0.0, tracking=0.0, anchor="start"):
        """Return SVG path data for text with its baseline at y."""
        if anchor != "start":
            w = self.width(text, size, tracking)
            x -= w / 2 if anchor == "middle" else w
        scale = size / self.upm
        pen = SVGPathPen(self.gs, ntos=lambda v: ("%.1f" % v).rstrip("0").rstrip("."))
        names = [self.glyph(c) for c in text]
        cx = 0.0
        for i, g in enumerate(names):
            tp = TransformPen(pen, (scale, 0, 0, -scale, x + cx * scale, y))
            self.gs[g].draw(tp)
            adv = self.hmtx[g][0]
            if i + 1 < len(names):
                adv += self.kern.get((g, names[i + 1]), 0)
            cx += adv + tracking * self.upm
        return pen.getCommands()


@lru_cache(None)
def font(name):
    return Font(name)


def text(s, size, x, y, fill=PAPER, face="body", tracking=0.0, anchor="start", cls="", opacity=None, extra=""):
    d = font(face).path(s, size, x, y, tracking, anchor)
    attrs = f' class="{cls}"' if cls else ""
    if opacity is not None:
        attrs += f' opacity="{opacity}"'
    return f'<path d="{d}" fill="{fill}"{attrs}{extra}/>'


def wrap(s, size, width, face="body"):
    words, lines, cur = s.split(), [], ""
    for w in words:
        t = f"{cur} {w}".strip()
        if font(face).width(t, size) > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    return lines


def svg(w, h, body, title, css="", defs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{escape(title)}"><title>{escape(title)}</title>'
        f"<style>{css}@media (prefers-reduced-motion: reduce){{*{{animation:none!important}}}}</style>"
        f"<defs>{defs}</defs>{body}</svg>"
    )


def write(name, content):
    os.makedirs(ASSETS, exist_ok=True)
    path = os.path.join(ASSETS, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)
    return path
