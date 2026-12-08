class_name Monster
extends Walker
## A hostile creature. Wanders near its spawn point; when the hero comes within its
## aggro range (outside town), it gives chase and fights. It gives up if the hero
## leaves its leash range, goes into town, dies, or is a ghost. Hidden in fog of war.

signal died(monster: Monster)

enum Mode { IDLE, CHASE, FIGHT, RETURN, DEAD, FLEE }

const MONSTER_COLUMNS := 24  # stance, run, swing, block, hit/die
const CORPSE_SECONDS := 4.0
const REPATH_SECONDS := 0.6
const DISARMED_DAMAGE := 0.4  # a disarmed foe's blows land at this fraction
const AOE_GLOBAL_RECOVERY := 1.5  # brief beat between consecutive boss AoE casts
static var _corrupted_shader: Shader
var _disarm_left := 0.0
var _slow_left := 0.0
var _dot_left := 0.0
var _dot_rate := 0.0
var _dot_kind := ""
var _dot_tick := 0.0
var _slow_pct := 0.0

var _aoe_spells: Array = []  # data-driven def["aoe_spells"]; empty for normal monsters
var _aoe_cd: Dictionary = {}  # spell id -> cooldown seconds remaining
var _aoe_global_cd := 0.0
var _aoe_cast: Dictionary = {}  # active telegraph: {spell, center_cell, left, total, fx}
var _aoe_zones: Array[Dictionary] = []  # lingering hazards: [{spell, center_cell, left, tick_left, fx}]

var _dancer_cfg: Dictionary = {}  # data-driven def["dancer_boss"] for Crimson Wendigo
var _dancer_cd: Dictionary = {}  # move id -> cooldown seconds remaining
var _dancer_action: Dictionary = {}  # active dancer move (strafe, wide_slash_telegraph, lunge_telegraph, lunge_dash)
var _dancer_phase2 := false
var _dancer_aura_cd := 0.0
var _dancer_orbit_dir := 1
var _dancer_next_strafe := false
var _used_fallback_sprite := false

var kind := ""
var def: Dictionary = {}
var display_name := ""
var body_layers: Array[String] = []
var quest_id := ""  # set on a quest villain (see Quests)
var spawn_id: Variant
var home: Vector2i
var hp := 1.0
var max_hp := 1.0
var mode: Mode = Mode.IDLE
var hero: Hero
var power := 1.0  # strength multiplier (deeper dungeon levels)
var is_boss := false  # one-time boss: only fights in a boss battle the player watches
var boss_region := Vector2i(-99999, 0)

var _attack_left := 0.0
var _repath_left := 0.0
var _dead_left := 0.0
var _flash := 0.0
var _stun_left := 0.0  # seconds it can't move or fight (smashing attacks)


static func _layer_exists(layer: String) -> bool:
	return CritterArt.has(layer) or HeroSprites.has_layer(layer) or ResourceLoader.exists(HeroSprites.layer_path(layer))


## Resolves the sprite layers + column count for a monster definition, falling back cleanly
## to `fallback_body` (or `["skeleton"]`) when a not-yet-rendered sheet (e.g. `crimson_wendigo`) is absent.
static func resolve_sprite_spec(mdef: Dictionary, rng_seed: int = 0) -> Dictionary:
	var chosen_body: Array = mdef.get("body", ["clothes", "male_head1"])
	var variants: Array = mdef.get("body_variants", [])
	if not variants.is_empty():
		var vrng := RandomNumberGenerator.new()
		vrng.seed = rng_seed
		var pick = variants[vrng.randi_range(0, variants.size() - 1)]
		if pick is Array and not (pick as Array).is_empty():
			chosen_body = pick
	var body_names: Array[String] = []
	var sprite_layers: Array[String] = []
	for layer in chosen_body:
		var lname := String(layer)
		body_names.append(lname)
		if _layer_exists(lname):
			sprite_layers.append(lname)
	var used_fallback := false
	if sprite_layers.is_empty():
		used_fallback = true
		for fb in mdef.get("fallback_body", []):
			var fl := String(fb)
			if _layer_exists(fl):
				sprite_layers.append(fl)
	if sprite_layers.is_empty():
		sprite_layers = ["skeleton"]
	var cols := int(mdef.get("dancer_columns", MONSTER_COLUMNS)) if not used_fallback else MONSTER_COLUMNS
	return {"body": body_names, "layers": sprite_layers, "columns": cols, "fallback": used_fallback}


static func _apply_corrupted_shader(sprite: CanvasItem, ct: Dictionary) -> void:
	if sprite == null or ct.is_empty():
		return
	if _corrupted_shader == null:
		_corrupted_shader = load("res://shaders/corrupted_monster.gdshader") as Shader
	if _corrupted_shader == null:
		return
	var mat := ShaderMaterial.new()
	mat.shader = _corrupted_shader
	var dk: Array = ct.get("dark", [0.16, 0.10, 0.18])
	var ac: Array = ct.get("accent", [1.0, 0.14, 0.20])
	mat.set_shader_parameter("dark_tint", Color(float(dk[0]), float(dk[1]), float(dk[2])))
	mat.set_shader_parameter("accent_tint", Color(float(ac[0]), float(ac[1]), float(ac[2])))
	mat.set_shader_parameter("intensity", float(ct.get("intensity", 0.88)))
	sprite.material = mat


