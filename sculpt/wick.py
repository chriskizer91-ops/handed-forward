# Wick, sculpted. Every joint is a real ball sitting in a real cup, so each piece can turn without tearing.
from body import *
from bake import occlusion, lowpoly, b64, VP
import json
HK = 1.24   # hands a little big for him, like a child's
HS = np.array([1, .94, .98]); PI2 = 2 * np.pi
def ring(c, y, r, cx=0, cz=0, d=.0016, w=.0022, sq=1.0, n=90): a = np.linspace(0, PI2, n); c.crease(c.snap(np.c_[cx + np.sin(a) * r, np.full(n, y), cz + np.cos(a) * r * sq]), d, w)
def head_w(h):
    c = Clay((-.31, -.29, -.31), (.31, .28, .31), h); c.ell((0, 0, 0), .26 * HS)
    for s in (-1, 1): c.ell((s * .120, -.080, .110), (.105, .080, .100), k=.10)       # full cheeks
    c.ell((0, -.135, .090), (.095, .070, .105), k=.09)                                    # a small chin
    c.cone((-.10, .070, .205), (.10, .070, .205), .020, .020, k=.07)                       # brow, barely there
    c.g = ndi.gaussian_filter(c.g, .006 / h, truncate=2.5)
    for s in (-1, 1):   # each eye sits in a shallow dish with a soft rim
        o = c.front(s * .088, .0)[0]; n = c.grad(o[None])[0]; ax = unit(np.cross([0, 1, 0], n)); up = np.cross(n, ax); M_ = np.array([ax, up, n]); c.ell(o + n * .012, (.047, .062, .022), M_, k=.014, cut=True); a = np.linspace(0, PI2, 70); q = o + np.outer(np.cos(a) * .043, ax) + np.outer(np.sin(a) * .057, up)
        c.tube(c.snap(q), .0022, k=.012)
    # a mould line round the back of the head, chips along it where the glaze has gone
    a = np.linspace(1.75, PI2 - 1.75, 120); c.crease(c.snap(np.c_[np.sin(a) * .25, np.full(120, -.052), np.cos(a) * .25]), .0013, .0020); r = rng(4)
    for i in range(9): t = r.uniform(1.9, PI2 - 1.9); q = c.snap([[math.sin(t) * .25, -.052 + r.normal(0, .003), math.cos(t) * .25]])[0]; c.ell(q, (r.uniform(.003, .007), r.uniform(.002, .004), .0025), k=.002, cut=True)
    c.ell((0, -.245, 0), (.092, .034, .092), k=.006, cut=True)     # cup for the neck ball
    a = np.linspace(0, PI2, 80); c.tube(c.snap(np.c_[np.sin(a) * .098, np.full(80, -.222), np.cos(a) * .096]), .0070, k=.012); return c
RUN = ((.35, .46, 1.0), (.66, .26, .7), (1.2, .28, .9), (1.95, .64, 1.15), (2.24, .38, .75), (2.7, .30, .95), (3.5, .54, 1.1), (3.80, .28, .7), (4.25, .25, .8), (4.95, .42, 1.0), (5.24, .24, .65), (5.7, .33, .9))
def wax_w(h):
    R = .26; c = Clay((-.31, -.10, -.31), (.31, .33, .31), h); r = rng(21); sp = lambda R_, th, az: np.array([math.sin(th) * math.cos(az) * R_, math.cos(th) * R_, math.sin(th) * math.sin(az) * R_]) * HS
    def cap(X, Y, Z, g):
        x, y, z = X / HS[0], Y / HS[1], Z / HS[2]; rr = np.sqrt(x * x + y * y + z * z) + 1e-6; th = np.arccos(np.clip(y / rr, -1, 1)); az = np.arctan2(z, x) % PI2; ed = sum(.115 * k * np.exp(-((np.abs(az - a0 + np.pi) % PI2 - np.pi) / .15) ** 2) for a0, l_, k in RUN) + .47 + .040 * np.sin(az * 3 + 1) + .030 * np.sin(az * 5 + 2.2) + .018 * np.sin(az * 9); t = .0105 + .0050 * np.sin(az * 2 + th * 6) * sm(.1, .4, th) + .006 * sm(.10, .0, ed - th) ; t = t * np.sqrt(np.clip((ed - th) / .060, 0, 1)); return np.where(th < ed + .05, np.maximum(rr - R - t, R - .012 - rr), .05)
    c.field(cap); c.g = ndi.gaussian_filter(c.g, .0022 / h, truncate=2.5)
    # runs: each starts broad under the lip, narrows as it runs, and stops in a heavy bead
    for az, ln, k in RUN:
        n = 40; u = np.linspace(0, 1, n); wob = r.uniform(-.05, .05); P = np.array([sp(R + .0015, .44 + ln * t, az + wob * math.sin(t * 5 + az) * t) for t in u]); N = unit(P / HS ** 2); W = .0125 * k * (.80 + 1.6 * sm(.38, .0, u) + .42 * sm(.45, .95, u)) * np.sqrt(np.clip((1.02 - u) / .10, .02, 1)); T_ = W * (.50 + .22 * sm(.5, .95, u)); c.strip(P, N, W, T_, k=.010)
        if ln > .3: e = sp(R + .004, .44 + ln * r.uniform(.45, .6), az + .012); c.ell(e, np.array([.0125, .0150, .0100]) * k, k=.014)   # an older drop, caught on the way
    # the well round the wick: raised uneven lip, sunk pool
    top = R * HS[1]; a = np.linspace(0, PI2, 80); c.tube(np.c_[np.cos(a) * (.066 + .005 * np.sin(a * 3)), top + .004 + .0045 * np.sin(a * 2 + 1) - .002, np.sin(a) * (.066 + .004 * np.sin(a * 2))], .0125, k=.018); c.ell((0, top + .016, 0), (.056, .0165, .056), k=.006, cut=True)
    c.tube(curve([(.062, top + .006, .010), (.098, top - .004, .030), (.135, top - .030, .058), (.165, top - .058, .080)], 24), np.linspace(.013, .009, 24), k=.018); return c
