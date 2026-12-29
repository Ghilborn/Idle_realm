class_name InteriorView
extends Node2D
## What is drawn inside a settlement building (roadmap 14.4, B4): one floor's furniture from the
## kit's `furniture` sheet (BuildingKit: per-sheet scale and anchor, kit v3 glow always on indoors,
## ground shadow sprites, animated fire for hearths, forges, ovens and smelters), the thin
## room walls and the stair flight (placeholder boxes: the kit has no pieces for them).
##
## The ground floor's view is a Y-sorted child of the Building holder, made while the hero is in the
## building ("inside") or while the building stands cut away in front of the hero's ("occluded":
## every room wall a stub). An upper floor's view is a child of the WorldMap in the floor's own
## space (Upstairs), made the first time someone goes up (WorldMap.ensure_upstairs).
##
## Layering: like a kit Building part (Building._draw_kit), every sprite is cut into screen columns
## and each column goes to the Y-sorted slab (Building.KitSlab) of its depth: the front-most point
## of the piece's ground box in that column, so a walker is drawn in front of a piece where it
## stands nearer the camera than the piece in its own column, and behind it elsewhere. Seats sort
## just behind the cell they stand on, so whoever sits there is drawn on them.
##
## A layout piece's cells need not match its sprite's footprint (`cells` in the sheet): a run along
## a wall longer than the sprite repeats it (bar counters, shelves), a sprite that fits only turned
## a quarter is turned (a table along the other axis), and a sprite longer than its piece is drawn
## smaller (min_scale in data/settlement/furniture.json "drawing"). A piece without a sprite falls
## back to a placeholder box (missing_ids lists them; the B4 test wants none).

const HALF_W := 32.0
const HALF_H := 16.0
const WALL_T := 0.12  # room wall thickness, in cells
const STRIP := 4.0  # width of the screen columns sprites are cut into (as Building.STRIP)
const SORT_BIAS := 0.02
const FURNITURE_SHEET := "furniture"
const DIR_NAMES: Array[String] = ["N", "E", "S", "W"]
const DIRS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
## The sprite's along axis (+X as built, front toward -Y) on the map for each facing N E S W: pieces
## are built facing S and turned a quarter counter-clockwise for E, N, W (tools/blender/kit2_families.py).
const ALONG: Array[Vector2] = [Vector2(-1, 0), Vector2(0, -1), Vector2(1, 0), Vector2(0, 1)]

## Height (px) and colour of each furniture tag (placeholder boxes, when the kit has no sprite).
const LOOK := {
	"carpet": [2.0, Color("8a3a34")], "banner": [2.0, Color("6a2f5a")], "ring": [3.0, Color("a08a60")],
	"bed": [16.0, Color("7d5a8c")], "bunk": [30.0, Color("6c5a46")], "sickbed": [16.0, Color("d8d4c8")],
	"chair": [18.0, Color("8a6440")], "counter": [32.0, Color("7a5434")], "bar_counter": [34.0, Color("6a4428")],
	"shelf": [56.0, Color("7a5638")], "bookshelf": [62.0, Color("5e4030")], "hearth": [34.0, Color("6e6a66")],
	"forge": [38.0, Color("5a4e4a")],
}
const TABLE := [24.0, Color("9a7048")]

var building: Building  # the holder (ground floor), or null (an upper floor: a child of the WorldMap)
var info: Dictionary  # the building's dict
var entry: Dictionary  # its Interiors activation entry
var floor_i := 0
var mode := "inside"  # "inside" or "occluded" (ground floor only)
var _world: WorldMap
var _origin := Vector2.ZERO  # this node's position of map cell (0, 0) of the ground plan on this floor
var _lift := 0.0
var _slabs: Dictionary = {}  # row -> Building.KitSlab
var _ground: Building.KitFx
var _floor: FloorTiles
var floor_kind := ""  # the kit v4 floor drawn ("planks", "tiles"), "" for the old ground tile (tests)
var _fires: Array[FireFx] = []
var missing_ids: Array[String] = []  # furniture ids the sheet does not have (drawn as boxes)
var drawn_ids: Array[String] = []  # every sprite id drawn (tests)


