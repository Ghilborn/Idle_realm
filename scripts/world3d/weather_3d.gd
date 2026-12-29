class_name Weather3D
extends WorldLayer3D
## Five weather kinds (clear, cloudy, mist, rain, storm) for the 3D world (task S4-09, stages/stage_4.md).
## Visuals only: zero effect on gameplay rules, stamina, movement or combat.
## Drives:
##  - world-space lit 3D rain streaks (1 MultiMesh draw call, catches LightGrid street lamps & sky)
##  - ground/puddle raindrop splash rings (1 MultiMesh draw call, hugs Ground3D heights)
##  - low drifting mist & damp lantern haze (1-2 planes)
##  - Ground3D wetness & puddle reflections (`rain` uniform) and cloud shadows (`cloud_shadow`)
##  - `w3_wind` shader global (sways bushes, hedges, trees, grass, and vines)
##  - SkyClock lighting modulation & 0.15s storm lightning flash.

const FILE := "res://data/world3d/weather.json"
const KINDS: Array[String] = ["clear", "cloudy", "mist", "rain", "storm"]

const SHADER_RAIN := preload("res://shaders/world3d/fx_rain.gdshader")
const SHADER_SPLASH := preload("res://shaders/world3d/fx_rain_splashes.gdshader")
const SHADER_MIST := preload("res://shaders/world3d/fx_weather_mist.gdshader")
const VOL_NOISE_PATH := "res://shaders/world3d/fx_vol_noise.png"

static var _vol_noise_tex: ImageTexture

static var _cfg_cache: Dictionary = {}

var forced_kind: String = ""  # non-empty overrides deterministic schedule (e.g., --weather=rain)
var kind: String = "clear"
var prev_kind: String = "clear"
var blend: float = 1.0

var rain: float = 0.0
var wetness: float = 0.0
var mist: float = 0.0
var cloud_shadow: float = 0.0
var wind_strength: float = 0.28
var wind_gust: float = 0.35
var wind_dir: Vector2 = Vector2(0.90, -0.44)
var lightning_flash: float = 0.0

var _lightning_timer: float = 9.0
var _lightning_left: float = 0.0
var _last_slot: int = -1
var _time: float = 0.0
var _water_ring_cd: float = 0.0
var _live: bool = DisplayServer.get_name() != "headless"
var _last_step: int = -1

var _rain_node: MultiMeshInstance3D
var _rain_mat: ShaderMaterial
var _splash_node: MultiMeshInstance3D
var _splash_mat: ShaderMaterial
var _mist_nodes: Array[MeshInstance3D] = []
var _mist_mats: Array[ShaderMaterial] = []
var _max_streaks_step: int = 960
var _max_splashes_step: int = 220


static func cfg() -> Dictionary:
	if _cfg_cache.is_empty():
		var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(FILE))
		_cfg_cache = parsed as Dictionary if parsed is Dictionary else {}
	return _cfg_cache


static func reload_cfg() -> void:
	_cfg_cache = {}


## Deterministic weather choice from world seed, day, time slot, biome, and whether it is a town evening.
static func pick_weather(world_seed: int, day: int, slot: int, biome_key: String = "default", town_evening: bool = false) -> String:
	var data := cfg()
	var roll := _det_float([world_seed, "weather", day, slot, biome_key])
	if town_evening:
		var rain_p := float(data.get("town_evening_rain_chance", 0.20))
		if roll < rain_p:
			return "rain"
	var weights_all: Dictionary = data.get("weights", {})
	var w: Dictionary = weights_all.get(biome_key, weights_all.get("default", {"clear": 1.0}))
	var total := 0.0
	for k: String in KINDS:
		total += float(w.get(k, 0.0))
	if total <= 0.0:
		return "clear"
	var pick := _det_float([world_seed, "weather_kind", day, slot, biome_key]) * total
	var acc := 0.0
	for k: String in KINDS:
		acc += float(w.get(k, 0.0))
		if pick <= acc:
			return k
	return "clear"


