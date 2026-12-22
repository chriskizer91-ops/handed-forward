from hair import *
import sys
from scipy import ndimage as ndi
from paint import paint
# Clothes, hands and boots. The figure is sculpted with its arms held a little out from the body (so sleeves and coat don't fuse); the skeleton brings them down.
def rig(p):   # joints, metres. side +1 is their left (+x)
    a = math.radians(p.get('armout', 30)); d = np.array([math.sin(a), -math.cos(a), 0]); J = dict(hips=(0, p['hip'], 0), spine=(0, p['hip'] + .19, -.005), chest=(0, p['hip'] + .38, -.012), neck=(0, p['shy'] + .055, -.025), head=(0, p['chin'] + .055, -.010))
    for s, n in ((-1, 'L'), (1, 'R')):
        S = np.array([s * p['shx'], p['shy'], -.014]); D = d * [s, 1, 1]; E_ = S + D * p['uarm']; W_ = E_ + D * p['farm']; J.update({'arm' + n: S, 'fore' + n: E_, 'hand' + n: W_, 'fingA' + n: W_ + D * .098 * p['handk'], 'fingB' + n: W_ + D * .134 * p['handk'], 'thumb' + n: W_ + D * .040 * p['handk'] + np.array([0, 0, .030 * p['handk']]),
            'leg' + n: (s * p['legx'], p['hip'] - .03, -.004), 'shin' + n: (s * p['legx'] * 1.02, .455 * p['legk'], .004), 'foot' + n: (s * p['legx'] * 1.05, .098, -.012)})
    return {k: np.array(v, float) for k, v in J.items()}
def folds(c, seeds): 
    for q, dep, w in seeds: c.crease(q, dep, w)
def rows(T, n=360):   # smooth the turned profile so no ring shows where two measurements meet
    from scipy.interpolate import PchipInterpolator as I; y = np.linspace(T[0, 0], T[-1, 0], n); return np.c_[y, ndi.gaussian_filter1d(I(T[:, 0], T[:, 1:])(y), 6, axis=0, mode='nearest')]
def coat(p, h=0.0022):
    J = rig(p); T = np.array(p['coat'], float); T = rows(T); top = T[-1, 0]; hem = T[0, 0]; ex = J['handL'][0]; c = Clay((min(-.40, ex - .10), hem - .02, -.33), (max(.40, -ex + .10), top + .03, .33), h); r = rng(3)
    c.turned(T)
    # skirt folds, deeper toward the hem, and a slight waviness everywhere
    amp = p['skirt']
    def fold(X, Y, Z, g): an = np.arctan2(X, Z); d = sm(p['waist'] + .05, hem, Y); return g + amp * d * (np.sin(an * 7 + 0.6) + 0.6 * np.sin(an * 11 + 2.0)) * (0.35 + 0.65 * sm(.25, .9, np.abs(an))) * -1
    c.field(fold)
    inn = T.copy(); inn[:, 3:6] -= 0.034; inn = inn[inn[:, 0] < hem + .20]; inn[0, 0] -= .02; inn[:, 3:6] *= np.sqrt(np.clip((hem + .205 - inn[:, 0]) / .09, 0.02, 1))[:, None]; c.turned(inn, k=.01, cut=True)   # hollow under the skirt
    # sleeves
    for n in 'LR':
        s = -1 if n == 'L' else 1; S, E_, W_ = J['arm' + n], J['fore' + n], J['hand' + n]; D = unit(W_ - S); a, b, d_ = p['sleeve']; mid = E_ + np.array([0, 0, .004]); W2 = W_ - D * .012 + np.array([0, 0, .012])
        P = curve([S + np.array([-s * .02, .006, 0]), S * .45 + E_ * .55 + [0, 0, -.004], mid, E_ * .4 + W2 * .6, W2], 22); t = np.linspace(0, 1, 22); R_ = np.interp(t, [0, .25, .5, .8, .97, 1], [a, a * .97, b, (b + d_) / 2, d_, d_ * .98]); G_ = Clay(c.lo, c.lo + c.h * (c.n - 1), c.h) if 0 else None
        c.tube(P, R_, k=.042)
        cuff = W2; q = cuff - D * .030; ring = unit(np.cross(D, [0, 0, 1.0])); f = np.cross(D, ring); an = np.linspace(0, 2 * np.pi, 40); c.crease(q + (np.outer(np.cos(an), ring) + np.outer(np.sin(an), f)) * d_, .0028, .0036)   # cuff seam
        c.cone(cuff - D * .035, cuff + D * .06, d_ - .013, d_ - .011, k=.003, cut=True)
        # elbow and forearm wrinkles
        for i in range(7):
            u = .36 + i * .048 + r.normal(0, .008); ctr = S + (W2 - S) * u; rr = np.interp(u, t, R_); a0 = r.uniform(-.6, .6) + (math.pi if i % 2 else 0) * 0; sp = np.linspace(-1.15, 1.15, 16) + a0; sl = r.uniform(-.022, .022); q = ctr + (np.outer(np.cos(sp), f if 1 else ring) + np.outer(np.sin(sp), ring)) * rr + np.outer(sp * sl, D); c.crease(q, .0052 * np.sin(np.linspace(.2, 2.94, 16)) * r.uniform(.5, 1), .010)
        # armhole seam
        sp = np.linspace(1.25, 2 * np.pi - 1.25, 44); M_ = S + D * .040; q = M_ + (np.outer(np.cos(sp), ring if s > 0 else -ring) + np.outer(np.sin(sp), f)) * (a * 1.08); c.crease(c.snap(q), .0030 * np.sin(np.linspace(.15, 2.99, 44)) ** .5, .0042)
    # front: the overlapping edge, buttons, pockets
    fr = p['front']; Y = np.linspace(hem + .004, top - .05, 60); q = c.front(fr, Y)
    def lap(X, Y_, Z, g): return g - 0.0032 * sm(fr - .0015, fr + .0015, X) * sm(fr + .075, fr + .05, X) * (Z > 0) * (Y_ < top - .04)
    c.field(lap); c.crease(q, .0030, .0026); c.crease(c.front(fr + .013, Y), .0009, .0016)
    # back seam and vent
    q = c.snap(np.c_[np.zeros(50), np.linspace(hem + .003, T[-3, 0], 50), np.full(50, -.30)]); c.crease(q, np.where(q[:, 1] < hem + .20, .0065, .0018), .0032)
    # hem stitching
    an = np.linspace(-np.pi, np.pi, 160); q = c.snap(np.c_[np.sin(an) * .3, np.full(160, hem + .026), np.cos(an) * .26]); c.crease(q, .0012, .0020)
    return c
