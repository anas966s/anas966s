"""The floors under the city, built voxel by voxel.

    gcc -O3 -march=native -ffast-math -fopenmp vox.c -o vox -lm
    python3 rooms.py root 1000 16       a quick look, written to out/root.png
"""
import json, struct, subprocess, sys, time
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_cdt
from dots import dots
import facts

HERE = Path(__file__).resolve().parent; OUT = HERE / 'out'; OUT.mkdir(exist_ok=True)
NX = 250

class Room:
    def __init__(s, ny, nz, haze=.0011, eye=None, dist=300):
        s.v = np.zeros((nz, ny, NX), 'u1'); s.ny, s.nz = ny, nz; s.mats = [(0,) * 10]; s.names = {}; s.haze = haze; s.eye = eye or (NX / 2, nz * .62); s.dist = dist; s.rng = np.random.default_rng(3); s.groups = {'base': 0}; s.screens = []
    def mat(s, name, alb, emi=None, group='base', spec=0, rough=.08, led=0):
        """register a material; glowing ones belong to a switch group"""
        alb = (alb,) * 3 if np.isscalar(alb) else alb; g = s.groups.setdefault(group, len(s.groups)); s.names[name] = len(s.mats)
        s.mats.append((*alb, *(emi or (0, 0, 0)), g, spec, rough, led)); return name
    def glow(s, name, color, power, group='base', led=0): return s.mat(name, [c * .5 + .1 for c in color], tuple(c * power for c in color), group, led=led)
    def screen(s, name, x0, b0, y, pics, color, power, led=.75, floor=False, depth=1):
        """a sheet of lamps that shows pics[k] while switch group name.k is on; pics are (h, w) with row 0 at the top"""
        pics = np.asarray(pics, 'f4')[:, ::-1]; K, h, w = pics.shape; g0 = len(s.groups)
        for k in range(K): s.groups[f'{name}.{k}'] = g0 + k
        s.names[name] = len(s.mats); s.mats.append((.03, .03, .035, *(c * power for c in color), 1000 + len(s.screens), 0, .1, led)); s.screens.append((K, g0, int(floor), x0, b0, w, h, pics))
        if floor: s.box(x0, x0 + w, b0, b0 + h, y, y + depth, name)
        else: s.box(x0, x0 + w, y, y + depth, b0, b0 + h, name)
    def m(s, name): return 0 if name is None else s.names[name]
    def box(s, x0, x1, y0, y1, z0, z1, name):
        c = lambda a, b, n: slice(max(int(a), 0), max(min(int(b), n), 0)); s.v[c(z0, z1, s.nz), c(y0, y1, s.ny), c(x0, x1, NX)] = s.m(name)
    def frame(s, x0, x1, y0, y1, z0, z1, name, t=1):
        """outline of a box seen from the front"""
        s.box(x0, x1, y0, y1, z0, z0 + t, name); s.box(x0, x1, y0, y1, z1 - t, z1, name); s.box(x0, x0 + t, y0, y1, z0, z1, name); s.box(x1 - t, x1, y0, y1, z0, z1, name)
    def text(s, t, x, y, z, name, scale=1, align='l', depth=1, w=400):
        """dots of a line of text standing on row z, facing the viewer at depth y"""
        a, base = dots(t, w); a = a.repeat(scale, 0).repeat(scale, 1); h, n = a.shape; x = x - (n if align == 'r' else n // 2 if align == 'c' else 0); top = z + base * scale
        for r, q in zip(*np.where(a)):
            zz, xx = top - 1 - r, x + q
            if 0 <= zz < s.nz and 0 <= xx < NX: s.v[zz, y:y + depth, xx] = s.m(name)
        return n
    def line(s, a, b, name, r=0):
        a, b = np.array(a, float), np.array(b, float); n = int(np.abs(b - a).max() * 1.5) + 1
        for p in np.linspace(a, b, n): x, y, z = np.round(p).astype(int); s.box(x - r, x + r + 1, y - r, y + r + 1, z - r, z + r + 1, name)
    def person(s, x, y, z, back=True):
        """a small figure in a hoodie"""
        m = s.names
        if 'hood' not in m: s.mat('hood', (.10, .11, .13)); s.mat('jean', (.05, .07, .13)); s.mat('shoe', (.75, .75, .78)); s.mat('skin', (.55, .36, .25)); s.mat('pack', (.20, .05, .04)); s.mat('hair', (.02, .02, .02))
        for d in (-2, 1): s.box(x + d, x + d + 2, y, y + 3, z, z + 1, 'shoe'); s.box(x + d, x + d + 2, y + (0 if back else 1), y + (2 if back else 3), z + 1, z + 7, 'jean')
        s.box(x - 3, x + 4, y, y + 3, z + 7, z + 14, 'hood'); s.box(x - 4, x - 3, y, y + 2, z + 8, z + 14, 'hood'); s.box(x + 4, x + 5, y, y + 2, z + 8, z + 14, 'hood'); s.box(x - 4, x - 3, y, y + 2, z + 7, z + 8, 'skin'); s.box(x + 4, x + 5, y, y + 2, z + 7, z + 8, 'skin')
        s.box(x - 2, x + 3, y - (0 if back else 1), y + 4, z + 14, z + 19, 'hood')
        if back: s.box(x - 2, x + 3, y - 2, y, z + 8, z + 13, 'pack')
        else: s.box(x - 1, x + 2, y - 1, y, z + 15, z + 18, 'skin'); s.box(x - 1, x + 2, y - 1, y, z + 17, z + 18, 'hair')
    def rock(s, z0, z1):
        """solid ground seen in section"""
        if 'rock0' not in s.names:
            for i, c in enumerate(((.050, .055, .060), (.065, .070, .074), (.040, .044, .050))): s.mat(f'rock{i}', c)
        z = np.arange(z0, z1)[:, None]; x = np.arange(NX)[None]; n = np.sin(x * .045 + z * .7) + .6 * np.sin(x * .13 + 2 + z * .31) + s.rng.normal(0, .35, (z1 - z0, NX)); k = np.digitize(n, (-.5, .7))
        s.v[z0:z1, :, :] = np.array([s.m(f'rock{i}') for i in range(3)], 'u1')[k][:, None, :]
    def save(s, path):
        solid = s.v > 0; pad = np.pad(~solid, 1, constant_values=True); d = np.clip(distance_transform_cdt(pad, 'chessboard')[1:-1, 1:-1, 1:-1], 0, 250).astype('u1')
        with open(path, 'wb') as f:
            f.write(struct.pack('5i', NX, s.ny, s.nz, len(s.mats), len(s.groups))); f.write(struct.pack('8f', s.eye[0], -s.dist, s.eye[1], 0, NX, *s.crop(), s.haze))
            f.write(np.array(s.mats, 'f4').tobytes()); f.write(struct.pack('i', len(s.screens))); [f.write(struct.pack('7i', *q[:7]) + q[7].astype('f4').tobytes()) for q in s.screens]; f.write(s.v.tobytes()); f.write(d.tobytes())
    def crop(s): return 4, s.nz - (0 if s.nz == 136 else 4)                   # rows of plain rock left out of the picture
    def render(s, name, w, spp):
        lo, hi = s.crop(); h = round(w * (hi - lo) / NX); s.save(OUT / f'{name}.vox'); t = time.time()
        subprocess.run([str(HERE / 'vox'), str(OUT / f'{name}.vox'), str(OUT / f'{name}.f32'), str(w), str(h), str(spp)], check=True)
        a = np.fromfile(OUT / f'{name}.f32', 'f4').reshape(len(s.groups), h, w, 3); print(name, a.shape, round(time.time() - t, 1), 's'); return a

def develop(x, exposure=1.0, bloom=1.0):
    """light to picture: a little lens glow, then film-like response"""
    x = np.nan_to_num(np.maximum(x, 0)) * exposure; h, w = x.shape[:2]; k = w / 1400; q = np.minimum(x, 12); g = np.zeros_like(x)
    for s_, a in ((2.5, .10), (9, .05), (30, .028)): g += a * bloom * cv2.GaussianBlur(q, (0, 0), s_ * k)
    x = x * .9 + g; m = x.max(2, keepdims=True); hot = np.clip((m - 1.5) / 9, 0, 1); x = x * (1 - hot * .5) + m * hot * .5
    return (1 - np.exp(-1.5 * x)) ** (1 / 2.05)

RED, WHITE, GREEN, CYAN, PINK, AMBER, BLUE, PURPLE = (1, .07, .04), (.92, .97, 1), (.12, 1, .42), (.08, .72, 1), (1, .13, .52), (1, .55, .12), (.25, .45, 1), (.52, .22, 1)

def shell(ny, nz, wall=(.24, .25, .27), eye=None, haze=.0012, dist=300, floor_spec=.10):
    """an underground hall cut open at the front: rock around it, polished floor, ribs overhead, and the line that runs through every floor"""
    r = Room(ny, nz, haze=haze, eye=eye, dist=dist); F, C = 12, nz - 9
    r.mat('wall', wall); r.mat('panel', tuple(c * .8 for c in wall)); r.mat('dark', .085); r.mat('black', .03); r.mat('floor', (.15, .16, .17), spec=floor_spec, rough=.045); r.mat('steel', (.36, .38, .40), spec=.12, rough=.15); r.mat('white', .75); r.mat('gold', (.80, .52, .16), spec=.25, rough=.12)
    r.rock(0, nz); r.box(5, 245, 0, ny, F, C, None); r.box(5, 245, 0, ny, F - 2, F, 'floor'); r.box(5, 245, ny - 3, ny, F, C, 'wall')
    for x in range(5, 245, 24): r.box(x, x + 1, ny - 4, ny - 3, F, C, 'panel')
    for y in range(6, ny, 22): r.box(5, 245, y, y + 3, C - 4, C, 'dark')
    r.glow('line', (.62, 1, .80), 3.6); L = 124
    r.box(L, L + 2, 0, 1, 0, F - 2, 'line'); r.box(L, L + 2, 0, 1, C, nz, 'line'); r.box(L, L + 2, ny - 5, ny - 4, F, C, 'line'); r.box(L, L + 2, 0, ny - 4, F - 1, F, 'line'); r.box(L, L + 2, 0, ny - 4, C - 5, C - 4, 'line')
    r.F, r.C = F, C; return r

def bulb(r, x, y, z, name, s=1): r.box(x - s, x + s + 1, y - s, y + s + 1, z - s, z + s + 1, name)

def street():
    r = Room(112, 136, haze=.0010, eye=(125, 104), dist=330); G = 16
    r.mat('asphalt', (.055, .058, .062), spec=.13, rough=.035); r.mat('paint', .55); r.mat('curb', .30); r.mat('pave', (.20, .20, .21), spec=.05, rough=.12); r.mat('sand', (.46, .39, .30)); r.mat('sand2', (.36, .30, .23)); r.mat('slate', (.10, .11, .13)); r.mat('slate2', (.06, .065, .08)); r.mat('brick', (.24, .13, .11)); r.mat('conc', (.27, .28, .29)); r.mat('steel', (.34, .36, .38), spec=.12, rough=.15); r.mat('black', .025); r.mat('trunk', (.22, .15, .09)); r.mat('leaf', (.07, .20, .08)); r.mat('board', .02); r.mat('rubber', .03)
    r.rock(0, G); r.box(0, 250, 0, 46, G - 3, G, 'asphalt'); r.box(0, 250, 46, 112, G - 3, G + 1, 'pave'); r.box(0, 250, 46, 48, G, G + 1, 'curb')
    for x in range(4, 250, 26): r.box(x, x + 13, 22, 23, G - 1, G, 'paint')
    r.glow('line', (.62, 1, .80), 3.6); r.box(124, 126, 0, 1, 0, G - 1, 'line'); r.box(124, 126, 0, 56, G - 1, G, 'line'); r.box(124, 126, 46, 56, G, G + 1, 'line')
    warm = r.glow('warm', (1, .66, .32), 2.6); r.glow('warm2', (1, .74, .45), 1.2); r.glow('cool', (.55, .85, 1), 1.6); r.glow('code', GREEN, 1.5)
    # far city, windows only
    for x0 in range(0, 250, 13):
        h = int(r.rng.integers(52, 104)); r.box(x0, x0 + 11, 108, 112, G, h, 'slate2')
        for z in range(G + 40, h - 2, 3):
            for x in range(x0 + 1, x0 + 10, 2):
                if r.rng.random() < .30: r.box(x, x + 1, 107, 108, z, z + 1, 'code' if r.rng.random() < .7 else 'warm2')
    # Umm Al-Qura University
    r.box(2, 88, 58, 100, G, 66, 'sand'); r.box(0, 90, 55, 100, 66, 69, 'sand2'); r.box(2, 88, 55, 58, G, G + 3, 'sand2')
    for x in range(6, 84, 13):
        r.box(x, x + 9, 57, 60, G + 3, G + 24, 'warm'); r.box(x + 1, x + 8, 57, 60, G + 24, G + 26, 'warm'); r.box(x + 2, x + 7, 57, 60, G + 26, G + 27, 'warm'); r.box(x + 4, x + 5, 56, 58, G + 3, G + 27, 'sand2'); r.box(x, x + 9, 56, 58, G + 13, G + 14, 'sand2')
    for x in range(3, 88, 13): r.box(x, x + 2, 55, 58, G, 46, 'sand')
    r.box(3, 87, 55, 57, 44, 65, 'board'); r.glow('uqu', (.80, .93, 1), 9, led=.5); r.text('جامعة أم القرى', 45, 54, 49, 'uqu', align='c')
    # the clubs
    r.box(92, 160, 60, 104, G, 84, 'slate'); r.box(90, 162, 58, 104, 84, 86, 'slate2')
    r.glow('club', (.62, .9, 1), 2.2)
    for x in (96, 107, 130, 141): r.box(x, x + 9, 59, 61, G + 2, G + 15, 'club'); r.box(x + 4, x + 5, 58, 60, G + 2, G + 15, 'slate2')
    r.box(119, 128, 59, 61, G + 1, G + 15, 'warm2')
    r.box(94, 158, 57, 60, 58, 80, 'board'); r.glow('tuwaiq', PURPLE, 17, led=.4); r.text('نادي طويق', 126, 56, 64, 'tuwaiq', align='c'); r.frame(93, 159, 57, 58, 58, 80, 'tuwaiq')
    a, _ = dots('نادي الحاسب'); r.box(94, 158, 57, 60, 34, 54, 'board'); r.glow('comp', (.10, 1, .62), 11, led=.4); r.text('نادي الحاسب', 126, 56, 41, 'comp', align='c')
    # gym: a neon lifter, up and down
    r.box(164, 206, 62, 104, G, 60, 'brick'); r.box(163, 207, 60, 104, 60, 62, 'slate2'); r.box(168, 202, 61, 63, G + 3, G + 15, 'cool')
    for x in (176, 185, 194): r.box(x, x + 1, 60, 62, G + 3, G + 15, 'slate2')
    r.box(167, 203, 59, 62, 34, 59, 'board'); r.glow('body', (1, .30, .10), 14, led=.3); r.glow('liftA', (1, .86, .60), 16, 'liftA', led=.3); r.glow('liftB', (1, .86, .60), 16, 'liftB', led=.3); x, y = 185, 58
    r.box(x - 1, x + 2, y, y + 1, 48, 51, 'body'); r.box(x, x + 1, y, y + 1, 41, 48, 'body'); [r.line((x, y, 41), (x + d * 3, y, 36), 'body') for d in (-1, 1)]
    for g, z in (('liftA', 46), ('liftB', 55)):
        r.box(x - 14, x + 15, y, y + 1, z, z + 1, g)
        for d in (-1, 1): r.box(min(x + d * 12, x + d * 14), max(x + d * 12, x + d * 14) + 1, y, y + 1, z - 3, z + 4, g); r.line((x + d, y, 46), (x + d * 6, y, z - (0 if g == 'liftB' else 1)), g)
    # garage
    r.box(210, 250, 60, 104, G, 52, 'conc'); r.box(209, 250, 58, 104, 52, 54, 'slate2'); r.box(214, 246, 58, 92, G + 1, G + 22, None); r.box(214, 246, 90, 92, G + 1, G + 22, 'warm2'); r.box(216, 244, 64, 66, G + 21, G + 22, 'warm')
    for x in (218, 226, 236): r.box(x, x + 5, 84, 90, G + 1, G + 6, 'rubber'); r.box(x, x + 5, 84, 90, G + 7, G + 12, 'rubber')
    r.box(216, 245, 57, 59, 41, 52, 'board'); r.glow('q', AMBER, 15, led=.35); b, base = dots('402 m'); r.text('402 m', 230, 56, 42, 'q', align='c')
    # verse on the roofs
    v1, v2 = 'فلا تقنع بما', 'دون النجوم'; r.box(168, 249, 74, 77, 62, 100, 'board'); r.glow('verse', (1, .62, .16), 7, led=.35); r.text(v1, 246, 73, 86, 'verse', align='r'); r.text(v2, 246, 73, 68, 'verse', align='r')
    for x in (176, 208, 240): r.box(x, x + 2, 77, 79, 54, 100, 'steel')
    # the name
    r.glow('name', (.42, 1, .66), 7.5, led=.25); n = r.text('أنس شقدار', 156, 66, 98, 'name', scale=2, align='r', depth=2); 
    for x in range(20, 156, 16): r.box(x, x + 1, 70, 72, 69 if x < 90 else 86, 122, 'steel')
    for z in (92, 108): r.box(16, 158, 70, 71, z, z + 1, 'steel')
    # drag strip lights
    r.box(170, 172, 38, 40, G, G + 30, 'steel'); r.box(167, 175, 37, 40, G + 8, G + 31, 'black')
    for i, z in enumerate((G + 27, G + 23, G + 19)): r.glow(f'amb{i}', (1, .62, .08), 40, f'amb{i}'); [r.box(a_, a_ + 2, 36, 38, z, z + 2, f'amb{i}') for a_ in (168, 172)]
    r.glow('go', (.10, 1, .30), 55, 'go'); [r.box(a_, a_ + 2, 36, 38, G + 14, G + 16, 'go') for a_ in (168, 172)]; r.glow('stop', RED, 10); [r.box(a_, a_ + 2, 36, 38, G + 10, G + 12, 'stop') for a_ in (168, 172)]
    car(r, 182, 12, G); palm(r, 89, 50, G + 1, 21); palm(r, 207, 50, G + 1, 19); drone(r, 206, 24, 112); r.person(158, 20, G, back=False); r.person(66, 50, G + 1); r.person(74, 51, G + 1, back=False)
    r.glow('street', (1, .80, .55), 20)
    for x in (2, 90, 162):
        r.box(x, x + 1, 47, 48, G, 41, 'steel'); r.box(x, x + 1, 34, 48, 41, 42, 'steel'); r.box(x - 3, x + 4, 31, 39, 40, 41, 'steel'); r.box(x - 2, x + 3, 32, 38, 39, 40, 'street')
    return r

def car(r, x, y, z):
    """a low two door car facing left"""
    r.mat('car', (.62, .03, .03), spec=.10, rough=.06); r.mat('glass', (.03, .04, .05), spec=.35, rough=.02); r.glow('head', (1, .95, .85), 30); r.glow('tail', RED, 22); r.glow('under', (.10, 1, .55), 7); r.mat('rim', .5)
    L, W = 46, 19; r.box(x + 1, x + L - 1, y, y + W, z + 3, z + 7, 'car'); r.box(x, x + L, y + 1, y + W - 1, z + 3, z + 6, 'car'); r.box(x + 24, x + L, y, y + W, z + 7, z + 8, 'car')
    r.box(x + 15, x + 40, y + 2, y + W - 2, z + 7, z + 9, 'glass'); r.box(x + 18, x + 36, y + 2, y + W - 2, z + 9, z + 11, 'glass'); r.box(x + 21, x + 33, y + 3, y + W - 3, z + 11, z + 12, 'car'); r.box(x + 26, x + 28, y + 2, y + W - 2, z + 7, z + 11, 'car')
    r.box(x + L - 3, x + L, y, y + W, z + 11, z + 12, 'car'); [r.box(x + L - 2, x + L - 1, q, q + 1, z + 8, z + 11, 'black') for q in (y + 3, y + W - 4)]
    for cx in (x + 9, x + 36):
        for a in range(-4, 5):
            for b in range(-4, 5):
                if a * a + b * b <= 17: r.box(cx + a, cx + a + 1, y - 1, y + 2, z + 4 + b, z + 5 + b, 'rubber' if a * a + b * b > 6 else 'rim'); r.box(cx + a, cx + a + 1, y + W - 2, y + W + 1, z + 4 + b, z + 5 + b, 'rubber')
    r.box(x + 14, x + 31, y + 1, y + 2, z + 2, z + 3, 'under'); [r.box(x - 1, x, q, q + 4, z + 5, z + 6, 'head') for q in (y + 1, y + W - 5)]; [r.box(x + L, x + L + 1, q, q + 5, z + 6, z + 7, 'tail') for q in (y + 1, y + W - 6)]

def palm(r, x, y, z, h):
    r.box(x, x + 2, y, y + 2, z, z + h, 'trunk'); [r.box(x - 1, x + 3, y - 1, y + 3, k, k + 1, 'trunk') for k in range(z + 2, z + h, 4)]
    for i in range(11):
        a = i / 11 * 2 * np.pi; 
        for t in np.linspace(0, 1, 26): q = 15 * t; r.box(int(x + 1 + np.cos(a) * q), int(x + 2 + np.cos(a) * q), int(y + 1 + np.sin(a) * q * .8), int(y + 2 + np.sin(a) * q * .8), int(z + h + 4 * np.sin(t * 3) - 10 * t * t), int(z + h + 4 * np.sin(t * 3) - 10 * t * t) + 2, 'leaf')

def drone(r, x, y, z):
    r.glow('nav', RED, 30); r.glow('nav2', (.1, 1, .3), 30); r.glow('spot', (.85, .95, 1), 1700, 'spot'); r.mat('body2', .12)
    r.box(x - 3, x + 4, y - 3, y + 4, z, z + 3, 'body2'); [r.line((x, y, z + 1), (x + a * 8, y + b * 6, z + 2), 'body2') for a in (-1, 1) for b in (-1, 1)]
    for a in (-1, 1):
        for b in (-1, 1): r.box(x + a * 8 - 4, x + a * 8 + 5, y + b * 6 - 1, y + b * 6 + 1, z + 4, z + 5, 'steel'); r.box(x + a * 8, x + a * 8 + 1, y + b * 6, y + b * 6 + 1, z + 1, z + 4, 'body2')
    r.box(x - 9, x - 8, y - 7, y - 6, z + 1, z + 2, 'nav'); r.box(x + 8, x + 9, y - 7, y - 6, z + 1, z + 2, 'nav2'); r.box(x - 2, x + 3, y - 2, y + 3, z - 4, z, 'body2'); r.box(x - 1, x + 2, y - 1, y + 2, z - 4, z, None); r.box(x - 1, x + 2, y - 1, y + 2, z - 1, z, 'spot')

def ai():
    r = shell(96, 94, eye=(125, 60)); F, C = r.F, r.C; pics, *_ = facts.learning(); r.glow('strip', PINK, 5); r.box(10, 118, 90, 92, C - 7, C - 6, 'strip'); r.box(134, 240, 90, 92, C - 7, C - 6, 'strip')
    r.screen('wall', 141, 26, 91, pics, (1, .45, .78), 9); r.frame(138, 240, 90, 93, 23, 77, 'black', 2)
    lay = [(18, 4), (46, 6), (74, 6), (102, 3)]; pos = []; r.glow('wire', (1, .22, .56), .42)
    for i, (x, n_) in enumerate(lay): r.glow(f'n{i}', (1, .30, .64), 24, f'n{i}'); r.glow(f'w{i}', (1, .30, .64), 3.2, f'n{i}'); r.glow(f'd{i}', (1, .30, .64), 1.6); pos.append([(x, 50, int(z)) for z in 50 + (np.arange(n_) - (n_ - 1) / 2) * 10])
    for i in range(3):
        for a, p in enumerate(pos[i]):
            near = np.argsort([abs(q[2] - p[2]) + r.rng.random() * 26 for q in pos[i + 1]])[:4]
            for b in near: r.line(p, pos[i + 1][b], f'w{i}' if (a + b) % 2 else 'wire')
    for i, ps in enumerate(pos):
        for q in ps: r.box(q[0] - 2, q[0] + 3, q[1] - 2, q[1] + 3, q[2] - 2, q[2] + 3, f'd{i}'); r.box(q[0] - 1, q[0] + 2, q[1] - 3, q[1] - 2, q[2] - 1, q[2] + 2, f'n{i}')
    # the scale: is the model fair?
    r.box(116, 134, 18, 30, F, F + 3, 'steel'); r.box(124, 126, 23, 25, F + 3, F + 25, 'gold'); r.box(110, 140, 23, 25, F + 24, F + 25, 'gold'); r.glow('orb1', (.15, .7, 1), 4.5); r.glow('orb2', (1, .5, .10), 4.5)
    for x, g in ((111, 'orb1'), (138, 'orb2')): r.box(x, x + 1, 24, 25, F + 13, F + 24, 'gold'); r.box(x - 6, x + 7, 19, 30, F + 12, F + 13, 'gold'); r.box(x - 3, x + 4, 21, 28, F + 13, F + 20, g)
    r.mat('desk', (.12, .10, .09)); r.box(166, 214, 52, 64, F + 9, F + 10, 'desk'); [r.box(x, x + 1, 54, 62, F, F + 9, 'steel') for x in (168, 211)]; r.box(180, 192, 60, 61, F + 10, F + 18, 'black'); r.glow('lap', (.7, .85, 1), 4); r.box(181, 191, 59, 60, F + 11, F + 17, 'lap'); r.person(198, 38, F); return r

def systems():
    r = shell(96, 94, eye=(125, 60)); F, C = r.F, r.C; r.glow('strip', CYAN, 4.2); r.box(10, 118, 90, 92, C - 7, C - 6, 'strip'); r.box(134, 240, 90, 92, C - 7, C - 6, 'strip')
    # the work board: cards move from design to build to test, right to left
    W, H = 106, 50; names = ['تصميم', 'بناء', 'اختبار']; need = [dots(t)[0].shape[1] for t in names]; gap = (W - sum(need)) // 3; cols, x = [], W; pics = []
    for t, n_ in zip(names, need): cols.append((t, x - n_ - gap, n_ + gap)); x -= n_ + gap
    where = [[0, 0, 0, 1, 2], [0, 0, 1, 1, 2], [0, 0, 1, 2, 2], [0, 1, 1, 2, 2], [0, 1, 2, 2, 2], [1, 2, 2, 2, 2]]
    for st in where:
        im = np.zeros((H, W)); cnt = [0, 0, 0]
        for k_, (t, x, w_) in enumerate(cols):
            a, b = dots(t); facts.paste(im, a, x + (w_ - a.shape[1]) // 2, 14 - b, .9)
            if k_: im[2:H - 2, x + w_] = .16
        for c in st: _, x, w_ = cols[c]; y = 21 + cnt[c] * 6; im[y:y + 4, x + 4:x + w_ - 3] = .50; im[y + 1:y + 2, x + w_ // 2:x + w_ - 5] = 0; cnt[c] += 1
        pics.append(im)
    r.screen('board', 10, 28, 91, pics, (.30, .80, 1), 6); r.frame(7, 119, 90, 93, 25, 81, 'black', 2)
    # assembly line
    r.box(10, 112, 34, 46, F, F + 9, 'dark'); r.box(10, 112, 33, 47, F + 9, F + 10, 'steel'); r.glow('a', AMBER, 1.9); r.glow('b', CYAN, 1.9); r.glow('g', GREEN, 1.7)
    for i, x in enumerate((16, 32, 48)): r.box(x, x + 6, 37, 43, F + 10, F + 16, 'abg'[i % 3])
    for i in range(3):
        for j in range(3 - (i == 2)): r.box(88 + j * 7, 94 + j * 7, 37, 43, F + 10 + i * 7, F + 16 + i * 7, 'agbbagga'[i * 3 + j])
    r.mat('arm', (.95, .50, .10), spec=.06, rough=.2); r.glow('work', (1, .85, .62), 16); r.box(60, 76, 38, 42, C - 8, C - 7, 'work'); r.box(59, 77, 37, 43, C - 7, C - 6, 'steel'); r.box(62, 74, 50, 62, F, F + 8, 'arm'); r.line((68, 56, F + 8), (62, 52, F + 38), 'arm', 2); r.line((62, 52, F + 38), (82, 42, F + 46), 'arm', 1); r.line((82, 42, F + 46), (82, 40, F + 34), 'arm', 1); r.box(79, 86, 37, 43, F + 27, F + 33, 'g'); r.box(78, 87, 36, 44, F + 33, F + 34, 'steel')
    # servers
    for k in range(5): r.glow(f'r{k}', [GREEN, CYAN, AMBER, GREEN, CYAN][k], 24, f'r{k % 4}')
    r.glow('rs', (.2, 1, .5), 9)
    for i, x in enumerate(range(140, 236, 19)):
        r.box(x, x + 16, 64, 88, F, F + 58, 'black'); r.frame(x, x + 16, 63, 64, F, F + 58, 'dark')
        for z in range(F + 3, F + 55, 4):
            r.box(x + 2, x + 14, 63, 64, z, z + 2, 'dark')
            for q in range(x + 2, x + 14, 2):
                if r.rng.random() < .55: r.box(q, q + 1, 62, 63, z + 1, z + 2, f'r{r.rng.integers(5)}' if r.rng.random() < .72 else 'rs')
    # app -> api -> database, with the request running along the floor
    r.box(146, 176, 30, 32, F + 6, F + 26, 'black'); im = np.zeros((18, 28)); [im.__setitem__((slice(1 + i * 3, 2 + i * 3), slice(2 + ind, 2 + ind + ln)), v) for i, (ind, ln, v) in enumerate([(0, 9, .9), (3, 16, .5), (3, 11, .9), (6, 14, .5), (3, 7, .9), (0, 4, .5)])]
    r.screen('code', 147, F + 7, 29, [im], (1, .84, .25), 9); r.box(159, 163, 31, 35, F, F + 6, 'steel')
    cx, cy = 224, 36; r.mat('tank', (.05, .12, .09), spec=.2, rough=.08); r.glow('ring', (.16, 1, .52), 12)
    for z in range(F, F + 28):
        for x in range(-12, 13):
            for y in range(-12, 13):
                if x * x + y * y <= 148: ring = (z - F) % 9 in (7, 8) and x * x + y * y > 110; r.v[z, cy + y, cx + x] = r.m('ring' if ring else 'tank')
    path = [(x, 38) for x in range(164, 212)]; n = 5
    for k in range(n): r.glow(f'p{k}', (.55, 1, .80), 34, f'p{k}')
    r.glow('cable', (.25, 1, .60), 1.0)
    for i, (x, y) in enumerate(path): r.box(x, x + 1, y, y + 2, F, F + 1, f'p{i * n // len(path)}' if i % 6 in (2, 3) else 'cable')
    r.person(122, 44, F); return r

def algorithms():
    r = shell(96, 94, eye=(125, 60), wall=(.17, .24, .23)); F, C = r.F, r.C; g, pics, path, S, E, *_ = facts.maze(); k = 2; hall = lambda a: np.kron(a, np.ones((k, k))); H, W = g.shape
    r.glow('strip', (.45, 1, .22), 3.0); r.box(10, 118, 90, 92, C - 7, C - 6, 'strip'); r.box(134, 240, 90, 92, C - 7, C - 6, 'strip')
    x0, z0 = 16, 22; allp = [hall(p) for p in pics]; r.screen('maze', x0, z0, 91, allp, (.42, 1, .26), 5, led=.45); r.screen('way', x0, z0, 90, [hall(path)], (1, .74, .22), 13, led=.45)
    way = hall(path)[::-1]; r.v[z0:z0 + H * k, 90, x0:x0 + W * k][way == 0] = 0
    r.mat('mazewall', (.20, .24, .16)); wall = hall(~g)[::-1] > 0
    for y in range(86, 92): r.v[z0:z0 + H * k, y, x0:x0 + W * k][wall] = r.m('mazewall')
    r.frame(x0 - 2, x0 + W * k + 2, 86, 93, z0 - 2, z0 + H * k + 2, 'mazewall', 2)
    # a search tree hung from the ceiling like a chandelier; looking for 42
    keys = [64, 31, 83, 17, 50, 72, 91, 8, 24, 42, 57, 68, 77, 88, 96]; r.glow('dim', (.45, 1, .30), 2.4); r.glow('num', (.70, 1, .62), 3.0); r.mat('cord', .16); pos = {}
    for i in range(15):
        d = int(np.log2(i + 1)); j = i + 1 - 2 ** d; x = 189 + int(((j + .5) / 2 ** d - .5) * 108); z = 70 - d * 14; pos[i] = (x, 52, z)
    route = [0, 1, 4, 9]
    for i in range(1, 15): p = pos[(i - 1) // 2]; hot = i in route; r.line(p, pos[i], f's{route.index(i)}' if hot and f's{route.index(i)}' in r.names else 'cord') if not hot else None
    for n_, i in enumerate(route): r.glow(f's{n_}', (1, .74, .22), 26, f's{n_}'); r.glow(f'e{n_}', (1, .74, .22), 8, f's{n_}')
    for n_, i in enumerate(route[1:], 1): r.line(pos[(i - 1) // 2], pos[i], f'e{n_}')
    r.box(189, 190, 52, 53, 70, C - 4, 'cord')
    for i, (x, y, z) in pos.items():
        bulb(r, x, y, z, f's{route.index(i)}' if i in route else 'dim', 2 if i in route else 1); a = facts.tiny(str(keys[i])); hh, ww = a.shape
        lx, lz = (x - ww // 2, z - 5) if i > 6 else (x + 5, z + 4)              # numbers sit beside a node, or under the last row
        for rr, cc in zip(*np.where(a)): r.box(lx + cc, lx + cc + 1, 50, 51, lz - rr, lz - rr + 1, 'num')
    r.person(134, 44, F); return r

def machine():
    r = shell(96, 94, eye=(125, 60)); F, C = r.F, r.C; pics, said = facts.listing(); r.glow('strip', GREEN, 3.4); r.box(10, 118, 90, 92, C - 7, C - 6, 'strip'); r.box(134, 240, 90, 92, C - 7, C - 6, 'strip')
    r.screen('code', 139, 20, 91, pics, (.35, 1, .55), 9, led=.55); r.frame(136, 242, 90, 93, 17, 83, 'black', 2)
    # the processor
    r.mat('pcb', (.02, .10, .06)); r.box(12, 114, 91, 93, 16, 84, 'pcb'); cx, cz = 62, 50; r.mat('pack', (.045, .05, .055), spec=.08, rough=.12); r.box(cx - 23, cx + 23, 84, 92, cz - 23, cz + 23, 'pack'); r.box(cx - 17, cx + 17, 82, 84, cz - 17, cz + 17, 'steel')
    r.glow('die', (.25, 1, .50), 13, led=.3); r.text('MIPS', cx, 81, cz - 5, 'die', align='c')
    names = [f't{k}' for k in range(5)]; [r.glow(n, (1, .70, .22), 26, n) for n in names]; r.glow('trace', (.95, .62, .20), .9); k = 0
    for side in range(4):
        for i in range(-20, 21, 4):
            hot = names[abs(i // 4 + side) % 5] if (i // 4 + side) % 2 == 0 else 'trace'
            if side < 2: a = cx + (23 if side else -26); r.box(a, a + 3, 87, 91, cz + i, cz + i + 1, 'gold'); e = 26 + abs(i) // 3; b = cx + (e if side else -e); far = 113 if side else 12; r.box(min(b, a), max(b, a), 90, 91, cz + i, cz + i + 1, 'trace'); z2 = int(cz + i * 1.35); r.line((b, 90, cz + i), (b + (6 if side else -6), 90, z2), 'trace'); r.box(min(b + (6 if side else -6), far), max(b + (6 if side else -6), far), 90, 91, z2, z2 + 1, hot)
            else: a = cz + (23 if side == 3 else -26); r.box(cx + i, cx + i + 1, 87, 91, a, a + 3, 'gold'); far = 84 if side == 3 else 16; r.box(cx + i, cx + i + 1, 90, 91, min(a, far), max(a, far), hot)
    # registers standing on the floor
    r.glow('bit', (.30, 1, .52), 11)
    for i in range(8):
        x = 24 + i * 10; r.box(x, x + 6, 26, 32, F, F + 11, 'black'); [r.box(x + 1 + q % 4, x + 2 + q % 4, 25, 26, F + 2 + q // 4 * 2, F + 3 + q // 4 * 2, 'bit') for q in range(16) if r.rng.random() < .5]
    r.person(133, 40, F); return r

def root():
    r = Room(150, 112, haze=.0030, eye=(125, 36), dist=230); F, C = 12, 104
    r.mat('wall', .30); r.mat('dark', .085); r.mat('black', .03); r.mat('floor', (.15, .16, .17), spec=.11, rough=.05); r.mat('steel', (.34, .36, .38), spec=.12, rough=.16); r.mat('trim', (.18, .19, .20)); r.rock(0, 112)
    r.box(5, 245, 0, 150, F, C, None); r.box(5, 245, 0, 150, F - 2, F, 'floor'); [r.box(5, 245, y, y + 4, C - 5, C, 'dark') for y in range(4, 150, 24)]
    r.glow('line', (.62, 1, .80), 3.6); r.box(124, 126, 0, 1, C, 112, 'line'); r.box(124, 126, 0, 131, C - 6, C - 5, 'line'); r.box(124, 126, 130, 131, F + 88, C - 5, 'line')
    r.glow('ledr', RED, 16); r.glow('ledw', (.6, .9, 1), 9); r.glow('ledx', RED, 26, 'blink')
    for i, y in enumerate(range(8, 128, 24)):
        for side in (0, 1):
            for lane in (0, 1):
                x0 = 12 + lane * 36; a, b = (x0, x0 + 20) if not side else (250 - x0 - 20, 250 - x0); top = F + 56 + (i * 7 + lane * 11) % 17; r.box(a, b, y, y + 14, F, top, 'black'); face = b if not side else a - 1
                for z in range(F + 3, top - 2, 3):
                    for q in range(y + 1, y + 13, 2):
                        if r.rng.random() < .13: r.box(face, face + 1, q, q + 1, z, z + 1, ('ledr', 'ledw', 'ledx')[r.rng.integers(3)])
                    for q in range(a + 2, b - 2, 3):
                        if i == 0 and r.rng.random() < .10: r.box(q, q + 1, y - 1, y, z, z + 1, ('ledr', 'ledw', 'ledx')[r.rng.integers(3)])
    y = 138; r.box(5, 245, y, 150, F, C, 'wall'); r.box(82, 168, y - 6, y, F, F + 84, 'trim'); r.box(88, 162, y - 7, 150, F, F + 78, None)
    r.box(88, 117, y - 2, y + 4, F, F + 78, 'steel'); r.box(133, 162, y - 2, y + 4, F, F + 78, 'steel'); [r.box(a, b, y - 3, y - 2, z, z + 1, 'dark') for z in range(F + 8, F + 74, 13) for a, b in ((90, 115), (135, 160))]
    r.glow('core', (1, .97, .92), 19, 'core'); r.box(88, 162, 148, 150, F, F + 78, 'core'); r.glow('strip', RED, 8); r.glow('bl', RED, 70, 'left'); r.glow('br', RED, 70, 'right'); r.glow('morse', AMBER, 60, 'morse')
    r.box(80, 82, y - 8, y - 6, F, F + 86, 'strip'); r.box(168, 170, y - 8, y - 6, F, F + 86, 'strip'); r.box(80, 170, y - 8, y - 6, F + 86, F + 88, 'strip')
    r.box(70, 74, y - 4, y, F + 64, F + 68, 'bl'); r.box(176, 180, y - 4, y, F + 64, F + 68, 'br'); r.box(175, 178, y - 3, y, F + 18, F + 21, 'morse')
    r.person(125, 54, F); return r

ROOMS = dict(street=street, ai=ai, systems=systems, algorithms=algorithms, machine=machine, root=root)
if __name__ == '__main__':
    w, spp = int(sys.argv[2]), int(sys.argv[3])
    for name in sys.argv[1].split(','):
        r = ROOMS[name](); a = r.render(name, w, spp); seq = [k for k in r.groups if '.' in k]; show = a.copy()
        for k in seq:                                              # a still shows the last picture of every screen
            stem, i = k.split('.'); last = max(int(q.split('.')[1]) for q in seq if q.startswith(stem + '.'))
            if int(i) != last: show[r.groups[k]] = 0
        np.save(OUT / f'{name}.npy', a.astype('f2')); (OUT / f'{name}.json').write_text(json.dumps(r.groups)); Image.fromarray((np.clip(develop(show.sum(0)), 0, 1) * 255).astype('u1')).save(OUT / f'{name}.png')