## Modulates SkyClock's light dictionary for the current weather state (similar to SwampLayer.dim).
func dim(d: Dictionary) -> Dictionary:
	var ka := _preset(prev_kind)
	var kb := _preset(kind)
	var t := smoothstep(0.0, 1.0, blend)
	var sky_m := _vec3(ka.get("sky_mult", [1, 1, 1])).lerp(_vec3(kb.get("sky_mult", [1, 1, 1])), t)
	var sun_m := _vec3(ka.get("sun_mult", [1, 1, 1])).lerp(_vec3(kb.get("sun_mult", [1, 1, 1])), t)
	var exp_add := lerpf(float(ka.get("exposure_add", 0.0)), float(kb.get("exposure_add", 0.0)), t)
	var lamp_b := lerpf(float(ka.get("lamp_boost", 1.0)), float(kb.get("lamp_boost", 1.0)), t)

	var out := d.duplicate()
	var sky: Vector3 = out.sky * sky_m
	var sun: Vector3 = out.sun * sun_m
	if lightning_flash > 0.001:
		var data := cfg()
		sky += _vec3(data.get("lightning_sky_add", [0.72, 0.84, 1.15])) * lightning_flash
		sun += _vec3(data.get("lightning_sun_add", [1.85, 2.05, 2.55])) * lightning_flash
	out.sky = sky
	out.sun = sun
	out.exposure = float(out.exposure) + exp_add
	out.lamps = clampf(float(out.lamps) * lamp_b, 0.0, 1.25)
	return out


## Immediate or smooth weather switch (used by CLI --weather=..., tests, and schedule changes).
func set_weather(target: String, instant: bool = false) -> void:
	if not KINDS.has(target):
		return
	if instant:
		prev_kind = target
		kind = target
		blend = 1.0
		var p := _preset(target)
		rain = float(p.get("rain", 0.0))
		wetness = float(p.get("wet_target", 0.0))
		mist = float(p.get("mist", 0.0))
		cloud_shadow = float(p.get("cloud_shadow", 0.0))
		wind_strength = float(p.get("wind_strength", 0.28))
		wind_gust = float(p.get("wind_gust", 0.35))
		var wd: Array = p.get("wind_dir", [0.9, -0.44])
		wind_dir = Vector2(float(wd[0]), float(wd[1])).normalized()
		lightning_flash = 0.0
		_lightning_left = 0.0
		_apply_globals_and_materials(Vector3.ZERO, 0.0)
	elif target != kind:
		prev_kind = kind
		kind = target
		blend = 0.0


## Triggers a single crisp double-peak storm lightning flash immediately (used by storm schedule & visual verification).
func trigger_lightning() -> void:
	var data := cfg()
	_lightning_left = maxf(float(data.get("lightning_duration", 0.24)), 0.08)
	lightning_flash = 0.95


func setup(the_view: World3DView) -> void:
	super.setup(the_view)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--weather="):
			var w := a.get_slice("=", 1).to_lower()
			if KINDS.has(w):
				forced_kind = w
				set_weather(w, true)
	if _live:
		_build_visuals()


func _exit_tree() -> void:
	RenderingServer.global_shader_parameter_set("w3_wind", Vector4(0.9, -0.44, 0.35, 0.6))
	RenderingServer.global_shader_parameter_set("w3_rain", 0.0)
	if _live:
		Pieces3D.still_material().set_shader_parameter("blows", 0.0)
	if view != null and view.ground != null and view.ground.material != null:
		view.ground.material.set_shader_parameter("rain", 0.0)
		view.ground.material.set_shader_parameter("cloud_shadow", 0.0)


