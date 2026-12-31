class_name CombatFx
extends WorldLayer3D
## 3D spells and weapon blows (docs/plans/world_rebuild/stages/stage_5.md, task S5-22).
## Visuals only: changes no damage, cooldowns or game rules.
## Implements all 8 reusable spell kinds (bolt, burst, ground_ring, beam, shield, rain, summon, heal)
## plus weapon slash trails, material-specific hit sparks, fall dust, and opt-in visual hit-stop/shake.
## Every effect combines sculpted 3D geometry, dynamic energy/trails, tailored ground marks, sparks/motes,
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
const SHADER_FLAMESTRIKE := preload("res://shaders/world3d/spell_flamestrike.gdshader")
const SHADER_GROUND_RING := preload("res://shaders/world3d/spell_ground_ring.gdshader")
const SHADER_SHARDS := preload("res://shaders/world3d/spell_shards.gdshader")
const SHADER_ICE_DEBRIS := preload("res://shaders/world3d/spell_ice_debris.gdshader")
const SHADER_BEAM := preload("res://shaders/world3d/spell_beam.gdshader")
const SHADER_SHIELD := preload("res://shaders/world3d/spell_shield.gdshader")
const SHADER_HEAL := preload("res://shaders/world3d/spell_heal.gdshader")
const SHADER_RAIN_STREAK := preload("res://shaders/world3d/spell_rain_streak.gdshader")
const SHADER_METEOR_ROCK := preload("res://shaders/world3d/spell_meteor_rock.gdshader")
const SHADER_METEOR_IMPACT := preload("res://shaders/world3d/spell_meteor_impact.gdshader")
const SHADER_FIRE_RIBBON := preload("res://shaders/world3d/spell_fire_ribbon.gdshader")
const SHADER_CRATER_SLABS := preload("res://shaders/world3d/spell_crater_slabs.gdshader")
const SHADER_SHOCK_DOME := preload("res://shaders/world3d/spell_shock_dome.gdshader")
const SHADER_SLASH := preload("res://shaders/world3d/spell_slash.gdshader")
const SHADER_HIT_SPARKS := preload("res://shaders/world3d/spell_hit_sparks.gdshader")
const TEX_FIREBALL_FLIPBOOK_PATH := "res://assets/world3d/fx/fireball_burst_8x8.png"
const TEX_VOL_NOISE_PATH := "res://shaders/world3d/fx_vol_noise.png"

static var _cfg_cache: Dictionary = {}
static var _mat_cache: Dictionary = {}
static var _vol_noise_cache: ImageTexture3D
static var _vol_box_mesh_cache: BoxMesh
static var _asteroid_mesh_cache: ArrayMesh
static var _fire_vortex_mesh_cache: ArrayMesh
static var _meteor_slip_mesh_cache: ArrayMesh
static var _lava_fountain_mesh_cache: ArrayMesh
static var _bow_shock_mesh_cache: ArrayMesh
static var _hemi_mesh_cache: ArrayMesh
static var _crater_slab_mm_cache: MultiMesh
static var _comet_mesh_cache: ArrayMesh
static var _heal_ribbon_mesh_cache: ArrayMesh
static var _shield_mesh_cache: SphereMesh
static var _slash_mesh_cache: ArrayMesh
static var _burst_mm_cache: MultiMesh
static var _smoke_mm_cache: MultiMesh
static var _flamestrike_mm_cache: MultiMesh
static var _shard_mm_cache: MultiMesh
static var _ice_debris_mm_cache: MultiMesh
static var _meteor_rock_mm_cache: MultiMesh
static var _meteor_impact_mm_cache: MultiMesh
static var _rain_mm_cache: MultiMesh
static var _dust_mm_cache: MultiMesh
static var _quad_mesh_cache: QuadMesh
static var _ground_mesh_cache: PlaneMesh
static var _spark_mm_cache: Dictionary = {}

var grid_override: LightGrid
var ground_height_fn: Callable = Callable()
var world_seed: int = 1
var screen_shake_enabled: bool = true

var _effects: Array[EffectEntry] = []
var _next_seq: int = 1
var _time: float = 0.0
var _live: bool = DisplayServer.get_name() != "headless"
var _shake_left: float = 0.0
var _shake_dur: float = 0.16
var _shake_amp: float = 0.0
var _hit_stop_left: float = 0.0


## Headless-friendly record for one active 3D combat/spell effect.
class EffectEntry:
	extends RefCounted
	var id: int = 0
	var spell_id: String = "fireball"
	var kind: String = "bolt"
	var material_id: String = ""
	var full_size: bool = true
	var scale: float = 1.0
	var from: Vector3 = Vector3.ZERO
	var to: Vector3 = Vector3.ZERO
	var pos: Vector3 = Vector3.ZERO
	var dir: Vector3 = Vector3.FORWARD
	var yaw: float = 0.0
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
	var radius: float = 1.25
	var pillar_height: float = 2.25
	var beam_width: float = 0.24
	var head_radius: float = 0.24
	var head_length: float = 0.88
	var trail_width: float = 0.34
	var glow_radius: float = 1.15
	var ground_radius: float = 1.25
	var scorch_radius: float = 1.35
	var burst_radius: float = 1.18
	var ring_radius: float = 2.25
	var burst_life: float = 0.88
	var spark_speed: float = 3.6
	var impact_ground_mark: bool = false
	var beam_step_idx: int = -1
	var follow_fn: Callable = Callable()
	var trail_pts: PackedVector3Array = PackedVector3Array()
	var root: Node3D
	var head: MeshInstance3D
	var dome: MeshInstance3D
	var extra_mesh: MeshInstance3D
	var burst: MultiMeshInstance3D
	var smoke: MultiMeshInstance3D
	var shards: MultiMeshInstance3D
	var debris: MultiMeshInstance3D
	var ring: MeshInstance3D
	var glow: MeshInstance3D
	var glow2: MeshInstance3D
	var trail: MeshInstance3D
	var trail_mesh: ArrayMesh
	var sparks: MultiMeshInstance3D
	var ground_mark: MeshInstance3D
	var show: SpellShow  # one with a script of its own does all by itself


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


## What the 2D game calls an effect (SpellFx) -> the spell of spells3d.json that shows it. What is missing here stays as it was drawn.
const SHOWN := {
	"bolt": "bolt", "lich_bolt": "lich_bolt", "venom_bolt": "venom_bolt", "corrupted_bolt": "corrupted_bolt",
	"crimson_hex_bolt": "corrupted_bolt", "void_hex_bolt": "void_hex_bolt",
	"pillar": "flamestroke", "wave": "knock_back", "wall": "flame_wall", "cloud": "poison"}
## What the 2D game calls an effect -> its own script (SpellShow) and the row of "shows" in spells3d.json with its colours.
const SHOWS := {
	"strike": preload("res://scripts/world3d/spells/sky_bolt.gd"), "nova": preload("res://scripts/world3d/spells/ice_nova.gd"),
	"heal": preload("res://scripts/world3d/spells/life_ribbons.gd"), "cure": preload("res://scripts/world3d/spells/life_ribbons.gd"),
	"bubble": preload("res://scripts/world3d/spells/ward_bubble.gd"),
	"lash": preload("res://scripts/world3d/spells/flame_lash.gd"), "chain": preload("res://scripts/world3d/spells/chain_bolt.gd"),
	"frost_wave": preload("res://scripts/world3d/spells/frost_wave.gd"), "gas": preload("res://scripts/world3d/spells/poison_gas.gd"),
	"blink": preload("res://scripts/world3d/spells/blink.gd"), "flash": preload("res://scripts/world3d/spells/blink.gd"),
	"glow": preload("res://scripts/world3d/spells/glow_orb.gd"), "charge": preload("res://scripts/world3d/spells/charge.gd"),
	"smoke_puff": preload("res://scripts/world3d/spells/fizzle.gd")}
const LASTING := ["glow", "charge", "bubble"]  # they stand for long and take no place from the others
const GONE := [0.26, 0.42]  # seconds of a blink in which the hero is nowhere; before, he still stands where he leaves
const HANDS := ["mixamorig_RightHand", "mixamorig_LeftHand"]
var _bubble: EffectEntry
var _glow: EffectEntry  # the hero's blue orb
var _warm := PackedStringArray()  # shaders of the shows still to be made ready
var _warming: Node3D
var _blinked := -10.0  # when, by _time
var _left := Vector3.INF  # from where
static var here: CombatFx  # the layer of the running 3D view, else null


## A spell cast in the game: places in 2D pixels as SpellFx.spawn has them. False = not shown in 3D, draw it as before.
static func cast(kind: String, from: Vector2, to: Array, color: Color) -> bool:
	if not is_instance_valid(here) or here.view == null or not (SHOWN.has(kind) or SHOWS.has(kind)):
		return false
	if SHOWS.has(kind):
		here._cast_show(kind, from, to)
	else:
		here._cast(kind, from, to, color)
	return true


## Is there a 3D view that shows spells?
static func shows() -> bool:
	return is_instance_valid(here) and here.view != null


## The hero begins to speak the words of spell `id`: its power gathers in his hand for `secs` seconds, or until he breaks off.
static func charge(id: String, secs: float) -> void:
	if shows():
		here._charge(id, secs)


## Is the hero just now on his way through a teleport? (ActorLayer does not draw him then.)
static func hero_gone() -> bool:
	return shows() and here._time - here._blinked > float(GONE[0]) and here._time - here._blinked < float(GONE[1])


const OPENS := 0.34  # seconds until he is flesh again
var _light_mat: ShaderMaterial


## How the hero's body is drawn just now: as he blinks away he is drawn out into a line, and unfolds from it where he comes.
static func hero_shape() -> Vector3:
	var t := here._time - here._blinked if shows() else 99.0
	if t < 0.0 or t > float(GONE[1]) + OPENS:
		return Vector3.ONE
	var k := pow(t / float(GONE[0]), 3.0) if t <= float(GONE[0]) else pow(1.0 - clampf((t - float(GONE[1])) / (OPENS * 0.6), 0.0, 1.0), 3.0)
	return Vector3(1.0 - 0.93 * k, 1.0 + 0.55 * k, 1.0 - 0.93 * k)


## 0 to 1: he is a figure of light that comes apart from his feet up (blink_body.gdshader); -1: he is flesh.
static func hero_light() -> float:
	var t := here._time - here._blinked if shows() else 99.0
	if t < 0.0 or t > float(GONE[1]) + OPENS:
		return -1.0
	return smoothstep(0.22, 1.0, t / float(GONE[0])) if t <= float(GONE[0]) else 0.70 * (1.0 - smoothstep(0.0, 0.60, (t - float(GONE[1])) / OPENS))  # (he unfolds whole)


const COOLS := 0.24  # seconds in which the light on him goes out


## Puts the light on all he is made of, lets it go out over his own looks, and takes it off again.
static func light_up(body: Node3D, gone: float) -> void:
	var t := here._time - here._blinked if shows() else 99.0
	var cool := clampf((t - float(GONE[1]) - OPENS) / COOLS, 0.0, 1.0)
	if here == null or (gone < 0.0 and not body.has_meta("of_light")):
		return
	if here._light_mat == null:
		here._light_mat = SpellShow.paint("blink_body", (cfg().get("shows", {}) as Dictionary).get("blink", {}), 0)
	for n: Node in body.find_children("*", "GeometryInstance3D", true, false):
		var g := n as GeometryInstance3D
		if g.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY:
			continue
		if gone >= 0.0:
			g.material_override = here._light_mat
			g.set_instance_shader_parameter("gone", gone)
			g.set_instance_shader_parameter("still", 1.0)
			g.set_instance_shader_parameter("feet", body.global_position)
		elif g.material_override == here._light_mat or g.material_overlay == here._light_mat:
			g.material_override = null
			g.material_overlay = here._light_mat if cool < 1.0 else null
			g.set_instance_shader_parameter("still", pow(1.0 - cool, 2.0))
	if gone >= 0.0 or cool < 1.0:
		body.set_meta("of_light", true)
	else:
		body.remove_meta("of_light")


## Where the hero still stands while the light takes him, though the game has already set him down at the other end; INF: at his place.
static func hero_leaves() -> Vector3:
	return here._left if shows() and here._time - here._blinked <= float(GONE[0]) else Vector3.INF


func _charge(id: String, secs: float) -> void:
	var rows: Dictionary = cfg().get("charges", {})
	var said := hero._casting
	spawn_show("charge", _stand(hero.position), _stand(hero.position), {"life": secs, "look": rows.get(id, rows.get("fireball", {})), "follow": func() -> Variant:
		return hand_of_hero() if is_instance_valid(hero) and (is_same(hero._casting, said) and not said.is_empty() or hero.jumping and hero._jump_cast or bool(hero.plan.get("cast_started", false))) else null})


## The ground under the middle of the hero's body (in some poses he leans or kneels far off his place).
func feet_of_hero() -> Vector3:
	var p := _bone_of_hero("mixamorig_Hips", Vector3.INF)
	var stand := view.place_of(hero)
	return stand if p == Vector3.INF else Vector3(p.x, stand.y, p.z)


## Where the hero's casting hand is (its middle), in this view.
func hand_of_hero() -> Vector3:
	return _bone_of_hero(HANDS[0], view.place_of(hero) + Vector3(0.0, 1.25, 0.0))


## Where the foe stands that is nearest to him; null: none is close.
func _near_foe() -> Variant:
	var near: Array[Monster] = hero._foes_near(hero.cell, 6.0) if is_instance_valid(hero) else []
	near.sort_custom(func(a: Monster, b: Monster) -> bool: return a.position.distance_squared_to(hero.position) < b.position.distance_squared_to(hero.position))
	return null if near.is_empty() else view.place_of(near[0])


## How far the middle of his body is from the place he stands on (he leans and kneels as he casts).
func lean_of_hero() -> Vector3:
	for l in view.layers:
		if l is ActorLayer:
			var a: Actor3D = (l as ActorLayer).bodies.get(hero)
			if a != null and a.body != null and a.body._skeleton != null and a.body._find_bone("mixamorig_Hips") >= 0:
				var off := a.body._skeleton.global_transform * a.body._skeleton.get_bone_global_pose(a.body._find_bone("mixamorig_Hips")).origin - a.global_position
				return Vector3(off.x, 0.0, off.z).limit_length(0.8)
	return Vector3.ZERO


func _bone_of_hero(bone_name: String, otherwise: Vector3) -> Vector3:
	var stand := view.place_of(hero)
	for l in view.layers:
		if l is ActorLayer:
			var a: Actor3D = (l as ActorLayer).bodies.get(hero)
			if a != null and a.body != null and a.body._skeleton != null:
				var bone := a.body._find_bone(bone_name)
				if bone >= 0:
					var p := a.body._skeleton.global_transform * a.body._skeleton.get_bone_global_pose(bone).origin - global_position
					if p.distance_to(stand) < 3.0:
						return p
	return otherwise


func _cast_show(kind: String, px: Vector2, to: Array) -> void:
	if kind == "bubble":  # (a child of the hero, so its place is his)
		px = hero.position
	var from := _stand(px)
	var spots: Array[Vector3] = []
	var rest: Array = []
	for v: Variant in to:
		if v is Vector2:
			spots.append(_stand(v))
		else:
			rest.append(v)
	var goal := spots[0] if not spots.is_empty() else from
	var his := hero != null and px.distance_to(hero.position) < 2.0
	var opts := {"foes": spots, "hand": hand_of_hero() if his else from + Vector3(0.0, 1.0, 0.0)}
	if his:
		opts["hand_now"] = hand_of_hero
	match kind:
		"lash":
			opts.merge({"reach": rest[0], "arc": rest[1]})
		"frost_wave":
			opts.merge({"wide": rest[0], "speed": rest[1], "ice": rest[2], "reach": from.distance_to(Vector3(goal.x, from.y, goal.z))})
		"gas":
			var foe: Variant = rest[0]
			opts.merge({"stays": rest[1], "follow": func() -> Variant: return view.place_of(foe) if is_instance_valid(foe) and (foe as Monster).is_alive() else null})
		"blink":
			_blinked = _time
			opts["lean"] = lean_of_hero()
			_left = from
		"nova":
			opts["reach"] = float(rest[0]) if not rest.is_empty() else 4.0
		"heal", "cure":
			opts["follow"] = func() -> Variant: return feet_of_hero() if is_instance_valid(hero) else null
		"bubble":
			opts.merge({"life": float(rest[0]), "hp": func() -> float: return hero.hp if is_instance_valid(hero) else 0.0, "follow": func() -> Variant: return feet_of_hero() if is_instance_valid(hero) else null, "by": func() -> Variant: return _near_foe()})
			if _bubble != null and _effects.has(_bubble):
				_bubble.show.call("end")
	var e := spawn_show(kind, from, goal, opts)
	if kind == "bubble":
		_bubble = e


