// ================================================================ BODIES — Eli and June, and the bones that move all three of them
// The bodies are sculpted by sculpt/*.py (four to five million triangles each), then thinned to a game mesh with the detail baked on.
// This kit builds the skinned mesh, gives the face its shapes, and turns a pose ("walk", "sit", "write"…) into joint angles.
function createPeopleKit(THREE) {
  const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = () => new THREE.Quaternion(), X = V3(1, 0, 0), Y = V3(0, 1, 0), Z = V3(0, 0, 1);
  const sm = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }, clamp = (x, a, b) => Math.min(b, Math.max(a, x)), mix = (a, b, t) => a + (b - a) * t;
  const raw = (s, T) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return new T(u.buffer); };
  const PARENT = { spine: 'hips', chest: 'spine', neck: 'chest', head: 'neck', tail: 'chest' };
  for (const s of 'LR') Object.assign(PARENT, { ['arm' + s]: 'chest', ['fore' + s]: 'arm' + s, ['hand' + s]: 'fore' + s, ['fingA' + s]: 'hand' + s, ['fingB' + s]: 'fingA' + s, ['thumb' + s]: 'hand' + s, ['leg' + s]: 'hips', ['shin' + s]: 'leg' + s, ['foot' + s]: 'shin' + s, ['coatF' + s]: 'hips', ['coatB' + s]: 'hips', ['eye' + s]: 'head' });

  // cloth, skin, hair and leather in one material: colour, bumps, and a map holding soft shadow (red), roughness (green) and "is it wool" (blue)
  function clothMat(S) {
    const m = new THREE.MeshStandardMaterial({ map: S.c, normalMap: S.n, aoMap: S.ao, roughnessMap: S.ao, roughness: 1, aoMapIntensity: 0.9 }); m.color.setRGB(1.16, 1.16, 1.16);
    m.onBeforeCompile = s => {
      s.vertexShader = 'varying vec3 vRP,vRN;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvRP=position;vRN=normal;');
      s.fragmentShader = 'varying vec3 vRP,vRN;\n' + s.fragmentShader
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          if(!(dot(normal,normal)>.1))normal=vec3(0.,0.,1.);
          float wool=texture2D(roughnessMap,vRoughnessMapUv).b;
          {vec2 w=vec2(abs(vRN.x)>abs(vRN.z)?vRP.z:vRP.x,vRP.y)*640.;vec2 fw2=fwidth(w);float fade=wool*(1.-smoothstep(.9,2.4,max(fw2.x,fw2.y)));
           if(fade>.01){float k=step(0.,sin(w.x*.5)*sin(w.y*.5));float hgt=(k*abs(cos(w.x*.5))+(1.-k)*abs(cos(w.y*.5)))*.00055*fade;
            vec3 px=dFdx(-vViewPosition),py=dFdy(-vViewPosition);vec3 r1=cross(py,normal),r2=cross(normal,px);float det=dot(px,r1);vec3 gr=sign(det)*(dFdx(hgt)*r1+dFdy(hgt)*r2);vec3 nn=abs(det)*normal-gr;if(dot(nn,nn)>1e-24)normal=normalize(nn);diffuseColor.rgb*=1.-.22*fade*(1.-hgt/(.00055*fade+1e-6));}}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          {float rm=1.-clamp(dot(normal,normalize(vViewPosition)),0.,1.);diffuseColor.rgb*=1.+wool*rm*rm*.55;}`);
    };
    m.customProgramCacheKey = () => 'cloth'; return m;
  }
  // Faces: a few nudges, each a rule about position. The lids really close: they turn about the eyeball.
  function faceShapes(D) {
    const [ex, ey, ez, eR] = D.eye, [mw, my, mz] = D.mouth, [lt, lb, tilt] = D.lids, bump = (d, w) => { const t = Math.max(0, 1 - Math.abs(d) / w); return t * t * (3 - 2 * t); }, by = D.browy, D2R = Math.PI / 180;
    const fr = z => sm(0.03, 0.10, z), under = y => y < D.fringe - 0.006 ? 1 : 0;
    const lid = (x, y, z, amount, low) => {   // turn a point near the eye about the eyeball's centre
      const s = Math.sign(x) || 1, X0 = x - s * ex, Y0 = y - ey, Z0 = z - ez, r = Math.hypot(X0, Y0, Z0); if (r > eR + 0.020 || r < eR - 0.004 || Z0 < -0.002) return null;
      const u = clamp((X0 * s) / eR, -1, 1), w = Math.max(0, 1 - ((u - 0.02) / 0.72) ** 2), lift = 3 * u * tilt, top = lt * Math.pow(w, 0.62) + lift - 2, bot = -lb * Math.pow(w, 0.75) + lift - 2, th = Math.atan2(Y0, Math.max(Z0, 1e-4)) / D2R, near = 1 - sm(eR + 0.008, eR + 0.020, r);
      let d = 0; if (!low && th > (top + bot) / 2) d = -(top - bot + 1.5) * (1 - sm(top + 4, top + 34, th)) * amount; if (low && th <= (top + bot) / 2) d = (top - bot) * 0.42 * (1 - sm(-4, 26, bot - th)) * amount;
      d *= near; if (!d) return null; const a = -d * D2R, rho = Math.hypot(Y0, Z0), push = r < eR + 0.006 ? 0.0012 : 0, t2 = Math.atan2(Y0, Z0) - a; return [0, Math.sin(t2) * (rho + push) - Y0, Math.cos(t2) * (rho + push) - Z0];
    };
    return [
      (x, y, z) => [0, 0.014 * bump(Math.abs(x) - 0.072, 0.085) * bump(y - by, 0.034) * fr(z) * under(y), 0],                                              // brows up
      (x, y, z) => { const b = bump(y - by, 0.032) * fr(z) * under(y); return [-Math.sign(x) * 0.004 * bump(Math.abs(x) - 0.035, 0.04) * b, (0.013 * bump(Math.abs(x) - 0.030, 0.045) - 0.009 * bump(Math.abs(x) - 0.112, 0.045)) * b, 0]; },   // worry
      (x, y, z) => { const c = bump(Math.abs(x) - mw - 0.006, 0.045) * bump(y - my, 0.042) * fr(z), k = bump(Math.abs(x) - ex - 0.010, 0.055) * bump(y - ey + 0.052, 0.040) * fr(z), l = lid(x, y, z, 0.55, true) || [0, 0, 0]; return [Math.sign(x) * 0.007 * c, 0.012 * c + 0.007 * k + l[1], 0.007 * k + l[2]]; },   // smile
      (x, y, z) => { const j = sm(my + 0.006, my - 0.022, y) * sm(-0.06, 0.05, z) * sm(D.chin - 0.09, D.chin - 0.02, y); return [0, -0.017 * j, -0.005 * j]; },   // jaw
      (x, y, z) => lid(x, y, z, 1, false) || [0, 0, 0]];                                                                                                        // blink
  }
  function build(S, opts = {}) {
    const D = S.body, n = D.verts, q = raw(D.pos, Uint16Array), P = new Float32Array(n * 3); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = D.lo[k] + q[i * 4 + k] / 65535 * D.size[k];
    const nb = raw(D.nor, Int8Array), N = new Int8Array(nb), uv = raw(D.uv, Uint16Array), ji = raw(D.ji, Uint8Array), jw = raw(D.jw, Uint8Array), idx = raw(D.idx, n < 65536 ? Uint16Array : Uint32Array);
    const bones = {}, list = D.bones.map(nm => { const b = new THREE.Bone(); b.name = nm; bones[nm] = b; return b; }); const at = nm => V3(...D.joints[nm]);
    for (const nm of D.bones) { const p = PARENT[nm]; bones[nm].position.copy(at(nm)); if (p) { bones[p].add(bones[nm]); bones[nm].position.sub(at(p)); } bones[nm].userData.rest = bones[nm].position.clone(); }
    const root = new THREE.Group(); root.add(bones.hips); root.updateMatrixWorld(true); const skel = new THREE.Skeleton(list), mat = opts.mat || clothMat(S), meshes = [];
    const piece = (names, shapes) => {   // cut out some parts as their own mesh, so only the face pays for its shapes
      const map = new Int32Array(n).fill(-1), out = []; let c = 0; for (const nm of names) { const r = D.parts[nm]; if (!r) continue; for (let i = r[0]; i < r[0] + r[1]; i++) { const v = idx[i]; if (map[v] < 0) map[v] = c++; out.push(map[v]); } }
      const g = new THREE.BufferGeometry(), pick = (a, w, k, T) => { const o = new T(c * w); for (let v = 0; v < n; v++) { const j = map[v]; if (j >= 0) for (let e = 0; e < w; e++) o[j * w + e] = a[v * k + e]; } return o; };
      const pos = pick(P, 3, 3, Float32Array); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.BufferAttribute(pick(N, 4, 4, Int8Array), 4, true)); g.setAttribute('uv', new THREE.BufferAttribute(pick(uv, 2, 2, Uint16Array), 2, true)); g.setAttribute('skinIndex', new THREE.BufferAttribute(pick(ji, 4, 4, Uint8Array), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(pick(jw, 4, 4, Uint8Array), 4, true)); g.setIndex(new THREE.BufferAttribute(new Uint16Array(out), 1));
      if (shapes) { g.morphAttributes.position = shapes.map(f => { const a = new Float32Array(c * 3); for (let i = 0; i < c; i++) { const d = f(pos[i * 3], pos[i * 3 + 1], pos[i * 3 + 2]); a[i * 3] = d[0]; a[i * 3 + 1] = d[1]; a[i * 3 + 2] = d[2]; } return new THREE.Float32BufferAttribute(a, 3); }); g.morphTargetsRelative = true; }
      const m = new THREE.SkinnedMesh(g, mat); m.bind(skel, new THREE.Matrix4()); m.frustumCulled = false; m.castShadow = !opts.mat; m.receiveShadow = !opts.mat; root.add(m); meshes.push(m); return m;
    };
    piece(Object.keys(D.parts).filter(k => k !== 'head' && k !== 'hair')); const face = piece(['head', 'hair'], faceShapes(D)); face.updateMorphTargets();
    const a = D.armout * Math.PI / 180, L = (p, r) => at(p).distanceTo(at(r));
    return { root, bones, mat, meshes, face, D, person: true, J: bones, tiltA: a, hipJ: at('legR').sub(at('hips')), hipY: at('hips').y, L1: Math.abs(at('legR').y - at('shinR').y), L2: Math.abs(at('shinR').y - at('footR').y), ank: at('footR').y, A1: L('armR', 'foreR'), A2: L('foreR', 'handR'), sh: { L: at('armL').sub(at('chest')), R: at('armR').sub(at('chest')) }, cur: {}, t: 0 };
  }

  // ---------------------------------------------------------------- posing
  // K is a set of joints with rest measurements. Arms are thought of as hanging straight down; qd undoes the way they were held for sculpting.
  const q1 = Q(), q2 = Q(), v1 = V3(), v2 = V3(), v3 = V3(), m4 = new THREE.Matrix4();
  const eul = (x, y = 0, z = 0) => Q().multiply(q1.setFromAxisAngle(X, x)).multiply(q1.setFromAxisAngle(Z, z)).multiply(q1.setFromAxisAngle(Y, y)).clone();
  function to(K, nm, quat, k) { const b = K.J[nm]; if (b) { if (k >= 1) b.quaternion.copy(quat); else b.quaternion.slerp(quat, k); } }
  const down = (K, s) => K['qd' + s] || (K['qd' + s] = Q().setFromAxisAngle(Z, (s === 'R' ? -1 : 1) * K.tiltA)), conj = (qd, q) => qd.clone().invert().multiply(q).multiply(qd);
  // sw: swing (minus is forward), out: away from the body, tw: twist, bend: elbow, roll: forearm twist, hx/hz: wrist, curl: fingers 0..1.4
  function arm(K, s, o, k) {
    const g = s === 'R' ? 1 : -1, qd = down(K, s); let qa;
    if (o.ik) { if (o.grip) { const l = o.ik.distanceTo(K.sh[s]); o.ik.lerp(K.sh[s], o.grip / Math.max(l, 0.1)); } const r = solve(K, s, o.ik, o.pole || v3.set(g * 0.6, -0.9, -0.5)); qa = r.q; o.bend = r.bend; }
    else qa = Q().setFromAxisAngle(X, o.sw || 0).multiply(q1.setFromAxisAngle(Z, g * (o.out || 0))).multiply(q1.setFromAxisAngle(Y, g * (o.tw || 0)));
    to(K, 'arm' + s, qa.multiply(qd), k);
    to(K, 'fore' + s, conj(qd, Q().setFromAxisAngle(X, -(o.bend || 0)).multiply(q1.setFromAxisAngle(Y, g * (o.roll || 0)))), k);
    to(K, 'hand' + s, conj(qd, eul(o.hx || 0, 0, g * (o.hz || 0))), k);
    const c = o.curl ?? 0.35; to(K, 'fingA' + s, conj(qd, Q().setFromAxisAngle(Z, -g * c * 0.8)), k); to(K, 'fingB' + s, conj(qd, Q().setFromAxisAngle(Z, -g * c)), k); to(K, 'thumb' + s, conj(qd, Q().setFromAxisAngle(Z, -g * c * 0.45)), k);
  }
  function solve(K, s, T, pole) {   // reach for a point given in chest space
    const S = K.sh[s], d = v1.copy(T).sub(S), l = clamp(d.length(), Math.abs(K.A1 - K.A2) + 0.02, K.A1 + K.A2 - 0.004); d.normalize();
    const ca = (K.A1 * K.A1 + l * l - K.A2 * K.A2) / (2 * K.A1 * l), al = Math.acos(clamp(ca, -1, 1)), p = v2.copy(pole).addScaledVector(d, -pole.dot(d)).normalize();
    const u = d.clone().multiplyScalar(Math.cos(al)).addScaledVector(p, Math.sin(al)), f = S.clone().addScaledVector(d, l).sub(S.clone().addScaledVector(u, K.A1)).normalize();
    const y = u.clone().negate(), z = f.clone().addScaledVector(u, -f.dot(u)).normalize(), x = V3().crossVectors(y, z); return { q: Q().setFromRotationMatrix(m4.makeBasis(x, y, z)), bend: Math.acos(clamp(u.dot(f), -1, 1)) };
  }
  // put an ankle at a height above the ground and a distance ahead of the hip; the knee takes care of itself
  function leg(K, s, y, z, pitch, k, hipDrop = 0) {
    const g = s === 'R' ? 1 : -1, hy = K.hipY + K.hipJ.y + hipDrop, dy = hy - (K.ank + y), dz = z - K.hipJ.z, d = clamp(Math.hypot(dy, dz), Math.abs(K.L1 - K.L2) + 0.03, K.L1 + K.L2 - 0.001);
    const fw = Math.atan2(dz, dy) + Math.acos(clamp((K.L1 * K.L1 + d * d - K.L2 * K.L2) / (2 * K.L1 * d), -1, 1)), kn = Math.PI - Math.acos(clamp((K.L1 * K.L1 + K.L2 * K.L2 - d * d) / (2 * K.L1 * K.L2), -1, 1));
    legA(K, s, -fw, kn, fw - kn + pitch, k); return -fw;
  }
  function legA(K, s, th, kn, ft, k, out = 0) { const g = s === 'R' ? 1 : -1; to(K, 'leg' + s, Q().setFromAxisAngle(X, th).multiply(q1.setFromAxisAngle(Z, g * out)), k); to(K, 'shin' + s, Q().setFromAxisAngle(X, kn), k); to(K, 'foot' + s, Q().setFromAxisAngle(X, ft), k); K.th = K.th || {}; K.th[s] = th; }
  function skirt(K, dt, sit) {   // the coat is pushed by whichever leg reaches it first, and swings back late
    if (!K.J.coatFL) return; const { L, R } = K.th, k = 1 - Math.exp(-dt * 16), c = K.coat || (K.coat = { FL: 0, FR: 0, BL: 0, BR: 0 });
    const f = (a, b) => sit ? a * 0.93 : Math.min(a * 0.78, b * 0.30, 0.02), b = (a, o) => sit ? 0.10 : Math.max(a * 0.66, o * 0.26, -0.02);
    c.FL += (f(L, R) - c.FL) * k; c.FR += (f(R, L) - c.FR) * k; c.BL += (b(L, R) - c.BL) * k; c.BR += (b(R, L) - c.BR) * k; K.sit = (K.sit || 0) + ((sit ? 1 : 0) - (K.sit || 0)) * k;
    for (const n of ['FL', 'FR', 'BL', 'BR']) { K.J['coat' + n].rotation.x = c[n]; if (n[0] === 'B') { K.J['coat' + n].scale.y = 1 - 0.68 * K.sit; K.J['coat' + n].scale.z = 1 + 0.12 * K.sit; } }
  }
  const HOLD = { L: V3(), R: V3() };
  function pose(a, K, ps, dt, now, X_) {   // X_: extras from the game (slope, carrying, talking, hammer 0..1, stoop, head turn, oars)
    const J = K.J, P = K.person, sz = P ? 1 : 0.42, first = !K.set, k = first ? 1 : 1 - Math.exp(-dt * (ps === 'walk' ? 20 : 9)), ph = a.ph, st = X_.stoop || 0, br = Math.sin(now * 1.6 + a.speed), idle = Math.sin(now * 0.55 + a.speed * 3); K.set = true;
    let drop = 0, sway = 0, lean = 0, twist = 0, aL = {}, aR = {}, sit = false; const kk = first ? 1 : 1 - Math.exp(-dt * 10);
    if (ps === 'walk') {
      const sp = a.speed, A = P ? mix(0.17, 0.33, sm(1.1, 2.7, sp)) : 0.135, lift = P ? mix(0.045, 0.12, sm(1.1, 2.7, sp)) : 0.055;
      drop = -(P ? 0.045 : 0.018) * (0.55 + 0.75 * sm(1, 2.7, sp)) - Math.cos(ph * 2) * (P ? 0.016 : 0.010); K.bob = drop;
      for (const s of 'LR') { let p = ((ph / 6.28318 + (s === 'L' ? 0 : 0.5)) % 1 + 1) % 1, y, z, pt; const du = 0.54;
        if (p < du) { const u = p / du; z = A * (1 - 2 * u); y = sm(0.70, 1, u) * lift * 0.55; pt = sm(0.62, 1, u) * 0.55 - (1 - sm(0, 0.14, u)) * 0.26; } else { const u = (p - du) / (1 - du), e = u * u * (3 - 2 * u); z = -A + 2 * A * e; y = lift * (0.55 * (1 - sm(0, 0.4, u)) + Math.sin(Math.PI * u) * 0.95); pt = 0.55 * (1 - sm(0, 0.5, u)) - 0.26 * sm(0.55, 1, u); }
        leg(K, s, y + z * (X_.slope || 0), z + (P ? 0.01 : 0), pt - Math.atan(X_.slope || 0) * 0.8, k, drop); }
      const sw = Math.cos(ph); twist = -sw * 0.10; sway = Math.sin(ph) * 0.028; lean = (P ? 0.055 : 0.07) + 0.03 * sm(1.5, 2.8, sp); const am = P ? mix(0.24, 0.50, sm(1.1, 2.7, sp)) : 0.55;
      aL = { sw: sw * am + 0.03, out: P ? 0.15 : 0.13, bend: 0.38 + Math.max(0, -sw) * 0.42 * (am + 0.4), hx: -0.1, curl: 0.55 }; aR = { sw: -sw * am + 0.03, out: P ? 0.15 : 0.13, bend: 0.38 + Math.max(0, sw) * 0.42 * (am + 0.4), hx: -0.1, curl: 0.55 };
    } else if (ps === 'sit') {
      sit = true; const f = P ? 0.05 : 0.0, rw = X_.row ? 1 : 0, sg = rw ? -0.60 - X_.row.lean * 0.10 : 0; legA(K, 'L', -1.46 + f - rw * 0.26, P ? 1.42 + sg : 1.15 + Math.sin(now * 1.3) * (P ? 0 : 0.22), P ? 0.04 + rw * 0.35 : 0.3, k, 0.07); legA(K, 'R', -1.46 + f - rw * 0.24, P ? 1.36 + sg : 1.15 - Math.sin(now * 1.3) * (P ? 0 : 0.22), P ? 0.04 + rw * 0.35 : 0.3, k, 0.07); lean = P ? 0.10 : 0.04;
      aL = P ? { sw: -0.42, out: 0.12, tw: -0.24, bend: 0.66, hx: -0.12, roll: -1.15, curl: 0.42 } : { sw: -0.35, out: 0.10, bend: 0.62, roll: -0.9, curl: 0.4 }; aR = { ...aL }; if (P) aR.sw -= 0.05;
    } else if (ps === 'write') {
      legA(K, 'L', 0, 0.02, 0, k); legA(K, 'R', 0, 0.02, 0, k); const w = Math.sin(now * 1.3) > -0.4 ? 1 : 0; lean = 0.10; aL = { sw: -0.72, out: 0.02, tw: -0.25, bend: 0.78, roll: -1.2, curl: 0.25 }; aR = { sw: -0.78 + Math.sin(now * 9) * 0.02 * w, out: -0.02, tw: -0.22 + Math.sin(now * 2.1) * 0.10, bend: 0.86 + Math.sin(now * 7) * 0.03 * w, roll: -0.6, hx: 0.2, curl: 1.15 };
    } else if (ps === 'climb' || ps === 'climbing') {
      const s1 = Math.sin(ph), rg = P ? 0.30 : 0.14; leg(K, 'L', rg * (0.55 + 0.5 * s1), P ? 0.20 : 0.10, 0.05, k, -0.02 * sz); leg(K, 'R', rg * (0.55 - 0.5 * s1), P ? 0.20 : 0.10, 0.05, k, -0.02 * sz); lean = 0.04;
      const cy = P ? 0.30 : 0.42, ry = P ? 0.17 : 0.10; HOLD.L.set(P ? -0.17 : -0.16, cy - s1 * ry, P ? 0.36 : 0.22); HOLD.R.set(P ? 0.17 : 0.16, cy + s1 * ry, P ? 0.36 : 0.22); aL = { ik: HOLD.L, grip: P ? 0.07 : 0.05, curl: 1.15 }; aR = { ik: HOLD.R, grip: P ? 0.07 : 0.05, curl: 1.15 }; sway = s1 * 0.03;
    } else {
      const wt = idle * 0.012; drop = -(P ? 0.004 : 0.002) + br * 0.0015 * (P ? 1 : 0.6); leg(K, 'L', 0, (P ? 0.015 : 0.004) + (ps === 'lie' ? 0 : 0.02 * sz), 0, k, drop); leg(K, 'R', 0, P ? -0.012 : -0.003, 0, k, drop); sway = wt; twist = idle * 0.02;
      aL = { sw: 0.02 + br * 0.012, out: (P ? 0.15 : 0.11) + br * 0.006, bend: 0.22 + 0.05 * idle, curl: 0.42 }; aR = { sw: -0.02 + br * 0.012, out: (P ? 0.15 : 0.11) + br * 0.006, bend: 0.26 - 0.05 * idle, curl: 0.42 };
      if (ps === 'lie') { aL.sw = aR.sw = 0; aL.bend = aR.bend = 0.12; }
      if (st > 0.08 && P) { aL.sw -= st * 0.5; aR.sw -= st * 0.5; }
    }
    const free = ps === 'stand' || ps === 'sit';
    if (X_.talking && free && !X_.carry) {   // hands say something too; a different thing each time
      const g = (a.gest ?? 0) % 4, t1 = Math.sin(now * 2.7), t2 = Math.sin(now * 1.9 + 1), low = ps === 'sit' ? 0.12 : 0;
      if (g === 0) aR = { sw: -0.42 + t1 * 0.10, out: 0.12, tw: 0.25 + t2 * 0.12, bend: 1.28 + t1 * 0.20 + low, roll: 0.95 + t2 * 0.25, curl: 0.16 + 0.1 * t2, hx: 0.12 * t1 };
      if (g === 1 && P) { HOLD.R.set(0.045, K.sh.R.y - 0.17 + t2 * 0.008, 0.265); aR = { ik: HOLD.R, roll: -0.35, curl: 0.22, hz: -0.35 }; }
      if (g === 1 && !P) aR = { sw: -0.62 + t1 * 0.08, out: 0.02, tw: -0.45, bend: 1.45, roll: 0.4, curl: 0.3 };
      if (g === 2) { aR = { sw: -0.30 + t1 * 0.07, out: 0.17, tw: 0.32, bend: 1.05 + t1 * 0.14 + low, roll: 1.0, curl: 0.18 }; aL = { sw: -0.30 - t2 * 0.07, out: 0.17, tw: 0.32, bend: 1.00 + t2 * 0.14 + low, roll: 1.0, curl: 0.18 }; }
      if (g === 3) aL = { sw: -0.36 + t2 * 0.10, out: 0.14, tw: 0.15, bend: 1.18 + t1 * 0.18 + low, roll: 0.6, curl: 0.24 + 0.1 * t1 };
    }
    if (X_.cane && !sit) { aL = { sw: -0.26 + (ps === 'walk' ? Math.cos(ph) * 0.16 : 0) - st * 0.5, out: 0.17, bend: 0.62 - (ps === 'walk' ? Math.cos(ph) * 0.12 : 0), curl: 1.2 }; }
    if (X_.carry && ps !== 'climb' && ps !== 'climbing') { const w = X_.carry === 'plank' ? 0.21 : 0.185; HOLD.L.set(-w, 0.33, 0.25); HOLD.R.set(w, 0.33, 0.25); aL = { ik: HOLD.L, roll: 0.9, curl: 0.55 }; aR = { ik: HOLD.R, roll: 0.9, curl: 0.55 }; }
    if (X_.hammer > 0) { const h = Math.abs(Math.sin(X_.hammer * 9)); aR = { sw: -0.72 - 0.75 * (1 - h), out: 0.10, bend: 0.55 + 0.95 * (1 - h), hx: -0.35 * h, curl: 1.25 }; lean += 0.10 + 0.05 * h; twist += 0.10 * (1 - h); }
    if (X_.row) { lean = 0.04 + X_.row.lean * 0.34; aL = { ik: X_.row.L, grip: 0.075, curl: 1.2, roll: -1.4 }; aR = { ik: X_.row.R, grip: 0.075, curl: 1.2, roll: -1.4 }; }
    const rk = X_.row ? 1 : X_.hammer > 0 ? 1 - Math.exp(-dt * 22) : k; arm(K, 'L', aL, first ? 1 : X_.row ? rk : k); arm(K, 'R', aR, first ? 1 : rk);
    J.hips.position.copy(J.hips.userData.rest); K.dropV = first ? drop : mix(K.dropV, drop, ps === 'walk' ? 1 : kk); J.hips.position.y += K.dropV + (P ? 0 : 0);
    const e = K.spine || (K.spine = { l: 0, t: 0, s: 0 }); e.l += (lean + st - e.l) * kk; e.t += (twist - e.t) * kk; e.s += (sway - e.s) * kk;
    if (P) {
      J.hips.rotation.set(0, -e.t * 0.8, e.s * 0.5); J.spine.rotation.set(e.l * 0.42 + br * 0.004, e.t, -e.s * 0.9); J.chest.rotation.set(e.l * 0.46 - br * 0.008, e.t * 0.8, -e.s * 0.4);
      for (const s of 'LR') { q2.setFromEuler(J.hips.rotation).invert(); J['leg' + s].quaternion.premultiply(q2); }
      const h = X_.head; J.neck.rotation.set(e.l * 0.10 + h.x * 0.35, h.y * 0.38, h.z * 0.4); J.head.rotation.set(-e.l * 0.72 + h.x * 0.65, h.y * 0.62, h.z * 0.6);
      J.tail.rotation.set(Math.sin(now * 1.7) * 0.02 - e.l * 0.5 - (ps === 'walk' ? 0.05 + Math.sin(ph * 2) * 0.05 : 0), 0, Math.sin(now * 1.3) * 0.02 + (ps === 'walk' ? Math.sin(ph) * 0.05 : 0));
      skirt(K, dt, sit); for (const s of 'LR') { J['eye' + s].rotation.set(clamp(X_.gaze.y, -0.2, 0.2), clamp(X_.gaze.x, -0.32, 0.32), 0); }
    } else { J.chest.rotation.set(e.l, e.t * 1.2, -e.s); }
  }
  return { build, pose, faceShapes, raw, clothMat };
}
