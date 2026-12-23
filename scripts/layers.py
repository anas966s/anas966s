"""everything the film of the header needs, drawn once: letters, words, digits, the car"""
import math
from pathlib import Path
import numpy as np, cairocffi as cairo
from fontTools.pens.recordingPen import DecomposingRecordingPen
from lettering import Face
WORDS = '24020004 3c041001 0000000c 2402000a 0000000c 416e6173 2053686f 67646172 00000000'.split(); HEX = ''.join(WORDS)
mono, thin = Face('ibm-plex-mono-latin-400-normal.woff2'), Face('big-shoulders-display-latin-300-normal.woff2')
ar, ar_light = Face('ibm-plex-sans-arabic-arabic-400-normal.woff2'), Face('ibm-plex-sans-arabic-arabic-300-normal.woff2')
PROMPT, TYPED = 'anas@uqu-dev:~$', 'whoami'

def ink(ctx, face, text, x, y, size, track=0, align='l'):
    w, gl = face.shape(text, size, track); x -= w if align == 'r' else w / 2 if align == 'c' else 0; k = size / face.upm
    for g, gx, gy in gl:
        p = DecomposingRecordingPen(face.gs); face.gs[face.order[g]].draw(p); q = lambda a: (x + gx + a[0] * k, y + gy - a[1] * k); cur = (0, 0)
        for op, a in p.value:
            if op == 'moveTo': ctx.move_to(*q(a[0])); cur = a[0]
            elif op == 'lineTo': ctx.line_to(*q(a[0])); cur = a[0]
            elif op == 'curveTo': ctx.curve_to(*q(a[0]), *q(a[1]), *q(a[2])); cur = a[2]
            elif op == 'qCurveTo':
                a = list(a)
                for i, m in enumerate(a[:-1]):
                    e = a[-1] if i == len(a) - 2 else ((m[0] + a[i + 1][0]) / 2, (m[1] + a[i + 1][1]) / 2)
                    ctx.curve_to(*q((cur[0] + 2 / 3 * (m[0] - cur[0]), cur[1] + 2 / 3 * (m[1] - cur[1]))), *q((e[0] + 2 / 3 * (m[0] - e[0]), e[1] + 2 / 3 * (m[1] - e[1]))), *q(e)); cur = e
            elif op == 'closePath': ctx.close_path()
    ctx.fill(); return w

class Plate:
    def __init__(s, W, H, S=1.): s.W, s.H = W, H; s.im = cairo.ImageSurface(cairo.FORMAT_A8, W, H); s.c = cairo.Context(s.im); s.c.scale(S, S); s.c.set_antialias(cairo.ANTIALIAS_BEST)
    def array(s): s.im.flush(); return np.frombuffer(s.im.get_data(), np.uint8).reshape(s.H, s.im.get_stride())[:, :s.W].copy()

def car(k):
    """body, rim of light, faint inner lines; nose to the right, 178 units long and 52 high, k pixels to a unit"""
    W, H = int(182 * k), int(54 * k); P = lambda a, b: ((a + 2) * k, H - 1 - b * k); C = lambda c, *q: c.curve_to(*[v for p in q for v in P(*p)])
    def top(c):
        c.move_to(*P(4.5, 33.5)); C(c, (14, 35.6), (27, 40), (44, 44.6)); C(c, (57, 48), (72, 49.4), (84, 48.2)); C(c, (96, 46.8), (106, 41), (117, 35.4)); C(c, (132, 33.4), (151, 31.6), (163, 27.2)); C(c, (170, 24.6), (175.4, 20.4), (176.4, 15.4))
    a = Plate(W, H); c = a.c; top(c); C(c, (177, 11), (176, 8), (172, 7.4)); c.line_to(*P(3, 8.4)); C(c, (.4, 16), (.6, 26), (4.5, 33.5)); c.close_path(); c.fill()
    for x in (39, 143): c.arc(*P(x, 12.8), 12.8 * k, 0, 7); c.fill()
    r = Plate(W, H); c = r.c; c.set_line_width(1.35 * k); c.set_line_cap(cairo.LINE_CAP_ROUND); top(c); c.stroke()
    f = Plate(W, H); c = f.c; c.set_line_width(1. * k)
    c.move_to(*P(37, 39.4)); C(c, (52, 43.4), (68, 45.2), (82, 44.2)); C(c, (92, 43.2), (100, 39.4), (107, 35.6)); c.line_to(*P(58, 34)); C(c, (50, 34.4), (43, 36.6), (37, 39.4)); c.stroke()
    c.move_to(*P(120, 27.6)); C(c, (94, 29), (66, 28.4), (40, 30.6)); C(c, (28, 31.4), (16, 31.6), (8, 30.8)); c.stroke()
    for x in (39, 143):
        for q in (12.2, 8.6): c.arc(*P(x, 12.8), q * k, 0, 7); c.stroke()
        for j in range(5): t = j * math.tau / 5 + .3; c.move_to(*P(x + 2 * math.cos(t), 12.8 + 2 * math.sin(t))); c.line_to(*P(x + 8.4 * math.cos(t), 12.8 + 8.4 * math.sin(t))); c.stroke()
    return a.array(), r.array(), f.array()

