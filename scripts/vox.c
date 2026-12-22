/* vox.c: path tracer for the voxel rooms under the city.
   Light from every switch group is kept in its own picture, so the page can blink, pulse and fade
   the lamps later and the room around them still lights up correctly.
   gcc -O3 -march=native -ffast-math -fopenmp vox.c -o vox -lm
   vox room.vox out.f32 W H SPP */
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
static inline float lum(V a) { return .3f * a.x + .55f * a.y + .15f * a.z; }

typedef struct { uint64_t s; } Rng;
static inline uint32_t r32(Rng *r) { r->s = r->s * 6364136223846793005ULL + 1442695040888963407ULL; uint32_t x = ((r->s >> 18) ^ r->s) >> 27, k = r->s >> 59; return (x >> k) | (x << ((-k) & 31)); }
static inline float u01(Rng *r) { return (r32(r) >> 8) * (1.f / 16777216.f); }

typedef struct { float alb[3], emi[3], group, spec, rough, led; } Mat;
static int NX, NY, NZ, NM, G; static float cam[3], win[4], SIG; static Mat *M; static uint8_t *vox, *df;
#define ID(x, y, z) (((size_t)(z) * NY + (y)) * NX + (x))

/* a screen is a sheet of lamps that shows several pictures in turn; picture k belongs to switch group g0 + k */
typedef struct { int K, g0, floor, x0, b0, w, h; float *px; } Screen; static int NS; static Screen *Sc;
typedef struct { float x, y, z, lum; uint8_t face, mat; } Face;                /* a glowing voxel side */
static Face *F; static int NF; static float *aprob, Fsum; static int *alias;
static const int DX[6] = {-1, 1, 0, 0, 0, 0}, DY[6] = {0, 0, -1, 1, 0, 0}, DZ[6] = {0, 0, 0, 0, -1, 1};
static inline V nrm(int f) { return v(DX[f], DY[f], DZ[f]); }

