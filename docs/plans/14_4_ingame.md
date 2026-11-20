# 14.4 in game: doors, night locks, per-room cut-away, stairs, furniture

The interior generator (`InteriorLayout`, pure data) is done; this wires its output into the game
for settlement buildings (`info.placeholder` with `sid`). Hero houses and old baked designs keep
their current interiors.

## What exists

- `SettlementTown` builds old-style building dicts (`rect, door, door_front, door_side, interior,
  inside, seats, stories, box_stories, open_at_night, level`), paints the wall ring BUILDING and the
  interior FLOOR, and still places old blocking props as indoor furniture. It never calls
  `InteriorLayout`.
- `InteriorLayout.generate({id, type, rect, door, facing, stories}, seed)` gives per floor: rooms
  (cells), doors (street + interior, on cell edges), stairs (`cells` bottom first, `dir`, `foot`,
  `landing`) and furniture (`cell`, `size`, `facing`, `blocks`). About 1.5 ms per building (castle
  up to ~35 ms). Its street door matches the town's `door` (checked on a whole city).
- Pathing: `GridPathfinder` uses AStarGrid2D on flat regions, its own edge-aware A* where
  `WorldGenerator.has_relief_in(region)`; walkers check `relief_allows` before every step.
  Tiles come from `WorldGenerator.tile_at`.
- Upper floors live off the map (`Upstairs`, portals at a corner of the interior); the hero
  teleports between floors.

## Plan

1. **`Interiors`** (new, `scripts/world/settlement/interiors.gd`, RefCounted, one per
   `WorldGenerator`): the runtime side of interiors.
   - `layout_of(b)`: static, cached, deterministic (`InteriorLayout.generate` from the building dict;
     stories = max(stories, box_stories)).
   - `activate(b)` (when a building is streamed in): floor-0 overrides — tile per interior cell
     (FLOOR, or BUILDING under blocking furniture), closed edges (room walls except at doors, the
     sides of the stair flight), stair lift per flight cell, the building's doors. Cells the old
     game logic needs (the cell inside the door, tavern seats, NPC spots) stay walkable.
   - `register(b)`: lockable street doors (`open_at_night` false). At night the step from
     `door_front` into the door is closed (one way: whoever is inside can still leave), and
     `locked_goal(from, to)` makes `find_path` refuse a goal inside a locked building from outside
     (a building has one street door, so locks never matter to other paths: no city-wide edge
     search at night).
   - `set_night(bool)` (the streamer sets it from `Npc.phase`), `is_locked(b)`.
   - `edge_open(a, b)`, `wall_mask(cell)`, `has_edges_in(rect)`, `tile_override(cell)`, `lift_at`.
   - `room_at(cell)` for the cut-away; door occupancy from the walkers each frame.
2. **WorldGenerator** (small hooks): `interiors` member; `tile_at` asks `tile_override` first;
   `relief_allows` asks `edge_open`; `has_relief_in` also true where interiors have closed edges
   (so the edge-aware search runs there); `surface_level` adds the stair lift.
3. **GridPathfinder**: `_edge_search` passes a per-cell closed-edge mask to `_search`; orthogonal
   steps check it, diagonals need all four edges round the corner open.
4. **Doors**: `DoorState` (RefCounted: open amount, close delay, lock) + `DoorNode` (Node2D,
   `step(delta)`), one per floor-0 door, children of the Building holder (Y-sorted). Street doors on
   the visible walls draw on the front part. A locked door stays shut unless someone inside walks
   out.
5. **Stairs**: the flight is walkable ground-floor cells, lifted step by step (Walker lift through
   `surface_level`), entered only from the foot (closed side edges via `can_step`/`relief_allows`).
   The top step is the portal to the upper floor (`Upstairs.stairs`), arriving at the layout's
   landing; going down arrives on the top step. Height-level connector bytes were not used: a storey
   (84 px) is not a whole number of levels (32 px), the cap is level 3 (buildings stand on raised
   ground already), and relief bytes are cached per block. The upper floor stays in the off-map
   space, so it is drawn only when the hero is on it.
6. **Per-room cut-away + furniture**: when the hero is inside, the holder adds an `InteriorView`
   (Y-sorted): furniture boxes per cell (height/colour by tag, a mark on the facing side), room
   wall segments, the stair flight. Wall segments (outer front walls and room walls) in front of the
   hero's room are cut to stubs; the rest stand one storey high (no upper floor, no roof). Old
   indoor props are not streamed for buildings with a layout.
7. **Brain**: banking, town-run stops, crafting and training skip locked buildings.
8. **Tests**: door open/close/lock schedule, no path through a locked door (and out is fine),
   stairs reachable and lifted, room walls block, cut-away state per room.

## Done (in game)

All of the above; tests `--only="interiors in game"`. Dev start `--start=stairs` (half way up the
nearest flight). Screenshots: docs/mockups/city_ingame/interior_cutaway_*.png.

Known gaps: village townsfolk spots are not kept walkable (only the home city's are); residents
coming home after nightfall find their door locked (most are in by evening); the upper floor is the
old plain room (no layout rooms or furniture up there yet); multi-cell furniture is drawn per cell.

## Needed in the off-limits files (later)

- `settlement_town.gd`: furnish from `InteriorLayout` (seats, NPC spots, workstations) instead of
  the old FURNITURE lists, so walk data and pictures agree without the override layer; set
  `stories` from the layout; give `building_at`/`interior` the layout's rooms.
