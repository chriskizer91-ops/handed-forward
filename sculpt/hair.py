from head import *
# Hair is laid on in locks, the way it's carved on a figurine: each lock is a flattened, tapering strip with strand grooves,
# laid along the surface underneath and pressed into its neighbours.
def lock(c, base, p0, flow, length, w, t, lift=0.004, n=14, wave=0.0, wl=2.0, ph=0.0, curl=0.0, gr=5, gd=0.0011, k=0.0022, tip=0.25):
    P = [base.snap(np.array([p0]), 0)[0]]; step = length / (n - 1); a = np.linspace(0, 1, n)
    for i in range(1, n):
        q = P[-1]; g = base.grad(q[None])[0]; d = np.asarray(flow(q, a[i]), float); d = d - g * (d @ g); d = unit(d); sd = np.cross(g, d); d = unit(d + sd * (wave * math.sin(ph + a[i] * wl * 2 * np.pi) + curl * a[i] ** 2)); P.append(base.snap((q + d * step)[None], 0, 2)[0])
    P = np.array(P); N = base.grad(P); prof = np.minimum(1, a / 0.18 + 0.35) * (1 - (1 - tip) * sm(0.45, 1.0, a)); P = P + N * (lift * np.sin(np.pi * np.clip(a * .8 + .1, 0, 1)))[:, None]; c.strip(P, N, w * prof, t * (0.5 + 0.5 * prof), gr, gd, k=k); return P
