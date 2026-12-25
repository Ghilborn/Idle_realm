class_name SkyClock
extends RefCounted
## Light that moves through the day: blends the moments of data/world3d/light.json and hands them to the shaders, the sun and
## the film look (docs/plans/world_rebuild/GUIDE.md 3.3, 5.5).

const FILE := "res://data/world3d/light.json"
const COLOURS := ["sky", "sun", "lift", "gain"]
const NUMBERS := ["lamps", "mist", "exposure"]

var sun: DirectionalLight3D
var environment: Environment
var live_sun := false  # a real sun with shadows (Medium quality and up)
var now := {}

var _moments: Array = []
var _graded := PackedFloat32Array()


func _init() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	_moments = d.moments


## Everything of one hour, 0 to 24: {sky, sun, lift, gain: Vector3, sun_dir: Vector3, lamps, mist, exposure: float}, and sky_in,
## sun_in, sun_dir_in for the rooms of finished sets.
func at(hour: float) -> Dictionary:
	var h := fposmod(hour, 24.0)
	var i := _moments.size() - 1
	while i > 0 and float(_moments[i].hour) > h:
		i -= 1
	if h < float(_moments[0].hour):
		i = _moments.size() - 1
	var a: Dictionary = _moments[i]
	var b: Dictionary = _moments[(i + 1) % _moments.size()]
	var t := smoothstep(0.0, 1.0, fposmod(h - float(a.hour), 24.0) / fposmod(float(b.hour) - float(a.hour), 24.0))
	var out := {}
	for k: String in COLOURS:
		out[k] = _vec(a[k]).lerp(_vec(b[k]), t)
	for k: String in NUMBERS:
		out[k] = lerpf(a[k], b[k], t)
	out["sun_dir"] = _way(a.sun_way, b.sun_way, t)
	for k: String in ["sky", "sun"]:
		out[k + "_in"] = _vec(a.inside[k]).lerp(_vec(b.inside[k]), t)
	out["sun_dir_in"] = _way(a.inside.sun_way, b.inside.sun_way, t)
	return out


func _way(a: Array, b: Array, t: float) -> Vector3:
	var way := Vector2(a[0], a[1]).lerp(Vector2(b[0], b[1]), t)
	var round_ := deg_to_rad(45.0 + way.x)
	var up := deg_to_rad(way.y)
	return Vector3(cos(round_) * cos(up), -sin(up), sin(round_) * cos(up))


func _vec(a: Array) -> Vector3:
	return Vector3(a[0], a[1], a[2])


func apply(d: Dictionary) -> void:
	now = d
	RenderingServer.global_shader_parameter_set("w3_sky", d.sky)
	RenderingServer.global_shader_parameter_set("w3_sun", d.sun)
	RenderingServer.global_shader_parameter_set("w3_sun_dir", d.sun_dir)
	RenderingServer.global_shader_parameter_set("w3_sky_in", d.sky_in)
	RenderingServer.global_shader_parameter_set("w3_sun_in", d.sun_in)
	RenderingServer.global_shader_parameter_set("w3_sun_dir_in", d.sun_dir_in)
	RenderingServer.global_shader_parameter_set("w3_live_sun", 1.0 if live_sun else 0.0)
	if sun != null:
		sun.visible = live_sun
		var c: Vector3 = d.sun
		var top := maxf(maxf(c.x, c.y), maxf(c.z, 0.001))
		sun.light_color = Color(c.x / top, c.y / top, c.z / top).linear_to_srgb()
		sun.light_energy = top
		sun.basis = Basis.looking_at(d.sun_dir, Vector3.UP)
	if environment != null:
		environment.tonemap_exposure = d.exposure
		environment.background_color = Color(d.sky.x * 0.08, d.sky.y * 0.08, d.sky.z * 0.10)
		_grade(d.lift, d.gain)


## The live sun or moon, with one shadow map over all that the camera can see.
static func make_sun() -> DirectionalLight3D:
	var s := DirectionalLight3D.new()
	s.shadow_enabled = true
	s.directional_shadow_mode = DirectionalLight3D.SHADOW_ORTHOGONAL
	s.directional_shadow_max_distance = Iso3D.FAR + Iso3D.DEEP
	s.directional_shadow_fade_start = 1.0
	s.directional_shadow_pancake_size = 0.0
	s.shadow_bias = 0.10
	s.shadow_normal_bias = 2.0
	s.shadow_blur = 1.2
	s.light_specular = 0.3  # (full shine turns red tiles pink and slate white)
	return s


## The film look (GUIDE.md 6.1): AgX, a little glow, a grade by a small lookup picture.
static func film() -> Environment:
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.ambient_light_source = Environment.AMBIENT_SOURCE_DISABLED
	e.tonemap_mode = Environment.TONE_MAPPER_AGX
	e.glow_enabled = true
	e.glow_intensity = 0.5
	e.glow_bloom = 0.05
	e.glow_hdr_threshold = 1.0
	e.adjustment_enabled = true
	e.adjustment_contrast = 1.12  # Blender's "AgX - Medium High Contrast", which the pictures of build_set.py use
	e.adjustment_saturation = 1.08
	return e


func _grade(lift: Vector3, gain: Vector3) -> void:
	var want := PackedFloat32Array([lift.x, lift.y, lift.z, gain.x, gain.y, gain.z])
	if _graded.size() == 6:
		var far := 0.0
		for i in 6:
			far = maxf(far, absf(want[i] - _graded[i]))
		if far < 0.002:
			return
	_graded = want
	var im := Image.create(64, 1, false, Image.FORMAT_RGB8)
	for x in 64:
		var v := x / 63.0
		var dark := (1.0 - v) * (1.0 - v)
		im.set_pixel(x, 0, Color(clampf(v * gain.x + lift.x * dark, 0, 1), clampf(v * gain.y + lift.y * dark, 0, 1), clampf(v * gain.z + lift.z * dark, 0, 1)))
	environment.adjustment_color_correction = ImageTexture.create_from_image(im)


## The soft dark edge over the whole screen, for a full-screen ColorRect under the HUD.
static func edge() -> ColorRect:
	var r := ColorRect.new()
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/edge.gdshader")
	r.material = m
	return r
