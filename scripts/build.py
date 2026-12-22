#!/usr/bin/env python3
"""Draws the profile page: an astrolabe for Makkah and the manuscript leaves under it.

To change any wording, edit the TEXT section and rebuild:
    pip install fonttools uharfbuzz brotli
    npm pack @fontsource/amiri @fontsource/aref-ruqaa @fontsource/eb-garamond
    (unpack each .tgz into its own folder)
    python3 scripts/build.py --fonts <that folder> --out .
"""
import argparse, io, math, random
from pathlib import Path
from xml.sax.saxutils import escape
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

# ------------------------------------------------------------------ TEXT
RAW = 'https://raw.githubusercontent.com/anas966s/anas966s/main/assets/'
LINKS = [('linkedin', 'LinkedIn', 'https://www.linkedin.com/in/anas-shogdar-1a69bb435'),
         ('x', 'X · @anas_shogdar', 'https://x.com/anas_shogdar')]
NAME_AR, NAME_EN = 'أنس شقدار', 'ANAS SHOGDAR'
ROLE_AR = 'طالب هندسة برمجيات بجامعة أم القرى'
ROLE_EN = ['Software Engineering student', 'Umm Al-Qura University, Makkah']
VERSE = ['إذا غامَرْتَ في شَرَفٍ مَرُومِ', 'فلا تَقْنَعْ بما دونَ النُّجومِ']
POET = 'أبو الطيب المتنبي'
VERSE_EN = ['Set out for a glory worth wanting,', 'and settle for nothing below the stars.']
CAP_AR = 'أسطرلاب لعرض مكة، وسماؤها مساء ١٣ رجب ١٤٤٨'
CAP_EN = ['Computed for Makkah, 21.42° N', 'the sky at 10:54 pm, 22 December 2026']

CHAPTERS = [
 dict(num='ا', ar_title='في طلب العلم', en_title='On seeking knowledge',
      ar=['أدرس هندسة البرمجيات في جامعة أم القرى منذ سبتمبر ٢٠٢٥، ومن مقرراتي: هياكل البيانات والخوارزميات، وهندسة المتطلبات، وأسس هندسة البرمجيات، ومقدمة في الذكاء الاصطناعي، والهياكل المتقطعة.',
          'وأستزيد من خارج الجامعة: أكاديمية كاوست، وPathy\u00a0AI، وIBM\u00a0SkillsBuild، وأكاديمية حسوب.'],
      en=['Software Engineering at Umm Al-Qura University since September 2025: data structures and algorithms, requirements engineering, software engineering foundations, intro to AI and discrete structures.',
          'Beyond class: KAUST\u00a0Academy (AI), Pathy\u00a0AI, IBM\u00a0SkillsBuild (generative AI) and Hsoub\u00a0Academy (JavaScript).'],
      note='يرفع الحديد خمسة أيام في الأسبوع'),
 dict(num='ب', ar_title='في الصنعة', en_title='On the craft',
      ar=['FairCode\u00a0AI: مشروع تفكير تصميمي لكشف التحيّز في خوارزميات الذكاء الاصطناعي.',
          'ومعسكر تفاعلي في إدارة المخاطر، ما زلت أبني فكرته.'],
      en=['FairCode\u00a0AI, a design thinking project on detecting bias in AI algorithms.',
          'An interactive risk-management bootcamp, still taking shape.'],
      tools=['Python', 'JavaScript', 'MIPS Assembly', 'Supabase', 'Git', 'VS Code'],
      note='وله في السيارات وسباقات السرعة هوى'),
 dict(num='ج', ar_title='في الصحبة', en_title='On good company',
      ar=['شاركت في تنظيم حفل انطلاق نادي طويق بالجامعة، وأتممت في معسكر القمة مسارَي البرمجة والتطوير، والطائرات المسيّرة.',
          'وفي نادي الحاسب أعمل مع اللجنة العلمية ولجنة جودة الحياة.'],
      en=['Helped organise the Tuwaiq Club launch at UQU, and completed both the Programming & Development and the Drones tracks of Al-Qimmah Camp.',
          'In the Computing Club: the Scientific and Quality of Life committees.'],
      note='وإذا خلا بنفسه قرأ المتنبي'),
 dict(num='د', ar_title='في المطلب', en_title='On the quest',
      ar=['مطلبي إتقان تطوير الأنظمة الخلفية، والأمن السيبراني، والذكاء الاصطناعي.',
          'ثم ماجستير في الأمن السيبراني، فالعمل مهندسًا فيه.'],
      en=['To master backend development, cybersecurity and artificial intelligence.',
          'Then a Master’s in Cybersecurity, and the work of a cybersecurity engineer.'],
      note='هِمّةٌ لا تقف دون النجوم'),
]

CIPHER_TITLE = ('المُعَمَّى', 'A cipher, after al-Kindi')
CIPHER_AR = 'في القرن التاسع كتب الكندي أقدم ما وصلنا في استخراج المعمّى. فاستخرج هذا:'
CIPHER_EN = 'In the ninth century al-Kindi wrote the oldest surviving guide to breaking ciphers. Break this one.'
PLAIN_AR, PLAIN_EN, SHIFT = 'اهلا بك في بيت الحكمه', 'WELCOME TO THE HOUSE OF WISDOM', 3
HIJAI = 'ابتثجحخدذرزسشصضطظعغفقكلمنهوي'
ABC = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
def shift(s, alphabet, k):
    return ''.join(alphabet[(alphabet.index(c) + k) % len(alphabet)] if c in alphabet else c for c in s)

COLOPHON = ['تمّت هذه الصحيفة بمكة المكرمة، والسماء المرسومة في صدرها',
            'هي سماؤها يوم كتابتها، الثالثَ عشرَ من رجب',
            'سنةَ ثمانٍ وأربعين وأربعمئة',
            'وألفٍ للهجرة']
COLOPHON_EN = 'Finished in Makkah, 22 December 2026'

# ------------------------------------------------------------------ SKY (apparent RA, Dec in degrees, 22 Dec 2026)
PHI, OBL, THETA0 = 21.4225, 23.44, 69.712        # latitude, obliquity, local sidereal time at 22:54
SUN_LON, MOON = 270.6, (71.376, 27.126)
STARS = [('الدبران', 69.376, 16.564), ('رجل الجبار', 78.967, -8.171), ('منكب الجوزاء', 89.167, 7.412),
         ('العيّوق', 79.683, 46.025), ('الشعرى اليمانية', 101.592, -16.753), ('الشعرى الشامية', 115.186, 5.155),
         ('الفرد', 142.234, -8.776), ('قلب الأسد', 152.457, 11.833), ('ظهر الدب', 166.352, 61.599),
         ('السماك الأعزل', 201.655, -11.302), ('السماك الرامح', 214.223, 19.039), ('الفكّة', 233.955, 26.622),
         ('النسر الواقع', 279.457, 38.809), ('النسر الطائر', 298.022, 8.941), ('ذنب الدجاجة', 310.582, 45.38),
         ('سرة الفرس', 2.449, 29.243), ('رأس الغول', 47.491, 41.062)]
