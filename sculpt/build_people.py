# Sculpt-and-bake pipeline for the people of Handed Forward.
# Each character is built from parts that match the game's rig (one part per moving joint).
# Every part gets a low-poly game mesh and a high-poly sculpt (well over a million triangles in total);
# colour, normal and shadow detail are baked from the sculpt onto one shared texture atlas.
# Run:  python3 build_people.py eli    (or june)
import bpy, bmesh, math, sys, os, json, time
import numpy as np
from math import pi

CH = sys.argv[1] if len(sys.argv) > 1 else 'eli'
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')
os.makedirs(OUT, exist_ok=True)
RES = int(os.environ.get('RES', 2048))
LEVEL_BOOST = int(os.environ.get('LEVEL_BOOST', 0))
t0 = time.time()
def log(*a): print(f'[{time.time() - t0:6.1f}s]', *a, flush=True)

# ------------------------------------------------------------------ maths helpers (three.js coordinates: y up, z toward the viewer)
def T2B(a): return np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)
def B2T(a): return np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1)
def sm(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def gss(P, c, s): d = (P - np.array(c)) / np.array(s); return np.exp(-np.sum(d * d, 1))
def srgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]) ** 2.2
def _h(ix, iy, iz):
    h = (ix * np.int64(73856093)) ^ (iy * np.int64(19349663)) ^ (iz * np.int64(83492791))
    h = (h ^ (h >> 13)) * np.int64(1274126177); h = h ^ (h >> 16)
    return (h & 0xffff).astype(np.float64) / 65535.0
def vnoise(P):
    i = np.floor(P).astype(np.int64); f = P - i; u = f * f * (3 - 2 * f); acc = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
                acc = acc + w * _h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz)
    return acc
def fbm(P, o=4):
    s, a, n = 0, 0.5, 0
    for k in range(o): s = s + a * vnoise(P * (2.03 ** k) + k * 7.1); n += a; a *= 0.5
    return s / n
def mixc(a, b, t): return a * (1 - t[:, None]) + b * t[:, None]

# ------------------------------------------------------------------ mesh builders (return V (n,3), F list)
def resample(profile, n):
    p = np.array(profile, float); L = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    s = np.linspace(0, L[-1], n); return np.stack([np.interp(s, L, p[:, 0]), np.interp(s, L, p[:, 1])], 1)
def lathe(profile, segs, sx=1., sz=1., closed=False):
    V, rings = [], []
    for r, y in profile:
        if r <= 1e-6: rings.append([len(V)]); V.append((0, y, 0))
        else:
            ring = []
            for k in range(segs):
                a = 2 * pi * k / segs; ring.append(len(V)); V.append((math.sin(a) * r * sx, y, math.cos(a) * r * sz))
            rings.append(ring)
    if closed: rings.append(rings[0])
    F = []
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        if len(A) == 1 and len(B) == 1: continue
        if len(A) == 1: F += [(A[0], B[(k + 1) % segs], B[k]) for k in range(segs)]
        elif len(B) == 1: F += [(A[k], A[(k + 1) % segs], B[0]) for k in range(segs)]
        else: F += [(A[k], A[(k + 1) % segs], B[(k + 1) % segs], B[k]) for k in range(segs)]
    return np.array(V, float), F
def capsule(a, b, r, segs=12, rings=6):
    a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a)
    prof = [(0, -r)] + [(r * math.sin(t), -r * math.cos(t)) for t in np.linspace(0.2, pi / 2, rings)] + [(r * math.sin(t), L - r * math.cos(t) + 0) for t in np.linspace(pi / 2, pi - 0.2, rings)] + [(0, L + r)]
    V, F = lathe(prof, segs)
    d = (b - a) / L; up = np.array([0, 1, 0.]); ax = np.cross(up, d); s = np.linalg.norm(ax); c = up @ d
    if s > 1e-6:
        ax /= s; K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]]); Rm = np.eye(3) + K * s + K @ K * (1 - c); V = V @ Rm.T
    elif c < 0: V[:, 1] *= -1
    return V + a, F
def join(parts):
    V, F, o = [], [], 0
    for v, f in parts: V.append(v); F += [tuple(i + o for i in fa) for fa in f]; o += len(v)
    return np.concatenate(V), F

# ------------------------------------------------------------------ Blender plumbing
bpy.ops.wm.read_factory_settings(use_empty=True)
SC = bpy.context.scene; SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'
COL = SC.collection
def mk(name, V, F, loc=(0, 0, 0)):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in T2B(V)], [], F); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); COL.objects.link(ob); ob.location = tuple(T2B(np.array([loc], float))[0]); return ob
def getVN(ob):
    me = ob.data; n = len(me.vertices); co = np.zeros(n * 3); me.vertices.foreach_get('co', co); nr = np.zeros(n * 3); me.vertex_normals.foreach_get('vector', nr)
    return B2T(co.reshape(-1, 3)), B2T(nr.reshape(-1, 3))
def setV(ob, P): ob.data.vertices.foreach_set('co', T2B(P).ravel()); ob.data.update()
def subdivide(ob, levels):
    hi = ob.copy(); hi.data = ob.data.copy(); hi.name = ob.name + '_hi'; COL.objects.link(hi)
    m = hi.modifiers.new('S', 'SUBSURF'); m.levels = m.render_levels = levels; m.quality = 3
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(hi.evaluated_get(dg)); hi.modifiers.clear(); old = hi.data; hi.data = me; bpy.data.meshes.remove(old)
    return hi
def set_colors(ob, C):
    me = ob.data; a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[C, np.ones(len(C))].ravel())
    mat = bpy.data.materials.new(ob.name + '_m'); nt = mat.node_tree
    at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'Col'; bs = nt.nodes['Principled BSDF']; nt.links.new(at.outputs['Color'], bs.inputs['Base Color'])
    me.materials.clear(); me.materials.append(mat)

