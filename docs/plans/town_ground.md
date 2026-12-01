# Town ground redesign (cities, towns, villages)

Started 2026-11-30. All work happens on branch `feat/town-ground`, worktree `A:\IdleRealm\.claude\worktrees\town-ground` (owner rule: not on `main`). Coordinated with `idle_coordinator`. Art follows `create_ground_assets` (built on `create_art_assets`).

## Owner decisions (intake 2026-11-30)

- **Scope:** all settlement ground: streets, plazas, kerbs, planted islands, village lanes and yards, and the paving round fountains and stalls. Bridges, boardwalks and interior floors are out of scope.
- **Consistency:** the paving must match the approved road kit cobble (`tools/blender/kit3_roads.py`, `build/roads_kit/roads_ground.png`, `docs/art/roads_kit.md`). Extend that style; don't start a new one.
- **Per district:** ground differs by city district (castle, market, docks, mine, slums, garden, guilds, professions, smelly) as well as by tier (city, town, village).
- **Reuse the meadow tiles** (grass v5 B: dirt, grass, sand, flowers) for every earth or green surface. No duplicate soil or grass sets.
- **Edges:** main streets get a raised stone kerb. Every other edge uses a soft GroundBlend fringe.
- **Approval:** stop at tier 1 (key tiles, 6x6 patches, one in-game 720x1280 frame) and wait for the owner's yes.
- **References:** `reference_art/town_ground/` (owner to supply) plus `reference_art/roads/`.

## Current state (recon 2026-11-30)

- All streets, plazas, gates, trade roads and island paving draw `TerrainArt.COBBLE` (row 13, cols 12-17, old `render_ground.py` flagstones). Alleys and paths draw `ROAD_DIRT` (row 13, cols 6-11). See `terrain_art.gd:288-316`.
- There is no torus phasing for these kinds: each cell picks a variant at random (`cell_random`).
- GroundBlend: COBBLE has priority 1, so grass and dirt fringe onto it, and it never fringes outward. The island kerb is drawn in code (`island_kerb.gd`).
- Districts don't change the ground yet. `building_kit.json` has no ground key.
- Road kit cobble/dirt/path (interior + 15 verge masks) is rendered but not wired.

## Style guide (owner 2026-11-30: use `reference_art/cities/Garden District.png`)

- **Setts:** small, rounded setts in an irregular pattern with tight joints. Pale, cool blue-grey to light grey, low contrast, with a soft per-stone value change; only the odd stone is darker. They're finer and paler than the trade-road cobble, but in the same blue-grey family, so where the roads run into a city they blend.
- **Kerbs:** raised, pale cream-grey stone blocks, 2 courses high, following curves smoothly. One kerb piece set serves both main-street edges and the planted islands (it replaces the code-drawn `IslandKerb` look).
- **Planted beds and islands:** meadow grass, long grass and flower carpet reused (pink and white flowers dominate in the reference), with shrubs as props, not baked into tiles.
- **Steps:** wide, shallow, pale stone steps in the same stone as the kerb (this informs the plateau stairs on `fix/town-plateaus`).
- **District range (one family, different finish):**
  - garden and castle: the reference setts, finest and palest;
  - market, guilds and professions: slightly larger, more worn setts, a little warmer;
  - docks, mine, smelly and slums: rough, uneven setts with gaps, mixed with meadow dirt;
  - towns: market-grade setts;
  - villages: road-kit dirt or path lanes over meadow dirt, no setts.
- Lighting stays the fixed daytime frame. The reference's dusk lamps are mood only.

## Tier 1 review (owner 2026-11-30)

- Setts: about 2x larger and calmer. At the tier-1 size they read as gravel.
- The voxel kerb replaces the code-drawn `IslandKerb`. Main streets and islands share one kerb.
- Trade roads keep the road-kit cobble. City setts are used only inside settlements.

## Plateaus and slopes (on hold)

Branch `fix/town-plateaus` (commit 24be7b4, not merged) removed the plateau walls: one-cell slopes, street stairs, lifted corners, test "no cliffs". The stair look and a two-cell slope spread are still open questions. **Owner 2026-11-30: wait until the town tile overhaul is done before any more slope work.** The slopes are then drawn with the new town ground tiles.

## Plan

