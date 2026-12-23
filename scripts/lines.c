// thousands of hairlines with their own brightness and colour, added like light
#include <math.h>
void hairlines(float *img, int W, int H, const float *p, const float *a, const float *rgb, int n) {
  for (int i = 0; i < n; i++) { float A = a[i]; if (A < 1e-4f) continue; float x0 = p[4*i], y0 = p[4*i+1], x1 = p[4*i+2], y1 = p[4*i+3], m = (y1 - y0) / (x1 - x0); const float *c = rgb + 3 * i; int s = ceilf(x0), e = floorf(x1); float g = A * sqrtf(1 + m * m);
    for (int x = s; x <= e; x++) { float y = y0 + m * (x - x0); int iy = floorf(y); float f = y - iy; if (iy < 0 || iy + 1 >= H) continue; float *q = img + ((long)iy * W + x) * 3, *r = q + 3 * W; float u = g * (1 - f), v = g * f; q[0] += u * c[0]; q[1] += u * c[1]; q[2] += u * c[2]; r[0] += v * c[0]; r[1] += v * c[1]; r[2] += v * c[2]; } }
}
