class_name CombatFx
extends WorldLayer3D
## 3D spells and weapon blows (docs/plans/world_rebuild/stages/stage_5.md, task S5-22).
## Visuals only: changes no damage, cooldowns or game rules.
## Every effect combines a bright sculpted core, a dynamic trail, a ground mark, sparks/embers,
## and a live LightGrid light that flares and dies cleanly (always removed when finished).
## At most `max_full_effects` (3) full-size effects run concurrently; additional ones spawn compact.

const FILE := "res://data/world3d/spells3d.json"
const TRAIL_POINTS := 14

const SHADER_BOLT := preload("res://shaders/world3d/spell_bolt.gdshader")
const SHADER_TRAIL := preload("res://shaders/world3d/spell_trail.gdshader")
const SHADER_GLOW := preload("res://shaders/world3d/spell_glow.gdshader")
const SHADER_SPARKS := preload("res://shaders/world3d/spell_sparks.gdshader")
const SHADER_GROUND := preload("res://shaders/world3d/spell_ground.gdshader")
const SHADER_BURST := preload("res://shaders/world3d/spell_burst.gdshader")
const SHADER_SMOKE := preload("res://shaders/world3d/spell_smoke.gdshader")
const SHADER_RING := preload("res://shaders/world3d/spell_ring.gdshader")
const TEX_FIREBALL_FLIPBOOK_PATH := "res://assets/world3d/fx/fireball_burst_8x8.png"

static var _cfg_cache: Dictionary = {}
static var _mat_cache: Dictionary = {}
static var _comet_mesh_cache: ArrayMesh
static var _burst_mm_cache: MultiMesh
static var _smoke_mm_cache: MultiMesh
static var _quad_mesh_cache: QuadMesh
static var _ground_mesh_cache: PlaneMesh
static var _spark_mm_cache: Dictionary = {}

var grid_override: LightGrid
var ground_height_fn: Callable = Callable()
var world_seed: int = 1

var _effects: Array[EffectEntry] = []
var _next_seq: int = 1
var _time: float = 0.0
var _live: bool = DisplayServer.get_name() != "headless"


## Headless-friendly record for one active 3D combat/spell effect.
class EffectEntry:
	extends RefCounted
	var id: int = 0
	var spell_id: String = "fireball"
	var kind: String = "bolt"
	var full_size: bool = true
	var scale: float = 1.0
	var from: Vector3 = Vector3.ZERO
	var to: Vector3 = Vector3.ZERO
	var pos: Vector3 = Vector3.ZERO
	var dir: Vector3 = Vector3.FORWARD
	var ground_y: float = 0.0
	var age: float = 0.0
	var life: float = 0.78
	var fly_time: float = 0.48
	var scorch_life: float = 1.55
	var total_life: float = 2.03
	var impacted: bool = false
	var impact_age: float = 0.0
	var arc: float = 0.22
	var dice: float = 0.0
	var is_fire: bool = true
	var light_id: int = -1
	var light_color: Color = Color("ff8826")
	var light_reach: float = 6.4
	var light_flame: float = 1.25
	var light_power: float = 2.35
	var impact_flare: float = 2.15
	var impact_reach_mult: float = 1.48
	var head_radius: float = 0.24
	var head_length: float = 0.88
	var trail_width: float = 0.34
	var glow_radius: float = 1.15
	var ground_radius: float = 1.25
	var scorch_radius: float = 1.35
	var burst_radius: float = 1.18
	var ring_radius: float = 2.25
	var burst_life: float = 0.88
	var impact_ground_mark: bool = false
	var trail_pts: PackedVector3Array = PackedVector3Array()
	var root: Node3D
	var head: MeshInstance3D
	var burst: MultiMeshInstance3D
	var smoke: MultiMeshInstance3D
	var ring: MeshInstance3D
	var glow: MeshInstance3D
	var trail: MeshInstance3D
	var trail_mesh: ArrayMesh
	var sparks: MultiMeshInstance3D
	var ground_mark: MeshInstance3D


static func cfg() -> Dictionary:
	if _cfg_cache.is_empty():
		var text := FileAccess.get_file_as_string(FILE)
		var parsed: Variant = JSON.parse_string(text)
		_cfg_cache = parsed as Dictionary if parsed is Dictionary else {}
	return _cfg_cache


static func reload_cfg() -> void:
	_cfg_cache = {}


## Resolves merged parameters (base kind + spell override + caller options) from data/world3d/spells3d.json.
static func spec_for(spell_id: String, opts: Dictionary = {}) -> Dictionary:
	var data := cfg()
	var spells: Dictionary = data.get("spells", {})
	var kinds: Dictionary = data.get("kinds", {})
	var spell_entry: Dictionary = spells.get(spell_id, {})
	var kind: String = String(opts.get("kind", spell_entry.get("kind", spell_id)))
	if not kinds.has(kind):
		kind = "bolt"
	var out: Dictionary = (kinds.get(kind, {}) as Dictionary).duplicate(true)
	out["kind"] = kind
	out["spell_id"] = spell_id
	for k: String in spell_entry:
		out[k] = spell_entry[k]
	for k: String in opts:
		out[k] = opts[k]
	return out


