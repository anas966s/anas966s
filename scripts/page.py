#!/usr/bin/env python3
"""Lays out the profile page: sets the words under every room and writes README.md.

To change any wording, edit WORDS and run
    pip install fonttools uharfbuzz brotli numpy opencv-python-headless
    npm pack @fontsource-variable/handjet @fontsource/ibm-plex-sans @fontsource/ibm-plex-sans-arabic   (unpack each one into scripts/fonts/)
    python3 scripts/page.py
The films of the rooms stay as they are, so nothing has to be rendered again.
"""
import argparse, base64, io
from pathlib import Path
from xml.sax.saxutils import escape
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from dots import dots

# ------------------------------------------------------------------ WORDS
RAW = 'https://raw.githubusercontent.com/anas966s/anas966s/main/assets/'
LINKS = [('linkedin', 'LinkedIn', 'https://www.linkedin.com/in/anas-shogdar-1a69bb435', '#7fb8ff'),
         ('x', 'X @anas966s', 'https://x.com/anas966s', '#d5dfda')]
WORDS = {
 'street': dict(color='#8ff5bd', en='Software engineering', ar='هندسة البرمجيات',
   en_body=['I study it at Umm Al-Qura University in Makkah. Under this street is what I’m learning, one floor at a time.',
            'At the Tuwaiq Club I’m on the Quality of Life committee, helped run the launch, and finished the programming and drones tracks of its Al-Qimmah camp. At the Computing Club I’m on the Scientific and Quality of Life committees.',
            'Off screen: drag racing and al-Mutanabbi’s poetry.'],
   ar_body=['أدرسها في جامعة أم القرى بمكة، وتحت هذا الشارع كل ما أتعلمه، طابقًا تحت طابق.',
            'في نادي طويق أنا عضو في لجنة جودة الحياة، وشاركت في تنظيم حفل التدشين، وأكملت مساري البرمجة والدرونز في معسكر مسار القمة. وفي نادي الحاسب أعمل في اللجنة العلمية ولجنة جودة الحياة.',
            'وخارج الشاشة: سباقات السرعة وشعر المتنبي.']),
 'ai': dict(color='#ff9ccb', en='Artificial intelligence', ar='الذكاء الاصطناعي',
   en_body=['Intro to AI at university, the AI specialization at KAUST Academy, generative AI with IBM\u00a0SkillsBuild, and Pathy\u00a0AI. My project FairCode\u00a0AI is about bias in algorithms.'],
   ar_body=['مقدمة في الذكاء الاصطناعي بالجامعة، وتخصص الذكاء الاصطناعي في أكاديمية كاوست، والذكاء التوليدي مع IBM\u00a0SkillsBuild، وPathy\u00a0AI. ومشروعي FairCode\u00a0AI عن التحيّز في الخوارزميات.'],
   en_note='On the wall: a network of 6,289 weights learning to write my name.', ar_note='على الجدار: شبكة من 6,289 وزنًا تتعلم كتابة اسمي.'),
 'systems': dict(color='#8be4ff', en='Building systems', ar='بناء الأنظمة',
   en_body=['My focus is backend and apps: Python, JavaScript from Hsoub Academy, Supabase and Git, on a base of requirements engineering and software engineering foundations. I’m also shaping an interactive bootcamp on risk management.'],
   ar_body=['تركيزي على الأنظمة الخلفية والتطبيقات: Python، وJavaScript من أكاديمية حسوب، وSupabase، وGit، فوق أساس من هندسة المتطلبات وأسس هندسة البرمجيات. وأطوّر فكرة معسكر تفاعلي في إدارة المخاطر.']),
 'algorithms': dict(color='#c3f58a', en='Algorithms', ar='الخوارزميات',
   en_body=['Data structures and algorithms, and the discrete structures under them.'],
   ar_body=['هياكل البيانات والخوارزميات، والهياكل المتقطعة التي تقوم عليها.'],
   en_note='Breadth-first search leaves this maze in 234 steps. The tree finds 42 in four.', ar_note='البحث بالعرض يخرج من المتاهة في 234 خطوة، والشجرة تصل إلى 42 في أربع.'),
 'machine': dict(color='#7df7ae', en='Machine code', ar='لغة الآلة',
   en_body=['MIPS assembly: registers, memory, system calls.'],
   ar_body=['لغة التجميع MIPS: مسجلات وذاكرة واستدعاءات نظام.'],
   en_note='These are the digits on the city’s roofs. Run them and they print my name.', ar_note='هذه الأرقام نفسها على أسطح المدينة. شغّلها تطبع اسمي.'),
 'root': dict(color='#ff9a86', en='Root', ar='الجذر',
   en_body=['To protect a system you have to know every floor of it. My goal is a master’s in cybersecurity, then work as a cybersecurity engineer.'],
   ar_body=['لتحمي نظامًا لا بد أن تعرفه طابقًا طابقًا. هدفي ماجستير في الأمن السيبراني، ثم العمل فيه مهندسًا.']),
}
ALT = {
 'film': 'A city at night seen from straight above. Every roof shows a digit of code and the bright ones spell ANAS SHOGDAR. The camera dives and flies through three gates: Backend, AI, Cybersecurity.',
 'street': 'A neon street: a rooftop sign with the name أنس شقدار, Umm Al-Qura University, the Tuwaiq Club, the Computing Club, a gym, and a red car at a drag strip start.',
 'ai': 'First floor down, artificial intelligence: a neural network lights up layer by layer while a wall of lamps learns to write أنس.',
 'systems': 'Second floor down, building systems: a work board, a robot arm stacking blocks, servers and a database.',
 'algorithms': 'Third floor down, algorithms: a maze being solved and a search tree looking for 42.',
 'machine': 'Fourth floor down, machine code: a MIPS processor and the five instruction program that prints Anas Shogdar.',
 'root': 'The last floor, root: a small figure in front of a huge gate that is starting to open.',
}
MORSE = 'STARS'                                         # what the amber lamp beside the gate keeps saying
SOURCE_NOTE = 'من يقرأ المصدر يعرف أكثر. أهلًا بك.'      # left in the README's source, in base64