def torso_w(h):   # up space: 0 at the hips
    c = Clay((-.31, -.07, -.27), (.31, .575, .27), h); prof = [(-.035, .070), (-.022, .118), (.0, .160), (.05, .200), (.12, .227), (.20, .243), (.28, .247), (.35, .236), (.42, .205), (.48, .150), (.515, .100), (.532, .080)]
    c.turned([(y, 0, 0, r_, r_ * .90, r_ * .90, 2.0) for y, r_ in np.c_[np.linspace(-.035, .532, 200), __import__('scipy.interpolate', fromlist=['x']).CubicSpline(*np.array(prof).T)(np.linspace(-.035, .532, 200))]]); c.g = ndi.gaussian_filter(c.g, .006 / h, truncate=2.5)
    for s in (-1, 1):
        c.cone((s * .150, .400, 0), (s * .214, .400, 0), .070, .068, k=.045); a = np.linspace(0, PI2, 80); c.tube(np.c_[np.full(80, s * .216), .400 + np.cos(a) * .061, np.sin(a) * .061], .0095, k=.010); c.ball((s * .236, .400, 0), .0580, k=.003, cut=True)      # shoulder cups
        c.ell((s * .100, .012, 0), (.080, .058, .082), k=.03); c.ball((s * .100, .000, 0), .0625, k=.004, cut=True); c.field(lambda X, Y, Z, g, s=s: g)
    # belly door ring for the lantern
    o = np.array([0, .255, .238]); a_ = -.08; n = np.array([0, math.sin(-a_), math.cos(a_)]); n = np.array([0, .08, .9968]); up = np.array([0, .9968, -.08]); a = np.linspace(0, PI2, 90); ax = np.array([1.0, 0, 0]); q = lambda r, z: o + n * z + np.outer(np.cos(a) * r, ax) + np.outer(np.sin(a) * r, up); c.tube(q(.080, -.010), .0165, k=.022); c.cone(o - n * .020, o + n * .05, .0660, k=.004, cut=True); c.crease(c.snap(q(.099, -.012)), .0016, .0022)
    ring(c, .455, .19, d=.0016, w=.0024, sq=.9); ring(c, .462, .185, d=.0010, w=.0016, sq=.9); ring(c, .070, .215, d=.0016, w=.0024, sq=.9)
    a = np.linspace(-.02, .44, 80); c.crease(c.snap(np.c_[np.zeros(80), a, np.full(80, -.25)]), .0012, .0018)                               # mould seam down the back
    r = rng(8)
    for i in range(16): t = r.uniform(0, PI2); y = [.455, .070][i % 2]; q = c.snap([[math.sin(t) * .22, y + r.normal(0, .002), math.cos(t) * .2]])[0]; c.ell(q, (r.uniform(.003, .008), r.uniform(.002, .0045), .005), k=.002, cut=True)
    # beads of slip round the neck, pressed on by hand
    for i in range(22): t = i / 22 * PI2; q = c.snap([[math.sin(t) * .13, .492 + r.normal(0, .0012), math.cos(t) * .118]])[0]; c.ball(q, .0068, k=.004)
    c.ell((0, .560, 0), (.080, .050, .076), k=.004, cut=True); return c
