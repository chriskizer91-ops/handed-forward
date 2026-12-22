# From sculpture to game model: thin each part down, lay it flat, and copy the sculpture's colour, bumps and soft shadow onto it.
from body import *
import xatlas, fast_simplification as fs, json, base64, time
from scipy.spatial import cKDTree
from PIL import Image
AO = ctypes.CDLL(os.path.abspath('libao.so')); RS = ctypes.CDLL(os.path.abspath('libras.so'))
BUD = dict(coat=9500, collar=1500, buttons=1300, legL=1500, legR=1500, bootL=4200, bootR=4200, handL=2800, handR=2800, scarf=3600, head=11000, hair=19000, hat=3600, eyes=1500)
DENS = dict(head=1.9, eyes=2.6, hair=1.25, handL=1.3, handR=1.3, buttons=1.4, bootL=1.05, bootR=1.05, legL=.6, legR=.6, coat=.92)
ROUGH = dict(coat=.95, collar=.95, scarf=.93, legL=.95, legR=.95, bootL=.52, bootR=.52, head=.70, handL=.70, handR=.70, hair=.66, hat=.93, eyes=.08, buttons=.35)
WEAVE = dict(coat=1, collar=1, legL=.6, legR=.6, hat=.35)
ORDER = ['hips', 'spine', 'chest', 'neck', 'head', 'tail'] + [b + s for s in 'LR' for b in ('arm', 'fore', 'hand', 'fingA', 'fingB', 'thumb', 'leg', 'shin', 'foot')] + ['coatFL', 'coatFR', 'coatBL', 'coatBR', 'eyeL', 'eyeR']
def lowpoly(m, n):
    P, F_ = m.P, m.F; k = len(F_)
    if k > n: P, F_ = fs.simplify(P, F_, target_reduction=1 - n / k, agg=5)
    r = Mesh(P.astype(np.float32), F_.astype(np.int32)); a = np.linalg.norm(np.cross(P[F_[:, 1]] - P[F_[:, 0]], P[F_[:, 2]] - P[F_[:, 0]]), axis=1); r.F = r.F[a > 1e-12]; r.normals(); return r
def smooth_w(W, F_, n, it=6):
    from scipy.sparse import coo_matrix; e = np.r_[F_[:, [0, 1]], F_[:, [1, 2]], F_[:, [2, 0]]]; e = np.r_[e, e[:, ::-1]]; A = coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)).tocsr(); A.data[:] = 1; d = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    for _ in range(it): W = .5 * W + .5 * (A @ W) / d
    return W
def weights(p, part, P, F_):
    J = rig(p); n = len(P); W = np.zeros((n, len(ORDER))); ix = {b: i for i, b in enumerate(ORDER)}; x, y, z = P.T; hip = p['hip']; a, b, _ = p['sleeve']
    def torso(w):
        s1 = sm(hip - .02, hip + .22, y); s2 = sm(hip + .22, hip + .44, y); W[:, ix['hips']] += w * (1 - s1); W[:, ix['spine']] += w * s1 * (1 - s2); W[:, ix['chest']] += w * s1 * s2
    if part in ('coat', 'buttons', 'collar', 'scarf'):
        wa = np.zeros(n)
        if part == 'coat':
            for s, k in ((-1, 'L'), (1, 'R')):
                S, E_ = J['arm' + k], J['fore' + k]; D = unit(E_ - S); q = P - S; t = q @ D; d = np.linalg.norm(q - t[:, None] * D, axis=1); L_ = p['uarm']; inside = sm(1.62, 1.12, d / np.interp(t, [0, L_, L_ * 2], [a, b, b])) * (x * s > 0); w = inside * sm(-.055, .085, t); f = sm(L_ - .055, L_ + .055, t); W[:, ix['arm' + k]] += w * (1 - f); W[:, ix['fore' + k]] += w * f; wa += w
        lg = sm(hip + .07, hip - .15, y) * (part in ('coat', 'buttons')); rgt = sm(-.11, .11, x); fr = sm(-.13, .13, z)   # the skirt hangs on four hidden bones, front and back of each leg
        for nm_, w_ in (('coatFL', fr * (1 - rgt)), ('coatFR', fr * rgt), ('coatBL', (1 - fr) * (1 - rgt)), ('coatBR', (1 - fr) * rgt)): W[:, ix[nm_]] += lg * w_ * (1 - wa)
        torso((1 - wa) * (1 - lg))
        if part == 'collar': W[:] = 0; W[:, ix['chest']] = .8; W[:, ix['neck']] = .2
        if part == 'scarf': W[:] = 0; t = sm(p['scarf']['y'] - .02, p['scarf']['y'] - .11, y); W[:, ix['chest']] = .55 * (1 - t); W[:, ix['neck']] = .45 * (1 - t); W[:, ix['tail']] = t
        if part == 'coat': W = smooth_w(W, F_, n, 10)
    elif part[:3] == 'leg': k = part[-1]; kn = J['shin' + k][1]; t = sm(kn + .065, kn - .065, y); W[:, ix['leg' + k]] = 1 - t; W[:, ix['shin' + k]] = t
    elif part[:4] == 'boot': k = part[-1]; t = sm(.115, p['boottop'] - .01, y); W[:, ix['foot' + k]] = 1 - t; W[:, ix['shin' + k]] = t
    elif part[:4] == 'hand':
        k = part[-1]; Wr = J['hand' + k]; D = unit(Wr - J['fore' + k]); t = (P - Wr) @ D / p['handk']; zz = P[:, 2] / p['handk'] - J['hand' + k][2] / p['handk']; th = sm(.036, .046, zz) * sm(.020, .040, t); fa = sm(.082, .102, t) * (1 - th); fb = sm(.118, .134, t) * (1 - th); W[:, ix['thumb' + k]] = th; W[:, ix['fingB' + k]] = fb; W[:, ix['fingA' + k]] = fa - fb; W[:, ix['hand' + k]] = 1 - th - fa; W = smooth_w(np.clip(W, 0, 1), F_, n, 2)
    elif part == 'eyes': W[:, ix['eyeL']] = x < 0; W[:, ix['eyeR']] = x > 0
    else:
        W[:, ix['head']] = 1
        if part == 'head': t = sm(p['chin'] - .015, p['chin'] - .085, y); W[:, ix['head']] = 1 - t; W[:, ix['neck']] = t
    o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); w = w / w.sum(1, keepdims=True); wi = np.round(w * 255).astype(int); wi[:, 0] += 255 - wi.sum(1); return o.astype(np.uint8), wi.astype(np.uint8)
