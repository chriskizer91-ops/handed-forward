from body import *
from look import look, sheet; from PIL import Image
# close look at head and shoulders beside the drawing
def go(p, old, drawing, box, f='f.jpg', fine=1.25, cy=1.62, sc=900):
    global last; o = last = build(p, old, fine, lambda *a: None); ms = list(o.values()); z = np.array(Image.open(drawing).convert('RGB')); x0, y0, x1, y1 = box
    ims = [np.array(Image.fromarray(z[y0:y1, x0:x1]).resize((560, 700), Image.LANCZOS))] + [look(ms, a, 0, (0, cy, 0.0), sc, (560, 700)) for a in (0, -38, -90)]; sheet(f, ims)
if __name__ == '__main__':
    for old in ((True,) if 'old' in sys.argv else (False,)): go(ELI, old, '../art/eli_%s_sheet.png' % ('old' if old else 'young'), (156, 72, 444, 432))
