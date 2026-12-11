# Export Wick's parts from the viewer page as a GLB, in rest pose, one node per mesh
import time, subprocess, base64, re, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)  # repo root; needs node_modules/three there
os.makedirs(os.path.join(HERE, 'out'), exist_ok=True)
from playwright.sync_api import sync_playwright
srv = subprocess.Popen(['python3', '-m', 'http.server', '8768'], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
THREE = open(ROOT + '/node_modules/three/build/three.module.min.js').read()
def cdn(route):
    u = route.request.url
    if u.endswith('build/three.module.min.js'): return route.fulfill(body=THREE, content_type='application/javascript')
    m = re.search(r'examples/jsm/(.*)$', u)
    if m: return route.fulfill(body=open(ROOT + '/node_modules/three/examples/jsm/' + m.group(1)).read(), content_type='application/javascript')
    route.abort()
try:
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]); pg = b.new_page()
        pg.route("https://cdn.jsdelivr.net/**", cdn); pg.route('https://fonts.**', lambda r: r.abort())
        pg.goto('http://localhost:8768/wick.html'); pg.wait_for_function('window.__V', timeout=60000); time.sleep(1)
        b64 = pg.evaluate("""async () => {
          const THREE = await import('three'); const { GLTFExporter } = await import('three/addons/exporters/GLTFExporter.js');
          const w = __V.kit.makeWick(); w.armL.rotation.z = -0.15; w.armR.rotation.z = 0.15; w.root.updateMatrixWorld(true);
          const out = new THREE.Scene(); let n = 0;
          w.root.traverse(o => { if (o.isMesh && /^w\\d+$/.test(o.name)) { const m = new THREE.Mesh(o.geometry, new THREE.MeshBasicMaterial()); m.name = o.name; o.matrixWorld.decompose(m.position, m.quaternion, m.scale); out.add(m); n++; } });
          const buf = await new GLTFExporter().parseAsync(out, { binary: true });
          let s = ''; const u8 = new Uint8Array(buf); for (let i = 0; i < u8.length; i += 32768) s += String.fromCharCode.apply(null, u8.subarray(i, i + 32768));
          return [n, btoa(s)]; }""")
        open(os.path.join(HERE, 'out', 'wick_parts.glb'), 'wb').write(base64.b64decode(b64[1])); print('exported meshes', b64[0])
        b.close()
finally: srv.kill()