def seg(prof, h, cups=(), sq=1.0, bulge=None, rx=.08):   # a turned doll part (y down from its joint), hollowed where balls sit in it
    ys = [q[1] for q in prof]; lo, hi = min(ys), max(ys); c = Clay((-rx, lo - .012, -rx), (rx, hi + .012, rx), h); p = np.array(sorted([(y, r) for r, y in prof])); Y = np.linspace(lo, hi, 90); from scipy.interpolate import PchipInterpolator as I; R_ = I(p[:, 0], p[:, 1])(Y); c.turned([(y, 0, 0, r, r * sq, r * sq, 2.0) for y, r in zip(Y, R_)])
    if bulge: c.ell(bulge[0], bulge[1], k=.02)
    c.g = ndi.gaussian_filter(c.g, .0016 / h, truncate=2.5)
    for y, r in cups: c.ball((0, y, 0), r, k=.002, cut=True)
    return c
def ball_pin(r, h, z=0):   # a joint ball with a brass-coloured pin either side (pins are their own part)
    c = Clay((-r - .01,) * 3, (r + .01,) * 3, h); c.ball((0, 0, 0), r); a = np.linspace(0, PI2, 80); c.crease(np.c_[np.sin(a) * 0, np.sin(a) * r, np.cos(a) * r], .0014, .0016); return c
def pins(r, h): 
    c = Clay((-r - .012, -r, -r), (r + .012, r, r), h)
    for s in (-1, 1): c.cone((s * r * .7, 0, 0), (s * (r + .0015), 0, 0), r * .34); c.ell((s * (r + .001), 0, 0), (.0045, r * .30, r * .30), k=.002); c.box((s * (r + .0055), 0, 0), (.0022, r * .20, .0012), rot(20, 0, 0), rd=.0005, cut=True)
    return c
def hand_w(h):   # palm / knuckle segments / finger tips / thumb, y down from the wrist; palm faces -x (his left hand, mirrored for the right)
    p = Clay((-.040, -.075, -.050), (.040, .018, .058), h); p.cone((0, .004, 0), (0, -.012, 0), .0185, .0205); p.ell((.002, -.036, .000), (.0165, .034, .032), k=.014); p.ell((-.008, -.026, .018), (.0130, .022, .0135), k=.010); p.ball((0, .006, 0), .0170, k=.002, cut=True)
    fz = [.0225, .0078, -.0070, -.0210]; kn = [-.062, -.0650, -.0635, -.0590]; L1 = [.0190, .0215, .0205, .0165]; r_ = [.0088, .0092, .0088, .0080]
    for z, y, r in zip(fz, kn, r_): p.ball((.001, y + .004, z), r * 1.05, k=.008); p.ball((0, y - .002, z), r * .98, k=.001, cut=True)
    A = Clay((-.022, -.040, -.045), (.022, .014, .045), h * .8); B = Clay((-.022, -.036, -.045), (.022, .012, .045), h * .8); y0 = -.064
    for z, y, r, l in zip(fz, kn, r_, L1):
        d = y - y0; A.ball((0, d, z), r * .92); A.cone((0, d - .004, z), (0, d - l + .004, z), r * .98, r * .90, k=.002); A.crease(np.c_[np.sin(np.linspace(0, PI2, 24)) * r, np.full(24, d - .0085), z + np.cos(np.linspace(0, PI2, 24)) * r], .0009, .0010)
        b0 = d - l + .0215; B.ball((0, b0 - .001, z), r * .82); B.cone((0, b0 - .004, z), (-.0015, b0 - l * .70, z), r * .92, r * .80, k=.002); B.ball((-.002, b0 - l * .80, z), r * .84, k=.004)
    T_ = Clay((-.03, -.055, -.03), (.03, .016, .03), h * .8); T_.ball((0, 0, 0), .0105); T_.cone((0, -.004, 0), (-.001, -.020, .001), .0100, .0092, k=.002); T_.ball((-.001, -.024, .001), .0090, k=.0015); T_.cone((-.001, -.028, .001), (-.003, -.038, .002), .0092, .0082, k=.002); return p, A, B, T_
