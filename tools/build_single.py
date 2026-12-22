# Packs the game and everything it needs into one HTML file that opens on its own: no folder, no web server, no internet.
# Usage: python3 tools/build_single.py ["Handed Forward.html"] [people.html]
# Needs node with esbuild and three@0.170.0 (npm i esbuild three@0.170.0). HF_MODULES points at the node_modules folder to use.
# The packed files go in one script at the very end, so the game itself stays near the top. Read index.html, not this output.
import base64, json, os, re, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODS = os.environ.get('HF_MODULES') or next((p for p in (os.path.join(ROOT, 'node_modules'), '/home/claude/hf/node_modules') if os.path.isdir(p)), None)
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'Handed Forward.html')
page = sys.argv[2] if len(sys.argv) > 2 else 'index.html'
html = open(os.path.join(ROOT, page), encoding='utf-8').read()
mime = {'.jpg': 'image/jpeg', '.json': 'application/json', '.png': 'image/png', '.woff2': 'font/woff2'}
def data(n): return 'data:%s;base64,%s' % (mime[os.path.splitext(n)[1]], base64.b64encode(open(os.path.join(ROOT, n), 'rb').read()).decode())
html = re.sub(r'url\((fonts/[\w-]+\.woff2)\)', lambda m: 'url(%s)' % data(m.group(1)), html)
names = ['models/' + f for f in sorted(os.listdir(os.path.join(ROOT, 'models')))] + (['art/notebook_day1.jpg'] if page == 'index.html' else [])
pack = '<script>/* packed files: %s */\nwindow.__HF_ASSETS = %s;</script>\n' % (', '.join(names), json.dumps({n: data(n) for n in names}, separators=(',', ':')))
a = html.index('<script type="importmap">'); b = html.index('</script>', a) + 9; c = html.index('<script type="module">', b); d = html.index('</script>', c)
game = html[c + len('<script type="module">'):d]
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, 'game.mjs'); open(p, 'w', encoding='utf-8').write(game)
    r = subprocess.run([os.path.join(MODS, '.bin', 'esbuild'), p, '--bundle', '--format=iife', '--minify', '--charset=utf8', '--legal-comments=eof', '--alias:three/addons=' + os.path.join(MODS, 'three/examples/jsm'), '--alias:three=' + os.path.join(MODS, 'three/build/three.module.js')], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr)
    js = r.stdout.replace('</script', '<\\/script')
html = html[:a] + pack + '<script>\n' + js + '\n' + html[d:]
html = html.replace('<head>', '<head>\n<!-- One-file build. The readable source is in the project folder. -->', 1)
open(out, 'w', encoding='utf-8').write(html)
print('wrote', out, round(os.path.getsize(out) / 1e6, 1), 'MB,', len(names), 'files packed')
