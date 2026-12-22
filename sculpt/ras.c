#include <math.h>
// z-buffer: per pixel keeps colour and normal of the nearest point. T: tris idx, S: screen xy depth per vertex, A: 6 attributes per vertex
void ras(const int *F, long nf, const float *S, const float *A, float *Z, float *O, int W, int H) {
  for (long t = 0; t < nf; t++) { const float *a = S + F[t * 3] * 3, *b = S + F[t * 3 + 1] * 3, *c = S + F[t * 3 + 2] * 3; float x0 = fminf(a[0], fminf(b[0], c[0])), x1 = fmaxf(a[0], fmaxf(b[0], c[0])), y0 = fminf(a[1], fminf(b[1], c[1])), y1 = fmaxf(a[1], fmaxf(b[1], c[1]));
    int i0 = (int)ceilf(x0 - .5f), i1 = (int)floorf(x1 - .5f), j0 = (int)ceilf(y0 - .5f), j1 = (int)floorf(y1 - .5f); if (i0 < 0) i0 = 0; if (j0 < 0) j0 = 0; if (i1 >= W) i1 = W - 1; if (j1 >= H) j1 = H - 1; if (i0 > i1 || j0 > j1) continue;
    float den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1]); if (fabsf(den) < 1e-12f) continue; den = 1 / den;
    for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { float px = i + .5f, py = j + .5f, u = ((b[1] - c[1]) * (px - c[0]) + (c[0] - b[0]) * (py - c[1])) * den, v = ((c[1] - a[1]) * (px - c[0]) + (a[0] - c[0]) * (py - c[1])) * den, w = 1 - u - v; if (u < -1e-4f || v < -1e-4f || w < -1e-4f) continue;
      float z = u * a[2] + v * b[2] + w * c[2]; long q = (long)j * W + i; if (z < Z[q]) { Z[q] = z; const float *p = A + F[t * 3] * 6, *r = A + F[t * 3 + 1] * 6, *s = A + F[t * 3 + 2] * 6; for (int k = 0; k < 6; k++) O[q * 6 + k] = u * p[k] + v * r[k] + w * s[k]; } } } }
