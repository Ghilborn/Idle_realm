# 14.11 in game: settlement buildings and walls from the modular kit

The kit is rendered (`assets/rendered/buildings/<sheet>.png` + `<sheet>.json`, spec
`docs/art/building_kit.md`). This draws settlement buildings (`info.placeholder`) and the city
fortifications (`WallBlock`) with it. Hero houses and old baked designs keep their own drawing.

## Mapping a building to pieces (`BuildingKit`, RefCounted, `scripts/world/building_kit.gd`)

`BuildingKit.assemble(b, view) -> Array[Dictionary]`: pure logic. Each piece is
`{sheet, id, u, v, z, part, order, role, cell, dir}`, where `u, v` are map coordinates with cell
centres at whole numbers, `z` is in screen px above the building's ground, and `part` is "back"
or "front".

- **Material set** from `data/building_kit.json`: by `district:type`, then type, then district
  (slums -> slum, garden -> wealthy, castle -> castle, guild halls / temple / hospital -> civic,
  the rest common). Barns and shacks use the slum set (plank + thatch).
- **Walls** stand on the rect's outline, like the placeholder boxes (the ring cells stay inside,
  as floor). The near walls are the +y edge (kit facing L) and the +x edge (facing R). There is one
  edge piece per cell per storey, with `box_stories` storeys at +84 px. On the ground storey the
  street door cell gets `wall_door_closed/open`. A common-set shop puts `shop_open` on both sides of
  its door. Windows go on every other cell, chosen by a hash of the building's sid, never at the
  wall ends. Every other cell is `wall_plain` or `wall_plain2`. Upper storeys get windows on the
  other cells; the wealthy set uses `upper_*`.
- **Vertices**: a `post_outer` goes on the 3 visible corners per storey. The castle set has crenels
  along the near wall tops, with a `crenel_corner`.
- **Roof**: the ridge runs along the longer side; on a square plan it points at the door's street.
  The span (the side across the ridge) is split into parallel rows, each with a span the set has
  (2-4, or 3-5 for civic/castle), using as few rows as possible, balanced. Each row has one slice
  per cell: `far`, then `mid`, then `near`. With the wealthy and civic sets, half of the buildings
  (by hash) get hip ends instead of gables when the row is at least as long as the span. The roof is
  anchored at the cross-centre of its row, at wall-top z.
- **Extras**: one chimney on houses (by hash) for the slum, common and wealthy sets. A trade sign
  (`sign_<trade>`) goes beside a door on a visible wall.
- **Fallback**: if any piece id is missing from the index, or a page fails to load, the building
  draws its old placeholder box (`Building._kit` is false).

## Sorting and anchors

Nothing changes in how nodes Y-sort. The holder sits at the front-most cell, the back part at
`rect.position`, the front part at the anchor. Pieces are drawn inside the part with
`draw_texture_rect_region` at `_p(u - anchor.x, v - anchor.y, z) - piece.anchor`, rounded to
whole pixels. Within a part, pieces are painted in `order`:
- walls by storey, then depth (u + v);
- posts just after the walls they cap;
- roof rows from back to front, each from far to near;
- then crenels, the chimney and the sign.

## Cut-away

`view.mode` is one of:
- `full`: near walls, posts and roof in the front part. The back part has only the shadow.
- `occluded` (in front of the hero's building, `Building._occludes`): every near and far edge is a
  `stub_*` piece (`stub_door` at doors). No posts, roof or upper storeys.
- `inside` (the hero is in this building): the back part draws the far walls as `interior_*`
  faces, one storey. In the front part each near-wall cell is a `stub_*` where
  `view.cut(cell, dir)` is true (the per-room `Building.wall_cut`, now
  `BuildingKit.cut_for_room`) and the full ground-storey piece elsewhere. No roof, no upper
  storeys, no posts. Without a layout, every near cell is a stub.

Doors: on a kit building the street door's leaf is part of the wall piece (open or closed, from
the `DoorNode`'s state). `door_leaf_height` returns 0 for it, so the DoorNode draws nothing. Room
doors inside keep the DoorNode leaf.

## Draw cost

There are still two parts per building, each one `_draw` call with no node per piece. A 7x6,
2-storey house is about 26 wall + 6 post + 14 roof = 46 textured rects. They come from 2-3
pages, so they batch into a few draw calls per building. Pieces are assembled only when a part
redraws (hero room change, door swing, cut). Pages are loaded once (static cache), and the index
JSON is parsed once. Walls are one rect per cell (towers 3-4).

## Fortifications (`WallBlock`)

The streamer passes a neighbour mask (`nb`: wall, tower, gate or water gate cells at
+x/-x/+y/-y) and which visible faces look out of the town (`out_l`, `out_r`):
- a run along x gets `<town|castle>_wall_<outer|inner>_<plain|loop>_L`;
- a run along y gets the `_R` piece;
- cells with both gets `_wall_corner`;
- towers get `<n>_tower_base/mid/top` (2x2 town, 3x3 castle pieces, by size), and gatehouses get
  one extra mid storey;
- water gates keep the placeholder.
