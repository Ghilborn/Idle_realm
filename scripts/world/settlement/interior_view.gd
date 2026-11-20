class_name InteriorView
extends Node2D
## What is drawn inside a settlement building while the hero is in it (roadmap 14.4): its ground
## floor's furniture (InteriorLayout pieces at their cell, size and facing), the thin room walls
## and the stair flight, as placeholder boxes until the art kit (14.11). A Y-sorted child of the
## Building holder, made when the hero goes in and freed when they leave; every piece is its own
## small node on its own cell so walkers sort in front of or behind it correctly.
##
## Per-room cut-away: room walls in front of the hero's room (Building.wall_cut) are cut to stubs;
## the rest stand one storey high. The upper floor is never drawn here (it is drawn only when the
## hero is on it, in its own space: Upstairs).

const HALF_W := 32.0
const HALF_H := 16.0
const WALL_T := 0.12  # room wall thickness, in cells

## Height (px) and colour of each furniture tag (placeholder boxes); anything else: TABLE.
const LOOK := {
	"carpet": [2.0, Color("8a3a34")], "banner": [2.0, Color("6a2f5a")], "ring": [3.0, Color("a08a60")],
	"bed": [16.0, Color("7d5a8c")], "bunk": [30.0, Color("6c5a46")], "sickbed": [16.0, Color("d8d4c8")],
	"straw_bed": [8.0, Color("c8b060")], "hay": [14.0, Color("d0b860")],
	"chair": [18.0, Color("8a6440")], "bench": [16.0, Color("8a6440")], "couch": [20.0, Color("7a3a3a")],
	"pew": [20.0, Color("6e5034")], "throne": [44.0, Color("b89a3a")], "privy_seat": [14.0, Color("8a6440")],
	"table": [24.0, Color("9a7048")], "desk": [26.0, Color("8a6038")], "counter": [32.0, Color("7a5434")],
	"bar_counter": [34.0, Color("6a4428")], "workbench": [28.0, Color("9a7a50")], "stall": [30.0, Color("a07850")],
	"shelf": [56.0, Color("7a5638")], "bookshelf": [62.0, Color("5e4030")], "wardrobe": [60.0, Color("6a4a30")],
	"weapon_rack": [46.0, Color("5a5050")], "armour_stand": [50.0, Color("707078")], "tool_rack": [44.0, Color("6a5a48")],
	"saddle_rack": [30.0, Color("6a4a30")], "drying_rack": [40.0, Color("8a7050")], "meat_hook": [48.0, Color("70605a")],
	"chest": [18.0, Color("7a5226")], "strongbox": [20.0, Color("4a4a52")], "barrel": [26.0, Color("8a5a30")],
	"keg": [24.0, Color("8a5a30")], "crate": [22.0, Color("a08050")], "sack": [14.0, Color("c0a878")],
	"bucket": [10.0, Color("7a6a50")], "trough": [14.0, Color("7a6040")], "cart": [24.0, Color("8a6a40")],
	"hearth": [34.0, Color("6e6a66")], "forge": [38.0, Color("5a4e4a")], "oven": [36.0, Color("7a6a60")],
	"kiln": [40.0, Color("8a6a58")], "smelter": [46.0, Color("4e4a48")], "cauldron": [22.0, Color("3a3a3a")],
	"anvil": [20.0, Color("3c3c42")], "quench_tub": [16.0, Color("5a6a7a")], "altar": [30.0, Color("c8c4bc")],
	"candle_stand": [34.0, Color("c0a060")], "mirror": [44.0, Color("9ab0c0")], "scales": [26.0, Color("b09040")],
	"training_dummy": [44.0, Color("b09060")], "target": [40.0, Color("c05040")], "loom": [40.0, Color("9a7a50")],
	"spinning_wheel": [30.0, Color("9a7a50")], "potters_wheel": [20.0, Color("8a6a58")], "stone_pile": [18.0, Color("8a8a88")],
	"tanning_vat": [20.0, Color("6a5038")], "dye_vat": [20.0, Color("4a5a8a")], "chopping_block": [16.0, Color("8a6440")],
	"fish_tub": [16.0, Color("5a7a8a")], "timber_stack": [22.0, Color("a07850")], "ore_bin": [20.0, Color("5a5050")],
	"cell_bars": [56.0, Color("3a3a40")],
}
const TABLE := [24.0, Color("9a7048")]

var building: Building
var entry: Dictionary
var _world: WorldMap
var _origin := Vector2.ZERO
var _lift := 0.0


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


func setup(world: WorldMap, b: Building, e: Dictionary) -> void:
	_world = world
	building = b
	entry = e
	name = "Interior"
	y_sort_enabled = true
	_origin = world.map_to_local(Vector2i.ZERO)
	_lift = Heights.level_px() * int(b.info.get("level", 0))
	rebuild()


## Makes every piece again (when the hero moves to another room: the cut changes).
func rebuild() -> void:
	for c in get_children():
		remove_child(c)
		c.queue_free()
	var f0: Dictionary = entry["layout"]["floors"][0]
	var soft: Dictionary = entry.get("soft", {})
	for p: Dictionary in f0["furniture"]:
		if soft.has(int(p["id"])):
			continue  # walked through (it covers a spot the old game logic uses): not drawn
		_piece(p)
	_walls(f0)
	_flight(entry.get("flight", {}))


## World map point (cell centres at whole numbers) to world-local pixels.
func _w(u: float, v: float, z: float) -> Vector2:
	return _origin + Vector2((u - v) * HALF_W, (u + v) * HALF_H - z - _lift)


func _bit(sort_cell: Vector2i, dy: float) -> Bit:
	var n := Bit.new()
	n.position = _world.map_to_local(sort_cell) - building.position + Vector2(0, dy)
	add_child(n)
	return n


