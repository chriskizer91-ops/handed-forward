# Takes pictures of the three of them in any pose, to check the bodies. python3 tools/poses.py stand walk sit write talk climb carry hammer row old
import sys; sys.path.insert(0, __file__.rsplit('/', 1)[0]); from rig import Rig
import cv2, numpy as np
which = sys.argv[1:] or ['stand', 'walk', 'sit']
SET = """(o) => { const H = __HF, V = H.THREE.Vector3, w = H.wick, e = H.eli, j = H.june; H.G.mode = 'cut'; H.camFree(); H.setWorld(o.old ? 5 : 2); e.setAge(o.old ? 3 : 0); H.applyTime(o.t || 0.36); H.WX.cover = 0.15; for (const id of ['title','box','obj','act','nb','mute','dayNo']) document.getElementById(id).style.visibility = 'hidden'; document.getElementById('fade').style.opacity = 0;
 const B = new V(-17.2, 0, 15.0); B.y = w.rig.root.position.y; const base = o.base || [-12.5, 3.2, 7]; let i = 0; for (const a of [e, w, j]) { a.visible = true; a.look = null; a.talking = !!o.talk; a.gest = (o.talk || 0) - 1; a.wasT = false; a.carry = null; a.hammerT = 0; a.fixed = { pos: new V(base[0] - (i - 1) * 0.85, base[1] + (o.dy || 0) * (a === w ? 0 : 1), base[2]), yaw: (o.yaw || 0) + Math.PI, pose: o.pose }; if (o.moods) a.mood = o.moods; i++; }
 if (o.carry) { w.fixed.pose = 'stand'; } if (o.hammer) { e.hammerT = 99; } H.__carry && H.__carry(w, o.carry || null); if (o.look) { e.look = w; w.look = e; j.look = w; }
 const c = (o.cam || [0, 1.15, 3.9]).slice(), l = (o.at || [0, 0.92, 0]).slice(); c[0] *= -1; c[2] *= -1; l[0] *= -1; H.camTo(new V(base[0] + c[0], base[1] + c[1], base[2] + c[2]), new V(base[0] + l[0], base[1] + l[1], base[2] + l[2])); H.cam.snap = true; H.camera.fov = 30; }"""
V = dict(hammer=dict(pose='stand', hammer=1, carry='stone', yaw=.5), wside=dict(pose='walk', yaw=1.57, cam=[0, 1.0, 1.9], at=[0, .62, 0]), wback=dict(pose='stand', yaw=2.6, cam=[0, 1.0, 1.9], at=[0, .72, 0]), stand=dict(pose='stand'), look=dict(pose='stand', look=1), walk=dict(pose='walk', yaw=1.0), side=dict(pose='walk', yaw=1.57), sit=dict(pose='sit', yaw=.5, dy=-.35), write=dict(pose='write', yaw=.9), talk1=dict(pose='stand', talk=1, yaw=.3), talk2=dict(pose='stand', talk=2, yaw=.3), talk3=dict(pose='stand', talk=3, yaw=.3), climb=dict(pose='climbing', yaw=2.4), back=dict(pose='stand', yaw=3.14), old=dict(pose='stand', old=1, yaw=.25), oldwalk=dict(pose='walk', old=1, yaw=1.2),
  face=dict(pose='stand', cam=[-0.85, 1.62, 1.55], at=[-0.85, 1.60, 0], yaw=.25), facej=dict(pose='stand', cam=[0.85, 1.62, 1.55], at=[0.85, 1.60, 0], yaw=.25), facew=dict(pose='stand', cam=[0, 1.15, 1.6], at=[0, .85, 0], yaw=.3), faceold=dict(pose='stand', old=1, cam=[-0.85, 1.62, 1.55], at=[-0.85, 1.55, 0], yaw=.25))
ims = []
with Rig(quiet=True, w=960, h=720, scale=1) as r:
    r.js("__HF.audioStart=()=>{}"); r.step(500)
    for n in which:
        o = V[n]; r.pg.evaluate(f'({SET})({__import__("json").dumps(o)})')
        if n.startswith('blink'): pass
        r.step(700 if 'walk' not in n and n != 'side' else 900); p = r.shot('pose_' + n); ims.append(cv2.imread(p))
    print('errors', r.errs[:5])
k = len(ims); cols = min(3, k); rows = [np.hstack(ims[i:i + cols] + [np.zeros_like(ims[0])] * (cols - len(ims[i:i + cols]))) for i in range(0, k, cols)]; o = np.vstack(rows); f = min(1, 1900 / o.shape[1]); cv2.imwrite('/tmp/shots/poses.jpg', cv2.resize(o, None, fx=f, fy=f, interpolation=cv2.INTER_AREA))
