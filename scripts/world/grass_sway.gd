class_name GrassSway
extends RefCounted
## Wind and parting for the grass carpet, tall meadow grass and farm crops (shaders/grass_sway.gdshader).
## Logic only: a short trail of where the hero has been, each spot's push fading as an eased spring-back,
## so blades close behind the hero instead of snapping. Tunables: data/sway.json.

var cfg: Dictionary
var material: ShaderMaterial  # tall grass and crops (blades above the tile's diamond)
var carpet_material: ShaderMaterial  # the low carpet: the whole tile bends, harder, so it reads
var oasis_reeds_material: ShaderMaterial  # reused swamp reeds tinted lighter sunlit green for desert oases
var _trail: Array[Vector3] = []  # (x, y, age), newest first
var _last := Vector2(INF, INF)
var _reduced := false


static func load_config() -> Dictionary:
	return GameData.load_json("res://data/sway.json")


## Reduced motion (data flag or Settings "reduced_motion") means no sway at all: no materials, no cost.
func _init(config: Dictionary = {}) -> void:
	cfg = config if not config.is_empty() else load_config()
	_reduced = bool(cfg.get("reduced_motion", false)) or Settings.get_value("reduced_motion") == true
	if bool(cfg.get("enabled", true)) and not _reduced and not OS.get_cmdline_user_args().has("--nosway"):  # (--nosway: dev, for before/after shots)
		material = ShaderMaterial.new()
		material.shader = load("res://shaders/grass_sway.gdshader")
		var wind: Dictionary = cfg.get("wind", {})
		var push: Dictionary = cfg.get("push", {})
		material.set_shader_parameter("cell_px", float(TerrainArt.cell_px()))
		material.set_shader_parameter("wind_amp", float(wind.get("amp", 2.6)))
		material.set_shader_parameter("wind_on", 1.0)
		material.set_shader_parameter("wind_speed", float(wind.get("speed", 1.7)))
		material.set_shader_parameter("gust_speed", float(wind.get("gust_speed", 0.45)))
		material.set_shader_parameter("gust_scale", float(wind.get("gust_scale", 0.006)))
		var wd: Array = wind.get("dir", [1.0, 0.25])
		material.set_shader_parameter("wind_dir", Vector2(float(wd[0]), float(wd[1])))
		material.set_shader_parameter("radius", float(push.get("radius", 46.0)))
		material.set_shader_parameter("bend", float(push.get("bend", 15.0)))
		material.set_shader_parameter("flatten", float(push.get("flatten", 3.0)))
		material.set_shader_parameter("squash", float(push.get("squash", 0.5)))
		material.set_shader_parameter("base_v", float(push.get("base_v", 0.72)))
		material.set_shader_parameter("shade", float(push.get("shade", 0.1)))
		material.set_shader_parameter("pushers", PackedVector4Array(pushers_at(Vector2.ZERO, 0.0, false)))
		var c: Dictionary = cfg.get("carpet", {})
		carpet_material = material.duplicate() as ShaderMaterial
		carpet_material.set_shader_parameter("base_v", float(c.get("base_v", 1.0)))
		carpet_material.set_shader_parameter("still_from", float(TerrainArt.SWAMP_CARPET_FIRST))
		carpet_material.set_shader_parameter("h_pow", float(c.get("h_pow", 1.0)))
		carpet_material.set_shader_parameter("wind_amp", float(wind.get("amp", 2.6)) * float(c.get("wind_mul", 2.5)))
		carpet_material.set_shader_parameter("flatten", float(push.get("flatten", 3.0)) * float(c.get("flatten_mul", 2.0)))
		carpet_material.set_shader_parameter("bend", float(push.get("bend", 15.0)) * float(c.get("bend_mul", 1.6)))
		oasis_reeds_material = material.duplicate() as ShaderMaterial
	else:
		oasis_reeds_material = ShaderMaterial.new()
		oasis_reeds_material.shader = load("res://shaders/grass_sway.gdshader")
		oasis_reeds_material.set_shader_parameter("cell_px", float(TerrainArt.cell_px()))
		oasis_reeds_material.set_shader_parameter("wind_on", 0.0)
	var rt: Dictionary = DesertOases.data().get("oases", {}).get("reeds_tint", {})
	var rmul: Array = rt.get("mul", [1.18, 1.46, 1.04])
	var radd: Array = rt.get("add", [0.05, 0.11, 0.01])
	oasis_reeds_material.set_shader_parameter("oasis_tint_on", 1.0)
	oasis_reeds_material.set_shader_parameter("oasis_tint_mul", Vector3(float(rmul[0]), float(rmul[1]), float(rmul[2])))
	oasis_reeds_material.set_shader_parameter("oasis_tint_add", Vector3(float(radd[0]), float(radd[1]), float(radd[2])))


## Eased spring-back: 1 at once, then (1 + k t) e^(-k t): fast at first, no overshoot, exactly 0 at `life`.
static func spring(age: float, k: float, life: float) -> float:
	if age >= life:
		return 0.0
	var f := (1.0 + k * age) * exp(-k * age)
	var tail := (1.0 + k * life) * exp(-k * life)
	return maxf(0.0, (f - tail) / (1.0 - tail))


## Advance the trail: the hero is at `pos` (world pixels). A new spot is left every `spacing` pixels.
func step(delta: float, pos: Vector2) -> void:
	var t: Dictionary = cfg.get("trail", {})
	var spacing := float(t.get("spacing", 13.0))
	var life := float(t.get("life", 1.1))
	var cap := int(t.get("max", 8)) - 1
	for i in _trail.size():
		_trail[i].z += delta
	while not _trail.is_empty() and _trail[-1].z >= life:
		_trail.pop_back()
	if _last.distance_to(pos) > float(t.get("teleport", 220.0)):
		_trail.clear()  # a jump: no trail across the gap
		_last = pos
	if _last.distance_to(pos) >= spacing:
		_trail.push_front(Vector3(_last.x, _last.y, 0.0))
		_last = pos
		while _trail.size() > cap:
			_trail.pop_back()
	if material != null:
		var list := PackedVector4Array(pushers_at(pos, 1.0, true))
		var r := float(cfg.get("push", {}).get("radius", 56.0)) + 70.0  # + a tile: the vertex test is on the corners
		var lo := Vector2(INF, INF)
		var hi := Vector2(-INF, -INF)
		for p in list:
			if p.z > 0.001:
				lo = lo.min(Vector2(p.x, p.y))
				hi = hi.max(Vector2(p.x, p.y))
		var area := Vector4(lo.x - r, lo.y - r, hi.x + r, hi.y + r)
		for m: ShaderMaterial in [material, carpet_material, oasis_reeds_material]:
			if m != null:
				m.set_shader_parameter("pushers", list)
				m.set_shader_parameter("area", area)


## The shader's pusher list: the hero first, then the trail with its fading strengths.
func pushers_at(pos: Vector2, hero_strength: float, with_trail: bool) -> Array[Vector4]:
	var t: Dictionary = cfg.get("trail", {})
	var n := int(t.get("max", 8))
	var out: Array[Vector4] = []
	out.append(Vector4(pos.x, pos.y, hero_strength, 0.0))
	if with_trail:
		for s in _trail:
			out.append(Vector4(s.x, s.y, spring(s.z, float(t.get("k", 4.0)), float(t.get("life", 1.1))), 0.0))
	while out.size() < n:
		out.append(Vector4.ZERO)
	return out


func trail_size() -> int:
	return _trail.size()