func setup(world_map: WorldMap, monster_kind: String, home_cell: Vector2i, target: Hero, rng_seed: int, depth: int = 1) -> void:
	kind = monster_kind
	def = Combat.monster_def(kind)
	display_name = String(def.get("name", kind.capitalize()))
	home = home_cell
	hero = target
	# Deeper dungeon levels breed tougher monsters.
	power = 1.0 + float(Dungeons.data().get("depth_scaling", 0.35)) * maxi(0, depth - 1)
	max_hp = float(def.get("hp", 10)) * power
	hp = max_hp
	move_speed_tiles = float(def.get("speed", 2.5))
	rest_time_min = 2.0
	rest_time_max = 6.0
	var spec := resolve_sprite_spec(def, rng_seed)
	body_layers = spec["body"]
	_used_fallback_sprite = bool(spec["fallback"])
	setup_walker(world_map, home, HeroSprites.build_cached(spec["layers"], String(def.get("weapon", "")), int(spec["columns"])), rng_seed)
	var tint: Array = def.get("tint", [1, 1, 1])
	_sprite.modulate = Color(float(tint[0]), float(tint[1]), float(tint[2]))
	var ct: Dictionary = def.get("corrupted_tint", {})
	if ct.is_empty() and _used_fallback_sprite:
		ct = def.get("fallback_corrupted_tint", {})
	if not ct.is_empty():
		_apply_corrupted_shader(_sprite, ct)
	name = "Monster_%s_%d_%d" % [kind, home.x, home.y]
	_clear_aoe_fx()
	_aoe_cd.clear()
	_aoe_global_cd = 0.0
	_aoe_spells = def.get("aoe_spells", [])
	_dancer_cfg = def.get("dancer_boss", {})
	_dancer_cd.clear()
	_dancer_action.clear()
	_dancer_phase2 = false
	_dancer_aura_cd = 0.0
	_dancer_orbit_dir = 1 if (rng_seed & 1) == 0 else -1
	_dancer_next_strafe = false
	if bool(def.get("is_boss", false)):
		is_boss = true
	rest(_rng.randf_range(0.0, 4.0))


func _exit_tree() -> void:
	_clear_aoe_fx()


## Stuns it for `seconds` (a longer stun replaces a shorter one).
func stun(seconds: float) -> void:
	if mode == Mode.DEAD or seconds <= _stun_left:
		return
	_stun_left = seconds
	MoveFx.stun_stars(_world, position, seconds)


## Disarmed (a wrestler's lock or takedown): hits far softer for `seconds`.
func disarm(seconds: float) -> void:
	_disarm_left = maxf(_disarm_left, seconds)
	FloatingText.spawn(_world, position + Vector2(0, -20), "disarmed", Color("ffe0a0"))


func is_disarmed() -> bool:
	return _disarm_left > 0.0


## Slowed (a mossbound or glacial blow): moves at (1 - pct) speed for `seconds`.
func slow(pct: float, seconds: float) -> void:
	_slow_pct = maxf(_slow_pct if _slow_left > 0.0 else 0.0, pct)
	_slow_left = maxf(_slow_left, seconds)


## Poison or a burn: `per_second` damage for `seconds` (a fresh dose replaces a weaker one).
func dot(per_second: float, seconds: float, kind: String) -> void:
	if per_second >= _dot_rate or _dot_left <= 0.0:
		_dot_rate = per_second
	_dot_left = maxf(_dot_left, seconds)
	_dot_kind = kind


## Knocked back: thrown to `to` (a walkable cell), and dazed for a moment.
func pushed_to(to: Vector2i) -> void:
	if mode == Mode.DEAD or to == cell:
		return
	_path.clear()
	cell = to
	position = _world.map_to_local(cell)
	_update_lift()
	_repath_left = 0.0
	stun(0.6)


func is_slowed() -> bool:
	return _slow_left > 0.0


func _speed_scale() -> float:
	var s := 1.0 - _slow_pct if _slow_left > 0.0 else 1.0
	if _dancer_phase2:
		s *= float(_dancer_cfg.get("phase2_speed_mult", 1.35))
	return s


func is_dancer_boss() -> bool:
	return not _dancer_cfg.is_empty()


func is_phase2() -> bool:
	return _dancer_phase2


func dancer_state() -> String:
	return String(_dancer_action.get("kind", ""))


func using_fallback_sprite() -> bool:
	return _used_fallback_sprite


func is_stunned() -> bool:
	return _stun_left > 0.0


## This monster as a Combat fighter Dictionary (current health).
func fighter() -> Dictionary:
	var f := Combat.monster_fighter(kind)
	f["hp"] = hp
	f["max_hp"] = max_hp
	var dmg: Array = def.get("damage", [1, 3])
	f["damage"] = [float(dmg[0]) * power, float(dmg[1]) * power]
	return f


## A timid creature (a deer) never fights: it runs from the hero and never swings.
func is_timid() -> bool:
	return bool(def.get("timid", false))


func is_alive() -> bool:
	return mode != Mode.DEAD


func attack_range() -> float:
	return maxf(1.0, float(def.get("attack_range", 1.0)))


func projectile_kind() -> String:
	return String(def.get("projectile", ""))


func step(delta: float) -> void:
	if mode == Mode.DEAD:
		_dead_left -= delta
		modulate.a = clampf(_dead_left / CORPSE_SECONDS, 0.0, 1.0)
		if _dead_left <= 0.0:
			queue_free()
		return
	if _world != null:
		visible = _world.is_shown(cell)
	if _flash > 0.0:
		_flash -= delta
		queue_redraw()
	if _disarm_left > 0.0:
		_disarm_left -= delta
	if _slow_left > 0.0:
		_slow_left -= delta
	if _dot_left > 0.0 and mode != Mode.DEAD:
		_dot_left -= delta
		_dot_tick += delta
		if _dot_tick >= 1.0:
			_dot_tick -= 1.0
			var n := maxi(1, roundi(_dot_rate))
			if hero != null and is_instance_valid(hero):
				hero._hurt_back(self, n)
			FloatingText.spawn(_world, position + Vector2(0, -12), _dot_kind, {"poison": Color("8ad04a"), "hex": Color("b08cff")}.get(_dot_kind, Color("ff8a3a")))
	if not _aoe_spells.is_empty() or not _aoe_zones.is_empty() or not _aoe_cast.is_empty():
		_tick_aoe_cooldowns(delta)
		_tick_aoe_zones(delta)
	if is_dancer_boss():
		_tick_dancer_state(delta)
	if _stun_left > 0.0:
		_stun_left -= delta
		return  # stunned: frozen in place
	_think(delta)
	if not _dancer_drives_position():
		super.step(delta)
	else:
		_animate()
		_update_lift()


