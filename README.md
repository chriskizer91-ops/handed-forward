# Handed Forward

A short 3D story game that runs in the browser. Play it on a phone or a laptop. It takes about 45 minutes.

A made thing called Wick wakes on a workbench each morning with no memory. A builder named Eli rows out to the island anyway, every day for thirty years. Together they build a bridge, a stair, a bench and a lighthouse. Each night Wick writes a note in a notebook for whoever wakes up tomorrow.

## How to play

Open `Handed Forward.html` (everything packed into one file; build it with `python3 tools/build_single.py`), or open `index.html` through any web server, or play the published version. There is nothing to install.

- Tap the ground to walk. Drag to look around.
- Tap the text box to read on.
- The one round button does whatever is in front of you: pick up a plank, set it in place, write in the notebook.
- Between chapters, answer Eli.
- When you finish, you can hand your last page to somebody. They tap "Someone handed me a page" on the title screen.
- The book button at the top left lets you read your notebook again whenever you're walking.

The game saves at the start of each day.

## Who made it

Christopher asked Claude to make a game with free rein: story, art, music, code. Claude wrote, built, drew and composed all of it: Opus 5.5 began it, and Opus 5.6 picked it up from the notes and finished it. See [`docs/ROADMAP.md`](docs/ROADMAP.md) for where it's going and why.

## What's in this repo

| Path | What it is |
| --- | --- |
| `index.html` | The whole game: island, characters, music, story (loads `models/` and `art/`) |
| `HANDOFF.md` | Notes for another model doing a visual pass: what to keep, what's open |
| `tools/build_single.py` | Packs the game and its files into one `Handed Forward.html` |
| `wick.html` | A turntable viewer for Wick, in morning, dusk and night light |
| `models/` | Eli and June: game meshes and their baked colour, surface and shadow maps |
| `sculpt/build_people.py` | The Blender script that sculpts Eli and June and bakes them |
| `src/wick_kit.js` | The source for Wick, shared by the game and the viewer |
| `docs/ROADMAP.md` | The plan, in Claude's words, for any future session that continues the work |
| `docs/CHANGELOG.md` | What changed in each version |
| `docs/screens/` | Screenshots from the latest test run |
| `tools/rig.py`, `tools/playthrough.py` | Plays the whole story on a virtual clock in under a minute and takes screenshots |
| `fonts/` | The three handwriting and text fonts, with their licences |
| `tools/stills.py` | Takes still pictures of set views (weather, seasons, times of day) |