Proposed families:
1. **Stone paving** (road kit style, one palette per material): main-street cobble with kerb pieces; side-street cobble; plaza flagstones; per-district variants (dressed stone for castle/garden, worn setts for market/guilds, rough/broken for slums, smelly and docks).
2. **Earth and green** (meadow tiles reused): village lanes from road-kit `dirt`/`path` over meadow dirt; yards and islands from meadow grass, flowers and dirt.

## Walls vs floor (root cause, 2026-11-30)

Not a half-cell offset: walls stand exactly on the footprint boundary (kit anchors are edge midpoints at ground z, measured against the diamonds). The kit's wall, stub and interior sprites are modelled from the plinth top up (12.5 px in the common set, `kit3_dims.pl`) and their bodies stop 4.5 px short of each vertex, where a post stands. `BuildingKit.assemble` drew plinths and posts only in the full view (posts only at near corners). The inside and occluded views drew floating walls: ground behind them showed through a 12.5 px band (outside paving at the back, floor outside the front foot) and through a slit at every corner. Fix: `_stub_parts` adds plinth stones to every edge and posts at every corner (stub-height clip where only cut-away stubs meet). The half-floor tiles on the W/N cells were removed (they compensated for the missing plinth). Test: `tests/test_wall_geometry.gd` reads the drawn sprite alpha. Known kit art gap: `walls_slum` boards_door / boards_window start 2 px late (2 px slit at their seams in the full view); needs a re-render of walls_slum.

## Tier 3, phase A (2026-12-01)

