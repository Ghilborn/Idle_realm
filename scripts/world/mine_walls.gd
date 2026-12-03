class_name MineWalls
extends Node2D
## The walls of a cave or mine (docs/plans/mine_redesign.md). A dual grid: one sprite per cell corner,
## chosen by the states of the 4 cells round it. A cell is
##   F  floor,
##   L  rock that would hide floor lying screen-up of it within the wall's height: a low broken rim,
##   T  tall back wall.
## (Screen position is ((x - y) * 32, (x + y) * 16), so screen-up is towards -x and -y.) Rock with no floor
## in its corners gets no sprite: it stays black. Sprites are Y-sorted children of the WorldMap, so the hero
## walks behind tall walls and in front of low rims; pieces with tall rock use the see-through circle.
## The pieces are rendered by tools/blender/mine_walls.py from (key, corner.x mod 2, corner.y mod 2).

enum { F = 0, L = 1, T = 2 }

const CONFIG_PATH := "res://data/mine_walls.json"
const BUTT_SORT := 6.0  # px: a rib sorts this far in front of its contour point, still behind a hero standing on the floor cell it faces
const SORT_BIAS := 4.0  # px: a piece sorts this far behind its corner, so the hero beside it is drawn over it
## Warm desert-sandstone cavern hue applied to the mine wall & buttress sheets when rendering
## `style == "corrupted_oasis"` ("The Sunken Maw") — 0 KB extra sheets, blends with golden sand & crimson glow.
const OASIS_WALL_TINT := Color(1.48, 1.04, 0.66, 1.0)

static var _config: Dictionary = {}
static var _index: Dictionary = {}
static var _sheet: Texture2D
static var _ore_index: Dictionary = {}
static var _butt_index: Dictionary = {}
static var _butt_sheet: Texture2D
static var _ore_sheet: Texture2D

var _world: WorldMap
var _items: Array[Dictionary] = []  # {sprite, cells}
var _recheck := 0.0


