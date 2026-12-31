extends RefCounted
## The spells with a show of their own (S5-22, scripts/world3d/spells/): each is planned, lights its surroundings, ends and leaves no lamp behind;
## the list of spells, their effects and their colours fit together.

const NEW := {"lightning": "strike", "chain_lightning": "chain", "poison": "gas", "heal": "heal", "cure": "cure", "frost_nova": "nova", "mage_armour": "bubble"}
var _t: SceneTree


func _init(runner: SceneTree) -> void:
	_t = runner


func cases() -> Array:
	return [
		["world3d: spells - every show lights up, ends and leaves no lamp", _shows_end],
		["world3d: spells - list, effects, colours and shaders fit together", _all_there],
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
	var asks := {"gas": {"stays": 5.0}, "bubble": {"life": 3.0}}
	for kind: String in CombatFx.SHOWS:
		var opts: Dictionary = {"foes": foes, "hand": Vector3(0.3, 1.3, 0.0)}.merged(asks.get(kind, {}))
		if kind == "charge":
			opts["look"] = CombatFx.cfg().charges.lightning
		var e := fx.spawn_show(kind, Vector3.ZERO, foes[0], opts)
		var lit := 0
		var secs := 0.0
		while fx.active_count() > 0 and secs < 20.0:
			fx.step(0.05)
			secs += 0.05
			lit = maxi(lit, grid.lamps().size())
		_t.call("_check", fx.active_count() == 0, "%s never ends" % kind)
		_t.call("_check", lit > 0, "%s throws no light" % kind)
		_t.call("_check", grid.lamps().is_empty(), "%s leaves %d lamps" % [kind, grid.lamps().size()])
	# broken off halfway
	for kind: String in ["gas", "chain", "strike", "nova"]:
		fx.spawn_show(kind, Vector3.ZERO, foes[0], {"foes": foes}.merged(asks.get(kind, {})))
	fx.step(0.3)
	fx.clear_effects()
	_t.call("_check", grid.lamps().is_empty() and fx.active_count() == 0, "lamps left after clearing")
	fx.free()
	grid.free()


func _all_there() -> void:
	CombatFx.reload_cfg()
	for s: Dictionary in Spells.defs():
		var kind := String(s.get("fx", ""))
		_t.call("_check", CombatFx.SHOWS.has(kind) or CombatFx.SHOWN.has(kind), "%s has no 3D effect (%s)" % [s.id, kind])
	for id: String in NEW:
		_t.call("_check", String(Spells.spell(id).fx) == NEW[id], "%s is shown as %s" % [id, Spells.spell(id).fx])
		_t.call("_check", CombatFx.gathers(id), "%s gathers nothing in the hand" % id)
	for kind: String in CombatFx.SHOWS:
		var row: Dictionary = CombatFx.cfg().shows.get(kind, CombatFx.cfg().charges.lightning if kind == "charge" else {})
		for k: String in ["hot", "mid", "low", "smoke", "inner", "light"]:
			_t.call("_check", row.has(k), "%s lacks %s" % [kind, k])
	for t: String in SpellShow.TEX.values():
		_t.call("_check", ResourceLoader.exists("res://assets/world3d/fx/%s.png" % t), "%s.png is missing" % t)
	for f in DirAccess.get_files_at("res://shaders/world3d/spells/"):
		if f.ends_with(".gdshader"):
			_t.call("_check", not (load("res://shaders/world3d/spells/" + f) as Shader).get_shader_uniform_list().is_empty(), "%s does not compile" % f)


func _shifts() -> void:
	var a := _fx()
	var fx: CombatFx = a[0]
	var e := fx.spawn_show("strike", Vector3.ZERO, Vector3(7, 0, 0), {})
	fx.step(0.2)
	var was: Vector2 = (a[1] as LightGrid).lamps()[0].at
	fx.shift(Vector3(-32, 0, 16))
	fx.step(0.0)
	var now: Vector2 = (a[1] as LightGrid).lamps()[0].at
	_t.call("_check", e.show.from.is_equal_approx(Vector3(-32, 0, 16)) and (now - was).is_equal_approx(Vector2(-32, 16)), "the bolt stayed behind: %s" % [now - was])
	fx.free()
	(a[1] as LightGrid).free()
