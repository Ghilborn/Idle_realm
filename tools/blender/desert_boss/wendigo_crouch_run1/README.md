run1: the approved first run/crawl of the crouching wendigo (owner: "looks really good", 2026-12-10).
Frozen copy of tools/blender/desert_boss/rig_wendigo_crouch.py at that moment (upright-ish ape crawl, torso pitched 32 deg,
paws planted, per-vertex weights with rigid mixed quads). Preview GIF: build/mockups/wendigo_crouch_grid/wendigo_crouch_run1.gif (git-ignored).
To re-render it: copy this file over tools/blender/desert_boss/rig_wendigo_crouch.py (or run it from here: it finds the repo
through its own path, so keep it in tools/blender/desert_boss/wendigo_crouch_run1) and run
  blender -b --python <this file> -- sheet <out dir> 8
