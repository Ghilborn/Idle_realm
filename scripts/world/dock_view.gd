class_name DockView
extends Node2D
## One big pier out over the water and the boats moored at it (docs/plans/docks.md), drawn from the kit v3 sheet
## `harbour` (tools/blender/docks_render.py). The pier's cells are walkable planks (FLOOR) but the ground under them
## is drawn as water (WorldMap.view_tile); walkers on them are lifted by DECK_PX (Walker._deck_px).
##
## Layers: ground shadows (multiply, on the water), boats moored on the far side (N / W, behind the pier), then the
## decks with their far-side edges (all under the walkers, z -1); the near-side edges (S / E), lanterns, dressing and
## near-side boats are Y-sorted with the walkers (KitSlab, glow at night). Boats bob slowly.

const SHEET := "harbour"
const DECK_PX := 0.36 * 78.3837 / 2.0  # deck top over the water: 0.36 units at kit v3 height px (art scale 2, drawn at 1/2)
const SIDES := {"N": Vector2i(0, -1), "S": Vector2i(0, 1), "E": Vector2i(1, 0), "W": Vector2i(-1, 0)}
const BOB_PX := 1.6
const BOB_SPEED := 0.9

var _world: WorldMap
var pier: Dictionary = {}
var _cells := {}
var _boats: Array[Node2D] = []
var _t := 0.0
## Counts (tests, diagnostics).
var deck_count := 0
var edge_count := 0
var boat_count := 0
var lantern_count := 0


static func is_available() -> bool:
	return BuildingKit.has_piece(SHEET, "deck_v_0") and BuildingKit.has_piece(SHEET, "edge_rail_N")


func setup(world: WorldMap, the_pier: Dictionary) -> void:
	_world = world
	pier = the_pier
	name = "DockView_%d_%d" % [(pier["start"] as Vector2i).x, (pier["start"] as Vector2i).y]
	add_to_group("dock_views")  # (Sailing hides a berth's boat while the hero has it out)
	y_sort_enabled = true
	texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	for c: Vector2i in pier["cells"]:
		_cells[c] = true
	for c: Vector2i in pier.get("landing", []):
		_cells[c] = true  # (deck laid on the shore: no gap between the street and the pier)
	_build()
	visible = _any_shown()
	if not visible:
		world.cells_revealed.connect(_on_revealed)
	set_process(boat_count > 0)


## Hides (or shows again) the boat moored in the berth `rect`: the hero has taken it out (Sailing).
func set_berth_away(rect: Rect2i, away: bool) -> void:
	for b in _boats:
		if b.get_meta("rect", Rect2i()) == rect:
			b.visible = not away


func _any_shown() -> bool:
	if _world.reveal_all:
		return true
	for c: Vector2i in _cells:
		if _world.is_shown(c):
			return true
	return false


func _on_revealed(_cells_shown: Array[Vector2i]) -> void:
	if not visible and _any_shown():
		visible = true
		_world.cells_revealed.disconnect(_on_revealed)


func _process(delta: float) -> void:
	_t += delta
	for b in _boats:
		var ph := float(b.get_meta("phase", 0.0))
		(b.get_child(0) as Node2D).position.y = sin(_t * BOB_SPEED + ph) * BOB_PX


# --- building the nodes ---------------------------------------------------------------------------

func _at(u: float, v: float) -> Vector2:
	# (cell centre of fractional cell coordinates, in the world map's local px)
	return _world.map_to_local(Vector2i.ZERO) + Vector2((u - v) * 32.0, (u + v) * 16.0)


func _item(id: String, at: Vector2, rel: Vector2) -> Array:
	var m: Dictionary = BuildingKit.sheet(SHEET).get(id, {})
	var tex := BuildingKit.page(m) if not m.is_empty() else null
	if tex == null:
		return []
	var r := BuildingKit.dest_rect(m, at.round())
	r.position -= rel
	return [tex, r, BuildingKit.src_rect(m)]


func _fx(id: String, kind: String, at: Vector2, rel: Vector2) -> Array:
	var out: Array = []
	var p: Array[Dictionary] = [{"sheet": SHEET, "id": id, "u": 0.0, "v": 0.0, "z": 0.0, "order": 0.0, "role": "", "part": ""}]
	var list := BuildingKit.glow_pieces(p) if kind == "glow" else BuildingKit.shadow_pieces(p)
	for g in list:
		if kind == "ground" and String(g["role"]) != "shadow_ground":
			continue
		if kind == "body" and String(g["role"]) != "shadow":
			continue
		var gm := BuildingKit.meta(g)
		var gt := BuildingKit.page(gm)
		if gt == null:
			continue
		var r := BuildingKit.dest_rect(gm, at.round())
		r.position -= rel
		out.append([gt, r, BuildingKit.src_rect(gm)])
	return out


## The kind of edge on side `s` of pier cell `c`, or "" (pier or land beyond).
func _edge_kind(c: Vector2i, s: String) -> String:
	var n: Vector2i = c + SIDES[s]
	if _cells.has(n) or _world.view_tile(n) != WorldGenerator.Tile.WATER:
		return ""
	var d: Vector2i = SIDES[String(pier["facing"])] if SIDES.has(String(pier["facing"])) else Vector2i.ZERO
	if SIDES[s] == d:
		return "rope"  # the far end: boats come alongside
	for b: Dictionary in pier["berths"]:
		if (b["rect"] as Rect2i).grow(1).has_point(n + SIDES[s]) or (b["rect"] as Rect2i).has_point(n):
			return "ladder" if _h(c, 3) < 0.18 else "rope"
	return "rail"