## An animated flame (6 frames of fire_small_k / fire_big_k) with its additive glow.
class FireFx:
	extends Node2D
	var size := "small"
	var at := Vector2.ZERO  # the flame's anchor, in this node's coordinates
	var scale_k := 1.0
	var fps := 9.0
	var _t := 0.0
	var _frame := 0
	var _glow: Node2D
	static var _add_mat: CanvasItemMaterial

	func _ready() -> void:
		_t = randf() * 6.0
		if _add_mat == null:
			_add_mat = CanvasItemMaterial.new()
			_add_mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
			_add_mat.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
		_glow = Node2D.new()
		_glow.material = _add_mat
		_glow.draw.connect(_draw_glow)
		add_child(_glow)

	func _process(delta: float) -> void:
		_t += delta * fps
		var f := int(_t) % 6
		if f != _frame:
			_frame = f
			queue_redraw()
			_glow.queue_redraw()

	func frame_id() -> String:
		return "fire_%s_%d" % [size, _frame]

	func _item(sheet_name: String, id: String) -> Array:
		var m: Dictionary = BuildingKit.sheet(sheet_name).get(id, {})
		var tex := BuildingKit.page(m) if not m.is_empty() else null
		if tex == null:
			return []
		var d := BuildingKit.dest_rect(m, at)
		return [tex, Rect2(at + (d.position - at) * scale_k, d.size * scale_k), BuildingKit.src_rect(m)]

	func _draw() -> void:
		var it := _item(FURNITURE_SHEET, frame_id())
		if not it.is_empty():
			draw_texture_rect_region(it[0], it[1], it[2])

	func _draw_glow() -> void:
		var it := _item(FURNITURE_SHEET + "_glow", frame_id() + "_glow")
		if not it.is_empty():
			_glow.draw_texture_rect_region(it[0], it[1], it[2])


## A placeholder shape: polygons in this bit's own coordinates.
class Bit:
	extends Node2D
	var polys: Array = []  # [PackedVector2Array, Color]
	var lines: Array = []  # [PackedVector2Array, Color]

	func _draw() -> void:
		for p: Array in polys:
			draw_colored_polygon(p[0], p[1])
		for l: Array in lines:
			draw_polyline(l[0], l[1], 1.0)


## The ground floor of `b` (holder) in `view_mode` "inside" or "occluded".
func setup(world: WorldMap, b: Building, e: Dictionary, view_mode: String = "inside") -> void:
	building = b
	mode = view_mode
	_setup(world, b.info, e, 0)


## Floor `f` (>= 1) of the building `b_info` (activation entry `e`): a child of the WorldMap.
func setup_floor(world: WorldMap, b_info: Dictionary, e: Dictionary, f: int) -> void:
	building = null
	mode = "inside"
	_setup(world, b_info, e, f)


func _setup(world: WorldMap, b_info: Dictionary, e: Dictionary, f: int) -> void:
	_world = world
	info = b_info
	entry = e
	floor_i = f
	name = "Interior" if f == 0 else "Interior%d" % f
	y_sort_enabled = true
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS  # (2x voxel art, drawn at half size)
	var base := building.position if building != null else Vector2.ZERO
	_origin = world.map_to_local(Upstairs.on_floor(Vector2i.ZERO, f)) - base
	_lift = Heights.level_px() * int(info.get("level", 0))
	rebuild()


static func drawing() -> Dictionary:
	return InteriorLayout.rules().get("drawing", {})


## This floor of the layout ({} if the layout has no such floor).
func floor_data() -> Dictionary:
	var floors: Array = entry["layout"]["floors"]
	return floors[floor_i] if floor_i < floors.size() else {}


## Makes every piece again (the hero moved to another room: the cut changes).
func rebuild() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	_slabs.clear()
	_fires.clear()
	_ground = null
	_floor = null
	floor_kind = ""
	missing_ids.clear()
	drawn_ids.clear()
	var fl := floor_data()
	if fl.is_empty():
		return
	var soft: Dictionary = entry.get("soft", {}) if floor_i == 0 else {}
	var rows := {}  # slab row -> [pieces, glow, shadows]
	var ground_items: Array = []
	for p: Dictionary in fl["furniture"]:
		if soft.has(int(p["id"])):
			continue  # walked through (it covers a spot the game sends someone to): not drawn
		_piece(p, rows, ground_items)
	var kit_stairs := floor_i == 0 and _flight_kit(entry.get("flight", {}), rows)
	_sync_slabs(rows)
	_floor_tiles(fl)
	if not ground_items.is_empty():
		_ground = Building.KitFx.new()
		_ground.name = "GroundShadows"
		_ground.setup("ground")
		add_child(_ground)
		_ground.set_items(ground_items, false)
	# (room walls are not drawn: bare grey slabs on the floor, owner 2026-12-07; _walls kept for later)
	if floor_i == 0:
		if not kit_stairs:
			_flight(entry.get("flight", {}))
	else:
		_opening(fl)