def hair(p, skinc, h=0.0014, old=False):
    r = rng(7); fl = p.get('fluff', 1.0) * (1.55 if old else 1.0); ey, ex = p['ey'], p['ex']; ch = p['chin']; loose = 1.3 if old else 1.0
    lo, hi = (-0.235, ch - 0.10, -0.235), (0.235, ey + 0.13, 0.31); b = Clay(lo, hi, 0.003); c = Clay(lo, hi, h)
    def body(x):   # the mass under the locks, slightly smaller than the finished hair
        # back of the head, from the hat line to the nape
        x.ell((0, ey - 0.010, -0.034), (0.190, 0.166, 0.150)); x.ell((0, ey + .050, 0.0), (.171, .10, .135), k=.03); fr = lambda Y: -.026 + .098 * sm(ey - .008, ey + .030, Y); x.field(lambda X, Y, Z, g: np.maximum(g, np.maximum((Z - fr(Y)) * .8, ch + 0.058 - Y)))
        # beard: jaw and chin mass with sideburns
        B = Clay(lo, hi, x.h); B.ell((0, ch + 0.062, 0.100), (0.163, 0.080, 0.116)); B.ell((0, ch + 0.034, 0.130), (0.088, 0.062, 0.104), k=0.05)
        for s in (-1, 1): B.ell((s * 0.134, ch + 0.105, 0.062), (0.046, 0.075, 0.054), rot(0, 0, s * -6), k=0.04); B.cone((s * 0.146, ey - 0.070, 0.062), (s * 0.147, ey - 0.018, 0.060), 0.024, 0.017, k=0.02)
        top = lambda X, Z: p['mouth'] - 0.004 + 0.020 * sm(0.03, 0.09, np.abs(X)) + 0.075 * sm(0.085, 0.150, np.abs(X)); B.field(lambda X, Y, Z, g: np.where(np.abs(X) < 0.138, np.maximum(g, np.minimum(Y - top(X, Z), 0.05)), g))
        x.g = np.minimum(x.g, B.g)
    fr0 = lambda Y: -.026 + .098 * sm(ey - .008, ey + .030, Y); body(b); body(c); c.g -= 0.0012
    # back of the head: rows of locks, bottom row first so the upper ones lie on top
    down = lambda q, a: (0.20 * np.sign(q[0]) * (a > .6), -1, -.05 - .9 * sm(-.03, .06, q[2]))
    for row in range(11):
        y0 = ch + 0.116 + row * 0.0235
        for th in np.linspace(-1, 1, 31 + (row % 2)):
            an = np.radians(180 + th * 118 + r.normal(0, 3)); q = np.array([math.sin(an) * 0.19, y0 + r.normal(0, .005), -0.03 + math.cos(an) * 0.16])
            if q[2] > fr0(q[1]) - .012: continue
            lock(c, b, q, down, r.uniform(.085, .125), r.uniform(.0086, .0126), 0.0072, lift=r.uniform(.001, .005) * loose * (1.1 if old else 1), n=18, wave=0.34 * fl, wl=r.uniform(.8, 1.4), ph=r.uniform(0, 6.3), curl=r.normal(0, .5) * fl, gr=4, gd=.0010)
    for s in (-1, 1):   # temples: swept back over the top of the ear
        for i in range(9): lock(c, b, (s * .17, ey + .118 - i * .0125, .066 - .003 * i + r.uniform(-.004, .004)), lambda q, a: (0, -.35 - .5 * a, -1), .115, .0115, .0075, lift=.002, n=16, wave=.22 * fl, wl=1.1, ph=r.uniform(0, 6), gr=6, gd=.0009)
        for i in range(6): lock(c, b, (s * 0.160, ey - .004 - i * 0.016, 0.060 + r.uniform(-.012, .014)), lambda q, a: (0, -1, 0.10), .055, .0115, .0070, lift=.002, wave=.3 * fl, wl=1.1, ph=r.uniform(0, 6), gr=6)
    # beard: locks fan from the cheeks and moustache down round the chin, tips curling in
    def fall(q, a): return (-q[0] * (1.2 + 2.2 * a), -1.0, 0.10 - 0.9 * a * (q[1] < ch + 0.02))
    for row in range(12):
        y0 = ch - 0.018 + row * 0.0146; m = 31 + row
        for th in np.linspace(-1, 1, m):
            an = np.radians(th * 108 + r.normal(0, 2)); q = np.array([math.sin(an) * 0.150, y0 + r.normal(0, .004) + 0.030 * abs(th) ** 2, 0.075 + math.cos(an) * 0.13])
            if q[1] > p['mouth'] - 0.010 + 0.020 * sm(.03, .09, abs(q[0])) + 0.070 * sm(.085, .150, abs(q[0])): continue
            lock(c, b, q, fall, r.uniform(.066, .100), r.uniform(.0080, .0114), .0070, lift=r.uniform(.001, .0042) * loose, n=18, wave=.30 * fl, wl=r.uniform(.8, 1.4), ph=r.uniform(0, 6.3), curl=r.normal(0, .45) * fl, gr=4, gd=.0010)
    # moustache: two sweeps from under the nose, tips lifting
    mz = p['mz']; my = p['mouth']
    for s in (-1, 1):
        for i in np.argsort(-np.abs(np.linspace(-1, 1, 15))):
            u = np.linspace(-1, 1, 15)[i]; hw = np.array([.012, .021, .023, .015, .002]); cy = np.array([.029, .027, .021, .027, .050]); X = np.array([.002, .034, .070, .102, .124 - .010 * (u < 0) * -u]); Zz = mz + np.array([.014, .020, .006, -.026, -.050]) + .010 * (1 - u * u); P = curve(np.c_[s * X, my + cy + hw * u + r.normal(0, .0012, 5), Zz], 20)
            a = np.linspace(0, 1, 20); Nn = unit(np.c_[P[:, 0] * 2.4, np.full(20, 0.75 * u), np.full(20, 0.22)]); c.strip(P, Nn, 0.0066 * np.sin(np.pi * np.clip(a * .80 + .16, 0, 1)) ** .6 + .0008, 0.0085 * np.sin(np.pi * np.clip(a * .8 + .18, 0, 1)) + .0008, 3, .0008, k=.0018)
    brows(c, skinc, p, r, old)
    if p.get('hat'): hy, tt = ey + .083, math.tan(math.radians(7.5)); c.field(lambda X, Y, Z, g: np.maximum(g, Y - hy - tt * (Z - .012) + .001 - .03 * np.clip(np.hypot(X, Z) - .15, -.2, .0)))
    return c