def raster_uv(uv, F_, R_):   # for every texel: which triangle, and where in it
    tid = np.full((R_, R_), -1, np.int32); bc = np.zeros((R_, R_, 2), np.float32); S = np.c_[uv * R_, np.zeros(len(uv))].astype(np.float32); n = len(F_)
    # give each corner its own vertex so barycentrics and ids can be drawn with the ordinary rasteriser
    V = S[F_.ravel()]; T = np.arange(n * 3, dtype=np.int32).reshape(-1, 3); A = np.zeros((n * 3, 6), np.float32); A[0::3, 0] = 1; A[1::3, 1] = 1; i = np.repeat(np.arange(n), 3); A[:, 2] = i // 4096; A[:, 3] = i % 4096; Z = np.full(R_ * R_, 1e9, np.float32); O = np.zeros((R_ * R_, 6), np.float32)
    A = np.ascontiguousarray(A); V = np.ascontiguousarray(V); RS.ras(VP(T.ctypes.data), ctypes.c_long(n), VP(V.ctypes.data), VP(A.ctypes.data), VP(Z.ctypes.data), VP(O.ctypes.data), R_, R_); hit = Z < 1e8; O = O[hit]; idx = np.nonzero(hit)[0]; return idx, np.clip(np.round(O[:, 2]) * 4096 + np.round(O[:, 3]), 0, n - 1).astype(np.int64), O[:, :2]
def dilate(img, hit, it=10):
    import cv2; m = (~hit).astype(np.uint8); _, lab = cv2.distanceTransformWithLabels(m, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); ys, xs = np.nonzero(hit); src = np.zeros(lab.max() + 1, np.int64); src[lab[ys, xs]] = ys * img.shape[1] + xs; return img.reshape(-1, img.shape[2])[src[lab]].reshape(img.shape)
def occlusion(P, N, casters, n=160, scale=430):
    acc = np.zeros(len(P), np.float32); wt = acc.copy(); r = rng(1); W = H_ = 1100; ga = np.pi * (3 - 5 ** .5)
    CP = np.concatenate([m.P for m in casters]); o = np.cumsum([0] + [len(m.P) for m in casters]); CF = np.ascontiguousarray(np.concatenate([m.F + o[i] for i, m in enumerate(casters)]), np.int32); A = np.zeros((len(CP), 6), np.float32); O = np.zeros((W * H_, 6), np.float32)
    for i in range(n):
        yy = 1 - 1.72 * (i + .5) / n; rr = math.sqrt(max(0, 1 - yy * yy)); d = np.array([math.cos(ga * i) * rr, yy, math.sin(ga * i) * rr]); u = unit(np.cross(d, [0.01, 0, 1] if abs(d[2]) < .9 else [1, 0, 0.01])); v = np.cross(d, u); c = np.array([0, 1.03, 0]); M_ = np.array([u * scale, v * scale, -d]).T
        S = ((CP - c) @ M_).astype(np.float32); S[:, :2] += W / 2; Z = np.full(W * H_, 1e9, np.float32); RS.ras(VP(CF.ctypes.data), ctypes.c_long(len(CF)), VP(S.ctypes.data), VP(A.ctypes.data), VP(Z.ctypes.data), VP(O.ctypes.data), W, H_)
        Q = np.ascontiguousarray(((P + N * .004 - c) @ M_).astype(np.float32)); Q[:, :2] += W / 2; w = np.ascontiguousarray((N @ d).astype(np.float32) * (1 if yy > -.2 else .6)); AO.seen(VP(Q.ctypes.data), ctypes.c_long(len(Q)), VP(Z.ctypes.data), W, H_, F(.0045), VP(w.ctypes.data), VP(acc.ctypes.data), VP(wt.ctypes.data))
    return acc / np.maximum(wt, 1e-3)