# ------------------------------------------------------------------ the characters
def person(cfg):
    H = {}  # name -> dict(pivot, low builder, shape fn, detail fn, levels, uvscale, rough)
    age = cfg['age']
    # ---------- head
    def head_low():
        prof = [(0.19 * math.sin(t), 0.19 * 1.05 * math.cos(t)) for t in np.linspace(pi, 0, 42)]
        V, F = lathe(prof, 64, sx=0.95)
        y = V[:, 1]; V[:, 0] *= 1 - 0.13 * sm(-0.02, -0.19, y); V[:, 2] += 0.012 * sm(-0.05, -0.19, y) * (V[:, 2] > 0)
        return V, F
    E = cfg['eye']
    def head_shape(P, N, fine, a=age):
        x, y, z = P.T; fr = sm(0.02, 0.12, z)
        d = 0
        d += cfg['nose'] * gss(P, (0, -0.012, 0.19), (0.016, 0.04, 0.03)) + 0.022 * cfg['nose'] / 0.03 * gss(P, (0, -0.04, 0.19), (0.016, 0.014, 0.03))
        d += 0.012 * gss(P, (0.018, -0.042, 0.18), (0.012, 0.01, 0.02)) + 0.012 * gss(P, (-0.018, -0.042, 0.18), (0.012, 0.01, 0.02))
        d += cfg['brow'] * np.exp(-((y - 0.052) / 0.016) ** 2) * sm(0.11, 0.02, np.abs(x)) * fr
        for s in (-1, 1):
            d -= 0.02 * gss(P, (s * E[0], E[1], E[2] + 0.02), (0.03, 0.022, 0.03))
            d += 0.01 * gss(P, (s * 0.1, -0.015, 0.14), (0.04, 0.03, 0.05))
            ear = gss(P, (s * 0.178, 0.0, -0.01), (0.03, 0.045, 0.035)); d += 0.03 * ear
            ri = np.hypot(x - s * E[0], (y - E[1]) * 1.15); up_ = y > E[1] - 0.004
            d += fr * np.exp(-((ri - 0.024) / 0.0075) ** 2) * np.where(up_, 0.010, 0.005)
            d -= fr * 0.006 * np.exp(-((ri - 0.035) / 0.006) ** 2) * up_
        d += 0.012 * gss(P, (0, -0.15, 0.15), (0.04, 0.03, 0.04)) + 0.006 * gss(P, (0, -0.09, 0.18), (0.03, 0.012, 0.02))
        if fine:
            for s in (-1, 1):
                d -= 0.006 * gss(P, (s * 0.012, -0.05, 0.19), (0.006, 0.004, 0.01))
                ear2 = gss(P, (s * 0.19, 0.0, -0.005), (0.012, 0.026, 0.018)); d -= 0.012 * ear2
                cx, cy = s * 0.105, 0.02; ang = np.arctan2(y - cy, x - cx); rr = np.hypot(x - cx, y - cy)
                d -= a * 0.0016 * (np.cos(ang * 9) > 0.6) * sm(0.012, 0.02, rr) * sm(0.05, 0.03, rr) * (np.abs(x) > 0.09) * fr
                t = np.clip((y + 0.04) / -0.065, 0, 1); lx = s * (0.03 + 0.03 * t); d -= a * 0.0035 * np.exp(-((x - lx) / 0.004) ** 2) * (y < -0.035) * (y > -0.11) * fr
            d -= a * 0.0012 * (np.sin(y * 280) > 0.55) * sm(0.075, 0.09, y) * sm(0.135, 0.12, y) * sm(0.1, 0.06, np.abs(x)) * fr
            d += 0.0004 * (fbm(P * 260, 2) - 0.5)
            d -= 0.0025 * np.exp(-((y + 0.088) / 0.003) ** 2) * sm(0.04, 0.02, np.abs(x)) * fr
        return d
    def head_color(P):
        x, y, z = P.T; c = np.tile(srgb(cfg['skin']), (len(P), 1))
        red = 0.5 * gss(P, (0, -0.04, 0.19), (0.02, 0.02, 0.04)) + 0.35 * (gss(P, (0.1, -0.03, 0.15), (0.035, 0.03, 0.05)) + gss(P, (-0.1, -0.03, 0.15), (0.035, 0.03, 0.05))) + 0.4 * (gss(P, (0.18, 0, -0.01), (0.03, 0.05, 0.04)) + gss(P, (-0.18, 0, -0.01), (0.03, 0.05, 0.04)))
        c = mixc(c, srgb(cfg['flush']), np.clip(red, 0, 1) * 0.55)
        lip = gss(P, (0, -0.092, 0.18), (0.028, 0.009, 0.03)); c = mixc(c, srgb(cfg['lip']), lip * 0.7)
        c *= (0.94 + 0.1 * fbm(P * 90, 3))[:, None]
        return c
    def eyes_low():
        parts = []
        for s_ in (-1, 1):
            v, f = lathe([(0.024 * math.sin(t), 0.024 * math.cos(t)) for t in np.linspace(pi, 0, 14)], 20)
            # turn the lathe so its pole points forward (+z), then place it in the socket
            v = np.c_[v[:, 0], v[:, 2], v[:, 1]]; f = [tuple(reversed(ff)) for ff in f]
            v += np.array([s_ * E[0], E[1], E[2] - 0.006]); parts.append((v, f))
        return join(parts)
    def eyes_color(P):
        x, y, z = P.T; c = np.tile(srgb('#efe8df'), (len(P), 1)); ex = np.abs(x) - E[0]; r = np.hypot(ex, y - E[1])
        c[r < 0.011] = srgb('#6a4026'); c[r < 0.005] = srgb('#120c0a'); return c
    H['head'] = dict(pivot=(0, cfg['hip'] + 0.95, 0), low=head_low, shape=lambda P, N: head_shape(P, N, False), detail=lambda P, N: head_shape(P, N, True), color=head_color, levels=4, uv=2.0)
    # ---------- hair (and beard, brows): a shell lifted off the head where hair grows
    def hair_low():
        drawn = bool(os.environ.get('PAINT') and cfg.get('paint')); hair_keep = None
        prof = [(0.19 * math.sin(t), 0.19 * 1.05 * math.cos(t)) for t in np.linspace(pi, 0, 64 if drawn else 44)]
        V, F = lathe(prof, 104 if drawn else 72, sx=0.95); y = V[:, 1]; V[:, 0] *= 1 - 0.13 * sm(-0.02, -0.19, y); V[:, 2] += 0.012 * sm(-0.05, -0.19, y) * (V[:, 2] > 0)
        S = V.copy(); Nn = S / np.linalg.norm(S, axis=1, keepdims=True); th = cfg['hairfn'](S)
        if os.environ.get('PAINT') and cfg.get('paint'):
            # hair, beard and brows grow where the drawing has them
            sys.path.insert(0, os.path.join(HERE, 'paint')); from painter import drawn_hairness
            hn = drawn_hairness(os.environ['PAINT'], E, cfg['paint']['eyeF'], cfg['paint']['eyeSX'], S, Nn, cfg['paint'].get('hairKind', 'dark'))
            fr_ = sm(0.06, 0.13, S[:, 2]); brow_ = fr_ * sm(E[1] + 0.012, E[1] + 0.022, S[:, 1]) * sm(E[1] + 0.06, E[1] + 0.05, S[:, 1])
            beard_ = sm(E[1] - 0.05, E[1] - 0.09, S[:, 1]) * sm(-0.08, 0.0, S[:, 2])
            T_ = cfg['paint'].get('hairT', 0.021) + 0.012 * beard_ * (cfg.get('beardDrop', 0) > 0); T_ = T_ + (0.009 - T_) * brow_   # brows are thin
            hs = cfg['paint'].get('_hs')
            T_ = T_ + cfg['paint'].get('bob', 0) * sm(0.02, -0.1, S[:, 1]) * sm(0.08, 0.15, np.abs(S[:, 0]))   # a bob: fuller at the sides, down to the jaw
            hn = hn * sm(cfg['paint'].get('hairBottom', -9) - 0.02, cfg['paint'].get('hairBottom', -9) + 0.01, S[:, 1])   # the bob ends at the jaw
            lo_, hi_ = cfg['paint'].get('hairRamp', (0.35, 0.85)); th = T_ * sm(lo_, hi_, hn) - 0.012 * sm(lo_ + 0.05, lo_ - 0.2, hn); hair_keep = hn > 0.12
            low_side = sm(-0.15, -0.18, S[:, 1]) * sm(0.1, 0.06, S[:, 2]) * (cfg.get('beardDrop', 0) > 0); th = th * (1 - low_side) - 0.012 * low_side   # never push hair out through the collar   # no hair: tucked just under the skin, so the hairline is a smooth curve
        Sd = S + Nn * head_shape(S, Nn, False)[:, None]
        V = Sd + Nn * (th - 0.004)[:, None] + np.array([0, -1, 0]) * (cfg.get('beardDrop', 0) * gss(S, (0, -0.17, 0.12), (0.07, 0.04, 0.06)))[:, None]
        V[:, 1] -= cfg.get('beardDrop', 0) * 0.7 * vnoise(np.c_[S[:, 0] * 45, S[:, 0] * 0, S[:, 2] * 45]) * sm(-0.11, -0.19, S[:, 1]) * (S[:, 2] > -0.05)
        hl = cfg.get('hairLen', 0); V[:, 1] -= hl * sm(0.0, -0.19, S[:, 1]) * sm(0.1, -0.02, S[:, 2]); V[:, [0, 2]] *= (1 + 0.25 * hl * sm(0.0, -0.19, S[:, 1]) * sm(0.1, -0.02, S[:, 2]))[:, None]
        keep = (th > 0.003) | (drawn and hair_keep); F2 = [f for f in F if any(keep[i] for i in f)]
        used = sorted({i for f in F2 for i in f}); m = {o: n for n, o in enumerate(used)}
        parts = [(V[used], [tuple(m[i] for i in f) for f in F2])]
        bw = cfg['browW']
        for sx_ in (() if (os.environ.get('PAINT') and cfg.get('paint')) else (-1, 1)):
            ex, ey, ez = cfg['eye']; pts = []
            for t in np.linspace(-1, 1, 15):
                x_ = sx_ * (ex + t * 0.032); y_ = ey + 0.036 + 0.008 * (1 - t * t) - 0.004 * t * sx_ * sx_
                z_ = np.sqrt(max(1e-6, (0.19 ** 2) - (x_ / 0.95) ** 2 - (y_ / 1.05) ** 2)) + 0.004
                pts.append((x_, y_, z_))
            for a_, b_ in zip(pts[:-1], pts[1:]): parts.append(capsule(a_, b_, bw * (1.0 - 0.3 * abs(a_[0] - sx_ * ex) / 0.032), 8, 3))
        return join(parts)
    def hair_strands(P):
        # clumps and strands: 3D noise stretched along the fall of the hair (and waved by the curl), so there is no regular stripe
        x, y, z = P.T; cu = cfg['hairCurl']; wv = 0.012 * np.sin(y * cu * 9 + 3 * fbm(P * 5, 2))
        q = np.c_[(x + wv) * 34, y * 5, (z + wv) * 34]; cl = sm(0.3, 0.75, fbm(q, 4))
        q2 = np.c_[(x + wv) * 150, y * 14, (z + wv) * 150] + 7.0; st = fbm(q2, 3)
        return cl, st
    def hair_detail(P, N):
        x, y, z = P.T; u = np.arctan2(x, z)
        cl, st = hair_strands(P)
        return 0.0055 * (cl - 0.5) + 0.0016 * (st - 0.5) + 0.002 * (fbm(P * 13, 3) - 0.5)
    def hair_color(P):
        cl, g = hair_strands(P)
        c = np.tile(srgb('#d9d2c6'), (len(P), 1)); c *= (0.6 + 0.32 * cl + 0.12 * g + 0.08 * fbm(P * 20, 3))[:, None]; return c
    H['eyes'] = dict(pivot=H['head']['pivot'], low=eyes_low, shape=None, detail=lambda P, N: 0 * P[:, 0], color=eyes_color, levels=2, uv=1.2)
    H['hair'] = dict(pivot=H['head']['pivot'], low=hair_low, shape=None, detail=hair_detail, color=hair_color, levels=3, uv=1.6)
    # ---------- hat
    if cfg.get('hat'):
        def hat_low():
            crown = lathe(resample([(0.163, 0.1), (0.166, 0.15), (0.162, 0.22), (0.148, 0.285), (0.11, 0.312), (0.05, 0.302), (0, 0.29)], 18), 48, sz=1.12)
            brim = lathe([(0.15, 0.104), (0.24, 0.1), (0.3, 0.103), (0.316, 0.112), (0.304, 0.121), (0.24, 0.115), (0.15, 0.118), (0.15, 0.104)], 64, sz=1.08)
            band = lathe([(0.168, 0.112), (0.171, 0.116), (0.171, 0.152), (0.166, 0.157)], 48, sz=1.12)
            V, F = join([crown, brim, band]); x, y, z = V.T
            r = np.hypot(x, z); out = r > 0.2; V[:, 1] += out * (0.028 * (x / 0.3) ** 2 - 0.012 * np.maximum(z, 0) / 0.3)
            top = y > 0.2; V[:, 1] -= top * 0.035 * np.exp(-(x / 0.035) ** 2) * sm(0.2, 0.3, y)
            V[:, 0] *= 1 - (top * (z > 0)) * 0.16 * sm(0.0, 0.15, z) * sm(0.2, 0.29, y)
            return V, F
        def hat_detail(P, N):
            x, y, z = P.T; d = 0.0005 * (fbm(P * 220, 2) - 0.5)
            band = (y > 0.11) & (y < 0.155) & (np.hypot(x, z / 1.12) < 0.18); ang = np.arctan2(x, z)
            d += band * 0.0008 * (np.sin(ang * 120) > 0.3) * (np.abs(y - 0.148) < 0.002)
            d += 0.01 * gss(P, (-0.168, 0.135, 0.02), (0.012, 0.016, 0.03))
            return d
        def hat_color(P):
            x, y, z = P.T; c = np.tile(srgb(cfg['hatCol']), (len(P), 1)); band = (y > 0.108) & (y < 0.156) & (np.hypot(x, z / 1.12) < 0.176)
            c[band] = srgb(cfg['bandCol']); c *= (0.9 + 0.15 * fbm(P * 120, 2))[:, None]; return c
        H['hat'] = dict(pivot=H['head']['pivot'], low=hat_low, shape=None, detail=hat_detail, color=hat_color, levels=3, uv=1.0)
    # ---------- coat (torso)
    hip = cfg['hip']
    def torso_low():
        V, F = lathe(resample(cfg['coatProf'], 38), 72, sz=cfg['coatSz'])
        return V, F
    def lapel_mask(P):
        x, y, z = P.T; s = np.sign(x); lx = 0.02 + (y - 0.3) / 0.4 * 0.06
        return (z > 0.05) * sm(0.28, 0.33, y) * sm(0.72, 0.66, y) * sm(lx + 0.003, lx - 0.003, np.abs(x)) * (np.abs(x) > 0.004)
    def torso_shape(P, N, fine):
        x, y, z = P.T; ang = np.arctan2(x, z)
        d = 0.024 * lapel_mask(P) + 0.03 * np.exp(-((y - 0.72) / 0.025) ** 2)
        d += 0.007 * sm(-0.05, -0.31, y) * np.sin(ang * 9 + 2 * fbm(P * 3, 2))
        for by in cfg['buttons']: d += 0.009 * gss(P, (0.035, by, 0.3), (0.013, 0.013, 0.2)) * (z > 0)
        for s in (-1, 1): d += 0.006 * ((np.abs(x - s * 0.19) < 0.07) & (y > -0.03) & (y < 0.035) & (z > 0.12))
        if fine:
            d += 0.003 * (x > 0) * (z > 0) * sm(0.008, 0.0, np.abs(x)) * (y < 0.3)
            d -= 0.004 * (z < 0) * np.exp(-(x / 0.004) ** 2) * (y < -0.05)
            for s in (-1, 1): d -= 0.0025 * np.exp(-((np.hypot(np.hypot(x - s * cfg['shoulderX'], y - cfg['shoulderY']), z * 0.6) - 0.1) / 0.004) ** 2) * (np.abs(x) > 0.18)
            for s in (-1, 1): d -= 0.0015 * np.exp(-((np.abs(ang) - pi / 2) / 0.012) ** 2)
            d += 0.0012 * np.sin(y * 70 + ang * 3) * sm(0.15, 0.0, y) * sm(-0.15, 0.0, y) * (z < 0)
            for by in cfg['buttons']:
                for ox, oy in ((-0.004, -0.004), (0.004, -0.004), (-0.004, 0.004), (0.004, 0.004)): d -= 0.0015 * gss(P, (0.035 + ox, by + oy, 0.3), (0.0018, 0.0018, 0.2)) * (z > 0)
            st = (np.sin(y * 900) > 0.2) * 0.0005
            d -= st * np.exp(-((np.abs(ang) - pi / 2) / 0.02) ** 2)
            d += 0.0007 * (np.sin(x * 900 + y * 900) * np.sin(x * 900 - y * 900) * 0.5 + 0.5) - 0.00035 + 0.0006 * (fbm(P * 160, 2) - 0.5)
        return d
    def torso_color(P):
        x, y, z = P.T; c = np.tile(srgb(cfg['coatCol']), (len(P), 1))
        fl = fbm(P * 140, 2); c *= (0.82 + 0.32 * fl)[:, None]; spk = (vnoise(P * 600) > 0.86); c[spk] *= 1.5
        lm = lapel_mask(P); c *= (1 - 0.18 * lm)[:, None]
        for by in cfg['buttons']: b = gss(P, (0.035, by, 0.3), (0.011, 0.011, 0.2)) * (z > 0) > 0.5; c[b] = srgb(cfg['buttonCol'])
        return c
    H['torso'] = dict(pivot=(0, hip, 0), low=torso_low, shape=lambda P, N: torso_shape(P, N, False), detail=lambda P, N: torso_shape(P, N, True), color=torso_color, levels=4 + 0, uv=1.0)
    # ---------- scarf
    def scarf_low():
        ring = lathe([(0.045 * math.sin(t) + 0.0, 0.0) for t in [0]], 4)  # placeholder unused
        R, r = cfg['scarfR'], 0.045; V, F = [], []; nU, nV = 48, 12
        for i in range(nU):
            a = 2 * pi * i / nU
            for j in range(nV):
                b = 2 * pi * j / nV; rr = R + r * math.cos(b)
                V.append((math.sin(a) * rr, cfg['scarfY'] + r * math.sin(b) * 0.8, math.cos(a) * rr * 0.9))
        for i in range(nU):
            for j in range(nV): F.append((i * nV + j, i * nV + (j + 1) % nV, ((i + 1) % nU) * nV + (j + 1) % nV, ((i + 1) % nU) * nV + j))
        tail = []
        prof = [(0.0, 0.0), (0.042, 0.01), (0.045, 0.1), (0.045, 0.24), (0.04, 0.255), (0.0, 0.262)]
        tv, tf = lathe(resample(prof, 14), 16, sx=1.0, sz=0.3)
        tv[:, 1] = -tv[:, 1]; tv += np.array([cfg['scarfTailX'], cfg['scarfY'] - 0.01, 0])
        yy = tv[:, 1]; rz = np.interp(yy, [p[1] for p in cfg['coatProf']], [p[0] for p in cfg['coatProf']]) * 0.82; tv[:, 2] += rz * cfg['coatSz'] / 0.82 + 0.022
        tv[:, 0] += (yy - cfg['scarfY']) * -0.15
        return join([(np.array(V), F), (tv, [tuple(reversed(f)) for f in tf])])
    def scarf_detail(P, N):
        x, y, z = P.T; ang = np.arctan2(x, z); d = 0.0022 * np.sin(ang * 90) + 0.0015 * np.sin(y * 260) * (y < cfg['scarfY'] - 0.06)
        d += 0.0012 * np.sin(x * 400) * (y < cfg['scarfY'] - 0.06); return d + 0.0006 * (fbm(P * 300, 2) - 0.5)
    def scarf_color(P):
        c = np.tile(srgb(cfg['scarfCol']), (len(P), 1)); c *= (0.85 + 0.2 * fbm(P * 100, 2))[:, None]
        y = P[:, 1]; stripe = (np.abs(y - (cfg['scarfY'] - 0.2)) < 0.012) | (np.abs(y - (cfg['scarfY'] - 0.17)) < 0.006); c[stripe] = srgb(cfg['scarfStripe']); return c
    H['scarf'] = dict(pivot=(0, hip, 0), low=scarf_low, shape=None, detail=scarf_detail, color=scarf_color, levels=3, uv=0.8)
    # ---------- arms
    for side, nm in ((-1, 'armL'), (1, 'armR')):
        def arm_low(side=side):
            L = cfg['armLen']
            sleeve = lathe(resample([(0, -L + 0.08), (0.052, -L + 0.082), (0.076, -L + 0.088), (0.079, -L + 0.145), (0.073, -L + 0.165), (0.077, -0.33), (0.084, -0.18), (0.09, -0.05), (0.088, 0.0), (0.076, 0.035), (0.046, 0.056), (0, 0.062)], 32), 40)
            parts = [sleeve]
            hy = -L + 0.02
            palm = lathe([(0.05 * math.sin(t), 0.054 * math.cos(t)) for t in np.linspace(pi, 0, 14)], 22, sx=0.58, sz=1.0); palm[0][:, 1] += hy; parts.append(palm)
            for k, fz in enumerate((-0.028, -0.0095, 0.0095, 0.028)):
                ln = [0.046, 0.056, 0.054, 0.042][k]; a = np.array([0, hy - 0.035, fz]); b = a + np.array([-side * 0.016, -ln, fz * 0.15])
                parts.append(capsule(a, b, 0.0135, 10, 4))
            parts.append(capsule((-side * 0.014, hy + 0.01, 0.036), (-side * 0.026, hy - 0.04, 0.058), 0.014, 10, 4))
            V, F = join(parts); V[:, 2] += 0.05 * sm(-0.24, -0.52, V[:, 1]); V[:, 0] -= side * 0.012 * sm(-0.3, -0.6, V[:, 1]); V[:, 0] += side * cfg.get('armFlare', 0) * np.maximum(0, -V[:, 1]); return V, F
        def arm_detail(P, N, side=side):
            x, y, z = P.T; L = cfg['armLen']; ang = np.arctan2(x, z); sl = y > -L + 0.085
            d = sl * (0.004 * np.sin(y * 90) * np.exp(-((y + L * 0.5) / 0.05) ** 2) * (z > 0) + 0.0007 * (np.sin(x * 900 + y * 900) * np.sin(x * 900 - y * 900) * 0.5 + 0.5) - 0.00035)
            d += sl * 0.0012 * ((np.abs(y - (-L + 0.165)) < 0.003) | (np.abs(y - (-L + 0.09)) < 0.003))
            for oy in (-L + 0.11, -L + 0.13): d += 0.003 * gss(P, (side * 0.075, oy, 0.0), (0.012, 0.006, 0.012))
            hand = ~sl; d += hand * (0.0005 * (fbm(P * 300, 2) - 0.5) - 0.0012 * (np.sin(y * 700) > 0.85))
            return d
        def arm_color(P, side=side):
            x, y, z = P.T; L = cfg['armLen']; sl = y > -L + 0.085
            c = np.tile(srgb(cfg['coatCol']), (len(P), 1)); c *= (0.82 + 0.32 * fbm(P * 140, 2))[:, None]
            sk = np.tile(srgb(cfg['skin']), (len(P), 1)) * (0.92 + 0.12 * fbm(P * 90, 2))[:, None]
            c[~sl] = sk[~sl]
            nail = (~sl) & (y < -L - 0.045) & (np.abs(x) > 0.004) ; c[nail] = mixc(c[nail], srgb('#f0c8b8'), np.full(nail.sum(), 0.4))
            for oy in (-L + 0.11, -L + 0.13): b = gss(P, (side * 0.075, oy, 0.0), (0.01, 0.006, 0.01)) > 0.5; c[b] = srgb(cfg['buttonCol'])
            return c
        H[nm] = dict(pivot=(side * cfg['shoulderX'], hip + cfg['shoulderY'], 0), low=arm_low, shape=None, detail=arm_detail, color=arm_color, levels=3, uv=1.3)
    # ---------- legs
    for side, nm in ((-1, 'legL'), (1, 'legR')):
        def leg_low(side=side):
            G = -hip
            trou = lathe(resample([(0.086, G + 0.2), (0.09, G + 0.24), (0.092, -0.4), (0.102, -0.15), (0.106, 0.0), (0.09, 0.05), (0, 0.06)], 26), 36)
            shaft = lathe(resample([(0, G + 0.06), (0.07, G + 0.065), (0.072, G + 0.12), (0.074, G + 0.24), (0.068, G + 0.25), (0, G + 0.25)], 12), 32)
            fv, ff = lathe([(0.06 * math.sin(t), 0.06 * math.cos(t)) for t in np.linspace(pi, 0, 14)], 28)
            BL = cfg.get('bootLen', 1.0); fv[:, 2] *= 1.9 * BL; fv[:, 1] *= 0.75; fv[:, 0] *= 0.98; fv += np.array([0, G + 0.055, 0.045 * BL ** 2]); fv[:, 1] = np.maximum(fv[:, 1], G + 0.018)
            sole = lathe([(0, G), (0.06, G), (0.066, G + 0.006), (0.064, G + 0.02), (0, G + 0.02)], 28); sole[0][:, 2] *= 1.95 * BL; sole[0][:, 2] += 0.047 * BL ** 2
            return join([trou, shaft, (fv, ff), sole])
        def leg_detail(P, N, side=side):
            x, y, z = P.T; G = -hip; tr = y > G + 0.2
            d = tr * (0.0016 * np.exp(-(x / 0.005) ** 2) * (z > 0) + 0.003 * np.sin(y * 70) * sm(G + 0.3, G + 0.2, y) + 0.0025 * np.sin(y * 60 + x * 30) * np.exp(-((y + 0.42) / 0.04) ** 2) * (z < 0))
            d += tr * (0.0006 * (fbm(P * 200, 2) - 0.5))
            bt = ~tr; d += bt * (0.0025 * np.sin(z * 120) * (y > G + 0.03) * (y < G + 0.09) * (z > 0.06))
            lace = bt * (z > 0.02) * (np.abs(x) < 0.03) * (y > G + 0.07) * (y < G + 0.24); d += lace * 0.002 * (np.sin((y + np.abs(x) * 1.5) * 220) > 0.5)
            d += bt * (0.0008 * (np.sin(np.arctan2(x, z - 0.047) * 80) > 0.3) * (np.abs(y - (G + 0.024)) < 0.003))
            d += bt * 0.0005 * (fbm(P * 160, 3) - 0.5)
            return d
        def leg_color(P, side=side):
            x, y, z = P.T; G = -hip; tr = y > G + 0.2
            c = np.tile(srgb(cfg['trouserCol']), (len(P), 1)) * (0.88 + 0.2 * fbm(P * 150, 2))[:, None]
            b = np.tile(srgb(cfg['bootCol']), (len(P), 1)) * (0.75 + 0.45 * fbm(P * 40, 3))[:, None]
            scuff = (z > 0.1) & (y < G + 0.09); b[scuff] *= 1.35
            c[~tr] = b[~tr]; sole = (y < G + 0.021) & ~tr; c[sole] = srgb('#1c1816')
            lace = (~tr) & (z > 0.02) & (np.abs(x) < 0.028) & (y > G + 0.07) & (y < G + 0.24) & (np.sin((y + np.abs(x) * 1.5) * 220) > 0.5); c[lace] = srgb('#c9b08a')
            return c
        H[nm] = dict(pivot=(side * cfg.get('legX', 0.12), hip, 0), low=leg_low, shape=None, detail=leg_detail, color=leg_color, levels=3, uv=1.0)
    return H