# ------------------------------------------------------------------ SWITCHES: seconds on and off inside a loop
def seq(starts, end): return [[(a, b)] for a, b in zip(starts, list(starts[1:]) + [end])]
def morse(word, u=.21):
    code = dict(A='.-', B='-...', C='-.-.', D='-..', E='.', F='..-.', G='--.', H='....', I='..', J='.---', K='-.-', L='.-..', M='--', N='-.', O='---', P='.--.', Q='--.-', R='.-.', S='...', T='-', U='..-', V='...-', W='.--', X='-..-', Y='-.--', Z='--..'); t, on = 0, []
    for ch in word:
        for k in code[ch]: d = u if k == '.' else 3 * u; on.append((t, t + d)); t += d + u
        t += 2 * u
    return t + 6 * u, on
def switches():
    """for each room: how long its loop lasts, and for each group of lamps its spans, fade and state when nothing moves"""
    S = {}
    def add(room, T, **g): S[room] = (T, g)
    rep = lambda on, period, T: [(a + k * period, b + k * period) for k in range(round(T / period)) for a, b in on]
    named = lambda stem, spans, fade: {f'{stem}.{i}': (on, fade) for i, on in enumerate(spans)}
    add('street', 7, liftA=(rep([(0, .85)], 1.75, 7), .06), liftB=(rep([(.85, 1.75)], 1.75, 7), .06), go=([(2.1, 4.8)], .05), **{f'amb{i}': ([(.6 + i * .5, 1.1 + i * .5)], .05) for i in range(3)})
    add('ai', 15, **named('wall', seq([0, 1.3, 2.0, 2.7, 3.4, 4.2, 5.1, 6.1], 15), .2), **{f'n{i}': (rep([(a, b)], 2.5, 15), .17) for i, (a, b) in enumerate([(0, .55), (.4, .95), (.8, 1.35), (1.2, 2.0)])})
    add('systems', 12, **named('board', seq([0, 2, 4, 6, 8, 10], 12), .09), r0=(rep([(.1, .5), (.8, 1.0), (1.3, 1.8)], 2, 12), .05), r1=(rep([(0, .9), (1.2, 1.4), (1.8, 2.8)], 3, 12), .05), r2=(rep([(.2, .4), (.6, 1.3)], 1.5, 12), .05), r3=(rep([(.3, 1.3), (1.6, 1.8), (2.0, 2.3)], 2.4, 12), .05), **{f'p{i}': (rep([(.1 + i * .24, .5 + i * .24)], 2, 12), .1) for i in range(5)})
    add('algorithms', 12, **named('maze', seq([i * .45 for i in range(8)], 11.5), .08), **{'way.0': ([(3.9, 11.5)], .3)}, **{f's{i}': ([(.6 + i * .8, 11.3)], .12) for i in range(4)})
    add('machine', 11, **named('code', seq([0, 1, 2, 3, 4, 5], 11), .08), **{f't{i}': ([(s + i * .15, s + i * .15 + .32) for s in range(5)], .1) for i in range(5)})
    T, on = morse(MORSE, .25); add('root', T, morse=(on, .04), left=(rep([(0, .8)], T / 5, T), .3), right=(rep([(T / 10, T / 10 + .8)], T / 5, T), .3), blink=(rep([(0, .7), (1.0, 1.5)], T / 6, T), .05), core=('breathe', 2))
    return S

