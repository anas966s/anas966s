"""Builds the city whose street plan spells the name, flies a camera through it, and develops the frames.

    gcc -O3 -march=native -ffast-math -fno-finite-math-only -fopenmp city.c -o city -lm
    python3 film.py wide 1200x676      about 10 minutes on two cores
    python3 film.py tall 600x750
    python3 film.py map 3000x1690
"""
import io, struct, subprocess, sys
from pathlib import Path
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation, Slerp
from dots import led_font
from mips_check import WORDS

HERE = Path(__file__).resolve().parent; OUT = HERE / 'out'; ASSETS = HERE.parent / 'assets'
T, FPS, NSUB = 12.0, 24, 48
HEX = ''.join(WORDS)                                   # 72 digits: the whole program

# ------------------------------------------------------------ the name, one character per building
BIG = {
 'A': ['..#########..', '.###########.', '#############', '###.......###', '###.......###', '###.......###', '#############',
       '#############', '#############', '###.......###', '###.......###', '###.......###', '###.......###'],
 'N': ['####......###', '#####.....###', '######....###', '#######...###', '########..###', '###.####..###', '###..####.###',
       '###...#######', '###....######', '###.....#####', '###......####', '###.......###', '###.......###'],
 'S': ['..###########', '.############', '#############', '####.........', '####.........', '############.', '#############',
       '.############', '.........####', '.........####', '#############', '############.', '###########..']}
SMALL = {
 'S': ['.######', '#######', '##.....', '######.', '.######', '.....##', '#######', '######.'],
 'H': ['##...##', '##...##', '##...##', '#######', '#######', '##...##', '##...##', '##...##'],
 'O': ['.#####.', '#######', '##...##', '##...##', '##...##', '##...##', '#######', '.#####.'],
 'G': ['.######', '#######', '##.....', '##..###', '##..###', '##...##', '#######', '.######'],
 'D': ['######.', '#######', '##...##', '##...##', '##...##', '##...##', '#######', '######.'],
 'A': ['.#####.', '#######', '##...##', '##...##', '#######', '#######', '##...##', '##...##'],
 'R': ['######.', '#######', '##...##', '#######', '######.', '##.###.', '##..###', '##...##']}
NX, NY = 261, 181; OX, OY = -NX / 2, -NY / 2; CX, CY = NX // 2, NY // 2

def lamp_colors():
    return dict(backend=(.10, .72, 1.0), ai=(1.0, .16, .60), security=(1.0, .10, .06))

def font(sub, size, w=500): return ImageFont.truetype(io.BytesIO(led_font(sub, w)), size, layout_engine=ImageFont.Layout.RAQM)

