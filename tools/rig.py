# A test rig with a virtual clock. The page's timers, animation frames and clock only move when we step them,
# and nothing is drawn unless we ask, so the whole story plays in a couple of minutes on a machine with no graphics chip.
#
#   from rig import Rig
#   with Rig() as r:
#       r.begin(); r.play(until='some text'); r.shot('name')
import os, re, subprocess, sys, time, atexit
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = os.environ.get('HF_MODULES', '/home/claude/hf/node_modules')
CLOCK = r"""
(() => {
  let now = 1000, id = 1; const T = new Map(); let R = [];
  const rst = window.setTimeout.bind(window), ch = new MessageChannel(); let q = []; ch.port1.onmessage = () => { const a = q; q = []; a.forEach(f => f()); };
  const yieldReal = () => new Promise(r => { q.push(r); ch.port2.postMessage(0); });
  window.__rst = rst;
  performance.now = () => now;
  window.setTimeout = (f, ms = 0, ...a) => { const i = id++; T.set(i, { at: now + (+ms || 0), f: () => f(...a) }); return i; };
  window.setInterval = (f, ms = 0, ...a) => { const i = id++; const e = { at: now + ms, every: Math.max(1, ms), f: () => f(...a) }; T.set(i, e); return i; };
  window.clearTimeout = window.clearInterval = i => { T.delete(i); };
  window.requestAnimationFrame = f => { const i = id++; R.push([i, f]); return i; };
  window.cancelAnimationFrame = i => { R = R.filter(x => x[0] !== i); };
  window.__step = async (ms, dt = 33) => {
    for (let t = 0; t < ms; t += dt) {
      now += dt;
      for (const [i, e] of [...T]) { let guard = 0; while (T.has(i) && e.at <= now && guard++ < 50) { if (e.every) e.at += e.every; else T.delete(i); e.f(); if (!e.every) break; } }
      const a = R; R = []; for (const [, f] of a) f(now);
      await yieldReal();
    }
    return now;
  };
})();
"""
HARN = r"""
(pick) => {
 const H = window.__HF, $ = id => document.getElementById(id);
 const vis = el => el && getComputedStyle(el).display !== 'none';
 const book = $('book');
 if (vis(book)) {
   const opt = [...book.querySelectorAll('.opt')]; if (opt.length) { const o = opt[Math.min(pick, opt.length - 1)]; o.click(); return 'write: ' + o.textContent; }
   if (vis($('bookBtn')) && !book.querySelector('.writing')) { const t = $('page').textContent; $('bookBtn').click(); return 'book: ' + t; }
   return 'wait';
 }
 const ch = [...$('choices').querySelectorAll('button')]; if (ch.length) { const o = ch[Math.min(pick, ch.length - 1)]; o.click(); return 'choice: ' + o.textContent; }
 const mb = $('morn'); if (mb && vis(mb)) { const t = mb.textContent; mb.click(); return 'morning: ' + t; }
 if (H.D.open) { const w = $('who').textContent, t = H.D.full; H.advance(); if (H.D.open) H.advance(); return 'say: ' + w + ': ' + t; }
 if (H.G.mode === 'free' && !H.G.lock) {
   if (vis($('act'))) { const t = $('act').textContent; $('act').click(); return 'act: ' + t; }
   const w = H.wick, ins = H.inter.filter(o => (!o.cond || o.cond()) && (window.__looks || !o.look)), obj = $('obj').textContent;
   let t; if (ins.length) t = ins[0].s; else if (/dock/i.test(obj)) t = 0.3; else t = Math.min(H.PATH.total, w.s + 3);
   w.targetS = null; w.s += Math.sign(t - w.s) * Math.min(Math.abs(t - w.s), 1.2); return 'walk';
 }
 return 'wait';
}
"""
class Rig:
    def __init__(self, page='index.html', w=412, h=860, scale=1, port=8791, storage=None, quiet=False):
        self.a = dict(page=page, w=w, h=h, scale=scale, port=port, storage=storage or {}); self.quiet = quiet; self.log = []; self.errs = []
    def __enter__(self):
        a = self.a
        self.srv = subprocess.Popen([sys.executable, '-m', 'http.server', str(a['port'])], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); atexit.register(self.srv.kill); time.sleep(0.7)
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(args=['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'])
        self.pg = pg = self.b.new_page(viewport={'width': a['w'], 'height': a['h']}, device_scale_factor=a['scale'], has_touch=True)
        pg.on('pageerror', lambda e: self.errs.append('PAGE ' + str(e)[:300])); pg.on('console', lambda m: self.errs.append('CONSOLE ' + m.text[:300]) if m.type == 'error' and 'ERR_FAILED' not in m.text else None)
        pg.route('https://cdn.jsdelivr.net/**', self._cdn); pg.route(re.compile(r'^https://fonts\.'), self._font)
        pg.add_init_script(CLOCK)
        for k, v in a['storage'].items(): pg.add_init_script('try{localStorage.setItem(%r,%r)}catch(e){}' % (k, v))
        pg.goto(f"http://localhost:{a['port']}/{a['page']}")
        pg.wait_for_function('window.__HF')
        pg.evaluate("__HF.composer.__r = __HF.composer.render.bind(__HF.composer); __HF.composer.render = () => {}")
        pg.evaluate("Promise.all(['700 50px Caveat','500 25px Caveat','400 29px \"Nanum Pen Script\"','700 16px Nunito','800 16px Nunito'].map(f=>document.fonts.load(f))).then(()=>1)")
        t = time.time()
        while time.time() - t < 90 and pg.evaluate("document.getElementById('bBegin').disabled"): self.step(100); time.sleep(0.1)
        return self
    def __exit__(self, *e):
        self.b.close(); self.pw.stop(); self.srv.kill()
    def _cdn(self, route):
        u = route.request.url; m = re.search(r'three@[\d.]+/(.*)$', u)
        p = os.path.join(MODS, 'three', m.group(1)) if m else ''
        route.fulfill(body=open(p).read(), content_type='application/javascript') if m and os.path.exists(p) else route.abort()
    def _font(self, route):
        d = os.path.join(MODS, 'hf-fonts.css'); u = route.request.url
        if 'googleapis' in u and os.path.exists(d): return route.fulfill(body=open(d).read(), content_type='text/css')
        route.abort()
    def step(self, ms, dt=33): self.pg.evaluate(f'__step({ms},{dt})')
    def js(self, s): return self.pg.evaluate(s)
    def shot(self, name, out='/tmp/shots', settle=0):
        os.makedirs(out, exist_ok=True)
        if settle: self.step(settle)
        self.js("(() => { const H = __HF; H.composer.__r(); })()")
        # hold the drawn frame while the screenshot is taken
        p = f'{out}/{name}.jpg'; self.pg.screenshot(path=p, quality=82); return p
    def begin(self): self.js("document.getElementById('bBegin').click()"); self.step(900)
    def cont(self): self.js("document.getElementById('bCont').click()"); self.step(900)
    def play(self, until=None, shots=None, pick=0, limit=6000, looks=False, waits=120):
        """Advance the story. shots: {text: name} takes a picture when a line containing text shows. Returns True if `until` was reached."""
        self.js('window.__looks=%s' % ('true' if looks else 'false')); shots = dict(shots or {}); idle = 0
        for _ in range(limit):
            txt = self.js("""(() => { const v = e => e && getComputedStyle(e).display !== 'none', $ = i => document.getElementById(i);
              return [__HF.D.open ? $('who').textContent + ': ' + __HF.D.full : '', v($('book')) ? $('page').textContent : '', v($('card')) ? $('cardT').textContent + ' / ' + $('cardS').textContent : '', v($('obj')) ? $('obj').textContent : '', v($('choices').firstChild ? $('box') : null) ? $('choices').textContent : '', v($('morn')) ? $('morn').textContent + ' ' + ($('mline') || {}).textContent : ''].join(' | '); })()""")
            for k in list(shots):
                if k in txt: self.step(1500); self.shot(shots.pop(k))
            if until and until in txt: return True
            r = self.js(f'({HARN})({pick})')
            if r not in ('walk', 'wait'):
                idle = 0; self.log.append(r)
                if not self.quiet: print('  ', r[:400], flush=True)
            else: idle += 1
            if idle > 900: print('STUCK at', txt, self.js('[__HF.G.mode,__HF.G.lock,__HF.wick.s,__HF.G.dayIdx]')); return False
            self.step(waits)
            if self.js("!!__HF.G.ending") : return until is None
        return False