def b64(a): return base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
def run(p, R_=2048, fine=1.0):
    t = time.time(); log = lambda *a: print(f'[{time.time() - t:5.0f}s]', *a, flush=True); nm = p['name']; hi = build(p, False, fine, log); lows = {k: lowpoly(m, BUD[k]) for k, m in hi.items()}; log('high', sum(len(m.F) for m in hi.values()), 'low', sum(len(m.F) for m in lows.values()))
    at = xatlas.Atlas(); keys = list(hi)
    for k in keys: at.add_mesh(lows[k].P * DENS.get(k, 1.0), lows[k].F.astype(np.uint32), lows[k].N)
    co = xatlas.ChartOptions(); co.max_cost = 3.0; co.max_iterations = 2; po = xatlas.PackOptions(); po.resolution = R_; po.padding = 4; po.bilinear = True; at.generate(co, po, False); log('laid flat', at.width, at.height, 'use', round(at.utilization, 2))
    P, N, UV, F_, JI, JW, PT, V0 = [], [], [], [], [], [], [], 0; ranges = {}
    for i, k in enumerate(keys):
        vm, ix, uv = at[i]; L_ = lows[k]; ji, jw = weights(p, k, L_.P, L_.F); s = max(at.width, at.height); uv = uv * np.array([at.width, at.height]) / s if uv.max() <= 1.001 else uv / s
        ranges[k] = [sum(len(f) for f in F_) * 3, len(ix) * 3]; P.append(L_.P[vm]); N.append(L_.N[vm]); UV.append(uv); F_.append(ix.astype(np.int64) + V0); JI.append(ji[vm]); JW.append(jw[vm]); V0 += len(vm)
    P, N, UV, F_, JI, JW = np.concatenate(P), np.concatenate(N), np.concatenate(UV), np.concatenate(F_), np.concatenate(JI), np.concatenate(JW); flat = np.linalg.norm(N, axis=1) < .7; N[flat] = N[~flat][cKDTree(P[~flat]).query(P[flat])[1]] if flat.any() else N[flat]; log('verts', len(P), 'tris', len(F_))
    idx, tid, bc = raster_uv(UV, F_, R_); b = np.c_[bc, 1 - bc.sum(1)]; tr = F_[tid]; tp = np.einsum('ij,ijk->ik', b, P[tr]); tn = unit(np.einsum('ij,ijk->ik', b, N[tr])); part = np.zeros(len(F_), np.int32)
    for i, k in enumerate(keys): part[ranges[k][0] // 3:(ranges[k][0] + ranges[k][1]) // 3] = i
    tpart = part[tid]; e1, e2 = P[F_[:, 1]] - P[F_[:, 0]], P[F_[:, 2]] - P[F_[:, 0]]; d1, d2 = UV[F_[:, 1]] - UV[F_[:, 0]], UV[F_[:, 2]] - UV[F_[:, 0]]; det = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]; det = np.where(np.abs(det) < 1e-14, 1e-14, det)[:, None]; Tn = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / det; Bn = (e2 * d1[:, 0:1] - e1 * d2[:, 0:1]) / det; hit = np.zeros(R_ * R_, bool); hit[idx] = True; hit = hit.reshape(R_, R_)
    def sample(high, only=None):
        C = np.zeros((len(idx), 3), np.float32); G_ = np.zeros((len(idx), 3), np.float32)
        for i, k in enumerate(keys):
            s = tpart == i
            if not s.any() or (only and k not in only): continue
            m = high[k]; d, j = cKDTree(m.P).query(tp[s], k=4, workers=-1); w = 1 / (d + 2e-4) ** 2; same = np.einsum('ijk,ik->ij', m.N[j], tn[s]) > -.1; w = w * (same + 1e-4); w /= w.sum(1, keepdims=True); C[s] = np.einsum('ij,ijk->ik', w, m.C[j]); G_[s] = unit(np.einsum('ij,ijk->ik', w, m.N[j]))
        return C, G_
    def tangent(G_):
        n = tn; t_ = Tn[tid]; bb = Bn[tid]; t_ = t_ - n * np.einsum('ij,ij->i', t_, n)[:, None]; bb = bb - n * np.einsum('ij,ij->i', bb, n)[:, None]; m = np.maximum(np.linalg.norm(t_, axis=1), np.linalg.norm(bb, axis=1))[:, None] + 1e-12; t_ /= m; bb /= m; a = np.einsum('ij,ij->i', t_, t_); c = np.einsum('ij,ij->i', bb, bb); ab = np.einsum('ij,ij->i', t_, bb); gt = np.einsum('ij,ij->i', G_, t_); gb = np.einsum('ij,ij->i', G_, bb); de = np.maximum(a * c - ab * ab, 1e-6); u = (gt * c - gb * ab) / de; v = (gb * a - gt * ab) / de; w = np.maximum(np.einsum('ij,ij->i', G_, n), .12); return unit(np.c_[np.clip(u, -4, 4), np.clip(v, -4, 4), w])
    def put(v): im = np.zeros((R_ * R_, v.shape[1]), np.float32); im[idx] = v; return dilate(im.reshape(R_, R_, -1), hit)
    os.makedirs('out', exist_ok=True); save = lambda a, f, q: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'out/{f}.jpg', quality=q, subsampling=0 if q > 90 else 2)
    C, G_ = sample(hi); save(put(C), f'{nm}_color', 90); save(put(tangent(G_) * .5 + .5), f'{nm}_normal', 92); log('colour and bumps')
    med = [lowpoly(m, max(BUD[k] * 3, 3000)) for k, m in hi.items() if k != 'eyes']; ao = occlusion(tp, G_, med); ao = np.where(tpart == keys.index('eyes'), .35 + .65 * ao, ao); rg = np.array([ROUGH[k] for k in keys])[tpart]; wv = np.array([WEAVE.get(k, 0) for k in keys])[tpart]; lum = C.mean(1); rg = np.clip(rg + .10 * (1 - np.clip(ao * 1.2, 0, 1)), 0, 1); save(put(np.c_[np.clip(ao * 1.12, 0, 1) ** 1.1, rg, wv]), f'{nm}_ao', 90); log('soft shadow')
    if p.get('ages'):
        h2 = build(p, True, fine, lambda *a: None); C, G_ = sample(h2); save(put(C), f'{nm}_color_old', 90); save(put(tangent(G_) * .5 + .5), f'{nm}_normal_old', 92); log('older self')
    J = rig(p); J['tail'] = np.array([p['scarf']['tx'], p['scarf']['y'] - .03, .13])
    for a_, s_ in (('L', -1), ('R', 1)): J['eye' + a_] = np.array([s_ * p['ex'], p['ey'], p['ez']]); J['coatF' + a_] = np.array([s_ * p['legx'], p['hip'] + .02, .04]); J['coatB' + a_] = np.array([s_ * p['legx'], p['hip'] + .02, -.06])
    lo, hi_ = P.min(0), P.max(0); q = np.round((P - lo) / (hi_ - lo) * 65535).astype(np.uint16); s = [x for x in keys]
    o = dict(name=nm, verts=len(P), tris=len(F_), high=int(sum(len(m.F) for m in hi.values())), lo=lo.tolist(), size=(hi_ - lo).tolist(), bones=ORDER, joints={k: np.round(v, 4).tolist() for k, v in J.items()}, armout=p.get('armout', 30), hip=p['hip'], eye=[p['ex'], p['ey'], p['ez'], p['eR']], lids=[p['lidt'], p['lidb'], p.get('tilt', 1)], mouth=[p['mouthw'], p['mouth'], p['mz']], chin=p['chin'], browy=p['browy'], fringe=(p['bob']['fringe'] if p.get('bob') else 9), hand=p['handk'], parts=ranges,
      pos=b64(np.c_[q, np.zeros(len(q), np.uint16)]), nor=b64(np.c_[np.round(N * 127), np.zeros(len(N))].astype(np.int8)), uv=b64(np.round(np.clip(UV, 0, 1) * 65535).astype(np.uint16)), ji=b64(JI), jw=b64(JW), idx=b64(F_.astype(np.uint16 if len(P) < 65536 else np.uint32)))
    o['tex'] = R_; json.dump(o, open(f'out/{nm}_body.json', 'w'), separators=(',', ':')); log('saved', round(os.path.getsize(f'out/{nm}_body.json') / 1e6, 2), 'MB')
if __name__ == '__main__':
    ELI['ages'] = True; run({'eli': ELI}[sys.argv[1]] if sys.argv[1] == 'eli' else __import__('june').JUNE, 2048, float(sys.argv[2]) if len(sys.argv) > 2 else 1.0)