func step(delta: float) -> void:
	_time += delta
	var underground := hero != null and hero.in_dungeon()
	var indoors := false
	if view != null and hero != null:
		indoors = Upstairs.is_upstairs(hero.cell) or view.house_at(hero.cell) != null

	# 1. Update schedule from world seed/day/hour/biome unless forced.
	if forced_kind != "":
		if kind != forced_kind:
			set_weather(forced_kind, false)
	elif view != null and world != null and world.generator != null and hero != null and not underground:
		var day_sec := float(Life.data()["day_seconds"])
		var total_sec := hero.clock + hero.life.day_offset
		var day := int(floor(total_sec / maxf(day_sec, 1.0)))
		var hour := World3DView.hour_of(total_sec / maxf(day_sec, 1.0))
		var interval := maxf(float(cfg().get("change_interval_hours", 3.0)), 0.5)
		var slot := int(floor(hour / interval))
		var key_slot := day * 32 + slot
		if key_slot != _last_slot:
			_last_slot = key_slot
			var b := world.generator.biome_at(hero.cell)
			var b_key := "default"
			if b == WorldGenerator.Biome.SWAMP:
				b_key = "swamp"
			elif b == WorldGenerator.Biome.DESERT:
				b_key = "desert"
			var in_town := TerrainArt.town_at(world.generator, hero.cell) != null
			var evening := hour >= 18.0 or hour < 5.0
			var next_w := pick_weather(int(world.generator.world_seed), day, slot, b_key, in_town and evening)
			set_weather(next_w, _last_slot == key_slot and _time <= delta + 0.001)

	# 2. Smooth 5-game-minute transition between prev_kind and kind.
	var data := cfg()
	var trans_sec := maxf(float(data.get("transition_game_minutes", 5.0)) * 2.0, 1.0)  # ~10 real seconds for 5 game min
	if blend < 1.0:
		blend = minf(1.0, blend + delta / trans_sec)

	var ka := _preset(prev_kind)
	var kb := _preset(kind)
	var t := smoothstep(0.0, 1.0, blend)
	var target_rain := lerpf(float(ka.get("rain", 0.0)), float(kb.get("rain", 0.0)), t)
	var target_wet := lerpf(float(ka.get("wet_target", 0.0)), float(kb.get("wet_target", 0.0)), t)
	var target_mist := lerpf(float(ka.get("mist", 0.0)), float(kb.get("mist", 0.0)), t)
	cloud_shadow = lerpf(float(ka.get("cloud_shadow", 0.0)), float(kb.get("cloud_shadow", 0.0)), t)
	wind_strength = lerpf(float(ka.get("wind_strength", 0.28)), float(kb.get("wind_strength", 0.28)), t)
	wind_gust = lerpf(float(ka.get("wind_gust", 0.35)), float(kb.get("wind_gust", 0.35)), t)
	var wda: Array = ka.get("wind_dir", [0.9, -0.44])
	var wdb: Array = kb.get("wind_dir", [0.9, -0.44])
	wind_dir = Vector2(float(wda[0]), float(wda[1])).lerp(Vector2(float(wdb[0]), float(wdb[1])), t).normalized()

	rain = 0.0 if underground else target_rain
	mist = 0.0 if underground else target_mist

	# 3. Wetness rises over ~60s in rain and dries slowly over ~180s.
	var wet_goal := 0.0 if underground else target_wet
	if wetness < wet_goal:
		var rate := 1.0 / maxf(float(data.get("rain_wet_seconds", 60.0)), 1.0)
		wetness = minf(wet_goal, wetness + delta * rate)
	elif wetness > wet_goal:
		var dry_rate := 1.0 / maxf(float(data.get("rain_dry_seconds", 180.0)), 1.0)
		wetness = maxf(wet_goal, wetness - delta * dry_rate)

	# 4. Storm lightning (0.15s flash).
	var storm_on := bool(kb.get("lightning", false)) and blend > 0.5 and not underground
	if storm_on:
		if _lightning_left > 0.0:
			_lightning_left = maxf(0.0, _lightning_left - delta)
			var dur := maxf(float(data.get("lightning_duration", 0.15)), 0.05)
			var u := 1.0 - _lightning_left / dur
			# Crisp double-peak lightning strike profile.
			lightning_flash = sin(u * PI) * (0.75 + 0.25 * sin(u * PI * 3.0))
		else:
			lightning_flash = 0.0
			_lightning_timer -= delta
			if _lightning_timer <= 0.0:
				_lightning_left = float(data.get("lightning_duration", 0.15))
				var iv: Array = data.get("lightning_interval", [7.5, 16.0])
				var r := _det_float([int(_time * 10.0), "bolt", _last_slot])
				_lightning_timer = lerpf(float(iv[0]), float(iv[1]), r)
	else:
		_lightning_left = 0.0
		lightning_flash = 0.0

	var focus := Vector3.ZERO
	var base_y := 0.0
	if view != null and hero != null:
		focus = view.place_of(hero)
		base_y = view.foot_at(Vector2(focus.x, focus.z) + Vector2(Iso3D.origin))

	# 5. Procedural GPU raindrop rings on water surfaces are driven directly by `w3_rain` in water.gdshader!
	_apply_globals_and_materials(focus, base_y, indoors or underground)