func _think(delta: float) -> void:
	var in_safe := _world != null and _world.generator != null and _world.generator.is_safe(hero.cell) if hero != null else false
	var can_hunt := hero != null and hero.can_be_attacked() and not in_safe
	if is_boss:
		# A boss waits in its lair and only fights in a boss battle the player is watching.
		can_hunt = can_hunt and hero.is_boss_battle_with(self)
		if can_hunt and mode == Mode.IDLE:
			mode = Mode.CHASE
			_repath_left = 0.0
	var dist := _chebyshev(cell, hero.cell) if hero != null else 9999
	var leash := int(Combat.data().get("monster_leash", 16))
	if is_timid():
		_think_timid(delta, dist, leash)
		return
	match mode:
		Mode.IDLE:
			var aggro := int(roundf(float(def.get("aggro", 5)) * (maxf(0.3, 1.0 - hero.mod("notice") / 100.0 - hero.skills.value("exploration") / 250.0) if hero != null else 1.0)))  # a Cloak of Shadows, and a good scout
			if can_hunt and aggro > 0 and dist <= aggro and visible:
				mode = Mode.CHASE
				_repath_left = 0.0
		Mode.CHASE, Mode.FIGHT:
			# Gone where it can't follow (into a dungeon, upstairs, through a portal), or far off: give up.
			if not can_hunt or _chebyshev(cell, home) > leash or dist > leash * 3 or Dungeons.space_key(cell) != Dungeons.space_key(hero.cell):
				_go_home()
				return
			if is_dancer_boss():
				_think_dancer(delta, dist)
				return
			if not _aoe_cast.is_empty():
				_step_aoe_cast(delta)
				return
			if not _aoe_spells.is_empty() and _aoe_global_cd <= 0.0 and _try_start_aoe_spell():
				return
			var reach := attack_range()
			var in_range := (dist >= 1 and float(dist) <= reach) and (reach > 1.0 or (_world != null and _world.generator.relief_allows(cell, hero.cell)))
			if in_range:  # melee requires adjacent relief; ranged attacks from 1..attack_range (never on the same tile: steps off first)
				if mode != Mode.FIGHT:
					mode = Mode.FIGHT
					_attack_left = float(def.get("swing_seconds", 2.5)) * 0.5
				work(1.0e9, "swing", hero.cell)  # keep facing and swinging
				_attack_left -= delta
				if _attack_left <= 0.0:
					_attack_left = float(def.get("swing_seconds", 2.5))
					_attack()
			else:
				mode = Mode.CHASE
				_repath_left -= delta
				if _repath_left <= 0.0 or state != State.WALKING:
					_repath_left = REPATH_SECONDS
					_chase_step()
		Mode.RETURN:
			if state != State.WALKING:
				hp = max_hp
				mode = Mode.IDLE
				rest()


## Timid AI: stand about until the hero comes close, then run away; never chase or attack.
func _think_timid(delta: float, dist: int, leash: int) -> void:
	if hero != null and hero.dev_mode:
		if mode == Mode.FLEE:
			mode = Mode.IDLE
			_path.clear()
			rest()
		return
	var same_space := hero != null and Dungeons.space_key(cell) == Dungeons.space_key(hero.cell)
	match mode:
		Mode.IDLE:
			var flee_range := int(def.get("flee_range", 6))
			if hero != null and visible and same_space and dist <= flee_range and not _world.generator.is_safe(hero.cell):
				mode = Mode.FLEE
				_repath_left = REPATH_SECONDS
				_flee_step()
		Mode.FLEE:
			var safe_dist := int(def.get("flee_safe_distance", 12))
			if hero == null or not same_space or dist >= safe_dist or _world.generator.is_safe(hero.cell):
				if _chebyshev(cell, home) > leash:
					_go_home()
				elif state != State.WALKING:
					mode = Mode.IDLE
					rest()
				else:
					mode = Mode.IDLE  # finish the step it is on
			elif _chebyshev(cell, home) > leash * 2:
				_go_home()
			else:
				_repath_left -= delta
				if _repath_left <= 0.0 or state != State.WALKING:
					_repath_left = REPATH_SECONDS
					_flee_step()
		Mode.RETURN:
			if state != State.WALKING:
				hp = max_hp
				mode = Mode.IDLE
				rest()
		_:
			mode = Mode.IDLE  # (a timid creature is never in CHASE or FIGHT)


## Runs away: walks to the open, non-town cell a few tiles off that is furthest from the hero.
func _flee_step() -> void:
	var leash := int(Combat.data().get("monster_leash", 16))
	var here := _chebyshev(cell, hero.cell)
	var cands: Array = []
	for dy in range(-7, 8):
		for dx in range(-7, 8):
			var c := cell + Vector2i(dx, dy)
			var reach := maxi(absi(dx), absi(dy))
			if reach < 3 or not _world.is_walkable(c) or _world.generator.is_safe(c) or _chebyshev(c, home) > leash * 2:
				continue
			var d := _chebyshev(c, hero.cell)
			if d <= here:
				continue
			cands.append([float(Vector2(c - hero.cell).length_squared()) - float(reach) * 2.0 + _rng.randf() * 0.5, c])
	cands.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	for i in mini(cands.size(), 5):
		if walk_to(cands[i][1], 10):
			return
	# Boxed in: any open neighbour that keeps (or adds to) the distance.
	var best := cell
	var best_d := Vector2(cell - hero.cell).length_squared()
	for d in WorldMap.NEIGHBOURS:
		var n: Vector2i = cell + d
		if _world.is_walkable(n) and not _world.generator.is_safe(n) and _allows(cell, n):
			var dd := Vector2(n - hero.cell).length_squared()
			if dd >= best_d:
				best_d = dd
				best = n
	if best == cell or not walk_to(best, 4):
		rest(0.3)


