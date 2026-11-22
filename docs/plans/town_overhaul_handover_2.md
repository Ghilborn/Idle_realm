# Town overhaul: handover 2, 2026-11-21 (night window)

Follows `town_overhaul_handover.md` (2026-11-20) and `town_overhaul_finish.md` (plan, waves, gates).
The owner asked for as much of the overhaul as one 5-hour window allows, with every decision
saved for the end. Section 4 lists those decisions; nothing in the shipped game's look changed.

## 1. State

**Shipped switches are unchanged:** `data/building_kit.json` `"kit_version": 1` (v1 art) and
`data/art.json` `"art_scale": 1.0`. Everything below on kit v3 is visible only with the switches
flipped (see section 5, decision 1).

Done and committed before this window: B1 shapes, B2 kit v2/v3 game side, variety pass, layout v3
(1-tile building gap), per-column draw order, kit v3 Garden District remodel of every building set,
kit v3 final render (commit 684a205), one-storey barns.

Done in this window (commit: see `git log`, "Town overhaul: B4 interiors, D1 city kinds,
D4 housing, A 2.0 props"):

| Item | What it gave | Tests |
|---|---|---|
| B4 interiors | Kit furniture drawn in `InteriorView` (per-column order, glow, floor shadows, animated fire; seats walkable). `SettlementTown` furnishes from `InteriorLayout`; taverns without chairs use standing places. Upper floors from the layout (upstairs staff really climb the stairs); `upstairs.gd` is a thin shim for the hero's house floors and the off-map space. Village spots kept clear. No save bump (a hero saved on newly filled cells wakes beside them). | `tests/test_interiors_b4.gd` |
| D1 city kinds + highways | Extra cities are port / mining / market from their land; the kind reshapes districts and adds required buildings. Highways (3 wide) join the cities, the home city included. Gated by `BuildingShape.CURRENT` 4: older saves keep cities and roads; the home city's layout is identical at v3 and v4. | `tests/test_city_kinds.gd` |
| D4 housing | Saving up for a city plot instead of the wilds (trait-aware), door faces the street (+y/+x), Keep fit check, raised plots on one level, `--house=` buys a fitting city plot. No save change. | `tests/test_housing_d4.gd` |
| B3 part | Roof occlusion by height (`BuildingKit.occlude_reach`, `occlusion` block in `data/building_kit.json`: min_cells 3, roof_px 60, px_per_cell 32) replaces the fixed 6 cells, fixing the jail roof over the hero in the seed-7 inn. Shops show `shop_closed` and take in their awnings while locked at night (rebuilt only when the night state changes). Not yet seen in game. | `--only="kit v3"` (check_occlusion, check_shopfront) |
| A 2.0 props | Props, dressing, planters, 38 furniture types, terrain/height pieces and docks are native Garden District builders (`tools/blender/kit3_props.py`, `kit3_furn.py`, `kit3_terrain.py`), fully rendered to `assets/rendered/buildings3/`. Same ids and anchors. | `--only="kit v3"` |

Pictures: `build/mockups/kit3/props_t1.png` (old vs new vs reference),
`build/mockups/ingame/props_market.png`, `props_tavern.png`,
`b4_{tavern,blacksmith,bank,stairs,night,upstairs,castle}.png`, `build/mockups/d1_world_sites.png`.

## 2. What is left (recommended order)

1. **Owner decisions in section 4**, above all turning kit v3 on.
2. **B3 leftovers:** courtyard passage arch, gate lanterns, far-wall door view. Look at the
   closed-shop fix in game. The first version never switched (the hero's `Interiors.follow` set
   the night first, so the streamer never saw a change); fixed at the end of the window
   (`settlement_streamer.gd` `_night_seen`, holders start closed at night) but not yet seen in
   game: re-shoot `--start=provisioner --outside=4 --hour=23`. Note `--zoom=0.6` seemed to have
   no effect in those shots.
   The occlusion fix is seen working in `build/mockups/ingame/verify_occlusion.png`.
3. **Art still on v2 designs** (recoloured only): loom, kiln, smelter, oven, cart, wheels, vats,
   crops, scarecrow, ale stake, fountain, gallows, haystack; fire flames. **Missing kit pieces:**
   indoor stair flights and room walls are still placeholder boxes.
4. **A 2.0 for characters and ground tiles** (ground needs the WorldMap ground-layer change),
   then `art_scale` 2.0.
5. **D2** (brothel, fighting pits, jail, castle court gameplay; dialogue from `town.staff_at(b)[0]`)
   and **D3** (horses outside the home city; village staff). Not started.
6. **A7 switch-over:** delete v1/v2 sheets and tools, CLAUDE.md, CREDITS, roadmap 14.x lines.
7. **Android APK** and a phone check (FPS, see bug 2).

## 3. Bugs and risks found

1. **Roof over the hero indoors:** fixed in this window (occlusion by roof height); the old
   picture is `b4_tavern.png`.
2. **Frame rate (profiled in this window):** with kit v3 at art 2.0 the seed-7 street runs
   steadily at about 5.8 ms a frame (173 FPS) on PC, 582 draw calls. The 36 FPS and 120-144 ms
   frames measured earlier are a start-up transient (same with kit v1) lasting about 10-40 s.
   - Not rendering (render CPU ~1 ms, GPU 0.5-2.4 ms) and not shader compiles (pipeline monitors
     flat); headless runs show it too (25-34 ms a frame).
   - It is script time: `TIME_PROCESS` 36-145 ms in early frames, one-off 0.4-1.0 s spikes in
     frames 2-6 and at frame 27; first frame (load) ~20 s.
   - Not monsters, NPCs, doors, tile layers or the hero's `_process` alone (0-3 ms each).
     Earlier "Main disabled" tests were invalid (setting `process_mode` on Main left ~120 nodes
     processing).
   - Next: time `WorldMap._process`, `SettlementStreamer`, `Lights`, `MonsterSpawner`, `MapView`,
     `KitFxDriver`, deferred first-frame calls and `GridPathfinder.prof_build_usec` (NavGrid
     region builds are the prime suspect for the spikes). `LOADPROF=1` prints `_prof` marks for
     frames 1-3 only.
3. **Code duplication:** fixed in this window; `SettlementTown.city` takes the kind overrides
   (`kind_over`) and `WorldSites._make_town` calls it.
4. **Not verified this window:** the 3-hour `sim_house` housing soak (flip-flop check) for D4, and
   a house with a +x door seen in game (`verify_house_plot.png` with `--house=villa` shows only
   rooftops; try `--zoom=0.6` or another kind).
5. Faint seams, the stepped see-through edge and the L-corner draw case (from G8-G11) are still
   open.

## 4. Decisions for the owner (recommendation first)

1. **Turn kit v3 on in the shipped game** (`kit_version` 3) at `art_scale` 1.0 now, 2.0 once
   characters and ground are redone? Recommended: yes at 1.0 after the FPS profile (bug 2).
2. **A 2.0 props look** (`props_t1.png`, `props_market.png`, `props_tavern.png`): approve;
   then a native pass for fountain, cart and loom first.
3. **D4 saving up:** the hero waits (retrying every 120 s) when the cheapest plot its house fits
   costs at most 3000 g and its gold is at least price x 0.2 / patience. Patience is the product of
   traits: patient 1.5, thrifty 1.3, homebody 1.3, impatient 0.5, restless 0.6, spendthrift 0.8.
   Loners never wait; no time-out. Tunables in `data/city_plots.json` `save_up`.
4. **D4 doors:** the door goes on the +y or +x wall (the only drawn walls), whichever is nearer
   the street. On seed 7 the Keep fits only plots 88 and 128; houses that fit no plot go to the
   wilds.
5. **D1 kinds:** only extra cities get a kind; the home city stays as it was. Thresholds lowered
   to port_water 0.12, mining_rock 0.02, mining_hills 0.15 (seed 7: 5 market, 2 mining, 5 port).
   Port: 3 docks districts + warehouse, shipwright, fishmonger. Mining: 3 mine districts + smelter,
   assayer, storehouse. Market: square 28x22 (was 20x16), more inns, shops and guilds.
6. **D1 highways:** joined when within 1500 tiles and no third city is nearer both; 3 wide on a
   16-tile grid, site edge to site edge; the gate stretch is drawn when that city is laid out.
7. **B3:** a closed shop takes its awning in (there is no closed-awning piece); "closed" means
   `Interiors.is_locked`.
8. **B4:** taverns without chairs use standing places at the bar; stables keep the hayloft.

## 5. How to work on it

- Kit v3 contract: `docs/art/building_kit_v3.md`; art standard: `.claude/skills/create_art_assets/SKILL.md`
  section 0 ("A 2.0"); Garden District reference in `reference_art/cities/`.
- In-game shots with kit v3: set `kit_version` 3 and `art_scale` 2.0 temporarily, use the
  screenshot recipe in CLAUDE.md, take `build/screenshot.lock` when agents run in parallel, and
  always restore both switches and delete `override.cfg`.
- `tools/check.ps1` runs about 10 minutes (8 tests at once); run it in the background and grep.
- Agents run several Godot test runs at once on this PC; four agents at a time made each run
  crawl. Two at a time is the practical limit.
