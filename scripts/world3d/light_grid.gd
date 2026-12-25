class_name LightGrid
extends Node
## Live flames that light the ground and stop at walls: a flat map of light round the hero, drawn by the graphics chip
## (docs/plans/world_rebuild/GUIDE.md 3.3). Everything drawn with set_lit or w3_actor reads it. Only live flames and the spills of
## doors and windows belong here, never a set's own inside lamps.

const AREA := 24.0  # units along one side
const EDGE := 3.0  # units the wall map reaches further on every side
const MOST := 32
const BOUNCE := 0.55

var _fresh := 2  # drawings that may not look at the one before
var rate := 60.0  # drawings a second (the quality step)
var strength := 1.0
var day := 0.0  # how bright the sky is; while no lamp comes near a fifth of it, the grid is drawn four times less often
var texels := 128

var _views: Array[SubViewport] = []
var _mats: Array[ShaderMaterial] = []
var _turn := 0
var _lamps := {}  # number -> {at: Vector2, colour: Vector3, reach, flame, lit}
var _next := 1
var _walls := {}  # owner -> Array[Rect2] in units
var _bounds := {}  # the same keys -> one rectangle round all of them
var _calm := false
var _wall_image: Image
var _wall_picture: ImageTexture
var _wall_corner := Vector2.INF
var _corner := Vector2.INF
var _drawn_corner := Vector2.INF
var _wait := 0.0
var spent_usec := 0  # script time of the last step


func _init(size := 128) -> void:
	texels = size


func _ready() -> void:
	_make_views()


## Another number of texels along one side (the quality step).
func resize(size: int) -> void:
	if size == texels:
		return
	texels = size
	if _views.is_empty():
		return
	for i in _views.size():  # the same pictures, larger or smaller: the shaders keep hold of them
		_views[i].size = Vector2i(texels, texels)
		(_views[i].get_child(0) as ColorRect).size = Vector2(texels, texels)
		_mats[i].set_shader_parameter("texels", float(texels))
	_fresh = 2
	_wait = 0.0
	_wall_corner = Vector2.INF
	_drawn_corner = Vector2.INF


func _make_views() -> void:
	for i in 2:
		var v := SubViewport.new()
		v.size = Vector2i(texels, texels)
		v.use_hdr_2d = true
		v.disable_3d = true
		v.render_target_update_mode = SubViewport.UPDATE_DISABLED
		v.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
		var r := ColorRect.new()
		r.size = Vector2(texels, texels)
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/light_grid.gdshader")
		m.set_shader_parameter("texels", float(texels))
		r.material = m
		v.add_child(r)
		add_child(v)
		_views.append(v)
		_mats.append(m)
	for i in 2:
		_mats[i].set_shader_parameter("before", _views[1 - i].get_texture())


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("w3_grid_rect", Vector4(0, 0, 1.0 / AREA, 0.0))


## A live flame at `at` (x, z in units). `flame` is how wide its bright middle is. Returns its number.
func add(at: Vector2, colour: Color, reach: float, flame := 1.1) -> int:
	var c := Vector3(colour.r, colour.g, colour.b)
	_lamps[_next] = {"at": at, "colour": c, "reach": reach, "flame": flame, "lit": 1.0}
	_next += 1
	return _next - 1


func move(number: int, at: Vector2, reach := -1.0) -> void:
	if _lamps.has(number):
		_lamps[number].at = at
		if reach > 0.0:
			_lamps[number].reach = reach


func tint(number: int, colour: Color) -> void:
	if _lamps.has(number):
		_lamps[number].colour = Vector3(colour.r, colour.g, colour.b)


func remove(number: int) -> void:
	_lamps.erase(number)


## The walls of one building or fence, as rectangles in units, at least 0.3 thick. Call again when a door opens.
func set_walls(owner_key: Variant, rects: Array[Rect2]) -> void:
	if rects.is_empty():
		clear_walls(owner_key)
		return
	var all := rects[0]
	for q in rects:
		all = all.merge(q)
	_walls[owner_key] = rects
	_bounds[owner_key] = all
	_wall_corner = Vector2.INF


func clear_walls(owner_key: Variant) -> void:
	if _walls.erase(owner_key):
		_bounds.erase(owner_key)
		_wall_corner = Vector2.INF


## Iso3D.origin has moved: all places go by `by`, and the picture drawn last is laid down there again, so the light stands still.
func shift(by: Vector2) -> void:
	for k: int in _lamps:
		_lamps[k].at += by
	for k: Variant in _walls:
		var moved: Array[Rect2] = []
		for r: Rect2 in _walls[k]:
			moved.append(Rect2(r.position + by, r.size))
		_walls[k] = moved
		_bounds[k] = Rect2((_bounds[k] as Rect2).position + by, (_bounds[k] as Rect2).size)
	if _wall_corner != Vector2.INF:
		_wall_corner += by
	if _drawn_corner != Vector2.INF:
		_drawn_corner += by
		RenderingServer.global_shader_parameter_set("w3_grid_rect", Vector4(_drawn_corner.x, _drawn_corner.y, 1.0 / AREA, strength))


