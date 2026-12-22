"""Text as real dots: reads the LED font on its own grid, one dot per voxel."""
import io, sys
from functools import lru_cache
from pathlib import Path
import cv2, numpy as np, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from fontTools.pens.recordingPen import DecomposingRecordingPen
FONTS = Path(__file__).resolve().parent / 'fonts'
U = 480                                                # font units per dot; the em is 17 dots

@lru_cache(None)
def led_font(sub, w):
    """the square dot cut of Handjet, as the bytes of a plain font file"""
    tt = instancer.instantiateVariableFont(TTFont(next(FONTS.rglob(f'handjet-{sub}-full-normal.woff2'))), dict(ELGR=1, ELSH=2, wght=w)); tt.flavor = None; b = io.BytesIO(); tt.save(b); return b.getvalue()

class Face:
    def __init__(s, sub, w):
        b = led_font(sub, w); s.tt = TTFont(io.BytesIO(b)); s.gs = s.tt.getGlyphSet(); s.order = s.tt.getGlyphOrder(); s.hb = hb.Font(hb.Face(hb.Blob(b))); s.cache = {}
    def glyph(s, gid):
        """dots of one glyph as (column, row) in half dots from its origin, on whichever half of the grid it sits"""
        if gid not in s.cache:
            pen = DecomposingRecordingPen(s.gs); s.gs[s.order[gid]].draw(pen); polys, cur = [], []
            for op, a in pen.value:
                if op == 'moveTo': cur = [a[0]]
                elif op == 'lineTo': cur.append(a[0])
                elif op in ('qCurveTo', 'curveTo'): cur += [p for p in a if p]
                elif op == 'closePath' and len(cur) > 2: polys.append(np.array(cur, float))
            k = 8; N = 40; im = np.zeros((N * k, N * k), 'u1')                    # 8 px per dot, origin at dot (12, 26)
            for p in polys: cv2.fillPoly(im, [np.round(np.stack([p[:, 0] / U * k + 12 * k, 26 * k - p[:, 1] / U * k], 1)).astype(np.int32)], 1)
            best = None
            for hx in (0, 1):
                for hy in (0, 1):
                    c = np.roll(im, (-hy * k // 2, -hx * k // 2), (0, 1)).reshape(N, k, N, k).mean((1, 3)); score = np.abs(c - .5)[c > .02].sum() if (c > .02).any() else 0
                    score = -(np.minimum(c, 1 - c)).sum()
                    if best is None or score > best[0] + 1e-6: best = (score, c > .42, hx, hy)
            _, c, hx, hy = best; r, q = np.where(c); s.cache[gid] = [(2 * (x - 12) + hx, 2 * (y - 26) + hy) for x, y in zip(q, r)]
        return s.cache[gid]

@lru_cache(None)
def face(sub, w): return Face(sub, w)

@lru_cache(None)
def dots(text, w=400):
    """boolean picture of a line of text (row 0 at the top) and how many rows sit above the baseline"""
    ar = any('\u0600' <= c <= '\u06ff' for c in text); f = face('arabic' if ar else 'latin', w)
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(f.hb, b); pts = []; pen = 0
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        ox, oy = round((pen + p.x_offset) / (U / 2)), round(p.y_offset / (U / 2))
        pts += [((ox + x) // 2, (y - oy) // 2) for x, y in f.glyph(i.codepoint)]; pen += p.x_advance
    pts = np.array(pts); x0, y0 = pts.min(0); x1, y1 = pts.max(0); a = np.zeros((y1 - y0 + 1, x1 - x0 + 1), bool); a[pts[:, 1] - y0, pts[:, 0] - x0] = True
    return a, -y0

if __name__ == '__main__':
    for t in sys.argv[1:]:
        a, b = dots(t); print(t, a.shape, 'rows above baseline', b)
        for i, r in enumerate(a): print(''.join('█' if x else ' ' for x in r), '<' if i == b - 1 else '')
