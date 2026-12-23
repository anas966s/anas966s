#!/usr/bin/env python3
"""The wall in the AI section: every one of the network's 6,289 numbers, lit by what flows through it, while it learns to write a name.
    python3 net.py wide film.avif 42      |     python3 net.py tall t=3.2,9 stills.png"""
import ctypes, subprocess, sys, math
import numpy as np, cv2
from layers import Plate, ink, mono
from learn import features
FPS, T = 30, 14.0; lib = ctypes.CDLL('./lines.so'); fp = np.ctypeslib.ndpointer('f4', flags='C'); lib.hairlines.argtypes = [fp, ctypes.c_int, ctypes.c_int, fp, fp, fp, ctypes.c_int]
hexc = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)], 'f4'); BG, EDGE, DIM, SOFT, CYAN, LEAF, HOT = map(hexc, ('#0d1117', '#484f58', '#6e7681', '#8b949e', '#6fc0d4', '#4bb980', '#f1fbfc'))
d = np.load('out/brain.npz'); B, snaps, steps = d['B'], d['snaps'], d['steps']; SZ = [80, 48, 48, 1]
def unpack(p):
    W, b, i = [], [], 0
    for a, c in zip(SZ, SZ[1:]): W.append(p[i:i + a * c].reshape(a, c)); i += a * c
    for c in SZ[1:]: b.append(p[i:i + c].reshape(1, c)); i += c
    return W, b
def flow(X, W, b): h1 = np.tanh(X @ W[0] + b[0]); h2 = np.tanh(h1 @ W[1] + b[1]); return h1, h2, 1 / (1 + np.exp(-(h2 @ W[2] + b[2])))
sm = lambda x: x * x * (3 - 2 * x); clip = lambda x, a=0., b=1.: max(a, min(b, x)); ss = lambda a, b, x: sm(clip((x - a) / (b - a)))
# the pen: the name in the order a hand writes it, x and y from 0 to 1, and whether it touches the wall
PEN = [(.733, .33, 1), (.733, .52, 1), (.733, .69, 1), (.700, .56, 0), (.665, .47, 1), (.667, .60, 1), (.645, .67, 1), (.600, .685, 1), (.567, .665, 1), (.563, .55, 1), (.562, .64, 1), (.540, .68, 1), (.515, .69, 1), (.495, .65, 1), (.490, .565, 1), (.487, .65, 1), (.460, .68, 1), (.425, .67, 1), (.405, .57, 1), (.412, .70, 1), (.392, .79, 1), (.335, .825, 1), (.282, .79, 1), (.257, .70, 1), (.265, .60, 1), (.40, .42, 0), (.655, .365, 1), (.69, .29, 0), (.752, .165, 1), (.716, .18, 1), (.716, .24, 1), (.755, .255, 1), (.80, .30, 0)]
P = np.array(PEN); Q = P[:, :2] * (2, 1); seg = np.hypot(*(np.roll(Q, -1, 0) - Q).T); touch = P[:, 2] * np.roll(P[:, 2], -1); cost = seg / np.where(touch > 0, 1, 3.2) + .012; cum = np.concatenate([[0], np.cumsum(cost)]) / cost.sum()
def pen(u):
    u %= 1; i = int(np.searchsorted(cum, u, 'right') - 1); i = min(i, len(P) - 1); f = (u - cum[i]) / (cum[i + 1] - cum[i]); p = [P[(i + k) % len(P), :2] for k in (-1, 0, 1, 2)]
    a = .5 * ((2 * p[1]) + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f * f + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3); return a, float(touch[i])

