"""turns text into outlines: shaping by HarfBuzz, curves from the font files"""
import io, os
from pathlib import Path
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
F = Path(__file__).resolve().parent / 'fonts'
class Face:
    def __init__(s, pat):
        p = next(Path(d) / f for d, _, fs in os.walk(F, followlinks=True) for f in fs if f == pat); tt = TTFont(p); tt.flavor = None; b = io.BytesIO(); tt.save(b); s.tt = TTFont(io.BytesIO(b.getvalue())); s.upm = s.tt['head'].unitsPerEm; s.gs = s.tt.getGlyphSet(); s.order = s.tt.getGlyphOrder(); s.cmap = s.tt.getBestCmap(); s.hb = hb.Font(hb.Face(hb.Blob(b.getvalue()))); s.cap = getattr(s.tt['OS/2'], 'sCapHeight', 700)
    def shape(s, text, size, track=0, feat=None):
        b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(s.hb, b, feat or {}); k = size / s.upm; x = 0; out = []
        for i, p in zip(b.glyph_infos, b.glyph_positions): out.append((i.codepoint, x + p.x_offset * k, -p.y_offset * k)); x += p.x_advance * k + track
        return x - track, out
    def path(s, text, x, y, size, track=0, align='l', dec=2, feat=None):
        w, gl = s.shape(text, size, track, feat); x -= w if align == 'r' else w / 2 if align == 'c' else 0; k = size / s.upm; pen = SVGPathPen(s.gs, lambda v: (f'%.{dec}f' % v).rstrip('0').rstrip('.'))
        for g, gx, gy in gl: s.gs[s.order[g]].draw(TransformPen(pen, (k, 0, 0, -k, x + gx, y + gy)))
        return pen.getCommands(), w
