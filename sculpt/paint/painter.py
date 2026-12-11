# Project a character reference sheet (front, side facing right, back) onto the high-poly sculpt as vertex colour.
# Coordinates are the game's: y up, the character faces +z, their left hand is +x.
import ctypes, os
import numpy as np, cv2
from PIL import Image

_lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libzbuf.so'))
_lib.zbuf.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_int]

def remap(img, x, y):
    n = len(x); m = -(-n // 4096) * 4096
    X = np.zeros(m, np.float32); Y = np.zeros(m, np.float32); X[:n] = x; Y[:n] = y
    r = cv2.remap(img, X.reshape(-1, 4096), Y.reshape(-1, 4096), cv2.INTER_LINEAR)
    return r.reshape(m, -1)[:n] if r.ndim == 3 else r.ravel()[:n]

def zbuf(tris_px, W, H):
    buf = np.full((H, W), np.inf, np.float32); t = np.ascontiguousarray(tris_px, np.float32)
    _lib.zbuf(t.ctypes.data, len(t), buf.ctypes.data, W, H); return buf

VIEWS = {  # name: (view direction toward camera, image component index)
    'front': (np.array([0, 0, 1.0]), 0), 'side': (np.array([-1.0, 0, 0]), 1), 'mirror': (np.array([1.0, 0, 0]), 1), 'back': (np.array([0, 0, -1.0]), 2)}

class Sheet:
    def __init__(self, path, model_tris, eye_model, eye_front, eye_side_x, head_k=None, head_occ=None):
        im = np.array(Image.open(path).convert('RGB')).astype(np.float32) / 255.0
        self.H, self.W = im.shape[:2]
        bg = np.median(np.r_[im[:20].reshape(-1, 3), im[-20:].reshape(-1, 3)], 0)
        m = (np.abs(im - bg).sum(2) > 30 / 255).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        keep = sorted([i for i in range(1, n) if st[i][4] > 20000], key=lambda i: st[i][0])
        self.comp = [st[i][:4] for i in keep]; self.mask = np.isin(lab, keep)
        # colour image with the background filled from the nearest drawn pixel, so samples just off the edge stay on the character
        d, lbl = cv2.distanceTransformWithLabels((~self.mask).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        ys, xs = np.nonzero(self.mask); src = np.zeros(lbl.max() + 1, np.int64); src[lbl[ys, xs]] = ys * self.W + xs
        self.img = im.reshape(-1, 3)[src[lbl]].reshape(im.shape); self.out_d = d
        self.in_d = cv2.distanceTransform(self.mask.astype(np.uint8), cv2.DIST_L2, 5)
        T = model_tris; self.Hm = T[..., 1].max(); x0, y0, w, h = self.comp[0]
        self.s = h / self.Hm; self.base = y0 + h
        # body mapping: centre each view on the model's own bounding box
        self.cx = {}
        for nm, (vd, ci) in VIEWS.items():
            a = self._axis(T.reshape(-1, 3), nm); cx0, _, cw, _ = self.comp[ci]
            self.cx[nm] = cx0 + cw / 2 - (a.max() + a.min()) / 2 * self.s
        # head mapping: anchored on the eyes, scaled so the eye spacing matches
        ex, ey, ez = eye_model
        self.k = head_k or (abs(eye_front[1][0] - eye_front[0][0]) / (2 * ex * self.s))
        self.hy = (eye_front[0][1] + eye_front[1][1]) / 2; self.hey = ey
        self.hcx = {'front': (eye_front[0][0] + eye_front[1][0]) / 2, 'side': eye_side_x, 'mirror': eye_side_x}
        bx, _, bw, _ = self.comp[2]; self.hcx['back'] = bx + bw / 2; self.hez = ez
        # depth buffers and per-row warps
        self.buf = {}; self.warp = {}
        for nm in VIEWS:
            for hd in (False, True):
                TT = T if (not hd or head_occ is None) else head_occ   # head, hair and eyes share one mapping, so they never hide each other
                P = self.project(TT.reshape(-1, 3), nm, hd).reshape(-1, 3, 3); self.buf[nm, hd] = zbuf(P, self.W, self.H)
            self.warp[nm] = self._row_warp(nm)

    def _axis(self, P, nm):
        return {'front': P[:, 0], 'back': -P[:, 0], 'side': P[:, 2], 'mirror': P[:, 2]}[nm]
    def project(self, P, nm, head):
        a = self._axis(P, nm); depth = {'front': -P[:, 2], 'back': P[:, 2], 'side': P[:, 0], 'mirror': -P[:, 0]}[nm]
        if head:
            ref = {'front': 0, 'back': 0, 'side': self.hez, 'mirror': self.hez}[nm]
            px = self.hcx[nm] + (a - ref) * self.s * self.k; py = self.hy - (P[:, 1] - self.hey) * self.s * self.k
        else:
            px = self.cx[nm] + a * self.s; py = self.base - P[:, 1] * self.s
        return np.c_[px, py, depth]
    def _row_warp(self, nm):
        # per image row, stretch the model's silhouette span onto the drawing's span
        sil = np.isfinite(self.buf[nm, False]); x0, y0, w, h = self.comp[VIEWS[nm][1]]
        lo, hi = max(0, x0 - 30), min(self.W, x0 + w + 30)
        ml = np.full(self.H, np.nan); mr = ml.copy(); dl = ml.copy(); dr = ml.copy()
        for r in range(y0, y0 + h):
            a = np.nonzero(sil[r, lo:hi])[0]; b = np.nonzero(self.mask[r, lo:hi])[0]
            if len(a) > 3 and len(b) > 3: ml[r], mr[r], dl[r], dr[r] = a[0] + lo, a[-1] + lo, b[0] + lo, b[-1] + lo
        if nm == 'mirror': pass
        rows = np.arange(self.H); ok = ~np.isnan(ml)
        out = []
        for arr in (ml, mr, dl, dr):
            v = np.interp(rows, rows[ok], arr[ok]); v = cv2.blur(v.reshape(-1, 1).astype(np.float32), (1, 21)).ravel(); out.append(v)
        return out
    def _apply_warp(self, nm, px, py):
        ml, mr, dl, dr = self.warp[nm]; r = np.clip(py.astype(int), 0, self.H - 1)
        sc = (dr[r] - dl[r]) / np.maximum(mr[r] - ml[r], 1)
        return dl[r] + (px - ml[r]) * np.clip(sc, 0.7, 1.4)
    def sample(self, P, N, head, base_col, w0=0.06, warp=True, reject=None):
        """P, N: world points and normals (n,3). Returns blended colour and the painted weight."""
        acc = base_col * w0; wsum = np.full(len(P), w0)
        for nm, (vd, ci) in VIEWS.items():
            q = self.project(P, nm, head); px, py, dp = q.T
            ix = np.clip(px.astype(int), 0, self.W - 1); iy = np.clip(py.astype(int), 0, self.H - 1)
            vis = dp <= self.buf[nm, head][iy, ix] + 0.025
            if warp and not head: px = self._apply_warp(nm, px, py)
            ix = np.clip(px, 0, self.W - 1.001); iy = np.clip(py, 0, self.H - 1.001)
            col = remap(self.img, ix, iy)
            od = remap(self.out_d, ix, iy)
            w = np.clip(N @ vd, 0, 1) ** (2 if nm in ('front', 'back') else 4) * vis * np.clip(1 - od / 8, 0, 1) * (0.7 if nm == 'mirror' else 1.0)
            if reject is not None: w = w * reject(col)
            acc += col * w[:, None]; wsum += w
        return acc / wsum[:, None], wsum - w0
    def straight_on(self, P, N, head):
        # colour seen straight from the front (or back, for points facing away), ignoring what hides it: a fallback for surfaces no drawing faces
        out = np.zeros((len(P), 3))
        for nm, sel in (('front', N[:, 2] >= 0), ('back', N[:, 2] < 0)):
            q = self.project(P[sel], nm, head); out[sel] = remap(self.img, np.clip(q[:, 0], 0, self.W - 1.001), np.clip(q[:, 1], 0, self.H - 1.001))
        return out

def brown_hair(c):
    # chestnut hair by hue (between the red coat and the mustard scarf), plus grey streaks; works on (..., 3) arrays
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; mx = c.max(-1); mn = c.min(-1); sat = (mx - mn) / np.maximum(mx, 1e-3)
    lum = c @ np.array([0.3, 0.55, 0.15], np.float32); hue = 60 * (g - b) / np.maximum(r - b, 1e-3)
    brown = np.clip((0.47 - lum) / 0.07, 0, 1) * np.clip((hue - 13) / 3, 0, 1) * np.clip((33 - hue) / 3, 0, 1) * (r >= mx - 1e-6)
    grey = np.clip((0.3 - sat) / 0.08, 0, 1) * np.clip((0.62 - lum) / 0.06, 0, 1) * np.clip((lum - 0.18) / 0.05, 0, 1)
    return np.maximum(brown, grey)

def drawn_hairness(path, E, eyeF, eyeSX, S, N, kind='dark'):
    """How much each point of the head shell (head-local coords, eyes at E) is covered by hair in the drawing, 0..1."""
    im = np.array(Image.open(path).convert('RGB')).astype(np.float32) / 255.0; Hh, Ww = im.shape[:2]
    bg = np.median(np.r_[im[:20].reshape(-1, 3), im[-20:].reshape(-1, 3)], 0)
    m = (np.abs(im - bg).sum(2) > 30 / 255).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m); keep = sorted([i for i in range(1, n) if st[i][4] > 20000], key=lambda i: st[i][0])
    mask = np.isin(lab, keep); comp = [st[i][:4] for i in keep]
    lum = im @ np.array([0.3, 0.55, 0.15], np.float32); mx = im.max(2); mn = im.min(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
    if kind == 'dark': hm = np.clip((0.30 - lum) / 0.08, 0, 1) * (im[..., 2] < im[..., 0] + 0.02)
    elif kind == 'brown':   # chestnut hair (and grey streaks); not the red coat, not the mustard scarf
        hm = brown_hair(cv2.GaussianBlur(im, (0, 0), 2.0))
    else: hm = np.clip((0.32 - sat) / 0.12, 0, 1) * np.clip((lum - 0.35) / 0.1, 0, 1)
    hm = cv2.morphologyEx(hm.astype(np.float32), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))   # thin dark lines (lids, nostrils, mouth) are not hair
    sp = abs(eyeF[1][0] - eyeF[0][0])
    for ex_, ey_ in list(eyeF) + [(eyeSX, (eyeF[0][1] + eyeF[1][1]) / 2)]:
        cv2.ellipse(hm, (int(ex_), int(ey_)), (int(sp * 0.27), int(sp * 0.17)), 0, 0, 360, 0, -1)
    if kind == 'brown':   # no beard: nothing between the eyes and the chin is hair (nostrils and smile lines are dark too)
        cx_ = (eyeF[0][0] + eyeF[1][0]) / 2; cy_ = (eyeF[0][1] + eyeF[1][1]) / 2
        cv2.ellipse(hm, (int(cx_), int(cy_ + sp * 0.95)), (int(sp * 0.62), int(sp * 0.95)), 0, 0, 360, 0, -1)
        cv2.ellipse(hm, (int(eyeSX + sp * 0.35), int(cy_ + sp * 0.95)), (int(sp * 0.55), int(sp * 0.9)), 0, 0, 360, 0, -1)
    hm = cv2.GaussianBlur((hm * mask).astype(np.float32), (0, 0), 2.5)
    d, lbl = cv2.distanceTransformWithLabels((~mask).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ys, xs = np.nonzero(mask); src = np.zeros(lbl.max() + 1, np.int64); src[lbl[ys, xs]] = ys * Ww + xs
    hm = hm.ravel()[src[lbl]].reshape(hm.shape)       # extend past the outline so the edge of the beard is not trimmed
    SK = abs(eyeF[1][0] - eyeF[0][0]) / (2 * E[0]); hy = (eyeF[0][1] + eyeF[1][1]) / 2
    cxF = (eyeF[0][0] + eyeF[1][0]) / 2; cxB = comp[2][0] + comp[2][2] / 2
    x, y, z = S.T; py = hy - (y - E[1]) * SK
    views = [(cxF + x * SK, np.clip(N[:, 2], 0, 1) ** 2), (eyeSX + (z - E[2]) * SK, np.clip(-N[:, 0], 0, 1) ** 4), (eyeSX + (z - E[2]) * SK, 0.7 * np.clip(N[:, 0], 0, 1) ** 4), (cxB - x * SK, np.clip(-N[:, 2], 0, 1) ** 2)]   # same weights as the painting, so shape and paint agree
    acc = np.zeros(len(S)); ws = np.full(len(S), 1e-3)
    for px, w in views:
        acc += remap(hm, np.clip(px, 0, Ww - 1.001), np.clip(py, 0, Hh - 1.001)) * w; ws += w
    return acc / ws