func setup(the_view: World3DView) -> void:
	super.setup(the_view)
	if world != null and world.generator != null:
		world_seed = int(world.generator.world_seed)


## Standalone setup for lab scenes, sample shots, and headless unit tests.
func setup_standalone(light_grid: LightGrid, height_fn: Callable = Callable(), seed_val: int = 7) -> void:
	grid_override = light_grid
	ground_height_fn = height_fn
	world_seed = seed_val


func _exit_tree() -> void:
	clear_effects()


func clear_effects() -> void:
	var g := _grid()
	for e in _effects:
		if e.light_id >= 0 and g != null:
			g.remove(e.light_id)
			e.light_id = -1
		if e.root != null and is_instance_valid(e.root):
			e.root.queue_free()
	_effects.clear()


func active_count() -> int:
	return _effects.size()


func full_size_count() -> int:
	var n := 0
	for e in _effects:
		if e.full_size and not e.impacted:
			n += 1
		elif e.full_size and e.impact_age < 0.45:
			n += 1
	return n


func active_light_count() -> int:
	var n := 0
	for e in _effects:
		if e.light_id >= 0:
			n += 1
	return n


## Spawns a 3D spell effect from `from_pos` to `to_pos` (world 3D coordinates relative to Iso3D.origin).
## Returns the EffectEntry handle (usable in tests and sample captures).
func spawn_spell(spell_id: String, from_pos: Vector3, to_pos: Vector3, opts: Dictionary = {}) -> EffectEntry:
	var spec := spec_for(spell_id, opts)
	var data := cfg()
	var max_full := int(data.get("max_full_effects", 3))
	var compact_scale := float(data.get("compact_scale", 0.58))
	var max_lights := int(data.get("max_lights", 8))

	var e := EffectEntry.new()
	e.id = _next_seq
	_next_seq += 1
	e.spell_id = spell_id
	e.kind = String(spec.get("kind", "bolt"))
	e.full_size = full_size_count() < max_full
	e.scale = (1.0 if e.full_size else compact_scale) * float(opts.get("scale", 1.0))
	e.from = from_pos
	e.to = to_pos
	e.pos = from_pos
	var flat_delta := Vector3(to_pos.x - from_pos.x, 0.0, to_pos.z - from_pos.z)
	e.dir = flat_delta.normalized() if flat_delta.length_squared() > 0.0001 else Vector3(0.7071, 0.0, 0.7071)
	e.ground_y = _ground_y(from_pos.x, from_pos.z)

	var dist := from_pos.distance_to(to_pos)
	var speed := maxf(float(spec.get("speed", 11.5)), 0.5)
	var base_life := float(spec.get("life", 0.78))
	var fly_share := clampf(float(spec.get("fly_share", 0.62)), 0.15, 0.95)
	e.fly_time = clampf(dist / speed, 0.18, maxf(base_life * fly_share, 0.25)) if dist > 0.1 else base_life * fly_share
	if opts.has("fly_time"):
		e.fly_time = maxf(float(opts["fly_time"]), 0.05)
	e.life = maxf(base_life, e.fly_time + 0.30)
	e.impact_ground_mark = bool(spec.get("impact_ground_mark", false))
	e.burst_life = float(spec.get("burst_life", 0.88)) * (1.0 if e.full_size else 0.78)
	e.scorch_life = float(spec.get("scorch_life", 0.0)) * (1.0 if e.full_size else 0.65)
	var post_life := maxf(e.burst_life + 0.08, e.scorch_life if e.impact_ground_mark else 0.0)
	e.total_life = e.fly_time + maxf(e.life - e.fly_time, post_life)
	e.arc = float(spec.get("arc", 0.22))
	e.dice = _det_float([world_seed, spell_id, e.id, int(round(from_pos.x * 10.0)), int(round(from_pos.z * 10.0))])
	e.is_fire = bool(spec.get("is_fire", true))

	e.head_radius = float(spec.get("head_radius", 0.24)) * e.scale
	e.head_length = float(spec.get("head_length", 0.88)) * e.scale
	e.trail_width = float(spec.get("trail_width", 0.34)) * e.scale
	e.glow_radius = float(spec.get("glow_radius", 1.15)) * e.scale
	e.ground_radius = float(spec.get("ground_radius", 1.25)) * e.scale
	e.scorch_radius = float(spec.get("scorch_radius", 1.35)) * e.scale
	e.burst_radius = float(spec.get("burst_radius", 1.18)) * e.scale
	e.ring_radius = float(spec.get("ring_radius", 2.25)) * e.scale

	e.light_color = _color_from(spec.get("light_color", "ff8826"))
	e.light_reach = float(spec.get("light_reach", 6.4)) * (1.0 if e.full_size else 0.72)
	e.light_flame = float(spec.get("light_flame", 1.25)) * e.scale
	e.light_power = float(spec.get("light_power", 2.35)) * (1.0 if e.full_size else 0.70)
	e.impact_flare = float(spec.get("impact_flare", 2.15))
	e.impact_reach_mult = float(spec.get("impact_reach_mult", 1.48))

	e.trail_pts.resize(TRAIL_POINTS)
	for i in TRAIL_POINTS:
		e.trail_pts[i] = from_pos

	var g := _grid()
	if g != null and active_light_count() < max_lights:
		var high := clampf(from_pos.y - e.ground_y, 0.35, 2.2)
		e.light_id = g.add(Vector2(from_pos.x, from_pos.z), e.light_color * e.light_power, e.light_reach, e.light_flame, high)

	if _live:
		_build_bolt_visuals(e, spec)

	_effects.append(e)
	_sync_effect(e, 0.0)
	return e


