"""What the screens in the rooms show. Nothing here is drawn by hand: the network is trained, the maze is solved, the program is run."""
import io
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from dots import dots, FONTS
from mips_check import WORDS, run

def _tiny():
    f = TTFont(next(FONTS.rglob('tiny5-latin-400-normal.woff2'))); f.flavor = None; b = io.BytesIO(); f.save(b); b.seek(0); return ImageFont.truetype(b, 8)
TINY = _tiny()
def tiny(text):
    im = Image.new('1', (len(text) * 7 + 8, 12)); d = ImageDraw.Draw(im); d.fontmode = '1'; d.text((1, 1), text, font=TINY, fill=1); a = np.asarray(im); c = np.where(a.any(0))[0]
    return a[2:10, c[0]:c[-1] + 1] if len(c) else a[2:10, :1]
def paste(img, a, x, y, v=1.0):
    h, w = a.shape; H, W = img.shape; y0, x0 = max(y, 0), max(x, 0); y1, x1 = min(y + h, H), min(x + w, W)
    if y1 > y0 and x1 > x0: s = img[y0:y1, x0:x1]; np.maximum(s, a[y0 - y:y1 - y, x0 - x:x1 - x] * v, out=s)

def learning(w=96, h=48, steps=(0, 7, 14, 22, 34, 55, 100, 2600), seed=4):
    """a small network that is only told how bright each lamp should be, photographed while it learns to write the name"""
    a, _ = dots('أنس'); a = a.repeat(2, 0).repeat(2, 1); t = np.zeros((h, w)); paste(t, a, (w - a.shape[1]) // 2, (h - a.shape[0]) // 2)
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:h, 0:w]; P = np.stack([x.ravel() / w * 2 - 1, (y.ravel() / h * 2 - 1) * h / w], 1); B = rng.normal(0, 7.5, (2, 40)); X = np.concatenate([np.sin(P @ B), np.cos(P @ B)], 1); T = t.ravel()[:, None]
    sz = [80, 48, 48, 1]; W = [rng.normal(0, np.sqrt(1 / a_), (a_, b_)) for a_, b_ in zip(sz, sz[1:])]; b = [np.zeros((1, n)) for n in sz[1:]]; prm = W + b; m = [np.zeros_like(p) for p in prm]; v = [np.zeros_like(p) for p in prm]; out, loss = [], []
    for s in range(steps[-1] + 1):
        z1 = X @ W[0] + b[0]; h1 = np.tanh(z1); z2 = h1 @ W[1] + b[1]; h2 = np.tanh(z2); o = 1 / (1 + np.exp(-(h2 @ W[2] + b[2])))
        if s in steps: out.append(o.reshape(h, w).copy()); loss.append(float(((o - T) ** 2).mean()))
        g = (o - T) / len(T) * 8; gW2 = h2.T @ g; gb2 = g.sum(0, keepdims=True); d2 = (g @ W[2].T) * (1 - h2 ** 2); gW1 = h1.T @ d2; gb1 = d2.sum(0, keepdims=True); d1 = (d2 @ W[1].T) * (1 - h1 ** 2); gW0 = X.T @ d1; gb0 = d1.sum(0, keepdims=True)
        for i, gr in enumerate((gW0, gW1, gW2, gb0, gb1, gb2)):
            m[i] = .9 * m[i] + .1 * gr; v[i] = .999 * v[i] + .001 * gr ** 2; prm[i] -= .008 * (m[i] / (1 - .9 ** (s + 1))) / (np.sqrt(v[i] / (1 - .999 ** (s + 1))) + 1e-8)
    return np.array(out), loss, steps, sum(p.size for p in prm)

def maze(cols=23, rows=12, bands=8, seed=11):
    """a random maze and the breadth first search that solves it, one picture per wave of the search, then the way out"""
    rng = np.random.default_rng(seed); W, H = 2 * cols + 1, 2 * rows + 1; g = np.zeros((H, W), bool); st = [(0, 0)]; g[1, 1] = True
    while st:
        r, c = st[-1]; nb = [(r + a, c + b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)) if 0 <= r + a < rows and 0 <= c + b < cols and not g[2 * (r + a) + 1, 2 * (c + b) + 1]]
        if not nb: st.pop(); continue
        a, b = nb[rng.integers(len(nb))]; g[2 * a + 1, 2 * b + 1] = g[r + a + 1, c + b + 1] = True; st.append((a, b))
    for _ in range(14):
        r, c = rng.integers(1, rows - 1), rng.integers(1, cols - 1); g[2 * r + 1, 2 * c + 2] = True
    S, E = (1, W - 2), (H - 2, 1); dist = np.full((H, W), -1); dist[S] = 0; prev = {}; q = deque([S])
    while q:
        r, c = q.popleft()
        for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            n = (r + a, c + b)
            if g[n] and dist[n] < 0: dist[n] = dist[r, c] + 1; prev[n] = (r, c); q.append(n)
    way = [E]
    while way[-1] != S: way.append(prev[way[-1]])
    L = dist[E]; pics = []
    for k in range(bands):
        lim = L * (k + 1) / bands; seen = (dist >= 0) & (dist <= lim); front = seen & (dist > L * (k + .35) / bands); pics.append(np.where(front, 1., np.where(seen, .22, 0.)))
    path = np.zeros((H, W)); 
    for p in way: path[p] = 1
    return g, np.array(pics), path, S, E, int(L), int((dist >= 0).sum())

def listing(w=100, h=60):
    """the program from the city, line by line, and the line it prints"""
    code = ['li $v0,4', 'lui $a0,0x1001', 'syscall', 'li $v0,10', 'syscall']; pics = []; said = run()
    for step in range(6):
        im = np.zeros((h, w))
        for i, (hx, tx) in enumerate(zip(WORDS, code)):
            on = 1. if i == step else .13; paste(im, tiny(hx), 5, 3 + i * 9, on); paste(im, tiny(tx), 46, 3 + i * 9, on)
            if i == step: im[3 + i * 9:9 + i * 9, 1:3] = 1
        im[50, 2:w - 2] = .10
        if step >= 3: paste(im, tiny('> ' + said), 5, 52, 1. if step >= 5 else .55)
        pics.append(im)
    return np.array(pics), said

if __name__ == '__main__':
    p, l, s, n = learning(); print('network with', n, 'weights, loss', [round(x, 4) for x in l], 'at steps', s)
    g, pics, path, S, E, L, seen = maze(); print('maze', g.shape, 'shortest way', L, 'cells searched', seen)
    a, said = listing(); print('program prints', said)