def brows(c, skinc, p, r, old=False):
    ey = p['ey']; bx, bd = p.get('browx', (.036, .076)); bt = p.get('browt', 1.0)
    for s in (-1, 1):
        for i in range(34):
            u = (i // 2) / 16; v = 1 if i % 2 else -1; hh = .0082 * bt * (1 - .50 * u); q = np.array([s * (bx + bd * u), p['browy'] + .006 * math.sin(math.pi * u) - .019 * u ** 2.2 + v * hh, 0.2]); q = skinc.front(q[0], q[1])[0]; d = np.array([s * 1.0, .12 - 0.55 * u - .10 * v + r.normal(0, .10), -0.25 - .35 * u]); n = skinc.grad(q[None])[0]; d = unit(d - n * (d @ n)); L_ = 0.026; P = np.array([q + d * L_ * t for t in np.linspace(-.35, .65, 8)]); P = skinc.snap(P, 0.0032 + (.0015 if old else 0)); c.strip(P, skinc.grad(P), 0.0088 * bt ** .5 * p.get('browk', 1) * (1 - .3 * u) * np.sin(np.linspace(.35, 2.95, 8)) ** .7, 0.0062, 3, .0007, k=.002)
def bob(p, skinc, h=.0014, old=False):   # June: a soft chin-length bob with a fringe
    r = rng(11); B = p['bob']; T = np.array(B['rows'], float); T = np.c_[np.linspace(T[0, 0], T[-1, 0], 200), [[np.interp(y, T[:, 0], T[:, i]) for i in range(1, 7)] for y in np.linspace(T[0, 0], T[-1, 0], 200)]]; T[:, 1:] = ndi.gaussian_filter1d(T[:, 1:], 7, axis=0, mode='nearest'); lo, hi = (-.262, T[0, 0] - .045, -.285), (.262, T[-1, 0] + .035, .245); fy, fw, fz = B['fringe'], B['face'], B['side']
    b = Clay(lo, hi, .003); c = Clay(lo, hi, h); wid = lambda Y: fw + .020 * sm(fy - .02, fy - .16, Y) * 0
    def win(X, Y, Z, g):   # the opening for the face
        a = np.maximum(np.maximum(np.abs(X) - wid(Y), Y - fy - .012 * (np.abs(X) / fw) ** 2 * -1), -Z - .02); e = np.maximum(Y - fy + .01 - .5 * np.maximum(0, np.abs(X) - fw), fz + .030 * sm(fy - .20, fy, Y) - Z); q = np.minimum(a, e); return np.maximum(g, -q)
    b.turned(T); b.field(win); b.g = ndi.gaussian_filter(b.g, 4.5); b.g += .002; from scipy.ndimage import map_coordinates; c.field(lambda X, Y, Z, g: b.at(np.stack([X, Y, Z], -1).reshape(-1, 3)).reshape(X.shape).astype(np.float32) - .001)
    c.ell((0, T[-1, 0] - .028, -.018), (.096, .0325, .098), k=.03); body = Clay(lo, hi, .003); body.turned(T); body.ell((0, T[-1, 0] - .028, -.018), (.086, .028, .088), k=.03); body.g = ndi.gaussian_filter(body.g, 1.5)   # locks ride on the uncut shape
    top = np.array([0, T[-1, 0], -.02])
    def fl(q, a): o = np.array([q[0], 0, q[2] + .02]); n = np.linalg.norm(o) + 1e-6; under = sm(T[0, 0] + .06, T[0, 0] + .005, q[1]); return o / n * (1.2 * sm(T[-1, 0] - .09, T[-1, 0], q[1]) - .8 * under) + [0, -1, 0]
    rows = [(1.605, 62, .06), (1.63, 62, .08), (1.66, 62, .10), (1.69, 62, .115), (1.722, 62, .125), (1.757, 62, .135), (1.79, 60, .14), (1.825, 56, .15), (1.86, 50, .16), (1.893, 42, .165), (1.925, 34, .17), (1.95, 25, .17), (1.968, 17, .17), (1.98, 9, .16)]
    for y0, m, L_ in rows:
        for th in np.arange(m) / m * 2 * np.pi:
            an = th + r.normal(0, .04) + y0 * 9; d = np.array([math.sin(an), 0, math.cos(an)]); k = np.interp(y0, T[:, 0], T[:, 3]); q = np.array([d[0] * k, y0 + r.normal(0, .006), d[2] * k - .01]); q = body.snap(q[None])[0]; front = q[2] > .045 and abs(q[0]) < fw + .06
            if q[1] < fy + .03 and (q[2] > fz + .004 or (abs(q[0]) < fw + .004 and q[2] > 0)): continue
            ln = L_ * r.uniform(.85, 1.15)
            if q[2] > fz - .01 and abs(q[0]) < fw + .035: ln = min(ln, max(.03, (q[1] - fy) * 1.06 + r.uniform(-.003, .007)))
            lock(c, body, q, fl, ln, r.uniform(.0088, .0130), .0070, lift=r.uniform(.001, .0045), n=20, wave=(.10 if front and q[1] > fy else .30), wl=r.uniform(.7, 1.3), ph=r.uniform(0, 6.3), curl=r.normal(0, .35), gr=4, gd=.0010, tip=.35)
    for i in range(22):   # the fringe's own top layer, even ends
        x = np.linspace(-1, 1, 22)[i] * (fw + .010); q = body.front(x, fy + .085)[0]; lock(c, body, q, lambda q, a: (.10 * np.sign(q[0]) * abs(q[0]) / fw, -1, 0), .088 + r.uniform(-.003, .004), .0092, .0072, lift=.003, n=16, wave=.08, wl=.8, ph=r.uniform(0, 6), gr=6, gd=.0010, tip=.55)
    c.field(lambda X, Y, Z, g: np.maximum(g, -np.maximum(np.maximum(np.abs(X) - fw + .004, Y - fy + .008), -Z + .04)))
    for s in (-1, 1):   # face-framing pieces, where the grey is
        for y0, L_ in ((1.672, .088), (1.742, .125), (fy + .030, .165)):
            for i in range(12):   # each one a long wavy ribbon down the front edge, tucking in at the chin
                L2 = L_ * r.uniform(.88, 1.10); u = np.linspace(0, 1, 22); xs = fw + .001 + .0082 * i + r.uniform(-.002, .002) + .0055 * np.sin(u * 6.0 + i * .7 + (s > 0) * 2) + .012 * np.sin(np.pi * u) * (i / 11); Yb = np.maximum(y0 + r.normal(0, .005) - u * L2, T[0, 0] + .004); xs = xs - .030 * sm(1.660, 1.600, Yb); lim = np.interp(Yb, T[:, 0], T[:, 3]) - .010; xs = np.minimum(xs, lim); P = b.front(s * xs, Yb); bad = np.nonzero((P[:, 2] < -.05) | (P[:, 2] > .15) | (np.abs(np.gradient(P[:, 2])) > .02))[0]; P = P[:bad[0]] if len(bad) else P
                if len(P) < 8: continue
                P[:, 2] = ndi.gaussian_filter1d(P[:, 2], 2, mode='nearest') + .0035; a = np.linspace(0, 1, len(P)); prof = np.minimum(1, a / .15 + .4) * (1 - .55 * sm(.55, 1, a)); N = unit(np.c_[s * (.15 + .05 * i) * np.ones(len(P)), np.zeros(len(P)), np.ones(len(P))]); c.strip(P, N, .0084 * prof, .0062 * (.5 + .5 * prof), 4, .0010, k=.0022)
    brows(c, skinc, p, r); return c
def hatsculpt(p, h=0.0016):
    y0 = p['ey'] + 0.083; tilt = math.radians(7.5); c = Clay((-0.33, y0 - 0.09, -0.33), (0.33, y0 + 0.27, 0.36), h)
    smin = lambda a, b, k: np.minimum(a, b) - (np.clip(k - np.abs(a - b), 0, k) / k) ** 2 * k * .25; smax = lambda a, b, k: -smin(-a, -b, k)
    def crown(X, Y, Z): z = Z - 0.012; Yl = Y - y0 - math.tan(tilt) * z; t = np.clip(Yl / 0.215, 0, 1); rx = 0.172 - 0.020 * t - 0.016 * t ** 3; rz = 0.186 - 0.028 * t - 0.014 * t ** 3; e = (np.abs(X / rx) ** 2.25 + np.abs(z / rz) ** 2.25) ** (1 / 2.25); return z, Yl, np.sqrt(X * X + z * z) * (1 - 1 / np.maximum(e, 1e-3))
    def shape(X, Y, Z, g):
        z, Yl, side = crown(X, Y, Z); r = np.sqrt((X / 0.302) ** 2 + (z / 0.298) ** 2); surf = 0.030 * np.clip(np.abs(X) / .30, 0, 1.2) ** 2.4 - 0.014 * np.clip(z / .3, 0, 1) ** 2 + 0.010 * sm(.80, 1.0, r) + 0.0025 * np.sin(np.arctan2(z, X) * 5 + 1); th = 0.0062 + 0.0030 * sm(.93, .985, r)
        brim = (np.maximum(np.abs(Yl - surf) - th + 0.003, (r - 1) * 0.26 + .003) - 0.003) * 0.85
        topy = 0.206 + 0.018 * sm(0, 0.12, np.abs(X)) - 0.022 * np.exp(-(X / .038) ** 2) * sm(-.16, .05, z) - 0.014 * (z / .15) ** 2
        cr = smax(side, Yl - topy, .030); cr = np.maximum(cr, -np.maximum(np.maximum(side + .010, Yl - .03), -(Yl + .1))); cr = np.maximum(cr, -Yl - .004); return smin(brim, cr, .014)
    c.field(shape)
    for s in (-1, 1): c.ell((s * 0.105, y0 + 0.180 + .1 * math.tan(tilt), 0.120), (0.052, 0.062, 0.045), rot(0, s * -38), k=0.045, cut=True)   # the pinch
    def band(X, Y, Z, g): z, Yl, side = crown(X, Y, Z); return smin(g, np.maximum(np.abs(Yl - 0.032) - 0.0175, np.abs(side - 0.001) - 0.0038), .003)
    c.field(band); c.meta = (y0, tilt)
    return c
def hairc(m, p, old=False):
    a, b = (('#8b8176', '#e9e1d3') if old else p['haircol']); ks = sorted(m.cav); v = np.clip((0.50 if old else .60) + 0.75 * m.cav[ks[0]] + 0.35 * m.cav[ks[1]] + 0.35 * (noise(m.P, 30, 3) - .5), 0, 1); c = mixc(srgb(a), srgb(b), v)
    if p.get('streak') is not None:
        x, y, z = m.P.T; q = np.exp(-(np.maximum(0, np.abs(x) - .140) / .016) ** 2) * sm(.035, .06, z) * sm(p['ey'] - .125, p['ey'] - .07, y) * sm(p['ey'] + .085, p['ey'] + .045, y) * (np.abs(x) > .108) * sm(.40, .56, noise(m.P * [1, .10, 1], 170, 2)); c = mixc(c, np.array([.74, .71, .67]) * (0.40 + 0.6 * v)[:, None], np.clip(q * 1.1, 0, .95))
    if p.get('bob'): q = (m.P[:, 1] < p['bob']['fringe'] - .009) * (np.abs(m.P[:, 0]) < .112) * (m.P[:, 1] > p['ey'] + .01) * (m.P[:, 2] > .085) * (m.P[:, 2] < p['bob']['fringez']) ; c = np.where(q[:, None] > 0, c * .80, c)
    return c
def hatc(m, p, meta, old=False):
    y0, tilt = meta; x, y, z = m.P.T; Yl = y - y0 - math.tan(tilt) * (z - .012); rad = np.hypot(x, z - .012); n = noise(m.P, 60, 4); f = noise(m.P * [1, 1, 1], 420, 2); c = mixc(srgb('#46301f'), srgb('#5d4230'), np.clip(n * 1.2 - .1, 0, 1)); c *= (0.90 + .22 * f)[:, None]
    band = (np.abs(Yl - .032) < .0178) * (rad < .205) * (rad > .13); c = np.where(band[:, None], srgb('#a87a38') * (0.82 + .3 * noise(m.P * [1, .25, 1], 300, 2))[:, None], c); ks = sorted(m.cav); c = c * (1 + .35 * np.clip(m.cav[ks[1]], -1, .3))[:, None]
    if old: e = sm(.275, .305, rad + .012 * noise(m.P, 90, 2)); c = mixc(c, srgb('#8a6c52'), .65 * e + .30 * sm(.55, .8, noise(m.P, 22, 3)) * (~band))
    return np.clip(c, 0, 1)
ELI['browy'] = 1.833; ELI['haircol'] = ('#170d08', '#553a28')
if __name__ == '__main__':
    import time, sys; from look import look, sheet; t = time.time(); from PIL import Image; p = ELI; ims = []
    for old in (False, True):
        s = head(p, .0016, old); ms = s.mesh().biggest(); ms.C = skin(ms, p, old); hr = hair(p, s, .0016, old); mh = hr.mesh((.003, .010)); mh.C = hairc(mh, p, old); ht = hatsculpt(p); mt = ht.mesh(); mt.C = hatc(mt, p, ht.meta, old); print([len(m.F) for m in (ms, mh, mt)], time.time() - t)
        for a in (0, -90, -35, 180): ims.append(look([ms, mh, mt] + eyeballs(p), a, 0, (0, 1.79, 0.02), 760, (500, 560)))
        z = np.array(Image.open('../art/eli_%s_sheet.png' % ('old' if old else 'young')).convert('RGB')); ims.insert(0 if not old else 5, np.array(Image.fromarray(z[20:360, 148:452]).resize((500, 560), Image.LANCZOS)))
    sheet('hh.jpg', ims[:5]); sheet('hh2.jpg', ims[5:])
