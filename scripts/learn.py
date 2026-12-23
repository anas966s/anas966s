"""trains the network on the name and keeps its weights along the way: 80 waves of x and y, 48, 48, 1 = 6,289 numbers"""
import numpy as np, cairocffi as cairo
from layers import Plate, ink
from lettering import Face
def target(w, h, face='ibm-plex-sans-arabic-arabic-500-normal.woff2', fill=.80):
    f = Face(face); S = 4; W, H = w * S, h * S; size = 100.
    def box(size, y): p = Plate(W, H); ink(p.c, f, 'أنس', W / 2, y, size, align='c'); a = p.array(); r = np.where(a.any(1))[0]; c = np.where(a.any(0))[0]; return a, r, c
    a, r, c = box(100, H * .6); k = min(W * fill / (c[-1] - c[0]), H * .72 / (r[-1] - r[0])); size *= k; a, r, c = box(size, H * .6); a, r, c = box(size, H * .6 + (H - (r[0] + r[-1])) / 2)
    return a.reshape(h, S, w, S).mean((1, 3)) / 255
def features(w, h, B): y, x = np.mgrid[0:h, 0:w]; P = np.stack([(x.ravel() + .5) / w * 2 - 1, ((y.ravel() + .5) / h * 2 - 1) * h / w], 1).astype('f4'); return np.concatenate([np.sin(P @ B), np.cos(P @ B)], 1)
def run(X, W, b): h1 = np.tanh(X @ W[0] + b[0]); h2 = np.tanh(h1 @ W[1] + b[1]); return h1, h2, 1 / (1 + np.exp(-(h2 @ W[2] + b[2])))
if __name__ == '__main__':
    w, h, seed, scale = 128, 64, 7, 8.0; t = target(w, h); rng = np.random.default_rng(seed); B = rng.normal(0, scale, (2, 40)).astype('f4'); X = features(w, h, B); T = t.ravel()[:, None].astype('f4'); sz = [80, 48, 48, 1]
    W = [rng.normal(0, np.sqrt(1 / a), (a, b)).astype('f4') for a, b in zip(sz, sz[1:])]; W[2] *= 1.6; b = [np.zeros((1, n), 'f4') for n in sz[1:]]; prm = W + b; m = [np.zeros_like(p) for p in prm]; v = [np.zeros_like(p) for p in prm]; keep = [0] + sorted({int(round(3000 ** (i / 150))) for i in range(151)}); snaps, loss = [], []
    for s in range(3001):
        h1, h2, o = run(X, W, b)
        if s in keep: snaps.append(np.concatenate([p.ravel() for p in prm]).copy()); loss.append(float(((o - T) ** 2).mean()))
        lr = .0009 * min(1, .25 + s / 60) * (1 if s < 300 else 3 if s < 1800 else 1.2)
        g = (o - T) / len(T) * 8; gW2 = h2.T @ g; gb2 = g.sum(0, keepdims=True); d2 = (g @ W[2].T) * (1 - h2 ** 2); gW1 = h1.T @ d2; gb1 = d2.sum(0, keepdims=True); d1 = (d2 @ W[1].T) * (1 - h1 ** 2); gW0 = X.T @ d1; gb0 = d1.sum(0, keepdims=True)
        for i, gr in enumerate((gW0, gW1, gW2, gb0, gb1, gb2)): m[i] = .9 * m[i] + .1 * gr; v[i] = .999 * v[i] + .001 * gr ** 2; prm[i] -= (lr * (m[i] / (1 - .9 ** (s + 1))) / (np.sqrt(v[i] / (1 - .999 ** (s + 1))) + 1e-8)).astype('f4')
    np.savez_compressed('out/brain.npz', B=B, snaps=np.array(snaps), steps=np.array(keep), loss=np.array(loss), t=t); print(len(keep), 'snapshots', sum(p.size for p in prm), 'numbers'); print([(k, round(l, 4)) for k, l in list(zip(keep, loss))[::9]])
