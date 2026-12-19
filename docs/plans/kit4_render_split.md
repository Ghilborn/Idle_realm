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

- **A** (`timber brick log`):
  for s in timber brick log; do $PY tools/blender/kit4_walls.py -- $OUT --style=$s --samples=48;
  $PY tools/blender/kit4_roofset.py -- $OUT --style=$s --samples=48 --only=$G; done
- **B** (`sandstone marble fieldstone`, plus the flat roofs): the same loop over `sandstone marble fieldstone`, then
  `for s in stone sandstone; do $PY tools/blender/kit4_walls.py -- $OUT --flat --style=$s --samples=48; done`.
- **C** (`limestone bluestone greybrick`, plus the stone gables): the same loop over `limestone bluestone
  greybrick`, then `$PY tools/blender/kit4_roofset.py -- $OUT --style=stone --samples=48 --only=$G`.
- **D** (`plank adobe`, plus the whole-house previews): the same loop over `plank adobe`, then
  for a in timber stone brick log sandstone marble fieldstone limestone bluestone greybrick plank adobe; do
  $PY tools/blender/kit4_house.py -- build/k4/houses --style=$a --samples=32; done
  and `$PY tools/blender/kit4_house.py -- build/k4/houses --style=stone --upper=timber --roof=clay --samples=32`.

Each wall sheet takes about 4 minutes and each gable sheet about 3 on 4 CPU cores; a share is 20 to 30 minutes.

## Outputs

Copy, for share X, into `/mnt/project-files/idle-realm/kit4-render/X/`:
`assets/rendered/kit4/walls4_<style>{,_glow,_shadow}.{png,json}` and
`assets/rendered/kit4/roofs_steep_gables_<style>{,_shadow}.{png,json}` for each of its styles (B also
`roofs_flat_{stone,sandstone}{,_shadow}.{png,json}`; D also
`build/k4/houses/house_*.png`). Commit and push nothing: the kit's thread checks the sheets, merges them into
`assets/rendered/kit4/`, writes their import settings (`python tools/blender/kit_imports.py --v4`) and pushes.

Already final on the branch: the roof sheets (with their `_rim` pieces), `floors4`, `stairs4`, `stairs4_l`,
`walls4_stone`.