func _apply_globals_and_materials(focus: Vector3, base_y: float, suppress_outside: bool = false) -> void:
	# Long 3-5s storm gust plateau: ramps up sharply (~0.7s), HOLDS bent over & buffeting (~3.8s), then releases (~0.9s) into a brief lull!
	var eff_wind := wind_strength
	if wind_gust > 0.65 and wind_strength > 0.72:
		var storm_k := clampf((wind_strength - 0.72) / 0.45, 0.0, 1.0)
		var cyc := fmod(_time, 6.2)
		var plateau := smoothstep(0.15, 0.85, cyc) * (1.0 - smoothstep(4.55, 5.45, cyc))
		var ripple := 0.08 * sin(_time * 4.7) + 0.05 * sin(_time * 9.3)
		eff_wind = wind_strength * lerpf(1.0, 0.50 + 1.05 * plateau + ripple * plateau, storm_k)
	RenderingServer.global_shader_parameter_set("w3_wind", Vector4(wind_dir.x, wind_dir.y, eff_wind, wind_gust))
	var wet_out := 0.0 if (hero != null and hero.in_dungeon()) else wetness
	RenderingServer.global_shader_parameter_set("w3_rain", wet_out)
	if _live:
		# Bushes, hedges and flower beds stay calm in clear weather, sway gently in breeze, and hold bent in storm gusts.
		var bush_blow := smoothstep(0.32, 0.72, eff_wind) * (1.0 + 0.45 * clampf(eff_wind - 0.85, 0.0, 1.0))
		Pieces3D.still_material().set_shader_parameter("blows", bush_blow)
	if view != null and view.ground != null and view.ground.material != null:
		view.ground.material.set_shader_parameter("rain", wetness)
		view.ground.material.set_shader_parameter("cloud_shadow", cloud_shadow)

	if not _live or _rain_node == null:
		return

	var q_step := clampi(Quality3D.step if Quality3D.step >= 0 else 2, 0, 5)
	if q_step != _last_step:
		_last_step = q_step
		_apply_quality_counts(q_step)

	var rain_vis := 0.0 if suppress_outside else rain
	var splash_vis := 0.0 if suppress_outside else clampf(rain * (0.35 + 0.65 * wetness), 0.0, 1.0)
	var mist_vis := 0.0 if suppress_outside or q_step < 1 else mist

	var streak_want := int(roundf(float(_max_streaks_step) * clampf(0.30 + 0.70 * rain_vis, 0.0, 1.0))) if rain_vis > 0.005 else 0
	_rain_node.multimesh.visible_instance_count = mini(streak_want, _rain_node.multimesh.instance_count)
	_rain_node.visible = rain_vis > 0.005 and _rain_node.multimesh.visible_instance_count > 0
	if _rain_node.visible:
		_rain_node.position = Vector3(focus.x, base_y, focus.z)
		_rain_mat.set_shader_parameter("focus", focus)
		_rain_mat.set_shader_parameter("intensity", rain_vis)
		_rain_mat.set_shader_parameter("base_y", base_y)

	var splash_want := int(roundf(float(_max_splashes_step) * clampf(0.35 + 0.65 * splash_vis, 0.0, 1.0))) if splash_vis > 0.005 else 0
	_splash_node.multimesh.visible_instance_count = mini(splash_want, _splash_node.multimesh.instance_count)
	_splash_node.visible = splash_vis > 0.005 and _splash_node.multimesh.visible_instance_count > 0
	if _splash_node.visible:
		_splash_node.position = Vector3(focus.x, base_y, focus.z)
		var o := Iso3D.origin
		_splash_mat.set_shader_parameter("origin", Vector2(posmod(o.x, 256), posmod(o.y, 256)))
		_splash_mat.set_shader_parameter("focus", focus)
		_splash_mat.set_shader_parameter("intensity", splash_vis)
		_splash_mat.set_shader_parameter("base_y", base_y)

	var o_mist := Iso3D.origin
	for i in _mist_nodes.size():
		var mn := _mist_nodes[i]
		mn.visible = mist_vis > 0.005
		if mn.visible:
			mn.position = Vector3(focus.x, base_y, focus.z)
			_mist_mats[i].set_shader_parameter("origin", Vector2(posmod(o_mist.x, 256), posmod(o_mist.y, 256)))
			_mist_mats[i].set_shader_parameter("thick", mist_vis)
			_mist_mats[i].set_shader_parameter("rain_haze", rain_vis)