CFG = {
 'eli': dict(age=float(os.environ.get('AGE', 0.15)), hip=0.84, eye=(0.066, 0.024, 0.152), skin='#cf9673', flush='#d0705a', lip='#a9584a', nose=0.036, brow=0.014,
   hairfn=lambda S: (
     0.024 * sm(0.13, 0.1, S[:, 1]) * sm(-0.11, -0.06, S[:, 1]) * sm(0.03, -0.04, S[:, 2]) * (1 - gss(np.c_[np.abs(S[:, 0]), S[:, 1:]], (0.18, 0.0, -0.01), (0.03, 0.05, 0.04)))
     + 0.03 * sm(-0.045 - 0.035 * sm(0.1, 0.0, np.abs(S[:, 0])), -0.075 - 0.035 * sm(0.1, 0.0, np.abs(S[:, 0])), S[:, 1]) * sm(-0.06, 0.04, S[:, 2]) * (1 - 0.9 * gss(S, (0, -0.088, 0.18), (0.032, 0.012, 0.05)))
     + 0.02 * sm(0.04, -0.02, S[:, 1]) * sm(-0.11, -0.06, S[:, 1]) * sm(0.13, 0.16, np.abs(S[:, 0])) * sm(-0.05, 0.0, S[:, 2]) * (1 - gss(np.abs(S) * np.array([1, 1, 1]), (0.18, 0.0, 0.0), (0.03, 0.05, 0.04)))
     + 0.02 * gss(S, (0, -0.068, 0.19), (0.05, 0.011, 0.03))
     ),
   beardDrop=0.06, hairCurl=10, browW=0.0085, hat=True, hatCol='#4e3c2c', bandCol='#8a6a3a',
   coatProf=[(0, -0.33), (0.305, -0.33), (0.315, -0.318), (0.31, -0.15), (0.3, 0.05), (0.3, 0.2), (0.318, 0.4), (0.33, 0.5), (0.322, 0.56), (0.295, 0.63), (0.235, 0.69), (0.15, 0.74), (0.08, 0.762), (0, 0.772)], coatSz=0.72,
   paint=dict(eyeF=((268.3, 176.7), (331.7, 176.7)), eyeSX=831.7), coatCol='#36586b', buttonCol='#2a211b', buttons=(0.27, 0.15, 0.03), scarfR=0.135, scarfY=0.71, scarfTailX=0.085, scarfCol='#b5553c', scarfStripe='#e2c48a',
   armLen=0.6, shoulderX=0.272, shoulderY=0.55, armFlare=0.1, bootLen=1.3, trouserCol='#4a4036', bootCol='#3a2a20'),
 'june': dict(age=0.0, hip=0.84 * 0.95, eye=(0.059, 0.02, 0.152), paint=dict(eyeF=((266.7, 136.0), (324.0, 136.0)), eyeSX=813.3, hairKind='brown', hairT=0.034, bob=0.03, hairBottom=-0.13, hairRamp=(0.22, 0.55)), skin='#e2b08c', flush='#e08a7a', lip='#c0625a', nose=0.03, brow=0.006,
   hairfn=lambda S: (
     (0.03 * sm(-0.2, -0.12, S[:, 1]) + 0.012 * sm(0.0, 0.14, S[:, 1]))
     * (1 - sm(0.02, 0.09, S[:, 2]) * (1 - sm(0.92, 1.1, ((np.abs(S[:, 0]) / 0.118) ** 2.6 + (np.abs(S[:, 1] + 0.035) / 0.114) ** 2.6) ** (1 / 2.6))))
     * (1 - sm(-0.04, 0.03, S[:, 2]) * sm(-0.1, -0.14, S[:, 1]) * sm(0.13, 0.09, np.abs(S[:, 0])))
     ),
   beardDrop=0.0, hairCurl=4, browW=0.0055, hat=False, hairLen=0.03,
   coatProf=[(0, -0.245), (0.3, -0.245), (0.31, -0.232), (0.3, -0.12), (0.285, -0.02), (0.262, 0.1), (0.235, 0.3), (0.222, 0.45), (0.208, 0.53), (0.18, 0.6), (0.135, 0.65), (0.085, 0.69), (0, 0.705)], coatSz=0.8,
   coatCol='#8a3f45', buttonCol='#d9b46a', buttons=(0.25, 0.14, 0.03), scarfR=0.112, scarfY=0.735, scarfTailX=-0.075, scarfCol='#e0b04a', scarfStripe='#7a5a8a',
   armLen=0.58, shoulderX=0.2, shoulderY=0.53, armFlare=0.17, legX=0.105, bootLen=1.35, trouserCol='#3a3a4a', bootCol='#4a2e22'),
}
cfg = CFG[CH]
PARTS = person(cfg)