ZODIAC = ['الحمل', 'الثور', 'الجوزاء', 'السرطان', 'الأسد', 'السنبلة', 'الميزان', 'العقرب', 'القوس', 'الجدي', 'الدلو', 'الحوت']

THEMES = {
 'night': dict(bg='#090e1f', glow='#1b2a58', ink='#efe6cf', soft='#cfc5a9', muted='#aaa184', gold='#d5b065',
               goldhi='#f4dc9c', rubric='#ea8566', plate='#0c1330', sky='#1a2a5e', line='#d5b065', engrave='#2b1f09',
               brass=('#7a5c29', '#c49d52', '#f3da98', '#b28b43', '#6a4f23'), star='#fffaf0', label='#f3e9cd', shadow='#000000'),
 'vellum': dict(bg='#f4ebd5', glow='#fdf9ee', ink='#2f2416', soft='#4b3c27', muted='#786749', gold='#8c6719',
               goldhi='#7d5a12', rubric='#9c2b1d', plate='#e4d3aa', sky='#fbf4e0', line='#6e531c', engrave='#35260c',
               brass=('#a07b33', '#d3ae5f', '#f7e3a8', '#c5a04e', '#8a6a2a'), star='#1f3f78', label='#2f2416', shadow='#4a3510'),
}

# ------------------------------------------------------------------ TYPE
class Face:
    count = 0
    def __init__(self, path):
        tt = TTFont(path); tt.flavor = None
        buf = io.BytesIO(); tt.save(buf); data = buf.getvalue()
        self.tt = TTFont(io.BytesIO(data)); self.upm = self.tt['head'].unitsPerEm
        self.cmap = self.tt.getBestCmap(); self.gs = self.tt.getGlyphSet(); self.order = self.tt.getGlyphOrder()
        self.hb = hb.Font(hb.Face(hb.Blob(data))); self.paths = {}
        Face.count += 1; self.key = 'f%d' % Face.count
    def path(self, gid):
        if gid not in self.paths:
            pen = SVGPathPen(self.gs, lambda v: ('%.1f' % v).rstrip('0').rstrip('.'))
            self.gs[self.order[gid]].draw(pen); self.paths[gid] = pen.getCommands()
        return self.paths[gid]

STYLES = {}
def load_fonts(folder):
    def f(name): return Face(next(Path(folder).rglob(name + '.woff2')))
    ar, arb, lat, ruq, ruql = (f('amiri-arabic-400-normal'), f('amiri-arabic-700-normal'), f('amiri-latin-400-normal'),
                               f('aref-ruqaa-arabic-700-normal'), f('aref-ruqaa-latin-700-normal'))
    en, eni, enb = f('eb-garamond-latin-500-normal'), f('eb-garamond-latin-500-italic'), f('eb-garamond-latin-600-normal')
    STYLES.update(ar=[ar, lat], arb=[arb, lat], name=[ruq, ruql], en=[en, ar], eni=[eni, ar], enb=[enb, ar])

def directions(text, rtl):
    strong = []
    for ch in text:
        if (ch.isascii() and ch.isalnum()) or '\u0660' <= ch <= '\u0669': strong.append('ltr')
        elif '\u0600' <= ch <= '\u08ff' and ch not in '\u066b\u066c': strong.append('rtl')
        else: strong.append(None)
    base = 'rtl' if rtl else 'ltr'
    out = []
    for i, s in enumerate(strong):
        if s is None:
            prev = next((x for x in reversed(strong[:i]) if x), base)
            nxt = next((x for x in strong[i + 1:] if x), base)
            s = prev if prev == nxt else base
        out.append(s)
    return out

def layout(text, style, size, rtl, track=0):
    faces = STYLES[style]; text = text.replace('\u00a0', ' ')
    blocks = []
    for ch, d in zip(text, directions(text, rtl)):
        face = next((f for f in faces if ord(ch) in f.cmap), faces[0])
        if not blocks or blocks[-1][0] != d: blocks.append([d, [[face, ch]]])
        elif blocks[-1][1][-1][0] is face: blocks[-1][1][-1][1] += ch
        else: blocks[-1][1].append([face, ch])
    x, glyphs = 0.0, []
    for d, runs in (blocks[::-1] if rtl else blocks):
        for face, s in (runs[::-1] if d == 'rtl' else runs):
            buf = hb.Buffer(); buf.add_str(s); buf.guess_segment_properties(); buf.direction = d
            hb.shape(face.hb, buf, {})
            k = size / face.upm
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
                glyphs.append((face, info.codepoint, x + pos.x_offset * k, pos.y_offset * k))
                x += pos.x_advance * k + track
    return x - (track if glyphs else 0), glyphs

def wrap(text, style, size, maxw, rtl):
    lines, cur = [], ''
    for word in text.split(' '):
        cand = (cur + ' ' + word) if cur else word
        if cur and layout(cand, style, size, rtl)[0] > maxw: lines.append(cur); cur = word
        else: cur = cand
    return lines + [cur]

def n(v): return ('%.2f' % v).rstrip('0').rstrip('.')

CSS = ('.draw{animation:draw 2.2s cubic-bezier(.55,0,.25,1) backwards}'
       '@keyframes draw{from{stroke-dasharray:1;stroke-dashoffset:1}to{stroke-dasharray:1;stroke-dashoffset:0}}'
       '.fade{animation:fade 1.6s ease backwards}@keyframes fade{from{opacity:0}}'
       '.turn{animation:turn 2.8s cubic-bezier(.15,.75,.1,1) backwards}@keyframes turn{from{opacity:0;transform:rotate(-90deg)}}'
       '.write{animation:write 1.9s cubic-bezier(.45,0,.3,1) backwards;transform-box:fill-box;transform-origin:100% 50%}'
       '@keyframes write{from{transform:scaleX(0)}}'
       '.tw{animation:tw 4.5s ease-in-out infinite}@keyframes tw{50%{opacity:.35}}'
       '@media (prefers-reduced-motion:reduce){*{animation:none!important}}')

