#include <math.h>
// for each point: is it the nearest thing along this direction? (depth buffer lookups)
void seen(const float *S, long n, const float *Z, int W, int H, float bias, const float *cosw, float *acc, float *wt) { for (long i = 0; i < n; i++) { if (cosw[i] <= 0.02f) continue; int x = (int)S[i * 3], y = (int)S[i * 3 + 1]; wt[i] += cosw[i]; if (x < 0 || y < 0 || x >= W || y >= H) { acc[i] += cosw[i]; continue; } if (S[i * 3 + 2] <= Z[(long)y * W + x] + bias) acc[i] += cosw[i]; } }