def collar(p, c0, nu=520, nv=150):   # a real folded sheet: up from the neck, over, and down onto the shoulders
    cp = p['collar']; full = lambda A: curve(np.array([[-x, y, z] for x, y, z in A[:0:-1]] + [list(q) for q in A], float), nu); Fo, E_, B = full(cp['fold']), full(cp['edge']), full(cp['base']); out = unit((E_ - Fo) * [1, 0, 1]); 
    keys = np.stack([B, B * .45 + Fo * .55 - out * .001, Fo - out * .006 - [0, .004, 0], Fo + [0, .003, 0], Fo + out * .009 - [0, .005, 0], Fo * .62 + E_ * .38 + out * .006 + [0, .003, 0], E_ * .75 + Fo * .25 + out * .004 + [0, .002, 0], E_], 0)
    from scipy.interpolate import PchipInterpolator as I; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(keys, axis=0), axis=2).mean(1))]; v = np.linspace(0, d[-1], nv); S = I(d, keys, axis=0)(v)   # nv, nu, 3
    for i in (1, 2): S = ndi.gaussian_filter1d(S, 1.5, axis=0, mode='nearest')
    u = np.linspace(0, 1, nu); Lu = np.linalg.norm(np.diff(E_, axis=0), axis=1).sum(); ed = np.minimum(np.minimum(u, 1 - u)[None] * Lu, np.minimum(v, d[-1] - v)[:, None]); t = cp['t'] * np.sqrt(np.clip(1 - (1 - np.clip(ed / cp['t'], 0, 1)) ** 2, 0, 1)); st = np.exp(-((ed - .011) / .0016) ** 2) * (v[:, None] > d[3]); t = t - .0016 * st * 1.0
    n = unit(np.cross(np.gradient(S, axis=1), np.gradient(S, axis=0))); n = n * np.sign(((n * np.stack([out] * nv)).sum(-1) * (v[:, None] > d[5])).sum()); g = noise(S.reshape(-1, 3), 24, 3).reshape(nv, nu) - .5
    A, B_ = S + n * (t + .003 * g * (t > .002))[..., None], S - n * t[..., None]; P = np.r_[A.reshape(-1, 3), B_.reshape(-1, 3)]; i = np.arange(nv - 1)[:, None] * nu + np.arange(nu - 1); i = i.ravel(); q = np.r_[np.c_[i, i + 1, i + nu], np.c_[i + 1, i + nu + 1, i + nu]]; F_ = np.r_[q, q[:, [0, 2, 1]] + nv * nu]
    m = Mesh(P.astype(np.float32), F_.astype(np.int32)); 
    if (m.N[:nv * nu].reshape(nv, nu, 3) * n).sum() < 0: m.F = m.F[:, [0, 2, 1]]; m.normals()
    c = np.r_[(-.75 * st).ravel(), np.zeros(nv * nu)].astype(np.float32); m.cav = {.004: c, .012: c * .4}; return m
