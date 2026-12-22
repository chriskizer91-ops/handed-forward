# Changelog

## Version 7 (Dec 22 2026)

Christopher asked what the models would look like rebuilt from scratch. Nothing of the old bodies is left. His three drawings are still the guide.

- **Eli and June** are new sculptures, 5.5 and 4.3 million triangles, thinned to about 69,000 and 64,000 for the game. Hats, collars, knitted scarves, laced boots, hands with fingernails, hair and beards laid on lock by lock. Their faces are painted from the drawings. Old Eli has a darned patch on his elbow and a fraying hat.
- **Wick** is 3.7 million triangles, 60,000 in the game. Same porcelain, gold and candle, but every joint is now a ball in a cup: shoulders, elbows, wrists, fingers, hips, knees, ankles. The wax is one melted piece with runs, not strips.
- **Bones.** The old arms and legs were straight pieces that swung. Now elbows and knees bend, fingers close, coats are pushed by the leg that reaches them first, and feet find the ground. (`src/people_kit.js`)
- **New movement:** walking with a real stride, sitting with hands on knees, climbing hand over hand, rowing with both hands on the oars, writing with a held pencil, leaning on the cane, hammering, carrying from underneath, and four ways of using their hands when they talk.
- **Faces:** real eyelids that close round the eye, eyes that look before the head turns, jaws and smiles that move the beard too.
- The boat has a floor.
- `people.html` replaces `wick.html`: all three on a turntable, in five poses, three lights, or bare clay.
- Drawing cost is about the same as version 6: 268 draw calls instead of 300 in the hut scene, 10% more triangles.
- `sculpt/` is new: the whole sculpting tool, in C and Python, with no Blender. `tools/poses.py` photographs any pose in the game.

## Version 6 (Dec 22 2026)

This version was made by Claude Opus 5.6. Everything before it was made by Claude Opus 5.5, whose notes I found in this folder.

**The story**

- **The mornings.** The years between chapters were black screens with a counter. Now you live 22 of them: Eli comes up the path, says good morning, and you say it back. "Who are you?" slowly becomes "Morning, Eli." Near the end it's Eli who loses a name, and Wick who says "I'll tell you again." The last morning, the path is empty. (`MORNINGS`, `mornings()`)
- **Eli's answers.** He read every note, so the back of the book now answers the ones you actually wrote. 15 answers for the main notes, 10 more for the small things. (`REPLIES`, `eliPages()`)
- **Things to notice.** Two small things beside the path each day. Looking is never asked for. If you look, you can write it down that night. (`LOOKS`)
- **June's letters.** The last chapter used to be one short talk. Now you walk the island with June in order, and at five places she reads what Eli wrote to her and you read what you wrote that night. You light the lamp together. Then comes one more morning. (`LETTERS`, `epilogue()`)
- **A page that's really handed on.** When you finish, your last page can be sent to a real person as plain text. They tap "Someone handed me a page", paste it, and find it inside the front cover on day 1. It can pass through four people. It also carries over when you play again.
- **The calendar is true.** Day 1 is the first of April and every season now matches its day number. Three chapters moved: 361 to 446, 4,018 to 4,218, 10,957 to 10,785. Old saves still work.

**What you see**

- Faces move: blinking, brows, worry, smiles, a jaw that moves in speech. A line can start with a mood, like `{sad}`. (`faceRig()`, `MOODS`)
- Wick writes at the desk by his own light, on a step Eli made, then goes to bed and dims.
- Real cliffs: layered beds of rock with ledges, cracks and grass hanging over the edge.
- Finer grass and more of it, warmer dawns, old Eli lifts his head to look at you.
- Fixed: the conversation camera jumped to the other side whenever the speaker changed.

**What you hear**

- A composed score in place of random notes. The right hand is Wick's and stops one note short of home. The left hand is Eli's and brings it home. Each hand only plays while its person is on the island, so after Eli dies you hear the gap. June has a third voice. All three play once the book and the letters are together.
- The sea is quieter, so the music can be heard.

**Under the hood**

- Still things are joined by material: about 1,590 draw calls down to about 510 in the wide view. Three steps of slowing-down help for weak phones instead of one.
- The single file now needs no internet at all: the 3D library and the fonts are inside it.
- `tools/rig.py` gives the page a virtual clock, so `tools/playthrough.py` plays the whole story in under a minute.
- Comfort settings (bigger words, words at once, calmer camera) and a list of days after finishing.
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
