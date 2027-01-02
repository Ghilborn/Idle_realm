class_name FrontLayer
extends Node3D
## What stands between the hero and the camera, drawn as a picture of its own and laid over the finished world once (front_layer.gdshader), so
## that ten trees fade exactly as one does and no dot is ever seen (the owner, 2026-12-27: "Fade approved as shown").
## Its camera is the world's camera, its lights and shaders the same, its picture as large. A thing is drawn in one of the two, never in both.
## Its light goes into the picture's colour, its distance into the alpha (front_depth.gdshader), so that a house before a tree still hides it.

const BIT := 1 << 19  # the VisualInstance3D layer that only this camera sees
## The layers of something that both pictures need: a light, or what only throws a shadow (a camera sees no light, and no shadow of a thing,
## that is not in its own layers).
const BOTH := 1 | BIT
const NONE := Vector2i(2, 2)
const REST := 10000  # ms without anything before him until the picture's memory is given back (24 bytes a point)
const AGAIN := 0.5  # units he may go before the loose things are looked through again

var trees := Rect2()  # where on the screen (ScreenSieve) the trees are that Plants3D has in it
var each_tree: Array[AABB] = []  # these and those that may be in it soon, in units (ShadowKeeper)
var each_wall: Array[AABB] = []
var walls := Rect2()  # and the city walls of WallLayer

var _port := SubViewport.new()
var _cam := Camera3D.new()
var _sheet := MeshInstance3D.new()
var _far := MeshInstance3D.new()  # writes the distance into the layer's alpha
var _stuff := ShaderMaterial.new()
var _loose: Array = []  # [the MultiMeshInstance3D of a chunk, the places of all its things, how far to the sides, how high, how many are taken out]
var _drawn := {}  # [mesh, material] -> MultiMeshInstance3D
var _looked := Vector3.INF
var _things := Rect2()  # where on the screen those are
var _each: Array[AABB] = []
var _last := 0  # when something last stood before him, in ms


func setup(main: Camera3D) -> void:
	name = "FrontLayer"
	main.cull_mask &= ~BIT
	_port.transparent_bg = true
	_port.size = NONE
	_port.use_hdr_2d = true  # (the light as it is, not yet turned into a picture)
	_port.msaa_3d = Viewport.MSAA_DISABLED
	_port.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_port.positional_shadow_atlas_size = 0
	add_child(_port)
	var film := Environment.new()
	film.background_mode = Environment.BG_COLOR
	film.background_color = Color(0, 0, 0, 0)
	film.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	film.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	_cam.environment = film
	_cam.cull_mask = BIT
	_cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	_port.add_child(_cam)
	_cam.current = true
	_stuff.shader = preload("res://shaders/world3d/front_layer.gdshader")
	_stuff.render_priority = 1  # after water and flames, before the mist
	_stuff.set_shader_parameter("layer", _port.get_texture())
	var far := ShaderMaterial.new()
	far.shader = preload("res://shaders/world3d/front_depth.gdshader")
	_card(_sheet, _stuff)
	_card(_far, far)
	_far.layers = BIT


## One that was never set up owns nothing yet: its parts would stay behind (tests).
func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:
		var parts: Array = [_cam, _port, _sheet, _far]
		for part: Variant in parts:
			if is_instance_valid(part) and (part as Node).get_parent() == null:
				part.free()


func _card(on_: MeshInstance3D, stuff: Material) -> void:
	on_.mesh = PlaneMesh.new()
	on_.material_override = stuff
	on_.extra_cull_margin = 1000.0
	on_.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	on_.visible = false
	add_child(on_)


## A MultiMeshInstance3D of a chunk, just filled with the things at `places`, which fade when they stand before him.
## `part_of`: the thing that it belongs to and goes with, if not itself (the light behind a hut's window).
func add(mi: MultiMeshInstance3D, places: Array, part_of: Mesh = null) -> void:
	var box := (part_of if part_of != null else mi.multimesh.mesh).get_aabb()
	_loose.append([mi, places, maxf(maxf(-box.position.x, box.end.x), maxf(-box.position.z, box.end.z)), box.end.y, 0])
	again()


func again() -> void:
	_looked = Vector3.INF


## The middle of the 3D world has moved by `by`.
func shift(by: Vector3) -> void:
	for mi: Node3D in [_sheet, _far] + _drawn.values():
		mi.position += by
	again()


## `r` with a thing of this size in it.
static func with(r: Rect2, foot: Vector3, side: float, high: float) -> Rect2:
	var at := ScreenSieve.on_screen(foot)
	var own := Rect2(at - Vector2(side, side * 0.5), Vector2(side * 2.0, side + high * 0.866)).grow(1.6)
	return r.merge(own) if r.has_area() else own


