# Building kit v4: 3D roofs (started 2026-12-19)

Owner brief (2026-12-19): "2026 AAA mobile" quality; build highly detailed real 3D pieces with depth instead of
stacked cubes, starting with roofs (e.g. a real shingled roof). Keep them smooth 3D for now; they may be voxelised
later.

## Decisions (owner, interview 2026-12-19)

- **Smooth 3D** coverings (the proof showed voxelising adds 1 px stair lines across every tilted slate; finer voxels
  help little). Pre-rendered sprites as before; walls stay kit v3 voxels for now.
- **Coverings:** slate, clay tiles (classic orange-red terracotta), log cabin, hay (thatch), living roof (short meadow
  grass with a few wildflowers).
- **No wear** (no chips, stains, slipped or replaced slates); colour varies only within each material.
- **Ridges and edges (chosen for the owner):** slate: dark stone ridge cap, plain timber barge boards and fascia;
  clay: half-round clay ridge tiles; hay: a thick bolster ridge with hazel liggers, rounded verges (no boards);
  log cabin: split-log ridge, weight poles across the boards, purlin and plate log ends past the verges (log cabins
  traditionally used long hand-split boards on log purlins, held by weight poles; later cedar shakes); living roof:
  a turf roll over the ridge, a log at the eave, timber verge boards.
- **Pitches:** slate and clay steep and shallow; hay steep (shallow too, so farm buildings on shallow plans match);
  log cabin and living roofs shallow only.
- **Which buildings (recommendation, owner will decide later):** slate for common, wealthy and civic; clay mixed into
  common streets (`roofs.suffix_mix`, 30%); hay for farms and slums (`roofs.set_suffix`); log cabin and living roofs
  rendered but not given to any set yet.

## How it works

- `tools/blender/roof3d.py` models a covering on the roof specs kit3_style / kit3_roofset already use: each spec is
  the minimum of linear planes (two slopes, hips, a flat deck at `zmax`) inside its rect, a roof of several specs is
  their maximum. Each facet (one plane of one spec) is a convex plan polygon, cut where another spec's roof lies above
  it (dormer backs, cross gables). Units are laid course by course on contour lines (`e_n` courses per step of height),
  their joints periodic in one unit along the ridge, so a repeated cell piece tiles. Every unit is a bevelled convex
  slab (`Prism`: origin, frame, outline, half thickness); poles, logs and ridge tiles are n-gon prisms (`rod`).
  Caps go on every convex crease (ridge, hip, deck edge), valley strips on the creases between specs, boards or logs
  on eave and verge edges, a roof body under the covering.
- `tools/blender/kit4_roofset.py` replaces kit3_roofset's `render_piece`: the same piece ids, calibration roofs,
  anchors, steps, ownership rectangles, ground shadow and glow sprites; the covering mesh is cut to the piece's plan
  rectangles (bmesh bisect, cut faces closed) and only that part is seen by the camera, the rest of the calibration
  roof casts shadows and bounce like the voxel context. Gable wall columns stay kit v3 voxel walls under the new roof.
- `tools/blender/roof3d_proof.py` renders one gable over a 3 x 2 house: `--mode=current|smooth|vox|r3`.
- `tools/blender/kit4_roof_house.py` assembles a house from a roof sheet the way the game draws pieces (approximate
  plan: eave, mid, cap rows and the +x gable columns) for side-by-side checks of two sheet folders.

## Commands

Blender 5.3 runs as a Python module too (`pip install bpy==5.3.1` with Python 3.13), so the renders also run without
the Blender app; with the app use `blender -b --python <script> -- <args>`.

    python tools/blender/kit4_roofset.py -- assets/rendered/buildings3 --cover=slate                    # roofs_steep
    ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow python tools/blender/kit4_roofset.py -- <out> --cover=slate
    python tools/blender/kit4_roofset.py -- <out> --cover=clay                                          # roofs_steep_clay
    ROOF_COVER=thatch python tools/blender/kit4_roofset.py -- <out> --cover=thatch                      # roofs_steep_thatch
    ROOF_SL=0.92 ROOF_N=6 ROOF_SHEET=roofs_shallow python tools/blender/kit4_roofset.py -- <out> --cover=log|living

About 8 to 15 minutes per sheet on 4 CPU cores (`--samples=48`); the living roof is the slowest (grass blades).
After a render: `python tools/blender/kit_imports.py --v3` (lossy WebP imports), then `tools/check.ps1`.

## Not done yet

- In-game check at phone size and `tools/check.ps1` (the sheets were made on a machine without Godot).
- Walls, towers, docks and props in 3D; voxelising the 3D pieces if the owner wants that later.
- Assigning log cabin and living roofs to buildings; the old roof rows (pre-layout-5 buildings, villages, farmland)
  still draw kit v3 roof slices.