class Canvas:
    def __init__(self, w, h, theme, label):
        self.w, self.h, self.t, self.label = w, h, THEMES[theme], label
        self.theme, self.defs, self.glyphs, self.out, self.ids = theme, [], {}, [], 0
    def add(self, s): self.out.append(s)
    def markup(self, x, y, text, style, size, fill, anchor='start', rtl=None, track=0, maxw=None, halo=None):
        if rtl is None: rtl = style in ('ar', 'arb', 'name')
        w, glyphs = layout(text, style, size, rtl, track)
        if maxw and w > maxw:
            size *= maxw / w; track *= maxw / w; w, glyphs = layout(text, style, size, rtl, track)
        x0 = x - {'start': 0, 'middle': w / 2, 'end': w}[anchor]
        out, face, run = [f'<g fill="{fill}">'], None, []
        def flush():
            if run:
                k = size / face.upm
                edge = f' stroke="{halo}" stroke-width="{n(3.2 / k)}" stroke-linejoin="round" paint-order="stroke"' if halo else ''
                out.append(f'<g transform="translate({n(x0)} {n(y)}) scale({k:.5f} {-k:.5f})"{edge}>' + ''.join(run) + '</g>')
                run.clear()
        for f, gid, gx, gy in glyphs:
            if not f.path(gid): continue
            if f is not face: flush(); face = f
            key = f'{f.key}-{gid}'; self.glyphs[key] = f.path(gid); k = size / f.upm
            run.append(f'<use href="#{key}" x="{n(gx / k)}"' + (f' y="{n(gy / k)}"' if gy else '') + '/>')
        flush(); out.append('</g>')
        return ''.join(out)
    def text(self, *a, **kw): self.add(self.markup(*a, **kw))
    def written(self, delay, box, inner):
        """Reveal something from right to left, the way Arabic is written."""
        self.ids += 1; cid = f'w{self.ids}'; x, y, w, h = box
        self.defs.append(f'<clipPath id="{cid}"><rect class="write" style="animation-delay:{delay}s" x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>')
        self.add(f'<g clip-path="url(#{cid})">{inner}</g>')
    def svg(self):
        glyphs = ''.join(f'<path id="{k}" d="{d}"/>' for k, d in self.glyphs.items())
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" height="{self.h}" role="img">'
                f'<title>{escape(self.label)}</title><style>{CSS}</style><defs>{glyphs}{"".join(self.defs)}</defs>{"".join(self.out)}</svg>')

# ------------------------------------------------------------------ ORNAMENT
def khatam(x, y, R, rot=0):
    pts = []
    for k in range(16):
        a = math.radians(k * 22.5 + rot); r = R if k % 2 == 0 else R * 0.7654
        pts.append(f'{n(x + r * math.sin(a))},{n(y - r * math.cos(a))}')
    return 'M' + 'L'.join(pts) + 'Z'

def circle_path(x, y, r):
    return f'M{n(x)},{n(y - r)}A{n(r)},{n(r)} 0 1 1 {n(x)},{n(y + r)}A{n(r)},{n(r)} 0 1 1 {n(x)},{n(y - r)}Z'

def rule(cv, x1, x2, y, delay=0):
    t = cv.t; m = (x1 + x2) / 2
    cv.add(f'<path d="M{x1},{y}H{m - 16}M{m + 16},{y}H{x2}" stroke="{t["gold"]}" stroke-width="1" opacity=".65"/>'
           f'<path d="{khatam(m, y, 9)}" fill="none" stroke="{t["gold"]}" stroke-width="1.3"/><circle cx="{m}" cy="{y}" r="2.4" fill="{t["rubric"]}"/>'
           f'<circle cx="{x1}" cy="{y}" r="2" fill="{t["gold"]}"/><circle cx="{x2}" cy="{y}" r="2" fill="{t["gold"]}"/>')

def page(cv, stars=0, seed=1, clear=()):
    t = cv.t; W, H = cv.w, cv.h
    cv.add(f'<rect width="{W}" height="{H}" rx="14" fill="{t["bg"]}"/>')
    if cv.theme == 'night' and stars:
        rnd = random.Random(seed)
        for i in range(stars):
            x, y, r = rnd.uniform(24, W - 24), rnd.uniform(24, H - 24), rnd.choice([.6, .7, .9, 1.3])
            if any(x1 < x < x2 and y1 < y < y2 for x1, y1, x2, y2 in clear): continue
            tw = f' class="tw" style="animation-delay:-{rnd.random() * 4.5:.1f}s"' if i % 6 == 0 else ''
            cv.add(f'<circle cx="{n(x)}" cy="{n(y)}" r="{r}" fill="#dfe6ff" opacity="{rnd.uniform(.18, .6):.2f}"{tw}/>')
    cv.add(f'<rect x="9" y="9" width="{W - 18}" height="{H - 18}" rx="8" fill="none" stroke="{t["gold"]}" stroke-width="1.6"/>'
           f'<rect x="15" y="15" width="{W - 30}" height="{H - 30}" rx="4" fill="none" stroke="{t["gold"]}" stroke-width=".6" opacity=".6"/>')
    for x in (15, W - 15):
        for y in (15, H - 15):
            cv.add(f'<path d="{khatam(x, y, 9)}" fill="{t["bg"]}" stroke="{t["gold"]}" stroke-width="1.3"/>')