func shift(by: Vector3) -> void:
	for e in _effects:
		e.from += by
		e.to += by
		e.pos += by
		for i in e.trail_pts.size():
			e.trail_pts[i] += by
		if e.root != null and is_instance_valid(e.root):
			e.root.position += by


func step(delta: float) -> void:
	_time += delta
	var g := _grid()
	var i := _effects.size() - 1
	while i >= 0:
		var e := _effects[i]
		e.age += delta
		if e.age >= e.total_life:
			if e.light_id >= 0 and g != null:
				g.remove(e.light_id)
				e.light_id = -1
			if e.root != null and is_instance_valid(e.root):
				e.root.queue_free()
			_effects.remove_at(i)
		else:
			_sync_effect(e, delta)
		i -= 1


func _sync_effect(e: EffectEntry, _delta: float) -> void:
	var u_fly := clampf(e.age / maxf(e.fly_time, 0.001), 0.0, 1.0)
	var prev_pos := e.pos
	if u_fly < 1.0:
		# Smooth accelerating flight along a slight vertical arc for isometric depth readability.
		var t_pos := pow(u_fly, 0.92)
		var base := e.from.lerp(e.to, t_pos)
		base.y += sin(PI * t_pos) * e.arc * e.scale
		e.pos = base
		if e.age > 0.0001 and (e.pos - prev_pos).length_squared() > 1e-6:
			e.dir = (e.pos - prev_pos).normalized()
		# Push current position into trail ring buffer (index 0 = head, last = far tail).
		_advance_trail(e)
	else:
		if not e.impacted:
			e.impacted = true
			e.pos = e.to
			_advance_trail(e)
		e.impact_age = maxf(0.0, e.age - e.fly_time)

	e.ground_y = _ground_y(e.pos.x, e.pos.z)
	_update_light(e)
	if e.root != null and is_instance_valid(e.root):
		_update_bolt_visuals(e)


func _advance_trail(e: EffectEntry) -> void:
	var trail_len := float(spec_for(e.spell_id).get("trail_length", 2.45)) * e.scale
	var flown := e.pos.distance_to(e.from)
	var actual_len := minf(trail_len, maxf(flown, 0.05))
	var back := -e.dir
	if back.length_squared() < 0.0001:
		back = Vector3(-0.7071, 0.0, -0.7071)
	back = back.normalized()
	var up := Vector3.UP
	var side := back.cross(up)
	side = side.normalized() if side.length_squared() > 0.001 else Vector3.RIGHT
	for idx in TRAIL_POINTS:
		var f := float(idx) / float(TRAIL_POINTS - 1)
		# Natural curved wake following the arc path + subtle hot turbulence curl rising upward.
		var sample_u := clampf(e.age / maxf(e.fly_time, 0.001) - f * (actual_len / maxf(e.from.distance_to(e.to), 0.5)), 0.0, 1.0)
		var pt := e.from.lerp(e.to, pow(sample_u, 0.92))
		pt.y += sin(PI * pow(sample_u, 0.92)) * e.arc * e.scale
		# Trailing smoke curls gently upward and sways slightly.
		var curl := f * f
		pt.y += curl * 0.24 * e.scale
		pt += side * (sin(f * 5.2 - e.age * 11.0 + e.dice * TAU) * 0.065 * curl * e.scale)
		e.trail_pts[idx] = pt


func _update_light(e: EffectEntry) -> void:
	var g := _grid()
	if g == null or e.light_id < 0:
		return
	var flicker := FireLight.at(_time, e.dice, true) if e.is_fire else FireLight.calm(_time, e.dice, 0.08)
	var pool_sz := FireLight.size(_time, e.dice) if e.is_fire else 1.0
	var shake := FireLight.shake(_time, e.dice) if e.is_fire else Vector2.ZERO

	if not e.impacted:
		var ramp_in := clampf(e.age / 0.07, 0.25, 1.0)
		var col := e.light_color * (e.light_power * ramp_in * flicker)
		g.move(e.light_id, Vector2(e.pos.x, e.pos.z), e.light_reach)
		g.tint(e.light_id, col)
		g.burn(e.light_id, pool_sz, shake)
	else:
		# Dramatic impact light flare that expands, peaks blindingly, then dies smoothly over 0.65s.
		var burn_dur := 0.68
		if e.impact_age >= burn_dur:
			g.remove(e.light_id)
			e.light_id = -1
			return
		var t := e.impact_age / burn_dur
		var flash := exp(-t * 6.5) * e.impact_flare + (1.0 - smoothstep(0.0, 1.0, t)) * 0.65
		var reach_now := lerpf(e.light_reach * e.impact_reach_mult, e.light_reach * 0.45, smoothstep(0.0, 1.0, t))
		var flare_col := e.light_color.lerp(Color(1.0, 0.94, 0.78), clampf(exp(-t * 10.0), 0.0, 0.75))
		g.move(e.light_id, Vector2(e.to.x, e.to.z), reach_now)
		g.tint(e.light_id, flare_col * (e.light_power * flash * flicker))
		g.burn(e.light_id, pool_sz * (1.0 + 0.12 * exp(-t * 5.0)), shake)


