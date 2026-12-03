# Hand-off: mines and caves on MineLayout (branch feat/mine-redesign, nothing committed)

## Done
- `MineLayout` (scripts/world/mine_layout.gd, data/mine_layout.json):
  - entry on the west edge, decline on the NORTH edge in the canonical frame; orientation is identity or (square levels) transpose, so both open into back walls (-x / -y). `entry_dir` is +x or +y, `decline_dir` is -x or -y.
  - smelter level 1 only, no campfires. Wall torches `{cell (rock), face}`, back faces first, spacing `torch_spacing`. Timbers `{cell, along, dir}` on floor against rock.
  - pillars 1-2 cells from a wall (never cut the level: `_cuts_level`), plus rare groups of 2-4 on open floor (`pillar_group_chance`, `pillar_group_size`). `crystals` {cell: "crystal"} in rock only (`crystal_veins`, `crystal_length`). No ore or crystal on floor.
- `Dungeons` (dungeons.gd): types cave and mine use `_generate_mine` (layout key `organic: true`); `uses_mine_layout`, `level_if_ready` (async), `prewarm` (worker via ThreadJobs, `static async_prewarm` set in main.gd, cleared in `_exit_tree`), `safe_cell` (old-save relocation). Chests in open caverns, miners at `miner_spots`. tile_at: crystals count as ROCK.
- poi_manager `_mine_props`: tunnel_mouth (level 1 `up`), decline (`down`, and `up` on levels >1), timber, wall_torch, rails, crystal. prop_art has placeholder drawings (tunnel_mouth, decline, timber, rails, crystal).
- brain.gd / orders.gd plan entrances with `level_if_ready` (distance check first). main.gd: `--start=mine:N` / `cave:N`.
- save_game.gd: VERSION 7, step 6->7 sets `migrated_from` on hero/world; restore drops opened chests of old caves/mines and moves a hero standing in rock to `safe_cell`.
- Tests: tests/test_mines.gd (layout_rules, in_game, old_save_relocates) registered in run_tests.gd; travel test prefers a mine/cave.

## State / left
- First fast check (before the owner's torch/crystal/campfire update) was still running at write time; re-run it.
- After the update only `--only="mines: layout"` was re-run (passes). Re-run `--only="mines:"` and `--only="dungeons: levels"` and the full fast check.
- Not yet done: measure the worst hitch (expect: `MineLayout.generate` ~120 ms on a worker; main-thread conversion small, unmeasured); `--start=mine:2` visual check; docs/design.md and CLAUDE.md wording about stairs in caves/mines; tools/map_mine.gd still preloads the class (fine).

## Next step
`powershell -ExecutionPolicy Bypass -File tools/check.ps1 > log 2>&1` (background), then grep FAIL.

## Numbers
- Layout ~120 ms/level; in-game test 114 s mostly world generation; layout_rules 6 s.

## Update 11:46
- Fast check (before the owner's torch/crystal update): 260 passed, 1 failed (hard-coded `before_v6` backup path in tests/test_saves_v4.gd, fixed to before_v7, passes). After the update these pass: mines (layout, in game, old save), dungeons levels, hero travel. Full fast check still to re-run once.
- Worst `MineLayout.generate` 171 ms (worker thread when `Dungeons.async_prewarm`); main-thread part not timed.