# ------------------------------------------------------------------ THE ASTROLABE
def abjad(v):
    return ['', 'ق', 'ر', 'ش'][v // 100] + ['', 'ي', 'ك', 'ل', 'م', 'ن', 'س', 'ع', 'ف', 'ص'][v % 100 // 10] + ['', 'ا', 'ب', 'ج', 'د', 'ه', 'و', 'ز', 'ح', 'ط'][v % 10]

def astrolabe(cv, cx, cy, Ro):
    t = cv.t; night = cv.theme == 'night'
    Ri = Ro * 0.855
    Req = Ri / math.tan(math.radians((90 + OBL) / 2))
    r_of = lambda dec: Req * math.tan(math.radians(90 - dec) / 2)
    def pt(H, r):
        a = math.radians(H); return cx + r * math.sin(a), cy - r * math.cos(a)
    P = lambda p: f'{n(p[0])},{n(p[1])}'
    phi = math.radians(PHI)
    hz_y, hz_r = cy - Req / math.tan(phi), Req / math.sin(phi)
    stops = ''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in zip((0, .3, .5, .72, 1), t['brass']))
    cv.defs.append(f'<linearGradient id="brass" gradientUnits="userSpaceOnUse" x1="{n(cx - Ro)}" y1="{n(cy - Ro)}" x2="{n(cx + Ro)}" y2="{n(cy + Ro)}">{stops}</linearGradient>'
                   f'<radialGradient id="halo"><stop offset="0" stop-color="{t["glow"]}" stop-opacity="1"/><stop offset="1" stop-color="{t["glow"]}" stop-opacity="0"/></radialGradient>'
                   f'<radialGradient id="shine"><stop offset="0" stop-color="{t["star"]}" stop-opacity=".9"/><stop offset="1" stop-color="{t["star"]}" stop-opacity="0"/></radialGradient>'
                   f'<clipPath id="plate"><circle cx="{cx}" cy="{cy}" r="{n(Ri)}"/></clipPath>'
                   f'<clipPath id="horizon"><circle cx="{cx}" cy="{n(hz_y)}" r="{n(hz_r)}"/></clipPath>')
    cv.add(f'<circle cx="{cx}" cy="{cy}" r="{n(Ro * 1.34)}" fill="url(#halo)"/>')

    # throne, shackle and ring
    def q(x, y): return f'{n(cx + x * Ro)},{n(cy - Ro + y * Ro)}'
    half = [((-.40, .035), (-.36, .025), (-.33, -.005)), ((-.355, -.07), (-.27, -.10), (-.23, -.06)),
            ((-.215, -.14), (-.125, -.15), (-.10, -.098)), ((-.065, -.135), (-.02, -.155), (0, -.205))]
    d = 'M' + q(-.46, .112) + ''.join('C' + ' '.join(q(*p) for p in seg) for seg in half)
    pts = [(-.46, .112)] + [seg[2] for seg in half]
    for i in range(len(half) - 1, -1, -1):
        c1, c2, _ = half[i]; end = pts[i]
        d += 'C' + ' '.join([q(-c2[0], c2[1]), q(-c1[0], c1[1]), q(-end[0], end[1])])
    d += f'A{n(Ro)},{n(Ro)} 0 0 0 {q(-.46, .112)}Z'
    g = f'<g class="fade" style="animation-delay:.5s">'
    g += f'<circle cx="{cx}" cy="{n(cy - Ro * 1.305)}" r="{n(Ro * .062)}" fill="none" stroke="url(#brass)" stroke-width="{n(Ro * .024)}"/>'
    g += f'<ellipse cx="{cx}" cy="{n(cy - Ro * 1.222)}" rx="{n(Ro * .022)}" ry="{n(Ro * .045)}" fill="none" stroke="url(#brass)" stroke-width="{n(Ro * .018)}"/>'
    g += f'<path d="{d}" fill="url(#brass)" stroke="{t["engrave"]}" stroke-width="1"/>'
    for sx in (-.2, .2):
        g += f'<circle cx="{n(cx + sx * Ro)}" cy="{n(cy - Ro * 1.022)}" r="{n(Ro * .022)}" fill="{t["bg"]}" stroke="{t["engrave"]}"/>'
    g += f'<path d="{khatam(cx, cy - Ro * 1.075, Ro * .052)}" fill="{t["bg"]}" stroke="{t["engrave"]}" stroke-width="1"/>'
    g += f'<circle cx="{cx}" cy="{n(cy - Ro * 1.075)}" r="{n(Ro * .016)}" fill="url(#brass)"/></g>'
    cv.add(g)

    # limb: 360 degrees, numbered in abjad letters as the old makers did
    limb = f'<g class="turn" style="transform-origin:{cx}px {cy}px">'
    limb += f'<circle cx="{cx}" cy="{cy}" r="{n(Ro)}" fill="url(#brass)" stroke="{t["engrave"]}" stroke-width="1.4"/>'
    for rr in (Ro * .975, Ri + (Ro - Ri) * .34, Ri):
        limb += f'<circle cx="{cx}" cy="{cy}" r="{n(rr)}" fill="none" stroke="{t["engrave"]}" stroke-width=".9"/>'
    small = ''.join('M' + P(pt(a, Ri)) + 'L' + P(pt(a, Ri + (Ro - Ri) * .2)) for a in range(360) if a % 5)
    big = ''.join('M' + P(pt(a, Ri)) + 'L' + P(pt(a, Ri + (Ro - Ri) * .34)) for a in range(0, 360, 5))
    limb += f'<path d="{small}" stroke="{t["engrave"]}" stroke-width=".55"/><path d="{big}" stroke="{t["engrave"]}" stroke-width="1.1"/>'
    for a in range(15, 361, 15):
        rr = Ri + (Ro - Ri) * .62
        limb += f'<g transform="rotate({a} {cx} {cy})">' + cv.markup(cx, cy - rr + Ro * .022, abjad(a), 'arb', Ro * .062, t['engrave'], 'middle') + '</g>'
    cv.add(limb + '</g>')

    # plate for the latitude of Makkah
    cv.add(f'<circle cx="{cx}" cy="{cy}" r="{n(Ri)}" fill="{t["plate"]}"/>'
           f'<g clip-path="url(#plate)"><circle class="fade" style="animation-delay:1s" cx="{cx}" cy="{n(hz_y)}" r="{n(hz_r)}" fill="{t["sky"]}"/></g>')
    def line(d, op, w, delay):
        return f'<path class="draw" style="animation-delay:{delay:.2f}s" pathLength="1" d="{d}" fill="none" stroke="{t["line"]}" stroke-opacity="{op}" stroke-width="{w}"/>'
    g = '<g clip-path="url(#plate)">'
    for i, dec in enumerate((0, OBL)):
        g += line(circle_path(cx, cy, r_of(dec)), .42, .9, .5 + i * .15)
    g += line(f'M{cx},{n(cy - Ri)}V{n(cy + Ri)}', .42, .9, .5) + line(f'M{n(cx - Ri)},{cy}H{n(cx + Ri)}', .42, .9, .65)
    sz = Req * math.tan(math.radians(90 - PHI) / 2); sn = -Req * math.tan(math.radians(90 + PHI) / 2)
    mid, half_d = (sz + sn) / 2, (sz - sn) / 2
    g += '<g clip-path="url(#horizon)">'
    for i, A in enumerate(range(-75, 76, 15)):
        g += line(circle_path(cx + half_d * math.tan(math.radians(A)), cy - mid, half_d / math.cos(math.radians(A))), .24, .8, 1.2 + abs(A) / 120)
    for i, alt in enumerate(range(10, 90, 10)):
        s1 = Req * math.tan(math.radians(180 - PHI - alt) / 2); s2 = Req * math.tan(math.radians(alt - PHI) / 2)
        g += line(circle_path(cx, cy - (s1 + s2) / 2, (s1 - s2) / 2), .5, .8, .8 + i * .14)
    g += '</g>'
    g += line(circle_path(cx, hz_y, hz_r), 1, 1.8, .6)
    # the twelve unequal hours of the night, below the horizon
    def hour_point(k, dec):
        H0 = math.degrees(math.acos(-math.tan(phi) * math.tan(math.radians(dec))))
        return pt(H0 + k * (360 - 2 * H0) / 12, r_of(dec))
    decs = [-OBL + i * (2 * OBL / 24) for i in range(25)]
    for k in range(1, 12):
        g += line('M' + 'L'.join(P(hour_point(k, d)) for d in decs), .34, .8, 1.3 + k * .06)
    g += '</g>'
    cv.add(g)
    labels = '<g class="fade" style="animation-delay:2s">'
    for k in range(1, 13):
        x, y = hour_point(k - .5, -17)
        labels += cv.markup(x, y + Ro * .014, abjad(k), 'ar', Ro * .043, t['line'], 'middle')
    labels += cv.markup(cx - Req - Ro * .08, cy - Ro * .025, 'المشرق', 'ar', Ro * .052, t['line'], 'middle')
    labels += cv.markup(cx + Req + Ro * .08, cy + Ro * .085, 'المغرب', 'ar', Ro * .052, t['line'], 'middle')
    bw, by = Ro * .36, cy + Ri * .71
    labels += f'<rect x="{n(cx - bw / 2)}" y="{n(by - Ro * .052)}" width="{n(bw)}" height="{n(Ro * .086)}" rx="{n(Ro * .043)}" fill="{t["plate"]}" stroke="{t["line"]}" stroke-width=".8"/>'
    labels += cv.markup(cx, by + Ro * .012, 'عرض مكة: كا كه', 'ar', Ro * .05, t['line'], 'middle')
    cv.add(labels + '</g>')

    # rete: the star map that turns over the plate
    Ce = pt(THETA0 - 270, Req * math.tan(math.radians(OBL))); Re = Req / math.cos(math.radians(OBL)); band = Ro * .082
    rim, hub = Ri - Ro * .014, Ro * .075
    def ecl(lon):
        l, e = math.radians(lon), math.radians(OBL)
        dec = math.asin(math.sin(e) * math.sin(l)); ra = math.atan2(math.cos(e) * math.sin(l), math.cos(l))
        return pt(THETA0 - math.degrees(ra), r_of(math.degrees(dec)))
    def toward(p, q_, d):
        L = math.hypot(q_[0] - p[0], q_[1] - p[1]) or 1
        return p[0] + (q_[0] - p[0]) * d / L, p[1] + (q_[1] - p[1]) * d / L
    strokes = f'<path d="{circle_path(cx, cy, rim)}" stroke-width="{n(Ro * .024)}"/>'
    strokes += f'<path d="M{P(pt(THETA0, rim))}L{P(pt(THETA0 - 180, rim))}" stroke-width="{n(Ro * .018)}"/>'
    strokes += f'<path d="{circle_path(cx, cy, hub)}" stroke-width="{n(Ro * .022)}"/>'
    axis = THETA0 - 90
    for s in (-1, 1):
        strokes += (f'<path d="M{P(pt(axis, hub))}C{P(pt(axis + s * 4, Ri * .42))} {P(pt(axis + s * 52, Ri * .26))} {P(pt(axis + s * 44, Ri * .56))}'
                    f'S{P(pt(axis + s * 22, Ri * .8))} {P(pt(axis + s * 40, rim))}" stroke-width="{n(Ro * .012)}"/>')
    fills = f'<path fill-rule="evenodd" d="{circle_path(*Ce, Re)}{circle_path(*Ce, Re - band)}"/>'
    engraving, names = '', ''
    for lon in range(0, 360, 5):
        a = ecl(lon); length = band if lon % 30 == 0 else band * .24
        engraving += 'M' + P(a) + 'L' + P(toward(a, Ce, length))
    for i, z in enumerate(ZODIAC):
        a = toward(ecl(i * 30 + 15), Ce, band * .52)
        ang = math.degrees(math.atan2(a[0] - Ce[0], -(a[1] - Ce[1])))
        names += f'<g transform="translate({P(a)}) rotate({n(ang)})">' + cv.markup(0, Ro * .016, z, 'arb', Ro * .047, t['engrave'], 'middle') + '</g>'
    spots, star_labels, wanted = [], '', []
    for i, (name, ra, dec) in enumerate(STARS):
        H, rr = THETA0 - ra, r_of(dec); T = pt(H, rr); want = Ro * .15
        away = math.hypot(T[0] - Ce[0], T[1] - Ce[1])
        cands = [(abs(rim - rr), pt(H + 9, rim)), (abs(rr - hub), pt(H + 12, hub)),
                 (abs(away - (Re - band / 2)), (Ce[0] + (T[0] - Ce[0]) * (Re - band / 2) / away, Ce[1] + (T[1] - Ce[1]) * (Re - band / 2) / away))]
        usable = [c for c in cands if c[0] > Ro * .06] or cands
        dist, foot = min(usable, key=lambda c: abs(c[0] - want))
        dx, dy = T[0] - foot[0], T[1] - foot[1]; L = math.hypot(dx, dy) or 1; nx, ny = -dy / L, dx / L; w = Ro * .05
        ctrl = ((T[0] + foot[0]) / 2 + nx * L * .3, (T[1] + foot[1]) / 2 + ny * L * .3)
        fills += (f'<path d="M{P((foot[0] + nx * w / 2, foot[1] + ny * w / 2))}Q{P((ctrl[0] + nx * w * .4, ctrl[1] + ny * w * .4))} {P(T)}'
                  f'Q{P((ctrl[0] - nx * w * .2, ctrl[1] - ny * w * .2))} {P((foot[0] - nx * w / 2, foot[1] - ny * w / 2))}Z"/>')
        spots.append(T)
        wanted.append((name, T, (dx / L, dy / L), H, foot))
    moon = pt(THETA0 - MOON[0], r_of(MOON[1]))
    size = Ro * .054
    taken = [(moon, Ro * .048), ((cx, cy), hub + Ro * .012)] + [(p_, Ro * .022) for p_ in spots]
    for _, T, _, _, foot in wanted:
        taken += [((foot[0] + (T[0] - foot[0]) * f, foot[1] + (T[1] - foot[1]) * f), Ro * .012) for f in (.25, .5, .75)]
    def place(name, T, out_dir, H, size_):
        w_ = layout(name, 'ar', size_, True)[0]
        best = None
        for turn in (0, 35, -35, 70, -70, 105, -105, 145, -145, 180):
            for k_, dist in enumerate((.052, .078, .108, .14)):
                t_ = math.radians(turn); d0, d1 = out_dir
                vx, vy = d0 * math.cos(t_) - d1 * math.sin(t_), d0 * math.sin(t_) + d1 * math.cos(t_)
                base = H % 360
                if 90 < base < 270: base -= 180
                bx, by_ = math.cos(math.radians(base)), math.sin(math.radians(base))
                along = abs(vx * bx + vy * by_)
                reach = Ro * dist + along * w_ * .42
                c = (T[0] + vx * reach, T[1] + vy * reach)
                cost = abs(turn) * .02 + k_ * 1.4
                for j in range(9):
                    f = (j / 8 - .5) * w_
                    q_ = (c[0] + bx * f, c[1] + by_ * f); rs = size_ * .46
                    for p_, rp in taken:
                        gap = rs + rp - math.hypot(q_[0] - p_[0], q_[1] - p_[1])
                        if gap > 0: cost += gap
                    off = abs(math.hypot(q_[0] - Ce[0], q_[1] - Ce[1]) - (Re - band / 2))
                    if off < band / 2 + rs: cost += (band / 2 + rs - off) * .7
                    far = math.hypot(q_[0] - cx, q_[1] - cy) + rs - (rim - Ro * .014)
                    if far > 0: cost += far * 4
                if best is None or cost < best[0]: best = (cost, c, base, bx, by_, w_)
        _, c, base, bx, by_, w_ = best
        taken.extend(((c[0] + bx * (j / 8 - .5) * w_, c[1] + by_ * (j / 8 - .5) * w_), size_ * .46) for j in range(9))
        return f'<g transform="translate({n(c[0])} {n(c[1])}) rotate({n(base)})">' + cv.markup(0, size_ * .3, name, 'ar', size_, t['label'], 'middle', halo=t['plate']) + '</g>'
    moon_label = place('القمر', moon, (0, -1), THETA0 - MOON[0], size)
    def crowd(item):
        return sum(1 for p_ in spots if math.hypot(p_[0] - item[1][0], p_[1] - item[1][1]) < Ro * .26)
    for name, T, out_dir, H, _ in sorted(wanted, key=crowd, reverse=True):
        star_labels += place(name, T, out_dir, H, size)
    sun = toward(ecl(SUN_LON), Ce, band * .5)
    cv.defs.append(f'<g id="rete-f">{fills}</g><g id="rete-s" fill="none">{strokes}</g>')
    spin = f'<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="180s" repeatCount="indefinite"/>'
    cv.add(f'<g class="fade" style="animation-delay:1.7s">'
           f'<g transform="translate(3 4)" opacity=".38"><g>{spin}<use href="#rete-f" fill="{t["shadow"]}"/><use href="#rete-s" stroke="{t["shadow"]}"/></g></g>'
           f'<g>{spin}<use href="#rete-f" fill="url(#brass)" stroke="{t["engrave"]}" stroke-width=".7"/><use href="#rete-s" stroke="url(#brass)"/>'
           f'<path d="{engraving}" stroke="{t["engrave"]}" stroke-width=".8" fill="none"/>{names}'
           + ''.join(f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(Ro * .011)}" fill="{t["label"]}" opacity=".75"/>' for x, y in spots)
           + star_labels
           + f'<path d="{khatam(sun[0], sun[1], Ro * .036)}" fill="#f6c34a" stroke="{t["engrave"]}" stroke-width=".9"/><circle cx="{n(sun[0])}" cy="{n(sun[1])}" r="{n(Ro * .012)}" fill="{t["engrave"]}"/>'
           + '</g></g>')
    # stars and moon blaze only while they are above Makkah's horizon
    glow = ''
    for i, (x, y) in enumerate(spots):
        glow += (f'<g class="tw" style="animation-delay:-{(i * 1.37) % 4.5:.1f}s"><circle cx="{n(x)}" cy="{n(y)}" r="{n(Ro * .045)}" fill="url(#shine)"/>'
                 f'<path d="{khatam(x, y, Ro * .019)}" fill="{t["star"]}"/></g>')
    mx, my = moon; mr = Ro * .037
    glow += f'<circle cx="{n(mx)}" cy="{n(my)}" r="{n(mr * 2.4)}" fill="url(#shine)" opacity="{".75" if night else ".25"}"/>'
    moon_shape = (f'<circle cx="{n(mx)}" cy="{n(my)}" r="{n(mr)}" fill="{"#f7f1dc" if night else "#fffdf5"}" stroke="{t["engrave"]}" stroke-width=".8"/>'
                  f'<circle cx="{n(mx - mr * .3)}" cy="{n(my - mr * .2)}" r="{n(mr * .22)}" fill="#d9cfae" opacity=".8"/><circle cx="{n(mx + mr * .25)}" cy="{n(my + mr * .32)}" r="{n(mr * .15)}" fill="#d9cfae" opacity=".8"/>')
    cv.add(f'<g class="fade" style="animation-delay:2.4s"><g>{spin}{moon_shape}{moon_label}</g>'
           f'<g clip-path="url(#plate)"><g clip-path="url(#horizon)"><g>{spin}{glow}{moon_shape}</g></g></g></g>')
    # the pin
    cv.add(f'<g class="fade" style="animation-delay:2s"><circle cx="{cx}" cy="{cy}" r="{n(Ro * .042)}" fill="url(#brass)" stroke="{t["engrave"]}"/>'
           f'<path d="{khatam(cx, cy, Ro * .028)}" fill="{t["engrave"]}"/><circle cx="{cx}" cy="{cy}" r="{n(Ro * .009)}" fill="{t["brass"][2]}"/></g>')

