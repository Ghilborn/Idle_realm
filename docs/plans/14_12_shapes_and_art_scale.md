# 14.12 Building shapes (B1) and ART_SCALE 1.5: implementation plan, 2026-11-20

Drafted by a plan agent from a grep of consumers; counts to verify. Parent plan: `town_overhaul_finish.md`.

## B1 Non-rectangular buildings (size L)

**Data.** Keep `rect` as the bounding box and add `parts: Array[Rect2i]`. A missing `parts` means
`[rect]`. A new `BuildingShape` (RefCounted) provides `parts`, `contains`, `edges` (outer
segments), `inner_joins` and `part_of`. Shape ids (`L`, `T`, `U`, `court`) are allowed per type
in the catalogue JSON, and part sizes come from the lot hash and the seed.

**Must use the shape:**
- `lot_splitter.gd`, `settlement_layout.gd` (the notch cells become yard or street);
- `interior_layout.gd` (rooms per part, doors across joins, stairs);
- `building_kit.gd` (`near_edges`, `far_edges`, `_roof`, `_sign`);
- `building.gd` (~20 rect sites), `wall_block.gd`;
- `nav_grid.gd` (per-cell blocking);
- `interiors.gd` (`_mark`, `_blocks_of`);
- `settlement_town.gd`, `settlement.gd`, `city_plots.gd`.

**Bounding rect is enough:** `world_map.gd`, `settlement_streamer.gd`, `pois.gd`, and the broad
phases followed by a cell check.

**Roofs.** One roof per part, ridge along its long axis. The longest part is the main roof; the
others meet it with a cross gable. Inner corners get valleys. A courtyard has no roof over the
hole. Until the v2 valley pieces exist, each part gets a plain slab with a seam.

**Cut-away.** The whole building cuts as today. Walls on inner joins are interior walls only.

**Saves.** Geometry is regenerated from the seed. Gate the shapes by a layout version so old
worlds keep rectangles and saved houses never end up under new walls. Bump `SaveGame.VERSION` to
3 only if plots store `parts`.

**Tests:**
- shape helper: area, contains, edges for L/U/T/court;
- determinism;
- seed-7 rectangles unchanged;
- parts inside the lot;
- door on an outer edge and reachable;
- rooms cover all part cells;
- kit has no missing piece in 4 views;
- save round trip.

**Steps:**
1. `BuildingShape` and its tests (S).
2. Layout and lot splitter, plus `interior_layout` (M).
3. `building_kit.gd` and the JSON, in parallel with step 2 (M).
4. `building.gd`, `wall_block.gd`, `interiors.gd`, `nav_grid.gd` (M).
5. Saves, plots and integration tests (S).

## ART_SCALE (size L; render time dominates)

**Constant.** `data/art.json` holds `art_scale`, 1.0 until every sheet is converted. Each sheet
JSON carries `"scale"` (default 1). Draw scale is `1/scale`, and the default camera zoom is
`art_scale` (with the zoom and pinch limits multiplied by it, and `--zoom` still a multiplier).
An `ArtScale` helper provides `sheet_scale`, `draw_scale` and `px`.

**Consumers:**
- (a) Characters: `hero_sprites.gd` (FRAME and ANCHOR × s), `paperdoll.gd`, `horse_mount.gd`,
  `walker.gd`, `animal.gd`, `critter_art.gd`, `corpse.gd`.
- (b) Buildings: `building_kit.gd`, `building.gd`, `building_designs.gd`, `wall_block.gd`.
- (c) Terrain: `terrain_art.gd` (first try `texture_region_size` 96 with the origin scaled;
  fallback a TileMapLayer scaled 1/1.5 with 96×48 tiles), `ground_blend.gd`, `roads.gd`,
  `street_network.gd`. Check for seams.
- (d) World FX and items: `item_popup.gd`, `found_flourish.gd`, `spell_fx.gd`, `move_fx.gd`,
  `fishing_line.gd`, `lighting.gd`.
- UI icons are screen-space and do not scale.
- Camera: `main.gd`, `map_view.gd`, `hud.gd`.
- Blender: `common.py` `PX_PER_UNIT` × ART_SCALE, read from `data/art.json`. Check the hard-coded
  `ortho_scale /= 2`. The sheet JSON writers add `scale`.

**Order:**
1. The helper and `scale` key at 1.0, so screenshots stay identical.
2. Groups (a)–(d) in parallel, by file group.
3. Camera, once a 1.5x sheet exists.
4. The Blender constant, alongside steps 2–3.
5. Re-render per class (characters, terrain, kit), flipping each sheet's `scale`.
6. Set `art_scale` to 1.5.

**Conflict:** B1 and ART_SCALE share `building_kit.gd` and `building.gd`. Do ART_SCALE steps 1
and 2b first, or give both to one owner.