## One of the spells with a script of their own (SHOWS). `opts`: hand, foes, look, and what the script asks for.
func spawn_show(kind: String, from: Vector3, to: Vector3, opts := {}) -> EffectEntry:
	var e := EffectEntry.new()
	e.id = _next_seq
	_next_seq += 1
	e.spell_id = kind
	e.kind = "show"
	e.from = from
	e.to = to
	e.pos = to
	var s: SpellShow = (SHOWS[kind] as GDScript).new()
	s.fx = self
	s.from = from
	s.to = to
	s.hand = opts.get("hand", from + Vector3(0.0, 1.2, 0.0))
	s.opts = opts
	s.hand_now = opts.get("hand_now", Callable())
	s.look = opts.get("look", (cfg().get("shows", {}) as Dictionary).get(kind, {}))
	s.number = hash([world_seed, kind, e.id])
	s.full = kind in LASTING or full_size_count() < int(cfg().get("max_full_effects", 3))
	e.full_size = s.full and not kind in LASTING and kind != "smoke_puff"
	s.plan()
	e.life = minf(s.life, 1.2)
	e.total_life = s.life
	e.show = s
	if _live:
		s.root = _new_root(e)
		s.begin()
	_effects.append(e)
	s.step(0.0)
	return e


## Right after loading the shows' shaders are made ready one a step, out of sight, so that the first cast in a fight does not stutter.
func _warm_up() -> void:
	if is_instance_valid(_warming):
		_warming.queue_free()
		_warming = null
	if _warm.is_empty():
		return
	var name_ := _warm[-1]
	_warm.remove_at(_warm.size() - 1)
	_warming = MeshInstance3D.new()
	(_warming as MeshInstance3D).mesh = SpellShow.grid(1, 1)
	(_warming as MeshInstance3D).material_override = SpellShow.paint(name_, (cfg().get("shows", {}) as Dictionary).get("lash", {}), -1, false)
	(_warming as MeshInstance3D).set_instance_shader_parameter("age", -1.0)
	_warming.scale = Vector3.ONE * 0.001
	_warming.position = view.place_of(hero) if hero != null else Vector3.ZERO
	add_child(_warming)


## The hero's Glow: there as long as the spell burns.
func _tend_glow() -> void:
	if hero == null or not is_instance_valid(hero):
		return
	var on := hero.glow_left > 0.0 and hero.visible and not hero.is_ghost
	if on and (_glow == null or not _effects.has(_glow)):
		_glow = spawn_show("glow", view.place_of(hero), view.place_of(hero), {"hand": hand_of_hero(), "follow": func() -> Variant: return view.place_of(hero) if is_instance_valid(hero) else null})
	elif not on and _glow != null:
		_glow.show.call("end")
		_glow = null


func _cast(kind: String, from: Vector2, to: Array, color: Color) -> void:
	var id: String = SHOWN[kind]
	if kind == "cloud" and color.g < color.b:
		id = "hex"
	if kind == "bubble":  # (a child of the hero: it goes where he goes, as long as the spell lasts)
		spawn_spell(id, view.place_of(hero), view.place_of(hero), {"life": float(to[0]), "follow_fn": func() -> Vector3: return view.place_of(hero) if is_instance_valid(hero) else Vector3.ZERO})
		return
	var hand := _stand(from) + Vector3(0.0, 1.1, 0.0)
	var spots := to.filter(func(p: Variant) -> bool: return p is Vector2)
	if spots.is_empty():  # round the caster
		spawn_spell(id, _stand(from), _stand(from), {"radius": float(to[0])} if kind == "nova" and not to.is_empty() else {})
	for p: Vector2 in spots:
		var target := _stand(p)
		var more := {"life": float(to[-1]), "scorch_life": 0.0} if kind == "wall" else {}
		spawn_spell(id, hand, target + Vector3(0.0, 0.8 if id.ends_with("bolt") and kind != "strike" else 0.0, 0.0), more)


func _stand(px: Vector2) -> Vector3:
	var p := Iso3D.from_px(px, view.zero)
	return Vector3(p.x, _ground_y(p.x, p.z), p.z)


func setup(the_view: World3DView) -> void:
	super.setup(the_view)
	here = self
	if world != null and world.generator != null:
		world_seed = int(world.generator.world_seed)
	if _live:
		_warm = SpellShow.shaders()


## Standalone setup for lab scenes, sample shots, and headless unit tests.
func setup_standalone(light_grid: LightGrid, height_fn: Callable = Callable(), seed_val: int = 7) -> void:
	grid_override = light_grid
	ground_height_fn = height_fn
	world_seed = seed_val


func _exit_tree() -> void:
	if here == self:
		here = null
	clear_effects()


func clear_effects() -> void:
	var g := _grid()
	for e in _effects:
		if e.show != null:
			e.show.finish()
			e.root = null
		if e.light_id >= 0 and g != null:
			g.remove(e.light_id)
			e.light_id = -1
		if e.root != null and is_instance_valid(e.root):
			e.root.queue_free()
	_effects.clear()
	_glow = null
	_bubble = null
	_shake_left = 0.0
	_hit_stop_left = 0.0


func active_count() -> int:
	return _effects.size()


func full_size_count() -> int:
	var n := 0
	for e in _effects:
		if not e.full_size:
			continue
		if e.kind in ["weapon_trail", "hit_sparks", "fall_dust"]:
			continue
		if e.kind == "bolt":
			if not e.impacted or e.impact_age < 0.45:
				n += 1
		else:
			if e.age < e.life * 0.85:
				n += 1
	return n


func active_light_count() -> int:
	var n := 0
	for e in _effects:
		if e.light_id >= 0:
			n += 1
	return n


## Triggers a tiny visual-only camera shake (can be disabled via `screen_shake_enabled = false`).
func trigger_shake(amplitude: float = 0.12, duration: float = 0.16) -> void:
	if not screen_shake_enabled:
		return
	_shake_amp = maxf(_shake_amp, clampf(amplitude, 0.0, 0.45))
	_shake_dur = maxf(duration, 0.04)
	_shake_left = maxf(_shake_left, _shake_dur)


func shake_offset() -> Vector2:
	if not screen_shake_enabled or _shake_left <= 0.0:
		return Vector2.ZERO
	var u := clampf(_shake_left / maxf(_shake_dur, 0.001), 0.0, 1.0)
	var amp := _shake_amp * u * u
	return Vector2(sin(_time * 97.0) * amp, cos(_time * 83.0) * amp)


func trigger_hit_stop(duration: float = 0.08) -> void:
	_hit_stop_left = maxf(_hit_stop_left, clampf(duration, 0.0, 0.18))


func visual_time_scale() -> float:
	return 0.18 if _hit_stop_left > 0.0 else 1.0


## Spawns a 3D spell effect from `from_pos` to `to_pos` (world 3D coordinates relative to Iso3D.origin).
## Pass `opts["follow_fn"] = func() -> Vector3` for buffs like Mage Armour (`shield`) or `heal` to track the Hero!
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
	e.pos = from_pos if e.kind in ["bolt", "shield", "heal"] else to_pos
	if opts.has("follow_fn") and opts["follow_fn"] is Callable:
		e.follow_fn = opts["follow_fn"]
	var flat_delta := Vector3(to_pos.x - from_pos.x, 0.0, to_pos.z - from_pos.z)
	e.dir = flat_delta.normalized() if flat_delta.length_squared() > 0.0001 else Vector3(0.7071, 0.0, 0.7071)
	e.yaw = atan2(e.dir.x, e.dir.z)
	e.ground_y = _ground_y(e.pos.x, e.pos.z)

	var base_life := float(spec.get("life", 0.78))
	e.is_fire = bool(spec.get("is_fire", e.kind in ["bolt", "burst", "rain"]))
	e.dice = _det_float([world_seed, spell_id, e.id, int(round(from_pos.x * 10.0)), int(round(from_pos.z * 10.0))])

	e.radius = float(spec.get("radius", 1.25)) * e.scale
	e.pillar_height = float(spec.get("pillar_height", 2.25)) * e.scale
	e.beam_width = float(spec.get("width", 0.24)) * e.scale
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

	if e.kind == "bolt":
		var dist := from_pos.distance_to(to_pos)
		var speed := maxf(float(spec.get("speed", 11.5)), 0.5)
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
		e.trail_pts.resize(TRAIL_POINTS)
		for i in TRAIL_POINTS:
			e.trail_pts[i] = from_pos
	else:
		e.fly_time = 0.0
		e.life = maxf(float(opts.get("life", base_life)), 0.15)
		e.impact_ground_mark = bool(spec.get("impact_ground_mark", e.kind == "burst"))
		e.scorch_life = float(spec.get("scorch_life", 0.0)) * (1.0 if e.full_size else 0.7)
		e.total_life = maxf(e.life, e.scorch_life if e.impact_ground_mark else e.life)
		e.burst_life = e.life

	var g := _grid()
	if g != null and active_light_count() < max_lights and e.light_power > 0.01:
		var lpos := e.to if e.kind == "beam" else e.pos
		var high := clampf(lpos.y - _ground_y(lpos.x, lpos.z), 0.35, 2.2)
		e.light_id = g.add(Vector2(lpos.x, lpos.z), e.light_color * e.light_power, e.light_reach, e.light_flame, high)

	if _live:
		_build_visuals(e, spec)

	_effects.append(e)
	_sync_effect(e, 0.0)
	return e


## Spawns a sweeping 3D crescent weapon slash ribbon around `origin` facing `yaw` (radians).
func spawn_weapon_trail(origin: Vector3, yaw: float, opts: Dictionary = {}) -> EffectEntry:
	var data := cfg()
	var wt: Dictionary = (data.get("weapon_trail", {}) as Dictionary).duplicate(true)
	for k: String in opts:
		wt[k] = opts[k]

	var e := EffectEntry.new()
	e.id = _next_seq
	_next_seq += 1
	e.spell_id = String(opts.get("spell_id", "weapon_trail"))
	e.kind = "weapon_trail"
	e.full_size = true
	e.scale = float(opts.get("scale", 1.0))
	e.from = origin
	e.to = origin
	e.pos = origin
	e.yaw = yaw
	e.dir = Vector3(sin(yaw), 0.0, cos(yaw))
	e.ground_y = _ground_y(origin.x, origin.z)
	e.life = maxf(float(wt.get("life", 0.34)), 0.12)
	e.total_life = e.life
	e.radius = float(wt.get("radius", 1.18)) * e.scale
	e.trail_width = float(wt.get("width", 0.62)) * e.scale
	e.dice = _det_float([world_seed, "slash", e.id, int(round(origin.x * 10.0))])
	e.is_fire = false
	e.light_color = _color_from(wt.get("light_color", "b8d6ff"))
	e.light_reach = float(wt.get("light_reach", 3.4)) * e.scale
	e.light_flame = 0.8
	e.light_power = float(wt.get("light_power", 1.25))

	var g := _grid()
	var max_lights := int(data.get("max_lights", 8))
	if g != null and active_light_count() < max_lights and e.light_power > 0.01:
		e.light_id = g.add(Vector2(origin.x, origin.z), e.light_color * e.light_power, e.light_reach, e.light_flame, 1.0)

	if _live:
		_build_weapon_trail_visuals(e, wt)

	_effects.append(e)
	_sync_effect(e, 0.0)
	return e


## Spawns material-specific impact sparks/splinters/droplets (`metal`, `stone`, `wood`, `flesh`, `bone`, `magic`).
func spawn_hit_sparks(pos: Vector3, dir: Vector3, material_id: String = "metal", opts: Dictionary = {}) -> EffectEntry:
	var data := cfg()
	var mats: Dictionary = data.get("materials", {})
	var mat_key := material_id if mats.has(material_id) else "metal"
	var mspec: Dictionary = (mats.get(mat_key, {}) as Dictionary).duplicate(true)
	for k: String in opts:
		mspec[k] = opts[k]

	var e := EffectEntry.new()
	e.id = _next_seq
	_next_seq += 1
	e.spell_id = "hit_" + mat_key
	e.kind = "hit_sparks"
	e.material_id = mat_key
	e.full_size = true
	e.scale = float(opts.get("scale", 1.0))
	e.from = pos
	e.to = pos
	e.pos = pos
	e.dir = dir.normalized() if dir.length_squared() > 0.0001 else Vector3(0.0, 0.35, 1.0).normalized()
	e.ground_y = _ground_y(pos.x, pos.z)
	e.life = maxf(float(opts.get("life", 0.64)), 0.20)
	e.total_life = e.life
	e.spark_speed = float(mspec.get("speed", 3.6))
	e.dice = _det_float([world_seed, "hit", mat_key, e.id])
	e.is_fire = mat_key in ["metal", "stone"]
	e.light_color = _color_from(mspec.get("color", "ffe8a0"))
	e.light_reach = 3.8 * e.scale
	e.light_flame = 0.85
	e.light_power = float(mspec.get("light", 0.0))

	var g := _grid()
	var max_lights := int(data.get("max_lights", 8))
	if g != null and active_light_count() < max_lights and e.light_power > 0.05:
		e.light_id = g.add(Vector2(pos.x, pos.z), e.light_color * e.light_power, e.light_reach, e.light_flame, clampf(pos.y - e.ground_y, 0.35, 1.6))

	if _live:
		_build_hit_sparks_visuals(e, mspec)

	_effects.append(e)
	_sync_effect(e, 0.0)
	return e


## Spawns a volumetric 3D billowing dust cloud when a creature/hero falls or slams the ground.
func spawn_fall_dust(pos: Vector3, radius_scale: float = 1.0, opts: Dictionary = {}) -> EffectEntry:
	var data := cfg()
	var dspec: Dictionary = (data.get("fall_dust", {}) as Dictionary).duplicate(true)
	for k: String in opts:
		dspec[k] = opts[k]

	var e := EffectEntry.new()
	e.id = _next_seq
	_next_seq += 1
	e.spell_id = "fall_dust"
	e.kind = "fall_dust"
	e.full_size = true
	e.scale = maxf(radius_scale, 0.35)
	e.ground_y = _ground_y(pos.x, pos.z)
	var gp := Vector3(pos.x, e.ground_y + 0.02, pos.z)
	e.from = gp
	e.to = gp
	e.pos = gp
	e.dir = Vector3.UP
	e.radius = float(dspec.get("radius", 0.92)) * e.scale
	e.life = maxf(float(dspec.get("life", 0.82)), 0.30)
	e.total_life = e.life
	e.dice = _det_float([world_seed, "dust", e.id])
	e.light_power = 0.0

	if _live:
		_build_fall_dust_visuals(e, dspec)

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
		if e.show != null:
			e.show.shift(by)
			continue
		if e.root != null and is_instance_valid(e.root):
			e.root.position += by


