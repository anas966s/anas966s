"""Machine code: a city whose roofs carry a program. The program runs; when it prints, a light drives along the front street and the signs on the roofs wake up one by one"""
from sheet import *
from gate import frames
WORDS = '24020004 3c041001 0000000c 2402000a 0000000c 416e6173 2053686f 67646172'.split(); sign = Face('big-shoulders-display-latin-600-normal.woff2')
def city(path, tall=False, T=16.0):
    if tall: W, w, D, K, M, gapx, f, cap, margin = 600, 29.5, 42, .20, .64, 20, 27, 42, 20; rows = [([0, 1], 334, 78), ([2, 3], 280, 62), ([4, None], 226, 46), ([5, None], 122, 36), ([6, 7], 0, 30)]
    else: W, w, D, K, M, gapx, f, cap, margin = 1200, 41, 50, .34, .62, 36, 33, 46, 26; rows = [([0, 1, 2], 196, 92), ([3, 4, None], 128, 66), ([5, 6, 7], 0, 36)]
    s = Sheet(W, 0, 'A city from above, one hexadecimal digit on every roof: 24020004 3c041001 0000000c 2402000a 0000000c 416e6173 2053686f 67646172. The program runs and the signs on the roofs say Anas Shogdar'); rng = np.random.default_rng(8); base = 0; out = []
    sx, sy = lambda x, y: margin + x + K * y, lambda y, z: base - M * y - z; anim = lambda name: f'style="animation:{name} {n(T)}s infinite"'; letters = ''.join(chr(int(q[i:i + 2], 16)) for q in WORDS[5:] for i in range(0, 8, 2))
    for ch in '0123456789abcdef': s.defs.append(f'<path id="d{ch}" d="{mono.path(ch, 0, f * .349, f, align="c")[0]}"/>')
    # when every word of the program is being carried out
    print0, step = 3.1, .36; busy = {0: (.7, 1.5), 1: (1.5, 2.3), 2: (2.3, print0 + 12 * step + .3)}; q = busy[2][1]; busy[3], busy[4] = (q, q + .8), (q + .8, q + 1.6); off = T - 1.3
    for k, (a, b) in busy.items(): s.css.append(frames(f'b{k}', T, [(0, 'opacity:0'), (a, 'opacity:0'), (a + .16, 'opacity:1'), (b, 'opacity:1'), (b + .45, 'opacity:0'), (T, 'opacity:0')]))
    count = 0; top = 0
    for ids, y0, H in rows:
        x = 0
        for k in ids:
            if k is None:   # a garden
                gw = 8 * w; P = lambda a, b: f'{n(sx(a, b))} {n(sy(b, 0))}'; out.append(f'<path d="M{P(x, y0)}L{P(x + gw, y0)}L{P(x + gw, y0 + D)}L{P(x, y0 + D)}Z" fill="#0f1519" stroke="#1d262b" stroke-width="1.3"/>'); trees = []
                for _ in range(900):
                    a, b, r = x + rng.uniform(9, gw - 9), y0 + rng.uniform(6, D - 6), rng.uniform(4.5, 8.5)
                    if all((a - u) ** 2 + (b - v) ** 2 > (r + e + 2) ** 2 for u, v, e in trees): trees.append((a, b, r))
                for a, b, r in sorted(trees, key=lambda t: -t[1]): h = r * 1.5; out.append(f'<path d="M{n(sx(a, b))} {n(sy(b, 0))}v{n(-h)}" stroke="#24352c" stroke-width="1.3"/><circle cx="{n(sx(a, b))}" cy="{n(sy(b, h + r * .7))}" r="{n(r)}" fill="#12201a" stroke="#2b4637" stroke-width="1.2"/>')
                x += gw + gapx; continue
            glow, digits = [], []
            for i, ch in enumerate(WORDS[k]):
                h = H + (int(rng.integers(0, 4)) * 5 if k < 5 else 0); a = x + i * w + 1.2; ww = w - 2.4; c = lambda u, y, z: f'{n(sx(u, y))} {n(sy(y, z))}'
                out.append(f'<path d="M{c(a, y0, 0)}V{n(sy(y0, h))}h{n(ww)}V{n(sy(y0, 0))}Z" fill="url(#front)" stroke="{LINE}" stroke-width="1.2"/><path d="M{c(a + ww, y0, 0)}V{n(sy(y0, h))}L{c(a + ww, y0 + D, h)}V{n(sy(y0 + D, 0))}Z" fill="#0a0e13" stroke="{LINE}" stroke-width="1.2"/>')
                roof = f'M{c(a, y0, h)}h{n(ww)}L{c(a + ww, y0 + D, h)}h{n(-ww)}Z'; out.append(f'<path d="{roof}" fill="#161d25" stroke="#37414b" stroke-width="1.2"/>')
                nx = 4 if not tall else 3; pitch = ww / nx; win = ''
                for r in range(int((h - 8) / 9)):
                    for j in range(nx):
                        if rng.random() < .5: win += f'M{n(sx(a + pitch * (j + .5) - 1.6, y0))} {n(sy(y0, h - 8 - r * 9))}h3.2v4h-3.2z'
                out.append(f'<path d="{win}" fill="{rng.choice(["#26313a", "#2b3a3c", "#24303a"])}"/>'); m = f'matrix(1 0 {n(-K)} {n(M)} {n(sx(a + ww / 2, y0 + D / 2))} {n(sy(y0 + D / 2, h))})'; colour = '#57a67c' if k < 5 else '#6d9fab'
                out.append(f'<use href="#d{ch}" transform="{m}" fill="{colour}"/>'); glow.append(roof); digits.append(f'<use href="#d{ch}" transform="{m}"/>'); top = min(top, sy(y0 + D, h))
                if k < 5 and i == 7: out.append(f'<g class="on" {anim(f"b{k}")}><path d="{"".join(glow)}" fill="#4fb884" fill-opacity=".30" stroke="#8fdcb4" stroke-opacity=".75" stroke-width="1.2"/><g fill="#d9f6e6">{"".join(digits)}</g></g>')
                if k > 4 and i % 2:   # two roofs carry one letter
                    L = letters[count]; foot = 6; mx = sx(x + w * i, y0 + D); by = sy(y0 + D, h) - foot; t = print0 + count * step; count += 1; z = cap / (sign.cap / sign.upm); s.css.append(frames(f'l{count}', T, [(0, 'opacity:0'), (t, 'opacity:0'), (t + .05, 'opacity:1'), (t + .11, 'opacity:.35'), (t + .20, 'opacity:1'), (off, 'opacity:1'), (off + .5, 'opacity:0'), (T, 'opacity:0')]))
                    lit = f'<path d="{"".join(glow[-2:])}" fill="#6fc0d4" fill-opacity=".22" stroke="#9fd6e2" stroke-opacity=".7" stroke-width="1.2"/><g fill="#d8f1f6">{"".join(digits[-2:])}</g>'
                    if L != ' ': dd, wd = sign.path(L, mx, by, z, align='c'); post = f'M{n(mx - wd * .28)} {n(by)}v{foot}M{n(mx + wd * .28)} {n(by)}v{foot}'; out.append(f'<path d="{post}" stroke="{EDGE}" stroke-width="1.4"/><path d="{dd}" fill="#1a222a" stroke="#3a444e" stroke-width="1.1"/>'); lit += f'<path d="{dd}" fill="#e4f3f6" stroke="{CYAN}" stroke-opacity=".5" stroke-width="3" paint-order="stroke"/>'
                    out.append(f'<g class="on" {anim(f"l{count}")}>{lit}</g>')
            x += 8 * w + gapx
    # the front street and the light that drives along it
    y = sy(rows[-1][1], 0) + 13; s.ramp('front', [(0, '#131a21', 1), (1, '#0c1116', 1)]); s.defs.append('<radialGradient id="lamp"><stop offset="0" stop-color="#dcf1f6" stop-opacity=".62"/><stop offset=".3" stop-color="#7fb3bf" stop-opacity=".2"/><stop offset="1" stop-color="#7fb3bf" stop-opacity="0"/></radialGradient>')
    x0, x1 = -110, W + 110; a, b = (print0 + 3.2 * step if tall else print0 - .9), print0 + 12 * step + .55; s.css.append(frames('drive', T, [(0, f'transform:translateX({x0}px)'), (a, f'transform:translateX({x0}px)'), (b, f'transform:translateX({x1}px)'), (T, f'transform:translateX({x1}px)')])); s.ramp('road', [(0, EDGE, 0), (.1, EDGE, 1), (.9, EDGE, 1), (1, EDGE, 0)], 1, 0)
    out.append(f'<rect y="{n(y - .6)}" width="{W}" height="1.2" fill="url(#road)"/><g class="go" style="animation:drive {n(T)}s linear infinite"><ellipse cx="22" cy="{n(y - 3)}" rx="66" ry="24" fill="url(#lamp)"/><path d="M-10 {n(y - 3)}h17" stroke="#0a0d11" stroke-width="5.5" stroke-linecap="round"/><path d="M-11 {n(y - 5.4)}c5 -2.6 12 -2.6 18 .6" fill="none" stroke="#c9dbe2" stroke-width="1"/><path d="M8.6 {n(y - 3.4)}h2.6" stroke="#f3fbfc" stroke-width="2" stroke-linecap="round"/></g>')
    shift = 24 - top; s.h = y + shift + 26; s.add(f'<g transform="translate(0 {n(shift)})">', *out, '</g>'); s.css.append('.on{opacity:0}'); s.css.append('@media(prefers-reduced-motion:reduce){.on{opacity:1}}'); s.save(path)
if __name__ == '__main__': city(ASSETS / 'city.svg'); city(ASSETS / 'city-m.svg', True)