func _on_rest_finished() -> void:
	if mode != Mode.IDLE:
		rest(0.2)
		return
	for _i in 6:
		var t := home + Vector2i(_rng.randi_range(-5, 5), _rng.randi_range(-5, 5))
		if _world.is_walkable(t) and not _world.generator.is_safe(t) and walk_to(t, 6):
			return
	rest()


func _chase_step() -> void:
	# Walk to the free cell next to the hero that's closest to us.
	var best := hero.cell
	var best_d := INF
	for d in WorldMap.NEIGHBOURS:
		var c: Vector2i = hero.cell + d
		if _world.is_walkable(c) and _world.generator.relief_allows(hero.cell, c) and not hero.tile_taken(c, self):
			var dd := Vector2(c - cell).length_squared()
			if dd < best_d:
				best_d = dd
				best = c
	if best == hero.cell or not walk_to(best, 8):  # (every side taken: wait for a gap)
		rest(0.5)


func _go_home() -> void:
	_clear_aoe_fx()
	mode = Mode.RETURN
	if _world == null or not walk_to(home, 12):
		cell = home
		if _world != null:
			position = _world.map_to_local(home)
		mode = Mode.IDLE


func _attack() -> void:
	var proj := projectile_kind()
	if proj != "" and _world != null and hero != null:
		match proj:
			"lich_bolt":
				SpellFx.spawn(_world, "lich_bolt", position, [hero.position], Color("39ff4a"))
			"venom_bolt":
				SpellFx.spawn(_world, "venom_bolt", position, [hero.position], Color("6ed44a"))
			"corrupted_bolt":
				SpellFx.spawn(_world, "corrupted_bolt", position, [hero.position], Color("d91e3a"))
			"crimson_hex_bolt":
				SpellFx.spawn(_world, "crimson_hex_bolt", position, [hero.position], Color("ff1440"))
			"void_hex_bolt":
				SpellFx.spawn(_world, "void_hex_bolt", position, [hero.position], Color.WHITE)
			"sling_stone":
				MoveFx.spawn(_world, "arrows", position, [hero.position], Color("c8b896"), 1)
			"harpoon":  # the Draugr Harpooner's tethered harpoon, thrown and reeled back
				MoveFx.spawn(_world, "harpoon", position, [hero.position], Color("8a6a44"), 1)
			_:
				SpellFx.spawn(_world, "bolt", position, [hero.position], Color("d8c89a"))
	var me := fighter()
	if _rng.randf() < Combat.hit_chance(float(me["weapon_skill"]), hero.defense_skill()):
		var raw := Combat.roll_damage(me["damage"], float(me["tactics"]), _rng)
		if is_disarmed():
			raw *= DISARMED_DAMAGE
		hero.take_hit(self, raw)
		var dot_def: Dictionary = def.get("on_hit_dot", {})
		if not dot_def.is_empty() and hero != null and hero.can_be_attacked() and hero.has_method("apply_dot"):
			hero.apply_dot(float(dot_def.get("dps", 1.0)), float(dot_def.get("seconds", 3.0)), String(dot_def.get("kind", "venom")), self)
	else:
		hero.dodged(self)


# --- Data-driven boss AoE spells (def["aoe_spells"]) -----------------------------------------

func is_casting_aoe() -> bool:
	return not _aoe_cast.is_empty()


func active_aoe_zones() -> Array[Dictionary]:
	return _aoe_zones


func _cell_pos(c: Vector2i) -> Vector2:
	return _world.map_to_local(c) if _world != null else Vector2(c) * 32.0


func _tick_aoe_cooldowns(delta: float) -> void:
	if _aoe_global_cd > 0.0:
		_aoe_global_cd = maxf(0.0, _aoe_global_cd - delta)
	for id: String in _aoe_cd.keys():
		var left := float(_aoe_cd[id]) - delta
		if left <= 0.0:
			_aoe_cd.erase(id)
		else:
			_aoe_cd[id] = left


func _try_start_aoe_spell() -> bool:
	if hero == null or not hero.can_be_attacked():
		return false
	var euclid := Vector2(hero.cell - cell).length()
	for raw_spell in _aoe_spells:
		if not (raw_spell is Dictionary):
			continue
		var spell: Dictionary = raw_spell
		var skind := String(spell.get("kind", ""))
		var id := String(spell.get("id", skind))
		if float(_aoe_cd.get(id, 0.0)) > 0.0:
			continue
		var radius := float(spell.get("radius", 3.5))
		var center_cell := cell
		if skind == "nova":
			if euclid > radius + 0.5:
				continue
			center_cell = cell
		elif skind == "mire":
			if euclid > maxf(attack_range() + 2.0, radius + 3.5):
				continue
			center_cell = hero.cell
		else:
			continue
		mode = Mode.FIGHT
		_path.clear()
		var telegraph := maxf(0.05, float(spell.get("telegraph", 1.2)))
		var face_cell := hero.cell if _world != null else cell
		work(telegraph, "swing", face_cell)
		var fx: SpellFx = SpellFx.spawn(_world, "void_telegraph", _cell_pos(center_cell), [radius, telegraph], Color.WHITE)
		_aoe_cast = {
			"spell": spell,
			"center_cell": center_cell,
			"left": telegraph,
			"total": telegraph,
			"fx": fx,
		}
		return true
	return false


