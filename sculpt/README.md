# Sculpting and painting the people

`build_people.py` builds Eli or June from parts, sculpts each part at high resolution, and bakes colour, normals and ambient occlusion onto the game mesh. It runs in Blender's Python module (`pip install bpy`).

Paint from the reference sheets in `../art/` (front, side facing right, back):

    gcc -O3 -shared -fPIC paint/zbuf.c -o paint/libzbuf.so
    PAINT=../art/eli_young_sheet.png PAINT_OLD=../art/eli_old_sheet.png python3 build_people.py eli
    PAINT=../art/june_sheet.png python3 build_people.py june

The eye positions in each sheet are in the character's `paint` settings (`eyeF`, `eyeSX`); a new sheet needs those measured. `preview.html` shows a baked character in three.js.