def foot_w(h):
    c = Clay((-.075, -.060, -.085), (.075, .040, .150), h); c.ell((0, -.030, .030), (.054, .036, .090)); c.ell((0, -.024, .080), (.052, .032, .048), k=.03); c.ell((0, -.018, -.028), (.040, .036, .036), k=.03); c.cone((0, -.010, -.004), (0, .016, -.002), .036, .032, k=.022); c.g = ndi.gaussian_filter(c.g, .003 / h, truncate=2.5)
    c.field(lambda X, Y, Z, g: np.maximum(g, -.0500 + .010 * sm(.07, .13, Z) - Y)); c.ball((0, .013, 0), .0265, k=.002, cut=True)
    a = np.linspace(0, PI2, 120); c.crease(c.snap(np.c_[np.sin(a) * .053, np.full(120, -.040) + .008 * sm(.07, .13, .030 + np.cos(a) * .09), .030 + np.cos(a) * .090]), .0022, .0022)   # sole line
    c.crease(c.snap(np.c_[np.linspace(-.05, .05, 40), np.linspace(-.05, .05, 40) ** 2 * -8 + .01, np.full(40, .072)]), .0016, .0026); return c
def parts(k=1.0):
    H = lambda h: h * k; o = {}
    o['head'] = (head_w(H(.0022)), 'porc'); o['wax'] = (wax_w(H(.0019)), 'wax'); o['torso'] = (torso_w(H(.0020)), 'porc')
    # arms (joint at 0): shoulder ball, upper arm, elbow, forearm, wrist, hand
    o['shoulder'] = (ball_pin(.054, H(.0014)), 'joint'); o['uarm'] = (seg([(.030, -.020), (.043, -.034), (.0475, -.054), (.0465, -.078), (.040, -.106), (.0355, -.128), (.0375, -.143), (.0385, -.150), (.034, -.156)], H(.0011), ((0, .0555), (-.170, .0305))), 'porc')
    o['elbow'] = (ball_pin(.0290, H(.0008)), 'joint'); o['elbowpin'] = (pins(.0290, H(.0006)), 'brass'); o['farm'] = (seg([(.029, -.012), (.0345, -.020), (.0355, -.040), (.0340, -.062), (.0285, -.090), (.0250, -.108), (.0275, -.117), (.0260, -.123)], H(.0010), ((0, .0305), (-.132, .0205))), 'porc'); o['wrist'] = (ball_pin(.0190, H(.0007)), 'joint')
    p, A, B, T_ = hand_w(H(.0007));  o['palm'], o['fingA'], o['fingB'], o['thumb'] = (p, 'porc'), (A, 'porc'), (B, 'porc'), (T_, 'porc')
    o['hipball'] = (ball_pin(.0590, H(.0014)), 'joint'); o['thigh'] = (seg([(.036, -.020), (.050, -.034), (.0560, -.055), (.0560, -.076), (.0500, -.104), (.0440, -.126), (.0455, -.140), (.0420, -.150)], H(.0011), ((0, .0605), (-.166, .0355)), bulge=((0, -.070, .008), (.052, .044, .052))), 'porc')
    o['knee'] = (ball_pin(.0340, H(.0009)), 'joint'); o['kneepin'] = (pins(.0340, H(.0006)), 'brass'); o['shin'] = (seg([(.034, -.012), (.0405, -.020), (.0420, -.040), (.0405, -.062), (.0350, -.084), (.0310, -.100), (.0330, -.110), (.0310, -.116)], H(.0010), ((0, .0355), (-.126, .0262)), bulge=((0, -.044, -.010), (.036, .030, .036))), 'porc'); o['ankle'] = (ball_pin(.0245, H(.0008)), 'joint'); o['foot'] = (foot_w(H(.0012)), 'porc')
    return o
BUD = dict(head=7000, wax=11000, torso=8000, shoulder=700, uarm=1500, elbow=600, elbowpin=500, farm=1300, wrist=400, palm=1500, fingA=1500, fingB=1500, thumb=600, hipball=700, thigh=1500, knee=600, kneepin=500, shin=1300, ankle=400, foot=2000)
# where everything stands (root space), for the soft shadows; 1 = his left (+x)
def place():
    A = np.array([.232, .34 + .40, 0]); E_ = A + [0, -.170, 0]; W_ = E_ + [0, -.132, 0]; K_ = np.array([.1, .345 - .166, 0]); N_ = K_ + [0, -.126, 0]; q = lambda n, o, m=False: (n, np.array(o, float), m); L_ = []
    for m in (False, True): L_ += [q('shoulder', A, m), q('uarm', A, m), q('elbow', E_, m), q('elbowpin', E_, m), q('farm', E_, m), q('wrist', W_, m), q('palm', W_, m), q('fingA', W_ + np.array([0, -.064, 0]) * HK, m), q('fingB', W_ + np.array([0, -.0855, 0]) * HK, m), q('thumb', W_ + np.array([-.010, -.022, .028]) * HK, m), q('hipball', (.1, .345, 0), m), q('thigh', (.1, .345, 0), m), q('knee', K_, m), q('kneepin', K_, m), q('shin', K_, m), q('ankle', N_, m), q('foot', N_ + [0, -.013, 0], m)]
    return L_ + [q('head', (0, 1.13, 0)), q('wax', (0, 1.13, 0)), q('torso', (0, .34, 0))]
