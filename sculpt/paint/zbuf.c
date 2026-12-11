// depth buffer for triangles already in pixel space: tris[n][3][3] = (px, py, depth); keeps the smallest depth
#include <math.h>
void zbuf(const float *t, int n, float *buf, int W, int H) {
  for (int i = 0; i < n; i++) {
    const float *a = t + i * 9, *b = a + 3, *c = a + 6;
    float minx = fminf(a[0], fminf(b[0], c[0])), maxx = fmaxf(a[0], fmaxf(b[0], c[0]));
    float miny = fminf(a[1], fminf(b[1], c[1])), maxy = fmaxf(a[1], fmaxf(b[1], c[1]));
    int x0 = (int)floorf(minx), x1 = (int)ceilf(maxx), y0 = (int)floorf(miny), y1 = (int)ceilf(maxy);
    if (x0 < 0) x0 = 0; if (y0 < 0) y0 = 0; if (x1 >= W) x1 = W - 1; if (y1 >= H) y1 = H - 1;
    float den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]);
    if (fabsf(den) < 1e-12f) continue;
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
      float px = x + 0.5f, py = y + 0.5f;
      float w0 = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) / den;
      float w1 = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) / den;
      float w2 = 1 - w0 - w1;
      if (w0 < -1e-4f || w1 < -1e-4f || w2 < -1e-4f) continue;
      float z = w0 * a[2] + w1 * b[2] + w2 * c[2];
      float *d = buf + y * W + x; if (z < *d) *d = z;
    }
  }
}
