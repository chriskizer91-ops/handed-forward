import sys, time, json
from playwright.sync_api import sync_playwright
import subprocess, atexit
_srv = subprocess.Popen(['python3', '-m', 'http.server', '8766'], cwd='.', stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); atexit.register(_srv.kill); time.sleep(1)
THREE=open('node_modules/three/build/three.module.min.js').read()
HARN = r"""
(() => {
 const H = window.__HF; const $ = id => document.getElementById(id);
 const vis = el => el && getComputedStyle(el).display !== 'none';
 if ($('title') && vis($('title'))) return 'title';
 const book = $('book');
 if (vis(book)) {
   const opt = book.querySelector('.opt'); if (opt) { opt.click(); return 'write'; }
   if (vis($('bookBtn')) && !book.querySelector('.writing')) { $('bookBtn').click(); return 'closebook'; }
   return 'bookwait';
 }
 const ch = $('choices').querySelector('button'); if (ch) { ch.click(); return 'choice'; }
 if (H.D.open) { H.advance(); return 'adv:' + $('txt').textContent.slice(0,40); }
 if (vis($('act'))) { $('act').click(); return 'act:' + $('act').textContent; }
 if (H.G.mode === 'free' && !H.G.lock) {
   const w = H.wick; const ins = H.inter.filter(o => !o.cond || o.cond());
   const obj = $('obj').textContent;
   let t = null;
   if (ins.length) t = ins[0].s; else if (/dock/i.test(obj)) t = 0.3; else t = Math.min(H.PATH.total, w.s + 3);
   const st = Math.sign(t - w.s) * Math.min(Math.abs(t - w.s), 2.5); w.s += st; return 'walk ' + w.s.toFixed(1) + ' ' + obj;
 }
 return 'idle';
})()
"""
shots = sys.argv[1:]
import re as _re
def serve_cdn(route):
    u=route.request.url
    if u.endswith('build/three.module.min.js'): return route.fulfill(body=THREE, content_type='application/javascript')
    m=_re.search(r'examples/jsm/(.*)$', u)
    if m:
        return route.fulfill(body=open('node_modules/three/examples/jsm/'+m.group(1)).read(), content_type='application/javascript')
    route.abort()
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--ignore-gpu-blocklist"])
    pg = b.new_page(viewport={'width':412,'height':860}, device_scale_factor=1)
    errs=[]
    pg.on('console', lambda m: errs.append(m.type+': '+m.text) if m.type in ('error','warning') else None)
    pg.on('pageerror', lambda e: errs.append('PAGEERR '+str(e)))
    pg.route("https://cdn.jsdelivr.net/**", serve_cdn)
    pg.route('https://fonts.googleapis.com/**', lambda r: r.fulfill(body='', content_type='text/css'))
    pg.route('https://fonts.gstatic.com/**', lambda r: r.abort())
    pg.goto('http://localhost:8766/index.html')
    time.sleep(8); pg.screenshot(path='shots/00_title.jpg', quality=70)
    import os
    if os.environ.get('CONT'):
        pg.evaluate("localStorage.setItem('handed-forward-v1', JSON.stringify({day:%s, notes:[{label:'Day 1',text:'Mind the third plank. It sticks.'}], ch:{n1i:1}}))" % os.environ['CONT'])
        pg.reload(); time.sleep(3); pg.click('#bCont')
    else:
        pg.click('#bBegin')
    t0=time.time(); last=''; n=0; day=-1; shotkeys=set()
    while time.time()-t0 < 2400:
        if 'sketch' not in shotkeys and pg.evaluate("(()=>{const i=document.querySelector('#book .sketch img');if(!i||getComputedStyle(document.getElementById('book')).display==='none')return false;i.scrollIntoView({block:'center'});return i.complete&&i.naturalWidth>0})()"):
            shotkeys.add('sketch'); time.sleep(1.0); pg.screenshot(path='shots/sketch.jpg', quality=75); print('SHOT sketch', flush=True)
        r = pg.evaluate(HARN)
        g = pg.evaluate("({d:__HF.G.dayIdx, t:__HF.G.time.toFixed(2), m:__HF.G.mode, obj:document.getElementById('obj').textContent, txt:document.getElementById('txt').textContent})")
        if g['d']!=day: day=g['d']; print('=== DAY', day, flush=True)
        if r!=last and not r.startswith('walk'): print(r, flush=True)
        last=r
        key=None
        txt=g['txt']
        for k,pat in [('carry','(1 of'),('sunset','Look at the water'),('bench','June asked me'),('tower','whole island'),('light','Look at that!'),('dock','very big'),('ghost','Walk the island'),('lit','Somebody has to'),('june','You must be Wick'),('notebook','writing on it'),('arrive',"Oh. You're up"),('wake','You wake on a workbench'),('whatami','What am I?'),('callwick','call you Wick'),('choice1','Do I get a say'),('firstbridge','First bridge I ever'),('morning2','You know my name'),('old','Thirty years, Wick'),('c_light','little light in you'),('c_two','enough for two'),('c_new','like I was new. Do you'),('c_dad','Eli was my dad'),('c_jnew','look at me like I was new')]:
            if (pat in txt or pat in g['obj']) and (k,day) not in shotkeys:
                shotkeys.add((k,day)); time.sleep(1.2); pg.screenshot(path=f'shots/d{day}_{k}.jpg', quality=70); print('SHOT',k,day)
        if 'over. The island stays' in txt or (os.environ.get('STOP') and os.environ['STOP'] in txt): pg.screenshot(path='shots/end.jpg'); break
        time.sleep(0.25 if r.startswith('walk') else 0.12)
    print('ERRORS', errs[:30])
    b.close()