func _step_aoe_cast(delta: float) -> void:
	_aoe_cast["left"] = float(_aoe_cast["left"]) - delta
	var left := float(_aoe_cast["left"])
	if left > 0.0:
		var face_cell := hero.cell if (hero != null and _world != null) else cell
		work(maxf(0.1, left), "swing", face_cell)
		return
	var cast := _aoe_cast
	_aoe_cast = {}
	var tfx: Variant = cast.get("fx")
	if tfx is Node and is_instance_valid(tfx):
		(tfx as Node).queue_free()
	var spell: Dictionary = cast["spell"]
	var center_cell: Vector2i = cast["center_cell"]
	var skind := String(spell.get("kind", ""))
	var id := String(spell.get("id", skind))
	_aoe_cd[id] = float(spell.get("cooldown", 8.0))
	_aoe_global_cd = AOE_GLOBAL_RECOVERY
	if skind == "nova":
		var radius := float(spell.get("radius", 4.5))
		SpellFx.spawn(_world, "void_nova", _cell_pos(center_cell), [radius], Color.WHITE)
		_apply_aoe_hit(spell, center_cell)
	elif skind == "mire":
		var radius := float(spell.get("radius", 3.5))
		var duration := maxf(0.1, float(spell.get("duration", 6.0)))
		var tick_s := maxf(0.1, float(spell.get("tick", 0.75)))
		var zfx: SpellFx = SpellFx.spawn(_world, "cursed_mire", _cell_pos(center_cell), [radius, duration], Color.WHITE)
		_aoe_zones.append({
			"spell": spell,
			"center_cell": center_cell,
			"left": duration,
			"tick_left": tick_s,
			"fx": zfx,
		})
		_apply_aoe_hit(spell, center_cell)


func _tick_aoe_zones(delta: float) -> void:
	var i := 0
	while i < _aoe_zones.size():
		var z: Dictionary = _aoe_zones[i]
		z["left"] = float(z["left"]) - delta
		if float(z["left"]) <= 0.0:
			var zfx: Variant = z.get("fx")
			if zfx is Node and is_instance_valid(zfx):
				(zfx as Node).queue_free()
			_aoe_zones.remove_at(i)
			continue
		var spell: Dictionary = z["spell"]
		var tick_s := maxf(0.1, float(spell.get("tick", 0.75)))
		z["tick_left"] = float(z["tick_left"]) - delta
		while float(z["tick_left"]) <= 0.0:
			z["tick_left"] = float(z["tick_left"]) + tick_s
			_apply_aoe_hit(spell, z["center_cell"])
		i += 1


func _apply_aoe_hit(spell: Dictionary, center_cell: Vector2i) -> void:
	if hero == null or not is_instance_valid(hero) or not hero.can_be_attacked():
		return
	if Dungeons.space_key(center_cell) != Dungeons.space_key(hero.cell):
		return
	var radius := float(spell.get("radius", 3.5))
	if Vector2(hero.cell - center_cell).length() > radius:
		return
	var me := fighter()
	var raw := Combat.roll_damage(me["damage"], float(me["tactics"]), _rng) * float(spell.get("damage_mult", 1.0))
	if is_disarmed():
		raw *= DISARMED_DAMAGE
	hero.take_hit(self, raw)
	var dot_def: Dictionary = spell.get("dot", {})
	if not dot_def.is_empty() and hero != null and hero.can_be_attacked() and hero.has_method("apply_dot"):
		hero.apply_dot(float(dot_def.get("dps", 1.0)), float(dot_def.get("seconds", 3.0)), String(dot_def.get("kind", "hex_curse")), self)


func _clear_aoe_fx() -> void:
	if not _aoe_cast.is_empty():
		var tfx: Variant = _aoe_cast.get("fx")
		if tfx is Node and is_instance_valid(tfx):
			(tfx as Node).queue_free()
		_aoe_cast.clear()
	for z: Dictionary in _aoe_zones:
		var zfx: Variant = z.get("fx")
		if zfx is Node and is_instance_valid(zfx):
			(zfx as Node).queue_free()
	_aoe_zones.clear()
	if not _dancer_action.is_empty():
		var dfx: Variant = _dancer_action.get("fx")
		if dfx is Node and is_instance_valid(dfx):
			(dfx as Node).queue_free()
		_dancer_action.clear()


# --- Crimson Wendigo Boss Dancer Combat Primitives (def["dancer_boss"]) ------------------------

func _dancer_drives_position() -> bool:
	var k := String(_dancer_action.get("kind", ""))
	return k == "strafe" or k == "lunge_dash"


func _dancer_anim(preferred: String) -> String:
	if _sprite != null and _sprite.sprite_frames != null and _sprite.sprite_frames.has_animation("%s_s" % preferred):
		return preferred
	return "swing"


func _tick_dancer_state(delta: float) -> void:
	for k: String in _dancer_cd.keys():
		var left := float(_dancer_cd[k]) - delta
		if left <= 0.0:
			_dancer_cd.erase(k)
		else:
			_dancer_cd[k] = left
	var ratio := float(_dancer_cfg.get("phase2_hp_ratio", 0.5))
	if not _dancer_phase2 and mode != Mode.DEAD and hp > 0.0 and hp < max_hp * ratio:
		_enter_dancer_phase2()
	if _dancer_phase2 and (mode == Mode.CHASE or mode == Mode.FIGHT):
		_dancer_aura_cd -= delta
		if _dancer_aura_cd <= 0.0:
			_dancer_aura_cd = 1.65
			SpellFx.spawn(_world, "crimson_frenzy_aura", position, [2.4], Color("ff1e32"))


func _enter_dancer_phase2() -> void:
	_dancer_phase2 = true
	_dancer_aura_cd = 1.4
	# Phase 2 Frenzy burst: immediate crimson aura pulse + reset key cooldowns to heighten pace.
	SpellFx.spawn(_world, "crimson_frenzy_aura", position, [3.0], Color("ff1e32"))
	FloatingText.spawn(_world, position + Vector2(0, -48), "CRIMSON FRENZY!", Color("ff2e44"))


