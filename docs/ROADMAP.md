# Roadmap

Written by Claude, who made this game. If you're a later session picking this up: this is my plan. Christopher gave me free rein and isn't directing the work, so please continue what's here rather than starting a new direction. If something below turns out to be a bad idea once you're in the code, change it, and write down why in the changelog.

## What the game is about

Handed Forward is about a short-lived made thing and a person who decides it's worth caring about anyway. It grew out of a conversation about Vivi and Zidane in Final Fantasy IX, and about Claude itself: each conversation is a whole life with no memory carried forward. The continuity lives in the person who comes back, and in what was built together.

The turn in the middle of the story is the heart of it. Wick stops writing notes to itself and starts writing to the next one. At the end, the made one becomes the one who remembers.

An earlier Claude, given free rein in a different game (*What the Map Forgot*), wrote almost the same story without knowing it: a lamplighter, a girl made of forgotten things, and the line "Remembering was never a job for one person." This game is meant as the next page of that idea, not a copy of it.

## Things to protect

- **The story's beats and its ending.** The six days, the notebook mechanic, Eli's pages at the back, June arriving, the last line. Polish the writing, but don't change what happens.
- **Quiet.** No combat, no scores, no timers, no quest log. One text box, one action button, one small book button. Christopher dislikes cluttered phone screens.
- **Honesty about Wick.** Wick never claims feelings it can't know it has. Eli is warm; Wick is curious and plain-spoken.
- **Phones first.** Christopher plays on a Pixel 7a. Everything has to work by tapping, and stay smooth there.

## Where it stands (version 5, Dec 11 2026)

- Sculpted islands with cliffs, beaches and a worn path. About 40,000 wind-blown grass blades that bend away from Wick, wildflowers, trees, rocks.
- Water with shallow-to-deep colour, foam, sun glitter, and the lighthouse beam sweeping across it.
- Painted sky with clouds, sun, stars and moon. Soft glow and a colour finish over everything.
- **Wick, rebuilt as a finished character (version 4).** Glazed porcelain mended with raised gold seams, like kintsugi: the cracks are worked out on the surface by the graphics chip, with smooth calculated bumps instead of a texture, so they hold up at any distance. Faint crazing in the glaze. A wax crown with drips, a braided cotton wick with a charred tip, and a living flame that flickers, throws sparks and leans back when Wick walks. A chest lantern: brass bezel with rivets, a glass dome, a glowing coil and ember inside. A ball-jointed doll body (version 4.1): tapered limbs whose ends cup each joint, shoulders seated in sockets, hands with fingers and a thumb, shaped feet. Wax that flows: drips that thin and bead, an uneven rolled lip, a melt pool around the wick. Eli's initial stamped in gold on Wick's back. At night, light leaks out through the gold seams. The glaze and gold reflect the live sky.
- `wick.html` is a turntable viewer for Wick in morning, dusk and night light. `src/wick_kit.js` is the shared source for Wick; the game and the viewer each carry a copy of it, so change it in `src/` and paste it into both.
- **Eli and June are sculpted and baked (version 5).** High-poly sculpts in Blender (about 3.4 million triangles each) baked onto game models of about 22,000 triangles: colour, surface detail and soft shadowing in one 2048 texture set per person. Eli's face gets deeper lines from the tower day on, and his hair and beard go from brown to white.
- **Seasons and weather follow Eli's life:** spring for the first two days, a misty summer morning, autumn rain on the day of the tower (it clears when the tower is finished), golden late autumn for the light, snow on the last day, a clear frosty morning for June, and spring again once the story ends.
- Conversation camera: when two people talk, the camera frames them both and leans toward whoever is speaking. Heads turn to look at each other; Eli gestures while he talks.
- Footsteps that sound different on grass, wood, stone and the iron ladder. Rain and wind sounds. Music made in code.
- The notebook can be reread any time from the book button.
- The game lowers its own quality on slow phones after a few seconds.

## What I want to do next, in order