## A box on map rect [u0, u1] x [v0, v1], h tall, into `n` (its top, and the two faces seen).
func _box(n: Bit, u0: float, u1: float, v0: float, v1: float, z0: float, h: float, col: Color) -> void:
	var off := building.position + n.position
	var p := func(u: float, v: float, z: float) -> Vector2: return _w(u, v, z) - off
	var top := z0 + h
	n.polys.append([PackedVector2Array([p.call(u0, v1, z0), p.call(u1, v1, z0), p.call(u1, v1, top), p.call(u0, v1, top)]), col.darkened(0.12)])
	n.polys.append([PackedVector2Array([p.call(u1, v1, z0), p.call(u1, v0, z0), p.call(u1, v0, top), p.call(u1, v1, top)]), col.darkened(0.3)])
	n.polys.append([PackedVector2Array([p.call(u0, v0, top), p.call(u1, v0, top), p.call(u1, v1, top), p.call(u0, v1, top)]), col.lightened(0.12)])
	n.lines.append([PackedVector2Array([p.call(u0, v1, top), p.call(u1, v1, top), p.call(u1, v0, top)]), Color(0, 0, 0, 0.3)])


func _piece(p: Dictionary) -> void:
	var look: Array = LOOK.get(String(p["tag"]), TABLE)
	var h: float = look[0]
	var col: Color = look[1]
	var r := Rect2i(p["cell"], p["size"])
	var inset := 0.1
	var face := Vector2i(InteriorLayout.DIRS[maxi(0, InteriorLayout.DIR_NAMES.find(String(p["facing"])))])
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			var n := _bit(c, -0.5)
			# Inset only on the piece's outer sides, so a big piece reads as one block.
			var u0 := x - 0.5 + (inset if x == r.position.x else 0.0)
			var u1 := x + 0.5 - (inset if x == r.end.x - 1 else 0.0)
			var v0 := y - 0.5 + (inset if y == r.position.y else 0.0)
			var v1 := y + 0.5 - (inset if y == r.end.y - 1 else 0.0)
			_box(n, u0, u1, v0, v1, 0.0, h, col)
			if not r.has_point(c + face) and h > 4.0:
				# The facing side: a dark strip along that edge of the top (the side people use).
				var off := building.position + n.position
				var s := 0.14
				var a0 := Vector2(u0, v0)
				var a1 := Vector2(u1, v1)
				var q := Rect2(a0, a1 - a0)
				match face:
					Vector2i(1, 0): q = Rect2(Vector2(u1 - s, v0), Vector2(s, v1 - v0))
					Vector2i(-1, 0): q = Rect2(Vector2(u0, v0), Vector2(s, v1 - v0))
					Vector2i(0, 1): q = Rect2(Vector2(u0, v1 - s), Vector2(u1 - u0, s))
					_: q = Rect2(Vector2(u0, v0), Vector2(u1 - u0, s))
				var z := h + 0.5
				n.polys.append([PackedVector2Array([_w(q.position.x, q.position.y, z) - off, _w(q.end.x, q.position.y, z) - off,
					_w(q.end.x, q.end.y, z) - off, _w(q.position.x, q.end.y, z) - off]), col.darkened(0.45)])


## Thin walls on every edge between two rooms (doorways left open), each its own node.
func _walls(f0: Dictionary) -> void:
	var interior: Rect2i = building.info["interior"]
	var room := {}
	for rm: Dictionary in f0["rooms"]:
		for c: Vector2i in rm["cells"]:
			room[c] = int(rm["id"])
	var doors := {}
	for d: Dictionary in f0["doors"]:
		doors[[d["cell"], d["to"]]] = true
		doors[[d["to"], d["cell"]]] = true
	var col: Color = building._block_colours()[0].darkened(0.1)
	var full := Building.STORY_HEIGHT + 10.0
	for y in range(interior.position.y, interior.end.y):
		for x in range(interior.position.x, interior.end.x):
			var a := Vector2i(x, y)
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				var b := a + d
				if not room.has(a) or not room.has(b) or int(room[a]) == int(room[b]):
					continue
				var h := Building.STUB if Building.wall_cut(a, d) else full
				var n := _bit(a, HALF_H * 0.5)
				var t := WALL_T * 0.5
				if d.x != 0:
					_box(n, x + 0.5 - t, x + 0.5 + t, y - 0.5, y + 0.5, 0.0, h, col)
				else:
					_box(n, x - 0.5, x + 0.5, y + 0.5 - t, y + 0.5 + t, 0.0, h, col)
				if doors.has([a, b]):
					# A doorway: the wall above it only (a lintel), when the wall stands full height.
					n.polys.clear()
					n.lines.clear()
					if h > Building.DOOR_H:
						if d.x != 0:
							_box(n, x + 0.5 - t, x + 0.5 + t, y - 0.5, y + 0.5, Building.DOOR_H, h - Building.DOOR_H, col)
						else:
							_box(n, x - 0.5, x + 0.5, y + 0.5 - t, y + 0.5 + t, Building.DOOR_H, h - Building.DOOR_H, col)


## The stair flight: one step box per cell, each as high as the walker on it is lifted.
func _flight(fl: Dictionary) -> void:
	if fl.is_empty():
		return
	var cells: Array = fl["cells"]
	var col := Color("8a6a48")
	for i in cells.size():
		var c: Vector2i = cells[i]
		var h := Building.STORY_HEIGHT * float(i + 1) / float(cells.size())
		var n := _bit(c, -1.0)
		_box(n, c.x - 0.45, c.x + 0.45, c.y - 0.45, c.y + 0.45, 0.0, h, col.lightened(0.05 * i))