func _think_dancer(delta: float, dist: int) -> void:
	if not _dancer_action.is_empty():
		_step_dancer_action(delta)
		return
	var euclid := Vector2(hero.cell - cell).length()
	var slash_cfg: Dictionary = _dancer_cfg.get("wide_slash", {})
	var lunge_cfg: Dictionary = _dancer_cfg.get("lunge", {})
	var bite_cfg: Dictionary = _dancer_cfg.get("bite", {})
	var cd_scale := 0.8 if _dancer_phase2 else 1.0

	# 1. Between attacks: glide swiftly along a smooth curved orbiting arc around the hero.
	if _dancer_next_strafe and float(_dancer_cd.get("strafe", 0.0)) <= 0.0 and euclid <= 5.5:
		if _start_dancer_strafe(cd_scale):
			_dancer_next_strafe = false
			return

	# 2. Predator Lunge: directional line telegraph -> blur across 3-5 walkable tiles -> pounce impact.
	var lunge_min := float(lunge_cfg.get("min_range", 2.2))
	var lunge_max := float(lunge_cfg.get("max_range", 5.5))
	if float(_dancer_cd.get("lunge", 0.0)) <= 0.0 and euclid >= lunge_min and euclid <= lunge_max:
		if _start_dancer_lunge(lunge_cfg, cd_scale):
			return

	# 3. Wide Sweeping AOE Claw Slash: crimson crescent telegraph -> huge double-arc slash + bleed DoT.
	var slash_r := float(slash_cfg.get("radius", 3.4))
	if float(_dancer_cd.get("wide_slash", 0.0)) <= 0.0 and euclid <= slash_r + 0.25:
		_start_dancer_wide_slash(slash_cfg, false, cd_scale)
		return

	# 4. Ravenous Bite: quick close-range snapping jaw strike -> normal bite damage + bleed (ZERO lifesteal!).
	var bite_r := float(bite_cfg.get("range", 1.6))
	if float(_dancer_cd.get("bite", 0.0)) <= 0.0 and dist >= 1 and euclid <= bite_r:
		_execute_dancer_bite(bite_cfg, cd_scale)
		return

	# 5. Opportunistic curved strafe-dash when circling at close-mid range.
	if float(_dancer_cd.get("strafe", 0.0)) <= 0.0 and euclid >= 1.4 and euclid <= 4.5:
		if _start_dancer_strafe(cd_scale):
			return

	# 6. Close-range fallback melee or ultra-fast pursuit.
	if dist >= 1 and euclid <= bite_r:
		mode = Mode.FIGHT
		work(0.45, _dancer_anim("lunge_bite"), hero.cell)
		_attack_left -= delta
		if _attack_left <= 0.0:
			_attack_left = float(def.get("swing_seconds", 1.9)) * cd_scale
			_attack()
			_dancer_next_strafe = true
	else:
		mode = Mode.CHASE
		_repath_left -= delta
		if _repath_left <= 0.0 or state != State.WALKING:
			_repath_left = 0.35
			_chase_step()


## Curved orbiting strafe-dash around `hero.cell` with fading crimson spirit-ribbon afterimages.
func _start_dancer_strafe(cd_scale: float) -> bool:
	if _world == null or hero == null:
		return false
	var orbit_r := float(_dancer_cfg.get("strafe_radius", 2.6))
	var rel := Vector2(cell - hero.cell)
	var base_ang := atan2(rel.y, rel.x) if rel.length_squared() > 0.01 else 0.0
	var dest := Vector2i(-999999, -999999)
	var ctrl_cell := Vector2.ZERO
	for side_try in 2:
		var dir_sign := _dancer_orbit_dir if side_try == 0 else -_dancer_orbit_dir
		for deg_try: float in [95.0, 75.0, 120.0, 55.0]:
			var target_ang := base_ang + deg_to_rad(deg_try) * float(dir_sign)
			var cand := hero.cell + Vector2i(roundi(cos(target_ang) * orbit_r), roundi(sin(target_ang) * orbit_r))
			if cand == cell or cand == hero.cell or not _world.is_walkable(cand):
				continue
			# Verify midpoint cell along the curved arc is clear too so she never clips through walls/pools.
			var mid_ang := base_ang + deg_to_rad(deg_try * 0.5) * float(dir_sign)
			var mid_r := orbit_r + 0.75
			var mid_f := Vector2(hero.cell) + Vector2(cos(mid_ang) * mid_r, sin(mid_ang) * mid_r)
			if not _world.is_walkable(Vector2i(roundi(mid_f.x), roundi(mid_f.y))):
				continue
			dest = cand
			ctrl_cell = mid_f
			_dancer_orbit_dir = -dir_sign
			break
		if dest.x > -900000:
			break
	if dest.x <= -900000:
		return false
	mode = Mode.FIGHT
	state = State.WALKING
	_path.clear()
	var base_dur := float(_dancer_cfg.get("strafe_duration", 0.72))
	var speed_mult := float(_dancer_cfg.get("phase2_speed_mult", 1.35)) if _dancer_phase2 else 1.0
	var dur := maxf(0.28, base_dur / speed_mult)
	var p0 := position
	var p1 := _cell_pos(dest)
	var ctrl_pos := _world.map_to_local(Vector2i(roundi(ctrl_cell.x), roundi(ctrl_cell.y)))
	_dancer_cd["strafe"] = float(_dancer_cfg.get("strafe_cooldown", 2.4)) * cd_scale
	_dancer_action = {
		"kind": "strafe",
		"t": 0.0,
		"total": dur,
		"p0": p0,
		"ctrl": ctrl_pos,
		"p1": p1,
		"dest_cell": dest,
		"afterimage_acc": 0.0,
		"last_pos": p0,
	}
	return true


## Wide Sweeping AOE Claw Slash telegraph (shortened when chained after a Phase 2 Lunge).
func _start_dancer_wide_slash(slash_cfg: Dictionary, is_combo: bool, cd_scale: float) -> void:
	mode = Mode.FIGHT
	_path.clear()
	var radius := float(slash_cfg.get("radius", 3.4))
	var telegraph := float(slash_cfg.get("combo_telegraph", 0.42)) if is_combo else float(slash_cfg.get("telegraph", 0.75)) * cd_scale
	telegraph = maxf(0.18, telegraph)
	var face_cell := hero.cell if (hero != null and _world != null) else cell
	work(telegraph, _dancer_anim("wide_slash"), face_cell)
	var fx: SpellFx = SpellFx.spawn(_world, "crimson_slash_telegraph", _cell_pos(cell), [radius, telegraph], Color("ff1e32"))
	_dancer_action = {
		"kind": "wide_slash_telegraph",
		"t": 0.0,
		"total": telegraph,
		"cfg": slash_cfg,
		"radius": radius,
		"center_cell": cell,
		"cd_scale": cd_scale,
		"fx": fx,
	}