# ------------------------------------------------------------------ TYPE
class Face:
    n = 0
    def __init__(s, path):
        tt = TTFont(path); tt.flavor = None; b = io.BytesIO(); tt.save(b); s.tt = TTFont(io.BytesIO(b.getvalue())); s.upm = s.tt['head'].unitsPerEm; s.cmap = s.tt.getBestCmap(); s.gs = s.tt.getGlyphSet(); s.order = s.tt.getGlyphOrder(); s.hb = hb.Font(hb.Face(hb.Blob(b.getvalue()))); s.paths = {}; Face.n += 1; s.key = f'f{Face.n}'
    def path(s, gid):
        if gid not in s.paths: pen = SVGPathPen(s.gs, lambda v: ('%.0f' % v)); s.gs[s.order[gid]].draw(pen); s.paths[gid] = pen.getCommands()
        return s.paths[gid]
STYLE = {}
def load_fonts(folder):
    f = lambda pat: next(Path(folder).rglob(pat))
    STYLE.update(ar=[Face(f('ibm-plex-sans-arabic-arabic-400-normal.woff2')), Face(f('ibm-plex-sans-latin-400-normal.woff2'))], en=[Face(f('ibm-plex-sans-latin-400-normal.woff2')), Face(f('ibm-plex-sans-arabic-arabic-400-normal.woff2'))])

def directions(text, rtl):
    strong = ['ltr' if (c.isascii() and c.isalnum()) or '\u0660' <= c <= '\u0669' else 'rtl' if '\u0600' <= c <= '\u08ff' else None for c in text]; base = 'rtl' if rtl else 'ltr'; out = []
    for i, d in enumerate(strong):
        if d is None: p = next((x for x in reversed(strong[:i]) if x), base); q = next((x for x in strong[i + 1:] if x), base); d = p if p == q else base
        out.append(d)
    return out