# ------------------------------------------------------------------ LEAVES
def hero(theme, mobile):
    label = f'{NAME_EN}. {ROLE_EN[0]} at {ROLE_EN[1]}. An astrolabe showing the sky over Makkah, with a verse by al-Mutanabbi.'
    if mobile:
        cv = Canvas(600, 1394, theme, label); page(cv, 90, 4, [(20, 650, 580, 1374)]); t = cv.t
        astrolabe(cv, 300, 385, 258)
        cv.text(300, 682, CAP_AR, 'ar', 22, t['soft'], 'middle', maxw=540)
        cv.text(300, 710, CAP_EN[0], 'eni', 19, t['muted'], 'middle'); cv.text(300, 734, CAP_EN[1], 'eni', 19, t['muted'], 'middle')
        x, y0, maxw, k = 300, 748, 540, 1.12
    else:
        cv = Canvas(1000, 714, theme, label); page(cv, 130, 4, [(600, 90, 980, 650), (40, 640, 580, 700)]); t = cv.t
        astrolabe(cv, 310, 372, 250)
        cv.text(310, 664, CAP_AR, 'ar', 17, t['soft'], 'middle', maxw=520)
        cv.text(310, 689, ' · '.join(CAP_EN), 'eni', 14.5, t['muted'], 'middle', maxw=520)
        x, y0, maxw, k = 790, 80, 350, 1.0
    cv.written(1.1, (x - maxw / 2, y0, maxw, 170 * k), cv.markup(x, y0 + 120 * k, NAME_AR, 'name', 100 * k, t['goldhi'], 'middle', maxw=maxw))
    cv.add('<g class="fade" style="animation-delay:2.3s">')
    cv.text(x, y0 + 185 * k, NAME_EN, 'enb', 30 * k, t['ink'], 'middle', track=8 * k, maxw=maxw)
    rule(cv, x - 150 * k, x + 150 * k, y0 + 214 * k)
    cv.text(x, y0 + 258 * k, ROLE_AR, 'ar', 24 * k, t['soft'], 'middle', maxw=maxw)
    cv.text(x, y0 + 291 * k, ROLE_EN[0], 'eni', 22 * k, t['soft'], 'middle', maxw=maxw)
    cv.text(x, y0 + 318 * k, ROLE_EN[1], 'eni', 22 * k, t['soft'], 'middle', maxw=maxw)
    cv.add('</g>')
    for i, v in enumerate(VERSE):
        yy = y0 + (392 + i * 56) * k
        cv.written(2.8 + i * 1.3, (x - maxw / 2, yy - 44 * k, maxw, 66 * k), cv.markup(x, yy, v, 'ar', 35 * k, t['gold'], 'middle', maxw=maxw))
    cv.add('<g class="fade" style="animation-delay:5.2s">')
    cv.text(x, y0 + 488 * k, POET, 'ar', 18 * k, t['rubric'], 'middle')
    cv.text(x, y0 + 525 * k, VERSE_EN[0], 'eni', 18.5 * k, t['muted'], 'middle', maxw=maxw)
    cv.text(x, y0 + 549 * k, VERSE_EN[1], 'eni', 18.5 * k, t['muted'], 'middle', maxw=maxw)
    cv.add('</g>')
    return cv

