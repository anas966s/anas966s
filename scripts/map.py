"""the whole city from above: every row of 72 roofs is the program once, and the roofs that are lit spell a name"""
from pathlib import Path
import numpy as np, cairocffi as cairo
from PIL import Image
from layers import ink, mono, HEX
F = dict(A='01110 10001 10001 11111 10001 10001 10001', N='10001 11001 10101 10101 10011 10001 10001', S='01111 10000 10000 01110 00001 00001 11110', H='10001 10001 10001 11111 10001 10001 10001', O='01110 10001 10001 10001 10001 10001 01110', G='01110 10001 10000 10111 10001 10001 01111', D='11110 10001 10001 10001 10001 10001 11110', R='11110 10001 10001 11110 10100 10010 10001')
F[' '] = '00000 ' * 7; C, R = 72, 24; lit = np.zeros((R, C), bool)
for k, ch in enumerate('ANAS SHOGDAR'):
    for r, row in enumerate(F[ch].split()):
        for c, b in enumerate(row): lit[8 + r, k * 6 + c] = b == '1'
cw, ch_, sx, sy, m = 37, 42, 15, 22, 60; W = 2 * m + C * cw + (C // 4 - 1) * sx; H = 2 * m + R * ch_ + (R // 2 - 1) * sy + 24; im = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H); c = cairo.Context(im); rgb = lambda h, a=1: c.set_source_rgba(*[int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], a); rgb('#0d1117'); c.paint(); rng = np.random.default_rng(6)
X = lambda i: m + i * cw + (i // 4) * sx; Y = lambda j: m + j * ch_ + (j // 2) * sy + (24 if j >= 16 else 0)
for j in range(0, R, 2):
    for i in range(0, C, 4): c.rectangle(X(i) - 5, Y(j) - 5, 4 * cw + 10, 2 * ch_ + 10); rgb('#0f141a'); c.fill_preserve(); rgb('#1b222b'); c.set_line_width(1.2); c.stroke()
boxes = {}
for j in range(R):
    for i in range(C): l, r, t, b = rng.integers(0, 3), rng.integers(0, 3), rng.choice([0, 0, 2, 5]) if j % 2 == 0 else 0, rng.choice([0, 0, 2, 5]) if j % 2 else 0; boxes[j, i] = (X(i) + 1 + l, Y(j) + 1 + t, cw - 2 - l - r, ch_ - 2 - t - b, int(rng.integers(5, 14)) + (3 if lit[j, i] else 0))
for (j, i), (x, y, w, h, z) in boxes.items(): c.move_to(x, y + h); [c.line_to(*p) for p in ((x + z, y + h + z), (x + w + z, y + h + z), (x + w + z, y + z), (x + w, y))]; c.close_path(); rgb('#06080b'); c.fill()
for (j, i), (x, y, w, h, z) in boxes.items():
    on = lit[j, i]; c.rectangle(x, y, w, h); rgb('#29505c' if on else ('#121820', '#151c24', '#19212a')[min(2, z // 5)]); c.fill_preserve(); rgb('#8fcfdd' if on else '#2c343d'); c.set_line_width(1.6 if on else 1.2); c.stroke()
    if rng.random() < .5: q = rng.choice([x + 3, x + w - 8]); c.rectangle(q, y + 3 if j % 2 == 0 else y + h - 8, 5, 5); rgb('#7fb3bf' if on else '#28313b', .6); c.set_line_width(1); c.stroke()
    rgb('#eefafc' if on else '#3f7d5b'); ink(c, mono, HEX[(j * C + i) % 72], X(i) + cw / 2, Y(j) + ch_ / 2 + 9, 25, align='c')
# one light on the avenue below the name
y = Y(16) - 5 - (24 + sy - 10) / 2; g = cairo.RadialGradient(W * .33 + 60, y, 2, W * .33 + 60, y, 190); [g.add_color_stop_rgba(o, .78, .92, .96, a) for o, a in ((0, .55), (.25, .20), (1, 0))]; c.set_source(g); c.paint(); c.rectangle(W * .33 - 22, y - 7, 48, 14); rgb('#07090c'); c.fill_preserve(); rgb('#6f8f98'); c.set_line_width(1.2); c.stroke()
im.flush(); a = np.frombuffer(im.get_data(), np.uint8).reshape(H, im.get_stride() // 4, 4)[:, :W, 2::-1]; Image.fromarray(a.copy()).save(Path(__file__).resolve().parent.parent / 'assets' / 'city-map.jpg', quality=90, subsampling=0)
