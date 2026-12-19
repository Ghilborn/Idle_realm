# Kit v4: full-quality re-render split across 4 helpers

Branch `claude/project-thread-nrt20q` at the commit that adds this file. Kit pieces only: nothing here touches the
game. Each share renders its own sheets into its own copy of the repo and copies the finished files to its own
folder in the shared project folder; the kit's thread merges them into the branch. Shares never write the same file.

## Setup (each helper, about 3 minutes)

    git fetch origin claude/project-thread-nrt20q && git checkout FETCH_HEAD     # (or the commit named in the brief)
    python3.13 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==5.3.1 numpy
    PY=~/bpyenv/bin/python; OUT=assets/rendered/kit4
    G=gx_up0,gx_up1,gx_up2,gx_dn0,gx_dn1,gx_dn2,gx_pk0,gx_pk1,gx_pk2,gy_up0,gy_up1,gy_up2,gy_dn0,gy_dn1,gy_dn2,gy_pk0,gy_pk1,gy_pk2,gx_flat1,gx_flat2,gx_flat3,gy_flat1,gy_flat2,gy_flat3

Blender runs as a Python module (CPU, no GPU needed). Run the commands below from the repo root, one at a time
(two at once on one machine slow each other down). Each prints a `saved <sheet>: ...` line when it is done.

## Shares

Each share renders its styles' wall sheets (`walls4_<style>`, now with the L's inside-corner pieces) and gable sheets
(`roofs_steep_gables_<style>`), plus some of the 7 roof sheets (their cut faces are now held out, so every roof sheet
is re-rendered):

    walls() { for s in "$@"; do $PY tools/blender/kit4_walls.py -- $OUT --style=$s --samples=48;
              $PY tools/blender/kit4_roofset.py -- $OUT --style=$s --samples=48 --only=$G; done; }

- **A**: `walls timber brick log`, then
  `ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=slate --samples=48` and
  `ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=slate --samples=48`.
- **B**: `walls sandstone marble fieldstone`, then the flat roofs
  `for s in stone sandstone; do $PY tools/blender/kit4_walls.py -- $OUT --flat --style=$s --samples=48; done`, then
  `ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=clay --samples=48` and
  `ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=clay --samples=48`.
- **C**: `walls limestone bluestone greybrick stone`, then
  `ROOF_COVER=thatch ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=thatch --samples=48` and
  `ROOF_COVER=thatch ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=thatch --samples=48`.
- **D**: `walls plank adobe`, then
  `ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=log --samples=48`.

A wall sheet takes about 4 minutes, a gable sheet about 3 and a roof sheet roughly 20 to 30 on 4 CPU cores; a share
is about 1 to 1.5 hours. The L previews are drawn afterwards by the kit's thread from the game's own layout
(`tools/kit4_game_l.gd`, `tools/blender/kit4_game_house.py`), so no helper needs Godot.

## Outputs

Copy, for share X, into `/mnt/project-files/idle-realm/kit4-render/X/`:
`assets/rendered/kit4/walls4_<style>{,_glow,_shadow}.{png,json}` and
`assets/rendered/kit4/roofs_steep_gables_<style>{,_shadow}.{png,json}` for each of its styles, and every
`roofs_<pitch>[_<cover>]` sheet it rendered with its pages (`_2`), `_glow` and `_shadow` files (B also
`roofs_flat_{stone,sandstone}{,_shadow}.{png,json}`). Commit and push nothing: the kit's thread checks the sheets, merges them into
`assets/rendered/kit4/`, writes their import settings (`python tools/blender/kit_imports.py --v4`) and pushes.

Already final on the branch: `floors4`, `stairs4`, `stairs4_l`.
