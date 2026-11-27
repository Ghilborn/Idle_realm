# Claude hand-off, 2026-11-26

Coordinator session (open cities / overnight work). Branch `open-cities`, repo A:\IdleRealm. Nothing pushed (no remote).

## Branch state

- `open-cities` = `main` = **195eb62** (fast-forwarded). Full check passed: 255/255 tests, boot clean.
- 195eb62 fixed the merged check's crashes: one test process kept every hero look it built (the merge
  added the off-hand to the look key), peaking at 2.4 GB; 8 parallel processes ran out of RAM.
  `HeroSprites.clear_caches()` now runs after each test (peak 1.7 GB). The game itself is unchanged.
- `voxel-hero-redesign` and `weapons_refining` are fully contained in main.
- Working tree: only unrelated local changes (assets/rendered/layers/clothes.*, male_head1.*, tests/test_times.txt)
  and untracked owner/other-session files (reference_art/, tools/blender/hero_*, .agents/, ...). Leave them.

## Done today (all on open-cities; details in docs/plans/overnight_2026-11-26.md)

- Corpse: after 3 retreats the hero prays at the temple; temple keeps 100% of the corpse's gold (owner).
- Way-round search (GridPathfinder.coarse_waypoint) 51 s -> ~75 ms; seed-2 hero no longer loops at a dead-end gate.
- Market: 8 stalls on the existing square; idle residents browse stalls by day, tavern at night.
- Shapes Z / offset (plus needs a door arg in settlement_layout.gd `_make_shapes`; owner: leave it). roof_ok.json rebuilt.
- Streaming: terrain atlas decoded once for fringes, fewer waystone lookups, sim mirrors main.gd.
- Teleports (22650f0): no screen fade (owner); 0.5 s cast (`data/spells.json` jump_cast_seconds, waystone_cast_seconds);
  `JumpWarmer` (scripts/world/jump_warmer.gd) warms likely targets in the background; the hero jumps only to warm
  targets. Monster sheets and mountain meshes build on workers.
- Deaths (22650f0): `DeathFade` (scripts/ui/death_fade.gd): fade to black with "You died", respawn prepared behind it,
  fade in (data/log.json `ui.death_*`). Not yet seen in the running game.

## Known risks / not verified

- Teleport, death screen and browsing idlers not play-tested in the window.
- A cold respawn spot can hold the black screen up to 30 s; a player-ordered cold jump would channel (no UI for it yet).
- Background warm-up measured only on a loaded machine (median 18.5 ms, p99 ~56 ms); re-measure quiet:
  `Godot --path . --resolution 720x1280 --script res://tools/prof_frames.gd -- --seed=7 --secs=40`, `tools/prof_jump.gd`.
- Timing tests near their limits under 8-way parallel load: "settlement interiors ... fast" (2.5 ms), "settlement layout"
  (6.5 s). They pass alone.
- At-exit Thread/RID leak warning in multi-test runs, not traced; test processes end with ~30 worker jobs
  still going (warm-up jobs), joined at exit.
- `HeroSprites._cache` (build_cached) is unbounded in the game too; fine for one hero + townsfolk, watch it.
- Other sessions run Godot / Blender on this machine; don't kill their processes. Check `tasklist` before timing runs.