# ------------------------------------------------------------------ build lows and highs
lows, highs, total_hi = {}, {}, 0
for nm, p in PARTS.items():
    V, F = p['low']()
    lo = mk(nm, V, F, p['pivot'])
    if p['shape']:
        P, N = getVN(lo); setV(lo, P + N * p['shape'](P, N)[:, None])
    lows[nm] = lo
    hi = subdivide(lo, p['levels'] + LEVEL_BOOST)
    P, N = getVN(hi)
    d = p['detail'](P, N) - (p['shape'](P, N) if p['shape'] else 0)
    setV(hi, P + N * d[:, None])
    P2, _ = getVN(hi); set_colors(hi, p['color'](P2))
    highs[nm] = hi; total_hi += len(hi.data.polygons)
    log(nm, 'low', len(lo.data.polygons), 'faces | high', len(hi.data.polygons), 'faces')
log('TOTAL high-poly triangles ~', total_hi * 2)

# ------------------------------------------------------------------ paint from a reference sheet (front, side, back drawings)
HEADG = ('head', 'hair', 'hat', 'eyes')
def low_tris(skip=()):
    out = []
    for nm, lo in lows.items():
        if nm in skip: continue
        P, _ = getVN(lo); P = P + np.array(PARTS[nm]['pivot'])
        for p in lo.data.polygons:
            v = list(p.vertices)
            for i in range(1, len(v) - 1): out.append(P[[v[0], v[i], v[i + 1]]])
    return np.array(out)