## World map point on this floor (ground-plan map units, cell centres at whole numbers) to this
## node's pixels.
func _w(u: float, v: float, z: float) -> Vector2:
	return _origin + Vector2((u - v) * HALF_W, (u + v) * HALF_H - z - _lift)


# --- kit furniture -------------------------------------------------------------------------------

## The sheet id of `tag` facing `f` (index into DIR_NAMES), or "" when the sheet has neither it nor a
## stand-in (a symmetric piece has one id; the carpet has S and E only and reads the same turned round).
static func sprite_id(tag_in: String, f: int) -> String:
	var sh := BuildingKit.sheet(FURNITURE_SHEET)
	var tag := String(((drawing().get("sprite_alias", {}) as Dictionary)).get(tag_in, tag_in))  # (taproom_chair is drawn as a chair)
	var id := "%s_%s" % [tag, DIR_NAMES[f]]
	if sh.has(id):
		return id
	if sh.has(tag):
		return tag
	var opp := "%s_%s" % [tag, DIR_NAMES[(f + 2) % 4]]
	return opp if sh.has(opp) else ""


## How layout piece `p` is drawn: [{id, at (map u, v of the sprite anchor), scale, fire}] (copies
## along its run), or [] when the sheet has no sprite for it.
## How far the anvil is drawn from its cell: locked to the forge it stands at (the forge art is drawn back into its
## wall, so the anvil moves back with it, owner 2026-12-07), and a little south-west of a forge on a SE or NW wall.
static func anvil_shift(p: Dictionary) -> Vector2:
	var hf := -1  # (no sprite offsets for now: they made the smith float)
	var v := Vector2.ZERO
	if hf >= 0:
		v -= Vector2(DIRS[hf]) * 0.7
		if hf % 2 == 1:
			v += Vector2(0.0, 0.4)
	return v


