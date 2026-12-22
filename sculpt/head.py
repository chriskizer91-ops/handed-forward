from clay import *
# Faces. Numbers are metres, taken off the drawings: y up, z forward, their left is +x.
def rng(s): return np.random.default_rng(s)
def head(p, h=0.0013, old=False):
    ey, ex, ez, R = p['ey'], p['ex'], p['ez'], p['eR']; j = p['jaw']; s = p.get('fs', 1.0)
    c = Clay((-0.215, p['chin'] - 0.17, -0.22), (0.215, ey + 0.20, 0.32), h)
    ws, dz = p.get('ws', 1.0), p.get('dz', 0.0)   # narrower, shallower faces
    c.ell((0, ey + 0.045, -0.005), (p['skullw'], p.get('skullh', 0.165), 0.178 + dz)); c.ell((0, ey - 0.03, 0.045), (p['facew'], 0.135, 0.142 + dz), k=0.05); c.ell((0, p['mouth'] + 0.022, p['mz'] - 0.105), (0.098 * ws, 0.072, 0.094), k=0.06)
    c.ell((0, p['chin'] + 0.052, 0.062 + p.get('chinz', 0)), (j, 0.062, 0.098), k=0.07)
    for x in (-1, 1):
        c.ell((x * 0.086 * ws, ey - 0.056, 0.134 + dz), (0.048, 0.036, 0.040), rot(0, x * 28, x * -14), k=0.055)          # cheekbone
        c.cone((x * 0.0, ey + 0.050, 0.172 + dz), (x * 0.108 * ws, ey + 0.040, 0.124 + dz), 0.018 * p['brow'], 0.015 * p['brow'], k=0.06)   # brow ridge
    # nose
    n = p['nose']; ny = ey - n['len']; nz = n['z']
    c.cone((0, ey + 0.050, 0.150 + dz), (0, ny + 0.016, nz - 0.038), 0.007 * n['w'], 0.021 * n['w'], k=p.get('nosek', 0.075))
    for x in (-1, 1): c.ell((x * (ex + .004), ey - 0.001, ez + 0.034), (0.037, 0.022, 0.017), rot(0, x * 18, x * -4), k=0.045, cut=True)   # sockets
    c.g = ndi.gaussian_filter(c.g, .0048 / h, truncate=2.5)
    if 1: c.ell((0, ny, nz - 0.028), (0.028 * n['w'], 0.025 * n['w'], 0.031), rot(-12), k=0.026)
    for x in (-1, 1): c.ell((x * 0.028 * n['w'], ny - 0.004, nz - 0.050), (0.0165 * n['w'], 0.0165 * n['w'], 0.025), rot(0, x * 18, x * 14), k=0.016); c.ell((x * 0.014 * n['w'], ny - 0.0265 * n['w'], nz - 0.046), (0.0062, 0.0062, 0.010), rot(-10, x * 20), k=0.005, cut=True)
    # mouth
    my = p['mouth']; mw = p['mouthw']; mz = p['mz']
    c.ell((0, my + 0.004, mz - 0.036), (mw * 1.25, 0.036, 0.034), k=0.035)
    up = curve([(-mw, my + 0.010 * p['smile'], mz - 0.034), (-mw * .5, my - 0.002, mz - 0.012), (0, my - 0.0035, mz - 0.004), (mw * .5, my - 0.002, mz - 0.012), (mw, my + 0.010 * p['smile'], mz - 0.034)], 30); tp = np.sin(np.linspace(0.12, np.pi - 0.12, 30))
    c.tube(up + [0, 0.0068, -0.004], 0.0066 * p['lip'] * tp, k=0.010); c.tube(up + [0, -0.0085, -0.0045], 0.0085 * p['lip'] * tp ** 1.3, k=0.011); q = c.front(up[:, 0], up[:, 1]); c.crease(q, .0044 * tp ** .5, .0021)
    for x in (-1, 1): e = c.front(x * (mw + 0.002), my + 0.008 * p['smile'])[0]; c.ell(e + [0, 0, .003], (0.0045, 0.0045, 0.0048), k=0.008, cut=True)
    c.crease(np.c_[np.linspace(-0.02, 0.02, 12), np.full(12, my - 0.0235), np.full(12, mz)], 0.0025 * np.sin(np.linspace(0.2, 2.94, 12)), 0.007)
    # smile lines, crow's feet, brow lines: deeper with age
    a = p['age'] + (0.9 if old else 0); S = lambda n: np.sin(np.linspace(0.12, 3.02, n))
    for x in (-1, 1):
        q = curve([(x * 0.040, ny + 0.010, nz - 0.058), (x * 0.060, ny - 0.018, mz - 0.026), (x * (mw + 0.020), my + 0.002, mz - 0.046)], 18); c.crease(q, 0.0032 * p.get('lines', 1) * (0.45 + 0.6 * a) * S(18) ** .6, 0.0065)
        for i, (dy, ln) in enumerate(((0.012, 0.030), (0.000, 0.036), (-0.013, 0.032))):
            q = curve([(x * (ex + 0.044), ey + dy * .5, ez + 0.02), (x * (ex + 0.044 + ln * .5), ey + dy * 1.0 - 0.001, ez), (x * (ex + 0.044 + ln), ey + dy * 1.7 + 0.001, ez - 0.03)], 10); c.crease(q, 0.0016 * p.get('lines', 1) ** .5 * (0.25 + a) * np.linspace(1, 0.1, 10), 0.0022)
        q = curve([(x * (ex - 0.034), ey - 0.026, ez + 0.03), (x * ex, ey - 0.040, ez + 0.03), (x * (ex + 0.040), ey - 0.027, ez + 0.01)], 18); c.crease(q, 0.0024 * (0.35 + a * .8) * S(18), 0.0045)
        if a > 0.5: c.crease(curve([(x * 0.014, ey + 0.056, 0.19), (x * 0.0115, ey + 0.036, 0.19)], 8), 0.0016 * a * S(8), 0.003)
        if old: c.crease(curve([(x * 0.040, ey - 0.050, ez + 0.03), (x * 0.075, ey - 0.066, ez + 0.02), (x * 0.108, ey - 0.052, ez)], 16), 0.0022 * S(16), 0.005)
    for i in range(3):
        if a < 0.4: break
        X = np.linspace(-0.078, 0.078, 26); c.crease(np.c_[X, ey + 0.080 + i * 0.017 + 0.003 * np.sin(X * 45 + i * 2.2) - X ** 2 * 1.1, np.full(26, 0.17)], 0.0021 * a * S(26), 0.0032)
    if p.get('hat'): c.field(lambda X, Y, Z, g: np.maximum(g, Y - (ey + 0.090) - 0.13 * Z))   # the hat covers the rest
    # ears
    for x in ((-1, 1) if not p.get('bob') else ()):
        e = np.array([x * p['earx'], ey - 0.045, 0.004]); m = rot(8, x * 36, x * -10)
        c.ell(e, (0.012, 0.045, 0.030), m, k=0.010); c.ell(e + [0, -0.034, 0.008], (0.010, 0.014, 0.012), m, k=0.010)
        c.ell(e + [x * 0.011, 0.004, 0.002], (0.008, 0.030, 0.0165), m, k=0.006, cut=True); q = [e + np.array([x * 0.010, 0.026 * math.sin(t) + 0.004, 0.012 * math.cos(t) - 0.002]) for t in np.linspace(-0.4, 3.6, 14)]; c.tube(q, 0.0035, k=0.004); c.ell(e + [x * 0.009, -0.008, 0.020], (0.006, 0.008, 0.006), k=0.006)
    c.cone((0, p['chin'] - 0.14, -0.030), (0, p['chin'] + 0.06, -0.022), p['neck'] * 1.06, p['neck'], k=0.045)
    # eyelids: a shell over the eyeball with an almond opening, melted into the socket
    for x in (-1, 1):
        o = np.array([x * ex, ey, ez]); sl, (X, Y, Z) = c.part(o - 0.062, o + 0.062); X, Y, Z = X - o[0], Y - o[1], Z - o[2]; r = np.sqrt(X * X + Y * Y + Z * Z); u = X * x / R   # u: +1 at the outer corner
        th = np.degrees(np.arctan2(Y, np.maximum(Z, 1e-4))); w = np.clip(1 - ((u - 0.02) / 0.72) ** 2, 0, 1); lift = 3.0 * u * p.get('tilt', 1)
        top = p['lidt'] * w ** 0.62 + lift - 2; bot = -p['lidb'] * w ** 0.75 + lift - 2; shell = r - (R + 0.0050); fold = r - (R + 0.0078)
        up_ = np.maximum(shell, np.radians(top - th) * r); lo_ = np.maximum(r - (R + 0.0044), np.radians(th - bot) * r); lids = np.minimum(up_, lo_); lids = np.where(Z < -0.01, 0.05, lids)
        crease = np.abs(th - (top + 13 + 3 * w)) * np.pi / 180 * r; f2 = np.maximum(fold, np.radians(top + 13 - th) * r); f2 = np.where(Z < 0, 0.05, f2)
        g = c.g[sl]; k = 0.010; hh = np.clip(k - np.abs(g - lids), 0, k) / k; g2 = np.minimum(g, lids) - hh * hh * k * .25; k = 0.012; hh = np.clip(k - np.abs(g2 - f2), 0, k) / k; g2 = np.minimum(g2, f2) - hh * hh * k * .25
        opening = np.maximum(np.maximum(np.radians(th - top) * r, np.radians(bot - th) * r), -Z); clear = np.maximum(opening, r - (R + 0.030)); g2 = np.maximum(g2, -clear); g2 = np.maximum(g2, -(r - (R + 0.0007))); c.g[sl] = g2.astype(np.float32)
        c.ell(o + [-x * (R * 0.92), -0.004, R * 0.55], (0.005, 0.0042, 0.0045), k=0.003)   # inner corner
    return c