def paint_highs(sheet_path, parts=None):
    sys.path.insert(0, os.path.join(HERE, 'paint')); from painter import Sheet
    L = cfg['paint']; E = cfg['eye']; hp = PARTS['head']['pivot']
    sh = Sheet(sheet_path, low_tris(), (E[0], hp[1] + E[1], E[2]), L['eyeF'], L['eyeSX'], head_occ=low_tris(('head', 'hair', 'eyes')))
    log('sheet', os.path.basename(sheet_path), 'scale', round(sh.s, 1), 'head k', round(sh.k, 3))
    for nm, hi in highs.items():
        P, N = getVN(hi); base = (parts or PARTS)[nm]['color'](P)
        rj = None
        if nm in ('torso', 'scarf', 'armL', 'armR'):
            # hair hanging over the coat in the drawing must not be painted onto the coat
            def rj(c, old='old' in os.path.basename(sheet_path), kind=cfg['paint'].get('hairKind', 'dark')):
                lum = c @ np.array([0.3, 0.55, 0.15]); sat = (c.max(1) - c.min(1)) / np.maximum(c.max(1), 1e-3)
                if old: hairy = np.clip((0.32 - sat) / 0.08, 0, 1) * np.clip((lum - 0.3) / 0.08, 0, 1)
                elif kind == 'brown': from painter import brown_hair; hairy = brown_hair(c.astype(np.float32))
                else: hairy = np.clip((0.36 - lum) / 0.08, 0, 1) * (c[:, 2] < c[:, 0])
                return 1 - hairy
        col, w = sh.sample(P + np.array(PARTS[nm]['pivot']), N, nm in HEADG, np.clip(base, 0, 1) ** (1 / 2.2), w0=1e-4, reject=rj)
        # where no drawing sees the surface, use the part's own painted colour (not the sculpt's placeholder)
        good = w > 0.3
        if good.sum() > 50:
            bl = base.mean(1); fill = np.median(col[good], 0)[None, :] * np.clip(bl / max(np.median(bl), 1e-4), 0.7, 1.3)[:, None] ** 0.45
            if nm in ('head', 'eyes'): fill = sh.straight_on(P + np.array(PARTS[nm]['pivot']), N, True)
            col = (col * w[:, None] + fill * 0.06) / (w + 0.06)[:, None]
        lin = np.clip(col, 0, 1) ** 2.2
        lum = base.mean(1); f = np.clip(lum / max(np.median(lum), 1e-4), 0.75, 1.3) ** 0.35   # keep a little of the sculpt's fine weave
        lin *= (1 + (f - 1) * np.clip(w, 0, 1))[:, None]
        hi.data.color_attributes['Col'].data.foreach_set('color', np.c_[lin, np.ones(len(lin))].ravel())
        log('painted', nm, f'{(w > 0.05).mean() * 100:.0f}% from the drawing')
