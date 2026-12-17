# Changelog

## Version 5.4 (Dec 17 2026)

- `tools/build_single.py` packs the game and every file it loads into one `Handed Forward.html` that opens straight from a phone's downloads, with no web server. All file loads now go through one `ASSET()` lookup, so the same `index.html` works both ways.
- `HANDOFF.md`: notes for another model doing a visual pass, saying what must stay (the story, the characters' designs, the quiet screen, phones first, one file) and what's open.
## Version 5.3 (Dec 11 2026)

- Close-ups for the lines that matter: the camera cuts to the speaker's face for nine lines (Eli's first "Oh. You're up.", Wick's "What am I?", the naming, "You know my name.", "That's enough for two.", Eli on the bench at thirty years, and June's arrival). Mark any line with `say(who, text, true)`.
- When the listener stands closer than the camera would, it swings round to the side the speaker faces, so it never looks through the back of someone's head.
- A soft warm light comes up on the face during a close-up, so faces aren't lost against a bright sky.
## Version 5.2 (Dec 11 2026)

- Eli and June are now painted from the reference drawings. `sculpt/paint/painter.py` projects the front, side and back views onto the high-poly sculpts: each point takes colour from the views that face it, a depth test stops hidden surfaces from taking paint, the body is stretched row by row so its outline lands on the drawing's outline, and the head is lined up on the eyes. Unseen spots take the part's own painted colour.
- Hair, beards and brows now grow where the drawings have hair: the hair shell is thick where the drawing shows hair and tucked just under the skin elsewhere, so hairlines are smooth curves.
- Real eyes: eyeballs set in the sockets, painted from the drawings (whites, irises, highlight), glossier than the skin. The old black dots are used only for models without eyes.
- Eli has two paint jobs, young and old; from the tower day on the game switches to the old one (white beard, deeper lines) along with the old face's normal map.
- Shapes matched to the drawings: Eli's arms hang a little out, his coat narrows at the hem, bigger boots. June is redrawn as Eli's grown daughter (about 45): sloped shoulders, an A-line coat, a chin-length bob with a fringe and a grey streak, a snug scarf.
## Version 5.1 (Dec 11 2026)

- New art made with Christopher, from Claude's prompts run through ChatGPT Images (requests and references in `art/art_requests.html`): reference sheets for young Eli, old Eli and June, to sculpt and paint the next versions of the people from, and a page of Eli's sketches of Wick and the first bridge.
- Eli's sketch page now sits at the back of the notebook, right after his Day 1 entry, so on the last day Wick finds the drawings Eli made of him on the first.
- Wick has baked soft shadowing: his 77 parts are exported from the viewer, unwrapped into one atlas in Blender, and Cycles bakes ambient occlusion from the whole figure standing on the ground. The cups around his joints, the gap under his head and his armpits now darken softly. His shapes are unchanged (checked part by part), so the gold seams sit exactly where they did. Scripts: `sculpt/export_wick.py`, `sculpt/bake_wick_ao.py`.
- Eli and June re-sculpted: sloped shoulders and set-in sleeves, eyelids, smooth brows, hair and beards in irregular clumps and strands instead of even stripes, locks along the bottom of Eli's beard. June's hair now frames her face like a bob with a fringe, instead of a cut that crossed her eyes.

## Version 5 (Dec 11 2026)

- Eli and June are now sculpted in Blender and baked: each is built as a high-poly sculpt of about 3.4 million triangles (faces with noses, brows, cheekbones and ears; beards and hair with strands; tweed with weave, seams, stitching, lapels and buttons; knit scarves; leather boots with laces and welts; a felt fedora with a band), then the colour, surface detail and shadowing are baked onto a game model of about 22,000 triangles with one 2048 texture set each.
- Eli has two baked faces: the lines deepen from the day of the tower onward.
- Sculpting and baking pipeline in `sculpt/build_people.py` (run it with Blender's Python module: `pip install bpy`).
- Tests now serve the game from a local web server, because the models load as separate files.

## Version 4.1 (Dec 11 2026)

- Wick's body rebuilt like a ball-jointed doll, so it looks like it could really move: tapered limbs whose ends cup the joint balls at the elbows, knees, wrists and ankles; shoulders seated in sockets in the body; hands with four fingers and a thumb; shaped feet; a torso that is widest at the chest so the arms hang clear of it.
- The wax on his head now behaves like wax: a rolled, uneven lip, drips that leave the rim wide, thin as they run, and swell into a bead at the tip, lying flat against the head; a glossy melt pool around the wick.

## Version 4 (Dec 11 2026)

- Wick rebuilt from scratch: glazed porcelain mended with raised gold seams, crazing in the glaze, a wax crown with drips, a braided wick, a flame that flickers, sparks and leans when he walks, a chest lantern with a glass dome and glowing coil, doll joints with brass rings, mitten hands, Eli's initial in gold on his back, and light leaking through the seams at night.
- Wick's glaze and gold reflect the live sky.
- New turntable viewer, `wick.html`.
- Chimney rebuilt as a solid stack.

## Version 3 (Dec 11 2026)

- Seasons and weather that follow Eli's life: spring, misty summer, autumn rain that clears when the tower is done, golden late autumn, snow on the last day, a frosty morning for June, spring after the ending.
- Rain and snow, with rain and wind sounds.
- Conversation camera that frames both people and leans toward the speaker.
- Heads turn toward whoever they're looking at; Eli gestures while talking; Wick tilts his head while listening.
- Footsteps on grass, wood, stone and iron.
- Book button to reread the notebook while walking.
- Eli now finishes walking before he speaks after crossing the bridge.
- Trees between the camera and Wick are hidden so they don't block the view.
- Rocks pushed further into the cliffs.

## Version 2 (Dec 10 2026)

- Rebuilt the look: sculpted islands, wind-blown grass, flowers, trees, water with shallows and foam, painted sky, glow and colour finish, fireflies, chimney smoke, gulls, a far-off sailboat.
- Porcelain Wick with gold seams; new Eli and June; a proper cabin; a red-and-white lighthouse.
- Fixed a black screen caused by a bad pixel spreading through the glow effect, and a dotted ring at the end of the lighthouse beam.

## Version 1 (Dec 10 2026)

- The whole story, six days and an epilogue, playable start to finish, with low-poly art and music made in code.
