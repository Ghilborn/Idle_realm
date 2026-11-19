> **Superseded 2026-11-19:** the owner dropped 45° buildings after the art test. Buildings stay axis-aligned with 4 facings. The new direction:
> (1) main streets are routed to maximize density: long axis-aligned runs, few bends, diagonal only where terrain forces it, choosing among candidate L/Z shapes by frontage score;
> (2) buildings along any remaining diagonal stretch step back and get porches facing out to the street to fill the wedges;
> (3) land value (section 3) still applies.
> The rest of this file is kept for reference only.

# Plan: 45° buildings, 0/45/90 main streets, land value (roadmap 14.3b)

Owner decisions (2026-11-19): buildings may sit at 45° (8 facings); main streets bend only at 0/45/90°; logic stays on the cell grid. Main-street frontage is prime (almost no bare ground); land value falls with distance, so bare mud is more likely deeper in blocks.

## 1. Data model
- Footprint = grid octagon: 8 integer bounds on x, y, x+y, x−y `{x0,x1,y0,y1,s0,s1,d0,d1}`. Covers rectangles, 45° rectangles, trapezoids, wedges. Keep `rect` as bounding box. Static helpers in `scripts/world/settlement/footprint.gd`: `cells`, `has`, `ring`, `inner`, `outline_polygon`, `visible_faces`, `grow(bound)`.
- Cells cut by a diagonal wall count as building (wall ring, BUILDING kind, blocked); art draws the straight diagonal through them. No sub-cell logic.
- Facing 0..7 = N, NE, E, SE, S, SW, W, NW (`DIR8`); old N/E/S/W = 0/2/4/6.
- Doors: add `door_step` (orthogonal unit vector). `door_front = door + door_step`, `inside = door − door_step`. Every step through a door is orthogonal.
- No new cell kinds. Optional per-building `front_style` ("straight" | "sawtooth").

## 2. Streets and lots
- `street_network.gd`: after A*, straighten main streets into octilinear segments (Douglas-Peucker, straight run + diagonal run per piece, min segment ~8 cells, turns 45/90 only); fall back to original cells where blocked. Rotated brush on diagonals for clean staircase edges. Store `streets[].segments` with direction.
- `lot_splitter.gd`: facing in 3 bits of frontage key (today `& 3` in `key_cell` breaks). Diagonal frontage cell = yard cell whose two orthogonal street-side neighbours are street. `try_place_diag` walks the staircase → octagon. `_stats` snaps to PI/4 when a block's main frontage is diagonal. Trapezoid corner buildings fill wedges at bends. `_grow_strip` = move one octagon bound if all new cells are free.

## 3. Land value
- `value` field: BFS distance through block cells from MAIN/PLAZA/GATE, `exp(−d/λ)`, blended with closeness to market. Tunables in `settlements.json` `"land_value": {lambda, market_weight, depth_by_value, gap_by_value, infill_skip_by_value}`.
- Frontage processed in value order. High value: gap 0, narrow deep lots, full growth, plug pass on any leftover main-frontage yard cell. Low value: limited depth, gaps more likely, infill skipped with chance 1−value. `_mud_leftovers` turns the rest to mud.

## 4. Interiors (`interior_layout.gd`)
- Floor mask with OUTSIDE; inner = `Footprint.inner`. BSP stays on axis lines; room = rect ∩ mask, reject fill < 50% or width < 2. Street door from `door`/`door_step`. Stairs only along orthogonal runs. 1×1 furniture may touch stepped walls; long pieces only on straight orthogonal walls.

## 5. Consumers
- `settlement_layout.gd`: `_add_building`, `_drop_unreachable`, `_mud_leftovers`, `_area`, `door_front`, `fits_footprint`, hitching posts.
- `settlement.gd`: carry octagon, facing8, `door_step`.
- `settlement_town.gd`: paint from mask, `door_side` from `door_step`, furnish from cell set, no corner-door shuffle for octagons.
- `settlement_streamer.gd`: anchor on the front-most mask cell (largest x+y).
- `building.gd`: placeholder draws extruded outline polygon, camera-facing faces only; x−y=c sides as sawtooth.
- `tools/map_settlement.gd`: mask cells, door tick, land-value overlay.

## 6. Order (one owner per file)
A `footprint.gd` + facing8 → B `street_network.gd` (parallel with A) → C `lot_splitter.gd` → D `settlement_layout.gd` + `settlements.json` → E `interior_layout.gd` + `map_interior.gd` (needs A) → F1 `settlement.gd`/`settlement_town.gd`/`settlement_streamer.gd` → F2 `building.gd`/`map_settlement.gd` → tuning.

## 6a. Art-test outcome (kit_diagonal.png)
- Screen-horizontal 45° fronts (wall/street along x+y=c, direction (1,−1)) read very well. Screen-vertical ones (direction (1,1)) don't: doors are edge-on and houses hide each other.
- Rule: main streets use 0°/90° and the (1,−1) diagonal only. The (1,1) heading becomes a 0/90 zigzag with stepped buildings. A projecting porch is the fallback where a door must face a (1,1) street.
- Furniture stays in 4 facings; in 45° rooms it stands free or against orthogonal walls (no extra art).
- 45° kit: about +225 sprites, +3–8 min render, +0.8–1.5 MB. The whole kit renders in about 15–25 min.

## 7. Tests and risks
- Tests: octagon cells/ring/inner (inner 4-connected); main segments 0/45/90, min length; no mask overlaps, `occupant` matches; door_step orthogonal, door_front reachable street, inside floor; ≥95% of main-frontage block cells built; mud share rises with distance band (0–4, 5–12, 13+); existing 300–450, ≤18% unbuilt, ≥80% coverage, min_footprint; interior checks on diagonal buildings; layout hash covers masks; build time in budget.
- Edge-on fronts: straight 45° walls with doors only on x+y=c frontage. On x−y=c frontage draw the stepped mask as a sawtooth of 1-cell orthogonal faces with the door on a +x/+y face (or a recessed porch notch). Art test `docs/mockups/art/kit_diagonal.png` decides the look.
- Draw order: anchor each building on its largest x+y cell. Snap failures: fall back to original path. Density: retune λ so ≥80% coverage still holds.