def shape(text, style, size, rtl):
    text = text.replace('\u00a0', ' '); blocks = []
    for ch, d in zip(text, directions(text, rtl)):
        face = next((f for f in STYLE[style] if ord(ch) in f.cmap), STYLE[style][0])
        if not blocks or blocks[-1][0] != d: blocks.append([d, [[face, ch]]])
        elif blocks[-1][1][-1][0] is face: blocks[-1][1][-1][1] += ch
        else: blocks[-1][1].append([face, ch])
    x, out = 0., []
    for d, runs in (blocks[::-1] if rtl else blocks):
        for face, s in (runs[::-1] if d == 'rtl' else runs):
            b = hb.Buffer(); b.add_str(s); b.guess_segment_properties(); b.direction = d; hb.shape(face.hb, b, {}); k = size / face.upm
            for i, p in zip(b.glyph_infos, b.glyph_positions): out.append((face, i.codepoint, x + p.x_offset * k, p.y_offset * k)); x += p.x_advance * k
    return x, out
def wrap(text, style, size, width, rtl):
    lines, cur = [], ''
    for w in text.split(' '):
        c = f'{cur} {w}' if cur else w
        if cur and shape(c, style, size, rtl)[0] > width: lines.append(cur); cur = w
        else: cur = c
    return lines + [cur]
num = lambda v: ('%.2f' % v).rstrip('0').rstrip('.')

class Sheet:
    def __init__(s, w, label): s.w, s.label, s.out, s.glyphs, s.css, s.defs, s.k = w, label, [], {}, [], [], 0
    def text(s, x, y, text, style, size, fill, right=False):
        rtl = style.endswith('ar'); w, gl = shape(text, style, size, rtl); x0 = x - w if right else x; face, run = None, []
        def flush():
            if run: k = size / face.upm; s.out.append(f'<g fill="{fill}" transform="translate({num(x0)} {num(y)}) scale({k:.5f} {-k:.5f})">{"".join(run)}</g>'); run.clear()
        for f, g, gx, gy in gl:
            if not f.path(g): continue
            if f is not face: flush(); face = f
            key = f'{f.key}-{g}'; s.glyphs[key] = f.path(g); k = size / f.upm; run.append(f'<use href="#{key}" x="{gx / k:.0f}"' + (f' y="{gy / k:.0f}"' if gy else '') + '/>')
        flush(); return w
    def led(s, x, y, text, pitch, fill, right=False):
        """a line of text in lamps; y is the line the letters stand on"""
        a, base = dots(text); h, w = a.shape; x0 = x - w * pitch if right else x; d = []
        for r in range(h):
            c = 0
            while c < w:
                if a[r, c]:
                    e = c
                    while e < w and a[r, e]: e += 1
                    d.append(f'M{c} {r - base}h{e - c}'); c = e
                else: c += 1
        s.k += 1; glow = ''.join(f'<use href="#t{s.k}" stroke-width="{q}" stroke-linecap="round" opacity="{o}"/>' for q, o in ((6, .018), (5, .02), (4, .025), (3.1, .035), (2.3, .045), (1.6, .06))); s.defs.append(f'<path id="t{s.k}" transform="translate({num(x0)} {num(y + pitch / 2)}) scale({num(pitch)})" d="{"".join(d)}"/>')
        s.out.append(f'<g fill="none" stroke="{fill}">{glow}<use href="#t{s.k}" stroke-width=".86" stroke-dasharray=".86 .14"/></g>'); return w * pitch
    def block(s, x, y, paras, style, size, lead, width, fill, right=False, gap=.5):
        for i, p in enumerate(paras):
            for line in wrap(p, style, size, width, style.endswith('ar')): s.text(x, y, line, style, size, fill, right); y += lead
            y += lead * gap if i < len(paras) - 1 else 0
        return y
    def svg(s, h):
        g = ''.join(f'<path id="{k}" d="{d}"/>' for k, d in s.glyphs.items()); h = round(h); css = f'<style>{"".join(s.css)}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>' if s.css else ''
        return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {h}" width="{s.w}" height="{h}" role="img"><title>{escape(s.label)}</title>{css}<defs>{g}{"".join(s.defs)}</defs><rect width="{s.w}" height="{h}" fill="{INK}"/>{"".join(s.out)}</svg>'
