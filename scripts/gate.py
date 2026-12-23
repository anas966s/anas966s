"""Root: a gate that opens only after the lamp beside it has finished its word"""
import sys
from sheet import *
MORSE = dict(A='.-', B='-...', C='-.-.', D='-..', E='.', F='..-.', G='--.', H='....', I='..', J='.---', K='-.-', L='.-..', M='--', N='-.', O='---', P='.--.', Q='--.-', R='.-.', S='...', T='-', U='..-', V='...-', W='.--', X='-..-', Y='-.--', Z='--..')
def morse(word, u):
    t, on = 0, []
    for ch in word:
        for m in MORSE[ch]: w = u if m == '.' else 3 * u; on.append((t, t + w)); t += w + u
        t += 2 * u
    return on, t
def frames(name, T, marks): return f'@keyframes {name}{{' + ''.join(f'{n(t / T * 100)}%{{{css}}}' for t, css in marks) + '}'

def gate(path, tall=False, word='ONE', T=16.0, u=.25):
    W, H = (600, 580) if tall else (1200, 480); s = Sheet(W, H, 'A tall gate that opens, and one small lamp beside it'); cx, floor, gw, top = W / 2, H - 98, 136, 64; lead = .5; on, end = morse(word, u); go = lead + end + .1; opened, shut, closed = go + 3.0, go + 5.0, go + 7.6; E = 'animation-timing-function:cubic-bezier(.6,0,.25,1)'
    anim = lambda name: f'style="animation:{name} {n(T)}s infinite"'; org = f'transform-origin:{n(cx)}px {n(floor)}px'
    move = lambda name, a, b: s.css.append(frames(name, T, [(0, a), (go, a + ';' + E), (opened, b), (shut, b + ';' + E), (closed, a), (T, a)]))
    gap = 25; move('left', 'transform:none', f'transform:translateX(-{gap}px)'); move('right', 'transform:none', f'transform:translateX({gap}px)'); move('wide', 'transform:scaleX(.064)', 'transform:none'); move('fan', 'transform:scaleX(.27)', 'transform:none'); move('dawn', 'opacity:0', 'opacity:1'); move('halo', 'transform:scale(.62,1);opacity:.62', 'transform:none;opacity:1')
    s.ramp('wall', [(0, BG, 1), (.35, '#12181f', 1), (1, '#0f141a', 1)]); s.add(f'<rect width="{W}" height="{n(floor)}" fill="url(#wall)"/>')
    pw, ph = 150, (floor - 2) / 6; s.line(''.join(f'M0 {n(ph * i)}H{W}' for i in range(1, 6)) + ''.join(f'M{n(cx + (i + .5 * (r % 2)) * pw)} {n(ph * r)}v{n(ph)}' for r in range(6) for i in range(-6, 7) if 0 < cx + (i + .5 * (r % 2)) * pw < W), '#181f27')
    # the wall near the gate wakes up with it
    s.defs.append(f'<radialGradient id="wash"><stop offset="0" stop-color="{CYAN}" stop-opacity=".20"/><stop offset=".45" stop-color="{CYAN}" stop-opacity=".06"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>'); s.add(f'<ellipse class="hid" cx="{cx}" cy="{n(floor - 120)}" rx="{260 if tall else 420}" ry="250" fill="url(#wash)" {anim("dawn")}/>')
    s.ramp('edgeL', [(0, BG, 1), (1, BG, 0)], 1, 0); s.ramp('edgeR', [(0, BG, 0), (1, BG, 1)], 1, 0); m = 70 if tall else 210; s.add(f'<rect width="{m}" height="{n(floor)}" fill="url(#edgeL)"/><rect x="{W - m}" width="{m}" height="{n(floor)}" fill="url(#edgeR)"/>')
    for i in range(4): e = (3 - i) * 13; s.add(f'<rect x="{n(cx - gw / 2 - e)}" y="{n(top - e)}" width="{gw + 2 * e}" height="{n(floor - top + e)}" fill="{["#0f141a", "#0d1218", "#0b0f14", "#05070a"][i]}" stroke="{["#30363d", "#2a313a", "#252c34", "#30363d"][i]}" stroke-width="1.4"/>')
    # light behind the doors
    s.ramp('room', [(0, '#5f8d98', .55), (.35, '#a9ced6', .85), (1, '#f1fafb', 1)]); s.ramp('core', [(0, '#dff0f3', 0), (.5, '#f7fcfd', .9), (1, '#dff0f3', 0)], 1, 0)
    s.defs.append(f'<clipPath id="door"><rect x="{cx - gw / 2}" y="{top}" width="{gw}" height="{n(floor - top)}"/></clipPath>'); s.add(f'<g clip-path="url(#door)"><g style="{org};animation:wide {n(T)}s infinite" class="wide"><rect x="{cx - gap}" y="{top}" width="{2 * gap}" height="{n(floor - top)}" fill="url(#room)"/><rect x="{cx - gap}" y="{top}" width="{2 * gap}" height="{n(floor - top)}" fill="url(#core)"/></g>')
    for sgn, name in ((-1, 'left'), (1, 'right')):
        x0 = cx - gw / 2 if sgn < 0 else cx; s.add(f'<g {anim(name)}><rect x="{n(x0 if sgn < 0 else x0 + 1.6)}" y="{top}" width="{gw / 2 - 1.6}" height="{n(floor - top)}" fill="#090c10"/><path d="{"".join(f"M{n(cx + sgn * gw / 2 * t)} {top}V{n(floor)}" for t in (.36, .68))}" stroke="#161d25" stroke-width="1.4"/><path d="M{n(cx + sgn * 2.2)} {top}V{n(floor)}" stroke="#9fc6cf" stroke-opacity=".34" stroke-width="1.2"/></g>')
    s.add('</g>'); s.defs.append(f'<radialGradient id="halo"><stop offset="0" stop-color="#cfe6ec" stop-opacity=".34"/><stop offset=".4" stop-color="{CYAN}" stop-opacity=".12"/><stop offset="1" stop-color="{CYAN}" stop-opacity="0"/></radialGradient>'); hy = (top + floor) / 2 + 40; s.add(f'<ellipse class="calm" cx="{cx}" cy="{n(hy)}" rx="112" ry="{n((floor - top) * .66)}" fill="url(#halo)" style="transform-origin:{n(cx)}px {n(hy)}px;animation:halo {n(T)}s infinite"/>')
    # light on the ground, and the shadow of whoever stands in it
    s.ramp('beam', [(0, '#d9eef2', .50), (.45, CYAN, .20), (1, CYAN, 0)]); far = 232 if tall else 270; s.add(f'<path class="fan" d="M{cx - gap} {n(floor)}h{2 * gap}L{cx + far} {H}H{cx - far}Z" fill="url(#beam)" style="{org};animation:fan {n(T)}s infinite"/>'); s.ground(floor)
    s.ramp('shade', [(0, '#05070a', .95), (1, BG, .0)]); fy = floor + 32; s.add(f'<path class="hid" d="M{cx - 7} {n(fy - 2)}h16L{cx + 34} {H}H{cx - 32}Z" fill="url(#shade)" {anim("dawn")}/>')
    s.car(8 if tall else cx - 376, floor + 34, 1.0); k0 = 8 if tall else cx - 376; P = lambda a, b: f'{n(k0 + a)} {n(floor + 34 - b)}'; s.line(f'M{P(84, 48.2)}C{P(96, 46.8)} {P(106, 41)} {P(117, 35.4)}C{P(132, 33.4)} {P(151, 31.6)} {P(163, 27.2)}C{P(170, 24.6)} {P(175.4, 20.4)} {P(176.4, 15.4)}', '#eaf6f8', 1.6, f'class="hid" stroke-linecap="round" {anim("dawn")}')
    s.person(cx + 1, fy, 68, '#05070a')
    # the lamp says its word, then the doors obey
    marks = [(0, 'opacity:.12')] + [q for a, b in on for q in ((lead + a, 'opacity:1'), (lead + b, 'opacity:.12'))] + [(T, 'opacity:.12')]; s.css.append(frames('morse', T, marks)); lx, ly = cx + gw / 2 + 39 + 46, floor - 96
    s.defs.append('<radialGradient id="glow"><stop offset="0" stop-color="#e8f3d8" stop-opacity=".5"/><stop offset=".25" stop-color="#9fd3ae" stop-opacity=".18"/><stop offset="1" stop-color="#4f9e74" stop-opacity="0"/></radialGradient>'); s.add(f'<rect x="{lx - 7}" y="{ly - 12}" width="14" height="24" fill="#0b0f14" stroke="{EDGE}" stroke-width="1.4"/><g style="animation:morse {n(T)}s steps(1) infinite"><circle cx="{lx}" cy="{ly}" r="46" fill="url(#glow)"/><rect x="{lx - 3}" y="{ly - 7}" width="6" height="14" fill="#e4f2dc"/></g>')
    s.css.append('.hid{opacity:0}.calm{opacity:.62;transform:scale(.62,1)}.wide{transform:scaleX(.064)}.fan{transform:scaleX(.27)}'); s.save(path)
if __name__ == '__main__': gate(ASSETS / 'gate.svg'); gate(ASSETS / 'gate-m.svg', True)
