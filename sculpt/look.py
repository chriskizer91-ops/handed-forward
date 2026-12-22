# quick clay-shaded pictures of big meshes
import ctypes, os, numpy as np, cv2
R = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libras.so')); VP = ctypes.c_void_p
def look(meshes, yaw=0, pitch=0, center=(0, 1.0, 0), scale=400, size=(500, 1000), ss=2, bg=(0.80, 0.80, 0.80), clay=False):
    W, H = size[0] * ss, size[1] * ss; Z = np.full(W * H, 1e9, np.float32); O = np.zeros((W * H, 6), np.float32); a, b = np.radians([yaw, pitch])
    Ry = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]]); Rx = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]]); M = Rx @ Ry
    for m in meshes:
        Q = (m.P - np.array(center)) @ M.T; S = np.c_[W / 2 + Q[:, 0] * scale * ss, H / 2 - Q[:, 1] * scale * ss, -Q[:, 2]].astype(np.float32); N = m.N @ M.T; C = m.C if (m.C is not None and not clay) else np.full((len(m.P), 3), 0.62)
        if clay and m.cav: C = C * (1 + 0.5 * np.clip(m.cav[min(m.cav)], -1, 0.6))[:, None]
        A = np.ascontiguousarray(np.c_[C, N], np.float32); F = np.ascontiguousarray(m.F, np.int32); S = np.ascontiguousarray(S); R.ras(VP(F.ctypes.data), ctypes.c_long(len(F)), VP(S.ctypes.data), VP(A.ctypes.data), VP(Z.ctypes.data), VP(O.ctypes.data), W, H)
    O = O.reshape(H, W, 6); Z = Z.reshape(H, W); hit = Z < 1e8; C, N = O[..., :3], O[..., 3:]; N = N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-6)
    lin = np.clip(C, 0, 1) ** 2.2; key = np.clip(N @ np.array([-0.45, 0.62, 0.64]), 0, 1)[..., None]; fill = np.clip(N @ np.array([0.7, 0.1, 0.6]), 0, 1)[..., None]; sky = (0.5 + 0.5 * N[..., 1:2])
    # cheap ambient shadow from depth
    zf = np.where(hit, Z, 0).astype(np.float32); ao = np.ones((H, W), np.float32)
    for r, s in ((9, .5), (31, .5)): m_ = cv2.blur(hit.astype(np.float32), (r * ss | 1,) * 2) + 1e-3; bl = cv2.blur(zf, (r * ss | 1,) * 2) / m_; ao *= 1 - s * np.clip((zf - bl) * scale / (r * 1.1), 0, 1)
    im = lin * (key * np.array([1.0, .95, .88]) * 0.95 + fill * np.array([.55, .65, .8]) * .3 + sky * np.array([.72, .8, .9]) * .42) * (0.35 + 0.65 * ao[..., None]); im = np.clip(im, 0, 1) ** (1 / 2.2)
    im = np.where(hit[..., None], im, np.array(bg)); return cv2.resize((im * 255).astype(np.uint8), size, interpolation=cv2.INTER_AREA)
def sheet(path, ims, h=None):
    if h: ims = [cv2.resize(i, (int(i.shape[1] * h / i.shape[0]), h), interpolation=cv2.INTER_AREA) for i in ims]
    cv2.imwrite(path, cv2.cvtColor(np.concatenate(ims, 1), cv2.COLOR_RGB2BGR), [1, 90])