INK, BEAM, BODY, NOTE = '#020303', '#eefff6', '#d3ddd8', '#8c9d95'

def beam(s, x, h, w, seed):
    """the line that drops through every floor, with a spark falling along it"""
    s.defs.append('<linearGradient id="halo"><stop offset="0" stop-color="#5cffa8" stop-opacity="0"/><stop offset=".5" stop-color="#7dffc0" stop-opacity=".17"/><stop offset="1" stop-color="#5cffa8" stop-opacity="0"/></linearGradient><linearGradient id="spark" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>')
    s.css.append(f'@keyframes fall{{0%{{transform:translateY(0)}}38%,100%{{transform:translateY({num(h + 110)}px)}}}}')
    s.out.append(f'<rect x="{num(x - 4 * w)}" width="{num(8 * w)}" height="{num(h)}" fill="url(#halo)"/><rect x="{num(x - w / 2)}" width="{num(w)}" height="{num(h)}" fill="{BEAM}"/><rect x="{num(x - w * .8)}" y="-110" width="{num(1.6 * w)}" height="110" rx="{num(w * .5)}" fill="url(#spark)" style="animation:fall 6s cubic-bezier(.5,0,.8,.6) {num(seed * .9)}s infinite backwards"/>')

def said(name): w = WORDS[name]; return plain(' '.join([w['en'] + '.'] + w['en_body'] + ([w['en_note']] if 'en_note' in w else [])))
def wide(name):
    s = Sheet(1000, said(name)); w = WORDS[name]; y = 52 if name != 'street' else 36; s.led(40, y, w['en'], 3.2, w['color']); s.led(960, y, w['ar'], 3.2, w['color'], True); a = b = y + 47
    a = s.block(40, a, w['en_body'], 'en', 19.6, 29, 416, BODY); b = s.block(960, b, w['ar_body'], 'ar', 21.5, 35.5, 416, BODY, True)
    if 'en_note' in w: a = s.block(40, a + 7, [w['en_note']], 'en', 17.4, 26, 416, NOTE); b = s.block(960, b + 7, [w['ar_note']], 'ar', 19, 31, 416, NOTE, True)
    H = round(max(a, b) + (18 if name != 'root' else 26))
    if name != 'root': words = s.out[:]; s.out = []; beam(s, 500, H, 8, list(WORDS).index(name)); s.out += words
    return s.svg(H)
def tall(name):
    s = Sheet(600, said(name)); w = WORDS[name]; y = 72; s.led(572, y, w['ar'], 3.6, w['color'], True); y = s.block(572, y + 58, w['ar_body'], 'ar', 27, 45, 544, BODY, True)
    if 'ar_note' in w: y = s.block(572, y + 8, [w['ar_note']], 'ar', 24, 40, 544, NOTE, True)
    y += 48; s.led(28, y, w['en'], 3.6, w['color']); y = s.block(28, y + 52, w['en_body'], 'en', 25, 37, 544, BODY)
    if 'en_note' in w: y = s.block(28, y + 8, [w['en_note']], 'en', 22.5, 34, 544, NOTE)
    return s.svg(y + 24)

def button(text, frame):
    s = Sheet(300, text); s.out.append(f'<rect x="3" y="3" width="294" height="66" fill="#04080c" stroke="{frame}" stroke-width="3"/>'); w = dots(text)[0].shape[1] * 3; s.led(150 - w / 2, 53, text, 3, '#e4f0ff'); return s.svg(72)

def moving(name, alt, still):
    """a film, its version for phones, and a still for people who turn motion off or browsers that cannot play it"""
    f = lambda kind, ext: f'{RAW}{name}-{kind}.{ext}'; phone = '(max-width: 600px)'; calm = '(prefers-reduced-motion: reduce)'
    return (f'<picture><source media="{calm} and {phone}" srcset="{f("tall", still)}"><source media="{calm}" srcset="{f("wide", still)}"><source media="{phone}" type="image/avif" srcset="{f("tall", "avif")}"><source media="{phone}" srcset="{f("tall", "webp")}">'
            f'<source type="image/avif" srcset="{f("wide", "avif")}"><img src="{f("wide", "webp")}" width="100%" align="top" alt="{escape(alt)}"></picture>')
