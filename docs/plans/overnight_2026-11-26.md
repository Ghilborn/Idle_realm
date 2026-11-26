# Overnight work, 2026-11-26 (owner asleep; decisions for the morning at the end)

Branch `open-cities`. Owner asked (2026-11-25 night):
1. A hero who can't get back to its corpse after 3 tries goes to pray at the temple to get it back.
2. Fix the long way-round search (GridPathfinder.coarse_waypoint: up to 54 s per call, a game freeze).
3. Market squares; non-trade / unimportant townsfolk hang out there by day and in the tavern at night.
4. Then the rest of the town overhaul plan (docs/plans/open_cities.md) as far as usage allows.
Pause every agent at a safe point at ~95% of the 5-hour window; resume when it refills.

## Agents (one owner per file)

| Agent | Task | Owns |
|---|---|---|
| corpse | 1 | `scripts/hero/brain.gd`, `scripts/hero/hero.gd` (corpse/temple parts only), `data/log.json`, `data/combat.json`, corpse tests |
| pathing | 2 | `scripts/world/grid_pathfinder.gd`, `tools/prof_coarse.gd`, its tests (asks the coordinator before touching hero.gd) |
| squares | 3 | `settlement_layout.gd`, `settlement_town.gd`, `townsfolk_schedule.gd`, `npc.gd`, `data/settlements.json`, `data/settlement/{roles,townsfolk}.json`, square tests |
| shapes | 4: task 8 | `building_shape.gd`, `interior_layout.gd`, `building_kit.gd`, `data/roof_ok.json`, shape tests |

Art add-ons (turret, octagon bay, water gates, bushes) need owner approval at tier 1: only cheap stills for
the morning, if usage allows.

## Defaults chosen (owner to confirm)

- Temple prayer: the corpse's items and gold come back at the temple (a donation of 10% of the gold, at least 0);
  the corpse is gone. Only after 3 retreats (Brain.CORPSE_GIVE_UP), not instead of walking back.
