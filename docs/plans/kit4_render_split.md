# Kit v4: full-quality voxel render, split across 10 helpers

Owner decisions (2026-12-19): keep five wall styles only (timber, fieldstone, sandstone, log, adobe); fieldstone,
sandstone and adobe also get flat roofs; the kit is voxelised (kit v3 lattice, 1/66 unit) before it goes into the
game. Roof coverings stay slate, clay, thatch (steep and shallow) and log (shallow). Kit pieces only: nothing here
touches the game, and nothing starts before the owner approves the voxel previews.

Branch `claude/project-thread-nrt20q` at the commit that adds this file. Each helper renders its own sheets into its
own copy of the repo and copies the finished files to its own folder in the shared project folder; the kit's thread
merges them into the branch. Helpers never write the same file.

## Setup (each helper, about 3 minutes)

    git fetch origin claude/project-thread-nrt20q && git checkout FETCH_HEAD     # (or the commit named in the brief)
    python3.13 -m venv ~/bpyenv && ~/bpyenv/bin/pip install bpy==5.3.1 numpy scipy     # (scipy: the floors)
    export K4_VOXEL=1                    # every command below renders voxelised
    PY=~/bpyenv/bin/python; OUT=assets/rendered/kit4
    G=gx_up0,gx_up1,gx_up2,gx_dn0,gx_dn1,gx_dn2,gx_pk0,gx_pk1,gx_pk2,gy_up0,gy_up1,gy_up2,gy_dn0,gy_dn1,gy_dn2,gy_pk0,gy_pk1,gy_pk2,gx_flat1,gx_flat2,gx_flat3,gy_flat1,gy_flat2,gy_flat3

Blender runs as a Python module (CPU, no GPU needed). Run from the repo root, one command at a time (two at once on
one machine slow each other down). Each prints a `saved <sheet>: ...` line when it is done. Full quality is the
default (48 samples with fx): do not pass `--nofx` or `--samples`.

## Helpers

Roof sheets (one each, the longest jobs):

- **R1**: `ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=slate`
- **R2**: `ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=clay`
- **R3**: `ROOF_COVER=thatch ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=thatch`
- **R4**: `ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=slate`
- **R5**: `ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=clay`
- **R6**: `ROOF_COVER=thatch ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=thatch`
- **R7**: `ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=log`

Walls, gables and flat roofs (per style: the wall sheet, then the gable sheet, then the flat roof where it has one):

    walls() { for s in "$@"; do $PY tools/blender/kit4_walls.py -- $OUT --style=$s;
              $PY tools/blender/kit4_roofset.py -- $OUT --style=$s --only=$G; done; }
    flat() { for s in "$@"; do $PY tools/blender/kit4_walls.py -- $OUT --flat --style=$s; done; }

- **W1**: `walls timber log`, then `$PY tools/blender/kit4_walls.py -- $OUT --floors`
- **W2**: `walls fieldstone sandstone`, then `flat fieldstone`, then `$PY tools/blender/kit4_walls.py -- $OUT --stairs`
- **W3**: `walls adobe`, then `flat sandstone adobe`, then `$PY tools/blender/kit4_walls.py -- $OUT --stairs-l`

At preview quality a voxel wall sheet took 20 s to 2 min, a gable sheet (5 of its 24 pieces) about 2 to 4 min and a
flat roof sheet 1.5 to 3 min; full quality is several times that, so each helper is roughly 30 to 60 minutes. More
helpers would not help: one roof sheet is the longest single job, and each helper spends a few minutes on setup.

Shallow-roof gable walls (added 2026-12-19: wide buildings get the shallow roof, whose gable columns are taller), one
style each, from the commit that adds this section (it crops the voxel lattice so these fit in memory):

    GS=gx_dn0,gx_dn1,gx_dn2,gx_dn3,gx_dn4,gx_dn5,gx_pk0,gx_pk1,gx_pk2,gx_pk3,gx_pk4,gx_pk5,gx_up0,gx_up1,gx_up2,gx_up3,gx_up4,gx_up5,gy_dn0,gy_dn1,gy_dn2,gy_dn3,gy_dn4,gy_dn5,gy_pk0,gy_pk1,gy_pk2,gy_pk3,gy_pk4,gy_pk5,gy_up0,gy_up1,gy_up2,gy_up3,gy_up4,gy_up5
    ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --style=<style> --only=$GS

- **G1** timber, **G2** fieldstone, **G3** sandstone, **G4** log, **G5** adobe (sheet `roofs_shallow_gables_<style>`).

## Round 3 (2026-12-19): castle stone and shop signs, 4 helpers

Owner, 2026-12-19: castles in a fieldstone with bigger stones (wall style `castlestone`, battlements on its flat roof),
and the shop signs voxelised and hung on their buildings. Same setup, from the commit that adds this section:

- **C1**: `$PY tools/blender/kit4_walls.py -- $OUT --style=castlestone`, then
  `$PY tools/blender/kit4_walls.py -- $OUT --flat --style=castlestone`
- **C2**: `$PY tools/blender/kit4_roofset.py -- $OUT --style=castlestone --only=$G`
- **C3**: `ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --style=castlestone --only=$GS`
  (GS as in the section above)
- **C4**: `$PY tools/blender/kit4_walls.py -- $OUT --signs --nofx` (12 signs x 2 facings, sheet `signs4`; 48 samples,
  no glow or shadow sprites: the game draws neither for a sign)

