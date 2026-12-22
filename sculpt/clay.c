// Digital clay: shapes are pressed into a grid of distances and melt into each other. Built with gcc -O3 -march=native -ffast-math -fopenmp
#include <math.h>
#include <stdlib.h>
typedef struct { float *g; int nx, ny, nz; float ox, oy, oz, h; } G;
static inline float cl(float v, float a, float b) { return v < a ? a : v > b ? b : v; }
static inline float mixop(float a, float b, float k, int op) {
  if (op == 0) { if (k <= 0) return a < b ? a : b; float h = cl(k - fabsf(a - b), 0, k) / k; return (a < b ? a : b) - h * h * k * .25f; }
  if (op == 1) b = -b;                       // carve
  if (k <= 0) return a > b ? a : b; float h = cl(k - fabsf(a - b), 0, k) / k; return (a > b ? a : b) + h * h * k * .25f; }
#define BOX(x0,y0,z0,x1,y1,z1) \
  int i0 = (int)floorf((x0 - G_.ox) / G_.h), i1 = (int)ceilf((x1 - G_.ox) / G_.h), j0 = (int)floorf((y0 - G_.oy) / G_.h), j1 = (int)ceilf((y1 - G_.oy) / G_.h), k0 = (int)floorf((z0 - G_.oz) / G_.h), k1 = (int)ceilf((z1 - G_.oz) / G_.h); \
  if (i0 < 0) i0 = 0; if (j0 < 0) j0 = 0; if (k0 < 0) k0 = 0; if (i1 >= G_.nx) i1 = G_.nx - 1; if (j1 >= G_.ny) j1 = G_.ny - 1; if (k1 >= G_.nz) k1 = G_.nz - 1;
#define EACH _Pragma("omp parallel for schedule(dynamic,4)") for (int i = i0; i <= i1; i++) for (int j = j0; j <= j1; j++) for (int k_ = k0; k_ <= k1; k_++) { \
  float px = G_.ox + i * G_.h, py = G_.oy + j * G_.h, pz = G_.oz + k_ * G_.h; float *q = G_.g + ((long)i * G_.ny + j) * G_.nz + k_;
void rcone(G G_, const float *a, const float *b, float ra, float rb, float k, int op) {
  float R = fmaxf(ra, rb) + 1.6f * k + 0.02f; BOX(fminf(a[0], b[0]) - R, fminf(a[1], b[1]) - R, fminf(a[2], b[2]) - R, fmaxf(a[0], b[0]) + R, fmaxf(a[1], b[1]) + R, fmaxf(a[2], b[2]) + R)
  float bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2], l2 = bx * bx + by * by + bz * bz + 1e-12f;
  EACH float t = cl(((px - a[0]) * bx + (py - a[1]) * by + (pz - a[2]) * bz) / l2, 0, 1); float dx = px - a[0] - bx * t, dy = py - a[1] - by * t, dz = pz - a[2] - bz * t;
    *q = mixop(*q, sqrtf(dx * dx + dy * dy + dz * dz) - (ra + (rb - ra) * t), k, op); } }
void ell(G G_, const float *c, const float *r, const float *m, float k, int op) {   // m: rotation rows
  float R = fmaxf(r[0], fmaxf(r[1], r[2])) + 2.5f * k + 0.03f; BOX(c[0] - R, c[1] - R, c[2] - R, c[0] + R, c[1] + R, c[2] + R)
  EACH float x = px - c[0], y = py - c[1], z = pz - c[2]; float u = (m[0] * x + m[1] * y + m[2] * z) / r[0], v = (m[3] * x + m[4] * y + m[5] * z) / r[1], w = (m[6] * x + m[7] * y + m[8] * z) / r[2];
    float a = sqrtf(u * u + v * v + w * w) + 1e-9f, b = sqrtf(u * u / (r[0] * r[0]) + v * v / (r[1] * r[1]) + w * w / (r[2] * r[2])) + 1e-9f; *q = mixop(*q, a * (a - 1) / b, k, op); } }
