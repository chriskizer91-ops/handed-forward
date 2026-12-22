// ================================================================ WICK — the made one
// Glazed porcelain, mended with gold. A wax crown, a braided wick, a living flame,
// and a little lantern in the chest. Shared by the game and the model viewer.
function createWickKit(THREE) {
  const V3 = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
  const K = { uT: { value: 0 }, uGlow: { value: 0.25 }, uLean: { value: 0 }, uDim: { value: 1 }, uFlick: { value: 1 } };
  const NOISE = `
  vec3 hh33(vec3 p){p=fract(p*vec3(.1031,.1030,.0973));p+=dot(p,p.yxz+33.33);return fract((p.xxy+p.yxx)*p.zyx);}
  float hh13(vec3 p){p=fract(p*.1031);p+=dot(p,p.zyx+31.32);return fract((p.x+p.y)*p.z);}
  float n3(vec3 p){vec3 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
    return mix(mix(mix(hh13(i),hh13(i+vec3(1,0,0)),f.x),mix(hh13(i+vec3(0,1,0)),hh13(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(hh13(i+vec3(0,0,1)),hh13(i+vec3(1,0,1)),f.x),mix(hh13(i+vec3(0,1,1)),hh13(i+vec3(1,1,1)),f.x),f.y),f.z);}
  vec2 vEdge(vec3 x,out vec3 en){vec3 n=floor(x),f=fract(x),mg=vec3(0.),mr=vec3(0.);float md=8.;en=vec3(0.,1.,0.);
    for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec3 g=vec3(float(i),float(j),float(k));vec3 r=g+hh33(n+g)-f;float d=dot(r,r);if(d<md){md=d;mr=r;mg=g;}}
    md=8.;float ph=0.;
    for(int k=-1;k<=1;k++)for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec3 g=mg+vec3(float(i),float(j),float(k));vec3 r=g+hh33(n+g)-f;vec3 dr=r-mr;if(dot(dr,dr)>1e-5){float d=dot(.5*(mr+r),normalize(dr));if(d<md){md=d;ph=hh13(2.*n+mg+g+7.31);en=normalize(dr);}}}
    return vec2(md,ph);}`;

  // soft shadow carried on each point of the sculpted pieces: it dims the paint and also what the glaze reflects
  function shade(m) {
    m.vertexColors = true; const was = m.onBeforeCompile;
    m.onBeforeCompile = (s, r) => { if (was) was(s, r); s.fragmentShader = s.fragmentShader.replace('#include <aomap_fragment>', `#include <aomap_fragment>
      {float so=vColor.r;reflectedLight.indirectSpecular*=so*so;
      #ifdef USE_CLEARCOAT
        clearcoatSpecularIndirect*=so*so;
      #endif
      }`); }; return m;
  }
  // ---- glazed porcelain with kintsugi seams, craquelure, blush and light leaking through the mends
  function porcelain({ seed = 0, scale = 6.2, blush = false, keep = 0.44, color = 0xe8e1d5, ao = false } = {}) {
    const m = new THREE.MeshPhysicalMaterial({ color, roughness: 0.36, clearcoat: 0.9, clearcoatRoughness: 0.08, sheen: 0.15, sheenColor: new THREE.Color(0xffe2c4), sheenRoughness: 0.5, envMapIntensity: 0.4 });
    const f = v => v.toFixed(3);
    m.onBeforeCompile = s => {
      s.uniforms.uGlow = K.uGlow; s.uniforms.uT = K.uT;
      s.vertexShader = 'varying vec3 vOP,vBX,vBY,vBZ;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvOP=position;vBX=normalMatrix*vec3(1.,0.,0.);vBY=normalMatrix*vec3(0.,1.,0.);vBZ=normalMatrix*vec3(0.,0.,1.);');
      s.fragmentShader = 'varying vec3 vOP,vBX,vBY,vBZ;uniform float uGlow,uT;\n' + NOISE + '\n' + s.fragmentShader
        .replace('#include <color_fragment>', `#include <color_fragment>
          vec3 cp=vOP*${f(scale)}+vec3(${f(seed * 1.7)},${f(seed * 3.1)},${f(seed * 0.9)});
          cp+=(vec3(n3(vOP*3.),n3(vOP*3.+4.),n3(vOP*3.+9.))-.5)*.5+(vec3(n3(vOP*11.),n3(vOP*11.+2.),n3(vOP*11.+6.))-.5)*.14;
          vec3 en;vec2 ce=vEdge(cp,en);float fw=fwidth(ce.x)*1.3+.0004;
          float tap=smoothstep(${f(keep - 0.12)},${f(keep + 0.14)},n3(vOP*2.4+vec3(${f(seed * 5.3)}))*.75+ce.y*.25);
          ${blush ? 'tap*=1.-.97*smoothstep(.13,.20,vOP.z)*(1.-smoothstep(.13,.21,abs(vOP.y+.03)));' : ''}
          float wv=min(.016+.016*n3(vOP*18.+3.),.03)*tap;
          float kp=step(.001,tap);
          float seam=(1.-smoothstep(wv-fw,wv+fw,ce.x))*kp;
          float ring=(1.-smoothstep(wv,wv*2.2+fw,ce.x))*kp-seam;
          vec3 en2;vec2 cr=vEdge(vOP*52.+11.,en2);float crk=(1.-smoothstep(0.,.009+fwidth(cr.x),cr.x))*smoothstep(.62,.9,n3(vOP*5.+2.))*.3;
          vec3 pc=diffuseColor.rgb*(1.-.06*n3(vOP*16.))*(1.-crk*.16)*(1.-max(ring,0.)*.22);
          pc=mix(pc,pc*vec3(1.02,.98,.93),smoothstep(.2,-.1,vOP.y)*.5);
          ${blush ? 'float bl=smoothstep(.07,.0,length(vec2(abs(vOP.x)-.14,vOP.y+.05)))*step(.08,vOP.z);pc=mix(pc,vec3(.96,.56,.52),bl*.5);' : ''}
          vec3 gold=vec3(1.,.56,.14)*(.8+.35*n3(vOP*60.));
          diffuseColor.rgb=mix(pc,gold,seam);
          float RR=wv*1.8+fw;float tt=clamp(ce.x/RR,0.,1.);float rid=1.-tt*tt*(3.-2.*tt);float dhd=-2.*rid*6.*tt*(1.-tt)/RR;vec3 sGrad=-en*dhd*kp*${f(scale)}*.0026;float sSeam=seam,sCore=(1.-smoothstep(0.,wv*.5+fw,ce.x))*kp,sCrk=crk;`)
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor=mix(roughnessFactor,.2,sSeam);roughnessFactor=mix(roughnessFactor,.55,sCrk*.5);')
        .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\nmetalnessFactor=mix(metalnessFactor,1.,sSeam);')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          {vec3 gV=sGrad.x*vBX+sGrad.y*vBY+sGrad.z*vBZ;gV-=dot(gV,normal)*normal;normal=normalize(normal-gV*${f(1.0)});}`)
        .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
          {vec3 vd=normalize(vViewPosition);float rim=pow(1.-abs(dot(normal,vd)),3.);
           totalEmissiveRadiance+=vec3(1.,.82,.6)*rim*.07;
           totalEmissiveRadiance+=vec3(1.,.45,.1)*sCore*uGlow*.7*(.75+.25*sin(uT*2.1+vOP.y*14.));}`);
    };
    if (ao) shade(m); m.customProgramCacheKey = () => 'porc' + seed + scale + blush + keep + ao;
    return m;
  }
  const brass = new THREE.MeshPhysicalMaterial({ color: 0xd9a548, metalness: 1, roughness: 0.3, clearcoat: 0.3, envMapIntensity: 1.0 });
  const lacquer = new THREE.MeshPhysicalMaterial({ color: 0x050409, roughness: 0.08, clearcoat: 1, clearcoatRoughness: 0.02, envMapIntensity: 0.12 });
  const wax = new THREE.MeshPhysicalMaterial({ color: 0xfff3dc, roughness: 0.42, clearcoat: 0.45, clearcoatRoughness: 0.25, sheen: 0.6, sheenColor: new THREE.Color(0xfff0d0), emissive: 0xffa860, emissiveIntensity: 0.07, envMapIntensity: 0.6 });
  const cotton = new THREE.MeshStandardMaterial({ color: 0xe4dac4, roughness: 0.95 });
  const char = new THREE.MeshStandardMaterial({ color: 0x1a1410, roughness: 0.9 });
  const glass = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.02, metalness: 0, transparent: true, opacity: 0.22, clearcoat: 1, envMapIntensity: 1.6, depthWrite: false });
  const emberMat = new THREE.MeshStandardMaterial({ color: 0xffd9a0, emissive: 0xff8a20, emissiveIntensity: 4 });
  const coilMat = new THREE.MeshStandardMaterial({ color: 0xfff0c0, emissive: 0xffc060, emissiveIntensity: 6 });
  const cavity = new THREE.MeshStandardMaterial({ color: 0x1a0c06, emissive: 0x401208, emissiveIntensity: 1, roughness: 1 });
  const P = {
    head: porcelain({ seed: 1, scale: 4.9, blush: true, keep: 0.5 }), body: porcelain({ seed: 2, scale: 4.6, keep: 0.48 }),
    limb: porcelain({ seed: 3, scale: 6.0, keep: 0.62 }), joint: porcelain({ seed: 4, scale: 9, keep: 0.9 })
  };
  const ALL = [...Object.values(P), brass, lacquer, wax, glass];
  function setEnv(tex) { ALL.forEach(m => { if (!m.envMap) m.needsUpdate = true; m.envMap = tex; }); }

  const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'); const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,1)'); g.addColorStop(0.22, 'rgba(255,255,255,.5)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
  const sprite = (col, size, op) => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: glowTex, color: col, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: op, fog: false })); s.scale.setScalar(size); return s; };
  const add = (parent, geo, mat, x = 0, y = 0, z = 0, cast = true) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = cast; m.receiveShadow = true; parent.add(m); return m; };

  // ---- the living flame: a camera-facing shader, leaning with motion
  const flameMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    uniforms: { uT: K.uT, uLean: K.uLean, uDim: K.uDim, uFlick: K.uFlick },
    vertexShader: `uniform float uDim;varying vec2 vUv;void main(){vUv=uv;vec4 mv=modelViewMatrix*vec4(0.,0.,0.,1.);
      float s=length(modelMatrix[0].xyz);mv.xy+=(position.xy+vec2(0.,.5))*vec2(.17,.27)*s*(.55+.45*uDim);gl_Position=projectionMatrix*mv;}`,
    fragmentShader: `uniform float uT,uLean,uDim,uFlick;varying vec2 vUv;
      float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
      float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
      void main(){float y=vUv.y;float x=vUv.x-.5;
        x-=uLean*y*y*.35;
        float nn=n(vec2(x*7.,y*5.-uT*7.))*.6+n(vec2(x*15.,y*9.-uT*11.))*.4;
        x+=(nn-.5)*.12*y*uFlick;
        float w=.4*pow(max(1.-y,0.),.9)*pow(max(y,0.),.45)+.001;
        float d=abs(x)/w;
        float body=smoothstep(1.,.45,d)*smoothstep(0.,.06,y)*smoothstep(1.,.62,y+(nn-.5)*.25);
        float core=smoothstep(.55,0.,d)*smoothstep(.62,.12,y)*smoothstep(0.,.1,y);
        vec3 c=mix(vec3(1.,.28,.04),vec3(1.,.72,.25),smoothstep(.0,.8,1.-d));
        c=mix(c,vec3(1.,.96,.84),core);
        float blue=smoothstep(.2,.0,y)*smoothstep(.9,.3,d)*.8;c=mix(c,vec3(.35,.5,1.),blue*(1.-core));
        float a=body*(.75+.25*core);
        gl_FragColor=vec4(c*a*1.7*uDim,1.);}`
  });
  // sparks that rise from the flame now and then
  const sparkMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: { uT: K.uT, uDim: K.uDim, uPR: { value: Math.min(devicePixelRatio || 1, 1.6) } },
    vertexShader: `uniform float uT,uDim,uPR;attribute float ph;varying float vA;void main(){float k=fract(uT*.45+ph);vec3 p=vec3(sin(ph*40.+uT*2.)*.03*k,k*.32,cos(ph*31.+uT*1.7)*.03*k);
      vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;vA=smoothstep(0.,.1,k)*(1.-k)*step(.55,fract(ph*7.3+floor(uT*.45+ph)*.37))*uDim;gl_PointSize=3.*uPR*(4./-mv.z)+1.;}`,
    fragmentShader: `varying float vA;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(1.,.6,.2)*smoothstep(.5,0.,d)*vA*2.,1.);}`
  });

  function surfacePath(R, a, t0, t1, steps) { const pts = []; for (let i = 0; i <= steps; i++) { const t = t0 + (t1 - t0) * i / steps; pts.push(V3(Math.sin(t) * Math.cos(a) * R, Math.cos(t) * R, Math.sin(t) * Math.sin(a) * R)); } return pts; }


  // a turned segment from a [radius, y] profile (any order)
  function turned(pts, segs = 56) { const p = pts.slice().sort((a, b) => a[1] - b[1]); return new THREE.LatheGeometry(p.map(([r, y]) => new THREE.Vector2(Math.max(r, 0.0005), y)), segs); }
  // wax that flows: a flattened ribbon lying on the head, wide at the rim, thin in the middle, a bead at the tip
  const HS = V3(1, 0.94, 0.98);
  function sph(R, th, az) { return V3(Math.sin(th) * Math.cos(az) * R * HS.x, Math.cos(th) * R * HS.y, Math.sin(th) * Math.sin(az) * R * HS.z); }
  function waxRibbon(R, pathFn, widthFn, N = 40, M = 12, closed = false) {
    const pos = [], idx = [], P = [], T = [];
    for (let i = 0; i <= N; i++) P.push(pathFn(i / N));
    for (let i = 0; i <= N; i++) { const a = P[Math.max(0, i - 1)], b = P[Math.min(N, i + 1)]; T.push(b.clone().sub(a).normalize()); }
    if (closed) { T[0] = P[1].clone().sub(P[N - 1]).normalize(); T[N] = T[0].clone(); }
    for (let i = 0; i <= N; i++) {
      const u = i / N, p = P[i], n = V3(p.x / (HS.x * HS.x), p.y / (HS.y * HS.y), p.z / (HS.z * HS.z)).normalize(), sd = V3().crossVectors(T[i], n).normalize();
      const [w, h] = widthFn(u);
      for (let j = 0; j <= M; j++) { const v = j / M * Math.PI; const q = p.clone().addScaledVector(sd, Math.cos(v) * w).addScaledVector(n, Math.sin(v) * h - 0.003); pos.push(q.x, q.y, q.z); }
    }
    for (let i = 0; i < N; i++) for (let j = 0; j < M; j++) { const a = i * (M + 1) + j, b = a + M + 1; idx.push(a, b, a + 1, b, b + 1, a + 1); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals(); return g;
  }
  const lerpN = (a, b, t) => a + (b - a) * t;
  const smoothK = (a, b, x) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

  function makeWick() {
    const root = new THREE.Group(), body = new THREE.Group(); root.add(body);
    const hip = 0.34;
    // legs, built like a ball-jointed doll: hip ball seated in the body, a thigh that cups the knee,
    // a shin with a calf that cups the ankle, and a shaped foot
    const leg = (x) => {
      const piv = new THREE.Group(); piv.position.set(x, hip + 0.005, 0); body.add(piv);
      add(piv, new THREE.SphereGeometry(0.058, 28, 18), P.joint, 0, 0, 0);
      add(piv, turned([[0.03, 0.004], [0.046, -0.022], [0.054, -0.045], [0.056, -0.07], [0.05, -0.105], [0.044, -0.13], [0.046, -0.142], [0.041, -0.149], [0.03, -0.152]]), P.limb);
      add(piv, new THREE.SphereGeometry(0.034, 24, 16), P.joint, 0, -0.163, 0.003);
      add(piv, turned([[0.028, -0.172], [0.04, -0.177], [0.04, -0.188], [0.043, -0.208], [0.039, -0.235], [0.032, -0.258], [0.034, -0.266], [0.029, -0.272], [0.02, -0.274]]), P.limb);
      add(piv, new THREE.SphereGeometry(0.025, 20, 14), P.joint, 0, -0.283, 0);
      const fg = new THREE.SphereGeometry(0.07, 36, 22); { const fp = fg.attributes.position; for (let i = 0; i < fp.count; i++) { let y = fp.getY(i), z = fp.getZ(i); if (y < 0) y *= 0.35; if (z > 0) y += z * z * 1.2 * (y > 0 ? 0.3 : 0.6); fp.setY(i, y); } fg.computeVertexNormals(); }
      const foot = add(piv, fg, P.limb, 0, -0.312, 0.028); foot.scale.set(0.82, 0.62, 1.42);
      return piv;
    };
    const legL = leg(-0.1), legR = leg(0.1);
    const up = new THREE.Group(); up.position.y = hip; body.add(up);
    // torso: a pear of porcelain
    const prof = [[0, -0.03], [0.1, -0.026], [0.16, 0.0], [0.2, 0.05], [0.226, 0.12], [0.242, 0.2], [0.248, 0.28], [0.238, 0.35], [0.208, 0.42], [0.155, 0.48], [0.09, 0.52], [0, 0.535]];
    const torso = add(up, new THREE.LatheGeometry(prof.map(([r, y]) => new THREE.Vector2(r, y)), 72), P.body, 0, 0, 0); torso.scale.z = 0.9;
    // shoulder sockets: rounded rims in the body where the arms seat
    for (const sx of [-1, 1]) { const rim = add(up, new THREE.TorusGeometry(0.058, 0.015, 14, 40), P.body, sx * 0.212, 0.4, 0); rim.rotation.y = Math.PI / 2; rim.scale.set(1, 1, 0.8); }
    // chest lantern: cavity, glowing coil, ember, glass dome, brass bezel with rivets
    const ch = new THREE.Group(); ch.position.set(0, 0.255, 0.238); ch.rotation.x = -0.08; up.add(ch);
    add(ch, new THREE.CircleGeometry(0.066, 32), cavity, 0, 0, 0.004, false);
    const ember = add(ch, new THREE.SphereGeometry(0.03, 20, 14), emberMat, 0, 0, 0.022, false);
    const coil = add(ch, new THREE.TorusKnotGeometry(0.03, 0.0045, 96, 8, 2, 5), coilMat, 0, 0, 0.022, false);
    const dome = add(ch, new THREE.SphereGeometry(0.07, 32, 12, 0, Math.PI * 2, 0, Math.PI / 2), glass, 0, 0, 0.002, false); dome.rotation.x = Math.PI / 2; dome.scale.z = 0.55; dome.renderOrder = 2;
    add(ch, new THREE.TorusGeometry(0.073, 0.012, 12, 48), brass, 0, 0, 0.006);
    for (let i = 0; i < 8; i++) { const a = i / 8 * Math.PI * 2; add(ch, new THREE.SphereGeometry(0.006, 8, 6), brass, Math.cos(a) * 0.073, Math.sin(a) * 0.073, 0.018, false); }
    const eglow = sprite(0xff9440, 0.2, 0.5); eglow.position.set(0, 0, 0.06); ch.add(eglow);
    // maker's mark on the back: Eli's initial
    { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.fillStyle = '#fff'; x.beginPath(); x.arc(64, 64, 56, 0, Math.PI * 2); x.lineWidth = 7; x.strokeStyle = '#fff'; x.stroke(); x.font = 'bold 78px Georgia, serif'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText('E', 64, 70);
      const t = new THREE.CanvasTexture(c); const mk = new THREE.Mesh(new THREE.PlaneGeometry(0.075, 0.075), new THREE.MeshPhysicalMaterial({ color: 0xe0b15c, metalness: 1, roughness: 0.3, alphaMap: t, transparent: true, envMapIntensity: 1.2, depthWrite: false })); ALL.push(mk.material);
      mk.material.envMap = brass.envMap; mk.position.set(0, 0.15, -0.244); mk.rotation.y = Math.PI; mk.rotation.x = 0.1; up.add(mk); }
    // neck & collar
    add(up, new THREE.SphereGeometry(0.075, 24, 16), P.joint, 0, 0.555, 0);
    add(up, new THREE.TorusGeometry(0.078, 0.013, 12, 40), brass, 0, 0.53, 0).rotation.x = Math.PI / 2;
    // head
    const headG = new THREE.Group(); headG.position.y = 0.79; up.add(headG);
    const head = add(headG, new THREE.SphereGeometry(0.26, 96, 64), P.head, 0, 0, 0); head.scale.set(1, 0.94, 0.98);
    // eyes: deep lacquer with a catchlight
    const eyes = [];
    for (const x of [-0.088, 0.088]) {
      const eg = new THREE.Group(); eg.position.set(x, 0.0, 0.226); eg.rotation.y = x * 3.6; headG.add(eg);
      const e = add(eg, new THREE.SphereGeometry(0.037, 32, 24), lacquer, 0, 0, 0, false); e.scale.set(0.88, 1.22, 0.5);
      const hl = add(eg, new THREE.SphereGeometry(0.0085, 10, 8), new THREE.MeshBasicMaterial({ color: 0xffffff }), 0.011, 0.017, 0.016, false);
      const hl2 = add(eg, new THREE.SphereGeometry(0.004, 8, 6), new THREE.MeshBasicMaterial({ color: 0xffffff }), -0.009, -0.014, 0.017, false);
      eyes.push(eg);
    }
    // wax crown: a cap over the top of the head, an uneven rolled lip, drips that run and bead, a glossy melt pool
    const crownR = 0.26, TH = 0.5;
    const cap = add(headG, new THREE.SphereGeometry(crownR + 0.004, 72, 16, 0, Math.PI * 2, 0, TH), wax, 0, 0, 0); cap.scale.copy(HS);
    const lipW = az => 0.011 + 0.006 * Math.sin(az * 3 + 1) + 0.004 * Math.sin(az * 7);
    add(headG, waxRibbon(crownR, u => sph(crownR + 0.002, TH + 0.012 * Math.sin(u * Math.PI * 10), u * Math.PI * 2), u => [lipW(u * Math.PI * 2) * 1.2, lipW(u * Math.PI * 2) * 0.75], 120, 10, true), wax, 0, 0, 0, false);
    const DR = [[0.35, 0.36, 1.0], [1.2, 0.14, 0.8], [1.95, 0.5, 1.15], [2.7, 0.24, 0.9], [3.5, 0.41, 1.05], [4.25, 0.12, 0.7], [4.95, 0.3, 0.95], [5.7, 0.19, 0.85]];
    for (const [az, len, k] of DR) {
      const wb = 0.0125 * k;
      const path = u => sph(crownR + 0.002, TH - 0.02 + len * u, az + Math.sin(u * 2.6 + az) * 0.05 * u);
      const width = u => {
        let w = wb * (u < 0.12 ? lerpN(1.9, 1, smoothK(0, 0.12, u)) : 1 - 0.3 * smoothK(0.12, 0.62, u));
        w *= 1 + 0.75 * Math.exp(-Math.pow((u - 0.86) / 0.075, 2));
        w *= Math.sqrt(Math.max(0, Math.min(1, (1 - u) / 0.09)));
        return [w, w * 0.7];
      };
      add(headG, waxRibbon(crownR, path, width, 44, 12), wax, 0, 0, 0, false);
    }
    // melt pool around the wick
    const pool = add(headG, new THREE.CylinderGeometry(0.05, 0.056, 0.008, 40), new THREE.MeshPhysicalMaterial({ color: 0xffe6b0, roughness: 0.02, clearcoat: 1, clearcoatRoughness: 0.0, emissive: 0xffa050, emissiveIntensity: 0.25, envMapIntensity: 1 }), 0, crownR * HS.y + 0.001, 0, false); ALL.push(pool.material);
    add(headG, new THREE.TorusGeometry(0.056, 0.009, 10, 40), wax, 0, crownR * HS.y + 0.002, 0, false).rotation.x = Math.PI / 2;
    // braided wick, charred tip, ember
    const wickG = new THREE.Group(); wickG.position.y = crownR * HS.y + 0.004; headG.add(wickG);
    for (let k = 0; k < 3; k++) { const pts = []; for (let i = 0; i <= 24; i++) { const t = i / 24; pts.push(V3(Math.cos(t * 13 + k * 2.094) * 0.007, t * 0.085, Math.sin(t * 13 + k * 2.094) * 0.007)); } add(wickG, new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 48, 0.0058, 6), k === 0 ? cotton : cotton, 0, 0, 0, false); }
    add(wickG, new THREE.ConeGeometry(0.013, 0.03, 10), char, 0, 0.098, 0, false);
    const tip = add(wickG, new THREE.SphereGeometry(0.0075, 10, 8), new THREE.MeshStandardMaterial({ color: 0xff7030, emissive: 0xff4a10, emissiveIntensity: 5 }), 0, 0.106, 0, false);
    const flameG = new THREE.Group(); flameG.position.y = 0.1; wickG.add(flameG);
    const flame = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), flameMat); flame.frustumCulled = false; flame.renderOrder = 5; flameG.add(flame);
    const fglow = sprite(0xffa040, 0.55, 0.85); fglow.position.y = 0.09; flameG.add(fglow);
    const sg = new THREE.BufferGeometry(); sg.setAttribute('position', new THREE.Float32BufferAttribute(new Array(36).fill(0), 3)); sg.setAttribute('ph', new THREE.Float32BufferAttribute(Array.from({ length: 12 }, () => Math.random()), 1));
    const sparks = new THREE.Points(sg, sparkMat); sparks.frustumCulled = false; sparks.position.y = 0.12; flameG.add(sparks);
    // arms: shoulder ball seated in its socket, an upper arm that cups the elbow, a forearm that cups the wrist,
    // and a small hand with four fingers and a thumb
    const arm = (x) => {
      const sx = Math.sign(x); const piv = new THREE.Group(); piv.position.set(x, 0.4, 0); up.add(piv);
      add(piv, new THREE.SphereGeometry(0.054, 28, 18), P.joint, 0, 0, 0);
      add(piv, turned([[0.026, 0.004], [0.039, -0.027], [0.045, -0.048], [0.047, -0.07], [0.041, -0.1], [0.036, -0.125], [0.039, -0.136], [0.034, -0.142], [0.024, -0.145]]), P.limb);
      add(piv, new THREE.SphereGeometry(0.029, 24, 16), P.joint, 0, -0.155, 0);
      add(piv, turned([[0.022, -0.163], [0.033, -0.168], [0.034, -0.18], [0.035, -0.2], [0.03, -0.228], [0.026, -0.245], [0.028, -0.252], [0.023, -0.257], [0.015, -0.259]]), P.limb);
      add(piv, new THREE.SphereGeometry(0.02, 18, 12), P.joint, 0, -0.267, 0);
      const hand = new THREE.Group(); hand.position.set(0, -0.29, 0.004); piv.add(hand);
      const palm = add(hand, new THREE.SphereGeometry(0.036, 28, 18), P.limb, 0, 0, 0); palm.scale.set(0.62, 1.0, 0.95);
      for (let f = 0; f < 4; f++) { const z = -0.021 + f * 0.014, L = [0.026, 0.031, 0.03, 0.024][f]; const fg = new THREE.Group(); fg.position.set(0, -0.026, z); fg.rotation.z = -sx * 0.32; fg.rotation.x = (f - 1.5) * 0.06; hand.add(fg);
        add(fg, new THREE.CapsuleGeometry(0.0095, L, 4, 10), P.limb, 0, -L / 2 - 0.004, 0); }
      const th = add(hand, new THREE.CapsuleGeometry(0.0105, 0.024, 4, 10), P.limb, -sx * 0.012, -0.008, 0.034); th.rotation.x = 0.7; th.rotation.z = -sx * 0.35;
      return piv;
    };
    const armL = arm(-0.232), armR = arm(0.232);
    const glow = new THREE.PointLight(0xffa850, 1, 4, 2); glow.position.set(0, 0.36, 0.7); up.add(glow);
    const hold = new THREE.Group(); hold.position.set(0, 0.36, 0.38); up.add(hold);
    root.traverse(o => { if (o.isMesh && o.material === glass) o.castShadow = false; });
    let wi = 0; root.traverse(o => { if (o.isMesh && !o.material.isShaderMaterial) o.name = 'w' + (wi++); });
    return { root, body, up, headG, legL, legR, armL, armR, hip, ember, coil, tip, flame, flameG, fglow, eglow, glow, hold, head, eyes, kind: 'wick', blinkT: 2, leanV: 0 };
  }

  // per-frame life: flame, ember, inner glow, blinking
  const tmp = V3(), tmp2 = V3();
  function updateWick(r, a, dt, now, night, camera) {
    const dim = a.dim ?? 1;
    K.uT.value = now; K.uDim.value = 0.35 + dim * 0.65;
    let lean = 0;
    if (a.moving && camera) { tmp.set(Math.sin(a.yaw), 0, Math.cos(a.yaw)); tmp2.set(1, 0, 0).applyQuaternion(camera.quaternion); lean = -tmp.dot(tmp2) * 1.1; }
    r.leanV += (lean - r.leanV) * Math.min(1, dt * 4); K.uLean.value = r.leanV + Math.sin(now * 1.7) * 0.06;
    const pulse = 0.85 + Math.sin(now * 2.4) * 0.1 + Math.sin(now * 7.1) * 0.05;
    r.ember.material.emissiveIntensity = dim * 4 * pulse; r.coil.material.emissiveIntensity = dim * 6 * pulse;
    r.coil.rotation.z += dt * 0.6;
    r.fglow.material.opacity = 0.45 + dim * 0.45; r.fglow.scale.setScalar(0.4 + pulse * 0.18 + night * 0.35);
    r.eglow.material.opacity = dim * (0.25 + night * 0.4); r.eglow.scale.setScalar(0.16 + night * 0.22);
    r.glow.intensity = dim * (0.5 + night * 2.4) * pulse;
    K.uGlow.value = dim * (0.12 + night * 0.75) * (0.9 + 0.1 * pulse);
    r.blinkT -= dt; const bl = r.blinkT < 0.12 ? 0.12 : 1; if (r.blinkT < 0) r.blinkT = 2 + Math.random() * 3.5;
    r.eyes.forEach(e => e.scale.y = bl);
  }
  // ---- the sculpted body (sculpt/wick.py, 3.7 million triangles before thinning): every joint is a ball in a cup, and every one of them turns
  function dress(r, D) {
    const u8 = b => { const a = atob(b), u = new Uint8Array(a.length); for (let i = 0; i < a.length; i++) u[i] = a.charCodeAt(i); return u; }, geo = {};
    const make = (nm, mir) => {
      const key = nm + (mir ? '-' : ''); if (geo[key]) return geo[key]; const d = D.parts[nm], q = new Uint16Array(u8(d.pos).buffer), nn = new Int8Array(u8(d.nor).buffer), ao = u8(d.ao), ix = new Uint16Array(u8(d.idx).buffer).slice(), n = d.n, p = new Float32Array(n * 3), no = new Float32Array(n * 3), c = new Float32Array(n * 3), f = mir ? -1 : 1;
      for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) { const g = k ? 1 : f; p[i * 3 + k] = (d.lo[k] + q[i * 4 + k] / 65535 * d.size[k]) * g; no[i * 3 + k] = nn[i * 4 + k] / 127 * g; } const a = Math.pow(ao[i] / 255, 1.25); c[i * 3] = a; c[i * 3 + 1] = Math.pow(a, 1.06); c[i * 3 + 2] = Math.pow(a, 1.14); }
      if (mir) for (let i = 0; i < ix.length; i += 3) { const t = ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t; }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(no, 3)); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); g.setIndex(new THREE.BufferAttribute(ix, 1)); return geo[key] = g;
    };
    const HM = porcelain({ seed: 1, scale: 4.9, blush: true, keep: 0.5, ao: true }), BM = porcelain({ seed: 2, scale: 4.6, keep: 0.48, ao: true }), LM = [3, 5, 6, 7].map(sd => porcelain({ seed: sd, scale: 6.0, keep: 0.58, ao: true })), JM = porcelain({ seed: 4, scale: 9, keep: 0.9, color: 0xd8cfc0, ao: true }), WM = shade(wax.clone()), PM = shade(brass.clone());
    for (const m of [HM, BM, ...LM, JM, WM, PM]) { m.envMap = brass.envMap; ALL.push(m); }
    const strip = (g, mats) => { for (const c of [...g.children]) if (c.isMesh && (!mats || mats.includes(c.material))) g.remove(c); };
    strip(r.up, [P.body]); strip(r.headG, [P.head, wax]);
    const add2 = (par, nm, mat, x, y, z, mir) => { const m = new THREE.Mesh(make(nm, mir), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; par.add(m); return m; }, grp = (par, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); par.add(g); return g; };
    add2(r.up, 'torso', BM, 0, 0, 0); add2(r.headG, 'head', HM, 0, 0, 0); add2(r.headG, 'wax', WM, 0, 0, 0);
    const J = { hips: r.body, chest: r.up }; r.body.userData.rest = V3(); const H = 1.24;
    for (const s of 'LR') {
      const mir = s === 'L', f = mir ? -1 : 1, A = r['arm' + s], G = r['leg' + s], a = LM[mir ? 0 : 1], l = LM[mir ? 2 : 3]; for (const c of [...A.children]) if (c !== r.pencil) A.remove(c); for (const c of [...G.children]) G.remove(c);
      add2(A, 'shoulder', JM, 0, 0, 0, mir); add2(A, 'uarm', a, 0, 0, 0, mir);
      const E = grp(A, 0, -0.170, 0); add2(E, 'elbow', JM, 0, 0, 0, mir); add2(E, 'elbowpin', PM, 0, 0, 0, mir); add2(E, 'farm', a, 0, 0, 0, mir);
      const W = grp(E, 0, -0.132, 0); add2(W, 'wrist', JM, 0, 0, 0, mir); add2(W, 'palm', a, 0, 0, 0, mir);
      const FA = grp(W, 0, -0.064 * H, 0); add2(FA, 'fingA', a, 0, 0, 0, mir); const FB = grp(FA, 0, -0.0215 * H, 0); add2(FB, 'fingB', a, 0, 0, 0, mir); const T = grp(W, -0.010 * H * f, -0.022 * H, 0.028 * H); add2(T, 'thumb', a, 0, 0, 0, mir);
      add2(G, 'hipball', JM, 0, 0, 0, mir); add2(G, 'thigh', l, 0, 0, 0, mir); const N = grp(G, 0, -0.166, 0); add2(N, 'knee', JM, 0, 0, 0, mir); add2(N, 'kneepin', PM, 0, 0, 0, mir); add2(N, 'shin', l, 0, 0, 0, mir);
      const K2 = grp(N, 0, -0.126, 0); add2(K2, 'ankle', JM, 0, 0, 0, mir); add2(K2, 'foot', l, 0, -0.013, 0, mir);
      Object.assign(J, { ['arm' + s]: A, ['fore' + s]: E, ['hand' + s]: W, ['fingA' + s]: FA, ['fingB' + s]: FB, ['thumb' + s]: T, ['leg' + s]: G, ['shin' + s]: N, ['foot' + s]: K2 });
    }
    if (r.pencil) { J.handR.add(r.pencil); r.pencil.position.set(-0.026, -0.082, 0.026); r.pencil.rotation.set(1.05, 0, 0.25); }
    r.K = { person: false, J, tiltA: 0, hipJ: r.legR.position.clone(), hipY: 0, L1: 0.166, L2: 0.126, ank: 0.063, A1: 0.170, A2: 0.132, sh: { L: r.armL.position.clone(), R: r.armR.position.clone() } };
    return r.K;
  }
  return { makeWick, updateWick, setEnv, dress, K, materials: P };
}