if os.environ.get('PAINT'): paint_highs(os.environ['PAINT'])

if os.environ.get('PREVIEW'):
    import mathutils
    for lo in lows.values(): lo.hide_render = True
    for hi in highs.values():
        m = hi.data.materials[0]; bs = m.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.75
    SC.world = bpy.data.worlds.new('w'); SC.world.color = (0.35, 0.37, 0.42)
    def light(loc, e, s=2.0):
        ld = bpy.data.lights.new('L', 'AREA'); ld.energy = e; ld.size = s; ob = bpy.data.objects.new('L', ld); COL.objects.link(ob); ob.location = loc
        d = mathutils.Vector((0, 0, 1.3)) - ob.location; ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    light((2.5, -3, 3.5), 700); light((-3, -1, 2), 250); light((0, 3, 2.5), 350)
    ex, ey, ez = cfg['eye']; hp = PARTS['head']['pivot']
    for sx_ in (() if 'eyes' in PARTS else (-1, 1)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.022, location=tuple(T2B(np.array([[sx_ * ex + hp[0], ey + hp[1], ez + hp[2]]]))[0])); eb = bpy.context.active_object
        mm = bpy.data.materials.new('eye'); mm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.01, 0.008, 0.01, 1); mm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.05; eb.data.materials.append(mm)
    cam = bpy.data.objects.new('C', bpy.data.cameras.new('C')); COL.objects.link(cam); SC.camera = cam
    SC.render.resolution_x, SC.render.resolution_y = 600, 900; SC.cycles.samples = int(os.environ.get('PSAMP', 24)); SC.view_settings.view_transform = 'AgX'
    views = {'full': ((1.4, -4.6, 1.5), (0, 0, 1.05), 40), 'face': ((0.45, -1.1, 1.82), (0, 0, 1.78), 45), 'side': ((-2.2, -2.6, 1.6), (0, 0, 1.25), 45), 'back': ((-1.0, 3.6, 1.6), (0, 0, 1.1), 40), 'boots': ((0.9, -1.4, 0.35), (0.1, 0, 0.2), 45), 'hand': ((1.1, -1.0, 0.95), (0.33, 0, 0.85), 40)}
    for k in (os.environ.get('VIEWS') or 'full,face,side').split(','):
        loc, tgt, lens = views[k]; cam.location = loc; d = mathutils.Vector(tgt) - mathutils.Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
        SC.render.filepath = os.path.join(OUT, f'prev_{CH}_{k}.png'); bpy.ops.render.render(write_still=True); log('preview', k)
    sys.exit(0)
