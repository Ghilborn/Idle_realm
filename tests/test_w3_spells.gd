extends RefCounted
## The spells with a show of their own (S5-22, scripts/world3d/spells/): each is planned, lights its surroundings, ends and leaves no lamp behind;
## the list of spells, their effects and their colours fit together; nothing in the game offers a spell that is out for now.

const TWELVE := ["fireball", "lightning", "flamestroke", "frost_nova", "chain_lightning", "frost_wave", "poison", "heal", "cure", "mage_armour"]
var _t: SceneTree


func _init(runner: SceneTree) -> void:
	_t = runner


func cases() -> Array:
	return [
		["world3d: spells - every show lights up, ends and leaves no lamp", _shows_end],
		["world3d: spells - list, effects, colours and shaders fit together", _all_there],
		["world3d: spells - the retired ones are offered nowhere", _retired],
		["world3d: spells - a saved hero who knew a retired one", _old_hero],
		["world3d: spells - a show moves along when the view's middle shifts", _shifts],
	]


func _fx() -> Array:
	CombatFx.reload_cfg()
	var grid := LightGrid.new()
	var fx := CombatFx.new()
	fx.setup_standalone(grid, func(_p: Vector2) -> float: return 0.0, 5)
	return [fx, grid]


func _shows_end() -> void:
	var a := _fx()
	var fx: CombatFx = a[0]
	var grid: LightGrid = a[1]
	var foes: Array[Vector3] = [Vector3(4, 0, 0), Vector3(3, 0, 2)]
	var asks := {"lash": {"reach": 4.5, "arc": 140.0}, "frost_wave": {"reach": 7.0, "wide": 3.0, "speed": 9.0, "ice": 4.0}, "gas": {"stays": 5.0}, "bubble": {"life": 3.0}}
	for kind: String in CombatFx.SHOWS:
		var opts: Dictionary = {"foes": foes, "hand": Vector3(0.3, 1.3, 0.0)}.merged(asks.get(kind, {}))
		if kind == "charge":
			opts["look"] = CombatFx.cfg().charges.fireball
		var e := fx.spawn_show(kind, Vector3.ZERO, foes[0], opts)
		var lit := 0
		var secs := 0.0
		if kind == "glow":  # burns until it is told to go
			for i in 100:
				fx.step(0.1)
			_t.call("_check", fx.active_count() == 1 and grid.lamps().size() == 1, "the orb did not stay lit")
			e.show.call("end")
		while fx.active_count() > 0 and secs < 20.0:
			fx.step(0.05)
			secs += 0.05
			lit = maxi(lit, grid.lamps().size())
		_t.call("_check", fx.active_count() == 0, "%s never ends" % kind)
		_t.call("_check", lit > 0 or kind == "smoke_puff", "%s throws no light" % kind)
		_t.call("_check", grid.lamps().is_empty(), "%s leaves %d lamps" % [kind, grid.lamps().size()])
	# broken off halfway
	for kind: String in ["lash", "gas", "frost_wave", "glow"]:
		fx.spawn_show(kind, Vector3.ZERO, foes[0], {"foes": foes}.merged(asks.get(kind, {})))
	fx.step(0.3)
	fx.clear_effects()
	_t.call("_check", grid.lamps().is_empty() and fx.active_count() == 0, "lamps left after clearing")
	fx.free()
	grid.free()


func _all_there() -> void:
	CombatFx.reload_cfg()
	var ids: Array = []
	for s: Dictionary in Spells.defs():
		ids.append(String(s.id))
		var kind := String(s.get("fx", ""))
		_t.call("_check", CombatFx.SHOWS.has(kind) or CombatFx.SHOWN.has(kind), "%s has no 3D effect (%s)" % [s.id, kind])
		_t.call("_check", CombatFx.cfg().charges.has(s.id), "%s gathers nothing in the hand" % s.id)
	ids.sort()
	var want := TWELVE.duplicate()
	want.sort()
	_t.call("_check", ids == want, "the spells are %s" % [ids])
	for kind: String in CombatFx.SHOWS:
		var row: Dictionary = CombatFx.cfg().shows.get(kind, CombatFx.cfg().charges.fireball if kind == "charge" else {})
		for k: String in ["hot", "mid", "low", "smoke", "inner", "light"]:
			_t.call("_check", row.has(k), "%s lacks %s" % [kind, k])
	for t: String in SpellShow.TEX.values():
		_t.call("_check", ResourceLoader.exists("res://assets/world3d/fx/%s.png" % t), "%s.png is missing" % t)
	for f in DirAccess.get_files_at("res://shaders/world3d/spells/"):
		if f.ends_with(".gdshader"):
			_t.call("_check", not (load("res://shaders/world3d/spells/" + f) as Shader).get_shader_uniform_list().is_empty(), "%s does not compile" % f)


func _retired() -> void:
	var gone: Array = []
	for s: Dictionary in Spells.retired():
		gone.append(String(s.id))
	_t.call("_check", gone.size() == 5, "retired: %s" % [gone])
	for id: String in gone:
		_t.call("_check", Spells.spell(id).is_empty(), "%s can still be cast" % id)


## Saved before the list was cut: he loads, fights with what is left and sees no retired spell.
func _old_hero() -> void:
	var cw: Array = _t.call("_combat_world", 2525, Vector2i(150, 150), [], true)
	var hero: Hero = cw[1]
	hero.archetype = "mage"
	hero.equipment["offhand"] = "spellbook:apprentice_primer"
	hero.skills.values["magery"] = 100.0
	var saved: Dictionary = str_to_var(var_to_str(SaveGame._capture_hero(hero)))
	saved["known_spells"] = {"fireball": true, "greater_heal": true, "knock_back": true, "hex": true, "flame_wall": true, "lightning_bolt": true}
	saved["found_scrolls"] = {"greater_heal": true, "hex": true}
	SaveGame.restore_hero(hero, saved)
	hero.skills.values["magery"] = 100.0
	_t.call("_check", hero.known_spells.has("fireball"), "he forgot Fireball")
	_t.call("_check", Spells.choose(100.0, 100.0, 999.0, 400.0, 3, hero.known_spells) == "fireball", "he picks %s" % Spells.choose(100.0, 100.0, 999.0, 400.0, 3, hero.known_spells))
	hero.hp = hero.max_hp * 0.2
	_t.call("_check", hero._self_spell(100.0, 999.0, null) == "", "he heals himself with %s" % hero._self_spell(100.0, 999.0, null))
	hero.known_spells["heal"] = true
	_t.call("_check", hero._self_spell(100.0, 999.0, null) == "heal", "Heal takes Greater Heal's place")
	(cw[0] as WorldMap).queue_free()


func _shifts() -> void:
	var a := _fx()
	var fx: CombatFx = a[0]
	var e := fx.spawn_show("frost_wave", Vector3.ZERO, Vector3(7, 0, 0), {"reach": 7.0})
	fx.step(0.5)
	var was: Vector2 = (a[1] as LightGrid).lamps()[0].at
	fx.shift(Vector3(-32, 0, 16))
	fx.step(0.0)
	var now: Vector2 = (a[1] as LightGrid).lamps()[0].at
	_t.call("_check", e.show.from.is_equal_approx(Vector3(-32, 0, 16)) and (now - was).is_equal_approx(Vector2(-32, 16)), "the wave stayed behind: %s" % [now - was])
	fx.free()
	(a[1] as LightGrid).free()
