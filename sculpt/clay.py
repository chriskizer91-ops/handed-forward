# Python side of the clay tool: a grid you press shapes into, mesh it, colour it, look at it.
import ctypes, os, numpy as np, math
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
L = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libclay.so')); F = ctypes.c_float; VP = ctypes.c_void_p
class GS(ctypes.Structure): _fields_ = [('g', VP), ('nx', ctypes.c_int), ('ny', ctypes.c_int), ('nz', ctypes.c_int), ('ox', F), ('oy', F), ('oz', F), ('h', F)]
def f32(a): return np.ascontiguousarray(a, np.float32)
I3 = np.eye(3)
def rot(ax=0, ay=0, az=0):   # degrees; returns rows of the local axes
    a, b, c = np.radians([ax, ay, az]); X = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return (Y @ X @ Z).T
def unit(v): v = np.asarray(v, float); return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)
class Clay:
    def __init__(s, lo, hi, h):
        s.lo = np.array(lo, float); s.h = h; s.n = (np.ceil((np.array(hi) - s.lo) / h).astype(int) + 1); s.g = np.full(tuple(s.n), 0.3, np.float32)
    def _G(s): return GS(s.g.ctypes.data, *[int(v) for v in s.n], *[F(v) for v in s.lo], F(s.h))
    def cone(s, a, b, ra, rb=None, k=0.0, cut=False): a, b = f32(a), f32(b); L.rcone(s._G(), VP(a.ctypes.data), VP(b.ctypes.data), F(ra), F(rb if rb is not None else ra), F(k), int(cut)); return s
    def ball(s, c, r, k=0.0, cut=False): return s.cone(c, np.asarray(c, float) + 1e-6, r, r, k, cut)
    def ell(s, c, r, m=I3, k=0.0, cut=False): c, r, m = f32(c), f32(r), f32(m); L.ell(s._G(), VP(c.ctypes.data), VP(r.ctypes.data), VP(m.ctypes.data), F(k), int(cut)); return s
    def box(s, c, r, m=I3, rd=0.004, k=0.0, cut=False): c, r, m = f32(c), f32(r), f32(m); L.rbox(s._G(), VP(c.ctypes.data), VP(r.ctypes.data), VP(m.ctypes.data), F(rd), F(k), int(cut)); return s
    def tube(s, pts, r, k=0.0, cut=False):
        P = f32(pts); n = len(P); T = f32(np.broadcast_to(r, n)); L.strip(s._G(), VP(P.ctypes.data), VP(0), VP(T.ctypes.data), VP(T.ctypes.data), n, F(0), F(0), F(k), int(cut)); return s
    def strip(s, P, N, W, T, gr=0, gd=0, k=0.0, cut=False):
        P = np.asarray(P, float); n = len(P); N = np.broadcast_to(N, (n, 3)); P, N, W, T = f32(P), f32(N), f32(np.broadcast_to(W, n)), f32(np.broadcast_to(T, n)); L.strip(s._G(), VP(P.ctypes.data), VP(N.ctypes.data), VP(W.ctypes.data), VP(T.ctypes.data), n, F(gr), F(gd), F(k), int(cut)); return s
    def turned(s, rows, k=0.0, cut=False): r = np.asarray(rows, float); Y, T = f32(r[:, 0]), f32(r[:, 1:]); L.turned(s._G(), VP(Y.ctypes.data), VP(T.ctypes.data), len(r), F(k), int(cut)); return s
    # sub-box access for hand-written shapes: returns the slice and its coordinates
    def part(s, lo, hi):
        a = np.clip(np.floor((np.array(lo) - s.lo) / s.h).astype(int), 0, s.n - 1); b = np.clip(np.ceil((np.array(hi) - s.lo) / s.h).astype(int) + 1, 1, s.n); sl = tuple(slice(int(p), int(q)) for p, q in zip(a, b))
        ax = [(s.lo[i] + s.h * np.arange(a[i], b[i])).astype(np.float32) for i in range(3)]; return sl, np.meshgrid(*ax, indexing='ij')
    def all(s): return s.part(s.lo, s.lo + s.h * (s.n - 1))
    def field(s, fn, step=24):   # fn(X, Y, Z, g) -> new g, worked through in slices to save memory
        for i in range(0, int(s.n[0]), step):
            sl = slice(i, min(i + step, int(s.n[0]))); ax = [(s.lo[a] + s.h * np.arange(s.n[a])).astype(np.float32) for a in range(3)]; X, Y, Z = np.meshgrid(ax[0][sl], ax[1], ax[2], indexing='ij'); s.g[sl] = fn(X, Y, Z, s.g[sl])
        return s
    def at(s, P, vol=None): c = ((np.asarray(P) - s.lo) / s.h).T; return ndi.map_coordinates(s.g if vol is None else vol, c, order=1, mode='nearest')
    def grad(s, P, e=None):
        e = e or s.h * 2; P = np.asarray(P, float); return unit(np.stack([s.at(P + d) - s.at(P - d) for d in np.eye(3) * e], -1))
    def snap(s, P, off=0.0, it=4):
        P = np.array(P, float).reshape(-1, 3)
        for _ in range(it): P = P - s.grad(P) * (s.at(P) - off)[:, None]
        return P
    def front(s, x, y, sign=1):   # where a straight line from the front (or back) first meets the surface
        z = np.arange(s.lo[2] + s.h * (s.n[2] - 1), s.lo[2], -s.h * .5) if sign > 0 else np.arange(s.lo[2], s.lo[2] + s.h * (s.n[2] - 1), s.h * .5); x, y = np.broadcast_arrays(np.atleast_1d(x), np.atleast_1d(y)); out = []
        for a, b in zip(x, y): v = s.at(np.c_[np.full(len(z), a), np.full(len(z), b), z]); i = np.argmax(v < 0); t = v[i - 1] / (v[i - 1] - v[i] + 1e-9) if i > 0 else 0; out.append((a, b, z[max(i - 1, 0)] + (z[i] - z[max(i - 1, 0)]) * t))
        return np.array(out, float)
    def crease(s, q, depth, width):   # a soft groove of a given depth and half-width along a line on the surface
        q = np.asarray(q, float); depth = np.broadcast_to(depth, len(q)); r = width; k = width * 0.9; g = s.grad(q); return s.tube(s.snap(q) + g * (r + k * .25 - depth)[:, None], r, k=k, cut=True)
    def mesh(s, cav=(0.004, 0.012)):
        v, f, n, _ = marching_cubes(s.g, 0.0, step_size=1, gradient_direction='ascent'); P = v * s.h + s.lo
        c = {}
        for r in cav: b = ndi.gaussian_filter(s.g, r / s.h, truncate=2.5); c[r] = np.clip(ndi.map_coordinates(b, v.T, order=1) / (r * 0.5), -1, 1).astype(np.float32); del b   # below zero in creases, above on edges
        return Mesh(P.astype(np.float32), f[:, [0, 2, 1]].astype(np.int32), c)
