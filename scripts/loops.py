"""Plays the switches: mixes the light of every lamp group over time and films each room as a short loop.

    python3 loops.py ai machine:tall
"""
import json, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from rooms import OUT
from page import switches, BEAM
ASSETS = Path(__file__).resolve().parent.parent / 'assets'; FPS = 12
DIM = {'wall.0': .16, 'wall.1': .6}                      # an untrained network lights half the wall, too bright to look at

def glow(x, k):
    """what the lens adds around bright lamps"""
    q = np.minimum(np.maximum(np.nan_to_num(x), 0), 12); return x * .9 + sum(a * cv2.GaussianBlur(q, (0, 0), s * k) for s, a in ((2.5, .10), (9, .05), (30, .028)))
def tone(x): m = x.max(2, keepdims=True); hot = np.clip((m - 1.5) / 9, 0, 1) * .5; return (1 - np.exp(-1.5 * (x * (1 - hot) + m * hot))) ** (1 / 2.05)

class Room:
    def __init__(s, name):
        a = np.load(OUT / f'{name}.npy', mmap_mode='r'); s.name = name; s.groups = json.loads((OUT / f'{name}.json').read_text()); s.H, s.W = a.shape[1:3]; k = s.W / 1400; s.light = [glow(np.asarray(x, 'f4'), k) for x in a]
        y = np.arange(s.H)[:, None, None] / s.W; ramp = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1)); s.keep = (ramp(y / (.05 if name == 'street' else .014)) * ramp((s.H / s.W - y) / .020)).astype('f4')
        s.T, s.sw = switches()[name]; s.dither = np.random.default_rng(1).triangular(-1, 0, 1, (s.H, s.W, 1)).astype('f4') * .8 / 255
        u = s.W / 1000; x = np.abs(np.arange(s.W) + .5 - s.W / 2) / u; halo = np.interp(x, (0, 32), (.17, 0))[None, :, None] * np.array([.49, 1, .75]); core = (x < 4)[None, :, None]; b = np.array([int(BEAM[i:i + 2], 16) / 255 for i in (1, 3, 5)]); line = np.where(core, b, halo).astype('f4').repeat(s.H, 0); s.beam = np.zeros((s.H, s.W, 3), 'f4'); s.mask = np.zeros((s.H, s.W, 1), 'f4')
        spans = ([] if name == 'street' else [(0, 20 if name != 'root' else 16)]) + ([] if name == 'root' else [(s.H / u - (44 if name == 'street' else 24), s.H / u)])
        for y0, y1 in spans: q = slice(int(round(y0 * u)), int(round(y1 * u))); s.beam[q] = line[q]; s.mask[q] = core[:1]
    def frame(s, t):
        x = s.light[0].copy()
        for g, i in s.groups.items():
            if i and (w := s.level(g, t)) > 0: x += w * s.light[i]
        v = tone(x) * s.keep; v = np.where(s.mask > 0, s.beam, 1 - (1 - v) * (1 - s.beam)); return np.clip(v + s.dither, 0, 1)
    def level(s, g, t):
        if g not in s.sw: return 1.
        on, fade, *_ = s.sw[g]
        if on == 'breathe': return .86 + .14 * np.cos(2 * np.pi * t / s.T * fade)
        v = 0.
        for a, b in on:
            f = min(fade, (b - a) / 2)
            for k in (-s.T, 0, s.T): v = max(v, min((t - a - k) / f + 1e-9, 1, (b + f + k - t) / f))
        return v * DIM.get(g, 1)

CROPS = {'street': [(0, 250, 0, 4)], 'root': [(54, 196, 2, 4)], 'ai': [(8, 112, 4, 5), (137, 241, 4, 5)], 'systems': [(5, 119, 4, 5), (132, 246, 4, 5)], 'algorithms': [(6, 118, 4, 5), (134, 246, 4, 5)], 'machine': [(8, 118, 4, 5), (133, 243, 4, 5)]}
def tall(name, v, width=640):
    """phones get the two halves of a room one above the other"""
    u = v.shape[1] / 250; out = []
    for i, (x0, x1, top, cut) in enumerate(CROPS[name]):
        p = v[int(top * u):int(v.shape[0] - cut * u), int(x0 * u):int(x1 * u)]; h = int(round(p.shape[0] * width / p.shape[1])); out += ([np.zeros((10, width, 3), 'f4')] if i else []) + [cv2.resize(p, (width, h), interpolation=cv2.INTER_AREA if p.shape[1] > width else cv2.INTER_CUBIC)]
    a = np.concatenate(out); return a[:a.shape[0] // 2 * 2]

def film(name, crf=34, sizes=('wide', 'tall'), bits=8, gop=48):
    r = Room(name); n = int(round(r.T * FPS)); pipes = {}
    for f in range(n):
        v = r.frame(f / FPS); pic = {'wide': v[:v.shape[0] // 2 * 2], 'tall': tall(name, v)}
        for k in sizes:
            b = (np.clip(pic[k], 0, 1) * 255 + .5).astype('u1'); H, W = b.shape[:2]
            if k not in pipes: pipes[k] = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=pc', '-c:v', 'libsvtav1', '-crf', str(crf), '-preset', '4', '-g', str(gop), '-pix_fmt', 'yuv420p10le' if bits == 10 else 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-color_range', 'pc', '-svtav1-params', 'tune=0', '-loop', '0', '-f', 'avif', str(ASSETS / f'{name}-{k}.avif')], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
            pipes[k].stdin.write(b.tobytes())
        if f == int(r.T * .8 * FPS):
            for k in sizes: Image.fromarray((np.clip(pic[k], 0, 1) * 255 + .5).astype('u1')).save(ASSETS / f'{name}-{k}.webp', quality=88, method=6)
    for p in pipes.values(): p.stdin.close(); p.wait()
    print(name, n, 'frames', {k: [round((ASSETS / f'{name}-{k}.{e}').stat().st_size / 1024) for e in ('avif', 'webp')] for k in sizes}, 'KB', flush=True)

if __name__ == '__main__':
    for n in sys.argv[1:]: n, _, only = n.partition(':'); film(n, sizes=(only,) if only else ('wide', 'tall'))