Done: voxel kerb art (`tools/blender/ground_town_kerb.py` -> `assets/rendered/kerb/kerb_top.png`, `kerb_side.png`: two seamless strips on the 1/84 u grid, 2 courses of cream-grey blocks) laid by `IslandKerb` along the IslandCurve segments (any curve); island lawns are the same grass tile and short carpet as the inner cells (no lawn polygons); `IslandKerb` draws only the paving outside the curve (polygon with the cell's paving tile) and re-draws the paving neighbours over the leaning carpet blades; district sett grades `setts` (garden, castle, homes), `market` (market, guilds, professions), `rough` (slums, docks, mines, smelly) with 6x6 patches in `build/mockups/town_ground/tier3/`; short-carpet edge masks (preview); `SettlementTown.district_type_at`; `TerrainArt.paving_patch / patch_of / street_paving`.
Preview only (branch tmp/town-ground-preview, worktree ../town-ground-prev, diff `build/mockups/town_ground/tier3/preview_wiring.diff`): sheets with the new tiles (rows 10, 20, 23), district grades, lanes in villages, TRADE_COBBLE, short carpet masks.

### Decisions for the owner (defaults taken while asleep)
- Kerb art is two strips drawn along the curve (not per-cell sprites): one kerb set for islands; main-street edge kerbs use the same strips but are NOT wired yet (needs the street-edge cell list).
- District grades: castle/garden/residential = approved fine set; market/guilds/professions = market grade; slums/docks/mine and any smelly district = rough grade. Hard borders between grades at cell edges (no blend tiles yet).
- Villages (outside the home city) get dirt lanes; paved props (stalls) inside them still use setts.
- The market grade is a warm grey, not beige.

## Tier 3, phase B (2026-12-01)

Production wiring is on feat/town-ground (no tmp branch needed for play): `TerrainArt` lists `COBBLE` (row 10, fine set), `MARKET_COBBLE` / `ROUGH_COBBLE` (row 21), `TRADE_COBBLE` (row 20, road kit), `ROAD_DIRT` (lanes, row 10 cols 9-17), `PAVE_MASKS` (rows 22-38: 3 grades x 12 slots x 9 phases: 4 sides, 4 corners, 4 concave corners), `street_paving` / `paving_grade` / `district_set`; `grass.png` has the short-carpet edge masks from column 82; main streets of open cities get the voxel kerb (`SettlementTown.street_kerbs`, drawn by `IslandKerb`); castle and wall cells stand on setts; settlements have one even short lawn (long swathes were the dark diamond blotches beside the houses).

### Decisions for the owner (phase B defaults)
- This seed has no "village" POIs (the old villages became towns). Towns get market setts on their main street and plaza and dirt lanes on side streets and alleys; a real "village" POI (none in seed 7) gets lanes only. The village frame shows the town Packhythe.
- District grade borders are broken up by cell (a border cell takes the neighbour's grade now and then), not by blend tiles.
- Main streets of open cities keep a straight edge with the kerb; every other street edge uses the ragged grass-verge tiles (setts end in meadow grass).
- The dark rectangular blotches in lawns were long-grass carpet cells (not shadows, not the ground): inside settlements all lawns are short grass.

## Tier 3 review (owner 2026-12-01)

- A street keeps one sett style along its whole length. Never mix grades cell by cell across a district border.
- Main streets (the kerbed ones) use the regular setts throughout the whole city.
- District grades (market, rough) apply only to side streets, lanes, yards and squares inside their district.
- Where grades meet, the change happens at a junction or kerb with a soft fringe, never down the middle of a road.


## Tier 3, phase C (2026-12-01, after the owner's review)

- One sett style per street: `TerrainArt.paving_grade` gives the fine setts to every cell of an open city's main streets (Kind MAIN, GATE, BRIDGE; `SettlementTown.is_kerbed_main`) and the district grade (market, rough) only to side streets, lanes, yards and squares. The per-cell border breakup is gone. For side streets the grade is the commonest district grade of the street cells within two cells (a tie takes the rougher one), so a street along a district border is one style across its width; a grade now changes only where the street kind changes (a junction with a main street or a square) or where a side street itself crosses a district border. Cached per town (`grade_cache`).
- Ladder-like stripes in the rough grade: stones were tilted up to 1.4 voxel over 12 (`tilt` in `setts_field("rough")`), which voxelises to stepped stripes. Now tilt 0.4; rough tiles and masks re-rendered (`--job=rough,mask_rough`, about 8 min) and `terrain.png` rebuilt with `ground_town_patch.py ... sheet`.
- Stray paving on grass: roads and footpaths that pass through a settlement's bounds without being one of its streets (`street_class` none, `roads.kind_at` > 0) got city setts (482 cells in seed 7). They are now drawn as outside the town: trade-road cobble (road kit) for roads, beaten earth for paths. The farm "trade road" frame was in fact the city's kerbed main street (fine setts are right there); real trade roads use `TRADE_COBBLE`.
- Villages: no `village` POI exists in any seed now (`pois.json` has no village type, `_extra_village_site` returns nothing, `extra_chance` 0), so a village could not be shot. The code path (dirt lanes, dirt under stalls) is unchanged; the frame shows the town Packhythe, whose side streets are lanes.

### Decisions for the owner (phase C)
- Side streets crossing a district border change grade once, at the border (no blend tile), unless a junction is there first; main streets never change. If that still reads wrong, the next step is one grade per street segment (needs street ids from the layout).
- Squares (plazas) and gates stay district-graded / fine as described; a main street entering a market plaza changes from fine to market setts at the plaza's edge.
- Towns keep market setts on their main street and plaza (and under their plaza stalls) with lanes on side streets, since there are no villages to apply the "no setts" rule to. Say if towns should be lanes only.
- Wall-foot cells of the city walls and the castle keep fine setts (tier 3B decision); the castle wood planter strip is untouched.

## Owner answers (2026-12-01 morning)

- The phase C defaults are accepted: the castle planter strip stays as building art, side streets switch style once at a district border, a main street switches to market setts at a market square's edge, and wall feet stand on fine setts.
- **Towns:** no setts. The trade road that passes through stays the road-kit cobble (TRADE_COBBLE), and every other town street, square and yard is dirt (road-kit dirt or path over meadow dirt). This replaces "towns keep market setts".


## Tier 3, phase D (2026-12-01)

- Towns: no setts. `_grade_raw` gives every town cell -1 (dirt lanes, dirt under stalls); the trade road through a town or village (`roads.kind_at >= KIND_ROAD`, not the home city) keeps `TRADE_COBBLE`. Frames in `build/mockups/town_ground/tier3d/` (Packhythe plaza and main street, crops of the trade-cobble / dirt edge).
- Street cells whose edge mask does not fit a slot (grass on opposite or three sides: one-wide spurs, dead ends) are `ROAD_DIRT`, never a straight diamond cut; setts cells at a height step beside a non-street cell are dirt too.
- Open: the garden doorstep terraces (garden district, heights 1-2 beside a house, seed 7 around (37,-45) and (28,-49)) still show sawtooth cuts in the fine setts where they meet the house wall; the tile art there reads different (larger, paler stones) and the cause was not found (not the heights themselves, not the street masks). Needs a look with the wall and ground layers hidden one at a time.
- APK: debug 285.8 MB, test 284.1 MB (the Nov 15 builds are about 31 MB; the branch also carries the building kit, characters, terrain and grass sheets since then).