void rbox(G G_, const float *c, const float *r, const float *m, float rd, float k, int op) {
  float R = sqrtf(r[0] * r[0] + r[1] * r[1] + r[2] * r[2]) + rd + k + 0.02f; BOX(c[0] - R, c[1] - R, c[2] - R, c[0] + R, c[1] + R, c[2] + R)
  EACH float x = px - c[0], y = py - c[1], z = pz - c[2]; float u = fabsf(m[0] * x + m[1] * y + m[2] * z) - r[0] + rd, v = fabsf(m[3] * x + m[4] * y + m[5] * z) - r[1] + rd, w = fabsf(m[6] * x + m[7] * y + m[8] * z) - r[2] + rd;
    float mu = fmaxf(u, 0), mv = fmaxf(v, 0), mw = fmaxf(w, 0); *q = mixop(*q, sqrtf(mu * mu + mv * mv + mw * mw) + fminf(fmaxf(u, fmaxf(v, w)), 0) - rd, k, op); } }
// a strip or lock along a line of points: half width w, half thickness t, face normal n at each point; gr grooves across the width, gd deep.
// The pieces of one strip are joined first and pressed into the clay once, so joints leave no ribs. N == 0 gives a round tube of radius T.
void strip(G G_, const float *P, const float *N, const float *W, const float *T, int n, float gr, float gd, float k, int op) {
  float lo[3] = {1e9, 1e9, 1e9}, hi[3] = {-1e9, -1e9, -1e9}, R = 0; for (int s = 0; s < n; s++) { for (int c = 0; c < 3; c++) { lo[c] = fminf(lo[c], P[s * 3 + c]); hi[c] = fmaxf(hi[c], P[s * 3 + c]); } R = fmaxf(R, fmaxf(W[s], T[s])); } R += 1.5f * k + 0.008f;
  BOX(lo[0] - R, lo[1] - R, lo[2] - R, hi[0] + R, hi[1] + R, hi[2] + R)
  EACH float best = 1e9f, bd = 1e9f; int bs = 0; float bt = 0;
    for (int s = 0; s < n - 1; s++) { const float *a = P + s * 3, *b = a + 3; float bx = b[0] - a[0], by = b[1] - a[1], bz = b[2] - a[2]; float t = cl(((px - a[0]) * bx + (py - a[1]) * by + (pz - a[2]) * bz) / (bx * bx + by * by + bz * bz + 1e-12f), 0, 1); float dx = px - a[0] - bx * t, dy = py - a[1] - by * t, dz = pz - a[2] - bz * t, q2 = dx * dx + dy * dy + dz * dz;
      if (!N) { float d = sqrtf(q2) - (T[s] + (T[s + 1] - T[s]) * t); if (d < best) best = d; } else if (q2 < bd) { bd = q2; bs = s; bt = t; } }
    if (N) { if (bd > R * R * 1.2f) continue; int s = bs; float t = bt; const float *a = P + s * 3, *b = a + 3, *p_ = s ? a - 3 : a, *q_ = s < n - 2 ? b + 3 : b;
      float ux = (b[0] - p_[0]) * (1 - t) + (q_[0] - a[0]) * t, uy = (b[1] - p_[1]) * (1 - t) + (q_[1] - a[1]) * t, uz = (b[2] - p_[2]) * (1 - t) + (q_[2] - a[2]) * t, ul = 1 / (sqrtf(ux * ux + uy * uy + uz * uz) + 1e-9f); ux *= ul; uy *= ul; uz *= ul;   // smooth direction along the strip
      const float *na = N + s * 3, *nb = na + 3; float nx = na[0] + (nb[0] - na[0]) * t, ny = na[1] + (nb[1] - na[1]) * t, nz = na[2] + (nb[2] - na[2]) * t, dn = nx * ux + ny * uy + nz * uz; nx -= dn * ux; ny -= dn * uy; nz -= dn * uz; float nl = 1 / (sqrtf(nx * nx + ny * ny + nz * nz) + 1e-9f); nx *= nl; ny *= nl; nz *= nl;
      float sx = uy * nz - uz * ny, sy = uz * nx - ux * nz, sz = ux * ny - uy * nx, dx = px - a[0] - (b[0] - a[0]) * t, dy = py - a[1] - (b[1] - a[1]) * t, dz = pz - a[2] - (b[2] - a[2]) * t;
      float w = W[s] + (W[s + 1] - W[s]) * t + 1e-5f, th = T[s] + (T[s + 1] - T[s]) * t + 1e-5f, u = dx * sx + dy * sy + dz * sz, v = dx * nx + dy * ny + dz * nz, al = fabsf(dx * ux + dy * uy + dz * uz); if ((s > 0 || t > 0) && (s < n - 2 || t < 1)) al = 0;
      float uu = u / w, vv = v / th, e = sqrtf(uu * uu + vv * vv) + 1e-6f, r = sqrtf(u * u + v * v), d = r > 1e-6f ? r * (1 - 1 / e) : -th; if (d < -th) d = -th; if (al > 0) d = d > 0 ? sqrtf(d * d + al * al) : fmaxf(d, al - .3f * th);
      if (gr > 0) d += gd * (.5f - .5f * cosf(gr * 3.14159f * (uu + 1))) * cl(1.3f - fabsf(uu), 0, 1);
      best = d; }
    *q = mixop(*q, best, k, op); } }