# ------------------------------------------------------------------ one shared UV atlas for all low parts
def uv_unwrap():
    for nm, lo in lows.items():
        bpy.ops.object.select_all(action='DESELECT'); lo.select_set(True); bpy.context.view_layer.objects.active = lo
        bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.004, scale_to_bounds=False, correct_aspect=True)
        bpy.ops.object.mode_set(mode='OBJECT')
        uv = lo.data.uv_layers.active.data; a = np.zeros(len(uv) * 2); uv.foreach_get('uv', a); a = a.reshape(-1, 2)
        a = (a - a.mean(0)) * PARTS[nm]['uv'] * (lo.data.polygons and 1); uv.foreach_set('uv', a.ravel())
    bpy.ops.object.select_all(action='DESELECT')
    for lo in lows.values(): lo.select_set(True)
    bpy.context.view_layer.objects.active = next(iter(lows.values()))
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(margin=0.004, rotate=True, scale=True)
    bpy.ops.object.mode_set(mode='OBJECT')
uv_unwrap(); log('uv packed')

def new_img(name, col, noncolor):
    img = bpy.data.images.new(name, RES, RES, alpha=False); img.generated_color = col
    if noncolor: img.colorspace_settings.name = 'Non-Color'
    return img
IMG = {'color': new_img('color', (0.5, 0.5, 0.5, 1), False), 'normal': new_img('normal', (0.5, 0.5, 1, 1), True), 'ao': new_img('ao', (1, 1, 1, 1), True)}
for nm, lo in lows.items():
    mat = bpy.data.materials.new(nm + '_bake'); nt = mat.node_tree; tn = nt.nodes.new('ShaderNodeTexImage'); tn.name = 'T'; lo.data.materials.clear(); lo.data.materials.append(mat)