static func config() -> Dictionary:
	if _config.is_empty():
		var f := FileAccess.open(CONFIG_PATH, FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary:
				_config = parsed
	return _config


## Index of the wall sheet: {"scale", "frame": [w, h], "anchor": [x, y], "pieces": {name: [x, y]}} (empty when not rendered).
static func index() -> Dictionary:
	if _index.is_empty():
		var f := FileAccess.open(String(config().get("index", "")), FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary:
				_index = parsed
	return _index


static func sheet() -> Texture2D:
	if _sheet == null:
		var path := String(config().get("sheet", ""))
		if ResourceLoader.exists(path):
			_sheet = load(path) as Texture2D
	return _sheet


## Index and sheet of the ore and crystal overlays (tools/blender/mine_walls.py overlays); empty until rendered.
static func ore_index() -> Dictionary:
	if _ore_index.is_empty():
		var f := FileAccess.open(String(config().get("ore_index", "")), FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary:
				_ore_index = parsed
	return _ore_index


static func overlays_ready() -> bool:
	if not bool(config().get("ore_overlays", true)):
		return false  # (owner, 2026-12-03: no ore veins or crystals drawn on the wall; ore nodes use the PropArt outcrop)
	var path := String(config().get("ore_sheet", ""))
	return not ore_index().is_empty() and ResourceLoader.exists(path)


## Index of the buttress sheet (ribs of the wall: tools/blender/mine_walls.py buttress); empty until rendered.
static func buttress_index() -> Dictionary:
	if _butt_index.is_empty():
		var f := FileAccess.open(String(config().get("buttress_index", "")), FileAccess.READ)
		if f != null:
			var parsed: Variant = JSON.parse_string(f.get_as_text())
			if parsed is Dictionary:
				_butt_index = parsed
	return _butt_index


static func _near(cells: Variant, c: Vector2i, radius: int) -> bool:
	for dy in range(-radius, radius + 1):
		for dx in range(-radius, radius + 1):
			if (cells as Dictionary).has(c + Vector2i(dx, dy)):
				return true
	return false


## Cells where no buttress may stand or face: round the portals (up, down, entry and decline cells), the track, timbers, torches, ore and crystals, the smelter.
static func _buttress_blocked(lay: Dictionary) -> Dictionary:
	var out := {}
	var clear := int(config().get("buttress_clear", 2))
	var portals: Array[Vector2i] = []
	portals.append(lay["up"])
	if lay.has("down"):
		portals.append(lay["down"])
	for key: String in ["entry_cells", "decline_cells", "track"]:
		for c: Vector2i in lay.get(key, []):
			portals.append(c)
	if lay.has("smelter"):
		portals.append(lay["smelter"])
	for c in portals:
		for dy in range(-clear, clear + 1):
			for dx in range(-clear, clear + 1):
				out[c + Vector2i(dx, dy)] = true
	for t: Dictionary in lay.get("timbers", []):
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				out[(t["cell"] as Vector2i) + Vector2i(dx, dy)] = true
	for t: Dictionary in lay.get("torches", []):
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				out[(t["cell"] as Vector2i) + Vector2i(dx, dy)] = true
	for key: String in ["ores", "crystals", "blood_pools"]:
		for c: Vector2i in (lay.get(key, {}) as Dictionary):
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					out[c + Vector2i(dx, dy)] = true
	for pr: Dictionary in lay.get("corrupted_props", []):
		var pc: Vector2i = pr["cell"]
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				out[pc + Vector2i(dx, dy)] = true
	return out


static func _pick_hash(seed_value: int, r: Vector2i, d: Vector2i) -> int:
	return posmod(hash([seed_value, r.x, r.y, d.x, d.y]), 100)


## Where buttresses stand: [{rock: the tall rock cell, floor: the floor cell its face looks at, dir: (0,1) or (1,0), variant, flip}], for the rock cells in `rect`.
## A rib is a seeded Y-sorted sprite on the foot of a back wall (a tall rock cell with floor on its +y or +x side, rock behind). Deterministic: the pick is a hash of
## the level and the cell, and only the local minimum of the hash among the cells along the wall is taken, so ribs are 2+ cells apart and every chunk agrees.
static func buttress_spots(lay: Dictionary, rect: Rect2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var pool: int = (buttress_index().get("pieces", {}) as Dictionary).size()
	if pool == 0:
		return out
	var fc: Dictionary = lay["floor_cells"]
	var blocked := _buttress_blocked(lay)
	var seed_value: int = hash([lay["region"], lay["level"]])
	var thr := int(config().get("buttress_pick", 55))
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var r := Vector2i(x, y)
			if fc.has(r) or cell_state(fc, r) != T or blocked.has(r):
				continue
			for d: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
				var f := r + d
				if not fc.has(f) or blocked.has(f) or fc.has(r - d):
					continue
				var along := Vector2i(1, 0) if d.y == 1 else Vector2i(0, 1)
				var h := _pick_hash(seed_value, r, d)
				if h >= thr or h >= _pick_hash(seed_value, r + along, d) or h >= _pick_hash(seed_value, r - along, d):
					continue
				out.append({"rock": r, "floor": f, "dir": d, "variant": posmod(hash([seed_value, r.x, r.y, d.x, "variant"]), pool), "flip": d.x == 1})
	return out


## The state (F, L or T) of cell `c` given the level's floor cells.
static func cell_state(floor_cells: Dictionary, c: Vector2i) -> int:
	if floor_cells.has(c):
		return F
	for o: Array in config().get("hide_offsets", []):
		if floor_cells.has(c + Vector2i(int(o[0]), int(o[1]))):
			return L
	return T


## Key of the corner shared by cells c, c+(1,0), c+(0,1), c+(1,1): their states in base 3.
static func key_at(floor_cells: Dictionary, c: Vector2i) -> int:
	return cell_state(floor_cells, c) \
		+ 3 * cell_state(floor_cells, c + Vector2i(1, 0)) \
		+ 9 * cell_state(floor_cells, c + Vector2i(0, 1)) \
		+ 27 * cell_state(floor_cells, c + Vector2i(1, 1))


## True when a key has both floor and rock round it (the only ones that get a sprite).
static func key_has_wall(key: int) -> bool:
	var floors := 0
	var k := key
	for i in 4:
		if k % 3 == F:
			floors += 1
		k /= 3
	return floors > 0 and floors < 4


static func variant_of(c: Vector2i) -> Vector2i:
	var p := int(config().get("period", 2))
	return Vector2i(posmod(c.x, p), posmod(c.y, p))


static func piece_name(key: int, v: Vector2i) -> String:
	return "k%d_%d_%d" % [key, v.x, v.y]


## Screen position (relative to the world) of the corner of cell `c`: halfway to c + (1, 1).
static func corner_pos(world: WorldMap, c: Vector2i) -> Vector2:
	return (world.map_to_local(c) + world.map_to_local(c + Vector2i.ONE)) * 0.5


static func _has_tall(key: int) -> bool:
	var k := key
	for i in 4:
		if k % 3 == T:
			return true
		k /= 3
	return false


static func _wall_tint(lay: Dictionary) -> Color:
	return OASIS_WALL_TINT if String(lay.get("style", "")) == "corrupted_oasis" else Color.WHITE


func setup(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
	_world = world
	name = "MineWalls_%d_%d" % [rect.position.x, rect.position.y]
	var fc: Dictionary = lay["floor_cells"]
	var idx := index()
	var tex := sheet()
	if idx.is_empty() or tex == null:
		return
	var tint := _wall_tint(lay)
	var pieces: Dictionary = idx["pieces"]
	var frame: Array = idx["frame"]
	var anchor: Array = idx["anchor"]
	var sc := 1.0 / float(idx.get("scale", 2.0))
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			var c := Vector2i(x, y)
			var key := key_at(fc, c)
			if not key_has_wall(key):
				continue
			var nm := piece_name(key, variant_of(c))
			if not pieces.has(nm):
				continue
			var at: Array = pieces[nm]
			var s := Sprite2D.new()
			s.texture = tex
			s.centered = false
			s.region_enabled = true
			s.region_rect = Rect2(float(at[0]), float(at[1]), float(frame[0]), float(frame[1]))
			s.offset = -Vector2(float(anchor[0]), float(anchor[1])) + Vector2(0.0, SORT_BIAS / sc)
			s.scale = Vector2(sc, sc)
			s.position = corner_pos(world, c) - Vector2(0.0, SORT_BIAS)  # sorts a little behind the cells beside it
			s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
			if tint != Color.WHITE:
				s.modulate = tint
			if WorldMap.see_through != null and _has_tall(key):
				s.material = WorldMap.see_through
			var cells: Array[Vector2i] = [c, c + Vector2i(1, 0), c + Vector2i(0, 1), c + Vector2i.ONE]
			s.visible = _any_shown(cells)
			world.add_child(s)
			_items.append({"sprite": s, "cells": cells})
	_add_overlays(lay, rect)
	_add_buttresses(lay, rect)



## Ore chunks and crystals on the wall face of the rock cells that hold them (`ores`: cell -> ore id, `crystals`: cell -> id).
func _add_overlays(lay: Dictionary, rect: Rect2i) -> void:
	if not overlays_ready():
		return
	if _ore_sheet == null:
		_ore_sheet = load(String(config()["ore_sheet"])) as Texture2D
	var idx := ore_index()
	var pieces: Dictionary = idx["pieces"]
	var frame: Array = idx["frame"]
	var anchor: Array = idx["anchor"]
	var sc := 1.0 / float(idx.get("scale", 2.0))
	var fc: Dictionary = lay["floor_cells"]
	var specs: Array[Dictionary] = []
	for c: Vector2i in (lay.get("ores", {}) as Dictionary):
		specs.append({"cell": c, "name": "ore_%s_%d" % [String((lay["ores"] as Dictionary)[c]).trim_suffix("_ore"), posmod(hash([c.x, c.y]), 3)]})
	for c: Vector2i in (lay.get("crystals", {}) as Dictionary):
		specs.append({"cell": c, "name": "crystal_%d" % posmod(hash([c.x, c.y]), 4)})
	for sp in specs:
		var c: Vector2i = sp["cell"]
		if not rect.has_point(c) or not pieces.has(sp["name"]):
			continue
		var d := Vector2i.ZERO
		for cand: Vector2i in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]:
			if fc.has(c + cand):
				d = cand
				break
		var at: Array = pieces[sp["name"]]
		var s := Sprite2D.new()
		s.texture = _ore_sheet
		s.centered = false
		s.region_enabled = true
		s.region_rect = Rect2(float(at[0]), float(at[1]), float(frame[0]), float(frame[1]))
		var tall := cell_state(fc, c) == T
		s.offset = -Vector2(float(anchor[0]), float(anchor[1]) + (46.0 if tall else 18.0))
		s.scale = Vector2(sc, sc) * 1.35  # (ore and crystals are drawn a little large: they must read at phone size)
		s.position = _world.map_to_local(c) + Vector2(float(d.x - d.y) * 16.0, float(d.x + d.y) * 8.0 + 2.0)
		s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		s.visible = _any_shown([c] as Array[Vector2i])
		_world.add_child(s)
		_items.append({"sprite": s, "cells": [c] as Array[Vector2i]})


## Buttress sprites: feet on the wall contour (the edge between the rock cell and the floor cell), sorted just behind the floor cell's centre so the hero in front is drawn over them.
func _add_buttresses(lay: Dictionary, rect: Rect2i) -> void:
	var spots := buttress_spots(lay, rect)
	if spots.is_empty():
		return
	if _butt_sheet == null:
		_butt_sheet = load(String(config()["buttress_sheet"])) as Texture2D
	var idx := buttress_index()
	var pieces: Dictionary = idx["pieces"]
	var frame: Array = idx["frame"]
	var anchor: Array = idx["anchor"]
	var sc := 1.0 / float(idx.get("scale", 2.0))
	var names: Array = pieces.keys()
	names.sort()
	var tint := _wall_tint(lay)
	for sp in spots:
		var nm: String = names[int(sp["variant"])]
		var at: Array = pieces[nm]
		var d: Vector2i = sp["dir"]
		var s := Sprite2D.new()
		s.texture = _butt_sheet
		s.centered = false
		s.region_enabled = true
		s.region_rect = Rect2(float(at[0]), float(at[1]), float(frame[0]), float(frame[1]))
		s.flip_h = bool(sp["flip"])
		s.offset = -Vector2(float(anchor[0]), float(anchor[1])) - Vector2(0.0, BUTT_SORT / sc)
		s.scale = Vector2(sc, sc)
		var edge := Vector2(-16.0, 8.0) if d.y == 1 else Vector2(16.0, 8.0)   # half a cell from the rock cell's centre towards the floor
		s.position = _world.map_to_local(sp["rock"] as Vector2i) + edge + Vector2(0.0, BUTT_SORT)
		s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
		if tint != Color.WHITE:
			s.modulate = tint
		if WorldMap.see_through != null:
			s.material = WorldMap.see_through
		var cells: Array[Vector2i] = [sp["rock"], sp["floor"]]
		s.visible = _any_shown(cells)
		_world.add_child(s)
		_items.append({"sprite": s, "cells": cells})


func _any_shown(cells: Array[Vector2i]) -> bool:
	for c in cells:
		if _world.is_shown(c):
			return true
	return false


func _process(delta: float) -> void:
	_recheck -= delta
	if _recheck > 0.0:
		return
	_recheck = 0.5
	for it in _items:
		var s: Sprite2D = it["sprite"]
		if not s.visible and _any_shown(it["cells"]):
			s.visible = true


func _exit_tree() -> void:
	for it in _items:
		if is_instance_valid(it["sprite"]):
			(it["sprite"] as Sprite2D).queue_free()
	_items.clear()
