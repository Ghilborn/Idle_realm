class_name RockSection
extends WorldLayer3D
## One small stretch of mountain set by hand, version 6 of the mountains (docs/plans/world_rebuild, S5-07). A SAMPLE: only with --mountains3d=6;
## without it nothing here is made. Its pieces (tools/world3d/pieces/rock_kit.py) and trees stand where data/world3d/rock_section.json says.
## Nobody is stopped by these rocks: the game's own ground does not know them.

const FILE := "res://data/world3d/rock_section.json"
const KIT := "res://assets/world3d/pieces/mk_kit.json"
const SPRUCE := "tr_spruce_a"
const FLOWER := "flower_"  # flower_0 to flower_3: ScatterLayer's
const FAR_VIEW := 24.0  # units high the picture is from which the far meshes do
const LOW := 0.9  # units: what is no higher throws no shadow (it would cost a draw for each kind)
const MOVE := 1.0  # units the camera may go before it is chosen again what to draw
const RIGHT := Vector2(0.70710678, -0.70710678)
const FRONT := Vector2(0.70710678, 0.70710678)

static var on := -1
static var _cfg := {}
static var _kit := {}
static var _under := {}  # cells wholly under a rock

var _things: Array = []  # [kind, transform in the world's own cells, foot, dice, frame in the picture, height]
var _many := {}  # kind -> MultiMeshInstance3D
var _throws := {}  # kind -> the same, only its shadow, by the far mesh
var _stuff: ShaderMaterial
var _dark: ShaderMaterial
var _needles: ShaderMaterial
var _seen := Vector3.INF
var _now := []


static func wanted() -> bool:
	if on < 0:
		on = int("--mountains3d=6" in OS.get_cmdline_user_args())
	return on == 1


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _cfg


## Of each rock: its triangles near and far with their limits, and the box it fills.
static func kit() -> Dictionary:
	if _kit.is_empty():
		_kit = JSON.parse_string(FileAccess.get_file_as_string(KIT))
	return _kit


static func _place(t: Dictionary) -> Vector2:
	return Vector2(cfg().cell[0], cfg().cell[1]) + Vector2(0.5, 0.5) + RIGHT * float(t.at[0]) + FRONT * float(t.at[1])


static func _basis(t: Dictionary) -> Basis:
	var s := float(t.scale)
	return Basis(Vector3.UP, PI * 0.25 + deg_to_rad(float(t.turn))) * Basis.from_scale(Vector3(s, s * float(t.get("tall", 1.0)), s))


## Does a rock of the section lie over this whole cell (no grass is drawn there)? `any`: or reach near it (no tree)?
static func covers(cell: Vector2i, any := false) -> bool:
	if _under.is_empty():
		for t: Dictionary in cfg().things:
			if not kit().has(t.piece):
				continue
			var k: Dictionary = kit()[t.piece]
			var b := _basis(t)
			var low := Vector2(k.low[0], k.low[2])
			var size := Vector2(k.high[0], k.high[2]) - low
			var flip := -1.0 if t.mirror else 1.0
			for y in ceili(size.y * 2.0):
				for x in ceili(size.x * 2.0):
					var p := Vector2(x + 0.5, y + 0.5) * 0.5
					var q := (p / size - Vector2(0.5, 0.5)) * 2.0
					var w := b * Vector3((low.x + p.x) * flip, 0.0, low.y + p.y)
					var c := Vector2i((_place(t) + Vector2(w.x, w.z)).floor())
					_under[c] = _under.get(c, false) or q.length() < 0.72
	return _under.has(cell) if any else _under.get(cell, false)


func setup(the_view: World3DView) -> void:
	super(the_view)
	_stuff = Ground3D.make_material().duplicate()
	_stuff.shader = preload("res://shaders/world3d/rock_kit.gdshader")
	_stuff.set_shader_parameter("rock_n", load("res://assets/world3d/pieces/mk_rock_n.png"))
	_stuff.set_shader_parameter("rock_c", load("res://assets/world3d/pieces/mk_rock_c.png"))
	_stuff.set_shader_parameter("grain", load("res://assets/world3d/pieces/mk_grain.png"))
	_stuff.set_shader_parameter("grey", 1.0 if "--rockgrey=1" in OS.get_cmdline_user_args() else 0.0)
	_dark = _stuff.duplicate()
	_dark.set_shader_parameter("inward", float(cfg().shadow_inward))
	_needles = Conifer3D.material().duplicate()
	var c: Array = cfg().spruce_tint
	_needles.set_shader_parameter("dye", Vector3(c[0], c[1], c[2]))
	_needles.set_shader_parameter("own", 1.0)
	for i in (cfg().things as Array).size():
		var t: Dictionary = cfg().things[i]
		var at := _place(t)
		var foot := Iso3D.up_of_px(world.generator.land_level(at - Vector2(0.5, 0.5)) * Heights.level_px())
		var kind: String = t.piece + (Mountains3D.MIRROR if t.mirror and kit().has(t.piece) else "")
		var where := Transform3D(_basis(t), Vector3(at.x, foot + float(t.up), at.y))
		_things.append([kind, where, foot, fposmod(i * 0.618034, 1.0), ScreenSieve.frame(where * _mesh(kind, false).get_aabb()), (where * _mesh(kind, false).get_aabb()).size.y])


