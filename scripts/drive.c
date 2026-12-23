// The film of the header. Above the street: tall letters, and a car that passes behind them; its headlights are blocked by the
// letters, so light and shadow are traced through them. Below the street: the same picture, written in the digits of a program.
//   gcc -O3 -march=native -ffast-math -fopenmp drive.c -o drive -lm ;  ./drive folder fps seconds [one frame] > rgb48le
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
typedef unsigned char u8; typedef struct { float r, g, b; } V;
static int W, H, street, px, py, rows, cw, ch, tall; static float S, ck, tx, adv, low, fs, pad;
static u8 *letters, *quote, *by, *who, *prompt[3], *typed, *name, *atlas, *car, *hex; static float *half, *edge; static int hw, hh;
static u8 *load(const char *d, const char *f, size_t n) { char p[512]; snprintf(p, 512, "%s/%s.u8", d, f); FILE *q = fopen(p, "rb"); u8 *a = calloc(n, 1); if (!q || fread(a, 1, n, q) != n) { fprintf(stderr, "missing %s\n", p); exit(1); } fclose(q); return a; }
static inline float cl(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float ss(float a, float b, float x) { x = cl((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }
static inline V mix(V a, V b, float t) { return (V){a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; }
static inline V add(V a, V b, float t) { return (V){a.r + b.r * t, a.g + b.g * t, a.b + b.b * t}; }
static inline uint32_t hash(uint32_t x) { x ^= x >> 16; x *= 0x7feb352d; x ^= x >> 15; x *= 0x846ca68b; return x ^ (x >> 16); }
static inline float rnd(uint32_t a, uint32_t b) { return (hash(a * 7919u + b * 104729u + 17u) & 0xffffff) / 16777216.f; }
static const V BG = {13 / 255.f, 17 / 255.f, 23 / 255.f}, DARK = {.150f, .180f, .212f}, PALE = {.815f, .850f, .878f}, HOT = {.965f, .990f, 1.f}, HAZE = {.62f, .80f, .87f}, FAR = {.22f, .40f, .48f};
static const V LEAF = {.310f, .620f, .455f}, SOFT = {.545f, .580f, .620f}, CYAN = {.498f, .702f, .749f}, TEXT = {.788f, .820f, .851f}, DIM = {.400f, .435f, .475f}, EDGE = {.282f, .310f, .345f};

static float T; static int allon; // the loop; allon: a still with every letter awake
static float light_x(float t) { float a = -230 * S, b = W + 420 * S, u = cl((t - 1.35f) / 5.6f, 0, 1); return a + (b - a) * u; }
static float lit(float x, float xl, float t) { // how much a point of the name is awake: the headlights wake it, the end of the loop puts it to sleep
  if (allon) return 1; float on = ss(-30 * S, 70 * S, xl - x), off = 1 - ss(T - 1.0f, T - .1f, t); return on * off; }

static void frame(float t, int fi, uint16_t *out, float *haze, float *lum) {
  float xl = light_x(t), yl = street - 23.5f * ck, onroad = ss(-160 * S, -20 * S, xl) * (1 - ss(W + 60 * S, W + 380 * S, xl));
  // 1. light in the air, at half size: how much of the lamp each point can see through the letters
  float lx = xl / 2, ly = yl / 2; int hs = street / 2;
  #pragma omp parallel for schedule(dynamic, 4)
  for (int y = 0; y < hs; y++) for (int x = 0; x < hw; x++) {
    float dx = x + .5f - lx, dy = y + .5f - ly, d = sqrtf(dx * dx + dy * dy) + .01f, u = d * 2 / S, c = dx / d, I = 0;
    if (onroad > 0 && u < 760) {
      float up = (1 + c) * .5f, ph = .26f + 1.0f * up * up * up; I = ph * 1.75f / (1 + powf(u / 62, 1.42f)); I *= 1 - ss(380, 760, u);
      if (I > .003f) { int n = (int)cl(d / 1.1f, 2, 300); float st = d / n, tau = 0, j = fmodf(52.9829189f * fmodf(.06711056f * x + .00583715f * y, 1), 1); for (int i = 0; i < n && tau < 5; i++) { float q = (i + j) / n; int sx = (int)floorf(lx + dx * q), sy = (int)floorf(ly + dy * q); if (sx >= 0 && sx < hw && sy >= 0 && sy < hs) tau += half[sy * hw + sx] * st; } I *= .10f + .90f * expf(-tau * .30f / S * 1.4f); }
    }
    haze[y * hw + x] = I * onroad;
  }
  #pragma omp parallel for schedule(static)
  for (int y = 1; y < hs - 1; y++) for (int x = 1; x < hw - 1; x++) { const float *q = haze + y * hw + x; haze[hw * hs + y * hw + x] = (4 * q[0] + 2 * (q[1] + q[-1] + q[hw] + q[-hw]) + q[hw + 1] + q[hw - 1] + q[-hw + 1] + q[-hw - 1]) / 16; }
  haze += hw * hs;
  // 2. above the street
  float shut = 4; int sub = 6; // the car moves while the shutter is open
  float speed = (light_x(t + .5f / 30) - light_x(t - .5f / 30));
  #pragma omp parallel for schedule(static)
  for (int y = 0; y < street; y++) for (int x = 0; x < W; x++) {
    float gx = cl((x - .5f) / 2, 0, hw - 1.01f), gy = cl((y - .5f) / 2, 0, hs - 1.01f); int ix = gx, iy = gy; float fx = gx - ix, fy = gy - iy; int ix1 = ix + 1 < hw ? ix + 1 : ix, iy1 = iy + 1 < hs ? iy + 1 : iy;
    float h = (haze[iy * hw + ix] * (1 - fx) + haze[iy * hw + ix1] * fx) * (1 - fy) + (haze[iy1 * hw + ix] * (1 - fx) + haze[iy1 * hw + ix1] * fx) * fy;
    float win = ss(0, 74 * S, y) * ss(0, 60 * S, x) * ss(0, 60 * S, W - x); h *= win; h = h / (1 + h * 1.35f); V c = BG; c = add(c, mix(FAR, HAZE, cl(h * 2.2f, 0, 1)), h);
    float ux = (x + .5f - xl), uy = (y + .5f - yl), r2 = (ux * ux + uy * uy) / (S * S);
    if (onroad > 0) { float g = expf(-r2 / 26) * 1.1f + expf(-r2 / 420) * .34f; c = add(c, HOT, g * onroad); }
    // the car
    float a = 0, rim = 0, fine = 0; for (int s = 0; s < sub; s++) { float cx = x + .5f - (xl - 166 * ck) + 0 * shut - ((s + .5f) / sub - .5f) * speed + 2 * ck, cy = y - (street - ch); if (cy < 0 || cx < 0 || cx >= cw - 1) continue; int i = cx; float f = cx - i; int k = (int)cy * cw + i; a += car[k] * (1 - f) + car[k + 1] * f; rim += car[cw * ch + k] * (1 - f) + car[cw * ch + k + 1] * f; fine += car[2 * cw * ch + k] * (1 - f) + car[2 * cw * ch + k + 1] * f; }
    if (a > 0) { a /= 255 * sub; rim /= 255 * sub; fine /= 255 * sub; float col = edge[x] * lit(x, xl + 60 * S, t); c = mix(c, (V){.020f, .026f, .034f}, a * .97f); c = add(c, HOT, rim * (.20f + .95f * col)); c = add(c, EDGE, fine * .75f); float nose = (x - (xl - 9 * ck)) / ck; if (nose > -7 && nose < 7) c = add(c, HOT, a * .55f * expf(-nose * nose / 14) * expf(-(y + .5f - yl) * (y + .5f - yl) / (5 * ck * ck))); }
    // the letters stand in front
    int m = letters[y * W + x];
    if (m) { float w = lit(x, xl, t), z = (x - xl) / S, near = onroad * expf(-z * z / 5200) , up = 1 - .20f * (street - y) / (190.f * S * (tall ? 2.7f : 1)); V f = mix(DARK, PALE, w); f = (V){f.r * up, f.g * up, f.b * up}; f = add(f, HOT, near * .20f * w);
      int l = x > 2 ? letters[y * W + x - 2] : 0; float facing = cl((m - l) / 255.f, 0, 1), ahead = onroad * ss(-10, 30, z) / (1 + powf(fabsf(z) / 120, 2)); f = add(f, HOT, facing * ahead * .55f); c = mix(c, f, m / 255.f); }
    float *o = lum + (y * W + x) * 3; o[0] = c.r; o[1] = c.g; o[2] = c.b;
  }
  // 3. below the street: every cell of the reflection is a digit, as bright as what it reflects
  float deep = rows * py; int tick = (int)(t * 10 + 1e-3f), loop = (int)(T * 10 + .5f);
  #pragma omp parallel for schedule(static)
  for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
    V c = BG; 
    if (y < street) { float *o = lum + (y * W + x) * 3; c = (V){o[0], o[1], o[2]}; }
    else if (y < street + deep) {
      int cy = (y - street) / py, cx = x / px, n = cy * ((W + px - 1) / px) + cx; float q = (y - street + .5f) / deep, fade = q < .30f ? 1 - q * .75f : (1 - q) / .70f * .775f; fade *= ss(0, .22f, 1 - q);
      float rip = (q * 5.5f + .4f) * S * (sinf(6.2831853f * (q * 3.1f - t / 4)) * .6f + sinf(6.2831853f * (q * 7.3f + t / 3 + x / (260 * S))) * .4f) * .55f; int mx = cl(x + rip, 0, W - 1), my = street - 1 - (y - street); float v = 0; if (my >= 0) { float *o = lum + (my * W + mx) * 3; v = cl((o[0] * .3f + o[1] * .5f + o[2] * .2f - .066f) * 1.12f, 0, 1.2f); }
      // rain: heads that fall one row at a time
      float rain = 0; if (hash(cx * 31 + 7) % 3 == 0) { int per = 24 + hash(cx) % 3 * 12; if (loop % per == 0) { int ph = (tick + hash(cx * 17 + 3) % per) % per; float head = ph * .75f - 2, dd = head - cy; if (dd >= 0 && dd < 5) rain = (1 - dd / 5) * .30f; } }
      int d = hex[n % 72]; float zx = ((cx + .5f) * px - xl) / S; uint32_t s = hash(n * 131 + (tick / 1) * 7); if ((onroad > .1f && fabsf(zx) < 46 && s % 100 < 62) || rnd(n, tick / 3) < .012f) d = (s >> 8) & 15;
      float ga = atlas[d * px * py + (y - street - cy * py) * px + (x - cx * px)] / 255.f, e = cl(.088f + rain + v * 1.02f, 0, 1.25f); V col = e < .5f ? mix((V){.045f, .46f, .20f}, (V){.40f, .76f, .55f}, e * 2) : mix((V){.40f, .76f, .55f}, (V){.80f, .965f, .86f}, (e - .5f) * 1.5f);
      c = add(c, (V){.055f, .30f, .145f}, v * .30f * fade); c = mix(c, col, ga * cl(e * 1.05f, 0, 1) * fade);
    }
    // the street itself
    float ly2 = fabsf(y + .5f - street) / S; if (ly2 < 1.6f) { float z = (x - xl) / S, pool = onroad * (z > 0 ? 1 / (1 + powf(z / 90, 2)) : 1 / (1 + powf(z / 26, 2))), base = ss(0, .12f, (float)x / W) * ss(0, .12f, 1 - (float)x / W), k = cl(1.25f - ly2, 0, 1); int under = y < street ? letters[y * W + x] : 0; c = mix(c, EDGE, k * base * (1 - under / 255.f)); c = add(c, HOT, k * pool * .8f * (1 - under / 255.f)); }
    int i = y * W + x; if (quote[i]) c = mix(c, SOFT, quote[i] / 255.f); if (by[i]) c = mix(c, DIM, by[i] / 255.f); if (who[i]) c = mix(c, (V){.335f, .368f, .405f}, who[i] / 255.f); if (name[i]) c = mix(c, TEXT, name[i] / 255.f);
    if (prompt[0][i]) c = mix(c, LEAF, prompt[0][i] / 255.f); if (prompt[1][i]) c = mix(c, SOFT, prompt[1][i] / 255.f); if (prompt[2][i]) c = mix(c, CYAN, prompt[2][i] / 255.f);
    // whoami
    float done = 7.3f; int n = t < .35f ? 0 : t < done ? (int)cl((t - .35f) / .115f + 1, 0, 6) : 0; if (typed[i] && x < tx + n * adv) c = mix(c, TEXT, typed[i] / 255.f);
    float bx = tx + n * adv; int show = t < 1.35f ? (t < .35f ? 1 : 1) : t < done ? 0 : fmodf(t - done, 1.2f) < .6f; if (t > T - .3f) show = 1; if (show && x >= bx + .04f * fs && x < bx + .60f * fs && y >= low - .80f * fs && y < low + .22f * fs) c = SOFT;
    float g = ((hash(i + fi * 7) & 255) / 255.f + (hash(i * 3 + fi * 13 + 5) & 255) / 255.f - 1) * .55f / 255; uint16_t *o = out + i * 3; o[0] = cl(c.r + g, 0, 1) * 65535; o[1] = cl(c.g + g, 0, 1) * 65535; o[2] = cl(c.b + g, 0, 1) * 65535;
  }
}
int main(int n, char **v) {
  const char *d = v[1]; float fps = atof(v[2]); T = atof(v[3]); char p[512]; snprintf(p, 512, "%s/meta.txt", d); FILE *f = fopen(p, "r"); float a[16]; for (int i = 0; i < 16; i++) if (fscanf(f, "%f", a + i) != 1) return 1; fclose(f);
  allon = getenv("STILL") != NULL; W = a[0]; H = a[1]; S = a[2]; street = a[3]; px = a[4]; py = a[5]; rows = a[6]; cw = a[7]; ch = a[8]; ck = a[9]; tx = a[10]; adv = a[11]; low = a[12]; fs = a[13]; pad = a[14]; tall = a[15]; size_t N = (size_t)W * H;
  letters = load(d, "letters", N); quote = load(d, "quote", N); by = load(d, "by", N); who = load(d, "who", N); prompt[0] = load(d, "prompt0", N); prompt[1] = load(d, "prompt1", N); prompt[2] = load(d, "prompt2", N); typed = load(d, "typed", N); name = load(d, "name", N); atlas = load(d, "atlas", 16 * px * py); car = load(d, "car", 3 * cw * ch); hex = load(d, "hex", 72);
  hw = W / 2; hh = H / 2; half = calloc(hw * hh, 4); for (int y = 0; y < hh; y++) for (int x = 0; x < hw; x++) half[y * hw + x] = (letters[2 * y * W + 2 * x] + letters[2 * y * W + 2 * x + 1] + letters[(2 * y + 1) * W + 2 * x] + letters[(2 * y + 1) * W + 2 * x + 1]) / 1020.f;
  edge = calloc(W, 4); float *co = calloc(W, 4); for (int x = 0; x < W; x++) { for (int y = street - 120 * S; y < street; y++) co[x] += letters[y * W + x] / 255.f / (120 * S); } for (int x = 0; x < W; x++) { float s = 0, w = 0; for (int k = -(int)(7 * S); k <= 7 * S; k++) if (x + k >= 0 && x + k < W) { float g = expf(-k * k / (9 * S * S)); s += g * co[x + k]; w += g; } edge[x] = cl(s / w * 2.2f, 0, 1); }
  uint16_t *out = malloc(N * 6); float *haze = calloc(2 * hw * hh, 4), *lum = malloc(N * 12); int F = (int)(fps * T + .5f);
  for (int i = 0; i < F; i++) { if (n > 5 ? i < atoi(v[4]) || i > atoi(v[5]) : n > 4 && i != atoi(v[4])) continue; frame(i / fps, i, out, haze, lum); fwrite(out, 6, N, stdout); }
  return 0;
}
