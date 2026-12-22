# Skin painted from his drawings: the drawn face is laid onto the sculpted one from the front and from the side, keeping only pixels that are really skin.
import numpy as np, cv2
from clay import sm, srgb
def load(path):
    a = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB).astype(np.float32) / 255; return a
def prep(img, box, eyes, tone, up=4):
    x0, y0, x1, y1 = box; c = img[y0:y1, x0:x1]; big = np.clip(cv2.resize(c, None, fx=up, fy=up, interpolation=cv2.INTER_CUBIC), 0, 1); b2 = cv2.GaussianBlur(big, (0, 0), up * .9); big = np.clip(big + .55 * (big - b2), 0, 1)
    lab = cv2.cvtColor(big, cv2.COLOR_RGB2LAB); t = cv2.cvtColor(np.float32([[tone]]), cv2.COLOR_RGB2LAB)[0, 0]; ch = np.hypot(lab[..., 1], lab[..., 2]); tc = np.hypot(t[1], t[2]); hue = np.arctan2(lab[..., 2], lab[..., 1]); ht = np.arctan2(t[2], t[1])
    ok = (lab[..., 0] > 46) & (ch > tc * .52) & (np.abs(hue - ht) < .42); ok = cv2.morphologyEx(ok.astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    hole = np.zeros(ok.shape, np.uint8)
    for ex, ey, rx, ry in eyes: cv2.ellipse(hole, (int((ex - x0) * up), int((ey - y0) * up)), (int(rx * up), int(ry * up)), 0, 0, 360, 1, -1)
    if hole.any(): big = cv2.inpaint((big * 255).astype(np.uint8), hole, 9, cv2.INPAINT_TELEA).astype(np.float32) / 255; ok = np.maximum(ok, hole)
    ok = cv2.morphologyEx(ok, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); d = cv2.distanceTransform(ok, cv2.DIST_L2, 5); return big, sm(1.0 * up, 3.2 * up, d).astype(np.float32), up, x0, y0
def take(P, px, py):
    big, ok, up, x0, y0 = P; n = len(px); W = 4096; k = -n % W; f = lambda a: np.pad(a.astype(np.float32), (0, k)).reshape(-1, W); u, v = f((px - x0 + .5) * up - .5), f((py - y0 + .5) * up - .5)
    C = cv2.remap(big, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT).reshape(-1, 3)[:n]; w = cv2.remap(ok, u, v, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0).reshape(-1)[:n]; return C, w
def paint(m, C, p, old=False):
    s = p['sheet_old'] if old and 'sheet_old' in p else p.get('sheet')
    if not s: return C
    img = load(s['path']); sc, cx, fy, z0 = s['scale'], s['cx'], s['feet'], s['z0']; X, Y, Z = m.P.T; N = m.N; top, bot = fy - (p['ey'] + .12) * sc, fy - (p['chin'] - .05) * sc; ax = np.abs(X)
    E = [(cx + k * p['ex'] * sc, fy - (p['ey'] + s.get('eyedy', 0)) * sc, .036 * sc, .0175 * sc) for k in (-1, 1)]; F = prep(img, (int(cx - .2 * sc), int(top), int(cx + .2 * sc), int(bot)), E, s['tone']); S = prep(img, (int(z0 - .08 * sc), int(top), int(z0 + .30 * sc), int(bot)), [(z0 + (p['ez'] + .028) * sc, fy - p['ey'] * sc, .020 * sc, .016 * sc)], s['tone'])
    dy = s.get('eyedy', 0); cf, wf = take(F, cx + X * sc, fy - (Y + dy) * sc); cs, ws_ = take(S, z0 + Z * sc, fy - (Y + dy) * sc); wf = wf * sm(.06, .34, N[:, 2]); ws_ = ws_ * sm(.45, .80, np.abs(N[:, 0])) * (Z > -.02) * (1 - wf)
    ov = (wf > .9) & (np.abs(N[:, 0]) > .6) & (take(S, z0 + Z * sc, fy - (Y + dy) * sc)[1] > .9); cs = np.clip(cs * (np.median(cf[ov], 0) / np.median(cs[ov], 0) if ov.sum() > 500 else 1), 0, 1)   # match the side drawing's light to the front's
    lum = lambda c: c @ np.array([.3, .59, .11]); w = (wf + ws_)[:, None]; mix = (cf * wf[:, None] + cs * ws_[:, None]) / np.maximum(w, 1e-4); good = w[:, 0] > .8; r = np.median(mix[good], 0) / np.median(C[good], 0); base = np.clip(C * r, 0, 1)   # the parts no drawing shows are tinted to match
    q = mix * w + base * (1 - w); k = s.get('gain', 1.0); q = np.clip(q * k, 0, 1); cv = m.cav; ks = sorted(cv); print('painted', round(float((w[:, 0] > .5).mean()), 2), 'tint', np.round(r, 2)); return np.clip(q * (1 + .16 * np.clip(cv[ks[0]], -1, .3))[:, None], 0, 1)