def words(name): return f'<picture><source media="(max-width: 600px)" srcset="{RAW}{name}-words-tall.svg"><img src="{RAW}{name}-words-wide.svg" width="100%" align="top" alt="{escape(said(name))}"></picture>'

def plain(t): return t.replace('\u00a0', ' ')
def readme():
    b64 = base64.b64encode(SOURCE_NOTE.encode()).decode(); W = WORDS
    out = [f'<!-- {b64} -->', '<div dir="ltr">', '', '<br>'.join([moving('city', ALT['film'], 'jpg')] + [x for n in W for x in (moving(n, ALT[n], 'webp'), words(n))]), '', '</div>', '',
           '<p align="center">'] + [f'<a href="{url}"><img src="{RAW}{key}.svg" width="240" alt="{text}"></a>' for key, text, url, _ in LINKS] + ['</p>', '']
    out += ['<details>', '<summary>ثلاث رسائل مخفية في الصفحة / Three hidden messages</summary>', '',
            f'<p dir="rtl">١. المدينة من فوق مكتوبة بأرقام، والأرقام برنامج. <a href="{RAW}city-map.jpg">هذه خريطتها كاملة</a>.<br>٢. في آخر طابق مصباح بجانب البوابة لا يومض عبثًا.<br>٣. الثالثة لا تراها في الصفحة. اقرأ مصدرها.</p>', '',
            f'<p dir="ltr">1. From above, the city is written in digits, and the digits are a program. <a href="{RAW}city-map.jpg">Here is the full map</a>.<br>2. On the last floor, one lamp beside the gate isn’t blinking at random.<br>3. You can’t see the third one on the page. Read its source.</p>', '',
            '<details>', '<summary>الحل / Answers</summary>', '',
            '1. MIPS32, big endian: `24020004 3c041001 0000000c 2402000a 0000000c`, then the text `416e6173 2053686f 67646172`. It prints `Anas Shogdar`.',
            f'2. Morse code: `{MORSE}`, from the verse on the roof: settle for nothing below the stars.', f'3. The comment on the first line of `README.md`, in base64: «{SOURCE_NOTE}»', '', '</details>', '', '</details>', '']
    out += ['<details>', '<summary>نسخة نصية / Plain text</summary>', '', '### Anas Shogdar أنس شقدار', '']
    for n, w in W.items(): out += [f'#### {w["en"]}', ''] + [plain(p) + '\n' for p in w['en_body']]
    for n, w in W.items(): out += [f'<h4 dir="rtl">{w["ar"]}</h4>', ''] + [f'<p dir="rtl">{plain(p)}</p>\n' for p in w['ar_body']]
    out += ['The city and the rooms are drawn by two small programs in C and a few Python scripts. They are all in [`scripts/`](scripts).', '', '</details>', '']
    return '\n'.join(out)

if __name__ == '__main__':
    here = Path(__file__).resolve().parent; ap = argparse.ArgumentParser(); ap.add_argument('--fonts', default=here / 'fonts'); ap.add_argument('--out', default=here.parent); o = ap.parse_args()
    load_fonts(o.fonts); out = Path(o.out); (out / 'assets').mkdir(parents=True, exist_ok=True)
    for n in WORDS:
        for kind, f in (('wide', wide), ('tall', tall)): (out / 'assets' / f'{n}-words-{kind}.svg').write_text(f(n), encoding='utf-8')
    for key, text, _, frame in LINKS: (out / 'assets' / f'{key}.svg').write_text(button(text, frame), encoding='utf-8')
    (out / 'README.md').write_text(readme(), encoding='utf-8')