def buttons(p, c0, h=0.0011):
    ys = p['buttons'][1]; R_ = p['buttons'][0]; out = []
    for y in ys:
        q = c0.front(p['front'] + .036, y)[0]; n = c0.grad(q[None])[0]; o = q + n * .004; c = Clay(o - .022, o + .022, .0007); ax = unit(np.cross([0, 1, 0], n)); up = np.cross(n, ax); M_ = np.array([ax, up, n]); c.ell(o, (R_, R_, .0042), M_); a = np.linspace(0, 2 * np.pi, 30); c.tube(o + n * .0022 + (np.outer(np.cos(a), ax) + np.outer(np.sin(a), up)) * R_ * .84, .0021, k=.002)
        if not p.get('dome'):
            for i in range(4): e = o + ax * (.0032 * (1 if i % 2 else -1)) + up * (.0032 * (1 if i // 2 else -1)); c.cone(e + n * .01, e - n * .004, .0013, k=.0008, cut=True)
        else: c.ell(o, (R_ * .8, R_ * .8, .0085), M_, k=.002)
        out.append(c.mesh())
    return join(out)
def join(ms):
    ms = [m for m in ms if m is not None]; o = np.cumsum([0] + [len(m.P) for m in ms]); M_ = Mesh(np.concatenate([m.P for m in ms]), np.concatenate([m.F + o[i] for i, m in enumerate(ms)]).astype(np.int32)); ks = set.intersection(*[set(m.cav) for m in ms]) if all(m.cav for m in ms) else set(); M_.cav = {k: np.concatenate([m.cav[k] for m in ms]) for k in ks}
    if all(m.C is not None for m in ms): M_.C = np.concatenate([m.C for m in ms])
    M_.N = np.concatenate([m.N for m in ms]); return M_
def mirror(m): 
    P = m.P * np.array([-1, 1, 1], np.float32); r = Mesh(P, m.F[:, [0, 2, 1]].copy(), dict(m.cav)); r.C = None if m.C is None else m.C.copy(); return r
def trousers(p, h=0.002):   # one leg (their left), the other is its mirror
    J = rig(p); A, B, C_ = J['legR'], J['shinR'], J['footR']; t0, t1, t2 = p['trouser']; r = rng(5); c = Clay((-.01, p['cuffy'] - .01, -.17), (A[0] + .15, A[1] + .16, .17), h); 
    P = curve([A + [-.004, .13, 0], A, A * .45 + B * .55, B + [0, 0, .004], B * .5 + C_ * .5, [C_[0], p['cuffy'] + .003, C_[2] + .008]], 26); t = np.linspace(0, 1, 26); c.tube(P, np.interp(t, [0, .2, .55, 1], [t0, t0, t1, t2]), k=0); c.field(lambda X, Y, Z, g: np.maximum(g, p['cuffy'] - Y))
    for i in range(6): y = p['cuffy'] + .045 + i * .030 + r.normal(0, .005); sp = np.linspace(-1.3, 1.3, 16) + (i % 2) * 2.4 + r.normal(0, .4); q = np.c_[C_[0] + np.sin(sp) * t2, np.full(16, y) + np.sin(sp * 1.4 + i) * .012, C_[2] + .008 + np.cos(sp) * t2]; c.crease(c.snap(q), .0062 * np.sin(np.linspace(.2, 2.94, 16)), .011)
    for i in range(4): y = B[1] - .03 + i * .024; sp = np.linspace(-1.1, 1.1, 14) + math.pi + r.normal(0, .3); q = np.c_[B[0] + np.sin(sp) * t1, np.full(14, y), np.cos(sp) * t1]; c.crease(c.snap(q), .0045 * np.sin(np.linspace(.2, 2.94, 14)), .009)
    an = np.linspace(0, 2 * np.pi, 60); c.crease(c.snap(np.c_[C_[0] + np.sin(an) * t2, np.full(60, p['cuffy'] + .020), C_[2] + .008 + np.cos(an) * t2]), .0014, .0020); c.crease(c.snap(np.c_[np.full(40, C_[0] + .1), np.linspace(p['cuffy'] + .003, A[1], 40), np.zeros(40)]), .0016, .0022)
    c.cone((C_[0], p['cuffy'] - .02, C_[2] + .008), (C_[0], p['cuffy'] + .05, C_[2] + .008), t2 - .009, t2 - .012, k=.003, cut=True); return c
def boot(p, h=0.0014):
    J = rig(p); x0 = J['footR'][0]; k = p['bootk']; bw = p['bootw']; L0, L1 = -.118 * k, .200 * k; c = Clay((x0 - .11, -.004, L0 - .03), (x0 + .11, p['boottop'] + .03, L1 + .03), h); X0 = lambda z: x0 + .010 * sm(0, .2, z)
    prof = lambda z: bw * np.interp(z / k, [-.06, 0, .06, .115, .16], [.86, .82, .92, 1.0, .97]) * np.sqrt(np.clip(1 - np.clip((-.056 - z / k) / .062, 0, 1) ** 2.4, 1e-3, 1)) * np.sqrt(np.clip(1 - np.clip((z / k - .128) / .073, 0, 1) ** 2.4, 1e-3, 1))
    hgt = lambda z: np.interp(z / k, [-.118, -.09, .03, .075, .115, .155, .185, .2], [.10, .15, .16, .112, .098, .090, .066, .030])
    def up(X, Y, Z, g):
        w = prof(Z); H = hgt(Z); u = np.abs(X - X0(Z)) / np.maximum(w, 1e-3); v = np.clip((Y - .024) / np.maximum(H - .024, 1e-3), -1, 3); e = (u ** 2.4 + np.maximum(v, 0) ** 2.6) ** (1 / 2.5); d = (e - 1) * np.minimum(np.maximum(w, .01), np.maximum(H, .01)) * .85; return np.maximum(np.maximum(d, .020 - Y), np.maximum(Z - L1 + .002, L0 + .002 - Z))
    c.field(up); a0 = J['footR'] + [0, .03, -.004]; c.tube(curve([(x0, .10, -.030 * k), (x0, .16, -.018), (x0, p['boottop'], -.008)], 14), np.linspace(.070, p['shaft'], 14), k=.035); c.field(lambda X, Y, Z, g: np.maximum(g, Y - p['boottop']))
    c.ell((X0(.13), .062, .135 * k), (bw * .93, .044, .058 * k), k=.020)   # toe box
    # welt and sole
    def sole(X, Y, Z, g):
        w = prof(Z) * 1.10; u = np.abs(X - X0(Z)); d = np.maximum(u - w, np.maximum(Z - L1 + .003, L0 + .0035 - Z)); heel = sm(-.030 * k, -.036 * k, Z); lowr = np.where(Z > -.032 * k, .0055 + .006 * sm(.12 * k, .2 * k, Z), 0.0); s_ = np.maximum(d, np.maximum(Y - .0255, lowr - Y)); s_ = np.where(s_ > 0, s_, s_); kk = .003; hh = np.clip(kk - np.abs(g - s_), 0, kk) / kk; return np.minimum(g, s_) - hh * hh * kk * .25
    c.field(sole); zz = np.r_[np.linspace(L0 + .002, L1 - .004, 50)]
    for s in (-1, 1): q = np.c_[X0(zz) + s * prof(zz), np.full(50, .030), zz][4:-4]; c.crease(c.snap(q), .0022, .0022)
    q = np.array([(X0(.098 * k) + bw * math.sin(t), .030 + .075 * math.cos(t) ** .8 if abs(t) < 1.57 else .03, .098 * k - .012 * math.cos(t)) for t in np.linspace(-1.5, 1.5, 40)]); c.crease(c.snap(q), .0020, .0020); c.crease(c.snap(q + [0, 0, -.006]), .0012, .0015)   # toe cap
    for s in (-1, 1):   # eyelet facings and creases at the ankle
        q = curve([(x0 + s * .022, .108, .088 * k), (x0 + s * .025, .140, .062 * k), (x0 + s * .026, p['boottop'] - .004, .062)], 24); c.crease(c.snap(q), .0024, .0022)
        for i in range(3): q = curve([(x0 + s * .030, .118 + i * .013, .055 * k), (x0 + s * .062, .112 + i * .015, .020), (x0 + s * .066, .114 + i * .014, -.02)], 14); c.crease(c.snap(q), .0030 * np.sin(np.linspace(.2, 2.94, 14)), .006)
    an = np.linspace(0, 2 * np.pi, 50); c.tube(np.c_[x0 + np.sin(an) * (p['shaft'] - .001), np.full(50, p['boottop'] - .004), -.008 + np.cos(an) * (p['shaft'] - .001)], .0062, k=.005); c.crease(c.snap(np.c_[np.full(30, x0), np.linspace(.03, p['boottop'], 30), np.full(30, -.14)]), .0016, .002)
    c.cone((x0, p['boottop'] - .04, -.008), (x0, p['boottop'] + .04, -.008), p['shaft'] - .012, k=.004, cut=True); return c
def laces(p, bt, h=0.0009):
    x0 = rig(p)['footR'][0]; k = p['bootk']; c = Clay((x0 - .06, .085, -.02), (x0 + .06, p['boottop'] + .035, .135), h); L_, n = [], 6; cen = curve([(x0, .110, .092 * k), (x0, .140, .066 * k), (x0, p['boottop'] - .012, .060)], n)
    for q in cen: L_.append([bt.snap([[x0 + s * .021, q[1], q[2] + .02]], .0012)[0] for s in (-1, 1)])
    for i in range(n):
        if i < n - 1:
            for s in (0, 1): a, b = L_[i][s], L_[i + 1][1 - s]; m = (a + b) / 2; m = bt.snap([m + [0, .004, .02]], .0032 + .0022 * s)[0]; c.tube(curve([a, m, b], 12), .0024, k=.0006)
        for s in (0, 1): c.ell(L_[i][s], (.0042, .0042, .0030), k=.001)
    return c
def hand(p, h=0.0011):   # their left hand, fingers slightly curled, palm toward the body; built straight down then turned to the arm
    k = p['handk']; c = Clay((-.055 * k - .01, -.215 * k, -.062 * k), (.055 * k + .01, .055, .085 * k), h); q = lambda x, y, z: np.array([x, y, z]) * k; f_ = p.get('fingk', 1)
    c.cone((0, .05, 0), q(0, .0, 0), .0255 * k, .0235 * k); c.ell(q(.002, -.050, .003), (.0195 * k, .056 * k, .041 * k), rot(0, 0, 0), k=.022 * k); c.ell(q(-.008, -.030, .024), (.016 * k, .034 * k, .017 * k), rot(18), k=.014 * k)   # palm, thumb pad
    fz = [.0300, .0105, -.0095, -.0280]; ln = [.066, .074, .069, .054]; rr = [.0104, .0108, .0102, .0090]
    for i in range(4):
        b = q(.003 - .002 * abs(i - 1.2), -.094 + .004 * abs(i - 1.2) ** 1.5, fz[i]); L_ = ln[i]; cu = np.radians([14, 34, 52]); P = [b + q(0, .018, 0), b]; a = cu[0]
        for j, m in enumerate((.46, .30, .24)): P.append(P[-1] + q(-math.sin(cu[j]) * L_ * m, -math.cos(cu[j]) * L_ * m, 0)); 
        R_ = np.array([1.02, 1.06, 1.02, .98, .88]) * rr[i] * k * f_; c.tube(P, R_, k=.0065 * k)
        for j in (2, 3): c.ball(P[j] + q(.0010, 0, 0), R_[j] * 1.0, k=.006 * k)
        for j in (2, 3): d = unit(P[j] - P[j - 1]); o = np.array([d[1], -d[0], 0]) * -1; c.crease(np.array([P[j] + np.array([math.cos(t) * R_[j] * .98, 0, math.sin(t) * R_[j]]) for t in np.linspace(-1, 1, 9)]), .0010, .0014)
        d = unit(P[4] - P[3]); nm = np.array([-d[1], d[0], 0]); nm = nm if nm[0] > 0 else -nm; o = P[4] - d * .0035 * k + nm * R_[4] * .66; M_ = np.array([nm, d, [0, 0, 1]]); c.ell(o, (.0030 * k, .0068 * k, .0060 * k), M_, k=.0009)
        c.ball(b + q(.0125, .004, 0), .0075 * k, k=.014 * k)
    T_ = [q(-.004, -.018, .030), q(-.010, -.048, .050), q(-.016, -.076, .058), q(-.021, -.099, .057)]; R_ = np.array([.0145, .0128, .0112, .0088]) * k * f_; c.tube(T_, R_, k=.010 * k); d = unit(T_[3] - T_[2]); nm = unit(np.cross(d, np.cross([.4, 0, 1.0], d))); c.ell(T_[3] - d * .003 * k + nm * R_[3] * .68, (.0030 * k, .0075 * k, .0062 * k), np.array([nm, d, np.cross(nm, d)]), k=.0009)
    for i in range(3): c.crease(np.array([q(.022, -.055 - .030 * t, (fz[i] + fz[i + 1]) / 2) for t in np.linspace(0, 1, 8)]), .0014, .0035)
    m = c.mesh((.002, .006)); J = rig(p); W_, F_ = J['handR'], J['foreR']; d = unit(W_ - F_); y = -d; z = np.array([0, 0, 1.0]); z = unit(z - y * (z @ y)); x = np.cross(y, z); m.P = (m.P @ np.array([x, y, z]) + W_).astype(np.float32); m.normals(); return m
def scarf(p, c0, h=0.0016, cl=None):
    s_ = p['scarf']; Q = curve(s_['path'], 40); c = Clay(Q.min(0) - .085, Q.max(0) + .085, h); q = c0.front(Q[10:, 0], Q[10:, 1]); q[:, 2] = np.maximum(q[:, 2], Q[10:, 2] * (Q[10:, 1] > 1.47)); q = q + c0.grad(q) * s_['t'] * 1.05; T_ = Q.copy(); w = sm(8, 20, np.arange(40))[:, None]; T_[10:] = Q[10:] * (1 - w[10:]) + q * w[10:]; T_[:, 2] = np.maximum(T_[:, 2], Q[:, 2]) if 0 else T_[:, 2]; T_ = ndi.gaussian_filter1d(T_, 2.0, axis=0, mode='nearest')
    N = unit(np.cross(unit(np.gradient(T_, axis=0)), [1.0, 0, 0])); N = unit(ndi.gaussian_filter1d(N, 1.5, axis=0, mode='nearest')); c.strip(T_, N, s_['tw'] * np.linspace(.80, 1.0, 40) ** .8, s_['t'], 0, 0, k=0); m = c.mesh((.004, .012)); return m, T_, N

# Eli, read off his drawing. coat rows: y, centre x, centre z, half width, front depth, back depth, squareness
ELI.update(hip=0.84, shx=0.215, shy=1.425, uarm=0.285, farm=0.285, handk=1.12, fingk=1.16, legx=0.112, legk=1.0, armout=32, sleeve=(0.088, 0.077, 0.068), waist=0.95, skirt=0.0085, front=-0.028, pocket=(0.165, 0.80, 0.062, 0.030),
  coat=[(0.500, 0, 0, .312, .262, .262, 2.5), (0.56, 0, 0, .309, .258, .258, 2.5), (0.75, 0, 0, .296, .246, .246, 2.5), (0.95, 0, 0, .274, .232, .226, 2.45), (1.12, 0, 0, .262, .224, .214, 2.4), (1.27, 0, -.002, .256, .214, .204, 2.35), (1.38, 0, -.006, .247, .192, .188, 2.3), (1.45, 0, -.010, .218, .162, .164, 2.2), (1.50, 0, -.014, .160, .132, .132, 2.1), (1.535, 0, -.016, .112, .112, .094, 2.0), (1.555, 0, -.016, .090, .094, .078, 2.0)],
  collar=dict(fold=[(0, 1.590, -.098), (.070, 1.587, -.078), (.112, 1.576, -.015), (.104, 1.553, .066), (.040, 1.514, .128)], edge=[(0, 1.528, -.142), (.112, 1.527, -.120), (.186, 1.520, -.012), (.172, 1.488, .092), (.100, 1.458, .162)], base=[(0, 1.520, -.094), (.062, 1.520, -.076), (.098, 1.512, -.012), (.090, 1.495, .062), (.034, 1.480, .118)], t=.0062), buttons=(.0140, (1.440, 1.296, 1.158, 1.023, .895, .770)), trouser=(.104, .094, .092), cuffy=.215, bootk=1.02, bootw=.074, boottop=.232, shaft=.077,
  scarf=dict(y=1.50, path=[(.062, 1.480, .118), (.066, 1.516, .134), (.078, 1.506, .172), (.090, 1.455, .186), (.104, 1.380, .21), (.112, 1.300, .23), (.115, 1.252, .235)], tx=.10, tw=.054, t=.0165, ribs=5))
def tweed(P, a, b, k=1.0):   # woven wool: two thread directions, flecks
    x, y, z = P.T; u = (np.arctan2(x, z) * .24) * 260 * k; v = y * 260 * k; w = .5 + .5 * np.sin(u) * np.sin(v); n = noise(P, 14, 4); f = noise(P, 700, 2); c = mixc(srgb(a), srgb(b), np.clip(.40 + .14 * w + .45 * (n - .5) + .5 * (f - .5), 0, 1)); return c
def cavc(m, c, a=.35, b=.25): ks = sorted(m.cav); return np.clip(c * (1 + a * np.clip(m.cav[ks[0]], -1, .4) + b * np.clip(m.cav[ks[1]], -1, .5))[:, None], 0, 1)
def build(p, old=False, fine=1.0, log=print):
    import time; t = time.time(); out = {}; H = lambda h: h * fine
    c0 = coat(p, H(.0024)); m = c0.mesh((.004, .014)); m.biggest(); C = tweed(m.P, *(p['coatcol_old'] if old and 'coatcol_old' in p else p['coatcol'])); x, y, z = m.P.T
    if old: hem = p['coat'][0][0]; wear = np.clip(sm(hem + .035, hem, y) * .8 + np.clip(m.cav[.004], 0, 1) * .55 + .25 * sm(.55, .75, noise(m.P, 7, 3)), 0, .8); C = mixc(C, srgb('#7d8d8c'), wear * .6)
    if old:   # a patch on his left elbow, darned with pale thread
        J = rig(p); e = J['foreR']; D = unit(J['handR'] - J['armR']); o_ = unit(np.array([.55, .30, -.78])); o_ = unit(o_ - D * (o_ @ D)); u_ = np.cross(D, o_); q = m.P - e; a_, b_, c_ = q @ D, q @ u_, q @ o_; an = np.arctan2(b_ / .046, a_ / .062); rr = np.hypot(b_ / .046, a_ / .062); on = (c_ > .01) & (m.P[:, 0] > .2) & (np.linalg.norm(q, axis=1) < .13)
        C = np.where((on & (rr < 1))[:, None], tweed(m.P, '#36505a', '#6d8a94', .8), C); st = on & (np.abs(rr - 1.0) < .13) & (np.sin(an * 21) > .35); C = np.where(st[:, None], srgb('#cfcabb'), C); m.push(np.where(on, .0022 * sm(1.03, .97, rr) + .0012 * st, 0))
    m.C = cavc(m, C, .45, .30); out['coat'] = m; log('coat', len(m.F), round(time.time() - t))
    if p.get('collar'): cl = collar(p, c0) if p.get('collar') else None; cl.C = cavc(cl, tweed(cl.P, *(p['coatcol_old'] if old and 'coatcol_old' in p else p['coatcol'])), .45, .3); out['collar'] = cl
    b = buttons(p, c0); b.C = np.clip(srgb(p['butcol']) * (.85 + .5 * noise(b.P, 260, 2))[:, None], 0, 1); out['buttons'] = b; log('buttons', len(b.F), round(time.time() - t))
    l = trousers(p, H(.0022)).mesh(); l.C = cavc(l, tweed(l.P, *p['trcol'], 1.3), .5, .3); out['legR'], out['legL'] = l, mirror(l)
    bt = boot(p, H(.0015)); bm = bt.mesh(); bm.biggest(.3); n = noise(bm.P, 40, 4); Cb = mixc(srgb(p['bootcol'][0]), srgb(p['bootcol'][1]), np.clip(.15 + .9 * (n - .25) + .5 * np.clip(bm.cav[.004], 0, 1), 0, 1)); Cb = np.where((bm.P[:, 1] < .0245)[:, None], srgb('#2b1c13') * (.8 + .5 * n)[:, None], Cb); bm.C = cavc(bm, Cb, .5, .3); lc = laces(p, bt).mesh((.002, .006)); lc.C = cavc(lc, np.tile(srgb('#b98a4a'), (len(lc.P), 1)) * (.8 + .4 * noise(lc.P, 500, 2))[:, None]); f = join([bm, lc]) if set(bm.cav) == set(lc.cav) else join([bm, lc]); out['bootR'], out['bootL'] = f, mirror(f); log('legs, boots', len(l.F), len(f.F), round(time.time() - t))
    hd = hand(p); x = srgb(p['skin']); n = noise(hd.P, 45, 4); q = mixc(x, srgb(p['flush']), np.clip(.55 * np.clip(hd.cav[.006], 0, 1) + .12 + .3 * (n - .5), 0, .5)); hd.C = cavc(hd, q, .45, .25); out['handR'], out['handL'] = hd, mirror(hd)
    sf, T_, Ns = scarf(p, c0, H(.0014)); s_ = p['scarf']; from scipy.spatial import cKDTree; d, i = cKDTree(T_).query(sf.P); ax = unit(np.gradient(T_, axis=0)); side = unit(np.cross(ax, Ns)); arcl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(T_, axis=0), axis=1))]; dv = sf.P - T_[i]; u = np.einsum('ij,ij->i', dv, side[i]) / s_['tw']; arc = arcl[-1] - (arcl[i] + np.einsum('ij,ij->i', dv, ax[i]))
    nr = s_['ribs']; ph = u * nr / 2; rib = np.abs(np.cos(ph * np.pi)) ** .6; st = np.abs(np.sin((arc + .0042 * np.abs(np.sin(ph * np.pi * 2)) * np.sign(np.sin(ph * np.pi * 2))) * np.pi / .0105)) ** .5; sf.push(.0042 * (rib - .6) + .0016 * (st - .6))
    q = np.tile(srgb(s_['col'][0]), (len(sf.P), 1)); hh = arc
    for a, b_ in s_['stripes']: q = np.where(((hh > a) & (hh < b_))[:, None], srgb(s_['col'][1]), q)
    q = q * (.48 + .36 * rib + .22 * st)[:, None]; sf.C = cavc(sf, q * (.9 + .25 * noise(sf.P, 90, 3))[:, None], .3, .3)
    if s_.get('ring'):
        g_ = s_['ring']; an = np.linspace(0, 2 * np.pi, 121); P = np.c_[np.sin(an) * g_['rx'], g_['y'] - g_['dip'] * np.cos(an) + .004 * np.sin(an * 3 + 1), np.cos(an) * g_['rz'] + g_['z']]; out_ = unit(np.c_[np.sin(an), np.full(121, .28), np.cos(an)]); cr = Clay(P.min(0) - .075, P.max(0) + .075, H(.0016)); cr.strip(P, out_, g_['w'] * (1 + .05 * np.sin(an * 2 + 1)), g_['t'], 0, 0, k=0); mr = cr.mesh((.004, .012)); a2 = np.arctan2(mr.P[:, 0] / g_['rx'], (mr.P[:, 2] - g_['z']) / g_['rz']); rb = np.abs(np.cos(a2 * g_['n'] / 2)) ** .6; yy = mr.P[:, 1] + g_['dip'] * np.cos(a2); s2 = np.abs(np.sin((yy + .004 * np.sin(a2 * g_['n'])) * np.pi / .0105)) ** .5; mr.push(.0040 * (rb - .6) + .0012 * (s2 - .6)); q = srgb(s_['col'][0]) * (.48 + .36 * rb + .20 * s2)[:, None]; mr.C = cavc(mr, q * (.9 + .25 * noise(mr.P, 90, 3))[:, None], .3, .3); sf = join([sf, mr])
    out['scarf'] = sf; log('hands, scarf', len(hd.F), len(sf.F), round(time.time() - t))
    s = head(p, H(.0013), old); ms = s.mesh((.0035, .011)); ms.biggest(); ms.C = paint(ms, skin(ms, p, old), p, old); out['head'] = ms; hr = (bob if p.get('bob') else hair)(p, s, H(.0015), old).mesh((.003, .010)); hr.C = hairc(hr, p, old); out['hair'] = hr; out['eyes'] = join(eyeballs(p))
    if p.get('hat'): ht = hatsculpt(p, H(.0018)); mt = ht.mesh(); mt.C = hatc(mt, p, ht.meta, old); out['hat'] = mt
    log('head done', len(ms.F), len(hr.F), round(time.time() - t)); return out
