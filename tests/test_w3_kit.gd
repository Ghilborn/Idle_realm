extends RefCounted
## World rebuild: any building of the generator from kit pieces (KitHouse, KitLight). Run from tests/run_tests.gd; cases() is found by itself.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [
		["world3d: every building of a city has all its kit pieces", city.bind([7, 9, 12])],
		["world3d: one focal light in each room of a kit house", focal_lights],
		["world3d: houses with the same pieces share them", shared],
		["world3d: the kit's numbers are fresh", fresh_numbers],
	]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _town(seed_value: int) -> Array:
	return WorldCache.shared(seed_value, runner.get("_world_cfg")).town.buildings.filter(func(b: Dictionary) -> bool:
		return bool(b.get("placeholder", false)) and not bool(b.get("plot", false)))


## The tavern of the lab, and the stand-ins for furniture.
func every_id_has_a_model() -> void:
	for style: String in ["timber", "fieldstone"]:
		var b := KitHouse.sample("tavern", "S", Vector2i(40, 40), 5, style, Vector2i(18, 12))
		_check(KitHouse.style_of(b) == style, "no tavern in %s comes out (BuildingKit needs assets/rendered/kit4/*.json: setup.sh fetches them)" % style)
		_check(KitHouse.lacks(b).is_empty(), "%s: no model for %s" % [style, KitHouse.lacks(b)])
	for tag: String in KitHouse.MORE:
		for k: String in ["mesh", "one"]:
			var n: String = KitHouse.MORE[tag].get(k, "")
			_check(n == "" or ResourceLoader.exists(KitHouse.FILES % n), "no file for %s of %s" % [n, tag])
	for type: String in InteriorLayout._types if not InteriorLayout.rules().is_empty() else {}:
		for list: Variant in (InteriorLayout.type_def(type).get("furniture", {}) as Dictionary).values():
			for tag: String in list:
				_check(KitHouse.kit().furniture.has(tag) or KitHouse.MORE.has(tag), "%s of a %s would be a crate" % [tag, type])


## Every building whose style has pieces has all of them, in every view and upstairs. One in a style nobody has made yet says so and does
## not come out in another.
func city(seeds: Array) -> void:
	for s: int in seeds:
		var styles := {}
		for b: Dictionary in _town(s):
			var style := KitHouse.style_of(b)
			styles[style] = true
			var name_ := "world %d: %s %s #%d" % [s, style, b.type, b.sid]
			if KitHouse.has_style(style):
				var none := KitHouse.lacks(b)
				_check(none.is_empty(), "%s has no model for %s" % [name_, none.slice(0, 6)])
			else:
				_check(KitHouse.problem_of(b).contains(style), "%s: nothing tells that its style is missing" % name_)
		_check(styles.has("timber") and styles.has("fieldstone") and not styles.has(""), "world %d: styles %s" % [s, styles.keys()])
	# whole houses, both floors
	var n := 0
	for b: Dictionary in _town(7):
		if KitHouse.has_style(KitHouse.style_of(b)) and b.type in ["house", "bowyer", "brothel", "mages_guild"]:
			for inside in [false, true]:
				_check(KitHouse.problem_of(b, inside) == "", "%s: %s" % [b.type, KitHouse.problem_of(b, inside)])
			n += 1
	_check(n > 3, "only %d houses were put together" % n)
	KitHouse.forget()


func opens_like_a_set() -> void:
	var k := KitHouse.new()
	k.by_itself = false
	var b := KitHouse.sample("general_store", "S", Vector2i(100, 100), 3, "timber", Vector2i(8, 7))
	_check(k.setup(b), k.problem)
	_check(k.door() == Vector2i(104, 106) and k.inside() == Vector2i(104, 105) and k.outside() == Vector2i(104, 107), "door %s" % k.door())
	k.step(0.1)
	_check(k.gone("roof_0") == 0.0 and k.gone("in_floor") == 1.0 and k.triangles().open == 0, "closed: the roof shows and there is no room")
	# (its doors, its shadow, the sign that swings in the wind and up to four blocks of KitHouse.BLOCK, of which only those in the picture are drawn)
	var drawn := k.find_children("*", "MeshInstance3D", false, false).filter(func(m: MeshInstance3D) -> bool: return m != k._parts.get(KitHouse.RIM))
	_check(drawn.size() <= 9, "a closed house is %d meshes: %s" % [drawn.size(), drawn.map(func(m: MeshInstance3D) -> String: return m.name)])
	_check(k._parts.has(KitHouse.RIM) and not k._parts[KitHouse.RIM].visible, "the low walls show, or are missing, though nobody is behind the closed house")
	k.open("in")
	_check(k.busy(), "nothing moves")
	k.step(0.2)
	_check(k.gone("roof_0") > k.gone("roof_5"), "the roof does not go row by row")
	k.step(2.0)
	k.step(0.1)
	_check(k._dark.size() > 0 and not k._dark[0].visible and k._parts.front_wall.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "open, but the closed house throws the shadow")
	_check(not k.busy() and k.gone("roof_5") == 1.0 and k.gone("in_floor") == 0.0 and k.gone("stub") == 0.0, "open: the room does not show")
	_check(k.lights().size() >= 2 and k.triangles().open <= 40000, "%d lamps, %s triangles" % [k.lights().size(), k.triangles()])
	var solid: Dictionary = {}
	for f: Dictionary in k.floors()[0].furniture:
		if String(f.tag) in ["carpet"]:
			continue
		for y in f.size.y:
			for x in f.size.x:
				var c: Vector2i = f.cell + Vector2i(x, y)
				_check(not solid.has(c), "%s stands in %s at %s" % [f.tag, solid.get(c, ""), c])
				solid[c] = f.tag
	_check(k.inside() not in k.floors()[0].solid and k.outside() not in k.floors()[0].solid, "the way in is shut")
	k.open("closed")
	k.step(1.0)
	k.step(0.1)
	_check(k.triangles().open > 0 and k._dark.all(func(d: MeshInstance3D) -> bool: return d.visible) and (Quality3D.step >= KitHouse.FULL_SHADE or k._parts.roof_0.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF),
			"shut again, but its parts still throw their own shadows")
	_check(not k.busy() and k.gone("roof_5") == 0.0, "it does not close")
	k.step(KitHouse.DROP_AFTER + 1.0)
	k.step(0.1)
	_check(k.triangles().open == 0 and k.gone("roof_0") == 0.0, "the rooms stay for ever")
	k.free()
	KitHouse.forget()


