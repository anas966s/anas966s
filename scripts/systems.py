"""Building systems: a section through a building that is mostly under the street. A request goes down from a phone, through the servers, to the data, and comes back as an answer"""
from sheet import *
from gate import frames
def systems(path, tall=False, T=11.0):
    W = 600 if tall else 1200; s = Sheet(W, 0, 'A section through a building under the street: servers on the first floor down, data on the second, foundations below. A request goes down from a phone and the answer comes back'); rng = np.random.default_rng(3); anim = lambda name, extra='infinite': f'style="animation:{name} {n(T)}s {extra}"'
    if tall: g, px, phone_h = 112, 92, 70; L1, L2 = (34, 150, 532, 92), (150, 268, 300, 88); racks, rx0, rw, rgap = 11, 128, 28, 8.4; tanks = 3; piles = 7
    else: g, px, phone_h = 112, 118, 72; L1, L2 = (60, 150, 1080, 96), (330, 274, 540, 92); racks, rx0, rw, rgap = 21, 262, 30, 10; tanks = 5; piles = 11
    t = 9.0; base = L2[1] + L2[3] + t; slab = 13; H = base + slab + 62
    # earth, cut and hatched
    s.defs.append('<pattern id="earth" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V9" stroke="#161d24" stroke-width="1.3"/></pattern>'); s.ramp('deep', [(0, '#fff', 1), (.62, '#fff', .8), (1, '#fff', 0)]); s.ramp('side', [(0, '#000', 1), (.09, '#000', 0), (.91, '#000', 0), (1, '#000', 1)], 1, 0)
    s.defs.append(f'<mask id="soil"><rect y="{g}" width="{W}" height="{n(H - g)}" fill="url(#deep)"/><rect y="{g}" width="{W}" height="{n(H - g)}" fill="url(#side)"/></mask>'); s.add(f'<rect y="{g}" width="{W}" height="{n(H - g)}" fill="url(#earth)" mask="url(#soil)"/>')
    # walls are what the knife went through, rooms are what is left
    shaft = px + 34; back = shaft + 18; wall = f'M{L1[0] - t} {L1[1] - t}h{L1[2] + 2 * t}v{L1[3] + 2 * t}H{L2[0] + L2[2] + t}v{L2[1] + L2[3] + 2 * t - (L1[1] + L1[3] + 2 * t) + 0}H{L2[0] - t}V{L1[1] + L1[3] + t}H{L1[0] - t}Z'
    s.add(f'<path d="{wall}" fill="#232b34"/><path d="M{L2[0] - t - 26} {n(base)}h{L2[2] + 2 * t + 52}v{slab}h{-(L2[2] + 2 * t + 52)}Z" fill="#232b34"/>')
    s.ramp('room', [(0, '#0f151b', 1), (1, '#12191f', 1)]); [s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="url(#room)"/>') for x, y, w, h in (L1, L2)]
    s.ramp('pile', [(0, '#232b34', 1), (1, '#232b34', 0)]); pw = 13 if not tall else 11; span = L2[2] + 2 * t + 20; s.add(''.join(f'<rect x="{n(L2[0] - t - 10 + (span - pw) * i / (piles - 1))}" y="{n(base + slab)}" width="{pw}" height="62" fill="url(#pile)"/>' for i in range(piles)))
    s.line(f'M{L1[0]} {L1[1]}h{L1[2]}v{L1[3]}H{L1[0]}Z M{L2[0]} {L2[1]}h{L2[2]}v{L2[3]}H{L2[0]}Z', '#3b4550', 1.3)
    # two shafts from the street and two between the floors
    down2, up2 = (L2[0] + 34, L2[0] + L2[2] - 34); gapw = 9; s.add(''.join(f'<rect x="{n(x - gapw / 2)}" y="{n(y0)}" width="{gapw}" height="{n(y1 - y0)}" fill="#0f151b"/>' for x, y0, y1 in ((shaft, g, L1[1]), (back, g, L1[1]), (down2, L1[1] + L1[3], L2[1]), (up2, L1[1] + L1[3], L2[1])))); s.ground(g)
    # servers
    floor1 = L1[1] + L1[3]; rh = 58; leds, body, lines = [[], [], []], '', ''
    for i in range(racks):
        x = rx0 + i * (rw + rgap); body += f'M{n(x)} {n(floor1 - rh)}h{rw}v{rh}h{-rw}Z'
        for j in range(6): y = floor1 - rh + 6 + j * 8.6; lines += f'M{n(x + 4)} {n(y + 4.6)}h{rw - 8}'; leds[int(rng.integers(0, 3))].append(f'M{n(x + 5 + 4 * int(rng.integers(0, 4)))} {n(y)}h2.6v2.2h-2.6z')
    s.add(f'<path d="{body}" fill="#151c23" stroke="#35404b" stroke-width="1.3"/>'); s.line(lines, '#26303a', 1.1); s.css.append('@keyframes led{0%,100%{opacity:.9}35%{opacity:.25}55%{opacity:.8}70%{opacity:.4}}')
    for k, q in enumerate(leds): s.add(f'<path d="{"".join(q)}" fill="{["#5fc08f", "#4f9e74", "#7fb3bf"][k]}" style="animation:led {[1.8, 2.6, 3.4][k]}s steps(6) infinite"/>')
    # the cable tray above them is drawn like the history of a project: a line that splits and joins again
    ty = L1[1] + 14; xa, xb = rx0 - 6, rx0 + racks * (rw + rgap) - rgap + 6; bx = [xa + (xb - xa) * q for q in (.16, .22, .40, .46, .58, .64, .80, .86)]; s.line(f'M{n(xa)} {ty}H{n(xb)}M{n(bx[0])} {ty}L{n(bx[1])} {ty + 9}H{n(bx[2])}L{n(bx[3])} {ty}M{n(bx[4])} {ty}L{n(bx[5])} {ty + 9}H{n(bx[6])}L{n(bx[7])} {ty}', '#33424a', 1.5)
    dots = [(xa + (xb - xa) * q, ty) for q in (0, .08, .16, .31, .46, .52, .58, .72, .86, .94, 1)] + [(xa + (xb - xa) * q, ty + 9) for q in (.27, .35, .69, .75)]; s.add(''.join(f'<circle cx="{n(x)}" cy="{y}" r="2.6" fill="{BG}" stroke="#4d6a70" stroke-width="1.3"/>' for x, y in dots))
    # the data
    floor2 = L2[1] + L2[3]; tw, th = (70, 58) if not tall else (64, 54); mid = L2[0] + L2[2] / 2; step = tw + (24 if not tall else 20); tx = [mid + (i - (tanks - 1) / 2) * step for i in range(tanks)]; hot = tanks // 2
    tank = lambda x, c, f, wd=1.4: f'<path d="M{n(x - tw / 2)} {n(floor2 - th + 7)}V{n(floor2 - 8)}a{tw / 2} 7 0 0 0 {tw} 0V{n(floor2 - th + 7)}" fill="{f}" stroke="{c}" stroke-width="{wd}"/><path d="M{n(x - tw / 2)} {n(floor2 - th + 24)}a{tw / 2} 7 0 0 0 {tw} 0M{n(x - tw / 2)} {n(floor2 - th + 40)}a{tw / 2} 7 0 0 0 {tw} 0" fill="none" stroke="{c}" stroke-width="{wd}"/><ellipse cx="{n(x)}" cy="{n(floor2 - th + 7)}" rx="{tw / 2}" ry="7" fill="{f}" stroke="{c}" stroke-width="{wd}"/>'
    s.add(''.join(tank(x, '#35404b', '#151c23') for x in tx))
    # someone on the street with a phone
    s.person(px, g, phone_h, '#3a424b'); fx, fy = px + 13.5, g - phone_h * .56; s.line(f'M{n(px + 7)} {n(g - phone_h * .66)}L{n(fx - 1)} {n(fy + 2)}', '#3a424b', 4.5, 'stroke-linecap="round"'); s.add(f'<rect x="{n(fx - 1)}" y="{n(fy - 7)}" width="5" height="10" rx="1" fill="#5d7f88"/>')
    s.defs.append('<radialGradient id="shine"><stop offset="0" stop-color="#d8f1f6" stop-opacity=".55"/><stop offset=".4" stop-color="#7fb3bf" stop-opacity=".16"/><stop offset="1" stop-color="#7fb3bf" stop-opacity="0"/></radialGradient>')
    # the way of a request and of its answer
    srv = rx0 + (racks // 3) * (rw + rgap) + rw / 2; srv2 = rx0 + (racks - racks // 4) * (rw + rgap) + rw / 2; x = tx[hot]; low = floor2 - th - 13; hall = L1[1] + 32; go = f'M{n(fx + 2)} {n(fy - 2)}V{n(g - 20)}H{n(shaft)}V{n(hall)}H{n(srv)}V{n(floor1 - rh)}M{n(srv)} {n(floor1 - 2)}V{n(floor1 + 4.5)}'
    go = f'M{n(fx + 4)} {n(fy - 2)}H{n(shaft)}V{n(hall)}H{n(srv)}V{n(floor1 + 4.5)}H{n(down2)}V{n(low)}H{n(x)}V{n(floor2 - th + 7)}'; ret = f'M{n(x)} {n(floor2 - th + 7)}V{n(low)}H{n(up2)}V{n(floor1 + 4.5)}H{n(srv2)}V{n(hall + 7)}H{n(back)}V{n(fy + 3)}H{n(fx + 4)}'
    def length(d):
        import re
        P = [0, 0]; L = 0
        for c, v in re.findall(r'([MHV])([\d. ]+)', d):
            v = [float(q) for q in v.split()]
            if c == 'M': P = v
            elif c == 'H': L += abs(v[0] - P[0]); P[0] = v[0]
            else: L += abs(v[0] - P[1]); P[1] = v[0]
        return L
    a, b, c, d, e = .5, 4.0, 4.9, 8.4, 9.9; s.line(go, '#7fb3bf', 1.3, 'stroke-opacity=".17"'); s.line(ret, '#4fb884', 1.3, 'stroke-opacity=".17"')
    for name, path_, t0, t1, colour in (('ask', go, a, b, '#a8dcea'), ('say', ret, c, d, '#9fe3bf')):
        L = length(path_); s.css.append(frames(name, T, [(0, 'stroke-dashoffset:68'), (t0, 'stroke-dashoffset:68;animation-timing-function:cubic-bezier(.4,0,.5,1)'), (t1, f'stroke-dashoffset:{n(-L)}'), (T, f'stroke-dashoffset:{n(-L)}')])); s.line(path_, colour, 2.2, f'class="go" stroke-dasharray="68 {n(L + 200)}" stroke-dashoffset="68" stroke-linejoin="round" {anim(name)}')
    on = lambda name, t0, t1: s.css.append(frames(name, T, [(0, 'opacity:0'), (t0, 'opacity:0'), (t0 + .18, 'opacity:1'), (t1, 'opacity:1'), (t1 + .5, 'opacity:0'), (T, 'opacity:0')])); on('rack1', a + 1.55, a + 2.2); on('store', b - .15, c + .25); on('rack2', c + 1.35, c + 2.0); on('phone', d - .12, e)
    for name, q in (('rack1', srv), ('rack2', srv2)): s.add(f'<rect class="on" x="{n(q - rw / 2)}" y="{n(floor1 - rh)}" width="{rw}" height="{rh}" fill="{"#7fb3bf" if name == "rack1" else "#4fb884"}" fill-opacity=".16" stroke="{"#9fd6e2" if name == "rack1" else "#8fdcb4"}" stroke-width="1.4" {anim(name)}/>')
    s.add(f'<g class="on" {anim("store")}><ellipse cx="{n(x)}" cy="{n(floor2 - th / 2)}" rx="{tw * 1.15}" ry="{th}" fill="url(#shine)"/>{tank(x, "#9fd6e2", "#1d2a31", 1.5)}</g>'); s.add(f'<g class="on" {anim("phone")}><circle cx="{n(fx + 1.5)}" cy="{n(fy - 2)}" r="34" fill="url(#shine)"/><rect x="{n(fx - 1)}" y="{n(fy - 7)}" width="5" height="10" rx="1" fill="#f1fbfc"/></g>')
    s.css.append('.on{opacity:0}'); s.h = H + 4; s.save(path)
if __name__ == '__main__': systems(ASSETS / 'systems.svg'); systems(ASSETS / 'systems-m.svg', True)