class Mesh:
    def __init__(s, P, F_, cav=None): s.P, s.F, s.cav = P, F_, cav or {}; s.C = None; s.N = None; s.fix()
    def fix(s):   # outward normals
        s.normals()
        return s
    def normals(s):
        P, F_ = s.P, s.F; fn = np.cross(P[F_[:, 1]] - P[F_[:, 0]], P[F_[:, 2]] - P[F_[:, 0]]); N = np.zeros_like(P)
        for i in range(3): N[:, 0] += np.bincount(F_[:, i], fn[:, 0], len(P)); N[:, 1] += np.bincount(F_[:, i], fn[:, 1], len(P)); N[:, 2] += np.bincount(F_[:, i], fn[:, 2], len(P))
        s.N = unit(N).astype(np.float32); return s.N
    def push(s, d): s.P = (s.P + s.N * np.asarray(d, np.float32)[:, None]).astype(np.float32); s.normals(); return s
    def biggest(s, keep=0.02):
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        F_ = s.F; m = coo_matrix((np.ones(len(F_) * 2, np.int8), (np.r_[F_[:, 0], F_[:, 1]], np.r_[F_[:, 1], F_[:, 2]])), shape=(len(s.P),) * 2); n, lab = connected_components(m, directed=False); cnt = np.bincount(lab); ok = cnt >= cnt.max() * keep; vk = ok[lab]; idx = np.cumsum(vk) - 1
        s.F = idx[F_[vk[F_[:, 0]]]].astype(np.int32); s.P = s.P[vk]; s.cav = {k: v[vk] for k, v in s.cav.items()}; s.N = s.N[vk]; s.C = s.C[vk] if s.C is not None else None; return s
def noise(P, f=1.0, oct=4, off=0): Q = f32(np.asarray(P) * f + off); o = np.zeros(len(Q), np.float32); L.fbm(VP(Q.ctypes.data), VP(o.ctypes.data), ctypes.c_long(len(Q)), oct); return o
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def srgb(h): h = h.lstrip('#'); v = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]); return v
def mixc(a, b, t): t = np.asarray(t)[..., None]; return np.asarray(a) * (1 - t) + np.asarray(b) * t
def curve(pts, n=24):   # smooth line through points
    p = np.asarray(pts, float); q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); out = []
    m = len(p) - 1
    for t in np.linspace(0, m, n):
        i = min(int(t), m - 1); u = t - i; a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]; out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)
