# Packs the game and every file it loads into one HTML file that opens on its own (no web server, no folder).
# Usage: python3 tools/build_single.py ["Handed Forward.html"]
# The packed files go in one script at the very end, so the game code at the top stays readable.
import base64, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'Handed Forward.html')
html = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
names = ['models/' + f for f in sorted(os.listdir(os.path.join(ROOT, 'models')))] + ['art/notebook_day1.jpg']
mime = {'.jpg': 'image/jpeg', '.json': 'application/json', '.png': 'image/png'}
A = {}
for n in names:
    b = open(os.path.join(ROOT, n), 'rb').read()
    A[n] = 'data:%s;base64,%s' % (mime[os.path.splitext(n)[1]], base64.b64encode(b).decode())
pack = '<script>/* packed files: %s */\nwindow.__HF_ASSETS = %s;</script>\n' % (', '.join(names), json.dumps(A, separators=(',', ':')))
html = html.replace('</body>', pack + '</body>') if '</body>' in html else html + pack
open(out, 'w', encoding='utf-8').write(html)
print('wrote', out, round(os.path.getsize(out) / 1e6, 1), 'MB,', len(names), 'files packed')