func _h(c: Vector2i, salt: int) -> float:
	return float(hash([c.x, c.y, salt]) % 1000) / 1000.0


func _build() -> void:
	var ground: Array = []
	var deck_items: Array = []  # [depth, item]
	var axis := String(pier.get("axis", "v"))
	var facing := String(pier.get("facing", "S"))
	var d: Vector2i = SIDES.get(facing, Vector2i(0, 1))
	var start: Vector2i = pier["start"]
	var head_cells := 0
	for c: Vector2i in _cells:
		var at := _at(c.x, c.y)
		var did := "deck_%s_%d" % [axis, hash([c.x, c.y]) % 3]
		var it := _item(did, at, Vector2.ZERO)
		if not it.is_empty():
			deck_items.append([float(c.x + c.y), it])
			deck_count += 1
		ground.append_array(_fx(did, "ground", at, Vector2.ZERO))
		var edges: Array[String] = []
		for s: String in ["N", "E", "S", "W"]:
			var k := _edge_kind(c, s)
			if k == "":
				continue
			edges.append(s)
			var eid := "edge_%s_%s" % [k, s]
			edge_count += 1
			ground.append_array(_fx(eid, "ground", at, Vector2.ZERO))
			if s == "N" or s == "W":  # far side: under the walkers, before the deck it stands behind
				var e := _item(eid, at, Vector2.ZERO)
				if not e.is_empty():
					deck_items.append([float(c.x + c.y) - 0.5, e])
			else:
				var sv: Vector2i = SIDES[s]
				_slab(eid, at, at + Vector2((sv.x - sv.y) * 16.0, (sv.x + sv.y) * 8.0))
		# lanterns on the rails every few cells along the pier, crates and barrels on the head's corners
		var t := _dot(c - start, d)
		var rail_side := ""
		for s in edges:
			if _edge_kind(c, s) == "rail" and SIDES[s] != d and SIDES[s] != -d:
				rail_side = s
		if rail_side != "" and posmod(t, 5) == 3:
			_slab("lantern_" + rail_side, at, at + Vector2(0.0, 0.5))
			lantern_count += 1
			var sv2: Vector2i = SIDES[rail_side]
			Lighting.add(self, 70.0, Color(1.0, 0.66, 0.32), at + Vector2((sv2.x - sv2.y) * 16.0, (sv2.x + sv2.y) * 8.0 - 52.0), 0.08, 0.7)
		elif edges.size() >= 2 and rail_side != "":
			var dress: String = ["crates", "barrels", "coil"][head_cells % 3]
			head_cells += 1
			_slab(dress, at, at + Vector2(0.0, 0.5))
	deck_items.sort_custom(func(a: Array, b: Array) -> bool: return float(a[0]) < float(b[0]))
	# boats: shadows on the water, far-side ones under the pier, near-side ones sorted with the walkers
	var back_layer := Node2D.new()
	back_layer.name = "FarBoats"
	back_layer.z_as_relative = false
	back_layer.z_index = -1
	var k := 0
	for b: Dictionary in pier["berths"]:
		var r: Rect2i = b["rect"]
		var cu := float(r.position.x) + float(r.size.x - 1) * 0.5
		var cv := float(r.position.y) + float(r.size.y - 1) * 0.5
		var id := "%s_%s" % [String(b["boat"]), String(b["axis"])]
		if not BuildingKit.has_piece(SHEET, id):
			continue
		var at := _at(cu, cv)
		ground.append_array(_fx(id, "ground", at, Vector2.ZERO))
		var far := (cu - float(start.x)) < -0.5 if axis == "v" else (cv - float(start.y)) < -0.5
		var host := Node2D.new()
		host.name = "Boat%d" % k
		host.set_meta("phase", float(k) * 2.1 + _h(r.position, 9) * 6.0)
		host.set_meta("rect", r)
		host.position = at
		var body := _Draw.new()
		body.items = [_item(id, at, at)]
		host.add_child(body)
		if far:
			back_layer.add_child(host)
		else:
			# sorts at its far end, so a walker on the pier beside it is drawn behind its near hull
			host.position = at + Vector2(0.0, -float(maxi(r.size.x, r.size.y)) * 4.0)
			body.items = [_item(id, at, host.position)]
			add_child(host)
		_boats.append(host)
		boat_count += 1
		k += 1
	var sh := Building.KitFx.new()
	sh.name = "GroundShadows"
	sh.setup("ground")
	add_child(sh)
	move_child(sh, 0)
	sh.set_items(ground, false)
	add_child(back_layer)
	move_child(back_layer, 1)
	var decks := _Draw.new()
	decks.name = "Decks"
	decks.z_as_relative = false
	decks.z_index = -1
	for di: Array in deck_items:
		decks.items.append(di[1])
	add_child(decks)
	move_child(decks, 2)


## A Y-sorted piece (KitSlab, with its glow at night) sorting at `sort_at`.
func _slab(id: String, at: Vector2, sort_at: Vector2) -> void:
	var it := _item(id, at, sort_at)
	if it.is_empty():
		return
	var s := Building.KitSlab.new()
	s.name = id
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	s.position = sort_at
	add_child(s)
	s.set_items([it], _fx(id, "glow", at, sort_at), _fx(id, "body", at, sort_at), false)


## Draws a list of [texture, rect, source] items.
class _Draw extends Node2D:
	var items: Array = []

	func _ready() -> void:
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS

	func _draw() -> void:
		for it: Array in items:
			if not it.is_empty():
				draw_texture_rect_region(it[0], it[1], it[2])


static func _dot(a: Vector2i, b: Vector2i) -> int:
	return a.x * b.x + a.y * b.y