static inline const float *cell(const Screen *k, int x, int y, int z) { int u = x - k->x0, w = (k->floor ? y : z) - k->b0; return u < 0 || w < 0 || u >= k->w || w >= k->h ? 0 : k->px + (size_t)w * k->w + u; }
/* add light to the right switch group, or share it among the pictures of a screen */
static inline void put(float *buf, size_t px, size_t i, int grp, int x, int y, int z, V L, float cap) {
  if (grp < 1000) { float *t = buf + (px * grp + i) * 3; t[0] += fminf(L.x, cap); t[1] += fminf(L.y, cap); t[2] += fminf(L.z, cap); return; }
  const Screen *k = Sc + grp - 1000; const float *c = cell(k, x, y, z); if (!c) return;
  for (int j = 0; j < k->K; j++) { float w = c[(size_t)j * k->w * k->h]; if (w <= 0) continue; float *t = buf + (px * (k->g0 + j) + i) * 3; t[0] += fminf(L.x * w, cap); t[1] += fminf(L.y * w, cap); t[2] += fminf(L.z * w, cap); }
}
static void *rd(FILE *f, size_t n) { void *p = malloc(n ? n : 1); if (fread(p, 1, n, f) != n) { fprintf(stderr, "short room file\n"); exit(1); } return p; }
static void load(const char *path) {
  FILE *f = fopen(path, "rb"); if (!f) { perror(path); exit(1); }
  int *h = rd(f, 20); NX = h[0]; NY = h[1]; NZ = h[2]; NM = h[3]; G = h[4]; float *c = rd(f, 32);
  cam[0] = c[0]; cam[1] = c[1]; cam[2] = c[2]; win[0] = c[3]; win[1] = c[4]; win[2] = c[5]; win[3] = c[6]; SIG = c[7];
  M = rd(f, sizeof(Mat) * NM); int *ns = rd(f, 4); NS = *ns; Sc = calloc(NS + 1, sizeof(Screen));
  for (int i = 0; i < NS; i++) { int *q = rd(f, 28); Screen *k = Sc + i; k->K = q[0]; k->g0 = q[1]; k->floor = q[2]; k->x0 = q[3]; k->b0 = q[4]; k->w = q[5]; k->h = q[6]; k->px = rd(f, 4L * k->K * k->w * k->h); }
  size_t n = (size_t)NX * NY * NZ; vox = rd(f, n); df = rd(f, n); fclose(f);
  int cap = 1 << 16; F = malloc(sizeof(Face) * cap);
  for (int z = 0; z < NZ; z++) for (int y = 0; y < NY; y++) for (int x = 0; x < NX; x++) {
    int m = vox[ID(x, y, z)]; if (!m || M[m].emi[0] + M[m].emi[1] + M[m].emi[2] <= 0) continue;
    float lm = lum(v(M[m].emi[0], M[m].emi[1], M[m].emi[2])); if (M[m].group >= 1000) { const Screen *k = Sc + (int)M[m].group - 1000; const float *c = cell(k, x, y, z); float mx = 0; if (c) for (int j = 0; j < k->K; j++) mx = fmaxf(mx, c[(size_t)j * k->w * k->h]); lm *= mx; } if (lm <= 0) continue;
    for (int k = 0; k < 6; k++) { int a = x + DX[k], b = y + DY[k], d = z + DZ[k]; if (a < 0 || b < 0 || d < 0 || a >= NX || b >= NY || d >= NZ) { if (k != 2 && k != 5) continue; } else if (vox[ID(a, b, d)]) continue;
      if (NF == cap) F = realloc(F, sizeof(Face) * (cap *= 2)); Face q = {x, y, z, lm, k, m}; F[NF++] = q; }
  }
  aprob = malloc(4 * (NF + 1)); alias = malloc(4 * (NF + 1)); double s = 0; double *p = malloc(8 * (NF + 1));
  for (int i = 0; i < NF; i++) { p[i] = F[i].lum; s += p[i]; } Fsum = s;
  int *st = malloc(4 * (NF + 1)), *lg = malloc(4 * (NF + 1)), a = 0, b = 0; for (int i = 0; i < NF; i++) { p[i] *= NF / s; if (p[i] < 1) st[a++] = i; else lg[b++] = i; }
  while (a && b) { int i = st[--a], j = lg[b - 1]; aprob[i] = p[i]; alias[i] = j; p[j] -= 1 - p[i]; if (p[j] < 1) { b--; st[a++] = j; } }
  while (b) { int i = lg[--b]; aprob[i] = 1; alias[i] = i; } while (a) { int i = st[--a]; aprob[i] = 1; alias[i] = i; }
  free(p); free(st); free(lg); fprintf(stderr, "%d x %d x %d, %d glowing faces, %d light groups\n", NX, NY, NZ, NF, G);
}

