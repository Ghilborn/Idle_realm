class_name BuildingDesigns
extends RefCounted
## Procedural building designs baked in the approved voxel style (tools/blender/bake_buildings.py,
## data/building_designs.json): a whole building for a function (tavern, forge, house...), with
## its footprint, storeys and the furniture of every floor in its own grid: x along the front
## wall, y = 0 the front row, the door at x = w / 2 in the front wall. A design can face any of
## the four ways (the side its door is on: +y, +x, -y, -x); the baked exterior for that facing
## is the "buildings" sprite "<id>_<side>".

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json("res://data/building_designs.json")
	return _data


## A design for a building function (town.json id: tavern, blacksmith, house...), or {}.
## Only designs whose baked exterior is present are used.
static func pick(kind: String, rng: RandomNumberGenerator) -> Dictionary:
	var fits: Array = []
	for dz: Dictionary in data().get("designs", []):
		if String(dz.get("kind", "")) == kind and has_facing(String(dz["id"]), "+y"):
			fits.append(dz)
	if fits.is_empty():
		return {}
	return fits[rng.randi_range(0, fits.size() - 1)]


## The footprint of a design on a street running along x ("x") or y ("y").
static func size_on(dz: Dictionary, axis: String) -> Vector2i:
	return Vector2i(int(dz["w"]), int(dz["d"])) if axis == "x" else Vector2i(int(dz["d"]), int(dz["w"]))


## Outward direction of the front wall for a door side.
static func normal(side: String) -> Vector2i:
	match side:
		"+y": return Vector2i(0, 1)
		"-y": return Vector2i(0, -1)
		"+x": return Vector2i(1, 0)
	return Vector2i(-1, 0)


## Map cell of the design's grid cell (lx, ly) for a building on `rect` with its door on `side`
## (ly < 0 is outside, in front).
static func to_world(rect: Rect2i, side: String, lx: int, ly: int) -> Vector2i:
	match side:
		"+y": return Vector2i(rect.position.x + lx, rect.end.y - 1 - ly)
		"-y": return Vector2i(rect.end.x - 1 - lx, rect.position.y + ly)
		"+x": return Vector2i(rect.end.x - 1 - ly, rect.end.y - 1 - lx)
	return Vector2i(rect.position.x + ly, rect.position.y + lx)


# --- Baked sprites: one atlas per design and facing, loaded when a building needs it ------------

const LAYER_DIR := "res://assets/rendered/layers/"
static var _atlases: Dictionary = {}  # atlas name -> {sprite name: [texture, region, offset]}


## Is design `id` baked facing `side`?
static func has_facing(id: String, side: String) -> bool:
	return FileAccess.file_exists("%sbld_%s_%s.json" % [LAYER_DIR, id, side])


## [texture, region, offset from the anchor at 2x] of a baked sprite ("<id>_<side>", or with
## "_cutb" / "_cutf"), or [] if there is none.
static func sprite(sprite_name: String) -> Array:
	var base := sprite_name.trim_suffix("_cutb").trim_suffix("_cutf")
	var atlas := "bld_" + base
	if not _atlases.has(atlas):
		var entries := {}
		var f := FileAccess.open(LAYER_DIR + atlas + ".json", FileAccess.READ)
		if f != null:
			var m: Dictionary = JSON.parse_string(f.get_as_text())
			var pages: Array[Texture2D] = []
			for p: String in m.get("pages", []):
				pages.append(load(LAYER_DIR + p) as Texture2D)
			for n: String in m.get("anims", {}):
				var e: Array = (m["anims"][n] as Array)[0][0]
				if int(e[3]) > 0 and int(e[0]) < pages.size() and pages[int(e[0])] != null:
					entries[n] = [pages[int(e[0])], Rect2(e[1], e[2], e[3], e[4]), Vector2(e[5], e[6])]
		_atlases[atlas] = entries
	return (_atlases[atlas] as Dictionary).get(sprite_name, [])
