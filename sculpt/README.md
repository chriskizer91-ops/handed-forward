# Sculpting the three of them

Everything here is digital clay: a grid of numbers that says how far each point is from the surface. Shapes are pressed into it, smoothed together, or carved out, then turned into a mesh. No modelling program is needed.

Run `sh build.sh` (about 6 minutes on two cores). It sculpts all three and writes the game files into `../models`.

| File | What it does |
|---|---|
| `clay.c`, `clay.py` | The clay: cones, balls, ribbons, turned shapes, creases, soft joins, meshing, noise |
| `head.py` | Faces: skull, brow, nose, lips, ears, eyelids that wrap the eyeball, wrinkles that deepen with age |
| `hair.py` | Hair and beards laid on in hundreds of locks, June's bob, the hat |
| `body.py` | Coats, collar, scarf, hands, trousers, boots and laces; `ELI` holds his measurements |
| `june.py` | June's measurements |
| `paint.py` | Lays the drawn faces from `../art` onto the sculpted ones, front and side, skin only |
| `bake.py` | Thins the sculpture to a game mesh, flattens it, copies over colour, bumps and soft shadow, and gives every point its bones |
| `wick.py` | Wick: each joint is a real ball in a real cup |
| `look.py`, `ras.c`, `face.py` | Fast previews beside the drawings (`python3 body.py`, `python3 face.py old`, `python3 june.py`) |

The measurements were read off the drawings: Eli is 462 pixels to the metre, June 487. The arms are held out while sculpting so sleeves and coat don't melt together; the skeleton brings them down.