## Predator Lunge: scans 3-5 walkable tiles toward the hero and launches a directional line telegraph.
func _start_dancer_lunge(lunge_cfg: Dictionary, cd_scale: float) -> bool:
	if _world == null or hero == null:
		return false
	var delta_v := Vector2(hero.cell - cell)
	var dist := delta_v.length()
	if dist < 1.5:
		return false
	var dir := delta_v / dist
	var max_steps := mini(5, maxi(2, roundi(dist)))
	var land_cell := cell
	for s in range(1, max_steps + 1):
		var c := cell + Vector2i(roundi(dir.x * float(s)), roundi(dir.y * float(s)))
		if c == hero.cell:
			break
		if not _world.is_walkable(c):
			break
		land_cell = c
	if land_cell == cell:
		return false
	mode = Mode.FIGHT
	_path.clear()
	var telegraph := maxf(0.20, float(lunge_cfg.get("telegraph", 0.55)) * cd_scale)
	work(telegraph, _dancer_anim("lunge_bite"), hero.cell)
	var fx: SpellFx = SpellFx.spawn(_world, "crimson_lunge_telegraph", _cell_pos(cell), [_cell_pos(land_cell), telegraph], Color("ff1e32"))
	_dancer_action = {
		"kind": "lunge_telegraph",
		"t": 0.0,
		"total": telegraph,
		"cfg": lunge_cfg,
		"dest_cell": land_cell,
		"cd_scale": cd_scale,
		"fx": fx,
	}
	return true


## Ravenous Bite: quick close-range snapping jaw strike -> normal bite damage + bleed DoT.
## STRICTLY ZERO LIFESTEAL: boss HP is never increased.
func _execute_dancer_bite(bite_cfg: Dictionary, cd_scale: float) -> void:
	mode = Mode.FIGHT
	_path.clear()
	work(0.45, _dancer_anim("lunge_bite"), hero.cell)
	_dancer_cd["bite"] = float(bite_cfg.get("cooldown", 3.6)) * cd_scale
	_dancer_next_strafe = true
	if hero == null or not is_instance_valid(hero) or not hero.can_be_attacked():
		return
	SpellFx.spawn(_world, "crimson_bite", hero.position, [position], Color("ff1e32"))
	var me := fighter()
	var raw := Combat.roll_damage(me["damage"], float(me["tactics"]), _rng) * float(bite_cfg.get("damage_mult", 1.35))
	if is_disarmed():
		raw *= DISARMED_DAMAGE
	hero.take_hit(self, raw)
	var dot_def: Dictionary = bite_cfg.get("dot", {})
	if not dot_def.is_empty() and hero != null and hero.can_be_attacked() and hero.has_method("apply_dot"):
		hero.apply_dot(float(dot_def.get("dps", 5.0)), float(dot_def.get("seconds", 4.0)), String(dot_def.get("kind", "bleed")), self)


