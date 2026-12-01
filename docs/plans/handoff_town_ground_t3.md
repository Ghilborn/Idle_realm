# Hand-off: town ground tier 3

Phase A is done and committed on feat/town-ground (see docs/plans/town_ground.md, "Tier 3, phase A").
Preview: worktree A:\IdleRealm\.claude\worktrees\town-ground-prev (branch tmp/town-ground-preview, from feat/town-ground + preview wiring; tiles in terrain.png rows 10/20/23, grass.png short-carpet masks from col 82).

Left for phase B:
- Full edge masks (16 + 4 concave) for every kind (setts, market, rough, lane, short carpet); only 8 short-carpet masks and a few verge masks exist.
- Soft blend between district grades at borders (hard cell edges now).
- Main-street edge kerbs (kerb strips exist; need street-edge cells) and the castle wall-walk ground (wood chips at the castle foot).
- Production wiring off the preview: put the sheets into assets/rendered (terrain.png rows 10/20/23, grass.png), terrain_art.gd COBBLE/MARKET/ROUGH/TRADE/ROAD_DIRT lists, district_set, village lanes, GroundBlend kinds; WebP import settings; APK size report; full check (-Full).
- Tier-1 asset sizes: new tiles about 1.6 MB PNG + kerb strips ~15 KB; the sheet grows from 20 to 24 rows (+~0.5 MB PNG).
Next command: apply build/mockups/town_ground/tier3/preview_wiring.diff on top of feat in a worktree, re-render with tools/blender/ground_town.py --job=setts,market,rough,side,lane,lanes,kerb and ground_town_patch.py swap shortm.
