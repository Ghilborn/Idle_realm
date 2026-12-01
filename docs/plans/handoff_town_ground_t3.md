# Hand-off: town ground tier 3

Phase A and B are done and committed on feat/town-ground (see docs/plans/town_ground.md, "Tier 3, phase A / B", incl. "Decisions for the owner").

Production sheets (no preview branch needed): assets/rendered/terrain.png is 39 rows (row 10 setts + lanes, row 20 trade cobble, row 21 market + rough, rows 22-38 street edge masks), grass.png has the short-carpet edge masks from column 82. Rebuild: render with `KIT_ART_SCALE=2 blender -b --python tools/blender/ground_town.py -- <tiles dir> --job=setts,market,rough,lane,mask_setts,mask_market,mask_rough --samples=20` (about 20 min), then `... ground_town_patch.py -- <tiles dir> <out dir> sheet shortm` (terrain_prod.png, grass_shortm.png) and copy over assets/rendered; the short masks come from `GROUND_V5_EDGE_CLEAR=1 ... ground_v5.py --kind=shortm`.
Left: castle foot is kit art (a wooden planter strip with rubble) not ground; no real "village" POI exists in seed 7 (towns get lanes on side streets); hard check of grade borders at more seeds; full check (-Full) not run.