## `middle`: the hero's place (x, z). Call every frame.
func step(delta: float, middle: Vector2) -> void:
	var t0 := Time.get_ticks_usec()
	_wait -= delta
	if _wait > 0.0 or _views.is_empty():
		return
	_wait = maxf(0.0, _wait + (4.0 if _calm else 1.0) / rate)
	var texel := AREA / texels
	_corner = ((middle - Vector2.ONE * AREA / 2.0) / texel).floor() * texel  # whole texels, or the light swims
	if _wall_corner == Vector2.INF or _far(_corner - _wall_corner - Vector2.ONE * EDGE) > 2.0:
		_draw_walls(texel)
	var m := _mats[_turn]
	var wide := AREA + EDGE * 2.0
	m.set_shader_parameter("wall_at", Vector4((_corner.x - _wall_corner.x) / wide, (_corner.y - _wall_corner.y) / wide, AREA / wide, AREA / wide))
	m.set_shader_parameter("moved", Vector2.ZERO if _drawn_corner == Vector2.INF else (_corner - _drawn_corner) / AREA)
	m.set_shader_parameter("bounce", 0.0 if _fresh > 0 else BOUNCE)  # a new picture holds rubbish until it is drawn once
	_fresh = maxi(0, _fresh - 1)
	_send_lamps(m, middle, delta)
	_views[_turn].render_target_update_mode = SubViewport.UPDATE_ONCE
	RenderingServer.global_shader_parameter_set("w3_grid", _views[_turn].get_texture())
	RenderingServer.global_shader_parameter_set("w3_grid_rect", Vector4(_corner.x, _corner.y, 1.0 / AREA, strength))
	_drawn_corner = _corner
	_turn = 1 - _turn
	spent_usec = Time.get_ticks_usec() - t0


func _send_lamps(m: ShaderMaterial, middle: Vector2, delta: float) -> void:
	var near: Array = []
	var best := 0.0
	for k: int in _lamps:
		var l: Dictionary = _lamps[k]
		var c: Vector3 = l.colour
		var power := maxf(c.x, maxf(c.y, c.z))
		if power < 0.004:
			l.lit = 0.0
			continue
		var far: float = maxf(0.0, (l.at as Vector2).distance_to(middle) - AREA * 0.5)
		if far < l.reach:
			best = maxf(best, power)
			near.append([(l.colour as Vector3).length() * l.reach / (1.0 + (l.at as Vector2).distance_to(middle)), l])
		else:
			l.lit = 0.0
	_calm = best < 0.2 * day
	near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	var place: Array[Vector4] = []
	var tone: Array[Vector4] = []
	for i in near.size():
		var l: Dictionary = near[i][1]
		l.lit = move_toward(l.lit, 1.0 if i < MOST - 4 or near.size() <= MOST else 0.0, delta / 0.3)  # the weakest of too many fade out
		if place.size() < MOST and l.lit > 0.0:
			var p: Vector2 = (l.at - _corner) / AREA
			var c: Vector3 = l.colour * l.lit
			place.append(Vector4(p.x, p.y, l.reach / AREA, l.flame / AREA))
			tone.append(Vector4(c.x, c.y, c.z, 0.0))
	m.set_shader_parameter("count", place.size())
	while place.size() < MOST:
		place.append(Vector4.ZERO)
		tone.append(Vector4.ZERO)
	m.set_shader_parameter("lamp", place)
	m.set_shader_parameter("tone", tone)


func _draw_walls(texel: float) -> void:
	_wall_corner = _corner - Vector2.ONE * EDGE
	var n := int(round((AREA + EDGE * 2.0) / texel))
	_wall_image = Image.create(n, n, false, Image.FORMAT_R8)
	var here := Rect2(_wall_corner, Vector2.ONE * (AREA + EDGE * 2.0))
	for k: Variant in _walls:
		if not here.intersects(_bounds[k]):
			continue
		for r: Rect2 in _walls[k]:
			if not here.intersects(r):
				continue
			var a := ((r.position - _wall_corner) / texel).round()
			var b := ((r.end - _wall_corner) / texel).round()
			var q := Rect2i(Vector2i(a), Vector2i(maxi(1, int(b.x - a.x)), maxi(1, int(b.y - a.y)))).intersection(Rect2i(0, 0, n, n))
			if q.has_area():
				_wall_image.fill_rect(q, Color.WHITE)
	if _wall_picture != null and _wall_picture.get_width() == n:
		_wall_picture.update(_wall_image)
		return
	_wall_picture = ImageTexture.create_from_image(_wall_image)
	for m in _mats:
		m.set_shader_parameter("walls", _wall_picture)


func _far(v: Vector2) -> float:
	return maxf(absf(v.x), absf(v.y))


## Does a wall stand here, by the wall map as it is now?
func wall_at(at: Vector2) -> bool:
	if _wall_image == null:
		return false
	var p := Vector2i(((at - _wall_corner) / (AREA / texels)).floor())
	return Rect2i(Vector2i.ZERO, _wall_image.get_size()).has_point(p) and _wall_image.get_pixelv(p).r > 0.5


## The lamps as they are handed over: [{at, colour, reach, ...}] (tests).
func lamps() -> Array:
	return _lamps.values()


## The light on the ground at a place, read back from the last drawing (slow: for tests and pictures only).
func look(at: Vector2) -> Color:
	var im := _views[1 - _turn].get_texture().get_image()
	var p := Vector2i(((at - _drawn_corner) / AREA * texels).floor())
	return im.get_pixelv(p.clamp(Vector2i.ZERO, Vector2i.ONE * (texels - 1)))