func _build_visuals() -> void:
	var data := cfg()
	var vol_arr: Array = data.get("rain_volume_size", [22.0, 11.0, 22.0])
	var vol := Vector3(float(vol_arr[0]), float(vol_arr[1]), float(vol_arr[2]))
	var splash_area := float(data.get("splash_volume_size", 19.0))

	# 1. Rain streaks MultiMesh (1 draw call).
	var streaks_arr: Array = data.get("rain_streaks_by_step", [0, 140, 320, 380, 440, 520])
	var max_streaks := int(streaks_arr[-1])
	var mm_rain := MultiMesh.new()
	mm_rain.transform_format = MultiMesh.TRANSFORM_3D
	mm_rain.use_custom_data = true
	var q_rain := QuadMesh.new()
	q_rain.size = Vector2(2.0, 1.0)
	mm_rain.mesh = q_rain
	mm_rain.instance_count = max_streaks
	for i in max_streaks:
		mm_rain.set_instance_transform(i, Transform3D.IDENTITY)
		mm_rain.set_instance_custom_data(i, Color(
			_det_float(["rx", i]), _det_float(["ry", i]), _det_float(["rz", i]), _det_float(["rw", i])
		))
	mm_rain.custom_aabb = AABB(-vol * 0.65, vol * 1.3 + Vector3(0.0, 6.0, 0.0))

	_rain_mat = ShaderMaterial.new()
	_rain_mat.shader = SHADER_RAIN
	_rain_mat.render_priority = 14
	_rain_mat.set_shader_parameter("volume_size", vol)
	_rain_node = MultiMeshInstance3D.new()
	_rain_node.name = "RainStreaks"
	_rain_node.multimesh = mm_rain
	_rain_node.material_override = _rain_mat
	_rain_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_rain_node.visible = false
	add_child(_rain_node)

	# 2. Ground splash rings MultiMesh (1 draw call).
	var splashes_arr: Array = data.get("rain_splashes_by_step", [0, 48, 128, 160, 192, 224])
	var max_splashes := int(splashes_arr[-1])
	var mm_sp := MultiMesh.new()
	mm_sp.transform_format = MultiMesh.TRANSFORM_3D
	mm_sp.use_custom_data = true
	var pl_sp := PlaneMesh.new()
	pl_sp.size = Vector2(2.0, 2.0)
	mm_sp.mesh = pl_sp
	mm_sp.instance_count = max_splashes
	var cols := int(ceil(sqrt(float(max_splashes))))
	for i in max_splashes:
		mm_sp.set_instance_transform(i, Transform3D.IDENTITY)
		var gx := (float(i % cols) + 0.5) / float(cols)
		var gz := (float(i / cols) + 0.5) / float(cols)
		mm_sp.set_instance_custom_data(i, Color(gx, _det_float(["sy", i]), gz, _det_float(["sw", i])))
	mm_sp.custom_aabb = AABB(Vector3(-splash_area * 0.6, -4.0, -splash_area * 0.6), Vector3(splash_area * 1.2, 8.0, splash_area * 1.2))

	_splash_mat = ShaderMaterial.new()
	_splash_mat.shader = SHADER_SPLASH
	_splash_mat.render_priority = -4  # before FrontLayer (1) so splashes show through transparent trees/walls
	_splash_mat.set_shader_parameter("area_size", splash_area)
	if view != null and view.ground != null and view.ground.material != null:
		_splash_mat.set_shader_parameter("heights", view.ground.material.get_shader_parameter("heights"))
		_splash_mat.set_shader_parameter("level_high", view.ground.material.get_shader_parameter("level_high"))
		_splash_mat.set_shader_parameter("has_heights", true)
		_splash_mat.set_shader_parameter("map", view.ground.material.get_shader_parameter("map"))
		_splash_mat.set_shader_parameter("has_map", true)
	_splash_node = MultiMeshInstance3D.new()
	_splash_node.name = "RainSplashes"
	_splash_node.multimesh = mm_sp
	_splash_node.material_override = _splash_mat
	_splash_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_splash_node.visible = false
	add_child(_splash_node)

	# 3. Fullscreen 3D world-space raymarched volumetric atmospheric mist & Mie lantern halos (1 draw call, 2 tris).
	var mi := MeshInstance3D.new()
	mi.name = "WeatherMistVolumetric"
	var qm := QuadMesh.new()
	qm.size = Vector2(2.0, 2.0)
	mi.mesh = qm
	mi.extra_cull_margin = 16384.0
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.visible = false
	var m := ShaderMaterial.new()
	m.shader = SHADER_MIST
	m.render_priority = 2  # after FrontLayer (1) so foreground trees blend seamlessly into volumetric mist while opaque depth stays intact!
	var vtex := _load_vol_noise()
	if vtex != null:
		m.set_shader_parameter("vol_noise", vtex)
	if view != null and view.ground != null and view.ground.material != null:
		m.set_shader_parameter("heights", view.ground.material.get_shader_parameter("heights"))
		m.set_shader_parameter("level_high", view.ground.material.get_shader_parameter("level_high"))
		m.set_shader_parameter("has_heights", true)
	mi.material_override = m
	add_child(mi)
	_mist_nodes.append(mi)
	_mist_mats.append(m)

	var q_step := clampi(Quality3D.step if Quality3D.step >= 0 else 2, 0, 5)
	_last_step = q_step
	_apply_quality_counts(q_step)