static func _mesh(kind: String, far: bool) -> Mesh:
	if kind.begins_with(FLOWER):
		return ScatterLayer.flowers(int(kind.trim_prefix(FLOWER)))
	return Pieces3D.mesh_of(kind, int(far)) if kind.begins_with("tr_") else Mountains3D.mesh_of(kind, far)


func _material(kind: String, shadow: bool) -> Material:
	if kind.begins_with(FLOWER):
		return ScatterLayer.stuff()
	if kind == SPRUCE:
		return _needles
	return Pieces3D.leaf_material() if kind.begins_with("tr_") else (_dark if shadow else _stuff)


func shift(_by: Vector3) -> void:
	_seen = Vector3.INF


func step(_delta: float) -> void:
	if view.rig == null or not view.rig.camera.is_inside_tree():
		return
	var cam := view.rig.camera
	var picture := cam.get_viewport().get_visible_rect().size
	var way: Vector3 = view.clock.now.sun_dir if view.clock.live_sun else Vector3.ZERO
	var now := [cam.size, picture, way]
	if now == _now and cam.position.distance_squared_to(_seen) < MOVE * MOVE:
		return
	_now = now
	_seen = cam.position
	var o := Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)
	var half := Vector2(cam.size * 0.5 * picture.x / maxf(picture.y, 1.0), cam.size * 0.5) + Vector2.ONE * (MOVE + 0.3)
	var shown := Rect2(ScreenSieve.on_screen(cam.position + o) - half, half * 2.0)
	var fall := ScreenSieve.on_screen(Vector3(way.x, 0.0, way.z) / maxf(-way.y, 0.2)) - ScreenSieve.on_screen(Vector3.UP)
	var light := {}
	var dark := {}
	for t: Array in _things:
		var f: Rect2 = t[4]
		if shown.intersects(f):
			light.get_or_add(t[0], []).append(t)
		if way != Vector3.ZERO and float(t[5]) > LOW and shown.intersects(f.merge(Rect2(f.position + fall * float(t[5]) * 0.8, f.size))):
			dark.get_or_add(t[0], []).append(t)
	_show(light, _many, false, cam.size > FAR_VIEW, o)
	_show(dark, _throws, true, true, o)


func _show(lists: Dictionary, into: Dictionary, shadow: bool, far: bool, o: Vector3) -> void:
	for kind: String in into:
		into[kind].visible = lists.has(kind)
	for kind: String in lists:
		if not into.has(kind):
			var mi := MultiMeshInstance3D.new()
			mi.name = kind.replace(Mountains3D.MIRROR, "_m") + ("_shadow" if shadow else "")
			mi.multimesh = MultiMesh.new()
			mi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
			mi.multimesh.use_custom_data = true
			mi.material_override = _material(kind, shadow)
			mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY if shadow else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(mi)
			into[kind] = mi
		var mm: MultiMesh = into[kind].multimesh
		var mesh := _mesh(kind, far)
		if mm.mesh != mesh:
			mm.mesh = mesh
		mm.instance_count = lists[kind].size()
		for i in mm.instance_count:
			var t: Array = lists[kind][i]
			mm.set_instance_transform(i, Transform3D(t[1].basis, t[1].origin - o))
			mm.set_instance_custom_data(i, Color(t[2], t[3], t[5], float(kind.ends_with(Mountains3D.MIRROR))))


## Pieces and triangles drawn now, and those of their shadows.
func count() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for d: Dictionary in [_many, _throws]:
		var n := Vector2i.ZERO
		for mi: MultiMeshInstance3D in d.values():
			if mi.visible:
				n += Vector2i(mi.multimesh.instance_count, mi.multimesh.instance_count * mi.multimesh.mesh.get_faces().size() / 3)
		out.append(n)
	return out