def medallion(cv, x, y, num, R):
    t = cv.t
    cv.add(f'<path d="{khatam(x, y, R)}" fill="{t["bg"]}" stroke="{t["gold"]}" stroke-width="1.5"/>'
           f'<circle cx="{x}" cy="{y}" r="{n(R * .62)}" fill="none" stroke="{t["gold"]}" stroke-width=".7"/>')
    cv.text(x, y + R * .27, num, 'arb', R * .86, t['rubric'], 'middle')

def margin_note(cv, x, y, note, size, angle, width):
    t = cv.t
    lines = wrap(note, 'ar', size, width, True)
    g = f'<g transform="translate({x} {y}) rotate({angle})">' + cv.markup(0, -size * 1.45, 'حاشية', 'arb', size * .8, t['rubric'], 'middle')
    for i, line in enumerate(lines):
        g += cv.markup(0, i * size * 1.55, line, 'ar', size, t['muted'], 'middle')
    cv.add(g + '</g>')

def tool_lines(cv, tools, x_mid, y, size, maxw, lh):
    t = cv.t; rows, cur = [], []
    widths = {s: layout(s, 'enb', size, False)[0] for s in tools}
    gap = size * 1.7
    for s in tools:
        if cur and sum(widths[c] for c in cur + [s]) + gap * len(cur) > maxw: rows.append(cur); cur = []
        cur.append(s)
    rows.append(cur)
    for r, row in enumerate(rows):
        total = sum(widths[c] for c in row) + gap * (len(row) - 1); x = x_mid - total / 2; yy = y + r * lh
        for i, s in enumerate(row):
            cv.text(x, yy, s, 'enb', size, t['ink']); x += widths[s]
            if i < len(row) - 1:
                cv.add(f'<path d="{khatam(x + gap / 2, yy - size * .3, size * .22)}" fill="{t["gold"]}"/>'); x += gap
    return len(rows)