def mips(a):
    out = [a.astype('f4')]
    while max(out[-1].shape[:2]) > 1:
        p = out[-1]; h, w = p.shape[:2]; out.append(cv2.resize(p, (max(w // 2, 1), max(h // 2, 1)), interpolation=cv2.INTER_AREA).reshape(max(h // 2, 1), max(w // 2, 1), -1).squeeze() if p.ndim == 2 else
                                                   cv2.resize(p, (max(w // 2, 1), max(h // 2, 1)), interpolation=cv2.INTER_AREA).reshape(max(h // 2, 1), max(w // 2, 1), 3))
    return out

def sign(ar, en, w=1024, h=384):
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
    size = 250
    while d.textlength(ar, font=font('arabic', size, 600), direction='rtl') > w * .92: size -= 6
    fa, fe = font('arabic', size, 600), font('latin', 138, 500)
    d.text((w / 2, 148), ar, font=fa, fill=255, anchor='mm', direction='rtl'); d.text((w / 2, 310), en, font=fe, fill=225, anchor='mm')
    a = np.asarray(im, 'f4') / 255; return np.repeat(a[..., None], 3, 2)

def small_sign(text, ar=False, w=512, h=192):
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
    d.text((w / 2, h / 2 - (6 if ar else 0)), text, font=font('arabic' if ar else 'latin', 150, 600), fill=255, anchor='mm', **({'direction': 'rtl'} if ar else {}))
    d.rectangle((6, 6, w - 7, h - 7), outline=200, width=8); a = np.asarray(im, 'f4') / 255; return np.repeat(a[..., None], 3, 2)

def build(path):
    rng = np.random.default_rng(7); n = (NY, NX)
    xs, ys = np.arange(NX) - CX, np.arange(NY) - CY; X, Y = np.meshgrid(xs, ys)
    name = np.zeros(n, bool)
    for text, table, x0, top, step in (('ANAS', BIG, -30, 12, 16), ('SHOGDAR', SMALL, -30, -5, 9)):
        for k, ch in enumerate(text):
            for r, line in enumerate(table[ch]):
                for c, on in enumerate(line):
                    if on == '#': name[CY + top - r, CX + x0 + k * step + c] = True
    street = (Y >= -4) & (Y <= -1)                                        # the avenue between the two lines
    street |= ((Y == 14) | (Y == 15) | (Y == -14) | (Y == -15)) | (np.isin(X, (-34, -33, 33, 34)))
    street |= np.isin(X, (-16, 0, 16)) & (Y > -5)
    street |= (X % 23 == 11) & (abs(X) > 36) | (Y % 17 == 8) & (abs(Y) > 18)
    street &= ~name
    smooth = cv2.GaussianBlur(rng.random(n).astype('f4'), (0, 0), 1.6); smooth = (smooth - smooth.min()) / np.ptp(smooth)
    h = .45 + 1.25 * rng.random(n) ** 1.7
    far = (abs(X) > 37) | (abs(Y) > 18); h = np.where(far, .6 + 3.6 * rng.random(n) ** 2.4 + 1.2 * smooth, h)
    h = np.where(name, 2.5 + 2.3 * smooth + 1.1 * rng.random(n), h)
    edge = ((Y == 0) | (Y == -5)) & ~name; h = np.where(edge, 1.2 + 1.5 * rng.random(n), h)
    h = np.where(street, 0, h).astype('f4')
    half = np.where(name, .425, .36 + .06 * rng.random(n)).astype('f4')
    kind = np.where(name, 1, np.where(rng.random(n) < .55, 2, 3)); kind = np.where(street, 0, kind).astype('u1')
    hue = np.where(rng.random(n) < .72, 0, rng.integers(0, 3, n)).astype('u1')
    # reading order: left to right, top to bottom, like a hex dump
    idx = (NY - 1 - (Y + CY)) * NX + (X + CX); glyph = np.array([int(c, 16) for c in HEX], 'u1')[idx % len(HEX)]
    rnd = rng.integers(0, 256, n).astype('u1')

    atlas = []; fl = font('latin', 78, 560)
    for g in '0123456789abcdef':
        im = Image.new('L', (256, 256)); ImageDraw.Draw(im).text((128, 128), g, font=font('latin', 330, 560), fill=255, anchor='mm')
        b = im.getbbox(); a = np.asarray(im, 'f4') / 255
        atlas.append(cv2.resize(a[8:248, 40:216], (64, 64), interpolation=cv2.INTER_AREA))
    atlas = np.stack(atlas)
    levels = [atlas]
    while levels[-1].shape[1] > 1: p = levels[-1]; levels.append(p.reshape(16, p.shape[1] // 2, 2, p.shape[2] // 2, 2).mean((2, 4)))

    C = lamp_colors(); texs, signs, boxes, lamps = [], [], [], []
    gates = [(-17, 'الأنظمة الخلفية', 'Backend', C['backend']), (3, 'الذكاء الاصطناعي', 'AI', C['ai']), (22, 'الأمن السيبراني', 'Cybersecurity', C['security'])]
    y0, y1, w = -4.15, -.85, .035
    for x, ar, en, c in gates:
        texs.append(sign(ar, en)); signs.append((x, y0 + .12, y1 - .12, 2.62, 3.78, len(texs) - 1, *c, 7.5))
        col = [v * 5.5 for v in c]
        for lo, hi in (((x - w, y0, 0), (x + w, y0 + 2 * w, 3.9)), ((x - w, y1 - 2 * w, 0), (x + w, y1, 3.9)), ((x - w, y0, 2.50), (x + w, y1, 2.50 + 2 * w)), ((x - w, y0, 3.86), (x + w, y1, 3.86 + 2 * w))):
            boxes.append((*lo, *hi, *col))
        lamps.append((x - .3, -2.5, 3.2, *c, 5.5)); lamps.append((x - .3, -2.5, .6, *c, 1.6))
    tools = [('Python', 0, -26, (1, .72, .16)), ('أم القرى', 1, -23, (.35, .9, 1)), ('Supabase', 0, -9.5, (.22, 1, .52)), ('مكة', 1, -6.5, (.95, .95, 1)), ('JavaScript', 0, 9.5, (1, .84, .20)), ('طويق', 1, 12.5, (.62, .36, 1)), ('MIPS', 0, 28, (1, .5, .14)), ('Git', 0, 31, (1, .36, .16))]
    for k, (text, ar, x, c) in enumerate(tools):
        texs.append(small_sign(text, bool(ar))); north = k % 2 == 0; z = 1.75 + .22 * (k % 3); wd = 1.02
        signs.append((x, *((-.62 - wd, -.62) if north else (-4.38, -4.38 + wd)), z, z + wd * .375, len(texs) - 1, *c, 5.0))
        lamps.append((x - .15, -1.0 if north else -4.0, z + .2, *c, .9))

    red, white, amber = (1, .07, .04), (1, .93, .80), (1, .60, .18); lanes = []
    def lane(y, d, col, speed, space=7.5, ln=2.6, axis=0):
        lanes.append((y, d, space, ln, round(speed * T / space), rng.random(), *col, axis))
    lane(-3.72, 1, red, 7.5); lane(-3.28, 1, red, 6, 9.5, 2.1); lane(-1.28, -1, white, 7.5, 8.5); lane(-1.72, -1, white, 6, 10.5, 2.0)
    for y in (14.8, -14.2): lane(y, 1, red, 5, 9, 1.4)
    for y in (14.2, -14.8): lane(y, -1, white, 5, 8, 1.4)
    for x in (-33.8, -16.2, -.2, 15.8, 33.2): lane(x, 1, white, 4.5, 8.5, 1.2, 1)
    for x in (-33.2, -15.8, .2, 16.2, 33.8): lane(x, -1, red, 4.5, 7.5, 1.2, 1)

    with open(path, 'wb') as f:
        f.write(np.array([NX, NY, OX, OY, T, len(texs), len(signs), len(boxes), len(lanes), len(lamps), y0 - .4, y1 + .4, 4.1, 0, 0, 0], 'f4').tobytes())
        for a in (h, half, kind, glyph, hue, rnd): f.write(a.tobytes())
        for l in levels: f.write(l.astype('f4').tobytes())
        for t in texs:
            m = mips(t); f.write(struct.pack('3i', t.shape[1], t.shape[0], len(m))); [f.write(x.astype('f4').tobytes()) for x in m]
        for s in signs: f.write(struct.pack('<5fi4f', *s))
        for b in boxes: f.write(struct.pack('<9f', *b))
        for l in lanes: f.write(struct.pack('<9fi', *l))
        for l in lamps: f.write(struct.pack('<7f', *l))
    return dict(h=h, name=name, street=street)

# ------------------------------------------------------------ the flight
def flight(t, portrait=False):
    """camera at time t (seconds, loops at T): position, right, up, forward, tan of half the horizontal view"""
    t = np.mod(np.atleast_1d(np.asarray(t, float)), T)
    wide = 38.4 if not portrait else 33.6
    k = lambda ts, vs: PchipInterpolator(ts, vs)(t)
    logW = k([0, 1.4, 2.5, 3.3, 4.2, 4.9, 8.3, 9.1, 10.1, 11.2, 12], np.log([wide, wide * .985, wide * .94, 21, 5.2, 3.1, 3.1, 7.5, 25, wide * .985, wide]))
    logh = k([0, 1.3, 2.4, 3.3, 4.2, 8.3, 9.4, 10.2, 11.4, 12], np.log([.05, .05, .42, .62, .80, .80, .74, .52, .05, .05]))
    s = k([0, 1.6, 2.5, 3.3, 4.0, 4.7, 8.2, 8.9, 9.8, 11.0, 12], [0, 0, .13, .52, .90, 1, 1, .86, .36, 0, 0])
    fx = k([0, 1.5, 2.5, 3.4, 4.3, 5.1, 8.0, 8.8, 9.8, 11.1, 12], [0, 0, -9, -28, -31, -22, 23.5, 30, 13, 0, 0])
    fy = k([0, 1.5, 3.4, 4.3, 5.7, 7.0, 8.2, 9.7, 11.0, 12], [0, 0, -2.0, -2.5, -2.75, -2.25, -2.5, -1.2, 0, 0])
    fz = k([0, 2.5, 4.3, 5.1, 6.4, 7.6, 8.7, 10, 12], [0, .5, 1.35, 1.25, 1.42, 1.25, 2.6, 1, 0])
    # columns are right, up, forward
    top = np.array([[1, 0, 0], [0, 1, 0], [0, 0, -1]]).T.astype(float); street = np.array([[0, -1, 0], [0, 0, 1], [1, 0, 0]]).T.astype(float)
    top[:, 2] *= -1; street[:, 2] *= -1                               # right, up, back is right handed
    rot = Slerp([0, 1], Rotation.from_matrix(np.stack([top, street])))(np.clip(s, 0, 1))
    roll = k([0, 2.8, 4.1, 5.2, 6.2, 7.2, 8.1, 9.2, 10.6, 12], [0, 0, -7, 3.2, -3, 3, -1, 6, 0, 0]); pitch = k([0, 3.8, 4.9, 6.5, 7.8, 8.8, 10, 12], [0, 0, 5.5, 6.5, 5.5, -4, 0, 0]); yaw = k([0, 4.1, 5.2, 6.4, 7.4, 8.6, 12], [0, 0, -2.4, 2.4, -1.5, 0, 0])
    rot = rot * Rotation.from_euler('yxz', np.stack([yaw, pitch, roll], 1), degrees=True)
    m = rot.as_matrix(); R, U, F = m[:, :, 0], m[:, :, 1], -m[:, :, 2]; h = np.exp(logh); D = np.exp(logW) / h
    P = np.stack([fx, fy, fz], 1) - F * D[:, None]
    if portrait: pass
    return P, R, U, F, h, t

def write_cams(path, frames, fps=FPS, shutter=.22, portrait=False):
    ts = (np.asarray(frames)[:, None] + (np.arange(NSUB) + .5) / NSUB * shutter) / fps
    P, R, U, F, h, t = flight(ts.ravel(), portrait); a = np.concatenate([P, R, U, F, h[:, None], t[:, None]], 1).astype('f4')
    Path(path).write_bytes(struct.pack('2i', len(frames), NSUB) + a.tobytes())

# ------------------------------------------------------------ grade
def grade(x, exposure=1.0):
    """HDR to display: lens bloom, soft shoulder, a little edge falloff"""
    H, W = x.shape[:2]; x = np.maximum(x, 0) * exposure; q = cv2.resize(np.minimum(x, 9), (W // 2, H // 2), interpolation=cv2.INTER_AREA); glow = np.zeros_like(q)
    k = W / 1200
    for s, a in ((2.0, .15), (6, .085), (16, .045)): glow += a * cv2.GaussianBlur(q, (0, 0), s * k)
    e = cv2.resize(q, (W // 8, H // 8), interpolation=cv2.INTER_AREA); glow += .028 * cv2.resize(cv2.GaussianBlur(e, (0, 0), 14 * k), (W // 2, H // 2))
    x = x * .86 + cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR)
    lum = x.max(2, keepdims=True); hot = np.clip((lum - 1.2) / 6, 0, 1); x = x * (1 - hot * .35) + lum * hot * .35    # saturated light clips to white
    x = np.maximum(x - .0035, 0); x = 1 - np.exp(-1.75 * x)
    g = x.mean(2, keepdims=True); x = np.clip(g + (x - g) * 1.12, 0, 1)
    yy, xx = np.mgrid[-1:1:H * 1j, -1:1:W * 1j]; x *= (1 - .20 * np.clip(xx ** 2 * .8 + yy ** 2 * .6, 0, 1.2))[..., None].astype('f4')
    return (np.clip(x, 0, 1) ** (1 / 1.95) * 255 + .5).astype('u1')

def render(cams, W, H, spp, first, count, scene=None):
    p = subprocess.Popen([str(HERE / 'city'), str(scene or OUT / 'scene.bin'), str(cams), str(W), str(H), str(spp), str(first), str(count)], stdout=subprocess.PIPE)
    n = W * H * 28; k = W / 1200 if W > H else H / 1200
    for _ in range(count):
        a = np.frombuffer(p.stdout.read(n), 'f4').reshape(H, W, 7); wet, cover = a[..., 3:6], a[..., 6]
        if cover.any():                                        # wet asphalt: smear the reflections, only over asphalt
            size = (int(5 * k) * 2 + 1, int(15 * k) * 2 + 1)
            b = lambda x: cv2.GaussianBlur(x, size, 1.7 * k, sigmaY=5.0 * k)
            wet = b(wet) / np.maximum(b(cover), 1e-3)[..., None] * cover[..., None]
        yield a[..., :3] + wet
    p.wait()

def glitch(im, amount, seed):
    """a torn video signal: colours slip apart, strips jump sideways, a few blocks drop out"""
    r = np.random.default_rng(seed); H, W = im.shape[:2]; k = max(W, H) / 1200; out = im.copy(); s = int(round(9 * k * amount))
    if s: out[:, s:, 0] = im[:, :-s, 0]; out[:, :-s, 2] = im[:, s:, 2]
    for _ in range(int(3 + 9 * amount)):
        h = int(r.integers(4, 46) * k); y = int(r.integers(0, H - h)); d = int(r.normal(0, 46) * k * amount); out[y:y + h] = np.roll(out[y:y + h], d, 1)
    tints = np.array([[255, 40, 150], [30, 220, 255], [255, 225, 40], [235, 255, 245]], 'f4')
    for _ in range(int(7 * amount)):
        h, w = int(r.integers(3, 14) * k), int(r.integers(30, 190) * k); y, x = int(r.integers(0, H - h)), int(r.integers(0, W - w)); out[y:y + h, x:x + w] = (out[y:y + h, x:x + w] * .25 + tints[r.integers(4)] * .75).astype('u1')
    return out
TEARS = {33: .55, 34: 1., 35: .8, 36: .3, 269: .3, 270: .9, 271: .5}                    # frame: how badly the signal tears

def shoot(name, W, H, spp=16):
    """render every frame once and keep a lossless master"""
    OUT.mkdir(exist_ok=True); scene, cams, tmp = OUT / f'{name}.scene', OUT / f'{name}.cams', OUT / f'{name}.tmp.mkv'; build(scene); N = int(T * FPS); write_cams(cams, range(N), portrait=H > W)
    ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', str(tmp)], stdin=subprocess.PIPE)
    for f in render(cams, W, H, spp, 0, N, scene): ff.stdin.write(grade(f).tobytes())
    ff.stdin.close()
    if ff.wait() == 0: tmp.rename(OUT / f'{name}.mkv')

def develop(name, crf=50, webp=(10, 720, 44)):
    """master to web: AVIF for current browsers, WebP for the rest, and a still for people who turn motion off"""
    p = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(OUT / f'{name}.mkv')], capture_output=True, text=True).stdout.strip(); W, H = map(int, p.split(',')); cut = OUT / f'{name}-cut.mkv'
    rd = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-i', str(OUT / f'{name}.mkv'), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    wr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264rgb', '-qp', '0', '-preset', 'ultrafast', str(cut)], stdin=subprocess.PIPE); n = 0
    while len(b := rd.stdout.read(W * H * 3)) == W * H * 3:
        f = np.frombuffer(b, 'u1').reshape(H, W, 3)
        if n == 6: Image.fromarray(f).save(ASSETS / f'city-{name}.jpg', quality=88, optimize=True, progressive=True)
        if n in TEARS: f = glitch(f, TEARS[n], 7 + n)
        wr.stdin.write(f.tobytes()); n += 1
    wr.stdin.close(); wr.wait(); fps, w, q = webp
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(cut), '-vf', 'scale=out_color_matrix=bt709:out_range=pc', '-c:v', 'libsvtav1', '-crf', str(crf), '-preset', '3', '-g', '72', '-pix_fmt', 'yuv420p10le', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-color_range', 'pc', '-svtav1-params', 'tune=0', '-loop', '0', '-f', 'avif', str(ASSETS / f'city-{name}.avif')], check=True)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', str(cut), '-vf', f'fps={fps},scale={w}:-2:flags=lanczos', '-c:v', 'libwebp_anim', '-quality', str(q), '-compression_level', '5', '-loop', '0', str(ASSETS / f'city-{name}.webp')], check=True)
    for e in ('avif', 'webp', 'jpg'): print(f'city-{name}.{e}', round((ASSETS / f'city-{name}.{e}').stat().st_size / 1e6, 2), 'MB', flush=True)

def street_map(W, H):
    """one large still from straight above, big enough to read the program off the roofs"""
    OUT.mkdir(exist_ok=True); build(OUT / 'map.scene'); write_cams(OUT / 'map.cams', [6]); f = next(render(OUT / 'map.cams', W, H, 16, 0, 1, OUT / 'map.scene')); Image.fromarray(grade(f)).save(ASSETS / 'city-map.jpg', quality=84, optimize=True, progressive=True)

if __name__ == '__main__':
    name, size = sys.argv[1], sys.argv[2]; W, H = map(int, size.split('x'))
    if name == 'map': street_map(W, H); sys.exit()
    if not (OUT / f'{name}.mkv').exists(): shoot(name, W, H)
    develop(name, *((50, (10, 720, 44)) if name == 'wide' else (49, (10, 440, 44))))