def target(lo, img):
    nt = lo.data.materials[0].node_tree; tn = nt.nodes['T']; tn.image = img; nt.nodes.active = tn
def bake_pair(nm, kind, img):
    lo, hi = lows[nm], highs[nm]; target(lo, img)
    bpy.ops.object.select_all(action='DESELECT'); hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    if kind == 'normal':
        bpy.ops.object.bake(type='NORMAL', use_selected_to_active=True, cage_extrusion=0.04, max_ray_distance=0.09, margin=6, use_clear=False, normal_space='TANGENT')
    else:
        bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_selected_to_active=True, cage_extrusion=0.04, max_ray_distance=0.09, margin=6, use_clear=False)
SC.cycles.samples = 1
for nm in lows: bake_pair(nm, 'normal', IMG['normal']); log('normal', nm)
for nm in lows: bake_pair(nm, 'color', IMG['color']); log('color', nm)
# ambient occlusion from the assembled low-poly figure (plus the ground), so parts shade each other
for h in highs.values(): h.hide_render = True
bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 0, 0)); ground = bpy.context.active_object
SC.cycles.samples = int(os.environ.get('AO_SAMPLES', 48)); SC.world = SC.world or bpy.data.worlds.new('w'); SC.world.light_settings.distance = 0.35
for nm, lo in lows.items():
    target(lo, IMG['ao']); bpy.ops.object.select_all(action='DESELECT'); lo.select_set(True); bpy.context.view_layer.objects.active = lo
    bpy.ops.object.bake(type='AO', margin=6, use_clear=False); log('ao', nm)
ground.hide_render = True
def save(img, path):
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
for k, img in IMG.items(): save(img, os.path.join(OUT, f'{CH}_{k}.png'))
# old age: re-sculpt the head with deep lines and bake its normals again over a copy
if CH == 'eli':
    old = IMG['normal'].copy(); old.name = 'normal_old'
    hd = PARTS['head']; hi = highs['head']; P, N = getVN(hi)
    # recompute from the subdivided low again so detail is not stacked
    bpy.data.objects.remove(hi); hi = subdivide(lows['head'], hd['levels'] + LEVEL_BOOST); P, N = getVN(hi)
    cfg['age'] = 1.0; PARTS2 = person(cfg); h2 = PARTS2['head']
    setV(hi, P + N * (h2['detail'](P, N) - h2['shape'](P, N))[:, None]); highs['head'] = hi
    hi.hide_render = False; set_colors(hi, h2['color'](getVN(hi)[0]))
    SC.cycles.samples = 1; bake_pair('head', 'normal', old); save(old, os.path.join(OUT, f'{CH}_normal_old.png')); log('old head normal')
    if os.environ.get('PAINT_OLD'):
        for h in highs.values(): h.hide_render = False
        paint_highs(os.environ['PAINT_OLD'], PARTS2)
        cold = new_img('color_old', (0.5, 0.5, 0.5, 1), False)
        for nm in lows: bake_pair(nm, 'color', cold)
        save(cold, os.path.join(OUT, f'{CH}_color_old.png')); log('old colour')

# ------------------------------------------------------------------ export the low-poly parts with their pivots
bpy.ops.object.select_all(action='DESELECT')
for lo in lows.values(): lo.select_set(True); lo.data.materials.clear()
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f'{CH}.glb'), export_format='GLB', use_selection=True, export_materials='NONE', export_tangents=True, export_normals=True, export_texcoords=True, export_yup=True, export_apply=False)
meta = {nm: dict(pivot=PARTS[nm]['pivot'], tris=sum(len(p.vertices) - 2 for p in lows[nm].data.polygons)) for nm in lows}
meta['_high_triangles'] = int(total_hi * 2); meta['eye'] = cfg['eye']; meta['painted'] = bool(os.environ.get('PAINT'))
json.dump(meta, open(os.path.join(OUT, f'{CH}.json'), 'w'), indent=1)
log('done', meta['_high_triangles'], 'high-poly triangles')