def treatise(theme, mobile):
    W = 600 if mobile else 1000
    label = 'Four short chapters: studies, projects and tools, community, and goals. The full text is below the art.'
    cv = Canvas(W, 10, theme, label); body_at = len(cv.out); t = cv.t
    y = 66 if mobile else 74
    for i, c in enumerate(CHAPTERS):
        if mobile:
            medallion(cv, 300, y, c['num'], 30)
            cv.text(300, y + 76, c['ar_title'], 'arb', 36, t['rubric'], 'middle')
            cv.text(300, y + 112, c['en_title'], 'eni', 27, t['gold'], 'middle')
            y += 168
            for para in c['ar']:
                for line in wrap(para, 'ar', 26, 520, True):
                    cv.text(560, y, line, 'ar', 26, t['ink'], 'end'); y += 47
                y += 6
            y += 14
            for para in c['en']:
                for line in wrap(para, 'en', 24, 520, False):
                    cv.text(40, y, line, 'en', 24, t['soft']); y += 33
                y += 8
            if c.get('tools'):
                y += 30; rows = tool_lines(cv, c['tools'], 300, y, 24, 500, 40); y += rows * 40
            y += 74
            margin_note(cv, 172, y, c['note'], 24, -9, 280)
            y += 72
            if i < len(CHAPTERS) - 1: rule(cv, 120, 480, y); y += 62
        else:
            rule(cv, 490, 630, y)
            medallion(cv, 560, y, c['num'], 27)
            cv.text(950, y + 10, c['ar_title'], 'arb', 34, t['rubric'], 'end')
            cv.text(212, y + 9, c['en_title'], 'eni', 29, t['rubric'])
            top = y + 66; ya, ye = top, top
            for para in c['ar']:
                for line in wrap(para, 'ar', 23, 364, True):
                    cv.text(950, ya, line, 'ar', 23, t['ink'], 'end'); ya += 41
                ya += 8
            for para in c['en']:
                for line in wrap(para, 'en', 21, 330, False):
                    cv.text(212, ye - 2, line, 'en', 21, t['soft']); ye += 30
                ye += 12
            margin_note(cv, 108, top + 66, c['note'], 22, -17, 148)
            y = max(ya, ye, top + 150)
            if c.get('tools'):
                y += 30; rows = tool_lines(cv, c['tools'], 581, y, 23, 738, 36); y += rows * 36
            y += 46
    cv.h = int(y + (20 if mobile else 10))
    body, cv.out = cv.out[body_at:], []
    page(cv)
    if not mobile:
        cv.add(f'<path d="M190,40V{cv.h - 40}M196,40V{cv.h - 40}" stroke="{t["gold"]}" stroke-width=".7" opacity=".45"/>')
    cv.out += body
    return cv

