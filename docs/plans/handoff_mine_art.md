# Handoff: mine art (wall pieces), state 2026-12-02 evening

Done (worktree `.claude/worktrees/mine_redesign`, nothing committed):
- Dual-grid wall pieces `tools/blender/mine_walls.py` (pieces/assemble/floor/overlays), `scripts/world/mine_walls.gd`, floor source in `terrain_art.gd`, `data/mine_walls.json`, test `tests/test_mine_walls.gd` (registered). Smooth-rock sheet at `assets/rendered/mine/` is the OLD material (owner rejected: "hair/strips"). Key bug fixed: Blender y = - game y (mirror_y).
- Owner picked VOXEL rock at 1/32 u, organic form (variant b, columnar). Mock-ups: `tools/blender/mine_rock32.py` (`rock32`, `b2`, buttress modes), outputs in `build/mockups/mine_v2/rock32_*.png`.
- Plan for game: buttresses = separate seeded Y-sorted sprites (pool ~12), not baked in the P=2 corner pieces.
Open: re-render wall sheet with the voxel material (per-cube tint, whole-cube fade, thin black cap), round-2 items (black triangles at rim/floor = suspect fog tiles over ore cells; dim faces inside black rock), floor at 1/32, hero-behind-wall frame, a fast check.ps1 run (last one never reported).
Next command: `set KIT_ART_SCALE=1.4286; blender -b --python tools/blender/mine_rock32.py -- buttresses <out.png>`.
