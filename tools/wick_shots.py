import sys, time, re, os, subprocess
srv = subprocess.Popen(['python3','-m','http.server','8767'], cwd='.', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(1)
AO = os.environ.get('AO','1'); SUF = os.environ.get('SUF','')
from playwright.sync_api import sync_playwright
THREE = open('node_modules/three/build/three.module.min.js').read()
def serve_cdn(route):
    u = route.request.url
    if u.endswith('build/three.module.min.js'): return route.fulfill(body=THREE, content_type='application/javascript')
    m = re.search(r'examples/jsm/(.*)$', u)
    if m: return route.fulfill(body=open('node_modules/three/examples/jsm/' + m.group(1)).read(), content_type='application/javascript')
    route.abort()
# name: (light, yaw, pitch, dist, walk)
SHOTS = {
 'full_morning': ('morning', 0.5, 0.12, 3.1, False),
 'face_morning': ('morning', 0.25, 0.08, 1.15, False),
 'back_morning': ('morning', 3.3, 0.2, 1.6, False),
 'crown': ('morning', 0.9, 0.75, 1.15, False, 0.95),
 'crown2': ('dusk', 0.6, 0.95, 1.0, False, 1.08),
 'arm_side': ('morning', 1.25, 0.05, 1.15, False, 0.55),
 'legs': ('morning', 0.6, 0.0, 1.05, False, 0.2),
 'hand': ('morning', 1.0, 0.1, 0.7, False, 0.42),
 'full_dusk': ('dusk', -0.6, 0.1, 3.0, False),
 'face_night': ('night', 0.35, 0.05, 1.25, False),
 'full_night': ('night', 0.9, 0.15, 3.0, True),
}
which = sys.argv[1:] or list(SHOTS)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={'width': 412, 'height': 860}, device_scale_factor=1.5)
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text[:600]) if m.type in ('error',) else None)
    pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
    pg.route("https://cdn.jsdelivr.net/**", serve_cdn); pg.route('https://fonts.**', lambda r: r.abort())
    pg.goto('http://localhost:8767/wick.html' + ('?ao=0' if AO=='0' else ''))
    try: pg.wait_for_function("window.__V && window.__aoReady", timeout=90000)
    except Exception: print('NOLOAD', errs[:5]); sys.exit(1)
    time.sleep(3)
    for k in which:
        l, yaw, pit, d, walk, *ly = SHOTS[k]; lyv = ly[0] if ly else 'undefined'
        pg.evaluate(f"__V.setLight('{l}'); __V.orb.auto=false; __V.orb.yaw={yaw}; __V.orb.pitch={pit}; __V.orb.dist={d}; __V.orb.ly={lyv}; if(document.getElementById('walk').getAttribute('aria-pressed')!=='{str(walk).lower()}') document.getElementById('walk').click(); document.getElementById('hint').style.opacity=0;")
        time.sleep(2.5); pg.screenshot(path=f'wshots/{k}{SUF}.jpg', quality=85); print('shot', k)
    print('ERR', errs[:4], 'aoParts', pg.evaluate('window.__aoParts'))
    b.close()
srv.kill()