## Six lamps a floor at most, one focal one in each room, the fire first, and no table burnt white.
func focal_lights() -> void:
	var fires := 0
	for b: Dictionary in _town(7):
		var lay := Interiors.layout_of(b)
		for f: Dictionary in lay.get("floors", []):
			var tops := {}
			for p: Dictionary in f.furniture:
				tops[p.id] = 0.8
			var lamps := KitLight.plan(f, b.rect.position, b.inside, tops, {})
			_check(lamps.size() <= KitLight.most_of(f), "%s: %d lamps" % [b.type, lamps.size()])
			var many := {}
			for l in lamps:
				many[l.room] = int(many.get(l.room, 0)) + int(l.focal)
				fires += int(l.by == "fire")
				_check(l.main == (l == lamps[0]), "%s: not one main lamp, and that first" % b.type)
			for r: Dictionary in f.rooms:
				_check(many.get(r.id, 0) == 1 or (f.rooms as Array).size() > KitLight.MOST, "%s: %s has %d focal lights" % [b.type, r.type, many.get(r.id, 0)])
				var burning: Array = f.furniture.filter(func(p: Dictionary) -> bool: return p.room == r.id and KitLight.FIRES.has(p.tag))
				var lit: Array = lamps.filter(func(l: Dictionary) -> bool: return l.room == r.id and l.focal)
				_check(burning.is_empty() or lit.is_empty() or lit[0].by == "fire", "%s: %s has a fire that does not light it" % [b.type, r.type])
			for p: Dictionary in f.furniture:
				if KitLight.STANDS.has(p.tag):
					var light := KitLight.sum_at(lamps, p.room, Vector2(p.cell - b.rect.position) + Vector2(p.size) * 0.5)
					_check(light <= KitLight.BLEACH + 0.01, "%s: a %s gets %.2f" % [b.type, p.tag, light])
	_check(fires > 2, "only %d fires in a city" % fires)


## Two houses with the same pieces on other lots are one set of meshes; a third is not.
func shared() -> void:
	var a := KitHouse.sample("house", "S", Vector2i(10, 10), 1, "timber")
	var made: Array = []
	for b: Dictionary in [a, a.merged({"rect": Rect2i(Vector2i(10, 10), Vector2i(7, 6)), "name": "again"}, true), KitHouse.sample("house", "E", Vector2i(60, 10), 2, "timber", Vector2i(8, 6))]:
		var k := KitHouse.new()
		k.by_itself = false
		_check(k.setup(b), k.problem)
		made.append(k)
	_check(made[0]._skin == made[1]._skin and made[0]._skin != made[2]._skin, "who shares with whom")
	_check(made[0]._skin.users == 2, "%d users" % made[0]._skin.users)
	# the plan alone decides: the same pieces seen from another corner give the same dice
	var full := BuildingKit.assemble(a, {"mode": "full"})
	var moved := full.map(func(p: Dictionary) -> Dictionary: return p.merged({"u": p.u + 31, "v": p.v - 12}, true))
	_check(KitHouse._dice(full, Vector2i(10, 10)) == KitHouse._dice(moved, Vector2i(41, -2)), "the lot changes the house")
	for k: KitHouse in made:
		k.free()
	# making a house writes nothing into the models it is made of
	var before := hash(KitHouse._book())
	KitHouse.forget()
	KitHouse.problem_of(a)
	KitHouse.problem_of(a, true)
	_check(hash(KitHouse._book()) == before, "the kit's models have changed")
	KitHouse.forget()


func fresh_numbers() -> void:
	_check(KitHouse.stale().is_empty(), "%d models are newer than data/world3d/kit/numbers.res: run `w3 godot --headless --script res://tools/world3d/kit_numbers.gd` (%s)" %
		[KitHouse.stale().size(), KitHouse.stale().slice(0, 4)])