static func placements(p: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var tag := String(p["tag"])
	var r := Rect2i(p["cell"], p["size"])
	var f := maxi(0, DIR_NAMES.find(String(p["facing"])))
	var along := r.size.x if f % 2 == 0 else r.size.y
	var depth := r.size.y if f % 2 == 0 else r.size.x
	var id := sprite_id(tag, f)
	if id == "":
		return out
	var m: Dictionary = BuildingKit.sheet(FURNITURE_SHEET)[id]
	var cells: Array = m.get("cells", [1, 1])
	var ca := int(cells[0])
	var cd := int(cells[1])
	if ca != cd and (ca > along or cd > depth) and cd <= along and ca <= depth:
		# Fits only turned a quarter (a table set the other way round): turn it.
		for t: int in [(f + 1) % 4, (f + 3) % 4]:
			var tid := sprite_id(tag, t)
			if tid != "":
				f = t
				id = tid
				var tmp := along
				along = depth
				depth = tmp
				break
	var s := 1.0
	var over: bool = bool(m.get("back_over", false)) and cd > depth and ca <= along  # (deeper than its footprint: the back stands in the wall)
	if (ca > along or cd > depth) and not over:
		s = maxf(float(drawing().get("min_scale", 0.62)), minf(float(along) / ca, float(depth) / cd))
	var n := maxi(1, floori(float(along) / ca)) if s >= 1.0 else 1
	var av: Vector2 = ALONG[f]  # the sprite's +X (built frame) on the map
	var fv := Vector2(DIRS[f])
	# The corner of the piece's rect at its along-min edge and its back edge.
	var lo := Vector2(r.position) - Vector2(0.5, 0.5)
	var hi := Vector2(r.end) - Vector2(0.5, 0.5)
	var p0 := Vector2(0, 0)
	for k in 2:
		var dvec: Vector2 = av if absf(av[k]) > 0.0 else fv
		p0[k] = lo[k] if dvec[k] > 0.0 else hi[k]
	var place := String((InteriorLayout.rules().get("pieces", {}).get(tag, {}) as Dictionary).get("place", "wall"))
	var back := (depth - cd * s) * 0.5 if place == "centre" else 0.0
	var fire := String(m.get("fire", ""))
	for k in n:
		var a := (along - ca * s) * 0.5 if n == 1 else float(k) * float(along - ca) / float(n - 1)
		var at := p0 + av * (a + 0.5 * s) + fv * (back + ((float(depth) if over else float(cd)) - 0.5) * s)
		if tag == "anvil":
			at += anvil_shift(p)
		at -= fv * float(m.get("back_nudge", 0.0))  # (art framed too far from its back: slide it into the wall)
		at += p.get("shift", Vector2.ZERO)  # (a loom's chair, centred on the loom between its two front cells)
		if bool(p.get("on_front", false)):
			at -= fv * float(drawing().get("front_wall_pull", 0.3))  # (a row off the cut-away front wall: drawn back toward it, owner 2026-12-08)
		out.append({"id": id, "at": at, "scale": s, "fire": fire, "facing": f, "av": av, "fv": fv})
	return out


## The ground box of piece `p` for the draw sort, [u0, v0, u1, v1]: its cells, a seat pulled back
## behind the cell it stands on (whoever sits there is drawn on it).
static func sort_box(p: Dictionary) -> Array:
	var r := Rect2i(p["cell"], p["size"])
	var u0 := r.position.x - 0.45
	var v0 := r.position.y - 0.45
	var u1 := r.end.x - 0.55
	var v1 := r.end.y - 0.55
	if String(p.get("role_anchor", "")) == "seat":
		u1 = maxf(u0, u1 - 0.55)
		v1 = maxf(v0, v1 - 0.55)
	else:
		# A piece showing its back to the camera (facing N or W) may stand against a front wall: its back is sorted a
		# little into the room, so the low cut-away wall in front of it is drawn over its back (owner 2026-12-08).
		var f := String(p.get("facing", ""))
		if f == "N":
			v1 = maxf(v0, v1 - FRONT_PULL)
		elif f == "W":
			u1 = maxf(u0, u1 - FRONT_PULL)
	return [u0, v0, u1, v1]


## How far (cells) the back of a piece facing away from the camera is sorted into the room (sort_box).
const FRONT_PULL := 0.35


func _piece(p: Dictionary, rows: Dictionary, ground_items: Array) -> void:
	var pl := placements(p)
	if pl.is_empty():
		missing_ids.append("%s_%s" % [p["tag"], p["facing"]])
		_box_piece(p)
		return
	var fp := sort_box(p)
	var front_n := -0x7fffffff
	for q: Dictionary in pl:
		var at := _w(q["at"].x, q["at"].y, 0.0).round()
		var s := float(q["scale"])
		var kp := {"sheet": FURNITURE_SHEET, "id": q["id"], "u": 0.0, "v": 0.0, "z": 0.0, "order": 0.0, "role": "furniture", "part": ""}
		var one: Array[Dictionary] = [kp]
		var m := BuildingKit.meta(kp)
		var tex := BuildingKit.page(m)
		if tex == null:
			missing_ids.append(String(q["id"]))
			continue
		# (Owner 2026-12-08: a building cut away in front of the hero shows all its furniture, tall pieces too,
		# not a bare floor.)
		drawn_ids.append(String(q["id"]))
		front_n = maxi(front_n, _cut([tex, _scaled(BuildingKit.dest_rect(m, at), at, s), BuildingKit.src_rect(m), q["id"], fp, int(p["id"])], fp, rows, 0))
		for g in BuildingKit.glow_pieces(one):
			var gm := BuildingKit.meta(g)
			var gt := BuildingKit.page(gm)
			if gt != null:
				_cut([gt, _scaled(BuildingKit.dest_rect(gm, at), at, s), BuildingKit.src_rect(gm)], fp, rows, 1)
		for sh in BuildingKit.shadow_pieces(one):
			if String(sh["role"]) != "shadow_ground":
				continue  # (furniture only casts on the floor)
			var sm := BuildingKit.meta(sh)
			var st := BuildingKit.page(sm)
			if st != null:
				ground_items.append([st, _scaled(BuildingKit.dest_rect(sm, at), at, s), BuildingKit.src_rect(sm)])
		if String(q["fire"]) != "":
			_fire(p, q, front_n)


## A furniture sprite standing taller than a wall stub plus a low table (px on screen).
const LOW_PIECE_PX := 40.0


static func tall_piece(m: Dictionary, s: float) -> bool:
	var r: Array = m.get("rect", [0, 0, 0, 0])
	var anchor: Array = m.get("anchor", [0, 0])
	return (float(anchor[1]) * s) > LOW_PIECE_PX


static func _scaled(d: Rect2, at: Vector2, s: float) -> Rect2:
	if s == 1.0:
		return d
	return Rect2(at + (d.position - at) * s, d.size * s)


## The flame of a fire piece, sorted just after the piece's front-most slab.
func _fire(p: Dictionary, q: Dictionary, row: int) -> void:
	var cfg := drawing()
	var off: Array = (cfg.get("fire_at", {}) as Dictionary).get(String(p["tag"]), [0.0, 0.0, 0.3])
	var s := float(q["scale"])
	var mp: Vector2 = q["at"] + (q["av"] as Vector2) * float(off[0]) * s - (q["fv"] as Vector2) * float(off[1]) * s
	var fx := FireFx.new()
	fx.name = "Fire"
	fx.size = String(q["fire"]).trim_prefix("fire_")
	fx.fps = float(cfg.get("fire_fps", 9.0))
	fx.scale_k = s
	fx.position = Vector2(0.0, _row_y(row) + 0.5)
	fx.at = _w(mp.x, mp.y, float(off[2]) * float(cfg.get("z_px", 39.2)) * s) - fx.position
	add_child(fx)
	_fires.append(fx)


func fires() -> Array[FireFx]:
	return _fires


# --- columns and slabs (as Building._cut / _put / _sync_slabs) --------------------------------------

## The depth (u + v) of the front of ground box `fp` in screen column x (this node's coordinates).
func _depth_at(fp: Array, x: float) -> float:
	return BuildingKit.front_at(fp, (x - _origin.x) / HALF_W) - SORT_BIAS


## This node's y of slab row n: half way between walkers at depth n and n + 1.
func _row_y(n: int) -> float:
	return _origin.y + (float(n) + 0.5) * HALF_H


## Cuts draw item `it` into STRIP-wide columns, each to the slab row of its depth. Returns the
## front-most row it went to.
func _cut(it: Array, fp: Array, rows: Dictionary, kind: int) -> int:
	var dest: Rect2 = it[1]
	var x0 := dest.position.x
	var x1 := dest.end.x
	if x1 <= x0:
		return -0x7fffffff
	var g0 := floorf(x0 / STRIP) * STRIP
	var ncol := ceili((x1 - g0) / STRIP)
	var run_x := x0
	var cur := 0
	var best := -0x7fffffff
	for i in ncol:
		var a := maxf(x0, g0 + i * STRIP)
		var n := floori(_depth_at(fp, (a + minf(x1, g0 + (i + 1) * STRIP)) * 0.5))
		if i == 0:
			cur = n
		elif n != cur:
			_put(it, run_x, a, cur, rows, kind)
			best = maxi(best, cur)
			run_x = a
			cur = n
	_put(it, run_x, x1, cur, rows, kind)
	return maxi(best, cur)


func _put(it: Array, xa: float, xb: float, n: int, rows: Dictionary, kind: int) -> void:
	var dest: Rect2 = it[1]
	var src: Rect2 = it[2]
	var k := src.size.x / dest.size.x
	var o := it.duplicate()
	o[1] = Rect2(xa, dest.position.y - _row_y(n), xb - xa, dest.size.y)
	o[2] = Rect2(src.position.x + (xa - dest.position.x) * k, src.position.y, (xb - xa) * k, src.size.y)
	if not rows.has(n):
		rows[n] = [[], [], []]
	(rows[n][kind] as Array).append(o)


func _sync_slabs(rows: Dictionary) -> void:
	for n: int in rows:
		var s := Building.KitSlab.new()
		s.name = "Slab%d" % n
		add_child(s)
		s.position = Vector2(0.0, _row_y(n))
		_slabs[n] = s
		var l: Array = rows[n]
		s.set_items(l[0], l[1], l[2], true)


## The slabs, for tests: [[sort y in the WorldMap's coordinates, [[texture, dest rect, src rect, id, fp,
## layout piece id], ...]], ...] (glow items have the first three only).
func slab_rects_items() -> Array:
	var out: Array = []
	var base := position + (building.position if building != null else Vector2.ZERO)
	for n: int in _slabs:
		var s: Building.KitSlab = _slabs[n]
		out.append([s.position.y + base.y, Building._moved(s._items, s.position + base)])
	return out


# --- placeholder boxes: missing sprites, room walls, stairs ------------------------------------------

func _bit(sort_cell: Vector2i, dy: float) -> Bit:
	var n := Bit.new()
	n.position = _w(sort_cell.x, sort_cell.y, -_lift) + Vector2(0, dy)
	add_child(n)
	return n


## A box on map rect [u0, u1] x [v0, v1], h tall, into `n` (its top, and the two faces seen).
func _box(n: Bit, u0: float, u1: float, v0: float, v1: float, z0: float, h: float, col: Color) -> void:
	var off := n.position
	var p := func(u: float, v: float, z: float) -> Vector2: return _w(u, v, z) - off
	var top := z0 + h
	n.polys.append([PackedVector2Array([p.call(u0, v1, z0), p.call(u1, v1, z0), p.call(u1, v1, top), p.call(u0, v1, top)]), col.darkened(0.12)])
	n.polys.append([PackedVector2Array([p.call(u1, v1, z0), p.call(u1, v0, z0), p.call(u1, v0, top), p.call(u1, v1, top)]), col.darkened(0.3)])
	n.polys.append([PackedVector2Array([p.call(u0, v0, top), p.call(u1, v0, top), p.call(u1, v1, top), p.call(u0, v1, top)]), col.lightened(0.12)])
	n.lines.append([PackedVector2Array([p.call(u0, v1, top), p.call(u1, v1, top), p.call(u1, v0, top)]), Color(0, 0, 0, 0.3)])


func _box_piece(p: Dictionary) -> void:
	var look: Array = LOOK.get(String(p["tag"]), TABLE)
	var r := Rect2i(p["cell"], p["size"])
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var n := _bit(Vector2i(x, y), -0.5)
			_box(n, x - 0.4, x + 0.4, y - 0.4, y + 0.4, 0.0, minf(float(look[0]), Building.STUB) if mode == "occluded" else float(look[0]), look[1])


func _wall_colour() -> Color:
	if building != null:
		return building._block_colours()[0].darkened(0.1)
	return Color("8a8078")


## Thin walls on every edge between two rooms (doorways left open), each its own node. Upper floors
## and the occluded view: every wall a stub; inside: cut where it stands in front of the hero's room.
func _walls(fl: Dictionary) -> void:
	var interior: Rect2i = info["interior"]
	var room := {}
	for rm: Dictionary in fl["rooms"]:
		for c: Vector2i in rm["cells"]:
			room[c] = int(rm["id"])
	var doors := {}
	for d: Dictionary in fl["doors"]:
		doors[[d["cell"], d["to"]]] = true
		doors[[d["to"], d["cell"]]] = true
	var col := _wall_colour()
	var full := Building.STORY_HEIGHT + 10.0
	var stubs := floor_i > 0 or mode == "occluded"
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var a := Vector2i(x, y)
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				var b := a + d
				if not room.has(a) or not room.has(b) or int(room[a]) == int(room[b]):
					continue
				var h := Building.STUB if stubs or Building.wall_cut(a, d) else full
				var n := _bit(a, HALF_H * 0.5)
				var t := WALL_T * 0.5
				var z0 := 0.0
				if doors.has([a, b]):
					if h <= Building.DOOR_H:
						continue  # a doorway in a stub wall: nothing over it
					z0 = Building.DOOR_H  # the wall above it only (a lintel)
				if d.x != 0:
					_box(n, x + 0.5 - t, x + 0.5 + t, y - 0.5, y + 0.5, z0, h - z0, col)
				else:
					_box(n, x - 0.5, x + 0.5, y + 0.5 - t, y + 0.5 + t, z0, h - z0, col)


## The stair flight: one step box per cell, each as high as the walker on it is lifted.
func _flight(fl: Dictionary) -> void:
	if fl.is_empty():
		return
	var cells: Array = fl["cells"]
	var col := Color("8a6a48")
	for i in cells.size():
		var c: Vector2i = cells[i]
		var h := Building.STORY_HEIGHT * float(i + 1) / float(cells.size())
		if mode == "occluded":
			h = minf(h, Building.STUB)  # (a cut-low building hides nothing above its stubs, stairs included)
		var n := _bit(c, -1.0)
		_box(n, c.x - 0.45, c.x + 0.45, c.y - 0.45, c.y + 0.45, 0.0, h, col.lightened(0.05 * i))


## An upper floor's stairwell: the opening over the flight (dark), with the top step (the way down)
## as a low lighter step.
func _opening(fl: Dictionary) -> void:
	var top := Upstairs.stairs(info, floor_i - 1)
	for c: Vector2i in fl.get("openings", []):
		var n := _bit(c, -1.0)
		if c == top:
			_box(n, c.x - 0.45, c.x + 0.45, c.y - 0.45, c.y + 0.45, 0.0, 3.0, Color("9a7a58"))
		else:
			_box(n, c.x - 0.5, c.x + 0.5, c.y - 0.5, c.y + 0.5, 0.0, 1.0, Color("1c1612"))


# --- kit v4 floors (owner 2026-12-20: planks and terracotta, tools/blender/kit4_floor3d.py) ----------------

## Draws one floor sprite per cell, on the ground (z -1, as the furniture's ground shadows: above the terrain's
## old floor tile, below every piece and walker).
class FloorTiles extends Node2D:
	var items: Array = []

	func _init() -> void:
		z_as_relative = false
		z_index = -1
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		for it: Array in items:
			draw_texture_rect_region(it[0], it[1], it[2])


## The kit v4 floor of building `b` ("planks", "tiles"), "" when kit v4 is off or the sheet lacks it: by its
## kit v4 wall style (data/building_kit.json kit4 "floors"), "kit3" for the buildings kit v4 does not draw.
static func floor_of(b: Dictionary) -> String:
	if not BuildingKit.k4_on():
		return ""
	var fc: Dictionary = BuildingKit.k4_cfg().get("floors", {})
	if fc.is_empty():
		return ""
	var drawn := String(SetCatalogue.info(String(b.get("set", ""))).get("floor", ""))
	if drawn != "":
		return drawn
	var own := String(InteriorLayout.furnish_plan(String(b.get("type", ""))).get("floor", ""))  # (stables, jails: new worlds of the 3D game)
	if own != "":
		return own
	var lk := BuildingKit.look(b)
	var want: Variant = fc.get(String(lk.get("k4", "kit3")), fc.get("kit3", ""))
	for kind: String in (want if want is Array else [want]):  # (the first the sheet has)
		if kind != "" and BuildingKit.has_piece(BuildingKit.K4 + "floors4", "floor_" + kind):
			return kind
	return ""


func _floor_tiles(fl: Dictionary) -> void:
	var kind := floor_of(info)
	if kind == "":
		return
	var cells: Array[Vector2i] = []
	if floor_i == 0:
		var skip := {}
		for c: Vector2i in (entry.get("flight", {}) as Dictionary).get("cells", []):
			skip[c] = true
		# (the whole footprint: the back walls are drawn on the outer edge of the border row, the front stubs too)
		for fr: Rect2i in BuildingShape.parts_of(info):
			for y in range(fr.position.y, fr.end.y):
				for x in range(fr.position.x, fr.end.x):
					if not skip.has(Vector2i(x, y)):
						cells.append(Vector2i(x, y))
	else:
		var holes := {}
		for c: Vector2i in fl.get("openings", []):
			holes[c] = true
		for rm: Dictionary in fl["rooms"]:
			for c: Vector2i in rm["cells"]:
				if not holes.has(c):
					cells.append(c)
	# (a floor with patterns floor_<kind>2, floor_<kind>3 ... has one picked per cell, from the cell: flagstone)
	var ms: Array[Dictionary] = []
	for i in range(1, 9):
		var id := "floor_" + kind + ("" if i == 1 else str(i))
		if not BuildingKit.has_piece(BuildingKit.K4 + "floors4", id):
			break
		ms.append(BuildingKit.meta({"sheet": BuildingKit.K4 + "floors4", "id": id}))
	var tex := BuildingKit.page(ms[0])
	if tex == null or cells.is_empty():
		return
	cells.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.x + a.y < b.x + b.y)  # (back to front)
	_floor = FloorTiles.new()
	_floor.name = "Floor"
	for c in cells:
		var at := _w(c.x, c.y, 0.0).round()
		var m: Dictionary = ms[posmod(hash([c.x, c.y, floor_i, "floor"]), ms.size())]
		_floor.items.append([BuildingKit.page(m), BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m)])
	add_child(_floor)
	move_child(_floor, 0)
	floor_kind = kind