## The room that each thing in it fills, and each that may come into it soon.
func filled_by() -> Array[AABB]:
	return each_tree + _each + each_wall


static func filled(foot: Vector3, side: float, high: float) -> AABB:
	return AABB(foot - Vector3(side, 0.0, side), Vector3(side * 2.0, high, side * 2.0))


## Every frame, last of all. `main`: the world's camera. `at`: the hero's feet. `seen`: the world's picture in points.
func step(main: Camera3D, at: Vector3, seen: Vector2i) -> void:
	if at.distance_squared_to(_looked) > AGAIN * AGAIN:
		_gather(at)
	var all := trees.merge(_things) if trees.has_area() and _things.has_area() else trees if trees.has_area() else _things
	if walls.has_area():
		all = all.merge(walls) if all.has_area() else walls
	var unit := seen.y / main.size
	var eye := ScreenSieve.on_screen(main.global_position)
	var full := Vector2(seen) / unit
	var part := Rect2((all.position.x - eye.x) / full.x + 0.5, 0.5 - (all.end.y - eye.y) / full.y, all.size.x / full.x, all.size.y / full.y).intersection(Rect2(0, 0, 1, 1))
	var any := part.has_area()
	_sheet.visible = any
	_far.visible = any
	_port.render_target_update_mode = SubViewport.UPDATE_ALWAYS if any else SubViewport.UPDATE_DISABLED
	if not any:
		if _port.size != NONE and Time.get_ticks_msec() - _last > REST:
			_port.size = NONE
		return
	_last = Time.get_ticks_msec()
	if _port.size != seen:
		_port.size = seen
	_cam.size = main.size
	_cam.near = main.near
	_cam.far = main.far
	_cam.global_transform = main.global_transform
	_sheet.global_position = at
	_far.global_position = at
	var way := ScreenSieve.on_screen(at + Vector3.UP * 0.9) - eye
	for p: Array in [["part", Vector4(part.position.x, part.position.y, part.size.x, part.size.y)], ["middle", Vector2(seen) * 0.5 + Vector2(way.x, -way.y) * unit], ["unit", unit], ["deep", main.far - main.near]]:
		_stuff.set_shader_parameter(p[0], p[1])


## Takes what stands near the circle out of the chunks' MultiMeshes and puts it into those of the layer; the rest goes back.
func _gather(at: Vector3) -> void:
	_looked = at
	_things = Rect2()
	_each = []
	_loose = _loose.filter(func(l: Array) -> bool: return is_instance_valid(l[0]) and not (l[0] as Node).is_queued_for_deletion())
	var lists := {}
	for l: Array in _loose:
		var mi: MultiMeshInstance3D = l[0]
		var stay: Array = []
		var go: Array = []
		for t: Transform3D in l[1]:
			var here := (mi.global_transform if mi.is_inside_tree() else mi.transform) * t
			var size := t.basis.y.length()
			if SeeThrough.reaches(here.origin, l[2] * size, l[3] * size, at, AGAIN + 0.2 + ShadowKeeper.AHEAD):
				_each.append(filled(here.origin, l[2] * size, l[3] * size))
			if SeeThrough.reaches(here.origin, l[2] * size, l[3] * size, at, AGAIN + 0.2):
				go.append(t)
				_things = with(_things, here.origin, l[2] * size, l[3] * size)
				var key := [mi.multimesh.mesh, mi.material_override]
				if not lists.has(key):
					lists[key] = []
				lists[key].append(here)
			else:
				stay.append(t)
		if not go.is_empty() or l[4] > 0:
			for i in stay.size():
				mi.multimesh.set_instance_transform(i, stay[i])
			mi.multimesh.visible_instance_count = stay.size()
		l[4] = go.size()
	for key: Array in _drawn:
		_drawn[key].visible = lists.has(key)
	for key: Array in lists:
		if not _drawn.has(key):
			_drawn[key] = _node(key[0], key[1])
		var mm: MultiMesh = _drawn[key].multimesh
		if mm.instance_count < lists[key].size():
			mm.instance_count = lists[key].size() + 4
		mm.visible_instance_count = lists[key].size()
		for i in lists[key].size():
			mm.set_instance_transform(i, lists[key][i])


## The thing for the layer, and a copy that throws its shadow in both pictures.
func _node(mesh: Mesh, stuff: ShaderMaterial) -> MultiMeshInstance3D:
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = MultiMesh.new()
	mi.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	mi.multimesh.mesh = mesh
	mi.material_override = SeeThrough.inside(stuff)
	mi.layers = BIT
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.top_level = true
	add_child(mi)
	var dark := MultiMeshInstance3D.new()
	dark.multimesh = mi.multimesh
	dark.material_override = stuff
	dark.layers = BOTH
	dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	mi.add_child(dark)
	return mi