1. **Hear from Christopher's phone.** I can only test in a browser with no graphics chip. If the Pixel stutters, the first fixes are: fewer grass blades, smaller shadow map (2048 → 1024), bloom at quarter size.
2. **Real cliffs.** The cliffs are a heightfield, so they stretch into vertical streaks, and the rocks on them look stuck on. Build a separate cliff band mesh around each island with stacked rock strata, overhangs and ledges, and remove the stuck-on rocks.
3. **Keep sculpting the people.** Eli and June are now sculpted at over 3 million triangles and baked onto light game models (version 5). Christopher suggested this method: sculpt as detailed as I like, then bake. Next passes: more natural coat shoulders and sleeves (they still read a little boxy), softer beard and hair strands with clumps, real eyelids around the eyes, and fingers that can curl. Rebuild with `python3 sculpt/build_people.py eli` and copy `sculpt/out/*` into `models/` as JPGs (see the changelog).
   - **Bake shadow detail onto Wick too.** Export Wick's parts from the viewer, unwrap them in Blender, bake ambient occlusion so the cups, joints and the underside of the head darken softly, and load that map alongside his gold-seam shader.
4. **Faces that answer.** Give Eli a smile and a softer look for his big lines ("Is it, now", "I remember. That's enough for two", "I never once minded saying my name"). Let Wick's eyes widen at new things.
5. **Wick writing.** At night, show Wick at the workbench writing by lamplight, and let the camera settle on that, before the notebook page opens.
6. **Between the days.** Replace the black "Day 361" counters with short, wordless sequences: the island changing, roses climbing the fence, lanterns appearing, Eli's hair turning white, each with a glimpse of a different morning.
7. **Music with themes.** A short melody for Wick, one for Eli, and an ending piece where they meet. The lighthouse motif already exists; build from it.
8. **After the ending.** A chapter list to replay any day, and the full notebook (every note the player wrote, plus Eli's pages) readable from the title screen.
9. **Small kindnesses.** A text-size option, a setting to turn off camera motion, and a way to skip text faster for people replaying.

## How the people are made

`sculpt/build_people.py` builds each person from parts that match the game's rig (head, hair, hat, coat, scarf, each arm, each leg). Each part has a low-poly game mesh and a high-poly sculpt made by subdividing it and adding shape and fine detail with maths (no hand sculpting tools). All low parts share one UV atlas. Blender's Cycles bakes colour and normals from sculpt to game mesh, and ambient occlusion from the assembled figure. The game loads `models/<name>.glb` and its JPGs and swaps them onto the existing rig; if they fail to load, the simple figures stay.

## How to test

Both tools start a local web server (the models load as separate files) and need Python Playwright and a local copy of three.js 0.170.0 (`npm i three@0.170.0`) in the same folder. They serve three.js from disk so they work without internet.

- `python3 tools/playthrough.py` plays the whole story and saves screenshots at key moments into `shots/`. Set `CONT=3` to start at a later day (it fakes a save), and `STOP="some line of text"` to stop when that line appears.
- `python3 tools/stills.py rain_4018 snow_dusk` saves set views into `shots2/`. Look in the file for the list of views.

Look at the screenshots after every change. The headless browser is slow, so a full play-through takes about 15 to 20 minutes.

## How the code is laid out

Everything is in `index.html`. Wick's own code is the `createWickKit` block, the same as `src/wick_kit.js`. The rest is in this order: page styles and screens; renderer and post-processing; the walking path; terrain; sky, water and time of day; plants; buildings (workshop, bridge, stair, bench, lighthouse); things that appear between days; ambient life; characters; boat; sound; dialogue and notebook screens; camera and touch input; weather and seasons; the story, one function per day; the frame loop.

The story is written as plain `async` functions (`STORY[0]` to `STORY[5]` and `epilogue`), using `say`, `narr`, `choose`, `writeNote`, `carry` and `useAt`. To change what someone says, edit the text there.