// a body turned like a pot, but with an oval, boxy cross-section that can lean: rows of y, cx, cz, rx, rz(front), rz(back), power
void turned(G G_, const float *Y, const float *T, int n, float k, int op) {
  float R = 0; for (int s = 0; s < n; s++) { R = fmaxf(R, fabsf(T[s * 6]) + T[s * 6 + 2]); R = fmaxf(R, fabsf(T[s * 6 + 1]) + fmaxf(T[s * 6 + 3], T[s * 6 + 4])); } R += k + 0.04f;
  BOX(-R, Y[0] - k - 0.03f, -R, R, Y[n - 1] + k + 0.03f, R)
  EACH float y = cl(py, Y[0], Y[n - 1]); int s = 0; while (s < n - 2 && Y[s + 1] < y) s++; float t = (y - Y[s]) / (Y[s + 1] - Y[s]); t = t * t * (3 - 2 * t) * .5f + t * .5f; float v[6]; for (int c = 0; c < 6; c++) v[c] = T[s * 6 + c] + (T[s * 6 + 6 + c] - T[s * 6 + c]) * t;
    float x = px - v[0], z = pz - v[1], rz = z > 0 ? v[3] : v[4]; float e = powf(powf(fabsf(x) / v[2], v[5]) + powf(fabsf(z) / rz, v[5]), 1 / v[5]) + 1e-6f, r = sqrtf(x * x + z * z); float d = r > 1e-5f ? r * (1 - 1 / e) : -fminf(v[2], rz); d = fmaxf(d, -fminf(v[2], rz));
    float cap = fmaxf(Y[0] - py, py - Y[n - 1]); d = d > 0 && cap > 0 ? sqrtf(d * d + cap * cap) : fmaxf(d, cap); *q = mixop(*q, d, k, op); } }
static inline float hs(int x, int y, int z) { unsigned h = x * 374761393u + y * 668265263u + z * 2147483647u; h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffffff) / 16777215.f; }
static float vn(float x, float y, float z) { int a = (int)floorf(x), b = (int)floorf(y), c = (int)floorf(z); x -= a; y -= b; z -= c; x = x * x * (3 - 2 * x); y = y * y * (3 - 2 * y); z = z * z * (3 - 2 * z);
#define L(p, q, t) ((p) + ((q) - (p)) * (t))
  return L(L(L(hs(a, b, c), hs(a + 1, b, c), x), L(hs(a, b + 1, c), hs(a + 1, b + 1, c), x), y), L(L(hs(a, b, c + 1), hs(a + 1, b, c + 1), x), L(hs(a, b + 1, c + 1), hs(a + 1, b + 1, c + 1), x), y), z); }
void fbm(const float *P, float *out, long n, int oct) {
#pragma omp parallel for
  for (long i = 0; i < n; i++) { float s = 0, a = .5f, f = 1, w = 0; for (int o = 0; o < oct; o++) { s += a * vn(P[i * 3] * f + o * 7.3f, P[i * 3 + 1] * f + o * 3.1f, P[i * 3 + 2] * f - o * 5.7f); w += a; a *= .5f; f *= 2.03f; } out[i] = s / w; } }
