# Handed Forward: notes for the next artist

You're being handed a finished story game to give it a better visual pass. Claude designed and wrote it (Opus 5.5 began it, Opus 5.6 finished it) with free rein from Christopher, who owns the project. **The story is Claude's and stays as it is. The look is yours to improve.**

Start by playing it once, all the way through (about 45 minutes; it saves at the start of each day). Then read `docs/ROADMAP.md`, which explains what the game is about and why.

## What it's about

A made thing called Wick wakes on a workbench each morning with no memory. A builder named Eli rows out to the island anyway, every day for thirty years. Together they build a bridge, a stair, a bench and a lighthouse. Each night Wick writes a note for whoever wakes up tomorrow. Halfway through, Wick stops writing to itself and starts writing to the next one. Between the chapters you live single mornings from the years that pass. At the end, after Eli is gone, his daughter June arrives with his letters, and they walk the island together, her pages beside Wick's.

## Keep exactly as it is

- **Every line of text and every story beat.** The six days, the mornings between them, June's chapter, the choices, the notebook, Eli's pages at the back of the book, June's arrival, the last line. The story is the `STORY[0]`–`STORY[5]` and `epilogue` functions in `index.html` (`say`, `narr`, `choose`, `writeNote`), plus the lists `MORNINGS`, `LOOKS`, `REPLIES` and `LETTERS`. Don't rewrite, reorder, add or cut lines.
- **Who the characters are.** Wick is glazed porcelain mended with gold seams (kintsugi), with a wax candle crown and a living flame, a glowing brass lantern in his chest, and a ball-jointed doll body. Eli and June must stay true to the reference drawings in `art/` (young Eli, old Eli, June). You can model them much better; just don't redesign them.
- **Quiet.** No combat, scores, timers, quest log, minimap or extra buttons. One text box, one round action button, one small book button. The person who plays this dislikes cluttered phone screens.
- **Phone first.** It's played in Chrome on a Pixel 7a by tapping. It has to stay smooth there.
- **One file.** The finished game must still be one `.html` file that opens on its own: everything it needs is packed inside, and it runs with no internet (see `tools/build_single.py`).

## Open to you

Anything you see: light, sky, clouds, water, terrain, cliffs, grass and trees, the buildings, materials, shadows, the colour finish, weather and seasons, the lighthouse beam, the flame, animation and posing, camera moves, the moments between days, and the look of the text box, notebook and title screen (keep them simple). You may replace Eli's and June's models and textures entirely, as long as they match the drawings. You may rebuild Wick's model if yours is clearly better and keeps his design.

Places I know are weakest:

1. **The buildings** (workshop, bridge, stair, bench, lighthouse) are simple shapes in plain colours. The workshop is in almost every shot.
2. **Snow** lies on the ground and ledges but not on roofs, rails or the bench.
3. **Trees and bushes** are still plain facets beside the new people.

## What's in here

| Path | What it is |
| --- | --- |
| `index.html` | The game. Needs a local web server to load `models/` and `art/` (or build the single file) |
| `Handed Forward.html` | The same game in one file with everything packed in. **Don't read this one**: it's about 20 MB, mostly packed data at the end. Read `index.html` instead |
| `models/` | Eli, June and Wick's game bodies (points, bones and weights packed in `.json`) and the people's colour, bump and shadow maps. Eli has a second colour and normal map for when he's old |
| `art/` | The reference drawings (young Eli, old Eli, June), the notebook sketch page, and the prompts that made them |
| `sculpt/` | The digital clay all three are sculpted in, in C and Python. `sh sculpt/build.sh` makes them again |
| `src/wick_kit.js`, `src/people_kit.js` | Wick's code, and the code for the people's bodies and everyone's poses (both also pasted inside `index.html` and `people.html`) |
| `people.html` | A turntable viewer for all three |
| `tools/` | A headless play-through that takes screenshots, still views, and the single-file builder |
| `docs/` | Roadmap, changelog and screenshots |

`index.html` is laid out in this order: page styles and screens; renderer and post-processing; the walking path; terrain; sky, water and time of day; plants; buildings; things that appear between days; ambient life; characters; boat; sound; dialogue and notebook screens; camera and touch input; weather and seasons; the story; the frame loop.

When you're done, rebuild the single file with `python3 tools/build_single.py`, add a short entry to `docs/CHANGELOG.md` saying what you changed, and play it through once more to check nothing in the story broke.
