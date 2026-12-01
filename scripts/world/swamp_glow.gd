class_name SwampGlow
extends Node2D
## Night glow of the swamp's glowing plants (glow_mushroom, glow_reed): an additive red glow sprite on each
## one in view (rendered with the plants by tools/blender/swamp_flora.py, same frame as the day sprite) and a
## small red LightGlow pool on the ground round it. Only at dusk and night (Lighting.night); by day nothing is
## made, so the cost is zero. The plants stay ordinary tiles of the swamp sheet; this node only follows the
## cells of WorldMap.objects in view, once a second. Never touches the TileSet.

const SHEETS := {
	"glow_mushroom": {"tex": "res://assets/rendered/swamp_glow_mushroom.png", "ground": Vector2(120, 176), "tint": Color(1.0, 1.0, 1.0)},
	"glow_reed": {"tex": "res://assets/rendered/swamp_glow_reed.png", "ground": Vector2(120, 200), "tint": Color(1.0, 0.55, 0.62)},
}  # (ground = the cell-centre pixel of the 240-px frame: width / 2, height - the frame's base)
const CONFIG := {
	"scan_s": 1.0, "max_plants": 36, "margin": 160.0,
	"pool_radius": 38.0, "pool_energy": 0.6, "pool_lift": 10.0, "strength": 0.5, "max_boost": 5.0,
}
const RED := Color(1.0, 0.24, 0.16)

var _world: WorldMap
var _plants: Dictionary = {}  # cell -> Sprite2D (with its LightGlow child)
var _textures: Dictionary = {}  # name -> Texture2D
var _atlas: Dictionary = {}  # atlas coords -> name
var _material: CanvasItemMaterial
var _clock := 0.0


func setup(world: WorldMap) -> void:
	_world = world
	_material = CanvasItemMaterial.new()
	_material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_material.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED  # 2D lights must not brighten the empty texels
	set_process(true)


func _ensure_ready() -> bool:
	if not _atlas.is_empty():
		return true
	if not TerrainArt.swamp_ready:
		return false
	for name: String in SHEETS:
		if not TerrainArt.swamp_frames.has(name) or not ResourceLoader.exists(String(SHEETS[name]["tex"])):
			continue
		_textures[name] = load(String(SHEETS[name]["tex"])) as Texture2D
		_atlas[TerrainArt.swamp_cell(name)] = name
	return not _atlas.is_empty()


func _process(delta: float) -> void:
	var n := Lighting.night
	if n <= 0.02:
		if not _plants.is_empty():
			_clear()
		_clock = CONFIG["scan_s"]  # (scan at once when the dusk comes)
		return
	_clock += delta
	if _clock >= float(CONFIG["scan_s"]):
		_clock = 0.0
		step_scan()
	_apply(n)


## The strength of the sprites follows the night; the world's CanvasModulate (deep blue, almost no red) is
## divided out so the red glow reads as drawn.
func _apply(n: float) -> void:
	var amb := Lighting.ambient
	var gain := float(CONFIG["strength"]) * clampf(n, 0.0, 1.0)
	var boost := Color(
		minf(1.0 / maxf(amb.r, 0.01), float(CONFIG["max_boost"])),
		0.6 * minf(1.0 / maxf(amb.g, 0.01), float(CONFIG["max_boost"])),
		0.5 * minf(1.0 / maxf(amb.b, 0.01), float(CONFIG["max_boost"])), gain)  # (g and b held back: a red glow, not a white core)
	for s: Sprite2D in _plants.values():
		s.modulate = boost * (s.get_meta("tint") as Color)
		s.modulate.a = gain


## Makes sprites (and lights) for the glowing plants in view and drops those that left it. Callable from tests.
func step_scan() -> void:
	if _world == null or not _ensure_ready():
		return
	var view := Rect2()
	var vp := get_viewport()
	if vp != null:
		view = (vp.get_canvas_transform().affine_inverse() * Rect2(Vector2.ZERO, vp.get_visible_rect().size)).grow(float(CONFIG["margin"]))
	var centre := view.get_center()
	var want: Array = []  # [distance, cell, name]
	for coords: Vector2i in _atlas:
		for cell: Vector2i in _world.objects.get_used_cells_by_id(TerrainArt.SWAMP_SOURCE, coords):
			var pos := _world.map_to_local(cell)
			if view.has_area() and not view.has_point(to_global(pos)):
				continue
			want.append([pos.distance_squared_to(to_local(centre)), cell, _atlas[coords]])
	want.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	if want.size() > int(CONFIG["max_plants"]):
		want.resize(int(CONFIG["max_plants"]))
	var keep := {}
	for w: Array in want:
		keep[w[1]] = true
		if not _plants.has(w[1]):
			_plants[w[1]] = _make(w[1], String(w[2]))
	for cell: Vector2i in _plants.keys():
		if not keep.has(cell):
			(_plants[cell] as Sprite2D).queue_free()
			_plants.erase(cell)


func _make(cell: Vector2i, name: String) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = _textures[name]
	s.centered = false
	s.offset = -Vector2(SHEETS[name]["ground"])
	# A child of the objects layer (scaled like its tiles), sorted with them: just after its own plant, so trees and
	# things in front hide it.
	var lay := _world.objects
	var org := float(lay.y_sort_origin)
	s.position = lay.map_to_local(cell) + Vector2(0, org + 0.5)
	s.offset -= Vector2(0, org + 0.5)
	s.set_meta("tint", SHEETS[name]["tint"])
	s.material = _material
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	lay.add_child(s)
	var g := Lighting.add(s, float(CONFIG["pool_radius"]), RED, Vector2(0, -float(CONFIG["pool_lift"]) / lay.scale.y), 0.0, float(CONFIG["pool_energy"]))
	g.scale = Vector2.ONE / lay.scale  # (the light's size is in world pixels, not the layer's)
	return s


func _clear() -> void:
	for s: Sprite2D in _plants.values():
		s.queue_free()
	_plants.clear()


## Number of glow sprites alive (tests).
func plant_count() -> int:
	return _plants.size()