ELI.update(coatcol=('#1f3b46', '#466d7a'), coatcol_old=('#273b43', '#54707a'), butcol='#4a3527', trcol=('#33241a', '#5a432f'), bootcol=('#2c1a10', '#5e3d27'))
ELI['scarf'].update(col=('#bf4522', '#dcc49a'), stripes=((.042, .063), (.075, .096)))
ELI.update(sheet=dict(path='../art/eli_young_sheet.png', scale=462, cx=300, feet=998, z0=750, tone=srgb('#b97a56'), gain=1.10), sheet_old=dict(path='../art/eli_old_sheet.png', scale=462, cx=300, feet=998, z0=750, tone=srgb('#b97a56'), eyedy=-.003, gain=1.10))
if __name__ == '__main__':
    from look import look, sheet; from PIL import Image; old = 'old' in sys.argv; o = build(ELI, old, 1.25); ms = list(o.values()); print(sum(len(m.F) for m in ms)); z = np.array(Image.open('../art/eli_%s_sheet.png' % ('old' if old else 'young')).convert('RGB'))
    ims = [np.array(Image.fromarray(z[20:1010, 60:540]).resize((461, 950), Image.LANCZOS))] + [look(ms, a, 0, (0, 1.03, 0), 440, (520, 950)) for a in (0, -35, -90, 180)]; sheet('b.jpg', ims)