def eyeballs(p):
    parts = []
    from skimage.measure import marching_cubes as mc
    for x in (-1, 1):
        o = np.array([x * p['ex'], p['ey'], p['ez']]); n = 150; t = np.linspace(0, np.pi, n // 2); f = np.linspace(0, 2 * np.pi, n, endpoint=False); T, Fi = np.meshgrid(t, f, indexing='ij'); d = np.stack([np.sin(T) * np.cos(Fi), np.sin(T) * np.sin(Fi), np.cos(T)], -1).reshape(-1, 3); R = p['eR']
        bul = 0.0012 * np.exp(-(np.arccos(np.clip(d[:, 2], -1, 1)) / 0.42) ** 4); P = o + d * (R + bul)[:, None]; F_ = []
        for i in range(n // 2 - 1):
            for j in range(n): a, b = i * n + j, i * n + (j + 1) % n; F_ += [(a, a + n, b), (b, a + n, b + n)]
        m = Mesh(P.astype(np.float32), np.array(F_, np.int32)); look = np.array([-x * 0.045, 0.01, 1.0]); look /= np.linalg.norm(look); an = np.degrees(np.arccos(np.clip(d @ look, -1, 1))); q = d - look; phi = np.arctan2(q[:, 1], q[:, 0])
        ir, pu = p['iris'], p['pupil']; C = mixc(srgb('#f3ece2'), srgb('#d9b9a6'), sm(34, 62, an)); fib = 0.5 + 0.5 * np.sin(phi * 37 + 3 * np.sin(phi * 11)); k = sm(pu, ir, an); ic = mixc(srgb(p['eyecol'][0]), srgb(p['eyecol'][1]), np.clip(k * .9 + fib * .25 - 0.1, 0, 1)); ic = ic * (1 - 0.55 * sm(ir - 4, ir, an))[:, None]; C = mixc(C, ic, 1 - sm(ir - 0.9, ir + 0.9, an)); C = mixc(C, srgb('#0d0807'), 1 - sm(pu - 0.8, pu + 0.8, an))
        for dx, dy, r_, k_ in ((-.17, .20, 5.0, .95), (.16, -.17, 3.4, .30)): v_ = np.array([look[0] + dx, look[1] + dy, 1.0]); v_ /= np.linalg.norm(v_); C = mixc(C, srgb('#fff8ec'), k_ * sm(r_, r_ - 1.8, np.degrees(np.arccos(np.clip(d @ v_, -1, 1)))))
        m.C = C; m.N = d.astype(np.float32); parts.append(m)
    return parts
def skin(m, p, old=False):
    P, N = m.P, m.N; x, y, z = P.T; ey, ex = p['ey'], p['ex']; ax = np.abs(x); c = np.tile(srgb(p['skin']), (len(P), 1)); b = lambda cx, cy, cz, r: np.exp(-(((ax - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2) / r ** 2)); f = noise(P, 38, 4); f2 = noise(P, 160, 3); ny = ey - p['nose']['len']; ws, dz = p.get('ws', 1.0), p.get('dz', 0.0)
    c = mixc(c, srgb(p['flush']), np.clip((1.0 * b(0.092 * ws, ey - 0.056, 0.13 + dz, 0.044) + 0.30 * b(0, ny, p['nose']['z'], 0.030) + 0.6 * b(p['earx'], ey - .045, 0, 0.040)) * p['flushk'] * (0.75 + 0.5 * f), 0, 0.85))
    c = mixc(c, srgb(p['shade']), np.clip(0.12 * b(ex, ey, p['ez'] + 0.03, 0.038) + 0.35 * sm(p['chin'] + 0.02, p['chin'] - 0.05, y), 0, 0.7)); lid = np.exp(-((np.sqrt((ax - ex) ** 2 + (y - ey) ** 2 + (z - p['ez']) ** 2) - p['eR'] - 0.004) / 0.004) ** 2) * (z > p['ez'] + 0.01); c = mixc(c, srgb(p['lidcol']), 0.45 * lid)
    lash = np.exp(-((np.sqrt((ax - ex) ** 2 + (y - ey) ** 2 + (z - p['ez']) ** 2) - p['eR'] - 0.0015) / 0.0022) ** 2) * (z > p['ez'] + 0.008) * (y > ey - 0.004); c = mixc(c, srgb('#3a2018'), 0.75 * lash)
    lp = np.exp(-(np.maximum(0, ax - p['mouthw'] * .92) / 0.004) ** 2) * np.exp(-((y - p['mouth'] + 0.001 - 0.010 * p['smile'] * (ax / p['mouthw']) ** 2) / (0.0125 * p.get('lippaint', 1) * np.sqrt(np.clip(1.02 - (ax / p['mouthw']) ** 2, 0.02, 1)))) ** 4) * (z > p['mz'] - 0.04); c = mixc(c, srgb(p['lipcol']), 0.75 * lp * (N[:, 2] > 0.1))
    if p.get('freckles'):
        q = np.floor(P * 190); h = np.modf(np.sin(q @ np.array([12.9898, 78.233, 37.719])) * 43758.5453)[0] % 1; cc = (P * 190 - q - 0.5); d = np.linalg.norm(cc, axis=1); fr = (h > 0.80) * sm(0.48, 0.22, d) * np.clip(2.0 * b(0.060, ey - 0.048, 0.13, 0.044) + b(0, ey - 0.03, 0.18, 0.03), 0, 1); c = mixc(c, srgb('#a9663f'), 0.72 * fr)
    if old: q = noise(P, 55, 2, 9); c = mixc(c, srgb('#b98a6c'), 0.35 * sm(0.62, 0.72, q) * sm(ey - 0.02, ey + 0.06, y + 0.4 * ax))
    if p.get('stubble'): c = mixc(c, srgb('#7a5a4a'), p['stubble'] * sm(ey - 0.075, ey - 0.12, y))
    cv = m.cav; ks = sorted(cv); c = c * (1 + 0.34 * np.clip(cv[ks[0]], -1, 0.35) + 0.20 * np.clip(cv[ks[1]], -1, 0.5))[:, None] * (0.93 + 0.12 * f + 0.05 * f2)[:, None]; return np.clip(c, 0, 1)
ELI = dict(name='eli', ey=1.779, ex=0.069, ez=0.137, eR=0.0350, chin=1.555, jaw=0.118, skullw=0.160, facew=0.163, brow=1.0, nose=dict(len=0.062, z=0.272, w=1.06), mouth=1.642, mouthw=0.050, mz=0.222, smile=1.0, hat=True, lip=.8, age=0.34, earx=0.170, neck=0.078, lidt=27.5, lidb=18.5, tilt=-.5, iris=36, pupil=17, eyecol=('#4a2a13', '#865227'), skin='#d3966d', flush='#bb5438', flushk=1.05, shade='#b06c4c', lidcol='#b8735a', lipcol='#b5604f', chinz=0.0)
if __name__ == '__main__':
    import time, sys; from look import look, sheet; t = time.time(); from PIL import Image
    p = ELI; ims = []
    for old in (False, True):
        c = head(p, 0.0016, old); m = c.mesh(); m.biggest(); m.C = skin(m, p, old); print(len(m.F), time.time() - t); e = eyeballs(p)
        for a, b in ((0, 0), (-90, 0), (-35, 0)): ims.append(look([m] + e, a, b, (0, 1.72, 0.03), 1050, (480, 560)))
    s = np.array(Image.open('../art/eli_young_sheet.png').convert('RGB').crop((204, 60, 396, 284)).resize((480, 560), Image.LANCZOS)); ims.insert(0, s); sheet('h.jpg', ims, 470)