# --- Visual construction & per-frame mesh/uniform sync ----------------------------------------------------------------

func _build_bolt_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := Node3D.new()
	root.name = "Spell_%s_%d" % [e.spell_id, e.id]
	add_child(root)
	e.root = root

	var c_core := _color_from(spec.get("core_color", "fff6d6"))
	var c_mid := _color_from(spec.get("mid_color", "ff8a18"))
	var c_edge := _color_from(spec.get("edge_color", "d42606"))
	var c_smoke := _color_from(spec.get("smoke_color", "160f10"))
	var pal_key := "%s_%s_%s_%s" % [c_core.to_html(false), c_mid.to_html(false), c_edge.to_html(false), c_smoke.to_html(false)]

	# 1. Sculpted 3-shell volumetric comet head (render_priority < 1 so it draws BEFORE FrontLayer's transparent trees/walls!).
	var head := MeshInstance3D.new()
	head.name = "Head"
	head.mesh = _comet_mesh()
	head.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	head.material_override = _material("bolt_" + pal_key, SHADER_BOLT, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -2)
	head.set_instance_shader_parameter("phase", e.dice)
	root.add_child(head)
	e.head = head

	# 2. Atmospheric volumetric glow / heat halo billboard (1 draw call).
	var glow := MeshInstance3D.new()
	glow.name = "Glow"
	glow.mesh = _quad_mesh()
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.material_override = _material("glow_" + pal_key, SHADER_GLOW, {
		"core_color": c_core, "halo_color": c_mid,
	}, -4)
	glow.set_instance_shader_parameter("phase", e.dice)
	root.add_child(glow)
	e.glow = glow

	# 3. Crossed 3D dynamic fire-and-smoke ribbon wake (1 draw call).
	var trail := MeshInstance3D.new()
	trail.name = "Trail"
	trail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	e.trail_mesh = ArrayMesh.new()
	trail.mesh = e.trail_mesh
	trail.material_override = _material("trail_" + pal_key, SHADER_TRAIL, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -3)
	trail.set_instance_shader_parameter("phase", e.dice)
	root.add_child(trail)
	e.trail = trail

	# 4. Velocity-stretched embers & impact sparks MultiMesh (1 draw call).
	var spark_n := int(spec.get("spark_count", 48))
	if not e.full_size:
		spark_n = maxi(16, spark_n / 2)
	var sparks := MultiMeshInstance3D.new()
	sparks.name = "Sparks"
	sparks.multimesh = _spark_multimesh(spark_n)
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.material_override = _material("sparks_" + pal_key, SHADER_SPARKS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	sparks.set_instance_shader_parameter("spread", e.scale)
	root.add_child(sparks)
	e.sparks = sparks

	# 5. Ground under-glow during flight (hidden on impact when impact_ground_mark == false).
	var mark := MeshInstance3D.new()
	mark.name = "GroundMark"
	mark.mesh = _ground_mesh()
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mark.material_override = _material("ground_" + pal_key, SHADER_GROUND, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -5)
	mark.set_instance_shader_parameter("phase", e.dice)
	root.add_child(mark)
	e.ground_mark = mark

	# 6. Secondary 10-sphere 3D toroidal rising dark volcanic smoke ring (1 draw call).
	var smoke := MultiMeshInstance3D.new()
	smoke.name = "SmokePlume"
	smoke.multimesh = _smoke_multimesh()
	smoke.visible = false
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	smoke.material_override = _material("smoke_" + pal_key, SHADER_SMOKE, {
		"mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -3)
	smoke.set_instance_shader_parameter("phase", e.dice)
	root.add_child(smoke)
	e.smoke = smoke

	# 7. Primary 9-sphere 3D Diablo 4 / PoE 2 boiling pyroclastic magma & smoke explosion (1 draw call, before FrontLayer).
	var burst := MultiMeshInstance3D.new()
	burst.name = "Burst"
	burst.multimesh = _burst_multimesh()
	burst.visible = false
	burst.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	burst.material_override = _material("burst_" + pal_key, SHADER_BURST, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -2)
	burst.set_instance_shader_parameter("phase", e.dice)
	root.add_child(burst)
	e.burst = burst

	# 8. Diablo 4 / PoE 2 screen-space heat-refraction shockwave & split-second kinetic flash (1 quad, 0.19s).
	var ring := MeshInstance3D.new()
	ring.name = "BlastShockwave"
	ring.mesh = _quad_mesh()
	ring.visible = false
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.material_override = _material("ring_" + pal_key, SHADER_RING, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	ring.set_instance_shader_parameter("phase", e.dice)
	root.add_child(ring)
	e.ring = ring


func _update_bolt_visuals(e: EffectEntry) -> void:
	var dir_xz := Vector3(e.dir.x, 0.0, e.dir.z)
	var forward := e.dir.normalized() if e.dir.length_squared() > 0.0001 else Vector3(0.7071, 0.0, 0.7071)
	var basis_bolt := Basis.looking_at(forward, Vector3.UP) if absf(forward.y) < 0.98 else Basis.IDENTITY
	var yaw := atan2(dir_xz.x, dir_xz.z) if dir_xz.length_squared() > 0.0001 else 0.0

	if not e.impacted:
		var pulse := 1.0 + 0.08 * sin(e.age * 31.0 + e.dice * TAU)
		e.head.visible = true
		e.head.position = e.pos
		e.head.basis = basis_bolt.scaled_local(Vector3(e.head_radius * pulse, e.head_radius * pulse, e.head_length))
		e.head.set_instance_shader_parameter("age", e.age)
		e.head.set_instance_shader_parameter("power", 1.35)
		e.head.set_instance_shader_parameter("flare", 0.0)

		e.glow.visible = true
		e.glow.position = e.pos
		e.glow.scale = Vector3.ONE * (e.glow_radius * (0.94 + 0.12 * sin(e.age * 24.0 + e.dice * 9.0)))
		e.glow.set_instance_shader_parameter("age", e.age)
		e.glow.set_instance_shader_parameter("power", 1.05)

		e.trail.visible = true
		e.trail.position = Vector3.ZERO
		_rebuild_trail_mesh(e)
		e.trail.set_instance_shader_parameter("age", e.age)
		e.trail.set_instance_shader_parameter("power", clampf(e.age / 0.06, 0.2, 1.15))

		e.sparks.visible = true
		e.sparks.position = e.pos
		e.sparks.basis = basis_bolt
		e.sparks.set_instance_shader_parameter("mode", 0.0)
		e.sparks.set_instance_shader_parameter("age", e.age)
		e.sparks.set_instance_shader_parameter("burst_age", 0.0)
		e.sparks.set_instance_shader_parameter("power", 1.25)

		e.ground_mark.visible = true
		e.ground_mark.position = Vector3(e.pos.x, e.ground_y + 0.035, e.pos.z)
		e.ground_mark.rotation = Vector3(0.0, yaw, 0.0)
		e.ground_mark.scale = Vector3(e.ground_radius, 1.0, e.ground_radius * 1.45)
		e.ground_mark.set_instance_shader_parameter("mode", 0.0)
		e.ground_mark.set_instance_shader_parameter("age", e.age)
		e.ground_mark.set_instance_shader_parameter("power", 1.10)
		e.burst.visible = false
		e.smoke.visible = false
		e.ring.visible = false
	else:
		# Impact phase (v11): Directional wall-impact & shooting-back rebound physics!
		# `impact_basis` aligns local -Z into the impact wall, local +Z straight BACKWARD toward the caster,
		# and local XY flat along the impact surface plane!
		var impact_basis := basis_bolt
		var head_u := clampf(e.impact_age / 0.06, 0.0, 1.0)
		e.head.visible = head_u < 1.0
		if e.head.visible:
			var r_flash := e.head_radius * (1.05 + 0.95 * head_u)
			e.head.position = e.to
			e.head.basis = impact_basis.scaled_local(Vector3(r_flash * 1.35, r_flash * 1.35, r_flash * 0.55))
			e.head.set_instance_shader_parameter("age", e.age)
			e.head.set_instance_shader_parameter("power", (1.0 - head_u) * 1.9)
			e.head.set_instance_shader_parameter("flare", 1.0)

		var smoke_u := clampf(e.impact_age / maxf(e.burst_life * 1.24, 0.1), 0.0, 1.0)
		e.smoke.visible = smoke_u < 1.0
		if e.smoke.visible:
			e.smoke.position = e.to + Vector3(0.0, 0.04 * e.scale, 0.0)
			e.smoke.basis = impact_basis
			e.smoke.set_instance_shader_parameter("burst_u", smoke_u)
			e.smoke.set_instance_shader_parameter("age", e.impact_age)
			e.smoke.set_instance_shader_parameter("spread", e.burst_radius * 1.08)
			e.smoke.set_instance_shader_parameter("power", 0.98)

		var burst_u := clampf(e.impact_age / maxf(e.burst_life * 1.05, 0.1), 0.0, 1.0)
		e.burst.visible = burst_u < 1.0
		if e.burst.visible:
			e.burst.position = e.to + Vector3(0.0, 0.04 * e.scale, 0.0)
			e.burst.basis = impact_basis
			e.burst.set_instance_shader_parameter("burst_u", burst_u)
			e.burst.set_instance_shader_parameter("age", e.impact_age)
			e.burst.set_instance_shader_parameter("spread", e.burst_radius)
			e.burst.set_instance_shader_parameter("power", 1.24)

		var ring_u := clampf(e.impact_age / 0.19, 0.0, 1.0)
		e.ring.visible = ring_u < 1.0
		if e.ring.visible:
			e.ring.position = e.to + Vector3(0.0, 0.05 * e.scale, 0.0) + (-forward) * (0.22 * ring_u * e.scale)
			e.ring.basis = Basis.IDENTITY.scaled(Vector3.ONE * (e.ring_radius * (0.72 + 0.68 * ring_u)))
			e.ring.set_instance_shader_parameter("burst_u", ring_u)
			e.ring.set_instance_shader_parameter("age", e.impact_age)
			e.ring.set_instance_shader_parameter("power", 1.15)

		var glow_u := clampf(e.impact_age / 0.28, 0.0, 1.0)
		e.glow.visible = glow_u < 1.0
		if e.glow.visible:
			e.glow.position = e.to + (-forward) * (0.28 * glow_u * e.scale) + Vector3(0.0, burst_u * 0.10 * e.scale, 0.0)
			e.glow.scale = Vector3.ONE * (e.glow_radius * (1.15 + 0.95 * pow(glow_u, 0.45)))
			e.glow.set_instance_shader_parameter("age", e.age)
			e.glow.set_instance_shader_parameter("power", (exp(-glow_u * 6.5) * 0.95 + (1.0 - glow_u) * 0.32))

		var trail_u := clampf(e.impact_age / 0.20, 0.0, 1.0)
		e.trail.visible = trail_u < 1.0
		if e.trail.visible:
			e.trail.set_instance_shader_parameter("age", e.age)
			e.trail.set_instance_shader_parameter("power", (1.0 - trail_u) * 0.88)

		var spark_u := clampf(e.impact_age / 0.92, 0.0, 1.0)
		e.sparks.visible = spark_u < 1.0
		if e.sparks.visible:
			e.sparks.position = e.to
			e.sparks.basis = impact_basis
			e.sparks.set_instance_shader_parameter("mode", 1.0)
			e.sparks.set_instance_shader_parameter("spread", e.scale * 0.78)
			e.sparks.set_instance_shader_parameter("age", e.age)
			e.sparks.set_instance_shader_parameter("burst_age", e.impact_age)
			e.sparks.set_instance_shader_parameter("power", 1.58)

		if e.impact_ground_mark and e.scorch_life > 0.01:
			var scorch_u := clampf(e.impact_age / e.scorch_life, 0.0, 1.0)
			e.ground_mark.visible = scorch_u < 1.0
			if e.ground_mark.visible:
				var fade_out := 1.0 - smoothstep(0.65, 1.0, scorch_u)
				var grow := 0.55 + 0.45 * clampf(e.impact_age / 0.14, 0.0, 1.0)
				e.ground_mark.position = Vector3(e.to.x, _ground_y(e.to.x, e.to.z) + 0.035, e.to.z)
				e.ground_mark.rotation = Vector3(0.0, e.dice * TAU, 0.0)
				e.ground_mark.scale = Vector3(e.scorch_radius * grow, 1.0, e.scorch_radius * grow)
				e.ground_mark.set_instance_shader_parameter("mode", 1.0)
				e.ground_mark.set_instance_shader_parameter("age", e.impact_age)
				e.ground_mark.set_instance_shader_parameter("power", fade_out)
		else:
			e.ground_mark.visible = false


## Rebuilds the crossed 2-plane 3D wake ribbon mesh along `e.trail_pts` (~104 tris, 1 draw call).
func _rebuild_trail_mesh(e: EffectEntry) -> void:
	var n := e.trail_pts.size()
	if n < 2:
		return
	var verts := PackedVector3Array()
	var uvs := PackedVector2Array()
	var indices := PackedInt32Array()
	verts.resize(n * 4)
	uvs.resize(n * 4)
	indices.resize((n - 1) * 12)

	for i in n:
		var u := float(i) / float(n - 1)
		var p := e.trail_pts[i]
		var tang := (e.trail_pts[mini(i + 1, n - 1)] - e.trail_pts[maxi(i - 1, 0)])
		tang = tang.normalized() if tang.length_squared() > 1e-6 else -e.dir
		var right := tang.cross(Vector3.UP)
		right = right.normalized() if right.length_squared() > 1e-4 else Vector3.RIGHT
		var up := right.cross(tang).normalized()
		# Ribbon widens organically into billowing smoke before tapering at far tail.
		var w := e.trail_width * (0.58 + 0.72 * sin(PI * clampf(u * 1.1, 0.0, 1.0)))
		var v_idx := i * 4
		# Horizontal ribbon
		verts[v_idx + 0] = p - right * w
		verts[v_idx + 1] = p + right * w
		uvs[v_idx + 0] = Vector2(u, 0.0)
		uvs[v_idx + 1] = Vector2(u, 1.0)
		# Vertical ribbon (catches the isometric 30-degree camera angle cleanly!)
		verts[v_idx + 2] = p - up * (w * 0.92)
		verts[v_idx + 3] = p + up * (w * 0.92)
		uvs[v_idx + 2] = Vector2(u, 0.0)
		uvs[v_idx + 3] = Vector2(u, 1.0)

	var k := 0
	for i in n - 1:
		var a := i * 4
		var b := (i + 1) * 4
		# Horizontal quad
		indices[k + 0] = a + 0; indices[k + 1] = a + 1; indices[k + 2] = b + 1
		indices[k + 3] = a + 0; indices[k + 4] = b + 1; indices[k + 5] = b + 0
		# Vertical quad
		indices[k + 6] = a + 2; indices[k + 7] = a + 3; indices[k + 8] = b + 3
		indices[k + 9] = a + 2; indices[k + 10] = b + 3; indices[k + 11] = b + 2
		k += 12

	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_INDEX] = indices
	e.trail_mesh.clear_surfaces()
	e.trail_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)


# --- Shared procedural geometry & cached materials --------------------------------------------------------------------

## One sculpted 3-shell volumetric teardrop/comet mesh (nose at -Z, tail tapering along +Z).
## Drawn outer-to-inner in premultiplied alpha so the white-hot plasma core always cuts cleanly
## through the roaring mid mantle and wispy licking flame tongues (~420 triangles, 1 draw call).
static func _comet_mesh() -> ArrayMesh:
	if _comet_mesh_cache != null:
		return _comet_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# [shell_id (COLOR.r), radius_scale, length_scale, nose_offset, rings, segs]
	var shells: Array = [
		[1.0, 1.40, 1.36, 0.05, 8, 14],   # outer wispy licking flame tongues
		[0.5, 1.00, 1.00, 0.00, 10, 16],  # mid roaring molten mantle
		[0.0, 0.56, 0.58, -0.05, 10, 16], # inner silky white-hot plasma nucleus (no facets close-up)
	]
	for sh: Array in shells:
		var sid: float = sh[0]
		var r_mul: float = sh[1]
		var l_mul: float = sh[2]
		var z_off: float = sh[3]
		var rings: int = sh[4]
		var segs: int = sh[5]
		for ir in rings:
			var v0 := float(ir) / float(rings)
			var v1 := float(ir + 1) / float(rings)
			for iseg in segs:
				var u0 := float(iseg) / float(segs)
				var u1 := float(iseg + 1) / float(segs)
				var p00 := _comet_pt(u0, v0, r_mul, l_mul, z_off)
				var p10 := _comet_pt(u1, v0, r_mul, l_mul, z_off)
				var p11 := _comet_pt(u1, v1, r_mul, l_mul, z_off)
				var p01 := _comet_pt(u0, v1, r_mul, l_mul, z_off)
				var n00 := _comet_norm(u0, v0)
				var n10 := _comet_norm(u1, v0)
				var n11 := _comet_norm(u1, v1)
				var n01 := _comet_norm(u0, v1)
				var col := Color(sid, 0.0, 0.0, 1.0)
				for tri: Array in [[p00, n00, Vector2(u0, v0)], [p10, n10, Vector2(u1, v0)], [p11, n11, Vector2(u1, v1)],
						[p00, n00, Vector2(u0, v0)], [p11, n11, Vector2(u1, v1)], [p01, n01, Vector2(u0, v1)]]:
					st.set_color(col)
					st.set_normal(tri[1])
					st.set_uv(tri[2])
					st.add_vertex(tri[0])
	_comet_mesh_cache = st.commit()
	return _comet_mesh_cache


static func _comet_pt(u: float, v: float, r_mul: float, l_mul: float, z_off: float) -> Vector3:
	# Teardrop profile: rounded blunt nose at v=0 (-Z), plump shoulder at v=0.22, long tapered flame tail to v=1 (+Z).
	var rad := sin(pow(v, 0.62) * PI) * pow(1.0 - v * 0.72, 0.65) * r_mul
	if v <= 0.001 or v >= 0.999:
		rad = 0.0
	var z := (-0.28 + v * 1.28) * l_mul + z_off
	var ang := u * TAU
	return Vector3(cos(ang) * rad, sin(ang) * rad, z)


static func _comet_norm(u: float, v: float) -> Vector3:
	var ang := u * TAU
	var nz := lerpf(-0.92, 0.55, v)
	var nr := sqrt(maxf(1.0 - nz * nz, 0.02))
	return Vector3(cos(ang) * nr, sin(ang) * nr, nz).normalized()


static func _quad_mesh() -> QuadMesh:
	if _quad_mesh_cache == null:
		_quad_mesh_cache = QuadMesh.new()
		_quad_mesh_cache.size = Vector2(2.0, 2.0)
	return _quad_mesh_cache


static func _ground_mesh() -> PlaneMesh:
	if _ground_mesh_cache == null:
		_ground_mesh_cache = PlaneMesh.new()
		_ground_mesh_cache.size = Vector2(2.0, 2.0)
	return _ground_mesh_cache


## Cached 22-lobe organic asymmetric conical wall-rebound pyroclastic MultiMesh (v12, 1 draw call — ZERO T-bar or clover silhouette!).
static func _burst_multimesh() -> MultiMesh:
	if _burst_mm_cache != null:
		return _burst_mm_cache
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var sp := SphereMesh.new()
	sp.radius = 1.0
	sp.height = 2.0
	sp.radial_segments = 16
	sp.rings = 10
	mm.mesh = sp
	# [azimuth [0..1], role (<0.14 molten heart, 0.14..0.58 swept parabolic splash crown, >=0.58 turbulent conical rebound plume), speed/reach, seed]
	var layers: Array = [
		# 3 offset overlapping molten impact-heart billows (no single round core ball!)
		[0.08, 0.03, 1.00, 0.11],
		[0.44, 0.08, 0.84, 0.37],
		[0.79, 0.11, 0.78, 0.69],
		# 11 asymmetric swept-bowl splash tongues (curve backward off wall — ZERO rigid 90-deg T-wall!)
		[0.02, 0.18, 0.96, 0.15],
		[0.11, 0.28, 0.74, 0.42],
		[0.19, 0.22, 1.08, 0.83],
		[0.29, 0.38, 0.86, 0.27],
		[0.37, 0.24, 0.98, 0.54],
		[0.48, 0.44, 0.72, 0.91],
		[0.57, 0.31, 0.92, 0.19],
		[0.67, 0.48, 0.82, 0.63],
		[0.76, 0.26, 0.88, 0.47],
		[0.86, 0.52, 0.76, 0.77],
		[0.94, 0.35, 0.94, 0.31],
		# 8 seamless turbulent wide-cone back-rebound billows bridging crown -> curling plume (ZERO pinched sausage!)
		[0.06, 0.60, 0.88, 0.23],
		[0.22, 0.65, 0.96, 0.58],
		[0.39, 0.70, 0.82, 0.14],
		[0.53, 0.74, 0.94, 0.72],
		[0.69, 0.79, 0.86, 0.39],
		[0.84, 0.84, 0.90, 0.85],
		[0.17, 0.90, 0.80, 0.49],
		[0.61, 0.96, 0.76, 0.93],
	]
	mm.instance_count = layers.size()
	for i in layers.size():
		var l: Array = layers[i]
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		mm.set_instance_custom_data(i, Color(float(l[0]), float(l[1]), float(l[2]), float(l[3])))
	mm.custom_aabb = AABB(Vector3(-3.8, -2.2, -2.0), Vector3(7.6, 6.4, 8.5))
	_burst_mm_cache = mm
	return mm


## Cached 18-sphere continuous conical wall-rebound volcanic smoke MultiMesh (v12, 1 draw call).
static func _smoke_multimesh() -> MultiMesh:
	if _smoke_mm_cache != null:
		return _smoke_mm_cache
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var sp := SphereMesh.new()
	sp.radius = 1.0
	sp.height = 2.0
	sp.radial_segments = 12
	sp.rings = 8
	mm.mesh = sp
	var n := 18
	mm.instance_count = n
	for i in n:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		var az := float(i) * 0.61803399 + 0.05 * _det_float(["sa", i])
		var role := float(i) / float(n)
		var spd := 0.38 + 0.62 * _det_float(["ss", i])
		var sd := _det_float(["sw", i])
		mm.set_instance_custom_data(i, Color(fposmod(az, 1.0), role, spd, sd))
	mm.custom_aabb = AABB(Vector3(-4.2, -2.2, -2.0), Vector3(8.4, 7.2, 9.2))
	_smoke_mm_cache = mm
	return mm


static func _spark_multimesh(count: int) -> MultiMesh:
	if _spark_mm_cache.has(count):
		return _spark_mm_cache[count]
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var q := QuadMesh.new()
	q.size = Vector2(1.0, 1.0)
	mm.mesh = q
	mm.instance_count = count
	for i in count:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		var r0 := _det_float(["spark_p", count, i])
		var r1 := _det_float(["spark_a", count, i])
		var r2 := _det_float(["spark_s", count, i])
		var r3 := _det_float(["spark_w", count, i])
		mm.set_instance_custom_data(i, Color((float(i) + r0 * 0.65) / float(count), r1, r2, r3))
	mm.custom_aabb = AABB(Vector3(-4.0, -2.0, -4.0), Vector3(8.0, 6.0, 8.0))
	_spark_mm_cache[count] = mm
	return mm


static func _material(key: String, shader: Shader, params: Dictionary, priority: int) -> ShaderMaterial:
	if _mat_cache.has(key):
		return _mat_cache[key]
	var m := ShaderMaterial.new()
	m.shader = shader
	m.render_priority = priority
	for k: String in params:
		m.set_shader_parameter(k, params[k])
	_mat_cache[key] = m
	return m


func _grid() -> LightGrid:
	if grid_override != null:
		return grid_override
	return view.grid if view != null else null


func _ground_y(x: float, z: float) -> float:
	if ground_height_fn.is_valid():
		return float(ground_height_fn.call(Vector2(x, z)))
	if view != null:
		return view.foot_at(Vector2(x, z) + Vector2(Iso3D.origin))
	return 0.0


static func _color_from(val: Variant) -> Color:
	if val is Color:
		return val
	return Color(String(val))


static func _det_float(parts: Array) -> float:
	var h: int = hash(parts)
	return float(h & 0xFFFF) / 65535.0