if __name__ == '__main__':
    import sys; from look import look, sheet; k = float(sys.argv[1]) if len(sys.argv) > 1 else 1.5; o = parts(k); hi = {n: c.mesh((.003, .009)) for n, (c, _) in o.items()}; [setattr(hi[n], 'P', hi[n].P * np.float32(HK)) for n in ('palm', 'fingA', 'fingB', 'thumb')]; [m.biggest(.02) for m in hi.values()]; print({n: len(m.F) for n, m in hi.items()}, sum(len(m.F) for m in hi.values())); COL = dict(porc='#e8e1d5', joint='#ddd5c8', wax='#fff0d2', brass='#c8963c'); inst = []
    for n, off, mir in place():
        m = hi[n]; m.C = np.tile(srgb(COL[o[n][1]]), (len(m.P), 1)) * (1 + .5 * np.clip(m.cav[.003], -1, .2))[:, None]; q = mirror(m) if mir else m; r = Mesh((q.P + off * [-1 if mir else 1, 1, 1]).astype(np.float32), q.F); r.C = m.C; inst.append(r)
    ims = [look(inst, a, 0, (0, .72, 0), 560, (430, 860)) for a in (0, -35, -90, 180)] + [look(inst, -20, -8, (0, 1.17, 0), 1250, (760, 860))]; sheet('w.jpg', ims)
    if len(sys.argv) > 2:
        low = {n: lowpoly(m, BUD[n]) for n, m in hi.items()}; from scipy.spatial import cKDTree
        for n, m in low.items(): d, j = cKDTree(hi[n].P).query(m.P, k=3); m.N = unit(hi[n].N[j].sum(1)).astype(np.float32); m.cv = hi[n].cav[.003][j].mean(1)
        cast, seen_ = [], {}
        for n, off, mir in place(): q = mirror(low[n]) if mir else low[n]; cast.append(Mesh((q.P + off * [-1 if mir else 1, 1, 1]).astype(np.float32), q.F))
        out = dict(high=int(sum(len(hi[n].F) for n, _, _ in place())), parts={})
        for i, (n, off, mir) in enumerate(place()):
            if mir or n in seen_: continue
            seen_[n] = 1; m = low[n]; NEAR = dict(torso=('shoulder', 'hipball'), shoulder=('torso',), hipball=('torso',), head=('wax',), wax=('head',), uarm=('shoulder', 'elbow'), elbow=('uarm', 'farm'), farm=('elbow', 'wrist'), wrist=('farm', 'palm'), palm=('fingA', 'thumb'), fingA=('palm', 'fingB'), fingB=('fingA',), thumb=('palm',), thigh=('hipball', 'knee'), knee=('thigh', 'shin'), shin=('knee', 'ankle'), ankle=('shin', 'foot'), foot=('ankle',), elbowpin=(), kneepin=())[n]   # only things that never move away cast a painted shadow
            pl = place(); near = [cast[k_] for k_, (n2, _, m2) in enumerate(pl) if k_ == i or (n2 in NEAR and (m2 == mir or n in ('torso',)))]; ao = np.clip(occlusion(cast[i].P, m.N, near, n=120), 0, 1); ao = np.clip(ao * 1.15, 0, 1) * (1 + .5 * np.clip(m.cv, -1, 0)); lo, hi_ = m.P.min(0), m.P.max(0); q = np.round((m.P - lo) / (hi_ - lo) * 65535).astype(np.uint16)
            out['parts'][n] = dict(mat=o[n][1], lo=lo.tolist(), size=(hi_ - lo).tolist(), n=len(m.P), pos=b64(np.c_[q, np.zeros(len(q), np.uint16)]), nor=b64(np.c_[np.round(m.N * 127), np.zeros(len(q))].astype(np.int8)), ao=b64(np.round(np.clip(ao, 0, 1) * 255).astype(np.uint8)), idx=b64(m.F.astype(np.uint16)))
        os.makedirs('out', exist_ok=True); json.dump(out, open('out/wick_body.json', 'w'), separators=(',', ':')); print('low', sum(len(low[n].F) for n, _, _ in place()), 'high', out['high'], os.path.getsize('out/wick_body.json') / 1e6)