class Scene:
    def __init__(s, tall):
        s.tall = tall
        if tall: s.S = 1000 / 600; s.W, s.H = 1000, 1210; s.cols = [(34, 36, 322), (212, 52, 306), (390, 88, 270), (556, 179, 179)]; s.pic = (60, 366, 480, 240); s.floor = 688; s.man = (134, 128)
        else: s.S = 1.4; s.W, s.H = 1680, 556; s.cols = [(26, 36, 308), (262, 50, 294), (498, 82, 262), (694, 172, 172)]; s.pic = (770, 62, 406, 203); s.floor = 366; s.man = (822, 126)
        S = s.S; r = np.random.default_rng(2); s.node = [np.stack([np.full(n, x), np.linspace(a, b, n) + (r.uniform(-.42, .42, n) if n > 1 else 0)], 1) * S for (x, a, b), n in zip(s.cols, SZ)]; g = []
        for A, C in zip(s.node, s.node[1:]): i, j = np.meshgrid(range(len(A)), range(len(C)), indexing='ij'); g.append(np.concatenate([A[i.ravel()], C[j.ravel()]], 1))
        s.lines = np.ascontiguousarray(np.concatenate(g).astype('f4')); x, y, w, h = s.pic; s.px = [int(round(v * S)) for v in (x, y, w, h)]; s.X = features(s.px[2], s.px[3], B)
        man = Plate(s.W, s.H, S); s.figure(man.c, *s.man[:1], s.floor, s.man[1]); s.body = (man.array() / 255).astype('f4')[..., None]; k = int(round(1.5 * S)); s.rim = np.clip(s.body - np.pad(s.body, ((0, 0), (0, k), (0, 0)))[:, k:], 0, 1); s.back = np.zeros((s.H, s.W, 3), 'f4') + BG
        yy = np.arange(s.H) + .5; xx = (np.arange(s.W) + .5) / s.W; fl = np.clip(1.25 - np.abs(yy / S - s.floor), 0, 1)[:, None] * np.clip(np.minimum(xx, 1 - xx) / .1, 0, 1)[None]; s.fl = fl[..., None].astype('f4'); e = lambda d, m: np.clip(d / m, 0, 1) ** 2 * (3 - 2 * np.clip(d / m, 0, 1)); xu, yu = (np.arange(s.W) + .5) / S, yy / S; s.soft = (e(xu, 40) * e(s.W / S - xu, 23 if not tall else 58))[None, :, None] * (e(yu, 58) * e(s.H / S - yu, 18))[:, None, None]; s.soft = s.soft.astype('f4')
        s.keep = False
    def figure(s, c, x, y, h):
        k = h / 100; q = [(3.8, 0), (4, 1.4), (8.8, 2), (9.2, 18), (9.6, 34), (9.8, 46), (10.4, 43.8), (12.3, 43.8), (12.7, 47), (13.3, 56), (13.2, 66), (12.6, 74), (12.2, 78.8), (10, 81), (6.4, 82.4), (3.9, 83.3), (2.7, 84.4), (2.6, 87), (4.1, 88.5), (4.8, 90.8), (4.8, 93.6), (4.8, 97.6), (2.9, 100), (0, 100)]
        for g in (1, -1):
            p = lambda a: (x + g * a[0] * k, y - a[1] * k); c.move_to(x, y); [c.line_to(*p(a)) for a in q[:3]]; [c.curve_to(*p(q[i]), *p(q[i + 1]), *p(q[i + 2])) for i in range(3, 24, 3)]; c.line_to(x, y); c.close_path(); c.fill()
        c.rectangle(x - .4, y - h * .99, .8, h * .97); c.fill()
    def weights(s, t):
        """where the training is at this second"""
        if t < 8.4: u = t / 8.4; k = (len(snaps) - 1) * (u ** 1.12); i = min(int(k), len(snaps) - 2); f = k - i; return snaps[i] * (1 - f) + snaps[i + 1] * f, int(round(steps[i] * (1 - f) + steps[i + 1] * f))
        if t < 12.0: return snaps[-1], int(steps[-1])
        f = sm(clip((t - 12.0) / 1.9)); return snaps[-1] * (1 - f) + snaps[0] * f, int(round(steps[-1] * (1 - f) ** 6))
    def frame(s, t):
        S = s.S; prm, step = s.weights(t % T); W, b = unpack(prm); x, y, w, h = s.px; o = flow(s.X, W, b)[2].reshape(h, w); at, down = pen((t % T) / 7.0); p = np.array([[at[0] * 2 - 1, (at[1] * 2 - 1) * .5]], 'f4'); f = np.concatenate([np.sin(p @ B), np.cos(p @ B)], 1); h1, h2, out = flow(f, W, b); act = [f[0], h1[0], h2[0], out[0]]
        img = s.back.copy()
        # what flows through every connection right now
        flows = [np.abs(a[:, None] * m).ravel() for a, m in zip(act, W)]; sign = np.concatenate([(a[:, None] * m).ravel() > 0 for a, m in zip(act, W)]); top = [np.percentile(q, 99.3) + 1e-6 for q in flows[:2]] + [flows[2].max() + 1e-6]
        a = np.concatenate([np.minimum(flows[0] / top[0], 1.5) ** 2.1 * .30 + .0060, np.minimum(flows[1] / top[1], 1.5) ** 2.1 * .30 + .0085, (flows[2] / top[2]) ** 1.2 * .46 + .04]).astype('f4'); tick = int(round(t * FPS)) // 3
        if getattr(s, 'tick', None) != tick or not s.keep: s.tick, light = tick, np.zeros_like(img); lib.hairlines(light, s.W, s.H, s.lines, np.ascontiguousarray(a), np.ascontiguousarray(np.where(sign[:, None], CYAN, LEAF).astype('f4')), len(a)); s.light = 1 - np.exp(-light * 1.25); s.act = act
        light = s.light; act = s.act
        # the picture and the light it throws on the wall
        o = o * clip(.27 / float(o.mean() + 1e-6), .42, 1); glow = np.zeros((s.H // 4, s.W // 4), 'f4'); q = cv2.resize(o.astype('f4'), (w // 4, h // 4), interpolation=cv2.INTER_AREA); glow[y // 4:y // 4 + q.shape[0], x // 4:x // 4 + q.shape[1]] = q; halo = cv2.GaussianBlur(glow, (0, 0), 9 * S / 1.4) * .16 + cv2.GaussianBlur(glow, (0, 0), 30 * S / 1.4) * .34; halo = cv2.resize(halo, (s.W, s.H), interpolation=cv2.INTER_LINEAR)[..., None]
        img = img + light * .95 + halo * s.soft * np.array([.40, .74, .60], 'f4'); v = o[..., None].astype('f4'); near = cv2.GaussianBlur(o.astype('f4'), (0, 0), 5 * S)[..., None]; lit = np.array([.035, .043, .055], 'f4') + v * np.array([.46, .80, .62], 'f4') + np.clip(v - .45, 0, 1) * np.array([.46, .15, .36], 'f4') + near * np.array([.05, .13, .09], 'f4'); img[y:y + h, x:x + w] = lit
        for r in ((y - 2, y, x - 2, x + w + 2), (y + h, y + h + 2, x - 2, x + w + 2), (y, y + h, x - 2, x), (y, y + h, x + w, x + w + 2)): img[r[0]:r[1], r[2]:r[3]] = EDGE * 1.05
        # nodes, the way out to the picture, the pen
        for n, (N, A) in enumerate(zip(s.node, act)):
            for (nx, ny), v_ in zip(N, A): r = (1.5 if n < 3 else 3.2) * S; i, j = int(nx - r - 2), int(ny - r - 2); k = int(2 * r + 5); yy, xx = np.mgrid[j:j + k, i:i + k]; m = np.clip(r + .5 - np.hypot(xx + .5 - nx, yy + .5 - ny), 0, 1)[..., None]; g = .16 + .84 * min(1, abs(float(v_))); img[j:j + k, i:i + k] = img[j:j + k, i:i + k] * (1 - m) + m * (DIM * (1 - g) + np.array([.84, .95, .97], 'f4') * g)
        ox, oy = s.node[3][0]; val = float(out[0, 0])
        def wire(x0, y0, x1, y1, c): n_ = int(max(abs(x1 - x0), abs(y1 - y0))) + 1; X_, Y_ = np.linspace(x0, x1, n_).astype(int), np.linspace(y0, y1, n_).astype(int); img[Y_, X_] += c; img[np.minimum(Y_ + (abs(x1 - x0) > abs(y1 - y0)), s.H - 1), X_ + (abs(x1 - x0) <= abs(y1 - y0))] += c * .5
        c = CYAN * (.14 + .55 * val)
        if s.tall: ex = ox; wire(ox, oy + 3.5 * S, ex, y + h / 2, c); wire(ex, y + h / 2, x + w + 2, y + h / 2, c)
        else: wire(ox + 3.5 * S, oy, x - 2, oy, c)
        cx, cy = x + at[0] * w, y + at[1] * h; k = int(17 * S); i, j = int(cx) - k, int(cy) - k; yy, xx = np.mgrid[j:j + 2 * k, i:i + 2 * k]; r = np.hypot(xx + .5 - cx, yy + .5 - cy) / S; ring = np.clip(1.1 - np.abs(r - 6.2) * 1.5, 0, 1) * .62 + np.clip(2.2 - r, 0, 1) * .95; y0, y1, x0, x1 = max(j, y), min(j + 2 * k, y + h), max(i, x), min(i + 2 * k, x + w); m = ring[y0 - j:y1 - j, x0 - i:x1 - i, None] * (.35 + .65 * down); under = np.clip((v[y0 - y:y1 - y, x0 - x:x1 - x] - .32) * 3.2, 0, 1); img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m) + m * (HOT * (1 - under) + np.array([.03, .17, .11], 'f4') * under)
        # floor, visitor, the count of steps
        pool = cv2.GaussianBlur(glow.max(0)[None], (0, 0), 22)[0] * .9 + glow.mean() * 2; pool = np.interp(np.arange(s.W), np.arange(s.W // 4) * 4 + 2, pool)[None, :, None]; img = img * (1 - s.fl) + s.fl * (EDGE + pool * np.array([.20, .30, .26], 'f4')); img = img * (1 - s.body) + s.body * np.array([.118, .142, .168], 'f4') + s.rim * np.array([.42, .70, .58], 'f4') * min(1, glow.sum() / (.16 * q.size))
        L = Plate(s.W, 40 if not s.tall else 60, S); ink(L.c, mono, f'{step}', (x + w) / S, 20, 15 if not s.tall else 19, align='r'); m = (L.array() / 255)[..., None]; y0 = y + h + int(6 * S); img[y0:y0 + m.shape[0]] = img[y0:y0 + m.shape[0]] * (1 - m) + m * DIM; return np.clip(img, 0, 1)
if __name__ == '__main__':
    s = Scene(sys.argv[1] == 'tall'); rng = np.random.default_rng(1); noise = [rng.triangular(-1, 0, 1, (s.H, s.W, 1)).astype('f4') * .55 / 255 for _ in range(4)]
    if sys.argv[2].startswith('t='):
        ims = [(s.frame(float(t)) * 255 + .5).astype('u1') for t in sys.argv[2][2:].split(',')]; cv2.imwrite(sys.argv[3], np.concatenate(ims, 1 if s.tall else 0)[..., ::-1])
    else:
        s.keep = True; p = subprocess.Popen(['./enc.sh', str(s.W), str(s.H), str(FPS), sys.argv[2], sys.argv[3]], stdin=subprocess.PIPE)
        for i in range(int(FPS * T)): p.stdin.write((np.clip(s.frame(i / FPS) + noise[i % 4], 0, 1) * 65535).astype('<u2').tobytes())
        p.stdin.close(); p.wait()