static inline int fl(float x) { int i = (int)x; return i - (i > x); }
static inline int cl(int x, int a, int b) { return x < a ? a : x > b ? b : x; }
/* walk the grid, leaping across empty space; 1 when something is hit before tmax */
static int trace(V o, V d, float tmax, float *th, int *face, int *mat, int *cx) {
  V iv = v(1.f / (fabsf(d.x) < 1e-8f ? 1e-8f : d.x), 1.f / (fabsf(d.y) < 1e-8f ? 1e-8f : d.y), 1.f / (fabsf(d.z) < 1e-8f ? 1e-8f : d.z)); float t = 0; int ax = 1;
  if (o.x < 0 || o.y < 0 || o.z < 0 || o.x >= NX || o.y >= NY || o.z >= NZ) {
    float a0 = (0 - o.x) * iv.x, a1 = (NX - o.x) * iv.x, b0 = (0 - o.y) * iv.y, b1 = (NY - o.y) * iv.y, c0 = (0 - o.z) * iv.z, c1 = (NZ - o.z) * iv.z;
    float na = fminf(a0, a1), nb = fminf(b0, b1), nc = fminf(c0, c1), n = fmaxf(na, fmaxf(nb, nc)), f = fminf(fmaxf(a0, a1), fminf(fmaxf(b0, b1), fmaxf(c0, c1)));
    if (n > f || f < 0 || n > tmax) return 0; t = fmaxf(n, 0); ax = n == na ? 0 : n == nb ? 1 : 2;
  }
  int x = cl(fl(o.x + d.x * t), 0, NX - 1), y = cl(fl(o.y + d.y * t), 0, NY - 1), z = cl(fl(o.z + d.z * t), 0, NZ - 1);
  for (;;) {
    size_t id = ID(x, y, z); int s = df[id];
    if (!s) { *th = t; *mat = vox[id]; *face = ax == 0 ? (d.x > 0 ? 0 : 1) : ax == 1 ? (d.y > 0 ? 2 : 3) : (d.z > 0 ? 4 : 5); cx[0] = x; cx[1] = y; cx[2] = z; return 1; }
    float tx = ((d.x > 0 ? x + s : x - s + 1) - o.x) * iv.x, ty = ((d.y > 0 ? y + s : y - s + 1) - o.y) * iv.y, tz = ((d.z > 0 ? z + s : z - s + 1) - o.z) * iv.z;
    int ox = x, oy = y, oz = z, k = s - 1;
    if (tx <= ty && tx <= tz) { t = tx; ax = 0; x += d.x > 0 ? s : -s; y = cl(fl(o.y + d.y * t), oy - k, oy + k); z = cl(fl(o.z + d.z * t), oz - k, oz + k); }
    else if (ty <= tz) { t = ty; ax = 1; y += d.y > 0 ? s : -s; x = cl(fl(o.x + d.x * t), ox - k, ox + k); z = cl(fl(o.z + d.z * t), oz - k, oz + k); }
    else { t = tz; ax = 2; z += d.z > 0 ? s : -s; x = cl(fl(o.x + d.x * t), ox - k, ox + k); y = cl(fl(o.y + d.y * t), oy - k, oy + k); }
    if (t >= tmax || x < 0 || y < 0 || z < 0 || x >= NX || y >= NY || z >= NZ) return 0;
  }
}

/* pick one lamp face that matters here, test whether it is visible, return its light and its group */
static V lamp(V p, const V *n, int tries, float near2, Rng *r, int *from) {
  float sum = 0, best = 0; int pick = -1; V to = {0, 0, 0}; *from = 0; if (!NF) return v(0, 0, 0);
  for (int i = 0; i < tries; i++) {
    float a = u01(r) * NF; int k = (int)a; if (k >= NF) k = NF - 1; if (a - k >= aprob[k]) k = alias[k]; const Face *f = F + k; float s = u01(r), t = u01(r); V q;
    switch (f->face) { case 0: q = v(f->x, f->y + s, f->z + t); break; case 1: q = v(f->x + 1, f->y + s, f->z + t); break; case 2: q = v(f->x + s, f->y, f->z + t); break;
      case 3: q = v(f->x + s, f->y + 1, f->z + t); break; case 4: q = v(f->x + s, f->y + t, f->z); break; default: q = v(f->x + s, f->y + t, f->z + 1); }
    V l = sub(q, p); float d2 = dot(l, l), id = 1.f / sqrtf(d2 + 1e-9f), cl_ = -dot(l, nrm(f->face)) * id, cs = n ? dot(l, *n) * id : 1; if (cl_ <= 0 || cs <= 0) continue;
    float g = cl_ * cs / fmaxf(d2, near2);                      /* the target already divided by the pick chance, which is proportional to brightness */
    sum += g; if (u01(r) * sum < g) { pick = k; to = q; best = g; }
  }
  if (pick < 0) return v(0, 0, 0);
  const Mat *m = M + F[pick].mat; V l = sub(to, p); float d = sqrtf(dot(l, l)); int a, b, c[3]; float t; V dir = mul(l, 1 / d);
  if (trace(p, dir, d - 2e-3f, &t, &a, &b, c)) return v(0, 0, 0);
  *from = pick; V e = v(m->emi[0], m->emi[1], m->emi[2]); (void)best; return mul(e, sum / tries * Fsum / F[pick].lum);
}

