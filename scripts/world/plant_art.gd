class_name PlantArt
extends RefCounted
## The voxel plant sprites (owner 2026-12-20, 1/168 voxels: assets/rendered/plants4/crops, trees, wild, fields; made by
## tools/blender/farm_vox168.py) and the placeholder frames borrowed from the desert flora sheet ("flora:<name>": the
## date palm and the prickly pear, owner 2026-12-20). Sheets are at art scale 2 (drawn at half size). A plants4 sprite's
## anchor is its model's origin: the north-west corner of its footprint (cells u 0..n, v -n..0 from it), so a plant on
## cells `at` .. `at` + n - 1 is placed with its anchor on the corner (at.x - 0.5, at.y + n - 0.5); a flora frame's
## anchor is its foot, placed on the footprint's centre, drawn at full size as the world's desert flora is.

const SHEETS := ["crops", "trees", "wild", "fields"]
const DIR := "res://assets/rendered/plants4/"
const FLORA_JSON := "res://assets/rendered/desert_flora.json"
const FLORA_PNG := "res://assets/rendered/desert_flora.png"
const ART_SCALE := 2.0

static var _pieces := {}  # id -> {tex, rect: Rect2, anchor: Vector2, meta, foot: bool}
static var _shadows := {}  # piece id -> the same, from the "<sheet>_shadow" sheets (drawn multiplied on the ground)
static var _loaded := false
static var _mul: ShaderMaterial = null


static func _load() -> void:
	if _loaded:
		return
	_loaded = true
	for s: String in SHEETS:
		for shadow in [false, true]:
			var jpath := DIR + s + ("_shadow" if shadow else "") + ".json"
			if not FileAccess.file_exists(jpath):
				continue  # (the field tiles have no shadow sheet)
			var idx: Variant = GameData.load_json(jpath)
			if not (idx is Dictionary):
				continue
			var texs := {}
			for pg: Array in (idx as Dictionary).get("pages", []):
				var path := DIR + String(pg[0])
				texs[String(pg[0])] = load(path) if ResourceLoader.exists(path) else null
			for id: String in ((idx as Dictionary).get("pieces", {}) as Dictionary):
				var m: Dictionary = idx["pieces"][id]
				var r: Array = m["rect"]
				var a: Array = m["anchor"]
				var e := {"tex": texs.get(String(m["page"])), "rect": Rect2(r[0], r[1], r[2], r[3]),
					"anchor": Vector2(a[0], a[1]), "meta": m, "foot": false}
				if shadow:
					_shadows[String(m.get("of", id.trim_suffix("_ground")))] = e
				else:
					_pieces[id] = e
	var fl: Variant = GameData.load_json(FLORA_JSON)
	if fl is Dictionary and ResourceLoader.exists(FLORA_PNG):
		var tex: Texture2D = load(FLORA_PNG)
		var cs := float((fl as Dictionary).get("cell", 128))
		for n: String in ((fl as Dictionary).get("frames", {}) as Dictionary):
			var f: Dictionary = fl["frames"][n]
			var c: Array = f["cell"]
			var sz: Array = f["size"]
			var g: Array = f["ground"]
			_pieces["flora:" + n] = {"tex": tex, "rect": Rect2(float(c[0]) * cs, float(c[1]) * cs, float(sz[0]) * cs, float(sz[1]) * cs),
				"anchor": Vector2(g[0], g[1]), "meta": {}, "foot": true, "scale": 1.0}


static func has(id: String) -> bool:
	_load()
	return _piece_id(id, Vector2i.ZERO) != ""


## The sheet piece that draws `id` at cell `at`: the id itself, or one of its shape variants `<id>_f0` / `<id>_f1` (the
## fruit trees and saplings), picked by the cell so neighbouring trees differ. "" when there is none.
static func _piece_id(id: String, at: Vector2i) -> String:
	if _pieces.has(id) and _pieces[id]["tex"] != null:
		return id
	var v := "%s_f%d" % [id, absi(at.x * 7 + at.y * 13) % 2]
	if _pieces.has(v) and _pieces[v]["tex"] != null:
		return v
	return id + "_f0" if _pieces.has(id + "_f0") and _pieces[id + "_f0"]["tex"] != null else ""


static func meta(id: String) -> Dictionary:
	_load()
	return (_pieces.get(id, {}) as Dictionary).get("meta", {})


## A sprite of piece `id` for a plant whose footprint (n x n cells) starts at cell `at`, placed in `world`'s
## coordinates (position = the sort point, the footprint's centre). Null when the art is missing.
static func sprite(world: WorldMap, id: String, at: Vector2i, n: int) -> Sprite2D:
	_load()
	var pid := _piece_id(id, at)
	if pid == "":
		return null
	var p: Dictionary = _pieces[pid]
	var centre := _centre(world, at, n)
	var s := Sprite2D.new()
	s.texture = p["tex"]
	s.region_enabled = true
	s.region_rect = p["rect"]
	s.centered = false
	var k := float(p.get("scale", 1.0 / ART_SCALE))
	s.scale = Vector2.ONE * k
	var anchor_at := centre if bool(p["foot"]) else _corner(world, at, n)
	s.position = centre
	s.offset = (anchor_at - centre) / k - (p["anchor"] as Vector2)
	return s


## The ground shadow of piece `id` (multiplied onto the ground, for a layer under the walkers), or null.
static func shadow(world: WorldMap, id: String, at: Vector2i, n: int) -> Sprite2D:
	_load()
	var pid := _piece_id(id, at)
	if pid == "" or not _shadows.has(pid) or _shadows[pid]["tex"] == null:
		return null
	var p: Dictionary = _shadows[pid]
	var s := Sprite2D.new()
	s.texture = p["tex"]
	s.region_enabled = true
	s.region_rect = p["rect"]
	s.centered = false
	s.scale = Vector2.ONE / ART_SCALE
	var corner := _corner(world, at, n)
	s.position = corner
	s.offset = -(p["anchor"] as Vector2)
	if _mul == null:
		_mul = ShaderMaterial.new()
		var sh := Shader.new()
		sh.code = Building.KitFx.SHADOW_SHADER  # (multiply by mix(1, rgb, a): the kit's shadow encoding)
		_mul.shader = sh
	s.material = _mul
	return s


## Screen point of the footprint's centre (cells at .. at + n - 1).
static func _centre(world: WorldMap, at: Vector2i, n: int) -> Vector2:
	var half := float(n - 1) * 0.5
	return world.map_to_local(at) + Vector2((half - half) * 32.0, (half + half) * 16.0)


## Screen point of the footprint's north-west corner (u = at.x - 0.5, v = at.y + n - 0.5): a plants4 sprite's anchor.
static func _corner(world: WorldMap, at: Vector2i, n: int) -> Vector2:
	var du := -0.5
	var dv := float(n) - 0.5
	return world.map_to_local(at) + Vector2((du - dv) * 32.0, (du + dv) * 16.0)
