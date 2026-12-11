import os
import sys, time, re
from playwright.sync_api import sync_playwright
import subprocess, atexit
_srv = subprocess.Popen(['python3', '-m', 'http.server', '8766'], cwd=os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); atexit.register(_srv.kill); time.sleep(1)
THREE = open('node_modules/three/build/three.module.min.js').read()
OUT = 'shots2'
def serve_cdn(route):
    u = route.request.url
    if u.endswith('build/three.module.min.js'): return route.fulfill(body=THREE, content_type='application/javascript')
    m = re.search(r'examples/jsm/(.*)$', u)
    if m: return route.fulfill(body=open('node_modules/three/examples/jsm/' + m.group(1)).read(), content_type='application/javascript')
    route.abort()
V = "new __HF.wick.rig.root.position.constructor"
VIEWS = {
 'title': None,
 'hut_morning': ("__HF.applyTime(0.27); __HF.setWorld(2); __HF.G.mode='cut'; __HF.wick.s=__HF.CS[2]+0.5; __HF.wick.fixed=null; __HF.camFree();", 3),
 'bridge_noon': ("__HF.applyTime(0.45); __HF.setWorld(3); __HF.G.mode='cut'; __HF.wick.s=__HF.CS[5]-1; __HF.camFree();", 3),
 'overlook_sunset': ("__HF.applyTime(0.8); __HF.setWorld(4); __HF.G.mode='cut'; __HF.wick.s=__HF.CS[12]; __HF.camFree();", 3),
 'wide_dusk': (f"__HF.applyTime(0.88); __HF.setWorld(5); __HF.lamp.set(true,true); __HF.G.mode='cut'; __HF.camTo({V}(-34,16,26), {V}(0,3,-6));", 4),
 'night_close': ("__HF.applyTime(0.97); __HF.setWorld(5); __HF.lamp.set(true,true); __HF.G.mode='cut'; __HF.camFree(); __HF.wick.s=__HF.CS[3];", 3),
 'rain_4018': ("__HF.setWorld(3); __HF.setWeather(3); __HF.applyTime(0.4); __HF.G.mode='cut'; __HF.camFree(); __HF.wick.s=__HF.CS[12]+2;", 4),
 'mist_361': ("__HF.setWorld(2); __HF.setWeather(2); __HF.applyTime(0.25); __HF.G.mode='cut'; __HF.camFree(); __HF.wick.s=__HF.CS[3];", 3),
 'late_10957': ("__HF.setWorld(4); __HF.setWeather(4); __HF.applyTime(0.7); __HF.G.mode='cut'; __HF.camFree(); __HF.wick.s=__HF.CS[8];", 3),
 'snow_final': ("__HF.setWorld(5); __HF.setWeather(5); __HF.applyTime(0.5); __HF.G.mode='cut'; __HF.camFree(); __HF.wick.s=__HF.CS[3];", 4),
 'snow_dusk': (f"__HF.setWorld(5); __HF.setWeather(5); __HF.applyTime(0.89); __HF.lamp.set(true,true); __HF.G.mode='cut'; __HF.camTo({V}(16,20,-28), {V}(1.8,13,-15.8));", 4),
 'wick_close': (f"__HF.applyTime(0.3); __HF.G.mode='cut'; __HF.wick.s=__HF.CS[3]; __HF.wick.fixed=null; const p=__HF.wick.rig.root.position; __HF.camTo({V}(p.x+1.6,p.y+1.1,p.z+1.6), {V}(p.x,p.y+0.65,p.z)); __HF.cam.snap=true;", 3),
}
which = sys.argv[1:] or list(VIEWS)
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={'width': 412, 'height': 860}, device_scale_factor=1)
    errs = []
    pg.on('console', lambda m: errs.append(m.type + ': ' + m.text) if m.type in ('error',) else None)
    pg.on('pageerror', lambda e: errs.append('PAGEERR ' + str(e)))
    pg.route("https://cdn.jsdelivr.net/**", serve_cdn)
    pg.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg.route('https://fonts.gstatic.com/**', lambda r: r.abort())
    t0 = time.time(); pg.goto('http://localhost:8766/index.html')
    try:
        pg.wait_for_function("window.__HF", timeout=120000); print('load', round(time.time() - t0, 1))
    except Exception as e:
        print('NOLOAD', errs[:10]); sys.exit(1)
    time.sleep(5)
    for k in which:
        if VIEWS[k] is None: pg.screenshot(path=f'{OUT}/v_{k}.jpg', quality=80); continue
        js, w = VIEWS[k]
        pg.evaluate("document.getElementById('title').style.display='none'")
        pg.evaluate(js); time.sleep(w); pg.screenshot(path=f'{OUT}/v_{k}.jpg', quality=80); print('shot', k)
    print('ERR', errs[:10])
    b.close()
