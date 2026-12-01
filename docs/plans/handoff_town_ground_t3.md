# Hand-off: town ground tier 3

Phase A and B are done and committed on feat/town-ground (see docs/plans/town_ground.md, "Tier 3, phase A / B", incl. "Decisions for the owner").

Production sheets (no preview branch needed): assets/rendered/terrain.png is 39 rows (row 10 setts + lanes, row 20 trade cobble, row 21 market + rough, rows 22-38 street edge masks), grass.png has the short-carpet edge masks from column 82. Rebuild: render with `KIT_ART_SCALE=2 blender -b --python tools/blender/ground_town.py -- <tiles dir> --job=setts,market,rough,lane,mask_setts,mask_market,mask_rough --samples=20` (about 20 min), then `... ground_town_patch.py -- <tiles dir> <out dir> sheet shortm` (terrain_prod.png, grass_shortm.png) and copy over assets/rendered; the short masks come from `GROUND_V5_EDGE_CLEAR=1 ... ground_v5.py --kind=shortm`.
Left: castle foot is kit art (a wooden planter strip with rubble) not ground; no real "village" POI exists in seed 7 (towns get lanes on side streets); hard check of grade borders at more seeds; full check (-Full) not run.

## Phase C (2026-12-01, same branch)
See docs/plans/town_ground.md "Tier 3, phase C". Done: one grade per street (main streets fine, side streets by district), rough tiles without stripes (tilt 0.4, re-rendered), trade roads / paths through a town's bounds drawn as outside (trade cobble / dirt), tests, frames and crops in build/mockups/town_ground/tier3c/ (force-added). Helpers: tools/shoot_frame.sh <name> --seed=7 --cell=x,y (frames in build/_shoot_<name>, about 2.5 min, QA=130 env), tools/crop_png.gd. Open: garden doorstep spurs show hard diamond cuts where the neighbour is a building or foliage; no village POIs exist in any seed (village type removed), so the village rules could not be shot.