func step(delta: float) -> void:
	_time += delta
	if _shake_left > 0.0:
		_shake_left = maxf(0.0, _shake_left - delta)
		if _shake_left <= 0.0:
			_shake_amp = 0.0
	if _hit_stop_left > 0.0:
		_hit_stop_left = maxf(0.0, _hit_stop_left - delta)
	if view != null and hero != null:
		_tend_glow()
		if not _warm.is_empty() or _warming != null:
			_warm_up()
	var g := _grid()
	var i := _effects.size() - 1
	while i >= 0:
		var e := _effects[i]
		e.age += delta
		if e.show != null:
			e.show.age = e.age
			e.show.step(delta)
			e.total_life = e.show.life
			if e.age >= e.total_life:
				e.show.finish()
				_effects.remove_at(i)
			i -= 1
			continue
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
	if e.kind == "bolt":
		var u_fly := clampf(e.age / maxf(e.fly_time, 0.001), 0.0, 1.0)
		var prev_pos := e.pos
		if u_fly < 1.0:
			var t_pos := pow(u_fly, 0.92)
			var base := e.from.lerp(e.to, t_pos)
			base.y += sin(PI * t_pos) * e.arc * e.scale
			e.pos = base
			if e.age > 0.0001 and (e.pos - prev_pos).length_squared() > 1e-6:
				e.dir = (e.pos - prev_pos).normalized()
			_advance_trail(e)
		else:
			if not e.impacted:
				e.impacted = true
				e.pos = e.to
				_advance_trail(e)
			e.impact_age = maxf(0.0, e.age - e.fly_time)
		e.ground_y = _ground_y(e.pos.x, e.pos.z)
		_update_bolt_light(e)
		if e.root != null and is_instance_valid(e.root):
			_update_bolt_visuals(e)
		return

	if e.follow_fn.is_valid():
		var fpos: Variant = e.follow_fn.call()
		if fpos is Vector3:
			e.pos = fpos as Vector3

	e.ground_y = _ground_y(e.pos.x, e.pos.z)
	_update_kind_light(e)
	if e.root == null or not is_instance_valid(e.root):
		return
	match e.kind:
		"burst":
			_update_burst_visuals(e)
		"ground_ring":
			_update_ground_ring_visuals(e)
		"beam":
			_update_beam_visuals(e)
		"shield":
			_update_shield_visuals(e)
		"rain":
			_update_rain_visuals(e)
		"heal":
			_update_heal_visuals(e)
		"weapon_trail":
			_update_weapon_trail_visuals(e)
		"hit_sparks":
			_update_hit_sparks_visuals(e)
		"fall_dust":
			_update_fall_dust_visuals(e)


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
		var sample_u := clampf(e.age / maxf(e.fly_time, 0.001) - f * (actual_len / maxf(e.from.distance_to(e.to), 0.5)), 0.0, 1.0)
		var pt := e.from.lerp(e.to, pow(sample_u, 0.92))
		pt.y += sin(PI * pow(sample_u, 0.92)) * e.arc * e.scale
		var curl := f * f
		pt.y += curl * 0.24 * e.scale
		pt += side * (sin(f * 5.2 - e.age * 11.0 + e.dice * TAU) * 0.065 * curl * e.scale)
		e.trail_pts[idx] = pt


func _update_bolt_light(e: EffectEntry) -> void:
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
		var burn_dur := 0.68
		if e.impact_age >= burn_dur:
			g.remove(e.light_id)
			e.light_id = -1
			return
		var t := e.impact_age / burn_dur
		var flash := exp(-t * 6.5) * e.impact_flare * 0.70 + (1.0 - smoothstep(0.15, 1.0, t)) * 0.95
		var reach_now := lerpf(e.light_reach * e.impact_reach_mult, e.light_reach * 0.45, smoothstep(0.0, 1.0, t))
		var flare_col := e.light_color.lerp(e.light_color.lightened(0.3), clampf(exp(-t * 10.0), 0.0, 0.4))
		g.move(e.light_id, Vector2(e.to.x, e.to.z), reach_now)
		g.tint(e.light_id, flare_col * (e.light_power * flash * flicker))
		g.burn(e.light_id, pool_sz * (1.0 + 0.12 * exp(-t * 5.0)), shake)


func _update_kind_light(e: EffectEntry) -> void:
	var g := _grid()
	if g == null or e.light_id < 0:
		return
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	if u >= 1.0:
		g.remove(e.light_id)
		e.light_id = -1
		return
	var flicker := FireLight.at(_time, e.dice, true) if e.is_fire else FireLight.calm(_time, e.dice, 0.08)
	var pool_sz := FireLight.size(_time, e.dice) if e.is_fire else 1.0
	var shake := FireLight.shake(_time, e.dice) if e.is_fire else Vector2.ZERO
	var lpos := e.pos
	var mult := 1.0
	var reach := e.light_reach
	match e.kind:
		"burst":
			# Sustained roaring firelight across the 2.15s burn, with hot initial ground-eruption flare!
			var surge := exp(-u * 11.0) * 1.15
			var sustain := smoothstep(0.0, 0.08, u) * (1.0 - smoothstep(0.72, 1.0, u)) * 1.12
			var simmer := 0.88 + 0.18 * sin(e.age * 19.0 + e.dice * 11.0)
			mult = (surge + sustain) * simmer
			reach = e.light_reach * lerpf(1.12, 0.62, smoothstep(0.55, 1.0, u))
		"ground_ring":
			mult = (exp(-u * 4.8) * 1.15 + (1.0 - smoothstep(0.38, 1.0, u)) * 0.75)
			reach = e.light_reach * lerpf(0.65, 1.25, pow(u, 0.42))
		"beam":
			# Authentic 3-stroke lightning strike flash illuminating the night street!
			var s1 := exp(-pow((u - 0.10) / 0.10, 2.0)) * 1.75
			var s2 := exp(-pow((u - 0.38) / 0.08, 2.0)) * 1.25
			var tail := exp(-u * 5.2) * 0.40
			mult = s1 + s2 + tail
			lpos = e.to
			reach = e.light_reach * (0.75 + 0.45 * clampf(s1 + s2, 0.0, 1.5))
		"shield":
			var ramp := clampf(e.age / 0.24, 0.0, 1.0)
			var end_f := 1.0 - smoothstep(0.95, 1.0, u)
			mult = ramp * end_f * (0.88 + 0.12 * sin(e.age * 3.8))
		"rain":
			# Compact Single Hero Meteor: warm light sweeps down sky-path during descent (u < 0.34),
			# flares crisply on touchdown (u = 0.34), then smolders down cleanly!
			var imp_u := 0.34
			if u < imp_u:
				var fc := pow(clampf(u / imp_u, 0.0, 1.0), 1.35)
				lpos = e.pos + Vector3(-3.2, 0.0, -2.0) * (1.0 - fc)
				mult = lerpf(0.32, 1.15, fc)
				reach = e.light_reach * lerpf(0.72, 1.02, fc)
			else:
				var post := clampf((u - imp_u) / (1.0 - imp_u), 0.0, 1.0)
				var flash := exp(-post * 10.5) * 1.75 + (1.0 - smoothstep(0.18, 1.0, post)) * 0.85
				mult = flash
				reach = e.light_reach * lerpf(1.28, 0.56, smoothstep(0.0, 1.0, post))
		"heal":
			var env := smoothstep(0.0, 0.14, u) * (1.0 - smoothstep(0.72, 1.0, u))
			mult = env * (0.88 + 0.14 * sin(e.age * 5.5))
		"weapon_trail":
			mult = (1.0 - smoothstep(0.15, 1.0, u)) * 1.15
		"hit_sparks":
			mult = exp(-u * 7.5) * 1.45
	g.move(e.light_id, Vector2(lpos.x, lpos.z), reach)
	g.tint(e.light_id, e.light_color * (e.light_power * mult * flicker))
	g.burn(e.light_id, pool_sz, shake)


# --- Visual construction dispatch -------------------------------------------------------------------------------------

func _build_visuals(e: EffectEntry, spec: Dictionary) -> void:
	match e.kind:
		"bolt":
			_build_bolt_visuals(e, spec)
		"burst":
			_build_burst_visuals(e, spec)
		"ground_ring":
			_build_ground_ring_visuals(e, spec)
		"beam":
			_build_beam_visuals(e, spec)
		"shield":
			_build_shield_visuals(e, spec)
		"rain":
			_build_rain_visuals(e, spec)
		"heal":
			_build_heal_visuals(e, spec)
		_:
			_build_bolt_visuals(e, spec)


static func _palette(spec: Dictionary) -> Dictionary:
	var c_core := _color_from(spec.get("core_color", "fff6d6"))
	var c_mid := _color_from(spec.get("mid_color", "ff8a18"))
	var c_edge := _color_from(spec.get("edge_color", "d42606"))
	var c_smoke := _color_from(spec.get("smoke_color", "160f10"))
	var key := "%s_%s_%s_%s" % [c_core.to_html(false), c_mid.to_html(false), c_edge.to_html(false), c_smoke.to_html(false)]
	return {"core": c_core, "mid": c_mid, "edge": c_edge, "smoke": c_smoke, "key": key}


func _new_root(e: EffectEntry) -> Node3D:
	var root := Node3D.new()
	root.name = "Spell_%s_%d" % [e.spell_id, e.id]
	add_child(root)
	e.root = root
	return root


# --- 1. BOLT (Fire Bolt v12) ------------------------------------------------------------------------------------------

func _build_bolt_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var c_core: Color = pal.core; var c_mid: Color = pal.mid; var c_edge: Color = pal.edge; var c_smoke: Color = pal.smoke
	var pal_key: String = pal.key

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
		e.glow.set_instance_shader_parameter("power", 0.55)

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
			e.burst.position = e.to + Vector3(0.0, 0.04 * e.scale, 0.0) + Vector3(0.72, 0.10, 0.72) * 0.50 * e.scale  # (towards the camera: it swallows whoever is hit)
			e.burst.basis = impact_basis
			e.burst.set_instance_shader_parameter("burst_u", burst_u)
			e.burst.set_instance_shader_parameter("age", e.impact_age)
			e.burst.set_instance_shader_parameter("spread", e.burst_radius * 1.22)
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
			e.glow.set_instance_shader_parameter("power", (exp(-glow_u * 6.5) * 0.60 + (1.0 - glow_u) * 0.28))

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


# --- 2. BURST (Compact AAA Diablo 4 Flamestrike / Flame Wall / Poison / Hex) -----------------------------------------