func _step_dancer_action(delta: float) -> void:
	var kind_s := String(_dancer_action.get("kind", ""))
	_dancer_action["t"] = float(_dancer_action.get("t", 0.0)) + delta
	var t := float(_dancer_action["t"])
	var total := maxf(0.01, float(_dancer_action.get("total", 0.5)))
	var u := clampf(t / total, 0.0, 1.0)

	match kind_s:
		"strafe":
			var p0: Vector2 = _dancer_action["p0"]
			var ctrl: Vector2 = _dancer_action["ctrl"]
			var p1: Vector2 = _dancer_action["p1"]
			# Smooth ease-in-out quadratic Bezier orbiting curve around the hero.
			var e := u * u * (3.0 - 2.0 * u)
			var omt := 1.0 - e
			var new_pos := omt * omt * p0 + 2.0 * omt * e * ctrl + e * e * p1
			var move_v := new_pos - position
			if move_v.length_squared() > 0.25:
				_facing = HeroSprites.dir_for(move_v)
			position = new_pos
			state = State.WALKING
			_dancer_action["afterimage_acc"] = float(_dancer_action["afterimage_acc"]) + delta
			if float(_dancer_action["afterimage_acc"]) >= 0.085:
				_dancer_action["afterimage_acc"] = 0.0
				SpellFx.spawn(_world, "crimson_afterimage", position, [_dancer_action["last_pos"]], Color("ff1e32"))
				_dancer_action["last_pos"] = position
			if u >= 1.0:
				var dest: Vector2i = _dancer_action["dest_cell"]
				cell = dest
				position = _cell_pos(dest)
				cell_changed.emit(cell)
				_dancer_action.clear()
				state = State.RESTING
		"wide_slash_telegraph":
			if u < 1.0:
				if hero != null and _world != null:
					work(maxf(0.05, total - t), _dancer_anim("wide_slash"), hero.cell)
				return
			var act := _dancer_action
			_dancer_action = {}
			var fx: Variant = act.get("fx")
			if fx is Node and is_instance_valid(fx):
				(fx as Node).queue_free()
			var slash_cfg: Dictionary = act["cfg"]
			var radius := float(act["radius"])
			var center_cell: Vector2i = act["center_cell"]
			var cd_scale := float(act.get("cd_scale", 1.0))
			_dancer_cd["wide_slash"] = float(slash_cfg.get("cooldown", 5.5)) * cd_scale
			_dancer_next_strafe = true
			var ang := (hero.position - position).angle() if hero != null else 0.0
			SpellFx.spawn(_world, "crimson_wide_slash", _cell_pos(center_cell), [radius, ang], Color("ff1e32"))
			_apply_aoe_hit(slash_cfg, center_cell)
		"lunge_telegraph":
			if u < 1.0:
				if hero != null and _world != null:
					work(maxf(0.05, total - t), _dancer_anim("lunge_bite"), hero.cell)
				return
			var act := _dancer_action
			var fx: Variant = act.get("fx")
			if fx is Node and is_instance_valid(fx):
				(fx as Node).queue_free()
			var lunge_cfg: Dictionary = act["cfg"]
			var dest: Vector2i = act["dest_cell"]
			var dur := maxf(0.14, float(lunge_cfg.get("dash_duration", 0.28)) / (float(_dancer_cfg.get("phase2_speed_mult", 1.35)) if _dancer_phase2 else 1.0))
			_dancer_action = {
				"kind": "lunge_dash",
				"t": 0.0,
				"total": dur,
				"cfg": lunge_cfg,
				"p0": position,
				"p1": _cell_pos(dest),
				"dest_cell": dest,
				"cd_scale": float(act.get("cd_scale", 1.0)),
				"afterimage_acc": 0.0,
				"last_pos": position,
			}
			state = State.WALKING
		"lunge_dash":
			var p0: Vector2 = _dancer_action["p0"]
			var p1: Vector2 = _dancer_action["p1"]
			var e := 1.0 - pow(1.0 - u, 2.0)
			var new_pos := p0.lerp(p1, e)
			var move_v := new_pos - position
			if move_v.length_squared() > 0.25:
				_facing = HeroSprites.dir_for(move_v)
			position = new_pos
			state = State.WALKING
			_dancer_action["afterimage_acc"] = float(_dancer_action["afterimage_acc"]) + delta
			if float(_dancer_action["afterimage_acc"]) >= 0.055:
				_dancer_action["afterimage_acc"] = 0.0
				SpellFx.spawn(_world, "crimson_afterimage", position, [_dancer_action["last_pos"]], Color("ff1e32"))
				_dancer_action["last_pos"] = position
			if u >= 1.0:
				var act := _dancer_action
				_dancer_action = {}
				var dest: Vector2i = act["dest_cell"]
				var lunge_cfg: Dictionary = act["cfg"]
				var cd_scale := float(act.get("cd_scale", 1.0))
				cell = dest
				position = _cell_pos(dest)
				cell_changed.emit(cell)
				state = State.RESTING
				_dancer_cd["lunge"] = float(lunge_cfg.get("cooldown", 6.2)) * cd_scale
				var imp_r := float(lunge_cfg.get("impact_radius", 1.75))
				SpellFx.spawn(_world, "crimson_pounce", position, [imp_r], Color("ff1e32"))
				var hit_spec := {"radius": imp_r, "damage_mult": float(lunge_cfg.get("damage_mult", 1.45))}
				_apply_aoe_hit(hit_spec, dest)
				# Phase 2 Frenzy: chain Lunge -> immediate Wide Spin-Slash combo!
				if _dancer_phase2 and hero != null and hero.can_be_attacked():
					_start_dancer_wide_slash(_dancer_cfg.get("wide_slash", {}), true, cd_scale)
				else:
					_dancer_next_strafe = true


## Called when the hero (or anything) hits this monster.
func take_hit(attacker: Node2D, amount: int) -> void:
	if mode == Mode.DEAD:
		return
	hp -= amount
	_flash = 0.25
	queue_redraw()
	FloatingText.spawn(_world, position, str(amount), Color("ffd27a"))
	if hp <= 0.0:
		_die()
	elif is_timid():
		mode = Mode.FLEE  # run, never fight back
		_repath_left = 0.0
	elif mode == Mode.IDLE or mode == Mode.RETURN:
		mode = Mode.CHASE  # fight back
		_repath_left = 0.0


func _die() -> void:
	_clear_aoe_fx()
	mode = Mode.DEAD
	state = State.RESTING
	_path.clear()
	_dead_left = CORPSE_SECONDS
	if _sprite != null and _sprite.sprite_frames != null and _sprite.sprite_frames.has_animation("die_%s" % facing_name()):
		_sprite.play("die_%s" % facing_name())
	died.emit(self)
	queue_redraw()


## Gold and items this monster drops (rolled now).
func roll_loot() -> Dictionary:
	var loot: Dictionary = def.get("loot", {})
	var g: Array = loot.get("gold", [0, 0])
	var out := {"gold": _rng.randi_range(int(g[0]), int(g[1])), "items": {}}
	var items: Dictionary = loot.get("items", {})
	for id: String in items:
		if _rng.randf() < float(items[id]):
			out["items"][id] = 1
	return out


func _animate() -> void:
	if mode == Mode.DEAD:
		return  # let the death animation play out
	super._animate()


static func _chebyshev(a: Vector2i, b: Vector2i) -> int:
	return maxi(absi(a.x - b.x), absi(a.y - b.y))


## Y position (local pixels, negative = up) of the name label baseline above the feet.
func name_top_y() -> float:
	if def.has("name_height"):
		return -float(def["name_height"])
	return -HeroSprites.ANCHOR.y + 14.0


func _draw() -> void:
	if mode == Mode.DEAD:
		return
	draw_set_transform(Vector2(0, -lift()))  # (raised ground: the name and bar ride with the body)
	var font := ThemeDB.fallback_font
	var size := 13
	var w := font.get_string_size(display_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var top := name_top_y()  # above the head/back, not behind the body
	draw_string_outline(font, Vector2(-w / 2.0, top), display_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 3, Color(0, 0, 0, 0.8))
	draw_string(font, Vector2(-w / 2.0, top), display_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color("c8e0a0") if is_timid() else Color("ff6b5e"))
	if hp < max_hp:
		var bar := Rect2(-18, top + 4, 36, 4)
		draw_rect(bar, Color(0, 0, 0, 0.7))
		draw_rect(Rect2(bar.position, Vector2(bar.size.x * clampf(hp / max_hp, 0.0, 1.0), bar.size.y)), Color("d9483b"))
	if _flash > 0.0:
		draw_circle(Vector2(0, -30), 14, Color(1, 1, 1, 0.25 * _flash / 0.25))
