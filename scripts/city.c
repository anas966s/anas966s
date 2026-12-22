/* city.c: ray traces the code city.
   Every roof shows one hex digit of a MIPS program, so from straight above the city reads as text.
   gcc -O3 -march=native -ffast-math -fopenmp city.c -o city -lm
   city scene.bin cams.bin W H SPP first count > frames.f32 */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct { float x, y, z; } V;
static inline V v(float x, float y, float z) { V r = {x, y, z}; return r; }
static inline V add(V a, V b) { return v(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline V sub(V a, V b) { return v(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline V mul(V a, float s) { return v(a.x * s, a.y * s, a.z * s); }
static inline V had(V a, V b) { return v(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline V norm(V a) { return mul(a, 1.f / sqrtf(dot(a, a))); }
static inline float clampf(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float smooth(float a, float b, float x) { x = clampf((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static inline uint32_t hash(uint32_t x) { x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x; }
static inline float u01(uint32_t *s) { *s = hash(*s + 0x9e3779b9u); return (*s >> 8) * (1.f / 16777216.f); }

/* ---------------------------------------------------------------- scene */
enum { STREET, TOWER, CODE, OFFICE };
static int nx, ny; static float ox, oy, LOOP;
static float *Hgt, *Half; static uint8_t *Kind, *Glyph, *Hue, *Rnd;
#define GL 64
static float *atlas[7];                    /* 16 glyphs, mip levels 64..1 */
typedef struct { int w, h, n; float *mip[12]; } Tex;
static int ntex; static Tex *tex;
typedef struct { float x, y0, y1, z0, z1; int t; float r, g, b, gain; } Sign;   /* plane x = const */
static int nsign; static Sign *sign;
typedef struct { float lo[3], hi[3], col[3]; } Box;                             /* glowing beams */
static int nbox; static Box *box;
typedef struct { float y, dir, space, len, cyc, phase, r, g, b; int axis; } Lane;
static int nlane; static Lane *lane;
typedef struct { float p[3], col[3], fall; } Lamp;
static int nlamp; static Lamp *lamp;
static float avy0, avy1, avz;              /* everything hung over the avenue lives in this slab */

static void *rd(FILE *f, size_t n) { void *p = malloc(n ? n : 1); if (fread(p, 1, n, f) != n) { fprintf(stderr, "short scene\n"); exit(1); } return p; }
static void load(const char *path) {
  FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(1); }
  float *hd = rd(f, 4 * 16); nx = hd[0]; ny = hd[1]; ox = hd[2]; oy = hd[3]; LOOP = hd[4];
  ntex = hd[5]; nsign = hd[6]; nbox = hd[7]; nlane = hd[8]; nlamp = hd[9]; avy0 = hd[10]; avy1 = hd[11]; avz = hd[12];
  int n = nx * ny;
  Hgt = rd(f, 4 * n); Half = rd(f, 4 * n); Kind = rd(f, n); Glyph = rd(f, n); Hue = rd(f, n); Rnd = rd(f, n);
  for (int l = 0, s = GL; l < 7; l++, s /= 2) atlas[l] = rd(f, 4 * 16 * s * s);
  tex = calloc(ntex + 1, sizeof(Tex));
  for (int i = 0; i < ntex; i++) {
    int *d = rd(f, 12); tex[i].w = d[0]; tex[i].h = d[1]; tex[i].n = d[2];
    for (int l = 0, w = d[0], h = d[1]; l < d[2]; l++, w = w > 1 ? w / 2 : 1, h = h > 1 ? h / 2 : 1) tex[i].mip[l] = rd(f, 4 * 3 * w * h);
  }
  sign = rd(f, sizeof(Sign) * nsign); box = rd(f, sizeof(Box) * nbox);
  lane = rd(f, sizeof(Lane) * nlane); lamp = rd(f, sizeof(Lamp) * nlamp); fclose(f);
}

static float glyph_level(int g, int l, float u, float w) {
  int s = GL >> l; float x = u * s - .5f, y = w * s - .5f; int ix = floorf(x), iy = floorf(y); float fx = x - ix, fy = y - iy;
  const float *a = atlas[l] + g * s * s;
#define G(i, j) ((i) < 0 || (j) < 0 || (i) >= s || (j) >= s ? 0.f : a[(j) * s + (i)])
  if (s == 1) return a[0];
  return (G(ix, iy) * (1 - fx) + G(ix + 1, iy) * fx) * (1 - fy) + (G(ix, iy + 1) * (1 - fx) + G(ix + 1, iy + 1) * fx) * fy;
}
static float glyph(int g, float u, float w, float lod) {
  lod = clampf(lod, 0, 6); int l = lod; float f = lod - l;
  float a = glyph_level(g, l, u, w); return l >= 6 || f <= 0 ? a : a * (1 - f) + glyph_level(g, l + 1, u, w) * f;
}
static V texel(const Tex *t, float u, float w, float lod) {
  int l = clampf(lod + .5f, 0, t->n - 1), W = t->w >> l, H = t->h >> l; W = W ? W : 1; H = H ? H : 1;
  float x = u * W - .5f, y = w * H - .5f; int ix = floorf(x), iy = floorf(y); float fx = x - ix, fy = y - iy; V r = {0, 0, 0};
  for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
    int a = ix + i, b = iy + j; if (a < 0 || b < 0 || a >= W || b >= H) continue;
    const float *p = t->mip[l] + 3 * (b * W + a); float k = (i ? fx : 1 - fx) * (j ? fy : 1 - fy); r = add(r, v(p[0] * k, p[1] * k, p[2] * k));
  }
  return r;
}

/* how long ago a falling drop passed this row, in rows; loops exactly every LOOP seconds */
static inline float drop(uint32_t h, float row, float t, int cmin, int cvar, int mmin, int mvar) {
  int C = cmin + (h & 1023) % cvar, m = mmin + ((h >> 10) & 255) % mvar; float ph = ((h >> 18) & 1023) / 1024.f;
  float x = (ph + t / LOOP * m) - row / C; x -= floorf(x); return x * C;
}
static inline V tint(int hue) {
  static const V c[8] = {{.16f, 1.f, .42f}, {.10f, .95f, .55f}, {.32f, 1.f, .34f}, {1.f, .60f, .20f}, {.75f, .92f, 1.f}, {.12f, .80f, 1.f}, {1.f, .22f, .55f}, {1.f, .16f, .10f}};
  return c[hue & 7];
}
static inline V glow(V base, float b, float head) {   /* bright strokes burn towards white */
  float w = clampf(head, 0, 1); return add(mul(base, b * (1 - w * .55f)), mul(v(.80f, 1.f, .88f), b * w * .75f));
}

typedef struct { float t; int what, face, cell, id; } Hit;   /* what: 0 sky 1 building 2 ground 3 sign 4 beam 5 trail */

static float trail(const Lane *L, float s, float t) {      /* light left behind a moving car at coordinate s */
  float d = L->dir * ((L->phase * L->space + L->dir * L->space * L->cyc * t / LOOP) - s); d -= floorf(d / L->space) * L->space;
  return d < L->len ? expf(-d * 2.6f / L->len) + 1.4f * smooth(.10f, 0, d) : smooth(L->space - .05f, L->space, d) * 1.2f;
}

static Hit cast(V o, V d, float tmax, float time) {
  Hit h = {tmax, 0, 0, 0, 0}; const float zt = 7.2f;
  float t0 = 0, t1 = tmax;
  if (d.z < -1e-6f) { float g = -o.z / d.z; if (g < t1) { t1 = g; h.t = g; h.what = 2; } if (o.z > zt) t0 = (zt - o.z) / d.z; }
  else if (o.z > zt) return h;
  else if (d.z > 1e-6f) { float g = (zt - o.z) / d.z; if (g < t1) t1 = g; }
  /* things hung over the avenue */
  float iy = 1.f / (fabsf(d.y) < 1e-7f ? 1e-7f : d.y), iz = 1.f / (fabsf(d.z) < 1e-7f ? 1e-7f : d.z), ix = 1.f / (fabsf(d.x) < 1e-7f ? 1e-7f : d.x);
  { float a = (avy0 - o.y) * iy, b = (avy1 - o.y) * iy, c = (0 - o.z) * iz, e = (avz - o.z) * iz;
    float lo = fmaxf(fmaxf(fminf(a, b), fminf(c, e)), 0), hi = fminf(fminf(fmaxf(a, b), fmaxf(c, e)), h.t);
    if (lo < hi) {
      for (int i = 0; i < nsign; i++) { float t = (sign[i].x - o.x) * ix; if (t <= lo - .01f || t >= h.t) continue; float y = o.y + t * d.y, z = o.z + t * d.z;
        if (y > sign[i].y0 && y < sign[i].y1 && z > sign[i].z0 && z < sign[i].z1) { h.t = t; h.what = 3; h.id = i; } }
      for (int i = 0; i < nbox; i++) { const Box *b = box + i; float a0 = (b->lo[0] - o.x) * ix, a1 = (b->hi[0] - o.x) * ix, b0 = (b->lo[1] - o.y) * iy, b1 = (b->hi[1] - o.y) * iy, c0 = (b->lo[2] - o.z) * iz, c1 = (b->hi[2] - o.z) * iz;
        float n = fmaxf(fmaxf(fminf(a0, a1), fminf(b0, b1)), fminf(c0, c1)), f = fminf(fminf(fmaxf(a0, a1), fmaxf(b0, b1)), fmaxf(c0, c1));
        if (n < f && n > 1e-3f && n < h.t) { h.t = n; h.what = 4; h.id = i; } }
      for (int i = 0; i < nlane; i++) if (!lane[i].axis) { float t = (lane[i].y - o.y) * iy; if (t < 1e-3f || t >= h.t) continue; float z = o.z + t * d.z; if (z < .015f || z > .085f) continue;
        if (trail(lane + i, o.x + t * d.x, time) > .04f) { h.t = t; h.what = 5; h.id = i; } }
    } }
  if (t1 > h.t) t1 = h.t;
  /* walk the grid */
  V p = add(o, mul(d, t0)); float gx = p.x - ox, gy = p.y - oy;
  if (gx < 0 || gy < 0 || gx >= nx || gy >= ny) {
    float a = (ox - o.x) * ix, b = (ox + nx - o.x) * ix, c = (oy - o.y) * iy, e = (oy + ny - o.y) * iy;
    float lo = fmaxf(fminf(a, b), fminf(c, e)), hi = fminf(fmaxf(a, b), fmaxf(c, e)); if (lo > hi || hi < t0) return h;
    if (lo > t0) { t0 = lo + 1e-3f; p = add(o, mul(d, t0)); gx = p.x - ox; gy = p.y - oy; }
  }
  int i = clampf(gx, 0, nx - 1), j = clampf(gy, 0, ny - 1), si = d.x > 0 ? 1 : -1, sj = d.y > 0 ? 1 : -1;
  float tx = (ox + i + (si > 0) - o.x) * ix, ty = (oy + j + (sj > 0) - o.y) * iy, dx = fabsf(ix), dy = fabsf(iy), t = t0;
  while (t < t1) {
    float te = fminf(fminf(tx, ty), t1); int c = j * nx + i; float hh = Hgt[c];
    if (hh > 0) { float za = o.z + d.z * t, zb = o.z + d.z * te;
      if ((za < zb ? za : zb) < hh) {
        float r = Half[c], cx = ox + i + .5f, cy = oy + j + .5f;
        float a0 = (cx - r - o.x) * ix, a1 = (cx + r - o.x) * ix, b0 = (cy - r - o.y) * iy, b1 = (cy + r - o.y) * iy, c0 = (0 - o.z) * iz, c1 = (hh - o.z) * iz;
        float nxn = fminf(a0, a1), nyn = fminf(b0, b1), nzn = fminf(c0, c1), n = fmaxf(fmaxf(nxn, nyn), nzn), f = fminf(fminf(fmaxf(a0, a1), fmaxf(b0, b1)), fmaxf(c0, c1));
        if (n < f && n > 1e-3f && n < h.t) { h.t = n; h.what = 1; h.cell = c; h.face = n == nzn ? 0 : n == nxn ? (si > 0 ? 1 : 2) : (sj > 0 ? 3 : 4); return h; }
      } }
    if (tx < ty) { t = tx; tx += dx; i += si; if (i < 0 || i >= nx) break; } else { t = ty; ty += dy; j += sj; if (j < 0 || j >= ny) break; }
  }
  return h;
}

static V lamps(V p, V n) {
  V s = {0, 0, 0};
  for (int i = 0; i < nlamp; i++) { V l = sub(v(lamp[i].p[0], lamp[i].p[1], lamp[i].p[2]), p); float d2 = dot(l, l); if (d2 > 260) continue;
    float c = dot(l, n) / sqrtf(d2); if (c <= 0) continue; s = add(s, mul(v(lamp[i].col[0], lamp[i].col[1], lamp[i].col[2]), c * lamp[i].fall / (1.2f + d2))); }
  return s;
}

static V shade(V o, V d, Hit h, float pix, float rough, float time) {
  V p = add(o, mul(d, h.t)); float foot = h.t * pix + rough * h.t * .5f;
  if (h.what == 3) { const Sign *s = sign + h.id; const Tex *T = tex + s->t; float u = (s->y1 - p.y) / (s->y1 - s->y0), w = (s->z1 - p.z) / (s->z1 - s->z0);
    if (d.x < 0) u = 1 - u; float lod = log2f(fmaxf(foot * T->w / (s->y1 - s->y0), 1e-3f)); V c = texel(T, u, w, lod);
    return add(had(c, v(s->r * s->gain, s->g * s->gain, s->b * s->gain)), v(s->r * .02f, s->g * .02f, s->b * .02f)); }
  if (h.what == 4) return v(box[h.id].col[0], box[h.id].col[1], box[h.id].col[2]);
  if (h.what == 5) { const Lane *L = lane + h.id; float k = trail(L, p.x, time) * smooth(.085f, .045f, p.z) * 5.f; return add(mul(v(L->r, L->g, L->b), k), mul(v(1, .9f, .8f), k * k * .012f)); }
  if (h.what == 2) {
    float ddx = p.x, ddy = p.y; V c = v(.004f, .006f, .006f);
    for (int i = 0; i < nlane; i++) { const Lane *L = lane + i; float off = L->axis ? fabsf(ddx - L->y) : fabsf(ddy - L->y); if (off > .8f) continue;
      float k = trail(L, L->axis ? ddy : ddx, time); c = add(c, mul(v(L->r, L->g, L->b), k * (.9f * expf(-off * off * 130) + .10f * expf(-off * off * 9)))); }
    V l = lamps(p, v(0, 0, 1)); return add(c, mul(l, .035f));
  }
  /* building */
  int c = h.cell, i = c % nx, j = c / nx, kind = Kind[c]; float hh = Hgt[c], r = Half[c], cx = ox + i + .5f, cy = oy + j + .5f;
  V base = tint(Hue[c]), n, e = {0, 0, 0}; uint32_t rnd = hash(c * 7919u + 17u);
  if (h.face == 0) {                                      /* roof: one digit of the program */
    float u = (p.x - cx) / (2 * r) + .5f, w = .5f - (p.y - cy) / (2 * r); n = v(0, 0, 1);
    float g = glyph(Glyph[c], (u - .5f) * 1.06f + .5f, (w - .5f) * 1.06f + .5f, log2f(fmaxf(foot * GL / (2 * r), 1e-3f)));
    float dr = drop(hash(i * 2654435761u + 5u), ny - j, time, 34, 30, 2, 4), tail = expf(-dr / 7.f), head = smooth(1.6f, .2f, dr);
    float b = kind == TOWER ? 1.75f + 2.6f * tail : .030f + .46f * tail;
    e = glow(kind == TOWER ? base : v(.12f, .95f, .45f), g * b, head * (kind == TOWER ? 1.f : .6f) + (kind == TOWER ? .10f : 0));
    if (kind == TOWER) { float edge = fmaxf(fabsf(u - .5f), fabsf(w - .5f)); e = add(e, mul(base, .055f + .30f * smooth(.5f - fmaxf(.05f, foot * .8f), .5f, edge))); }
    else e = add(e, mul(v(.02f, .10f, .07f), .05f));
  } else {
    n = h.face == 1 ? v(-1, 0, 0) : h.face == 2 ? v(1, 0, 0) : h.face == 3 ? v(0, -1, 0) : v(0, 1, 0);
    float a = h.face < 3 ? (p.y - cy) : (p.x - cx); if (h.face == 1 || h.face == 4) a = -a; float u = a / (2 * r) + .5f, z = hh - p.z;
    if (kind == OFFICE) {
      const float cw = .155f, ch = .17f; float fx = u * 2 * r / cw, fy = z / ch; int ix = fx, iy = fy; fx -= ix; fy -= iy; uint32_t q = hash(rnd + ix * 131u + iy * 7177u + h.face * 91u);
      float on = (q & 255) < 74 + (Rnd[c] & 63) ? .25f + .75f * ((q >> 8) & 255) / 255.f : .0f; float aa = clampf(foot / cw, 0, 1);
      float m = smooth(.12f, .20f, fx) * smooth(.88f, .80f, fx) * smooth(.16f, .24f, fy) * smooth(.80f, .72f, fy); m = m * (1 - aa) + .36f * aa; on = on * (1 - aa) + .20f * aa;
      V w = (q >> 16 & 7) == 0 ? v(.55f, .85f, 1.f) : v(1.f, .62f, .26f); e = mul(w, on * m * .95f);
    } else {
      const int nc = 7; const float ch = .165f; float fx = clampf(u, 0, .9999f) * nc, fy = z / ch; int ix = fx, iy = fy; fx -= ix; fy -= iy;
      uint32_t q = hash(rnd + ix * 733u + h.face * 57u); float dr = drop(q, iy, time, 15, 14, 5, 9), tail = expf(-dr / 3.4f), head = smooth(1.4f, .1f, dr);
      int dig = Glyph[(c + iy * 8 + ix * 13 + h.face * 5) % (nx * ny)]; float lod = log2f(fmaxf(foot * GL / (2 * r / nc), 1e-3f));
      float g = glyph(dig, (fx - .5f) * 1.12f + .5f, (fy - .5f) * 1.05f + .5f, lod); float lv = kind == TOWER ? 1.f : .34f;
      e = glow(base, g * lv * (.045f + 2.6f * tail), head);
      if (kind == TOWER) { float ed = fminf(fminf(u, 1 - u) * 2 * r, z); e = add(e, mul(base, .42f * smooth(fmaxf(.018f, foot * .8f), 0, ed))); }
    }
    e = add(e, mul(v(.02f, .055f, .045f), .16f * expf(-p.z / .9f)));
  }
  V l = lamps(p, n); float alb = h.face ? .085f : .05f; return add(e, add(mul(l, alb), mul(v(.010f, .022f, .024f), h.face ? .35f : .5f)));
}

/* haze: thin everywhere, lit by the gates */
static V haze(V o, V d, float t, V c, float *tr) {
  const float zf = 7.2f, sig = .020f; float a = 0, b = t;
  if (o.z > zf) { if (d.z >= -1e-6f) { *tr = 1; return c; } a = (zf - o.z) / d.z; }
  else if (d.z > 1e-6f) b = fminf(t, (zf - o.z) / d.z);
  float len = fmaxf(b - a, 0), T = expf(-sig * len); *tr = T; V s = mul(v(.004f, .030f, .027f), 1 - T);
  for (int i = 0; i < nlamp; i++) { if (lamp[i].fall < 3) continue; V q = sub(o, v(lamp[i].p[0], lamp[i].p[1], lamp[i].p[2])); float bb = dot(d, q), cc = dot(q, q) + 1.2f, k = 1.f / sqrtf(fmaxf(cc - bb * bb, 1e-4f));
    float I = k * (atanf((b + bb) * k) - atanf((a + bb) * k)); s = add(s, mul(v(lamp[i].col[0], lamp[i].col[1], lamp[i].col[2]), I * .0019f * lamp[i].fall)); }
  return add(mul(c, T), s);
}
static V sky(V d) { float e = fmaxf(d.z, 0); return add(v(.0015f, .004f, .005f), mul(v(.010f, .058f, .052f), expf(-e * 5.f))); }

static V radiance(V o, V d, float pix, float time, float q1, float q2, V *wet, float *cover) {
  Hit h = cast(o, d, 190.f + fmaxf(o.z, 0) * 1.4f, time); float tr; V c;
  if (!h.what) return haze(o, d, h.t, sky(d), &tr);
  c = shade(o, d, h, pix, 0, time);
  if (h.what == 2 && o.z < 120) {                          /* wet asphalt */
    V p = add(o, mul(d, h.t)); float cs = -d.z, F = .07f + .80f * powf(fmaxf(1 - cs, 0), 3.2f), s = .024f;
    float a = 6.2831853f * q1, r = s * sqrtf(-2 * logf(q2 * .985f + .004f)); float wx = sinf(p.x * 5.1f + 2 * sinf(p.y * 3.3f)) * .008f, wy = sinf(p.y * 6.3f + 2 * sinf(p.x * 2.7f)) * .008f;
    V n = norm(v(r * cosf(a) + wx, r * sinf(a) + wy, 1)); V q = sub(d, mul(n, 2 * dot(d, n))); if (q.z < .002f) q.z = .002f; q = norm(q); V po = v(p.x, p.y, .002f);
    Hit g = cast(po, q, 90, time); V rc = g.what ? shade(po, q, g, pix, .02f, time) : sky(q); rc = haze(po, q, g.t, rc, &tr); V dry = haze(o, d, h.t, c, &tr); *wet = mul(rc, F * tr); *cover = 1; return dry;
  }
  return haze(o, d, h.t, c, &tr);
}

int main(int ac, char **av) {
  if (ac < 8) return 1; load(av[1]); int W = atoi(av[3]), H = atoi(av[4]), S = atoi(av[5]), first = atoi(av[6]), cnt = atoi(av[7]);
  FILE *f = fopen(av[2], "rb"); if (!f) return 1; int hd[2]; if (fread(hd, 4, 2, f) != 2) return 1; int ns = hd[1]; float (*cam)[14] = malloc(sizeof(float) * 14 * ns);
  float *out = malloc(sizeof(float) * 7 * W * H);
  for (int fr = first; fr < first + cnt; fr++) {
    fseek(f, 8 + (long)(fr % hd[0]) * ns * 14 * 4, SEEK_SET); if (fread(cam, 56, ns, f) != (size_t)ns) return 1;
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
      uint32_t px = hash(x + y * 65537u), rs = hash(px ^ 0x51ed27u); float r1 = (px & 65535) / 65536.f, r2 = (px >> 16) / 65536.f, r3 = u01(&rs), r4 = u01(&rs), r5 = u01(&rs), cov = 0; V a = {0, 0, 0}, w = {0, 0, 0};
      for (int s = 0; s < S; s++) {
        float *c = cam[(int)((s + r5) * ns / S) % ns]; float jx = r1 + s * .7548776662f, jy = r2 + s * .5698402910f; jx -= floorf(jx); jy -= floorf(jy);
        float q1 = r3 + s * .6180339887f, q2 = (s * 7 % S + r4) / S; q1 -= floorf(q1);
        float sx = ((x + .5f + (jx - .5f) * 1.25f) / W * 2 - 1) * c[12], sy = (1 - (y + .5f + (jy - .5f) * 1.25f) / H * 2) * c[12] * H / W;
        V d = norm(add(v(c[9], c[10], c[11]), add(mul(v(c[3], c[4], c[5]), sx), mul(v(c[6], c[7], c[8]), sy))));
        V wet = {0, 0, 0}; float cv = 0; V L = radiance(v(c[0], c[1], c[2]), d, 1.5f * c[12] / W, c[13], q1, q2, &wet, &cv); w = add(w, v(fminf(wet.x, 9), fminf(wet.y, 9), fminf(wet.z, 9))); cov += cv; a = add(a, v(fminf(L.x, 14), fminf(L.y, 14), fminf(L.z, 14)));
      }
      if (!(a.x + a.y + a.z < 1e9f)) a = v(0, 0, 0);
      if (!(w.x + w.y + w.z < 1e9f)) w = v(0, 0, 0);
      float *o = out + 7 * (y * W + x); o[0] = a.x / S; o[1] = a.y / S; o[2] = a.z / S; o[3] = w.x / S; o[4] = w.y / S; o[5] = w.z / S; o[6] = cov / S;
    }
    fwrite(out, 4, 7 * W * H, stdout); fflush(stdout);
  }
  return 0;
}