int main(int ac, char **av) {
  if (ac < 6) return 1; load(av[1]); int W = atoi(av[3]), H = atoi(av[4]), S = atoi(av[5]); size_t px = (size_t)W * H;
  float *D = calloc(px * G * 3, 4), *R = calloc(px * G * 3, 4), *E = calloc(px * G * 3, 4), *A = calloc(px * 3, 4), *Q = calloc(px * G * 3, 4); int *plane = malloc(4 * px);
#pragma omp parallel for schedule(dynamic, 2)
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    size_t i = (size_t)y * W + x; Rng r = {(i + 1) * 0x9E3779B97F4A7C15ULL}; r32(&r); r32(&r); float r1 = u01(&r), r2 = u01(&r); plane[i] = -1;
    for (int s = -1; s < S; s++) {
      float jx = s < 0 ? .5f : r1 + s * .7548776662f, jy = s < 0 ? .5f : r2 + s * .5698402910f; jx -= floorf(jx); jy -= floorf(jy);
      float wx = win[0] + (win[1] - win[0]) * (x + jx) / W, wz = win[3] - (win[3] - win[2]) * (y + jy) / H; V o = v(cam[0], cam[1], cam[2]), d = norm(v(wx - cam[0], -cam[1], wz - cam[2]));
      float t; int f, m, c[3], g; int ok = trace(o, d, 1e9f, &t, &f, &m, c); float tin = -cam[1] / d.y;
      if (s < 0) { if (ok) plane[i] = f * 4096 + c[f >> 1]; continue; }
      /* dust in the air */
      { float te = ok ? t : (NY - o.y) / d.y; if (!ok && d.z > 1e-5f) te = fminf(te, (NZ - o.z) / d.z); float len = te - tin; if (len > 0 && SIG > 0) { float ts = tin + len * u01(&r); V p = add(o, mul(d, ts)); if (p.x > 0 && p.y > 0 && p.z > 0 && p.x < NX && p.y < NY && p.z < NZ) {
          V L = mul(lamp(p, 0, 5, 9.f, &r, &g), SIG * len * .0795775f); if (NF) put(Q, px, i, M[F[g].mat].group, F[g].x, F[g].y, F[g].z, L, 4); } } }
      if (!ok) continue;
      V thr = v(1, 1, 1); int spec = 1, wet = 0, first = 1;
      for (int b = 0; b < 5; b++) {
        const Mat *q = M + m; V p = add(o, mul(d, t)), n = nrm(f); p = add(p, mul(n, 1.5e-3f)); uint32_t hv = (c[0] * 73856093u) ^ (c[1] * 19349663u) ^ (c[2] * 83492791u); hv ^= hv >> 13; hv *= 0x5bd1e995u; hv ^= hv >> 15; float vary = 1 + ((hv & 255) / 255.f - .5f) * .16f;
        if (spec && q->emi[0] + q->emi[1] + q->emi[2] > 0) {
          float a = f < 2 ? p.y - c[1] : p.x - c[0], e = f < 4 ? p.z - c[2] : p.y - c[1], dd = fmaxf(fabsf(a - .5f), fabsf(e - .5f)), k = b == 0 && q->led > 0 ? 1 - q->led * (dd > .36f ? fminf((dd - .36f) / .1f, 1) : 0) : 1;
          V L = had(thr, mul(v(q->emi[0], q->emi[1], q->emi[2]), k)); put(b == 0 ? E : wet ? R : D, px, i, q->group, c[0], c[1], c[2], L, b ? 6 : 60);
        }
        V alb = mul(v(q->alb[0], q->alb[1], q->alb[2]), vary); if (b == 0) { A[i * 3] += alb.x; A[i * 3 + 1] += alb.y; A[i * 3 + 2] += alb.z; }
        /* polished surfaces mirror part of the light */
        if (q->spec > 0) { float cs = fabsf(dot(d, n)), fr = q->spec + (1 - q->spec) * powf(1 - fminf(cs, 1), 5) * .8f;
          if (u01(&r) < fr) { V rf = sub(d, mul(n, 2 * dot(d, n))); float a = 6.2831853f * u01(&r), k = q->rough * sqrtf(-2 * logf(u01(&r) + 1e-6f)); V u = fabsf(n.z) > .5f ? v(1, 0, 0) : v(0, 0, 1), w = v(n.y * u.z - n.z * u.y, n.z * u.x - n.x * u.z, n.x * u.y - n.y * u.x);
            rf = add(rf, add(mul(u, k * cosf(a)), mul(w, k * sinf(a)))); if (dot(rf, n) < .01f) rf = add(rf, mul(n, .02f - dot(rf, n))); o = p; d = norm(rf); spec = 1; if (b == 0) wet = 1; if (!trace(o, d, 1e9f, &t, &f, &m, c)) break; continue; } }
        if (first && !wet) { first = 0; } else thr = had(thr, alb);         /* the first surface keeps its colour out, so the light on it can be smoothed */
        V L = had(thr, mul(lamp(p, &n, b == 0 ? 14 : 6, .35f, &r, &g), .3183099f)); if (NF) put(wet ? R : D, px, i, M[F[g].mat].group, F[g].x, F[g].y, F[g].z, L, b ? 5 : 25);
        float pr = b < 1 ? 1 : fminf(.9f, fmaxf(thr.x, fmaxf(thr.y, thr.z)) * 1.6f + .05f); if (u01(&r) >= pr) break; thr = mul(thr, 1 / pr);
        float a = 6.2831853f * u01(&r), z = 1 - 2 * u01(&r), k = sqrtf(fmaxf(1 - z * z, 0)); d = norm(add(n, mul(v(k * cosf(a), k * sinf(a), z), .999f))); o = p; spec = 0;
        if (!trace(o, d, 1e9f, &t, &f, &m, c)) break;
      }
    }
  }
  float is = 1.f / S; for (size_t i = 0; i < px * 3; i++) A[i] *= is;
  /* smooth the light along each flat face, never across an edge */
  float *tmp = malloc(px * 12);
  for (int g = 0; g < G; g++) {
    float *B[3] = {D + px * g * 3, R + px * g * 3, Q + px * g * 3}; int it[3] = {S >= 200 ? 3 : 4, 2, 5};
    for (int b = 0; b < 3; b++) { for (int k = 0; k < it[b]; k++) { int st = 1 << k; float *a = B[b]; static const float w5[5] = {.0625f, .25f, .375f, .25f, .0625f};
#pragma omp parallel for schedule(static)
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { size_t i = (size_t)y * W + x; float s0 = 0, s1 = 0, s2 = 0, ws = 0;
          for (int j = -2; j <= 2; j++) { int yy = y + j * st; if (yy < 0 || yy >= H) continue; for (int q = -2; q <= 2; q++) { int xx = x + q * st; if (xx < 0 || xx >= W) continue; size_t n = (size_t)yy * W + xx; if (b < 2 && plane[n] != plane[i]) continue; float w = w5[j + 2] * w5[q + 2]; s0 += w * a[n * 3]; s1 += w * a[n * 3 + 1]; s2 += w * a[n * 3 + 2]; ws += w; } }
          tmp[i * 3] = s0 / ws; tmp[i * 3 + 1] = s1 / ws; tmp[i * 3 + 2] = s2 / ws; }
        memcpy(a, tmp, px * 12); } }
    for (size_t i = 0; i < px * 3; i++) B[0][i] = is * (B[0][i] * A[i] + B[1][i] + B[2][i] + E[px * g * 3 + i]);
  }
  FILE *f = fopen(av[2], "wb"); fwrite(D, 4, px * G * 3, f); fclose(f); return 0;
}