func _apply_quality_counts(q_step: int) -> void:
	var data := cfg()
	var s_arr: Array = data.get("rain_streaks_by_step", [0, 320, 960, 1150, 1350, 1600])
	var p_arr: Array = data.get("rain_splashes_by_step", [0, 80, 220, 260, 300, 340])
	_max_streaks_step = int(s_arr[clampi(q_step, 0, s_arr.size() - 1)])
	_max_splashes_step = int(p_arr[clampi(q_step, 0, p_arr.size() - 1)])
	if _rain_node != null and _rain_node.multimesh != null:
		_rain_node.multimesh.visible_instance_count = mini(_max_streaks_step, _rain_node.multimesh.instance_count)
	if _splash_node != null and _splash_node.multimesh != null:
		_splash_node.multimesh.visible_instance_count = mini(_max_splashes_step, _splash_node.multimesh.instance_count)


static func _load_vol_noise() -> ImageTexture:
	if _vol_noise_tex == null:
		var img := Image.load_from_file(ProjectSettings.globalize_path(VOL_NOISE_PATH))
		if img != null and not img.is_empty():
			_vol_noise_tex = ImageTexture.create_from_image(img)
	return _vol_noise_tex


static func _preset(k: String) -> Dictionary:
	var kinds: Dictionary = cfg().get("kinds", {})
	return kinds.get(k, kinds.get("clear", {})) as Dictionary


static func _vec3(a: Array) -> Vector3:
	return Vector3(float(a[0]), float(a[1]), float(a[2]))


static func _det_float(parts: Array) -> float:
	var h: int = hash(parts)
	return float(h & 0xFFFF) / 65535.0