At preview quality these took about 2, 2.5, 2.5 and 3 minutes. Outputs as below, folders C1 to C4.

## Round 4 (2026-12-20): chimneys, fortifications, stairs, 3 helpers

Owner, 2026-12-20: brick chimneys (`chimney3d.py`), city walls, towers, gatehouses and forts in fieldstone and castlestone
(`fort3d.py`, the 52 ids of kit v3's fort sheet), and stairs in place of the indoor boxes (2-cell flights added). Same
setup, from the commit that adds this section:

- **F1**: `$PY tools/blender/kit4_walls.py -- $OUT --fort --only=$(python3 tools/blender/fort_ids.py castle)` (the castle set)
- **F2**: `$PY tools/blender/kit4_walls.py -- $OUT --fort --only=$(python3 tools/blender/fort_ids.py town)` (the town
  ids and the water gate)
- **S1**: `$PY tools/blender/kit4_walls.py -- $OUT --stairs`, then `$PY tools/blender/kit4_walls.py -- $OUT --chimneys --nofx`

F1 and F2 both write `fort4`: copy each one's files as they are, the kit's thread merges the two halves. Outputs as below,
folders F1, F2, S1.

## Outputs

Copy, for helper X, into `/mnt/project-files/idle-realm/kit4-voxel/X/` every file the helper's commands wrote in
`assets/rendered/kit4/` (`git status --short assets/rendered/kit4` lists them): the sheets with their pages (`_2`),
`_glow` and `_shadow` files, `.png` and `.json`. Commit and push nothing: the kit's thread checks the sheets, merges
them into `assets/rendered/kit4/`, writes their import settings (`python tools/blender/kit_imports.py --v4`) and pushes.

Floors and stairs (`floors4`, `stairs4`, `stairs4_l`) are voxelised too, replacing the smooth sheets on the branch.

## Round 5 (2026-12-20): the whole kit at 1/168, 20 helpers

Owner, 2026-12-20: "Move to 1/168": every kit v4 sheet is voxelised on a 1/168 unit lattice (2.5 times finer than
1/66), and the porches, balconies, lean-tos (no forge one) and jetties join the kit (`addons4_<style>`, approved).
`kit4_walls.py` and `kit4_roofset.py` now default to 1/168 (`KIT3_GV_DIV`), and the voxeliser works in slabs so a piece
fits in memory: a roof piece peaks at about 10.5 GB, everything else under 8 GB. **Run one command at a time** on a
machine (two roof renders at once run out of memory on 15 GB). Same setup as above (`K4_VOXEL=1`, `PY`, `OUT`, `G`,
`GS`), from the commit that adds this section; full quality (do not pass `--nofx` or `--samples`). At 1/168 a roof
piece takes about a minute, a wall piece 20 to 40 seconds.

Roof sheets, each in two halves (`H=1/2` or `2/2`; the kit's thread joins the halves):

    roof() { ids=$(python3 tools/blender/kit4_ids.py $1 $2); shift 2; env "$@" --only=$ids; }

- **R1a / R1b**: `roof roofs_steep $H ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=slate`
- **R2a / R2b**: `roof roofs_steep_clay $H ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=clay`
- **R3a / R3b**: `roof roofs_steep_thatch $H ROOF_COVER=thatch ROOF_SHEET=roofs_steep $PY tools/blender/kit4_roofset.py -- $OUT --cover=thatch`
- **R4a / R4b**: `roof roofs_shallow $H ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=slate`
- **R5a / R5b**: `roof roofs_shallow_clay $H ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=clay`
- **R6a / R6b**: `roof roofs_shallow_thatch $H ROOF_COVER=thatch ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=thatch`
- **R7a / R7b**: `roof roofs_shallow_log $H ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --cover=log`

(a = `H=1/2`, b = `H=2/2`.) One style per helper: its walls, steep and shallow gables, add-ons and flat roof, then
the extra sheets listed with it:

    style() { s=$1; $PY tools/blender/kit4_walls.py -- $OUT --style=$s
              $PY tools/blender/kit4_roofset.py -- $OUT --style=$s --only=$G
              ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow $PY tools/blender/kit4_roofset.py -- $OUT --style=$s --only=$GS
              $PY tools/blender/kit4_walls.py -- $OUT --addons --style=$s; }
    flat() { $PY tools/blender/kit4_walls.py -- $OUT --flat --style=$1; }

- **S1**: `style timber`, then `$PY tools/blender/kit4_walls.py -- $OUT --floors`, `... --chimneys --nofx`, `... --signs --nofx`
- **S2**: `style log`, then `$PY tools/blender/kit4_walls.py -- $OUT --stairs`, then
  `$PY tools/blender/kit4_walls.py -- $OUT --fort --only=$(python3 tools/blender/fort_ids.py town)`
- **S3**: `style fieldstone`, `flat fieldstone`, then `$PY tools/blender/kit4_walls.py -- $OUT --fort --only=$(python3 tools/blender/fort_ids.py castle)`
- **S4**: `style sandstone`, `flat sandstone`
- **S5**: `style adobe`, `flat adobe`, then `$PY tools/blender/kit4_walls.py -- $OUT --stairs-l`
- **S6**: `style castlestone`, `flat castlestone`

Outputs as above, folders `/mnt/project-files/idle-realm/kit4-168/<helper>/` (R1a ... R7b, S1 ... S6). Commit and push
nothing.