# --- kit v4 stairs (owner 2026-12-20: the voxel stairs of kit4/stairs4 in place of the boxes) ------------------------

const STAIR_DIRS := {"E": "px", "W": "nx", "S": "ny", "N": "py"}  # (the sheet is in Blender axes: y = -v)


## The kit v4 stair pieces of a flight ([[cell, id], ...]), [] when kit v4 or a piece is missing: wood in timber and
## log buildings, stone in the others; a turning stair is foot, turn, head of stairs4_l, a straight 3-cell flight bottom, mid,
## top, a 2-cell one 2bottom, 2top ([[cell, id, sheet], ...]).
static func flight_pieces(b: Dictionary, flight: Dictionary) -> Array:
	if flight.is_empty() or not BuildingKit.k4_on():
		return []
	var cells: Array = flight["cells"]
	var dn := String(STAIR_DIRS.get(String(flight.get("dir", "")), ""))
	var style := String(BuildingKit.look(b).get("k4", ""))
	var kind := "wood" if style in ["timber", "log", ""] else "stone"
	var out: Array = []
	if flight.has("turn"):
		# the turning stair (stairs4_l, owner 2026-12-20): foot, turn, head; l when the head climbs d turned left in the
		# sheet's Blender axes (y = -v), i.e. t = (d.y, -d.x) in the game's
		if cells.size() != 3 or dn == "":
			return []
		var dv: Vector2i = Interiors.DIR_VEC.get(String(flight["dir"]), Vector2i.ZERO)
		var tv: Vector2i = Interiors.DIR_VEC.get(String(flight["turn"]), Vector2i.ZERO)
		var tn := "l" if tv == Vector2i(dv.y, -dv.x) else "r"
		var parts := ["foot", "turn", "head"]
		for i in 3:
			var lid := "stairL_%s_%s_%s_%s" % [kind, dn, tn, parts[i]]
			if not BuildingKit.has_piece(BuildingKit.K4 + "stairs4_l", lid):
				return []
			out.append([cells[i], lid, "stairs4_l"])
		return out
	var names: Array = ["bottom", "mid", "top"] if cells.size() == 3 else (["2bottom", "2top"] if cells.size() == 2 else [])
	if dn == "" or names.is_empty():
		return []
	for i in cells.size():
		var id := "stair_%s_%s_%s" % [kind, dn, names[i]]
		if not BuildingKit.has_piece(BuildingKit.K4 + "stairs4", id):
			return []
		out.append([cells[i], id, "stairs4"])
	return out


func _flight_kit(flight: Dictionary, rows: Dictionary) -> bool:
	var ps := flight_pieces(info, flight)
	if ps.is_empty():
		return false
	for e: Array in ps:
		var c: Vector2i = e[0]
		if mode == "occluded" and (String(e[1]).ends_with("top") or String(e[1]).ends_with("head")) and ps.size() > 1:
			continue  # (a building cut low hides the upper steps, as it hides everything above its stubs)
		var m := BuildingKit.meta({"sheet": BuildingKit.K4 + String(e[2]), "id": e[1]})
		var tex := BuildingKit.page(m)
		if tex == null:
			return false
		var at := _w(c.x, c.y, 0.0).round()
		var fp := [c.x - 0.45, c.y - 0.45, c.x - 0.1, c.y - 0.1]  # (whoever stands on the step is drawn on it)
		_cut([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m), e[1], fp, -1], fp, rows, 0)
		drawn_ids.append(String(e[1]))
	return true