- Squares (owner correction): NO new squares; market stalls added to the existing market square.
  "Non-trade" = townsfolk with no shift or role (idlers, spare homes' residents, children).
- Night = the game's Night phase; the tavern is the one tavern (services `rest`); if it is full or locked they go home.

## Status

(updated by the coordinator)
- Started ~22:50 local (2026-11-25): agents corpse a14bb96fdb08ba6ee, pathing adb4b32e4ceb63a11, squares a6eed49c6092e2b76,
  shapes a3f62f344b239d95a (Sonnet, background). Pause message: "pause at a safe point, write docs/plans/handoff_<area>.md".
- Coordinator: check usage at each agent report and every ~20 min (cron); full check.ps1 + commit per finished task.
- Task 1 (corpse) done ~23:20: `Brain.Act.PRAY` after 3 retreats, temple via service `pray`, 10% donation; orders keep the prayer trip. Tests `corpse`, `order` pass. Commit waits for the shared full check.
- Task 8 (shapes) code written: Z, plus, offset wings (layout 5 only, `SHAPE_WEIGHTS` in building_shape.gd); roof table rebuild running (build/roof_ok_w.log). Not yet tested in cities. Plus needs `_make_shapes` in settlement_layout.gd to pass `Vector2i(b.door)` as the 5th arg of `BuildingShape.make`; the agent's edit there was refused, so it is left for the owner to OK (until then no plus shapes; Z and offset appear).
- Task 3 (market) done: stalls 5 -> 8 on the existing market square (`_place_stalls` tries quarter angles), `gather_spots()` on the market paving, idle residents stand there by day (85%) and take a tavern seat / standing spot at night (90%), else home; tunables `squares` in roles.json; tests `squares` (3). Only the 6 `residents` idle (townsfolk.json); no bench art, idlers stand. Decision for owner: raise `residents`? bench/sitting art?
- Committed 017e3b0 (tasks 1-3 + shapes; full check passed except the coarse timing test, which ran cold: it now lays out the city ground first, as the game has it) and 4abd137 (roof_ok.json for the new shapes).
- Seed 2 sim (scouting:dungeons, 1 h): hero never gets past ~(-82,33) toward its explore goal (-226,248); every step ~100 ms, spikes 1.5-3 s. Same with the old pathfinder (which also froze 48 s once), so not caused by tonight. Agent far_explore a36f99145b525ae3c started ~06:10Z on it (hero.gd, brain.gd, grid_pathfinder.gd).
- far_explore fixed (hero.gd): a gate whose coarse way leads back inside is noted as a dead end and not chosen again; once a coarse route is used, no straight hops. Seed 2 hero now travels ~1000 tiles out (12 kills) instead of looping at the west gate. Seed 7 flip-flops unchanged vs before (short Explore<->Hunting / water ones). Full check passed (247 tests).
- Open: chunk generation in `world.on_hero_moved` still costs 3-6 s once in a while far out (seed 2), ~100 ms often; not pathing.
- stream agent a5d6e6081fc873db1 started ~07:20Z on the world_map.gd on_hero_moved freezes.
- stream fix: most multi-second sim steps were the sim not mirroring main.gd (defer_draws, threaded GroundBlend, prelink); real fixes: GroundBlend decodes the terrain atlas once and warms one kind a frame (`prewarm_step`), `Waystones.near` 9 grid points not 25. prof_frames seed 7 unchanged (median 16.7, p99 ~27, max ~130 ms, before and after). Full check: 248 passed, 1 timing flake (settlement interiors 2.56 vs 2.5 ms under 8 parallel; passes alone).
- Open for owner: a jump/teleport to far unprepared ground still costs up to 6 s (`Roads._ensure` cold); fix would be `roads.warm_around(dest)` behind a fade in hero.gd.

## Morning: decisions for the owner

Commits: 017e3b0 (temple prayer, way-round search, market stalls + idlers, Z/plus/offset shapes), 4abd137 (roof table),
2190da3 (hero no longer loops at a dead-end gate, seed 2), 6d88859 (streaming freezes far out). Nothing merged or pushed.

1. Temple prayer: items and gold back for a 10% donation after 3 retreats. OK?
2. Plus-shaped buildings: need `Vector2i(b.door)` passed as the 5th arg of `BuildingShape.make` in `settlement_layout.gd` `_make_shapes`
   (the shapes agent's edit was refused, so it is left for you). Until then only Z and offset appear.
3. Idle townsfolk: only the 6 `residents` (townsfolk.json) idle at the market / tavern. Raise it (eats the ~60 cap)?
4. Sitting art (benches, tavern seats people sit on): idlers stand for now. Make it (art ladder, tier 1 first)?
5. Teleport / jump to far unprepared ground still freezes up to 6 s (cold `Roads._ensure`). Warm the roads behind a fade?
6. Play-test v0.51.0 + tonight's work; then merge open-cities into voxel-hero-redesign?

Not done: art add-ons (turret, octagon bay, water gates, bushes) need your tier-1 approval; flip-flop sweep on more seeds.

## Owner answers (2026-11-26 morning)

1. Temple prayer keeps 100% of the corpse's gold (`temple_donation_fraction` 1.0). 2. Plus shape: leave it. 3. 6 idlers: fine for now.
4. Idlers wander the square and browse stalls (done: browse spots in front of stalls, `browse_*` in roles.json `squares`).
5. Far jumps (done: no black screen. `JumpWarmer` prepares likely jump goals in the background (roads, cities, walk fields on workers, chunk data, monster sheets on a worker); a waystone step or Teleport is a 0.5 s cast (`data/spells.json` `jump_cast_seconds`, `waystone_cast_seconds`) with the hero channelling while any rest is made ready, then the ground round the arrival draws in over the next frames (`WorldMap.defer_next_update`). A cold far goal still holds the hero channelling until ready.)
6. Merge open-cities and voxel-hero-redesign into main.
