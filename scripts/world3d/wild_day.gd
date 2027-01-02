class_name WildDay
extends Node3D
## The day in the open country (S4-10), only to look at: butterflies roam the meadows. (Approved by the owner, 1 January 2027. Shafts of sun he refused: "Remove sunbeams
## from game". Never build them again.)
## AmbientLife owns this; numbers in data/world3d/ambient.json, "wild_day".
## --wildday=0 switches it off.

const LOOK := 0.5  # seconds from one look round to the next

static var on := -1

var view: World3DView
var _butterflies: MultiMeshInstance3D
var _wait := 0.0
var _looked := Vector2i(1 << 30, 0)
var _bright := 0.0


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--wildday=0" in OS.get_cmdline_user_args())
	return on == 1


static func cfg() -> Dictionary:
	return AmbientLife.cfg().wild_day


func setup(the_view: World3DView) -> void:
	name = "WildDay"
	view = the_view
	_butterflies = _many(int(cfg().butterflies.most), _wings(), "fx_butterfly")


func _many(most: int, mesh: Mesh, shader: String) -> MultiMeshInstance3D:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = mesh
	mm.instance_count = most
	mm.visible_instance_count = 0
	var mi := MultiMeshInstance3D.new()
	mi.name = shader
	mi.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/world3d/%s.gdshader" % shader)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visible = false
	mi.custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))
	add_child(mi)
	return mi


static func _wings() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	for s: float in [-1.0, 1.0]:
		for q: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 0), Vector2(1, 1), Vector2(0, 1)]:
			st.set_uv(q)
			st.set_normal(Vector3.UP)
			st.add_vertex(Vector3(s * (q.x * 0.155 + 0.0001), 0.0, (q.y - 0.5) * 0.17))
	return st.commit()


## How much of a fair day it is, 0 to 1: nothing flies at night or in the rain.
func _fair() -> float:
	var sun: Vector3 = view.clock.now.get("sun", Vector3.ZERO)
	var wet := view.weather.wetness if view.weather != null else 0.0
	var cloud := view.weather.cloud_shadow if view.weather != null else 0.0
	return smoothstep(0.35, 0.9, sun.dot(Vector3(0.30, 0.55, 0.15))) * (1.0 - smoothstep(0.05, 0.3, wet)) * (1.0 - 0.6 * cloud)


func step(delta: float, fine: bool) -> void:
	_wait -= delta
	var fair := _fair() if fine else 0.0
	if _wait <= 0.0:
		_wait = LOOK
		var cell := view.hero.cell
		if cell != _looked or absf(fair - _bright) > 0.05:
			_looked = cell
			_bright = fair
			_choose_butterflies(cell, fair)


func _scene(place: Vector2, up := 0.0) -> Vector3:
	return Vector3(place.x - Iso3D.origin.x, view.foot_at(place) + up, place.y - Iso3D.origin.y)


# --- butterflies ---------------------------------------------------------------------------------------------------------------

func _choose_butterflies(cell: Vector2i, fair: float) -> void:
	var gen := view.world.generator
	var mm := _butterflies.multimesh
	var n := 0
	var c: Dictionary = cfg().butterflies
	var far := int(c.reach)
	if fair > 0.2:
		for i in (far * 2 + 1) * (far * 2 + 1):
			var q := cell + Vector2i(i % (far * 2 + 1) - far, i / (far * 2 + 1) - far)
			if n >= mm.instance_count or gen.cell_random(q, 171) > float(c.share) * (0.4 + 2.2 * smoothstep(0.45, 0.7, gen.region_value(q * 4, 11))):
				continue
			if gen.biome_at(q) != WorldGenerator.Biome.MEADOW or not gen.tile_at(q) in [WorldGenerator.Tile.GRASS, WorldGenerator.Tile.TALL_GRASS] or WoodLayer.depth(gen, q) > 0.0:
				continue
			mm.set_instance_transform(n, Transform3D(Basis.IDENTITY, _scene(Vector2(q) + Vector2(0.5, 0.5))))
			mm.set_instance_custom_data(n, Color(gen.cell_random(q, 172), gen.cell_random(q, 173), gen.cell_random(q, 174), gen.cell_random(q, 175)))
			n += 1
	mm.visible_instance_count = n
	_butterflies.visible = n > 0


func shift(_by: Vector3) -> void:
	_looked = Vector2i(1 << 30, 0)  # (everything is set anew)
	_wait = 0.0