def build(tall, out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    if tall: W, pad, S, px, py, words, tracks, top0, q_y, q_s, f, an = 600, 28, 1000 / 600, 14, 24, ('ANAS', 'SHOGDAR'), (.10, .10), 84, 44, 23, 23, 31
    else: W, pad, S, px, py, words, tracks, top0, q_y, q_s, f, an = 1200, 24, 1.4, 12, 20, ('ANAS SHOGDAR',), (.12,), 84, 42, 21, 19, 27
    y, place = top0, []
    for i, (word, track) in enumerate(zip(words, tracks)):
        room = W - 2 * pad; z = 100 * room / (thin.shape(word, 100)[0] + track * 100 * (len(word) - 1)); cap = thin.cap / thin.upm * z; place.append((word, pad, y + cap, z, track * z)); y += cap + (28 if i < len(words) - 1 else 0)
    rows = 11 if tall else 10; street = round(y * S) / S; low = street + rows * py / S + (26 if tall else 6); H = low + 26; PW, PH = round(W * S), round(H * S) // 2 * 2
    L = Plate(PW, PH, S); [ink(L.c, thin, w, x, yy, z, t) for w, x, yy, z, t in place]; L.array().tofile(out / 'letters.u8')
    said, who, eng = 'وجدتُ جميع ذلك عددًا', 'الخوارزمي', 'I found that all of it is number'; Q, K, D = (Plate(PW, PH, S) for _ in range(3)); ink(Q.c, ar_light, said, W - pad, q_y, q_s, align='r'); qw = ar_light.shape(said, q_s)[0]
    ink(D.c, ar_light, who, W - pad - qw - q_s * .6, q_y, q_s, align='r')
    if not tall: e = ink(K.c, mono, eng, pad, q_y - 1, 14.5); ink(D.c, mono, 'al-Khwarizmi', pad + e + 17, q_y - 1, 14.5)
    Q.array().tofile(out / 'quote.u8'); K.array().tofile(out / 'by.u8'); D.array().tofile(out / 'who.u8')
    x = pad; cols = []
    for part, colour in (('anas@uqu-dev', 0), (':', 1), ('~', 2), ('$', 1)): cols.append((part, colour, x)); x += mono.shape(part, f)[0]
    for j in range(3):
        p = Plate(PW, PH, S); [ink(p.c, mono, part, xx, low, f) for part, colour, xx in cols if colour == j]; p.array().tofile(out / f'prompt{j}.u8')
    adv = mono.shape('0', f)[0]; tx = x + adv; T = Plate(PW, PH, S); ink(T.c, mono, TYPED, tx, low, f); T.array().tofile(out / 'typed.u8'); N = Plate(PW, PH, S); ink(N.c, ar, 'أنس شقدار', W - pad, low + 1, an, align='r'); N.array().tofile(out / 'name.u8')
    atlas = []
    for ch in '0123456789abcdef': g = Plate(px, py); fs = px / (mono.shape('0', 100)[0] / 100) * .985; ink(g.c, mono, ch, px / 2, py * .76, fs, align='c'); atlas.append(g.array())
    np.stack(atlas).tofile(out / 'atlas.u8'); k = 1.16 * S * (1.0 if not tall else .86); body, rim, fine = car(k); np.stack([body, rim, fine]).tofile(out / 'car.u8')
    np.array([int(c, 16) for c in HEX], np.uint8).tofile(out / 'hex.u8')
    meta = dict(W=PW, H=PH, S=S, street=round(street * S), px=px, py=py, rows=rows, carW=body.shape[1], carH=body.shape[0], carK=k, tx=tx * S, adv=adv * S, low=low * S, fs=f * S, pad=pad * S, tall=int(tall)); (out / 'meta.txt').write_text(' '.join(str(v) for v in meta.values())); print(meta)
if __name__ == '__main__': build(False, 'out/wide'); build(True, 'out/tall')