func _build_burst_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var c_core: Color = pal.core; var c_mid: Color = pal.mid; var c_edge: Color = pal.edge; var c_smoke: Color = pal.smoke
	var pal_key: String = pal.key

	# 1. Tight charred cobblestone magma crater (NO huge glowing orange puddle!)
	var mark := MeshInstance3D.new()
	mark.mesh = _ground_mesh()
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mark.material_override = _material("ground_" + pal_key, SHADER_GROUND, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -5)
	mark.set_instance_shader_parameter("phase", e.dice)
	root.add_child(mark)
	e.ground_mark = mark

	# 2. Compact core heat bloom
	var glow := MeshInstance3D.new()
	glow.mesh = _quad_mesh()
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.material_override = _material("glow_" + pal_key, SHADER_GLOW, {
		"core_color": c_core, "halo_color": c_mid,
	}, -4)
	glow.set_instance_shader_parameter("phase", e.dice)
	root.add_child(glow)
	e.glow = glow

	# 3. 16 chiseled 3D upturned fractured lava-earth slabs + 14 levitating molten rock shards in the updraft!
	var slabs := MultiMeshInstance3D.new()
	slabs.multimesh = _crater_slab_multimesh()
	slabs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	slabs.material_override = _material("cslabs_" + pal_key, SHADER_CRATER_SLABS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -2)
	slabs.set_instance_shader_parameter("phase", e.dice)
	slabs.set_instance_shader_parameter("levitate_enable", 1.0)
	root.add_child(slabs)
	e.shards = slabs

	# 4. Inner true 3D volumetric raymarched fire heart & curling backlit smoke crown (12 tris!)
	var vol_fire := MeshInstance3D.new()
	vol_fire.mesh = _vol_box_mesh()
	vol_fire.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	vol_fire.material_override = _material("fstrike_vol_" + pal_key, SHADER_FLAMESTRIKE, {
		"vol_noise": _vol_noise_tex(),
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -2)
	vol_fire.set_instance_shader_parameter("phase", e.dice)
	root.add_child(vol_fire)
	e.extra_mesh = vol_fire

	# 5. Six sculpted 3D braided liquid-fire helical vortex ribbons whipping upward & blooming at the crown!
	var ribbons := MeshInstance3D.new()
	ribbons.mesh = _fire_vortex_ribbon_mesh()
	ribbons.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ribbons.material_override = _material("frib_" + pal_key, SHADER_FIRE_RIBBON, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	ribbons.set_instance_shader_parameter("phase", e.dice)
	ribbons.set_instance_shader_parameter("mode", 0.0)
	root.add_child(ribbons)
	e.trail = ribbons

	# 6. Crisp ground ignition shockwave ring
	var ring := MeshInstance3D.new()
	ring.mesh = _quad_mesh()
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.material_override = _material("ring_" + pal_key, SHADER_RING, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	ring.set_instance_shader_parameter("phase", e.dice)
	root.add_child(ring)
	e.ring = ring

	# 7. Delicate rising molten ember sparks drifting upward out of the volumetric flame vortex
	var spark_n := int(spec.get("spark_count", 72))
	if not e.full_size:
		spark_n = maxi(24, spark_n / 2)
	var sparks := MultiMeshInstance3D.new()
	sparks.multimesh = _spark_multimesh(spark_n)
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.material_override = _material("sparks_" + pal_key, SHADER_SPARKS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	root.add_child(sparks)
	e.sparks = sparks


func _update_burst_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	var gp := Vector3(e.pos.x, e.ground_y, e.pos.z)
	var up_basis := Basis(Vector3.RIGHT, Vector3.FORWARD, Vector3.UP)

	var sc_u := clampf(e.age / maxf(e.scorch_life, 0.1), 0.0, 1.0)
	e.ground_mark.visible = sc_u < 1.0
	if e.ground_mark.visible:
		var grow := 0.45 + 0.55 * clampf(e.age / 0.14, 0.0, 1.0)
		e.ground_mark.position = gp + Vector3(0.0, 0.035, 0.0)
		e.ground_mark.rotation = Vector3(0.0, e.dice * TAU, 0.0)
		e.ground_mark.scale = Vector3(e.scorch_radius * grow, 1.0, e.scorch_radius * grow)
		e.ground_mark.set_instance_shader_parameter("mode", 1.0)
		e.ground_mark.set_instance_shader_parameter("age", e.age * 0.42)
		e.ground_mark.set_instance_shader_parameter("power", 1.0 - smoothstep(0.72, 1.0, sc_u))

	e.shards.visible = u < 1.0
	if e.shards.visible:
		e.shards.position = gp
		e.shards.set_instance_shader_parameter("life_u", u)
		e.shards.set_instance_shader_parameter("age", e.age)
		e.shards.set_instance_shader_parameter("radius", e.radius * 1.18)
		e.shards.set_instance_shader_parameter("power", 1.08)

	e.extra_mesh.visible = u < 1.0
	if e.extra_mesh.visible:
		var box_w := e.radius * 3.65
		var box_h := e.pillar_height * 1.18
		e.extra_mesh.position = gp + Vector3(0.0, box_h * 0.5, 0.0)
		e.extra_mesh.scale = Vector3(box_w, box_h, box_w)
		e.extra_mesh.set_instance_shader_parameter("life_u", u)
		e.extra_mesh.set_instance_shader_parameter("age", e.age)
		e.extra_mesh.set_instance_shader_parameter("power", 0.96)

	e.trail.visible = u < 1.0
	if e.trail.visible:
		e.trail.position = gp
		e.trail.scale = Vector3(e.radius * 1.15, e.pillar_height * 0.96, e.radius * 1.15)
		e.trail.set_instance_shader_parameter("life_u", u)
		e.trail.set_instance_shader_parameter("age", e.age)
		e.trail.set_instance_shader_parameter("power", 1.12)

	var r_u := clampf(e.age / 0.22, 0.0, 1.0)
	e.ring.visible = r_u < 1.0
	if e.ring.visible:
		e.ring.position = gp + Vector3(0.0, 0.20 * e.scale, 0.0)
		e.ring.scale = Vector3.ONE * (e.ring_radius * (0.45 + 0.62 * r_u))
		e.ring.set_instance_shader_parameter("burst_u", r_u)
		e.ring.set_instance_shader_parameter("age", e.age)
		e.ring.set_instance_shader_parameter("power", 0.85)

	# Restrained brief ground-crater ignition flash ONLY
	var g_u := clampf(e.age / 0.22, 0.0, 1.0)
	e.glow.visible = g_u < 1.0
	if e.glow.visible:
		e.glow.position = gp + Vector3(0.0, 0.16 * e.scale, 0.0)
		e.glow.scale = Vector3.ONE * (e.glow_radius * (0.60 + 0.40 * g_u))
		e.glow.set_instance_shader_parameter("age", e.age)
		e.glow.set_instance_shader_parameter("power", exp(-g_u * 7.0) * 0.60)

	e.sparks.visible = u < 1.0
	if e.sparks.visible:
		e.sparks.position = gp + Vector3(0.0, 0.26 * e.scale, 0.0)
		e.sparks.basis = up_basis
		e.sparks.set_instance_shader_parameter("mode", 1.0)
		e.sparks.set_instance_shader_parameter("spread", e.scale * 0.68)
		e.sparks.set_instance_shader_parameter("age", e.age)
		e.sparks.set_instance_shader_parameter("burst_age", e.age * 0.48)
		e.sparks.set_instance_shader_parameter("power", 1.05 * (1.0 - smoothstep(0.75, 1.0, u)))


# --- 3. GROUND RING (Frost Nova with Refractive Ice Shards & Gravity Shatter Crumble!) --------------------------------

func _build_ground_ring_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var c_core: Color = pal.core; var c_mid: Color = pal.mid; var c_edge: Color = pal.edge
	var pal_key: String = pal.key

	# 1. Subtle crystalline rime-frost cracks creeping over cobblestones (NO bright neon circle!)
	var mark := MeshInstance3D.new()
	mark.mesh = _ground_mesh()
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mark.material_override = _material("gring_" + pal_key, SHADER_GROUND_RING, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -5)
	mark.set_instance_shader_parameter("phase", e.dice)
	mark.set_instance_shader_parameter("mode", 0.0)
	root.add_child(mark)
	e.ground_mark = mark

	# 2. Brief frosty burst glow at ignition
	var glow := MeshInstance3D.new()
	glow.mesh = _quad_mesh()
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.material_override = _material("glow_" + pal_key, SHADER_GLOW, {
		"core_color": c_core, "halo_color": c_mid,
	}, -4)
	glow.set_instance_shader_parameter("phase", e.dice)
	root.add_child(glow)
	e.glow = glow

	# 3. 32 sculpted refractive glass-ice crystal clusters that crack & shatter top-down (NEVER shrink!)
	var shards := MultiMeshInstance3D.new()
	shards.multimesh = _shard_multimesh()
	shards.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	shards.material_override = _material("shards_" + pal_key, SHADER_SHARDS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -2)
	shards.set_instance_shader_parameter("phase", e.dice)
	root.add_child(shards)
	e.shards = shards

	# 4. 128 tumbling angular 3D ice chunks bursting out of every shattering crystal under real gravity!
	var debris := MultiMeshInstance3D.new()
	debris.multimesh = _ice_debris_multimesh()
	debris.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	debris.material_override = _material("icedeb_" + pal_key, SHADER_ICE_DEBRIS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	debris.set_instance_shader_parameter("phase", e.dice)
	root.add_child(debris)
	e.debris = debris

	# 5. Glittering ice-crystal dust & frost sparks
	var spark_n := int(spec.get("spark_count", 72))
	if not e.full_size:
		spark_n = maxi(24, spark_n / 2)
	var sparks := MultiMeshInstance3D.new()
	sparks.multimesh = _spark_multimesh(spark_n)
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.material_override = _material("sparks_" + pal_key, SHADER_SPARKS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	root.add_child(sparks)
	e.sparks = sparks


func _update_ground_ring_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	var gp := Vector3(e.pos.x, e.ground_y, e.pos.z)
	var up_basis := Basis(Vector3.RIGHT, Vector3.FORWARD, Vector3.UP)

	e.ground_mark.visible = u < 1.0
	e.ground_mark.position = gp + Vector3(0.0, 0.036, 0.0)
	e.ground_mark.rotation = Vector3(0.0, e.dice * TAU, 0.0)
	e.ground_mark.scale = Vector3(e.radius, 1.0, e.radius)
	e.ground_mark.set_instance_shader_parameter("life_u", u)
	e.ground_mark.set_instance_shader_parameter("age", e.age)
	e.ground_mark.set_instance_shader_parameter("power", 0.92)

	e.shards.visible = u < 1.0
	e.shards.position = gp + Vector3(0.0, 0.01, 0.0)
	e.shards.set_instance_shader_parameter("life_u", u)
	e.shards.set_instance_shader_parameter("radius", e.radius * 0.88)
	e.shards.set_instance_shader_parameter("power", 1.0)

	e.debris.visible = u < 1.0
	e.debris.position = gp + Vector3(0.0, 0.01, 0.0)
	e.debris.set_instance_shader_parameter("life_u", u)
	e.debris.set_instance_shader_parameter("radius", e.radius * 0.88)
	e.debris.set_instance_shader_parameter("power", 1.15)

	var g_u := clampf(e.age / 0.30, 0.0, 1.0)
	e.glow.visible = g_u < 1.0
	if e.glow.visible:
		e.glow.position = gp + Vector3(0.0, 0.55 * e.scale, 0.0)
		e.glow.scale = Vector3.ONE * (e.glow_radius * (0.8 + 0.95 * pow(g_u, 0.45)))
		e.glow.set_instance_shader_parameter("age", e.age)
		e.glow.set_instance_shader_parameter("power", exp(-g_u * 5.5) * 1.15)

	e.sparks.visible = u < 1.0
	e.sparks.position = gp + Vector3(0.0, 0.28 * e.scale, 0.0)
	e.sparks.basis = up_basis
	e.sparks.set_instance_shader_parameter("mode", 1.0)
	e.sparks.set_instance_shader_parameter("spread", e.scale * 0.96)
	e.sparks.set_instance_shader_parameter("age", e.age)
	e.sparks.set_instance_shader_parameter("burst_age", e.age)
	e.sparks.set_instance_shader_parameter("power", 1.25)


# --- 4. BEAM -> VERTICAL SKY-TO-GROUND LIGHTNING STRIKE! -------------------------------------------------------------

func _build_beam_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var c_core: Color = pal.core; var c_mid: Color = pal.mid; var c_edge: Color = pal.edge; var c_smoke: Color = pal.smoke
	var pal_key: String = pal.key

	# 1. Charred electric ozone scorch web on cobblestones
	var mark := MeshInstance3D.new()
	mark.mesh = _ground_mesh()
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mark.material_override = _material("ground_" + pal_key, SHADER_GROUND, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -5)
	mark.set_instance_shader_parameter("phase", e.dice)
	root.add_child(mark)
	e.ground_mark = mark

	# 2. Rising thin ozone smoke wisp curling off the blasted stones
	var smoke := MultiMeshInstance3D.new()
	smoke.multimesh = _smoke_multimesh()
	smoke.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	smoke.material_override = _material("smoke_" + pal_key, SHADER_SMOKE, {
		"mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -3)
	smoke.set_instance_shader_parameter("phase", e.dice)
	root.add_child(smoke)
	e.smoke = smoke

	# 3. Blinding strike touchdown flash bloom
	var glow := MeshInstance3D.new()
	glow.mesh = _quad_mesh()
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.material_override = _material("glow_" + pal_key, SHADER_GLOW, {
		"core_color": c_core, "halo_color": c_mid,
	}, -2)
	glow.set_instance_shader_parameter("phase", e.dice)
	root.add_child(glow)
	e.glow = glow

	# 4. Air-pressure thunderclap shockwave & fiery-electric lances
	var ring := MeshInstance3D.new()
	ring.mesh = _quad_mesh()
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	ring.material_override = _material("ring_" + pal_key, SHADER_RING, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	ring.set_instance_shader_parameter("phase", e.dice)
	root.add_child(ring)
	e.ring = ring

	# 5. Dramatic vertical sky-to-ground fractal lightning bolt + 6 mid-air forks + 5 ground-crawling tendrils!
	var bolt := MeshInstance3D.new()
	bolt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	e.trail_mesh = ArrayMesh.new()
	bolt.mesh = e.trail_mesh
	bolt.material_override = _material("beam_" + pal_key, SHADER_BEAM, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	bolt.set_instance_shader_parameter("phase", e.dice)
	root.add_child(bolt)
	e.trail = bolt

	# 6. Sputtering white-blue plasma sparks blasting upward & bouncing off cobblestones!
	var spark_n := int(spec.get("spark_count", 72))
	if not e.full_size:
		spark_n = maxi(24, spark_n / 2)
	var sparks := MultiMeshInstance3D.new()
	sparks.multimesh = _spark_multimesh(spark_n)
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.material_override = _material("sparks_" + pal_key, SHADER_SPARKS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	root.add_child(sparks)
	e.sparks = sparks


func _update_beam_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	var gp := Vector3(e.to.x, _ground_y(e.to.x, e.to.z), e.to.z)
	var up_basis := Basis(Vector3.RIGHT, Vector3.FORWARD, Vector3.UP)

	# Re-jitter on the restrike pulse so primary stroke & secondary restrike snap along crisp forked paths!
	var step_idx := 0 if u < 0.28 else (1 if u < 0.48 else 2)
	if step_idx != e.beam_step_idx:
		e.beam_step_idx = step_idx
		_rebuild_lightning_strike_mesh(e, step_idx)

	var s1 := exp(-pow((u - 0.10) / 0.10, 2.0)) * 1.65
	var s2 := exp(-pow((u - 0.38) / 0.08, 2.0)) * 1.15
	var flash := s1 + s2

	e.trail.visible = u < 1.0
	e.trail.set_instance_shader_parameter("life_u", u)
	e.trail.set_instance_shader_parameter("age", e.age)
	e.trail.set_instance_shader_parameter("power", 1.55)

	e.glow.visible = u < 1.0
	e.glow.position = gp + Vector3(0.0, 0.35 * e.scale, 0.0)
	e.glow.scale = Vector3.ONE * (e.glow_radius * (0.85 + 0.55 * clampf(flash, 0.0, 1.6)))
	e.glow.set_instance_shader_parameter("age", e.age)
	e.glow.set_instance_shader_parameter("power", flash * 1.35)

	var r_u := clampf(e.age / 0.26, 0.0, 1.0)
	e.ring.visible = r_u < 1.0
	if e.ring.visible:
		e.ring.position = gp + Vector3(0.0, 0.22 * e.scale, 0.0)
		e.ring.scale = Vector3.ONE * (e.ring_radius * (0.55 + 0.85 * r_u))
		e.ring.set_instance_shader_parameter("burst_u", r_u)
		e.ring.set_instance_shader_parameter("age", e.age)
		e.ring.set_instance_shader_parameter("power", 1.35)

	e.ground_mark.visible = u < 1.0
	e.ground_mark.position = gp + Vector3(0.0, 0.036, 0.0)
	e.ground_mark.rotation = Vector3(0.0, e.dice * TAU, 0.0)
	e.ground_mark.scale = Vector3(e.scorch_radius, 1.0, e.scorch_radius)
	e.ground_mark.set_instance_shader_parameter("mode", 1.0)
	e.ground_mark.set_instance_shader_parameter("age", e.age)
	e.ground_mark.set_instance_shader_parameter("power", (1.0 - smoothstep(0.55, 1.0, u)) * 1.15)

	e.smoke.visible = u > 0.08 and u < 1.0
	if e.smoke.visible:
		e.smoke.position = gp + Vector3(0.0, 0.14 * e.scale, 0.0)
		e.smoke.basis = up_basis
		e.smoke.set_instance_shader_parameter("burst_u", clampf((u - 0.08) / 0.92, 0.0, 1.0))
		e.smoke.set_instance_shader_parameter("age", e.age)
		e.smoke.set_instance_shader_parameter("spread", 0.55 * e.scale)
		e.smoke.set_instance_shader_parameter("power", 0.62)

	e.sparks.visible = u < 1.0
	e.sparks.position = gp + Vector3(0.0, 0.18 * e.scale, 0.0)
	e.sparks.basis = up_basis
	e.sparks.set_instance_shader_parameter("mode", 1.0)
	e.sparks.set_instance_shader_parameter("spread", e.scale * 0.92)
	e.sparks.set_instance_shader_parameter("age", e.age)
	e.sparks.set_instance_shader_parameter("burst_age", e.age)
	e.sparks.set_instance_shader_parameter("power", 1.75)


## Rebuilds a razor-crisp angled sky-to-ground fractal lightning strike (varied 5-10 deg off vertical!)
## with 32 sharp fractal trunk segments, 6 primary forks, recursive sub-twigs, and 5 ground-crawling tendrils!
func _rebuild_lightning_strike_mesh(e: EffectEntry, step_idx: int) -> void:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)

	var gp := Vector3(e.to.x, _ground_y(e.to.x, e.to.z) + 0.05, e.to.z)
	# Guaranteed 5..10 degree entry angle off vertical, varied deterministically per strike!
	var tilt_deg := 5.0 + 5.0 * _det_float(["ltilt", e.id, int(round(e.dice * 100.0))])
	var tilt_az := _det_float(["laz", e.id, int(round(e.dice * 100.0))]) * TAU
	var h_sky := 9.8 * e.scale
	var lat := tan(deg_to_rad(tilt_deg)) * h_sky
	var sky := gp + Vector3(cos(tilt_az) * lat, h_sky, sin(tilt_az) * lat)

	# 1. Razor-crisp 32-segment fractal lightning trunk plunging at the 5-10 deg slant angle!
	var segs := 32
	var trunk: Array[Vector3] = []
	trunk.resize(segs + 1)
	var drift := Vector3.ZERO
	for i in segs + 1:
		var t := float(i) / float(segs)
		var p := sky.lerp(gp, t)
		if i > 0 and i < segs:
			var env := sin(PI * t)
			drift.x += (_det_float(["lx", e.id, step_idx, i]) - 0.5) * 0.56 * e.scale
			drift.z += (_det_float(["lz", e.id, step_idx, i]) - 0.5) * 0.56 * e.scale
			drift *= 0.68
			var micro_x := (_det_float(["lmx", e.id, step_idx, i]) - 0.5) * 0.22 * e.scale
			var micro_z := (_det_float(["lmz", e.id, step_idx, i]) - 0.5) * 0.22 * e.scale
			p.x += drift.x * (0.40 + 0.85 * env) + micro_x
			p.z += drift.z * (0.40 + 0.85 * env) + micro_z
		trunk[i] = p
	_append_crossed_ribbon(st, trunk, e.beam_width, Color(0.0, 0.0, 0.0, 1.0))

	# 2. Six sharp branching sky forks + recursive hair-thin secondary sub-twigs!
	for f_idx in 6:
		var start_i := clampi(5 + f_idx * 4 + int(_det_float(["lfi", e.id, step_idx, f_idx]) * 3.0), 4, segs - 4)
		var fork_pts: Array[Vector3] = [trunk[start_i]]
		var az := _det_float(["lfa", e.id, step_idx, f_idx]) * TAU
		var out_dir := Vector3(cos(az) * 0.82, -0.66 - 0.24 * _det_float(["lfy", e.id, step_idx, f_idx]), sin(az) * 0.82).normalized()
		var flen := (1.25 + 1.45 * _det_float(["lfl", e.id, step_idx, f_idx])) * e.scale
		var cur := trunk[start_i]
		for k in range(1, 8):
			cur = cur + out_dir * (flen / 7.0) + Vector3(
				(_det_float(["lfx", e.id, step_idx, f_idx, k]) - 0.5) * 0.34 * e.scale,
				0.0,
				(_det_float(["lfz", e.id, step_idx, f_idx, k]) - 0.5) * 0.34 * e.scale
			)
			cur.y = maxf(cur.y, gp.y + 0.08)
			fork_pts.append(cur)
		_append_crossed_ribbon(st, fork_pts, e.beam_width * 0.52, Color(0.45, 0.0, 0.0, 1.0))

		# Recursive hair-thin sub-branch snapping off mid-fork!
		var twig_pts: Array[Vector3] = [fork_pts[3]]
		var t_az := az + (0.85 if f_idx % 2 == 0 else -0.85)
		var t_dir := Vector3(cos(t_az) * 0.85, -0.60, sin(t_az) * 0.85).normalized()
		var t_cur := fork_pts[3]
		for tk in range(1, 5):
			t_cur = t_cur + t_dir * (0.24 * e.scale) + Vector3(
				(_det_float(["ltwx", e.id, step_idx, f_idx, tk]) - 0.5) * 0.22 * e.scale,
				0.0,
				(_det_float(["ltwz", e.id, step_idx, f_idx, tk]) - 0.5) * 0.22 * e.scale
			)
			t_cur.y = maxf(t_cur.y, gp.y + 0.08)
			twig_pts.append(t_cur)
		_append_crossed_ribbon(st, twig_pts, e.beam_width * 0.30, Color(0.80, 0.0, 0.0, 1.0))

	# 3. Five spiderwebbing ground-crawling lightning tendrils racing outward across the cobblestones!
	for g_idx in 5:
		var gaz := float(g_idx) / 5.0 * TAU + _det_float(["lga", e.id, step_idx, g_idx]) * 0.9
		var g_dir := Vector3(cos(gaz), 0.0, sin(gaz))
		var g_side := Vector3(-sin(gaz), 0.0, cos(gaz))
		var glen := (0.95 + 0.85 * _det_float(["lgl", e.id, step_idx, g_idx])) * e.scale
		var g_pts: Array[Vector3] = [gp + Vector3(0.0, 0.04, 0.0)]
		for k in range(1, 8):
			var kt := float(k) / 7.0
			var j := (_det_float(["lgj", e.id, step_idx, g_idx, k]) - 0.5) * 0.32 * e.scale
			var pt := gp + g_dir * (glen * kt) + g_side * j
			pt.y = _ground_y(pt.x, pt.z) + 0.06 + 0.04 * sin(PI * kt)
			g_pts.append(pt)
		_append_crossed_ribbon(st, g_pts, e.beam_width * 0.42, Color(1.0, 0.0, 0.0, 1.0))

	e.trail_mesh.clear_surfaces()
	st.commit(e.trail_mesh)


static func _append_crossed_ribbon(st: SurfaceTool, pts: Array[Vector3], width: float, col: Color) -> void:
	var n := pts.size()
	if n < 2:
		return
	for i in n - 1:
		var u0 := float(i) / float(n - 1)
		var u1 := float(i + 1) / float(n - 1)
		var p0 := pts[i]
		var p1 := pts[i + 1]
		var tang := (p1 - p0)
		tang = tang.normalized() if tang.length_squared() > 1e-6 else Vector3.DOWN
		var ref_up := Vector3.UP if absf(tang.y) < 0.92 else Vector3.RIGHT
		var r := tang.cross(ref_up).normalized()
		var up := r.cross(tang).normalized()
		var w0 := width * (0.85 + 0.25 * (1.0 - u0))
		var w1 := width * (0.85 + 0.25 * (1.0 - u1))
		for axis: Vector3 in [r, up]:
			var a := p0 - axis * w0
			var b := p0 + axis * w0
			var c := p1 + axis * w1
			var d := p1 - axis * w1
			for tri: Array in [[a, Vector2(u0, 0.0)], [b, Vector2(u0, 1.0)], [c, Vector2(u1, 1.0)],
					[a, Vector2(u0, 0.0)], [c, Vector2(u1, 1.0)], [d, Vector2(u1, 0.0)]]:
				st.set_color(col)
				st.set_uv(tri[1])
				st.add_vertex(tri[0])


# --- 5. SHIELD (Ultra-Transparent Persistent Glass-Crystal Mage Armour — NO Ground Pentagram!) -----------------------

func _build_shield_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var c_core: Color = pal.core; var c_mid: Color = pal.mid; var c_edge: Color = pal.edge
	var pal_key: String = pal.key

	# 1. Whisper-thin refractive crystal-hex dome wrapping Hero (97% transparent center, crisp Fresnel rim!)
	var dome := MeshInstance3D.new()
	dome.mesh = _shield_mesh()
	dome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dome.material_override = _material("shield_" + pal_key, SHADER_SHIELD, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -2)
	dome.set_instance_shader_parameter("phase", e.dice)
	root.add_child(dome)
	e.dome = dome

	# 2. Delicate sparkling arcane ward motes orbiting slowly outside the glass rim
	var spark_n := int(spec.get("spark_count", 18))
	var motes := MultiMeshInstance3D.new()
	motes.multimesh = _spark_multimesh(spark_n)
	motes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	motes.material_override = _material("heal_mote_" + pal_key, SHADER_HEAL, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	motes.set_instance_shader_parameter("mode", 1.0)
	root.add_child(motes)
	e.sparks = motes


func _update_shield_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	var gp := Vector3(e.pos.x, e.ground_y, e.pos.z)

	e.dome.visible = u < 1.0
	e.dome.position = gp + Vector3(0.0, 1.02 * e.scale, 0.0)
	e.dome.scale = Vector3(e.radius, e.radius * 1.18, e.radius)
	e.dome.set_instance_shader_parameter("life_u", u)
	e.dome.set_instance_shader_parameter("age", e.age)
	e.dome.set_instance_shader_parameter("power", 1.05)

	e.sparks.visible = u < 1.0
	e.sparks.position = gp
	e.sparks.set_instance_shader_parameter("life_u", clampf(minf(e.age / 0.25, 1.0) * (1.0 - smoothstep(0.95, 1.0, u)), 0.0, 0.5))
	e.sparks.set_instance_shader_parameter("age", e.age * 0.65)
	e.sparks.set_instance_shader_parameter("spread", e.scale * 0.92)
	e.sparks.set_instance_shader_parameter("power", 0.62)


# --- 6. RAIN -> CELESTIAL SINGLE METEOR (Mach-20 Plasma Hood + 3D Slipstream Ribbons + 3D Crater & Lava Eruption!) ---

func _build_rain_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var c_core: Color = pal.core; var c_mid: Color = pal.mid; var c_edge: Color = pal.edge; var c_smoke: Color = pal.smoke
	var pal_key: String = pal.key

	# 1. Compact charred cracked magma impact crater (subtly telegraphs during plunge, blazes open on touchdown!)
	var mark := MeshInstance3D.new()
	mark.mesh = _ground_mesh()
	mark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mark.material_override = _material("ground_" + pal_key, SHADER_GROUND, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -5)
	mark.set_instance_shader_parameter("phase", e.dice)
	root.add_child(mark)
	e.ground_mark = mark

	# 2. Sleek volumetric raymarched fire & backlit vapor wake nested inside the supersonic ribbons!
	var tail := MeshInstance3D.new()
	tail.mesh = _vol_box_mesh()
	tail.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	tail.material_override = _material("mtail_vol_" + pal_key, SHADER_RAIN_STREAK, {
		"vol_noise": _vol_noise_tex(),
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -3)
	tail.set_instance_shader_parameter("phase", e.dice)
	root.add_child(tail)
	e.head = tail

	# 3. Four sculpted 3D twisted supersonic aerodynamic plasma & fire slipstream ribbons peeling off the hood!
	var slip := MeshInstance3D.new()
	slip.mesh = _meteor_slipstream_mesh()
	slip.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	slip.material_override = _material("frib_" + pal_key, SHADER_FIRE_RIBBON, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	slip.set_instance_shader_parameter("phase", e.dice)
	slip.set_instance_shader_parameter("mode", 1.0)
	root.add_child(slip)
	e.trail = slip

	# 4. Curved 3D parabolic Mach-20 atmospheric reentry bow-shock plasma hood hugging the meteorite's nose!
	var hood := MeshInstance3D.new()
	hood.mesh = _bow_shock_mesh()
	hood.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	hood.material_override = _material("sdome_" + pal_key, SHADER_SHOCK_DOME, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	hood.set_instance_shader_parameter("phase", e.dice)
	hood.set_instance_shader_parameter("mode", 0.0)
	root.add_child(hood)
	e.glow2 = hood

	# 5. 1 compact sculpted chiseled 3D basalt asteroid (0.26m) + 14 small bouncing dark basalt shards!
	var rocks := MultiMeshInstance3D.new()
	rocks.multimesh = _meteor_rock_multimesh()
	rocks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rocks.material_override = _material("mrock_" + pal_key, SHADER_METEOR_ROCK, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge, "rock_color": c_smoke,
	}, -1)
	rocks.set_instance_shader_parameter("phase", e.dice)
	root.add_child(rocks)
	e.debris = rocks

	# 6. 16 chiseled 3D upturned fractured cobblestone/basalt crater rim slabs bursting upward on touchdown!
	var slabs := MultiMeshInstance3D.new()
	slabs.multimesh = _crater_slab_multimesh()
	slabs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	slabs.material_override = _material("cslabs_" + pal_key, SHADER_CRATER_SLABS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -2)
	slabs.set_instance_shader_parameter("phase", e.dice)
	slabs.set_instance_shader_parameter("levitate_enable", 0.0)
	root.add_child(slabs)
	e.shards = slabs

	# 7. Compact volumetric raymarched pyroclastic impact fireball & rising ash plume!
	var blast := MeshInstance3D.new()
	blast.mesh = _vol_box_mesh()
	blast.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	blast.material_override = _material("mimp_vol_" + pal_key, SHADER_METEOR_IMPACT, {
		"vol_noise": _vol_noise_tex(),
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge, "smoke_color": c_smoke,
	}, -2)
	blast.set_instance_shader_parameter("phase", e.dice)
	root.add_child(blast)
	e.extra_mesh = blast

	# 8. Six dramatic arching 3D parabolic volcanic lava-fountain eruption arcs bursting out of the crater!
	var arcs := MeshInstance3D.new()
	arcs.mesh = _lava_fountain_mesh()
	arcs.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	arcs.material_override = _material("frib_" + pal_key, SHADER_FIRE_RIBBON, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	arcs.set_instance_shader_parameter("phase", e.dice)
	arcs.set_instance_shader_parameter("mode", 2.0)
	root.add_child(arcs)
	e.ring = arcs

	# 9. Expanding ultra-transparent 3D refractive compression shockwave hemisphere snapping out on touchdown!
	var sdome := MeshInstance3D.new()
	sdome.mesh = _hemisphere_mesh()
	sdome.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sdome.material_override = _material("sdome_" + pal_key, SHADER_SHOCK_DOME, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	sdome.set_instance_shader_parameter("phase", e.dice)
	sdome.set_instance_shader_parameter("mode", 1.0)
	root.add_child(sdome)
	e.dome = sdome

	# 10. Crisp brief touchdown flare & nose glow
	var glow := MeshInstance3D.new()
	glow.mesh = _quad_mesh()
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.material_override = _material("glow_" + pal_key, SHADER_GLOW, {
		"core_color": c_core, "halo_color": c_mid,
	}, -3)
	glow.set_instance_shader_parameter("phase", e.dice)
	root.add_child(glow)
	e.glow = glow

	# 11. Crisp blazing ablation sparks streaming off the meteor -> spraying out on impact!
	var spark_n := int(spec.get("spark_count", 88))
	if not e.full_size:
		spark_n = maxi(24, spark_n / 2)
	var sparks := MultiMeshInstance3D.new()
	sparks.multimesh = _spark_multimesh(spark_n)
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.material_override = _material("sparks_" + pal_key, SHADER_SPARKS, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	root.add_child(sparks)
	e.sparks = sparks


func _update_rain_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	var gp := Vector3(e.pos.x, e.ground_y, e.pos.z)
	var up_basis := Basis(Vector3.RIGHT, Vector3.FORWARD, Vector3.UP)
	var imp_u := 0.34
	var sky_off := Vector3(-3.2, 8.6, -2.0)
	var landing := Vector3(0.0, 0.16, 0.0)
	var fc := clampf(u / imp_u, 0.0, 1.0)
	var meteor_pos := gp + (landing + sky_off).lerp(landing, pow(fc, 1.35))
	var back_z := sky_off.normalized()
	var right_x := Vector3.UP.cross(back_z).normalized()
	var up_y := back_z.cross(right_x).normalized()
	var tail_basis := Basis(right_x, up_y, back_z)
	var fall_dir := -back_z
	var fall_basis := Basis.looking_at(fall_dir, Vector3.UP)

	var post_u := clampf((u - imp_u) / maxf(1.0 - imp_u, 0.01), 0.0, 1.0)
	e.ground_mark.visible = u < 1.0
	if e.ground_mark.visible:
		e.ground_mark.position = gp + Vector3(0.0, 0.036, 0.0)
		e.ground_mark.rotation = Vector3(0.0, e.dice * TAU, 0.0)
		if u < imp_u:
			# Beat 1 Telegraph: subtle glowing target heat-shimmer intensifies as the meteor dives toward the street!
			var warn_s := lerpf(0.52, 0.88, fc) * e.scorch_radius
			e.ground_mark.scale = Vector3(warn_s, 1.0, warn_s)
			e.ground_mark.set_instance_shader_parameter("mode", 0.0)
			e.ground_mark.set_instance_shader_parameter("age", e.age)
			e.ground_mark.set_instance_shader_parameter("power", 0.45 + 0.85 * fc * fc)
		else:
			var grow := 0.50 + 0.50 * clampf(post_u / 0.08, 0.0, 1.0)
			e.ground_mark.scale = Vector3(e.scorch_radius * grow, 1.0, e.scorch_radius * grow)
			e.ground_mark.set_instance_shader_parameter("mode", 1.0)
			e.ground_mark.set_instance_shader_parameter("age", maxf(0.0, (e.age - e.life * imp_u) * 0.55))
			e.ground_mark.set_instance_shader_parameter("power", 1.0 - smoothstep(0.68, 1.0, post_u))

	# Sleek volumetric reentry wake box locked behind asteroid, lingering gently post-impact!
	e.head.visible = u < 0.96
	if e.head.visible:
		var tail_w := 1.28 * e.scale
		var tail_l := 5.4 * e.scale
		var tail_origin := meteor_pos if u < imp_u else (gp + landing + Vector3(0.0, post_u * 0.45, 0.0))
		e.head.position = tail_origin + back_z * (tail_l * 0.5 - 0.28 * e.scale)
		e.head.basis = tail_basis.scaled_local(Vector3(tail_w, tail_w, tail_l))
		e.head.set_instance_shader_parameter("life_u", u)
		e.head.set_instance_shader_parameter("age", e.age)
		e.head.set_instance_shader_parameter("ground_y", e.ground_y)
		e.head.set_instance_shader_parameter("power", 1.02)

	# Four sculpted 3D supersonic plasma slipstream ribbons peeling off the Mach-20 hood during descent!
	var slip_u := clampf(u / (imp_u + 0.08), 0.0, 1.0)
	e.trail.visible = slip_u < 1.0
	if e.trail.visible:
		var slip_origin := meteor_pos if u < imp_u else (gp + landing)
		e.trail.position = slip_origin
		e.trail.basis = tail_basis.scaled_local(Vector3.ONE * e.scale)
		e.trail.set_instance_shader_parameter("life_u", slip_u)
		e.trail.set_instance_shader_parameter("age", e.age)
		e.trail.set_instance_shader_parameter("power", 0.94)

	# Parabolic 3D Mach-20 atmospheric bow-shock plasma hood hugging the plunging asteroid's leading face!
	e.glow2.visible = u < imp_u * 1.02
	if e.glow2.visible:
		e.glow2.position = meteor_pos
		e.glow2.basis = tail_basis.scaled_local(Vector3.ONE * e.scale)
		e.glow2.set_instance_shader_parameter("life_u", fc)
		e.glow2.set_instance_shader_parameter("age", e.age)
		e.glow2.set_instance_shader_parameter("power", 1.15 * smoothstep(0.0, 0.08, fc))

	e.debris.visible = u < 1.0
	e.debris.position = gp
	e.debris.set_instance_shader_parameter("life_u", u)
	e.debris.set_instance_shader_parameter("radius", e.radius)
	e.debris.set_instance_shader_parameter("power", 1.18)

	# 16 chiseled 3D upturned cobblestone crater rim slabs bursting upward on touchdown!
	e.shards.visible = u >= imp_u and u < 1.0
	if e.shards.visible:
		e.shards.position = gp
		e.shards.set_instance_shader_parameter("life_u", post_u)
		e.shards.set_instance_shader_parameter("age", e.age)
		e.shards.set_instance_shader_parameter("radius", e.radius * 0.86)
		e.shards.set_instance_shader_parameter("power", 1.12)

	# Compact volumetric pyroclastic impact fireball & ash mushroom!
	e.extra_mesh.visible = u >= imp_u and u < 1.0
	if e.extra_mesh.visible:
		var bw := e.radius * 2.35
		var bh := e.radius * 2.05
		e.extra_mesh.position = gp + Vector3(0.0, bh * 0.5, 0.0)
		e.extra_mesh.scale = Vector3(bw, bh, bw)
		e.extra_mesh.set_instance_shader_parameter("life_u", u)
		e.extra_mesh.set_instance_shader_parameter("age", e.age)
		e.extra_mesh.set_instance_shader_parameter("power", 1.05)

	# Six dramatic arching 3D parabolic volcanic lava-fountain eruption arcs bursting out of the crater!
	var arc_u := clampf((u - imp_u) / 0.38, 0.0, 1.0)
	e.ring.visible = u >= imp_u and arc_u < 1.0
	if e.ring.visible:
		e.ring.position = gp
		e.ring.rotation = Vector3(0.0, e.dice * TAU, 0.0)
		e.ring.scale = Vector3.ONE * (e.radius * 0.96)
		e.ring.set_instance_shader_parameter("life_u", arc_u)
		e.ring.set_instance_shader_parameter("age", e.age)
		e.ring.set_instance_shader_parameter("power", 1.25)

	# Expanding ultra-transparent 3D refractive compression shockwave hemisphere snapping out on touchdown!
	var dome_u := clampf((u - imp_u) / 0.16, 0.0, 1.0)
	e.dome.visible = u >= imp_u and dome_u < 1.0
	if e.dome.visible:
		var dr := lerpf(0.35, e.radius * 1.78, pow(dome_u, 0.52))
		e.dome.position = gp + Vector3(0.0, 0.02, 0.0)
		e.dome.scale = Vector3(dr, dr * 0.72, dr)
		e.dome.set_instance_shader_parameter("life_u", dome_u)
		e.dome.set_instance_shader_parameter("age", e.age)
		e.dome.set_instance_shader_parameter("power", 0.90)

	var g_u := clampf((u - imp_u) / 0.16, 0.0, 1.0)
	e.glow.visible = u < imp_u or g_u < 1.0
	if u < imp_u:
		e.glow.position = meteor_pos + fall_dir * 0.12
		e.glow.scale = Vector3.ONE * (0.46 * e.scale)
		e.glow.set_instance_shader_parameter("age", e.age)
		e.glow.set_instance_shader_parameter("power", 0.42 * smoothstep(0.0, 0.12, fc))
	elif g_u < 1.0:
		e.glow.position = gp + Vector3(0.0, (0.22 + 0.28 * g_u) * e.scale, 0.0)
		e.glow.scale = Vector3.ONE * (e.glow_radius * (0.85 + 0.65 * pow(g_u, 0.45)))
		e.glow.set_instance_shader_parameter("age", e.age)
		e.glow.set_instance_shader_parameter("power", exp(-g_u * 8.0) * 1.15)

	e.sparks.visible = u < 1.0
	if e.sparks.visible:
		if u < imp_u:
			e.sparks.position = meteor_pos
			e.sparks.basis = fall_basis
			e.sparks.set_instance_shader_parameter("mode", 0.0)
			e.sparks.set_instance_shader_parameter("spread", e.scale * 0.80)
			e.sparks.set_instance_shader_parameter("age", e.age)
			e.sparks.set_instance_shader_parameter("burst_age", 0.0)
			e.sparks.set_instance_shader_parameter("power", 1.38)
		else:
			e.sparks.position = gp + Vector3(0.0, 0.18 * e.scale, 0.0)
			e.sparks.basis = up_basis
			e.sparks.set_instance_shader_parameter("mode", 1.0)
			e.sparks.set_instance_shader_parameter("spread", e.scale * 0.92)
			e.sparks.set_instance_shader_parameter("age", e.age)
			e.sparks.set_instance_shader_parameter("burst_age", maxf(0.0, e.age - e.life * imp_u))
			e.sparks.set_instance_shader_parameter("power", 1.48)


# --- 7. HEAL (Sculpted 3D Braided Restoration Ribbons & Sacred Crosses — ZERO Ground Aura!) --------------------------

func _build_heal_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var c_core: Color = pal.core; var c_mid: Color = pal.mid; var c_edge: Color = pal.edge
	var pal_key: String = pal.key

	# 1. Soft rising sacred warm glow enveloping shoulders (NO ground circle aura!)
	var glow := MeshInstance3D.new()
	glow.mesh = _quad_mesh()
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	glow.material_override = _material("glow_" + pal_key, SHADER_GLOW, {
		"core_color": c_core, "halo_color": c_mid,
	}, -4)
	glow.set_instance_shader_parameter("phase", e.dice)
	root.add_child(glow)
	e.glow = glow

	# 2. Three genuine sculpted 3D helical silk-light ribbons coiling gracefully upward around the Hero!
	var rib := MeshInstance3D.new()
	rib.mesh = _heal_ribbon_mesh()
	rib.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	rib.material_override = _material("heal_rib_" + pal_key, SHADER_HEAL, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -2)
	rib.set_instance_shader_parameter("phase", e.dice)
	rib.set_instance_shader_parameter("mode", 0.0)
	root.add_child(rib)
	e.extra_mesh = rib

	# 3. Delicate twinkling rising 4-point sacred crosses & sparkling golden-emerald motes!
	var spark_n := int(spec.get("spark_count", 48))
	if not e.full_size:
		spark_n = maxi(20, spark_n / 2)
	var motes := MultiMeshInstance3D.new()
	motes.multimesh = _spark_multimesh(spark_n)
	motes.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	motes.material_override = _material("heal_mote_" + pal_key, SHADER_HEAL, {
		"core_color": c_core, "mid_color": c_mid, "edge_color": c_edge,
	}, -1)
	motes.set_instance_shader_parameter("mode", 1.0)
	root.add_child(motes)
	e.sparks = motes


func _update_heal_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	var gp := Vector3(e.pos.x, e.ground_y, e.pos.z)

	e.extra_mesh.visible = u < 1.0
	e.extra_mesh.position = gp + Vector3(0.0, 0.12, 0.0)
	e.extra_mesh.rotation = Vector3(0.0, e.age * 2.2 + e.dice * TAU, 0.0)
	e.extra_mesh.scale = Vector3(e.radius, e.pillar_height, e.radius)
	e.extra_mesh.set_instance_shader_parameter("life_u", u)
	e.extra_mesh.set_instance_shader_parameter("age", e.age)
	e.extra_mesh.set_instance_shader_parameter("power", 0.72)

	var env := smoothstep(0.0, 0.16, u) * (1.0 - smoothstep(0.70, 1.0, u))
	e.glow.visible = u < 1.0
	e.glow.position = gp + Vector3(0.0, (0.78 + 0.92 * u) * e.scale, 0.0)
	e.glow.scale = Vector3.ONE * (e.glow_radius * (0.82 + 0.28 * sin(PI * u)))
	e.glow.set_instance_shader_parameter("age", e.age)
	e.glow.set_instance_shader_parameter("power", env * 0.92)

	e.sparks.visible = u < 1.0
	e.sparks.position = gp
	e.sparks.set_instance_shader_parameter("life_u", u)
	e.sparks.set_instance_shader_parameter("age", e.age)
	e.sparks.set_instance_shader_parameter("spread", e.scale * 0.95)
	e.sparks.set_instance_shader_parameter("power", 1.32)


# --- 9. MELEE BLOWS (Backend Ready for Later Review Phase) ------------------------------------------------------------

func _build_weapon_trail_visuals(e: EffectEntry, spec: Dictionary) -> void:
	var root := _new_root(e)
	var pal := _palette(spec)
	var slash := MeshInstance3D.new()
	slash.mesh = _slash_mesh()
	slash.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	slash.material_override = _material("slash_" + pal.key, SHADER_SLASH, {
		"core_color": pal.core, "mid_color": pal.mid, "edge_color": pal.edge,
	}, -1)
	slash.set_instance_shader_parameter("phase", e.dice)
	root.add_child(slash)
	e.extra_mesh = slash


func _update_weapon_trail_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	e.extra_mesh.visible = u < 1.0
	e.extra_mesh.position = e.pos
	e.extra_mesh.rotation = Vector3(0.24, e.yaw, -0.18)
	e.extra_mesh.scale = Vector3(e.radius * 1.24, e.scale, e.radius * 1.24)
	e.extra_mesh.set_instance_shader_parameter("life_u", u)
	e.extra_mesh.set_instance_shader_parameter("power", 1.85)


func _build_hit_sparks_visuals(e: EffectEntry, mspec: Dictionary) -> void:
	var root := _new_root(e)
	var c_core := _color_from(mspec.get("color", "ffe8a0"))
	var c_edge := _color_from(mspec.get("edge", "ff7e1a"))
	var em := float(mspec.get("emissive", 2.4))
	var cnt := maxi(8, int(mspec.get("count", 20)))
	var mkey := "hit_%s_%s_%.1f" % [c_core.to_html(false), c_edge.to_html(false), em]

	var sparks := MultiMeshInstance3D.new()
	sparks.multimesh = _spark_multimesh(cnt)
	sparks.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	sparks.material_override = _material(mkey, SHADER_HIT_SPARKS, {
		"core_color": c_core, "edge_color": c_edge, "emissive_gain": em,
	}, -1)
	sparks.set_instance_shader_parameter("mode", 0.0)
	sparks.set_instance_shader_parameter("speed", e.spark_speed)
	sparks.set_instance_shader_parameter("spread", e.scale)
	root.add_child(sparks)
	e.sparks = sparks

	if em > 1.0:
		var glow := MeshInstance3D.new()
		glow.mesh = _quad_mesh()
		glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		glow.material_override = _material("glow_hit_" + mkey, SHADER_GLOW, {
			"core_color": c_core, "halo_color": c_edge,
		}, -2)
		glow.set_instance_shader_parameter("phase", e.dice)
		root.add_child(glow)
		e.glow = glow


func _update_hit_sparks_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	var fwd := e.dir.normalized() if e.dir.length_squared() > 0.001 else Vector3.FORWARD
	var b := Basis.looking_at(-fwd, Vector3.UP) if absf(fwd.y) < 0.96 else Basis.IDENTITY
	e.sparks.visible = u < 1.0
	e.sparks.position = e.pos
	e.sparks.basis = b
	e.sparks.set_instance_shader_parameter("age", e.age)
	e.sparks.set_instance_shader_parameter("power", 1.45)

	if e.glow != null:
		var g_u := clampf(e.age / 0.16, 0.0, 1.0)
		e.glow.visible = g_u < 1.0
		if e.glow.visible:
			e.glow.position = e.pos
			e.glow.scale = Vector3.ONE * (0.58 * e.scale * (0.7 + 0.8 * g_u))
			e.glow.set_instance_shader_parameter("age", e.age)
			e.glow.set_instance_shader_parameter("power", (1.0 - g_u) * 1.65)


func _build_fall_dust_visuals(e: EffectEntry, dspec: Dictionary) -> void:
	var root := _new_root(e)
	var c_core := _color_from(dspec.get("color", "c4b49c"))
	var c_edge := _color_from(dspec.get("edge", "6c5f4e"))
	var dkey := "dust_%s_%s" % [c_core.to_html(false), c_edge.to_html(false)]
	var dust := MultiMeshInstance3D.new()
	dust.multimesh = _dust_multimesh()
	dust.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	dust.material_override = _material(dkey, SHADER_HIT_SPARKS, {
		"core_color": c_core, "edge_color": c_edge, "emissive_gain": 0.4,
	}, -3)
	dust.set_instance_shader_parameter("mode", 1.0)
	dust.set_instance_shader_parameter("spread", e.radius)
	root.add_child(dust)
	e.smoke = dust


func _update_fall_dust_visuals(e: EffectEntry) -> void:
	var u := clampf(e.age / maxf(e.life, 0.001), 0.0, 1.0)
	e.smoke.visible = u < 1.0
	e.smoke.position = Vector3(e.pos.x, e.ground_y + 0.02, e.pos.z)
	e.smoke.set_instance_shader_parameter("age", e.age)
	e.smoke.set_instance_shader_parameter("spread", e.radius)
	e.smoke.set_instance_shader_parameter("power", 1.15)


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
		var w := e.trail_width * (0.58 + 0.72 * sin(PI * clampf(u * 1.1, 0.0, 1.0)))
		var v_idx := i * 4
		verts[v_idx + 0] = p - right * w
		verts[v_idx + 1] = p + right * w
		uvs[v_idx + 0] = Vector2(u, 0.0)
		uvs[v_idx + 1] = Vector2(u, 1.0)
		verts[v_idx + 2] = p - up * (w * 0.92)
		verts[v_idx + 3] = p + up * (w * 0.92)
		uvs[v_idx + 2] = Vector2(u, 0.0)
		uvs[v_idx + 3] = Vector2(u, 1.0)

	var k := 0
	for i in n - 1:
		var a := i * 4
		var b := (i + 1) * 4
		indices[k + 0] = a + 0; indices[k + 1] = a + 1; indices[k + 2] = b + 1
		indices[k + 3] = a + 0; indices[k + 4] = b + 1; indices[k + 5] = b + 0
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


# --- Shared sculpted procedural 3D geometry & cached materials --------------------------------------------------------

static func _comet_mesh() -> ArrayMesh:
	if _comet_mesh_cache != null:
		return _comet_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var shells: Array = [
		[1.0, 1.40, 1.36, 0.05, 8, 14],
		[0.5, 1.00, 1.00, 0.00, 10, 16],
		[0.0, 0.56, 0.58, -0.05, 10, 16],
	]
	for sh: Array in shells:
		var sid: float = sh[0]; var r_mul: float = sh[1]; var l_mul: float = sh[2]; var z_off: float = sh[3]
		var rings: int = sh[4]; var segs: int = sh[5]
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
				var n00 := _comet_norm(u0, v0); var n10 := _comet_norm(u1, v0)
				var n11 := _comet_norm(u1, v1); var n01 := _comet_norm(u0, v1)
				var col := Color(sid, 0.0, 0.0, 1.0)
				for tri: Array in [[p00, n00, Vector2(u0, v0)], [p10, n10, Vector2(u1, v0)], [p11, n11, Vector2(u1, v1)],
						[p00, n00, Vector2(u0, v0)], [p11, n11, Vector2(u1, v1)], [p01, n01, Vector2(u0, v1)]]:
					st.set_color(col); st.set_normal(tri[1]); st.set_uv(tri[2]); st.add_vertex(tri[0])
	_comet_mesh_cache = st.commit()
	return _comet_mesh_cache


static func _comet_pt(u: float, v: float, r_mul: float, l_mul: float, z_off: float) -> Vector3:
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


## 3 genuine sculpted 3D helical silk-light ribbon strips spiraling upward around the Hero (1 draw call).
static func _heal_ribbon_mesh() -> ArrayMesh:
	if _heal_ribbon_mesh_cache != null:
		return _heal_ribbon_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 44
	for strand in 3:
		var phase0 := float(strand) * TAU / 3.0
		var turns := 1.85 + 0.25 * float(strand % 2)
		var col := Color(float(strand) / 2.0, 0.0, 0.0, 1.0)
		var pts: Array[Vector3] = []
		pts.resize(segs + 1)
		for i in segs + 1:
			var t := float(i) / float(segs)
			var ang := phase0 + t * TAU * turns
			var rad := lerpf(0.88, 0.56, t) + 0.08 * sin(t * PI * 3.0 + phase0)
			pts[i] = Vector3(cos(ang) * rad, t, sin(ang) * rad)
		for i in segs:
			var u0 := float(i) / float(segs)
			var u1 := float(i + 1) / float(segs)
			var p0 := pts[i]
			var p1 := pts[i + 1]
			var w0 := 0.052 * sin(PI * clampf(u0, 0.02, 0.98)) + 0.012
			var w1 := 0.052 * sin(PI * clampf(u1, 0.02, 0.98)) + 0.012
			var out0 := Vector3(p0.x, 0.0, p0.z).normalized()
			var out1 := Vector3(p1.x, 0.0, p1.z).normalized()
			# Slightly tilted vertical-facing silk ribbon so it catches the isometric camera cleanly!
			var side0 := (Vector3.UP * 0.85 + out0 * 0.35).normalized()
			var side1 := (Vector3.UP * 0.85 + out1 * 0.35).normalized()
			var a := p0 - side0 * w0; var b := p0 + side0 * w0
			var c := p1 + side1 * w1; var d := p1 - side1 * w1
			for tri: Array in [[a, Vector2(u0, 0.0)], [b, Vector2(u0, 1.0)], [c, Vector2(u1, 1.0)],
					[a, Vector2(u0, 0.0)], [c, Vector2(u1, 1.0)], [d, Vector2(u1, 0.0)]]:
				st.set_color(col); st.set_normal(out0); st.set_uv(tri[1]); st.add_vertex(tri[0])
	_heal_ribbon_mesh_cache = st.commit()
	return _heal_ribbon_mesh_cache


static func _shield_mesh() -> SphereMesh:
	if _shield_mesh_cache == null:
		_shield_mesh_cache = SphereMesh.new()
		_shield_mesh_cache.radius = 1.0
		_shield_mesh_cache.height = 2.0
		_shield_mesh_cache.radial_segments = 28
		_shield_mesh_cache.rings = 18
	return _shield_mesh_cache


static func _slash_mesh() -> ArrayMesh:
	if _slash_mesh_cache != null:
		return _slash_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 28
	var arc_rad := deg_to_rad(175.0)
	var a_start := -arc_rad * 0.5
	for i in segs:
		var u0 := float(i) / float(segs)
		var u1 := float(i + 1) / float(segs)
		var a0 := a_start + u0 * arc_rad
		var a1 := a_start + u1 * arc_rad
		var w0 := 0.48 * sin(PI * clampf(u0, 0.02, 0.98)) + 0.08
		var w1 := 0.48 * sin(PI * clampf(u1, 0.02, 0.98)) + 0.08
		var r_out0 := 1.0 + 0.08 * sin(PI * u0)
		var r_out1 := 1.0 + 0.08 * sin(PI * u1)
		var r_in0 := maxf(r_out0 - w0, 0.25)
		var r_in1 := maxf(r_out1 - w1, 0.25)
		var p00 := Vector3(sin(a0) * r_in0, 0.0, cos(a0) * r_in0)
		var p01 := Vector3(sin(a0) * r_out0, 0.0, cos(a0) * r_out0)
		var p11 := Vector3(sin(a1) * r_out1, 0.0, cos(a1) * r_out1)
		var p10 := Vector3(sin(a1) * r_in1, 0.0, cos(a1) * r_in1)
		for tri: Array in [[p00, Vector2(u0, 0.0)], [p01, Vector2(u0, 1.0)], [p11, Vector2(u1, 1.0)],
				[p00, Vector2(u0, 0.0)], [p11, Vector2(u1, 1.0)], [p10, Vector2(u1, 0.0)]]:
			st.set_normal(Vector3.UP); st.set_uv(tri[1]); st.add_vertex(tri[0])
	_slash_mesh_cache = st.commit()
	return _slash_mesh_cache


## 48 sculpted displaced 3D roaring flame tongues cycling continuously upward from the ground (1 draw call).
static func _flamestrike_multimesh() -> MultiMesh:
	if _flamestrike_mm_cache != null:
		return _flamestrike_mm_cache
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	var sp := SphereMesh.new()
	sp.radius = 1.0
	sp.height = 2.0
	sp.radial_segments = 14
	sp.rings = 10
	mm.mesh = sp
	var n := 48
	mm.instance_count = n
	for i in n:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		var az := fposmod(float(i) * 0.61803399 + 0.05 * _det_float(["fsa", i]), 1.0)
		var stagger := float(i) / float(n)
		# First 14 tongues hug the burning cobblestone base; remaining 34 shoot tall roaring spires!
		var reach := (0.08 + 0.20 * _det_float(["fsb", i])) if i < 14 else (0.34 + 0.66 * _det_float(["fss", i]))
		var sd := _det_float(["fsw", i])
		mm.set_instance_custom_data(i, Color(az, stagger, reach, sd))
	mm.custom_aabb = AABB(Vector3(-3.0, -0.5, -3.0), Vector3(6.0, 6.5, 6.0))
	_flamestrike_mm_cache = mm
	return mm


## Helper: appends one chiseled, flat-faceted asymmetric 6-sided crystal spike into a SurfaceTool.
static func _add_crystal_spike(st: SurfaceTool, base_off: Vector3, tilt_vec: Vector3, r_base: float, h_len: float, twist: float) -> void:
	var sides := 6
	var up_dir := (Vector3.UP + tilt_vec).normalized()
	var right := up_dir.cross(Vector3.FORWARD)
	right = right.normalized() if right.length_squared() > 0.01 else Vector3.RIGHT
	var fwd := right.cross(up_dir).normalized()
	var tip := base_off + up_dir * h_len
	var waist_h := h_len * 0.44
	for i in sides:
		var a0 := float(i) / float(sides) * TAU + twist
		var a1 := float(i + 1) / float(sides) * TAU + twist
		var asym0 := 0.80 + 0.35 * sin(a0 * 2.0 + 0.8)
		var asym1 := 0.80 + 0.35 * sin(a1 * 2.0 + 0.8)
		var dir0 := right * cos(a0) + fwd * sin(a0)
		var dir1 := right * cos(a1) + fwd * sin(a1)
		var b0 := base_off + dir0 * (r_base * 0.78 * asym0)
		var b1 := base_off + dir1 * (r_base * 0.78 * asym1)
		var w0 := base_off + up_dir * waist_h + dir0 * (r_base * 1.02 * asym0)
		var w1 := base_off + up_dir * waist_h + dir1 * (r_base * 1.02 * asym1)
		var n_low := ((b1 - b0).cross(w0 - b0)).normalized()
		var n_hi := ((w1 - w0).cross(tip - w0)).normalized()
		for tri: Array in [[b0, n_low], [b1, n_low], [w1, n_low], [b0, n_low], [w1, n_low], [w0, n_low]]:
			st.set_normal(tri[1]); st.add_vertex(tri[0])
		for tri: Array in [[w0, n_hi], [w1, n_hi], [tip, n_hi]]:
			st.set_normal(tri[1]); st.add_vertex(tri[0])


## Cached 32-cluster sculpted asymmetric glacial crystal formations for Frost Nova (1 draw call).
static func _shard_multimesh() -> MultiMesh:
	if _shard_mm_cache != null:
		return _shard_mm_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	# Main tall chiseled crystal fang + 2 smaller jagged basal side-spurs!
	_add_crystal_spike(st, Vector3.ZERO, Vector3(0.08, 0.0, 0.04), 0.82, 1.00, 0.0)
	_add_crystal_spike(st, Vector3(0.38, 0.0, 0.22), Vector3(0.45, 0.0, 0.26), 0.48, 0.56, 0.65)
	_add_crystal_spike(st, Vector3(-0.34, 0.0, -0.26), Vector3(-0.42, 0.0, -0.32), 0.42, 0.46, 1.4)
	var cluster := st.commit()

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = cluster
	var n := 32
	mm.instance_count = n
	for i in n:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		var az := fposmod(float(i) * 0.61803399 + 0.04 * _det_float(["sha", i]), 1.0)
		var tier := float(i) / float(n)
		var h_sc := 0.38 + 0.62 * _det_float(["shh", i])
		var sd := _det_float(["shs", i])
		mm.set_instance_custom_data(i, Color(az, tier, h_sc, sd))
	mm.custom_aabb = AABB(Vector3(-4.0, -0.5, -4.0), Vector3(8.0, 3.5, 8.0))
	_shard_mm_cache = mm
	return mm


## Cached 128-chunk tumbling angular 3D ice shatter debris MultiMesh paired 4:1 with Frost Nova's 32 crystal clusters!
static func _ice_debris_multimesh() -> MultiMesh:
	if _ice_debris_mm_cache != null:
		return _ice_debris_mm_cache
	# Build one sharp faceted angular crystal chunk (octahedral shard, flat normals).
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var top := Vector3(0.15, 1.15, -0.10)
	var bot := Vector3(-0.12, -0.95, 0.14)
	var ring: Array[Vector3] = [
		Vector3(0.85, 0.12, 0.0),
		Vector3(0.10, -0.08, 0.78),
		Vector3(-0.82, 0.18, 0.05),
		Vector3(-0.08, -0.14, -0.74),
	]
	for i in 4:
		var a := ring[i]
		var b := ring[(i + 1) % 4]
		var nt := ((b - a).cross(top - a)).normalized()
		var nb := ((a - b).cross(bot - b)).normalized()
		for v: Vector3 in [a, b, top]:
			st.set_normal(nt); st.add_vertex(v)
		for v: Vector3 in [b, a, bot]:
			st.set_normal(nb); st.add_vertex(v)
	var chunk := st.commit()

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = chunk
	var shards_n := 32
	var per_shard := 4
	mm.instance_count = shards_n * per_shard
	for i in shards_n:
		var az := fposmod(float(i) * 0.61803399 + 0.04 * _det_float(["sha", i]), 1.0)
		var tier := float(i) / float(shards_n)
		for c in per_shard:
			var idx := i * per_shard + c
			mm.set_instance_transform(idx, Transform3D.IDENTITY)
			var h_rank := (float(c) + 0.25 + 0.55 * _det_float(["idh", i, c])) / float(per_shard)
			var sd := _det_float(["ids", i, c])
			mm.set_instance_custom_data(idx, Color(az, tier, h_rank, sd))
	mm.custom_aabb = AABB(Vector3(-5.0, -0.5, -5.0), Vector3(10.0, 4.0, 10.0))
	_ice_debris_mm_cache = mm
	return mm


## Loads our seamless 64x64x64 4-channel Perlin-Worley + Curl 3D fluid noise atlas into a native ImageTexture3D.
static func _vol_noise_tex() -> ImageTexture3D:
	if _vol_noise_cache != null:
		return _vol_noise_cache
	var img := Image.load_from_file(ProjectSettings.globalize_path(TEX_VOL_NOISE_PATH))
	if img == null or img.is_empty():
		var res: Resource = load(TEX_VOL_NOISE_PATH)
		if res is Texture2D:
			img = (res as Texture2D).get_image()
	if img == null or img.is_empty():
		return null
	if img.get_format() != Image.FORMAT_RGBA8:
		img.convert(Image.FORMAT_RGBA8)
	var n := 64
	var slices: Array[Image] = []
	slices.resize(n)
	for z in n:
		var gx := (z % 8) * n
		var gy := (z / 8) * n
		slices[z] = img.get_region(Rect2i(gx, gy, n, n))
	var tex := ImageTexture3D.new()
	tex.create(Image.FORMAT_RGBA8, n, n, n, false, slices)
	_vol_noise_cache = tex
	return tex


## Unit 1x1x1 bounding volume BoxMesh for true 3D volumetric raymarched fire, comet trails & pyroclastic blasts.
static func _vol_box_mesh() -> BoxMesh:
	if _vol_box_mesh_cache == null:
		_vol_box_mesh_cache = BoxMesh.new()
		_vol_box_mesh_cache.size = Vector3.ONE
	return _vol_box_mesh_cache


## Six intertwined sculpted 3D helical liquid-fire ribbons spiraling up from ground into a flaring fiery crown!
static func _fire_vortex_ribbon_mesh() -> ArrayMesh:
	if _fire_vortex_mesh_cache != null:
		return _fire_vortex_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 36
	var strands := 6
	for s in strands:
		var phase0 := float(s) * TAU / float(strands)
		var turns := 1.45 + 0.35 * float(s % 2)
		var max_h := 0.88 + 0.18 * float(s % 3) / 2.0
		var col := Color(float(s) / float(strands - 1), 0.0, 0.0, 1.0)
		var pts: Array[Vector3] = []
		pts.resize(segs + 1)
		for i in segs + 1:
			var t := float(i) / float(segs)
			var ang := phase0 + t * TAU * turns
			# Flared fiery root -> cinched waist vortex -> sleek fiery lotus crown!
			var rad := lerpf(0.82, 0.30, sin(t * PI * 0.78)) + 0.28 * pow(t, 2.2) + 0.07 * sin(t * PI * 4.0 + phase0)
			pts[i] = Vector3(cos(ang) * rad, t * max_h, sin(ang) * rad)
		for i in segs:
			var u0 := float(i) / float(segs)
			var u1 := float(i + 1) / float(segs)
			var p0 := pts[i]; var p1 := pts[i + 1]
			var w0 := (0.16 * sin(PI * clampf(u0, 0.02, 0.98)) + 0.03) * (1.0 - 0.35 * u0)
			var w1 := (0.16 * sin(PI * clampf(u1, 0.02, 0.98)) + 0.03) * (1.0 - 0.35 * u1)
			var out0 := Vector3(p0.x, 0.0, p0.z).normalized()
			var out1 := Vector3(p1.x, 0.0, p1.z).normalized()
			var side0 := (Vector3.UP * 0.78 + out0 * 0.48).normalized()
			var side1 := (Vector3.UP * 0.78 + out1 * 0.48).normalized()
			var a := p0 - side0 * w0; var b := p0 + side0 * w0
			var c := p1 + side1 * w1; var d := p1 - side1 * w1
			for tri: Array in [[a, Vector2(u0, 0.0)], [b, Vector2(u0, 1.0)], [c, Vector2(u1, 1.0)],
					[a, Vector2(u0, 0.0)], [c, Vector2(u1, 1.0)], [d, Vector2(u1, 0.0)]]:
				st.set_color(col); st.set_normal(out0); st.set_uv(tri[1]); st.add_vertex(tri[0])
	_fire_vortex_mesh_cache = st.commit()
	return _fire_vortex_mesh_cache


## Four asymmetric sculpted 3D turbulent supersonic fire ribbons peeling organically backward (+Z) off the meteorite!
static func _meteor_slipstream_mesh() -> ArrayMesh:
	if _meteor_slip_mesh_cache != null:
		return _meteor_slip_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 32
	var strands := 4
	var turns_tbl: Array = [0.68, -0.52, 0.94, -0.82]
	var len_tbl: Array = [2.95, 2.35, 3.35, 2.65]
	var rad_tbl: Array = [0.22, 0.16, 0.28, 0.19]
	for s in strands:
		var phase0 := float(s) * TAU / float(strands) + 0.35 * _det_float(["msp", s])
		var turns: float = turns_tbl[s]
		var z_len: float = len_tbl[s]
		var r_peak: float = rad_tbl[s]
		var col := Color(float(s) / float(strands - 1), 0.0, 0.0, 1.0)
		var pts: Array[Vector3] = []
		pts.resize(segs + 1)
		for i in segs + 1:
			var t := float(i) / float(segs)
			var ang := phase0 + t * TAU * turns + 0.45 * sin(t * PI * 2.5 + phase0)
			var rad := lerpf(0.16, r_peak, sin(t * PI * 0.62)) * (1.0 - 0.42 * t * t)
			var z := -0.04 + t * z_len
			pts[i] = Vector3(cos(ang) * rad, sin(ang) * rad, z)
		for i in segs:
			var u0 := float(i) / float(segs)
			var u1 := float(i + 1) / float(segs)
			var p0 := pts[i]; var p1 := pts[i + 1]
			var w0 := (0.20 * sin(PI * clampf(u0, 0.02, 0.98)) + 0.03) * (1.0 - 0.32 * u0)
			var w1 := (0.20 * sin(PI * clampf(u1, 0.02, 0.98)) + 0.03) * (1.0 - 0.32 * u1)
			var out0 := Vector3(p0.x, p0.y, 0.0).normalized()
			var out1 := Vector3(p1.x, p1.y, 0.0).normalized()
			var tang0 := Vector3(-out0.y, out0.x, 0.25).normalized()
			var tang1 := Vector3(-out1.y, out1.x, 0.25).normalized()
			var a := p0 - tang0 * w0; var b := p0 + tang0 * w0
			var c := p1 + tang1 * w1; var d := p1 - tang1 * w1
			for tri: Array in [[a, Vector2(u0, 0.0)], [b, Vector2(u0, 1.0)], [c, Vector2(u1, 1.0)],
					[a, Vector2(u0, 0.0)], [c, Vector2(u1, 1.0)], [d, Vector2(u1, 0.0)]]:
				st.set_color(col); st.set_normal(out0); st.set_uv(tri[1]); st.add_vertex(tri[0])
	_meteor_slip_mesh_cache = st.commit()
	return _meteor_slip_mesh_cache


## Six dramatic arching 3D parabolic volcanic lava-fountain eruption ribbons spraying out of the Meteor crater!
static func _lava_fountain_mesh() -> ArrayMesh:
	if _lava_fountain_mesh_cache != null:
		return _lava_fountain_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var segs := 24
	var strands := 6
	for s in strands:
		var az := float(s) * TAU / float(strands) + 0.22 * _det_float(["lfa", s])
		var reach := 0.95 + 0.42 * _det_float(["lfr", s])
		var peak_h := 0.78 + 0.54 * _det_float(["lfh", s])
		var curl_a := (0.45 if s % 2 == 0 else -0.45)
		var col := Color(float(s) / float(strands - 1), 0.0, 0.0, 1.0)
		var pts: Array[Vector3] = []
		pts.resize(segs + 1)
		for i in segs + 1:
			var t := float(i) / float(segs)
			var a_now := az + curl_a * t * t
			var r := 0.14 + reach * pow(t, 0.85)
			var y := 0.04 + sin(PI * clampf(t * 0.96, 0.0, 1.0)) * peak_h
			pts[i] = Vector3(cos(a_now) * r, y, sin(a_now) * r)
		for i in segs:
			var u0 := float(i) / float(segs)
			var u1 := float(i + 1) / float(segs)
			var p0 := pts[i]; var p1 := pts[i + 1]
			var w0 := 0.15 * sin(PI * clampf(u0, 0.03, 0.97)) + 0.02
			var w1 := 0.15 * sin(PI * clampf(u1, 0.03, 0.97)) + 0.02
			var out0 := Vector3(p0.x, 0.0, p0.z).normalized()
			var side0 := Vector3(-out0.z, 0.45, out0.x).normalized()
			var out1 := Vector3(p1.x, 0.0, p1.z).normalized()
			var side1 := Vector3(-out1.z, 0.45, out1.x).normalized()
			var a := p0 - side0 * w0; var b := p0 + side0 * w0
			var c := p1 + side1 * w1; var d := p1 - side1 * w1
			for tri: Array in [[a, Vector2(u0, 0.0)], [b, Vector2(u0, 1.0)], [c, Vector2(u1, 1.0)],
					[a, Vector2(u0, 0.0)], [c, Vector2(u1, 1.0)], [d, Vector2(u1, 0.0)]]:
				st.set_color(col); st.set_normal(Vector3.UP); st.set_uv(tri[1]); st.add_vertex(tri[0])
	_lava_fountain_mesh_cache = st.commit()
	return _lava_fountain_mesh_cache


## Curved 3D parabolic Mach-20 atmospheric bow-shock plasma hood wrapping the plunging meteorite's nose (-Z)!
static func _bow_shock_mesh() -> ArrayMesh:
	if _bow_shock_mesh_cache != null:
		return _bow_shock_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := 14
	var segs := 24
	for ir in rings:
		var v0 := float(ir) / float(rings)
		var v1 := float(ir + 1) / float(rings)
		var r0 := pow(v0, 0.54) * 0.31
		var r1 := pow(v1, 0.54) * 0.31
		var z0 := -0.30 + v0 * 0.46
		var z1 := -0.30 + v1 * 0.46
		for iseg in segs:
			var u0 := float(iseg) / float(segs)
			var u1 := float(iseg + 1) / float(segs)
			var a0 := u0 * TAU; var a1 := u1 * TAU
			var p00 := Vector3(cos(a0) * r0, sin(a0) * r0, z0)
			var p10 := Vector3(cos(a1) * r0, sin(a1) * r0, z0)
			var p11 := Vector3(cos(a1) * r1, sin(a1) * r1, z1)
			var p01 := Vector3(cos(a0) * r1, sin(a0) * r1, z1)
			var n00 := Vector3(cos(a0) * 0.78, sin(a0) * 0.78, -0.62 * (1.0 - v0 * 0.65)).normalized()
			var n10 := Vector3(cos(a1) * 0.78, sin(a1) * 0.78, -0.62 * (1.0 - v0 * 0.65)).normalized()
			var n11 := Vector3(cos(a1) * 0.78, sin(a1) * 0.78, -0.62 * (1.0 - v1 * 0.65)).normalized()
			var n01 := Vector3(cos(a0) * 0.78, sin(a0) * 0.78, -0.62 * (1.0 - v1 * 0.65)).normalized()
			for tri: Array in [[p00, n00, Vector2(u0, v0)], [p10, n10, Vector2(u1, v0)], [p11, n11, Vector2(u1, v1)],
					[p00, n00, Vector2(u0, v0)], [p11, n11, Vector2(u1, v1)], [p01, n01, Vector2(u0, v1)]]:
				st.set_normal(tri[1]); st.set_uv(tri[2]); st.add_vertex(tri[0])
	_bow_shock_mesh_cache = st.commit()
	return _bow_shock_mesh_cache


## Smooth 3D upper hemisphere (radius 1.0, y = 0..1) for Meteor's expanding refractive compression shockwave dome!
static func _hemisphere_mesh() -> ArrayMesh:
	if _hemi_mesh_cache != null:
		return _hemi_mesh_cache
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var rings := 12
	var segs := 28
	for ir in rings:
		var v0 := float(ir) / float(rings)
		var v1 := float(ir + 1) / float(rings)
		var phi0 := v0 * PI * 0.5
		var phi1 := v1 * PI * 0.5
		var r0 := cos(phi0); var y0 := sin(phi0)
		var r1 := cos(phi1); var y1 := sin(phi1)
		for iseg in segs:
			var u0 := float(iseg) / float(segs)
			var u1 := float(iseg + 1) / float(segs)
			var a0 := u0 * TAU; var a1 := u1 * TAU
			var p00 := Vector3(cos(a0) * r0, y0, sin(a0) * r0)
			var p10 := Vector3(cos(a1) * r0, y0, sin(a1) * r0)
			var p11 := Vector3(cos(a1) * r1, y1, sin(a1) * r1)
			var p01 := Vector3(cos(a0) * r1, y1, sin(a0) * r1)
			for tri: Array in [[p00, Vector2(u0, y0)], [p10, Vector2(u1, y0)], [p11, Vector2(u1, y1)],
					[p00, Vector2(u0, y0)], [p11, Vector2(u1, y1)], [p01, Vector2(u0, y1)]]:
				st.set_normal((tri[0] as Vector3).normalized()); st.set_uv(tri[1]); st.add_vertex(tri[0])
	_hemi_mesh_cache = st.commit()
	return _hemi_mesh_cache


## Cached 30-instance chiseled 3D volcanic basalt crater-slab & levitating-rock MultiMesh (16 slabs + 14 levitating shards).
static func _crater_slab_multimesh() -> MultiMesh:
	if _crater_slab_mm_cache != null:
		return _crater_slab_mm_cache
	# Build one chiseled asymmetric beveled volcanic stone slab (flat-faceted normals!)
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var b: Array[Vector3] = [
		Vector3(-0.52, -0.50, -0.45), Vector3(0.48, -0.50, -0.50),
		Vector3(0.55, -0.50, 0.42), Vector3(-0.46, -0.50, 0.50),
	]
	var t: Array[Vector3] = [
		Vector3(-0.34, 0.52, -0.26), Vector3(0.30, 0.46, -0.32),
		Vector3(0.38, 0.38, 0.24), Vector3(-0.28, 0.50, 0.30),
	]
	var quads: Array = [
		[b[0], t[0], t[1], b[1]], [b[1], t[1], t[2], b[2]],
		[b[2], t[2], t[3], b[3]], [b[3], t[3], t[0], b[0]],
		[t[0], t[3], t[2], t[1]], [b[0], b[1], b[2], b[3]],
	]
	for q: Array in quads:
		var a: Vector3 = q[0]; var bb: Vector3 = q[1]; var c: Vector3 = q[2]; var d: Vector3 = q[3]
		var fn := ((bb - a).cross(c - a)).normalized()
		for v: Vector3 in [a, bb, c, a, c, d]:
			st.set_normal(fn); st.add_vertex(v)
	var slab_mesh := st.commit()

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = slab_mesh
	var n_slabs := 16
	var n_lev := 14
	mm.instance_count = n_slabs + n_lev
	for i in n_slabs:
		mm.set_instance_transform(i, Transform3D.IDENTITY)
		var az := fposmod(float(i) / float(n_slabs) + (_det_float(["csa", i]) - 0.5) * 0.045, 1.0)
		var sz := 0.22 + 0.78 * _det_float(["css", i])
		var rad_j := _det_float(["csr", i])
		mm.set_instance_custom_data(i, Color(az, sz, rad_j, 0.10))
	for i in n_lev:
		var idx := n_slabs + i
		mm.set_instance_transform(idx, Transform3D.IDENTITY)
		var az := fposmod(float(i) * 0.61803399 + 0.05 * _det_float(["cla", i]), 1.0)
		var sz := _det_float(["cls", i])
		var spd := _det_float(["clp", i])
		mm.set_instance_custom_data(idx, Color(az, sz, spd, 0.90))
	mm.custom_aabb = AABB(Vector3(-3.0, -0.5, -3.0), Vector3(6.0, 4.5, 6.0))
	_crater_slab_mm_cache = mm
	return mm


## Sculpted chiseled angular volcanic asteroid mesh with real Voronoi rock cleavage planes & crevice weights in COLOR.r.
static func _asteroid_mesh() -> ArrayMesh:
	if _asteroid_mesh_cache != null:
		return _asteroid_mesh_cache
	var sp := SphereMesh.new()
	sp.radius = 1.0
	sp.height = 2.0
	sp.radial_segments = 24
	sp.rings = 16
	var mdt := MeshDataTool.new()
	var am := ArrayMesh.new()
	am.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, sp.get_mesh_arrays())
	mdt.create_from_surface(am, 0)

	# 12 rock cleavage plane directions + 5 crater indentation vectors for authentic chiseled meteorite facets!
	var planes: Array[Vector3] = [
		Vector3(0.85, 0.42, 0.31).normalized(), Vector3(-0.78, 0.55, 0.28).normalized(),
		Vector3(0.24, -0.88, 0.40).normalized(), Vector3(-0.36, -0.74, -0.56).normalized(),
		Vector3(0.62, -0.25, -0.74).normalized(), Vector3(-0.82, -0.18, 0.54).normalized(),
		Vector3(0.18, 0.92, -0.34).normalized(), Vector3(-0.22, 0.38, -0.89).normalized(),
		Vector3(0.91, -0.12, 0.39).normalized(), Vector3(-0.48, 0.72, -0.49).normalized(),
	]
	var craters: Array[Vector3] = [
		Vector3(0.60, 0.65, 0.46).normalized(), Vector3(-0.72, 0.35, -0.59).normalized(),
		Vector3(0.28, -0.76, -0.58).normalized(), Vector3(-0.45, -0.52, 0.72).normalized(),
		Vector3(0.82, -0.42, 0.38).normalized(),
	]

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var verts_d: PackedVector3Array = PackedVector3Array()
	var crev_d: PackedFloat32Array = PackedFloat32Array()
	verts_d.resize(mdt.get_vertex_count())
	crev_d.resize(mdt.get_vertex_count())

	for vi in mdt.get_vertex_count():
		var dir := mdt.get_vertex(vi).normalized()
		# Flatten angular cleavage planes (Voronoi rock crystal cut)
		var r_cut := 1.08
		for p_idx in planes.size():
			var d := dir.dot(planes[p_idx])
			if d > 0.32:
				var plane_d := 0.84 + 0.14 * _det_float(["astp", p_idx])
				r_cut = minf(r_cut, plane_d / maxf(d, 0.32))
		# Carve deep jagged fissures & impact craters
		var crat_dip := 0.0
		for c_idx in craters.size():
			var cd := dir.dot(craters[c_idx])
			if cd > 0.72:
				var t := (cd - 0.72) / 0.28
				crat_dip = maxf(crat_dip, t * t * 0.24)
		var ridge := sin(dir.x * 9.5 + dir.y * 6.2) * cos(dir.z * 8.4 - dir.x * 5.1) * 0.075
		var rad := clampf(r_cut - crat_dip + ridge, 0.64, 1.16)
		var v := dir * rad
		v.x *= 1.14
		v.y *= 0.84
		v.z *= 0.96
		verts_d[vi] = v
		# Crevice weight = 1.0 inside deep cleaved grooves & craters (where molten magma glows!)
		crev_d[vi] = clampf((0.92 - rad) * 4.2 + crat_dip * 2.2, 0.0, 1.0)

	for fi in mdt.get_face_count():
		var i0 := mdt.get_face_vertex(fi, 0)
		var i1 := mdt.get_face_vertex(fi, 1)
		var i2 := mdt.get_face_vertex(fi, 2)
		var a := verts_d[i0]; var b := verts_d[i1]; var c := verts_d[i2]
		# Sharp chiseled flat-ish face normal blended subtly for authentic dark rock facets!
		var fn := ((c - a).cross(b - a)).normalized()
		for idx: int in [i0, i1, i2]:
			st.set_color(Color(crev_d[idx], 0.0, 0.0, 1.0))
			st.set_normal((fn * 0.72 + verts_d[idx].normalized() * 0.28).normalized())
			st.add_vertex(verts_d[idx])
	_asteroid_mesh_cache = st.commit()
	return _asteroid_mesh_cache


## Cached 1 compact chiseled hero asteroid + 14 small angular bouncing dark basalt shards (1 draw call).
static func _meteor_rock_multimesh() -> MultiMesh:
	if _meteor_rock_mm_cache != null:
		return _meteor_rock_mm_cache
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = _asteroid_mesh()
	var chunks := 14
	mm.instance_count = 1 + chunks
	mm.set_instance_transform(0, Transform3D.IDENTITY)
	mm.set_instance_custom_data(0, Color(0.0, 0.0, 0.0, 1.0))
	for i in chunks:
		var idx := 1 + i
		mm.set_instance_transform(idx, Transform3D.IDENTITY)
		var az := fposmod(float(i) * 0.61803399 + 0.08 * _det_float(["mca", i]), 1.0)
		var spd := 0.20 + 0.80 * _det_float(["mcs", i])
		var sz := _det_float(["mcz", i])
		var sd := _det_float(["mcw", i]) * 0.44
		mm.set_instance_custom_data(idx, Color(az, spd, sz, sd))
	mm.custom_aabb = AABB(Vector3(-8.0, -1.0, -8.0), Vector3(16.0, 12.0, 16.0))
	_meteor_rock_mm_cache = mm
	return mm


static func _dust_multimesh() -> MultiMesh:
	if _dust_mm_cache != null:
		return _dust_mm_cache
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
		var delay := _det_float(["dd", i])
		var az := fposmod(float(i) / float(n) + 0.04 * _det_float(["da", i]), 1.0)
		var spd := 0.45 + 0.55 * _det_float(["ds", i])
		var sz := _det_float(["dw", i])
		mm.set_instance_custom_data(i, Color(delay, az, spd, sz))
	mm.custom_aabb = AABB(Vector3(-3.0, -0.5, -3.0), Vector3(6.0, 2.5, 6.0))
	_dust_mm_cache = mm
	return mm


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
	var layers: Array = [
		[0.08, 0.03, 1.00, 0.11],
		[0.44, 0.08, 0.84, 0.37],
		[0.79, 0.11, 0.78, 0.69],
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
