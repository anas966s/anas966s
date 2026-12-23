"""Algorithms: breadth first search floods a maze and finds the way out, then a search tree finds 42 in four"""
from collections import deque
from sheet import *
from gate import frames
def maze(cols=23, rows=12, seed=11):
    """a random maze with a few extra doors; the way in is at the top right, the way out at the bottom left"""
    rng = np.random.default_rng(seed); W, H = 2 * cols + 1, 2 * rows + 1; g = np.zeros((H, W), bool); st = [(0, 0)]; g[1, 1] = True
    while st:
        r, c = st[-1]; nb = [(r + a, c + b) for a, b in ((0, 1), (1, 0), (0, -1), (-1, 0)) if 0 <= r + a < rows and 0 <= c + b < cols and not g[2 * (r + a) + 1, 2 * (c + b) + 1]]
        if not nb: st.pop(); continue
        a, b = nb[rng.integers(len(nb))]; g[2 * a + 1, 2 * b + 1] = g[r + a + 1, c + b + 1] = True; st.append((a, b))
    for _ in range(14): r, c = rng.integers(1, rows - 1), rng.integers(1, cols - 1); g[2 * r + 1, 2 * c + 2] = True
    return g, (1, W - 2), (H - 2, 1)
def search(path, tall=False, T=16.0):
    g, S, E = maze(); R, C = g.shape; W = 600 if tall else 1200; pad = 28 if tall else 24; a, b = (16, 7.2) if tall else (18.4, 7.6); p = a + b; top = 26
    X = lambda i: pad + (i // 2) * p + (b if i % 2 else 0); Y = lambda i: X(i) - pad + top; Z = lambda i: a if i % 2 else b; mid = lambda r, c: (X(c) + Z(c) / 2, Y(r) + Z(r) / 2)
    dist = np.full((R, C), -1); dist[S] = 0; prev = {}; q = deque([S])
    while q:
        r, c = q.popleft()
        for u, v in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            m = (r + u, c + v)
            if g[m] and dist[m] < 0: dist[m] = dist[r, c] + 1; prev[m] = (r, c); q.append(m)
    way = [E]
    while way[-1] != S: way.append(prev[way[-1]])
    way = way[::-1]; steps = len(way) - 1; mw, mh = X(C - 1) + b - pad, Y(R - 1) + b - top; s = Sheet(W, 0, f'A maze solved by breadth first search in {steps} steps, and a search tree that finds 42 in four')
    t0, flood, t1, t2, t3, out = .3, 6.2, 6.7, 9.2, 9.6, 14.3; nb = 39; anim = lambda name, delay=0.: f'style="animation:{name} {n(T)}s {n(delay)}s infinite backwards"'
    s.css += [frames('wave', T, [(0, 'opacity:0'), (.12, 'opacity:1'), (.9, 'opacity:.44'), (3.2, 'opacity:.24'), (out - flood, 'opacity:.24'), (out - flood + .9, 'opacity:0'), (T, 'opacity:0')]), '.w{opacity:.24}']
    for k in range(nb):   # the water: every ring is six steps further from the entrance, and it stops when it reaches the exit
        cells = [(r, c) for r in range(R) for c in range(C) if g[r, c] and 6 * k <= dist[r, c] < 6 * k + 6 and dist[r, c] <= steps]
        if cells: s.add(f'<path class="w" d="{"".join(f"M{n(X(c))} {n(Y(r))}h{n(Z(c))}v{n(Z(r))}h{n(-Z(c))}z" for r, c in cells)}" fill="#4aa779" {anim("wave", t0 + flood * k / nb)}/>')
    solid = ~g; solid[S[0], C - 1] = solid[E[0], 0] = False; runs = []
    for r in range(R):
        c = 0
        while c < C:
            if solid[r, c]:
                e = c
                while e + 1 < C and solid[r, e + 1]: e += 1
                if e > c or not ((r and solid[r - 1, c]) or (r + 1 < R and solid[r + 1, c])): runs.append((X(c), Y(r), X(e) + Z(e) - X(c), Z(r)))
                c = e
            c += 1
    for c in range(C):
        r = 0
        while r < R:
            if solid[r, c]:
                e = r
                while e + 1 < R and solid[e + 1, c]: e += 1
                if e > r: runs.append((X(c), Y(r), Z(c), Y(e) + Z(e) - Y(r)))
                r = e
            r += 1
    s.add(f'<path d="{"".join(f"M{n(x)} {n(y)}h{n(w)}v{n(h)}h{n(-w)}z" for x, y, w, h in runs)}" fill="#2a323b"/>')
    pts = [mid(*m) for m in way]; pts = [(pts[0][0] + a / 2 + b + 10, pts[0][1])] + pts + [(pts[-1][0] - a / 2 - b - 10, pts[-1][1])]; keep = [pts[0]] + [q for o, q, t in zip(pts, pts[1:], pts[2:]) if (o[0] - q[0]) * (t[1] - q[1]) != (o[1] - q[1]) * (t[0] - q[0])] + [pts[-1]]
    L = sum(abs(u[0] - v[0]) + abs(u[1] - v[1]) for u, v in zip(keep, keep[1:])); route = 'M' + 'L'.join(f'{n(x)} {n(y)}' for x, y in keep)
    s.css += [frames('route', T, [(0, f'stroke-dashoffset:{n(L)};opacity:1'), (t1, f'stroke-dashoffset:{n(L)};animation-timing-function:cubic-bezier(.45,0,.3,1)'), (t2, 'stroke-dashoffset:0'), (out + .2, 'stroke-dashoffset:0;opacity:1'), (out + 1, 'stroke-dashoffset:0;opacity:0'), (T, 'stroke-dashoffset:0;opacity:0')])]
    s.line(route, CYAN, 5.5, f'opacity=".16" stroke-linejoin="round" stroke-dasharray="{n(L)}" {anim("route")}'.replace('opacity=".16"', 'stroke-opacity=".16"')); s.line(route, '#a5dbe6', 2, f'stroke-linejoin="round" stroke-dasharray="{n(L)}" {anim("route")}')
    keys = [64, 31, 83, 17, 50, 72, 91, 8, 24, 42, 57, 68, 77, 88, 96]; hit = [0, 1, 4, 9]; order = []
    def walk(i):
        if i < 15: walk(2 * i + 1); order.append(i); walk(2 * i + 2)
    walk(0); x0, x1 = (pad + 14, W - pad - 14) if tall else (pad + mw + 96, W - pad - 16); y0 = top + mh + 78 if tall else top + 28; gap = 78 if tall else (mh - 56) / 3; f = 20 if tall else 18; at = {i: (x0 + (x1 - x0) * order.index(i) / 14, y0 + gap * int(np.log2(i + 1))) for i in range(15)}
    link = lambda i: (lambda u, v: f'M{n(u[0])} {n(u[1] + 16)}V{n((u[1] + v[1]) / 2)}H{n(v[0])}V{n(v[1] - 19)}')(at[(i - 1) // 2], at[i]); s.line(''.join(link(i) for i in range(1, 15)), '#2a323b', 1.6)
    for i, (x, y) in at.items(): s.text(str(keys[i]), x, y + f * .34, f, DIM, 'c')
    for k, i in enumerate(hit):   # one level at a time
        t = t3 + k * .62; s.css.append(frames(f'k{k}', T, [(0, 'opacity:0'), (t, 'opacity:0'), (t + .18, 'opacity:1'), (out + .3, 'opacity:1'), (out + 1.1, 'opacity:0'), (T, 'opacity:0')])); x, y = at[i]; s.add(f'<g {anim(f"k{k}")}>'); w = 19 if i == 9 else 17
        if k: s.line(link(i), '#9fd6e2', 1.9)
        s.add(f'<rect x="{n(x - w)}" y="{n(y - 16)}" width="{2 * w}" height="33" fill="{BG}"' + (f' stroke="#9fd6e2" stroke-width="1.6"/>' if i == 9 else '/>')); s.text(str(keys[i]), x, y + f * .34, f, '#d3eef4', 'c'); s.add('</g>')
    s.h = (y0 + 3 * gap if tall else top + mh) + (40 if tall else 26); s.save(path)
if __name__ == '__main__': search(ASSETS / 'maze.svg'); search(ASSETS / 'maze-m.svg', True)