def cipher(theme, mobile):
    W, H = (600, 800) if mobile else (1000, 500)
    secret_ar, secret_en = shift(PLAIN_AR, HIJAI, SHIFT), shift(PLAIN_EN, ABC, SHIFT)
    cv = Canvas(W, H, theme, f'{CIPHER_EN} Cipher text: {secret_ar} / {secret_en}'); page(cv); t = cv.t
    mid = W / 2
    cv.text(mid, 80, CIPHER_TITLE[0], 'arb', 40, t['rubric'], 'middle')
    cv.text(mid, 116, CIPHER_TITLE[1], 'eni', 24, t['gold'], 'middle')
    y = 172
    for line in wrap(CIPHER_AR, 'ar', 25, W - 100, True):
        cv.text(mid, y, line, 'ar', 25, t['ink'], 'middle'); y += 43
    y += 2
    for line in wrap(CIPHER_EN, 'en', 22, W - 110, False):
        cv.text(mid, y, line, 'en', 22, t['soft'], 'middle'); y += 31
    top = y + 6; bh = 228 if mobile else 160; x1, x2 = 40, W - 40
    c = 26
    cartouche = (f'M{x1 + c},{top}H{x2 - c}Q{x2 - c},{top + c} {x2},{top + c}V{top + bh - c}Q{x2 - c},{top + bh - c} {x2 - c},{top + bh}'
                 f'H{x1 + c}Q{x1 + c},{top + bh - c} {x1},{top + bh - c}V{top + c}Q{x1 + c},{top + c} {x1 + c},{top}Z')
    cv.add(f'<path d="{cartouche}" fill="{t["plate"]}" stroke="{t["gold"]}" stroke-width="1.6"/>')
    cv.text(mid, top + bh * (.36 if mobile else .42), secret_ar, 'arb', 50 if not mobile else 46, t['goldhi'], 'middle', maxw=W - 140)
    if mobile:
        for i, line in enumerate(wrap(secret_en, 'enb', 30, 440, False)):
            cv.text(mid, top + bh * .67 + i * 42, line, 'enb', 30, t['gold'], 'middle', track=4)
    else:
        cv.text(mid, top + bh * .8, secret_en, 'enb', 27, t['gold'], 'middle', track=5, maxw=W - 140)
    cv.h = int(top + bh + 46)
    cv.out, body = [], cv.out
    start = next(i for i, s in enumerate(body) if s.startswith('<g fill'))
    page(cv); cv.out += body[start:]
    return cv

def colophon(theme, mobile):
    W = 600 if mobile else 1000
    cv = Canvas(W, 390 if mobile else 340, theme, 'Colophon. ' + COLOPHON_EN); page(cv); t = cv.t
    mid = W / 2; y = 72; size = 25
    for i, line in enumerate(COLOPHON):
        parts = wrap(line, 'ar', size, W - 90 - i * 40, True)
        for part in parts:
            cv.text(mid, y, part, 'ar', size, t['ink'], 'middle'); y += 45
    cv.add(f'<path d="{khatam(mid, y + 6, 13)}" fill="none" stroke="{t["gold"]}" stroke-width="1.4"/><circle cx="{mid}" cy="{y + 6}" r="4" fill="{t["rubric"]}"/>')
    cv.text(mid, y + 54, COLOPHON_EN, 'eni', 22, t['muted'], 'middle')
    cv.h = int(y + 90)
    cv.out, body = [], cv.out
    start = next(i for i, s in enumerate(body) if s.startswith('<g fill'))
    page(cv); cv.out += body[start:]
    return cv

def seal(theme, text):
    cv = Canvas(270, 62, theme, text); t = cv.t
    d = 'M34,4H236C248,4 246,20 266,31C246,42 248,58 236,58H34C22,58 24,42 4,31C24,20 22,4 34,4Z'
    cv.add(f'<path d="{d}" fill="{t["bg"]}" stroke="{t["gold"]}" stroke-width="1.8"/>'
           f'<path d="{khatam(36, 31, 7)}" fill="{t["rubric"]}"/><path d="{khatam(234, 31, 7)}" fill="{t["rubric"]}"/>')
    cv.text(135, 39, text, 'enb', 23, t['ink'], 'middle', maxw=166)
    return cv

# ------------------------------------------------------------------ PAGE
def picture(name, alt, mobile=True, width='100%'):
    s = '<picture>\n'
    if mobile:
        s += f'  <source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="{RAW}{name}-vellum-m.svg">\n'
        s += f'  <source media="(max-width: 600px)" srcset="{RAW}{name}-night-m.svg">\n'
    s += f'  <source media="(prefers-color-scheme: light)" srcset="{RAW}{name}-vellum.svg">\n'
    return s + f'  <img src="{RAW}{name}-night.svg" width="{width}" alt="{escape(alt, {chr(34): "&quot;"})}">\n</picture>'

def readme():
    plain = lambda s: s.replace('\u00a0', ' ')
    out = ['<div align="center" dir="ltr">', '',
           picture('hero', f'{NAME_EN} ({NAME_AR}), {ROLE_EN[0]}, {ROLE_EN[1]}. An astrolabe with the sky over Makkah and a verse by al-Mutanabbi.'), '',
           '<br>', '',
           '<p align="center">']   # GitHub splits a link from its <picture> unless a block tag opens the line
    for key, text, url in LINKS:
        button = ''.join(line.strip() for line in picture(f'seal-{key}', text, False, '210').splitlines())
        out.append(f'<a href="{url}">{button}</a>')
    out += ['</p>', '', '<br>', '', picture('treatise', 'Four chapters on studies, craft, company and goals. Full text in the plain text section below.'), '',
            picture('cipher', f'A cipher after al-Kindi: {shift(PLAIN_AR, HIJAI, SHIFT)} / {shift(PLAIN_EN, ABC, SHIFT)}'), '',
            '<details>', '<summary>التلميح والحل · Hint and answer</summary>', '<br>', '',
            'كل حرف تقدّم ثلاث خانات في الترتيب الهجائي.', '', 'Every letter moved three places.', '',
            f'**{PLAIN_AR}**', '', f'**{PLAIN_EN}**', '', '</details>', '',
            picture('colophon', COLOPHON_EN), '', '</div>', '',
            '<details>', '<summary>نسخة نصية · Plain text</summary>', '',
            f'### {NAME_EN} · {NAME_AR}', '', f'{ROLE_EN[0]}, {ROLE_EN[1]}.', '']
    for c in CHAPTERS:
        out += [f'#### {c["en_title"]}', ''] + [plain(p) + '\n' for p in c['en']]
        if c.get('tools'): out += ['Tools: ' + ', '.join(c['tools']) + '.', '']
    out += ['<div dir="rtl">', '']
    for c in CHAPTERS:
        out += [f'#### {c["ar_title"]}', ''] + [f'<p dir="rtl">{plain(p)}</p>\n' for p in c['ar']]
    out += ['</div>', '', '</details>', '']
    return '\n'.join(out)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--fonts', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args(); load_fonts(a.fonts); out = Path(a.out); assets = out / 'assets'; assets.mkdir(parents=True, exist_ok=True)
    for theme in THEMES:
        for mobile in (False, True):
            suffix = f'-{theme}' + ('-m' if mobile else '')
            for name, fn in (('hero', hero), ('treatise', treatise), ('cipher', cipher), ('colophon', colophon)):
                (assets / f'{name}{suffix}.svg').write_text(fn(theme, mobile).svg(), encoding='utf-8')
        for key, text, _ in LINKS:
            (assets / f'seal-{key}-{theme}.svg').write_text(seal(theme, text).svg(), encoding='utf-8')
    (out / 'README.md').write_text(readme(), encoding='utf-8')

if __name__ == '__main__':
    main()
