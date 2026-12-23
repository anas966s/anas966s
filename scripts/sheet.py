"""one hairline system for every drawing"""
from pathlib import Path
import numpy as np
from lettering import Face
ASSETS = Path(__file__).resolve().parent.parent / 'assets'
BG, FAINT, WALL, LINE, EDGE, DIM, SOFT, TEXT, PALE = '#0d1117', '#161b22', '#1f262e', '#30363d', '#484f58', '#6e7681', '#8b949e', '#c9d1d9', '#cdd5dc'
GREEN, LEAF, RAIN, CYAN = '#238636', '#4f9e74', '#00ff41', '#7fb3bf'
WORDS = '24020004 3c041001 0000000c 2402000a 0000000c 416e6173 2053686f 67646172 00000000'.split()   # the MIPS program that prints the name
HEX = ''.join(WORDS)
mono, thin = Face('ibm-plex-mono-latin-400-normal.woff2'), Face('big-shoulders-display-latin-300-normal.woff2')
ar, ar_light = Face('ibm-plex-sans-arabic-arabic-400-normal.woff2'), Face('ibm-plex-sans-arabic-arabic-300-normal.woff2')
n = lambda v: f'{v:.2f}'.rstrip('0').rstrip('.')

class Sheet:
    def __init__(s, w, h, label): s.w, s.h, s.label, s.defs, s.css, s.out = w, h, label, [], [], []
    def add(s, *x): s.out += x
    def text(s, t, x, y, size, fill, align='l', face=None): d, w = (face or mono).path(t, x, y, size, align=align); s.add(f'<path d="{d}" fill="{fill}"/>'); return w
    def line(s, d, c=LINE, w=1.4, more=''): s.add(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" {more}/>')
    def ramp(s, key, stops, x2=0, y2=1, more=''): s.defs.append(f'<linearGradient id="{key}" x2="{x2}" y2="{y2}" {more}>' + ''.join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops) + '</linearGradient>')
    def save(s, path):
        css = f'<style>{"".join(s.css)}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}.go{{display:none}}}}</style>' if s.css else ''
        Path(path).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {n(s.h)}" width="{s.w}" height="{n(s.h)}" role="img"><title>{s.label}</title>{css}<defs>{"".join(s.defs)}</defs><rect width="{s.w}" height="{n(s.h)}" fill="{BG}"/>{"".join(s.out)}</svg>'); print(Path(path).name, Path(path).stat().st_size // 1024, 'KB')
    def ground(s, y):   # the one line every drawing stands on, running off both edges of the sheet
        s.ramp('ground', [(0, EDGE, .0), (.1, EDGE, 1), (.9, EDGE, 1), (1, EDGE, 0)], 1, 0); s.add(f'<rect y="{n(y - .7)}" width="{s.w}" height="1.4" fill="url(#ground)"/>')
    def person(s, x, y, h, c=EDGE):   # someone standing in a long garment, seen from behind, for scale
        k = h / 100; q = [(3.8, 0), (4, 1.4), (8.8, 2), (9.2, 18), (9.6, 34), (9.8, 46), (10.4, 43.8), (12.3, 43.8), (12.7, 47), (13.3, 56), (13.2, 66), (12.6, 74), (12.2, 78.8), (10, 81), (6.4, 82.4), (3.9, 83.3), (2.7, 84.4), (2.6, 87), (4.1, 88.5), (4.8, 90.8), (4.8, 93.6), (4.8, 97.6), (2.9, 100), (0, 100)]
        P = lambda a, b: f'{n(x + a * k)} {n(y - b * k)}'; seg = lambda q, g: f'L{P(g * q[1][0], q[1][1])}L{P(g * q[2][0], q[2][1])}' + ''.join('C' + ' '.join(P(g * a, b) for a, b in q[i:i + 3]) for i in range(3, 24, 3))
        r = [q[0]] + q[1:]; right = f'M{P(0, 0)}L{P(*q[0])}' + seg(q, 1); back = q[::-1]; left = ''.join('C' + ' '.join(P(-a, b) for a, b in (back[i + 1], back[i + 2], back[i + 3])) for i in range(0, 21, 3)) + f'L{P(-q[1][0], q[1][1])}L{P(-q[0][0], q[0][1])}Z'
        s.add(f'<path fill="{c}" d="{right}{left}"/>')
    def car(s, x, y, k=1.0):   # a low coupe waiting in the dark: only the light along its roof gives it away
        P = lambda a, b: f'{n(x + a * k)} {n(y - b * k)}'; C = lambda *q: 'C' + ' '.join(P(*p) for p in q)
        top = 'M' + P(4.5, 33.5) + C((14, 35.6), (27, 40), (44, 44.6)) + C((57, 48), (72, 49.4), (84, 48.2)) + C((96, 46.8), (106, 41), (117, 35.4)) + C((132, 33.4), (151, 31.6), (163, 27.2)) + C((170, 24.6), (175.4, 20.4), (176.4, 15.4))
        s.add(f'<path d="{top}{C((177, 11), (176, 8), (172, 7.4))}L{P(3, 8.4)}{C((.4, 16), (.6, 26), (4.5, 33.5))}Z" fill="#07090c"/>')
        for cx in (39, 143): s.add(f'<circle cx="{n(x + cx * k)}" cy="{n(y - 12.8 * k)}" r="{n(12.8 * k)}" fill="#050709" stroke="#29313a" stroke-width="1"/><circle cx="{n(x + cx * k)}" cy="{n(y - 12.8 * k)}" r="{n(8.6 * k)}" fill="none" stroke="#1c232b" stroke-width="1"/>')
        s.ramp('rim', [(0, '#c9dbe2', .05), (.25, '#c9dbe2', .55), (.55, '#dcebf0', .95), (.8, '#c9dbe2', .55), (1, '#c9dbe2', .8)], 1, 0); s.line(top, 'url(#rim)', 1.3, 'stroke-linecap="round"')
        s.line('M' + P(37, 39.4) + C((52, 43.4), (68, 45.2), (82, 44.2)) + C((92, 43.2), (100, 39.4), (107, 35.6)) + 'L' + P(58, 34) + C((50, 34.4), (43, 36.6), (37, 39.4)) + 'Z', '#26303a', 1, 'fill-opacity="0"'); s.line('M' + P(120, 27.6) + C((94, 29), (66, 28.4), (40, 30.6)) + C((28, 31.4), (16, 31.6), (8, 30.8)), '#2b353f', 1); s.line('M' + P(161.5, 23.6) + 'L' + P(170.5, 20.4), '#e6f1f4', 1.3, 'stroke-linecap="round" opacity=".8"')

