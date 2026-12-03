extends RefCounted
## Caves and mines (MineLayout in game): tunnels, no stairs. Run from tests/run_tests.gd, e.g.
##   _run("mines: ...", preload("res://tests/test_mines.gd").new(self).layout_rules)

const SEEDS := [3, 7, 11, 23, 41, 90]

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _floor_near_wall(fc: Dictionary, c: Vector2i, r: int) -> bool:
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			if not fc.has(c + Vector2i(dx, dy)):
				return true
	return false


## The rules of the layouts themselves, over several seeds, kinds and levels.
func layout_rules() -> void:
	for kind: String in ["mine", "cave"]:
		for sd: int in SEEDS:
			for lvl in range(1, 4):
				var lay := MineLayout.generate(sd, kind, lvl, 3)
				var tag := "%s s%d L%d" % [kind, sd, lvl]
				var fc: Dictionary = lay["floor_cells"]
				_check(int(lay["violations"]) == 0 and int(MineLayout.check(lay)["total"]) == 0, "%s: shape rules or connection broken" % tag)
				# the entry opens into a back wall (screen-up: -x or -y), the decline too
				var up: Vector2i = lay["up"]
				var ed: Vector2i = lay["entry_dir"]
				_check(ed == Vector2i(1, 0) or ed == Vector2i(0, 1), "%s: the entry is walked into toward +x or +y (back wall behind it): %s" % [tag, ed])
				_check(not fc.has(up - ed) and fc.has(up), "%s: rock behind the entry cell" % tag)
				if lay.has("down"):
					var down: Vector2i = lay["down"]
					var dd: Vector2i = lay["decline_dir"]
					_check(dd == Vector2i(-1, 0) or dd == Vector2i(0, -1), "%s: the decline runs toward -x or -y (back wall): %s" % [tag, dd])
					_check(fc.has(down) and not fc.has(down + dd), "%s: rock at the end of the decline" % tag)
					_check(lay["decline_cells"].size() >= 4, "%s: the decline is a tunnel" % tag)
				else:
					_check(lvl == 3, "%s: only the last level lacks a decline" % tag)
				# smelter on level 1 only; a fire may be on any level of a mine
				_check(lay.has("smelter") == (kind == "mine" and lvl == 1), "%s: smelter only in a mine's first level" % tag)
				# supports and lamps stand on floor against the rock, never mid-floor
				for t: Dictionary in lay["timbers"]:
					var tc: Vector2i = t["cell"]
					_check(fc.has(tc) and not fc.has(tc + (t["dir"] as Vector2i)), "%s: timber at %s is not against a wall" % [tag, tc])
				_check(not lay.has("campfire"), "%s: no campfire" % tag)
				_check(kind == "mine" or lay["torches"].is_empty(), "%s: torches in mines only" % tag)
				for t: Dictionary in lay["torches"]:
					var tc: Vector2i = t["cell"]
					_check(not fc.has(tc) and fc.has(tc + (t["face"] as Vector2i)), "%s: torch at %s is not fixed to a rock face" % [tag, tc])
				for c: Vector2i in lay["crystals"]:
					_check(not fc.has(c), "%s: crystal on the floor at %s" % [tag, c])
				var grouped := {}
				for grp: Array in lay["pillar_groups"]:
					_check(grp.size() >= 2 and grp.size() <= 4, "%s: a stalagmite group of %d" % [tag, grp.size()])
					for c: Vector2i in grp:
						grouped[c] = true
						_check(not (lay["track"] as Array).has(c), "%s: grouped stalagmite on the track" % tag)
				# pillars: within two cells of a wall, never on the way through
				var track := {}
				for c: Vector2i in lay["track"]:
					track[c] = true
				for c: Vector2i in lay["pillars"]:
					_check(fc.has(c) and (grouped.has(c) or _floor_near_wall(fc, c, 2)) and not track.has(c), "%s: pillar at %s is mid-floor or on the track" % [tag, c])
				# ore only in wall cells
				for c: Vector2i in lay["ores"]:
					_check(not fc.has(c), "%s: ore on a floor cell %s" % [tag, c])
				# no stairs of any kind
				_check(not lay.has("stairs") and not lay.has("stairs_up"), "%s: no stairs" % tag)
	# the same seed gives the same level
	var a := MineLayout.generate(7, "mine", 2, 3)
	var b := MineLayout.generate(7, "mine", 2, 3)
	_check(a["up"] == b["up"] and a["down"] == b["down"] and (a["floor_cells"] as Dictionary).size() == (b["floor_cells"] as Dictionary).size() and a["ores"] == b["ores"] and a["pillars"] == b["pillars"], "a mine level is repeatable")


## In game: the dungeons of the world use the layouts, with tunnels where the stairs were.
func in_game() -> void:
	var g := WorldCache.shared(1618, runner.get("_world_cfg"))
	var found := {}
	for p: Dictionary in runner.call("_pois_around", g, 2400):
		var d: Dictionary = p.get("dungeon", {})
		if not d.is_empty() and Dungeons.uses_mine_layout(String(d["type"])) and not found.has(d["type"]):
			found[d["type"]] = p
	_check(found.has("cave") and found.has("mine"), "a cave and a mine near the start")
	for t: String in found:
		var p: Dictionary = found[t]
		var d: Dictionary = p["dungeon"]
		var levels := int(d["levels"])
		for lvl in range(1, levels + 1):
			var lay := g.dungeons.level(p["id"], lvl)
			var tag := "%s L%d" % [d["name"], lvl]
			_check(bool(lay.get("organic", false)), "%s uses MineLayout" % tag)
			if lay.is_empty():
				continue
			var fc: Dictionary = lay["floor_cells"]
			_check(fc.has(lay["up"]) and g.is_walkable(lay["up"]), "%s: the way in is open floor" % tag)
			# connected: every cavern centre can be walked to from the way in
			for cv: Dictionary in lay["caverns"]:
				_check(not GridPathfinder.find_path(g, lay["up"], cv["center"], 200).is_empty() or lay["up"] == cv["center"], "%s: a cavern can't be reached" % tag)
			if lay.has("down"):
				_check(not GridPathfinder.find_path(g, lay["up"], lay["down"], 200).is_empty(), "%s: no walk to the decline" % tag)
			_check(lay.has("smelter") == (t == "mine" and lvl == 1), "%s: smelter only on level 1 of a mine" % tag)
			_check(not (lay.get("npc_specs", []) as Array).is_empty() or lvl > 0, "%s: miners" % tag)
			# no stair props or tiles
			var wanted: Array[Dictionary] = []
			PoiManager._mine_props(lay, wanted)
			for w: Dictionary in wanted:
				_check(not String(w["kind"]).begins_with("stairs"), "%s: a %s prop" % [tag, w["kind"]])
			_check(wanted[0]["kind"] == ("tunnel_mouth" if lvl == 1 else "decline"), "%s: the way up is a tunnel" % tag)
			# no ore on the floor; ore is rock and mineable
			for c: Vector2i in lay["ores"]:
				_check(not fc.has(c) and g.tile_at(c) == WorldGenerator.Tile.ROCK, "%s: ore %s sits in the wall" % [tag, c])
			# miners and chests on open floor
			for sp: Dictionary in lay["npc_specs"]:
				_check(fc.has(sp["home"]), "%s: a miner stands on floor" % tag)
			for ch: Dictionary in lay["chests"]:
				_check(fc.has(ch["cell"]) and not (lay["blocking_cells"] as Dictionary).has(ch["cell"]), "%s: a chest on open floor" % tag)
		# the portals: surface -> level 1 `up`; down -> next `up`; back
		var first := g.dungeons.level(p["id"], 1)
		var via := g.dungeons.next_portal(d["entrance"], first["up"] if levels == 1 else g.dungeons.level(p["id"], levels)["up"])
		_check(not via.is_empty() and via["portal"] == d["entrance"] and via["arrive"] == first["arrive"], "%s: the entrance leads into the tunnel mouth" % d["name"])
		var out := g.dungeons.next_portal(first["up"], d["entrance"])
		_check(not out.is_empty() and out["portal"] == first["up"] and out["arrive"] == d["entrance"], "%s: the mouth leads out" % d["name"])
		if levels >= 2:
			var l2 := g.dungeons.level(p["id"], 2)
			var dn := g.dungeons.next_portal(first["up"], l2["up"])
			_check(dn.get("portal", Vector2i.ZERO) == first["down"] and dn.get("arrive", Vector2i.ZERO) == l2["arrive"], "%s: the decline leads to level 2's tunnel bottom" % d["name"])
			var back := g.dungeons.next_portal(l2["up"], first["up"])
			_check(back.get("portal", Vector2i.ZERO) == l2["up"] and back.get("arrive", Vector2i.ZERO) == first["arrive_down"], "%s: and back up" % d["name"])


## An old save puts the hero in a cell that is rock in the new cave: he is moved to the level's way in.
func old_save_relocates() -> void:
	var g := WorldCache.shared(1618, runner.get("_world_cfg"))
	for p: Dictionary in runner.call("_pois_around", g, 2400):
		var d: Dictionary = p.get("dungeon", {})
		if d.is_empty() or not Dungeons.uses_mine_layout(String(d["type"])):
			continue
		var lay := g.dungeons.level(p["id"], 1)
		var rock := Vector2i.ZERO  # a rock cell inside this level, near the way in
		for dy in range(-8, 9):
			for dx in range(-8, 9):
				var c: Vector2i = (lay["up"] as Vector2i) + Vector2i(dx, dy)
				if rock == Vector2i.ZERO and Dungeons.locate(c)["level"] == 1 and Dungeons.locate(c)["region"] == p["id"] and not (lay["floor_cells"] as Dictionary).has(c) and not (lay["ores"] as Dictionary).has(c):
					rock = c
		_check(not (lay["floor_cells"] as Dictionary).has(rock), "a rock cell behind the way in")
		_check(g.dungeons.safe_cell(rock) == lay["up"], "a hero saved in rock is moved to the way in")
		var open_cell: Vector2i = (lay["up"] as Vector2i) + (lay["entry_dir"] as Vector2i)
		_check(g.dungeons.safe_cell(open_cell) == open_cell, "a hero on floor stays")
		_check(g.dungeons.safe_cell(Vector2i(10, 10)) == Vector2i(10, 10), "outside is left alone")
		return
	_check(false, "no cave or mine found")


## `--start=mine`: the hero starts at the way in and explores for a while; it does not walk straight out again.
func start_stays() -> void:
	var g := WorldCache.shared(7, runner.get("_world_cfg"))
	var target := {}
	for p: Dictionary in runner.call("_pois_around", g, 2400):
		var d: Dictionary = p.get("dungeon", {})
		if not d.is_empty() and String(d["type"]) == "mine":
			target = p
			break
	_check(not target.is_empty(), "a mine near the start")
	if target.is_empty():
		return
	var first := g.dungeons.level(target["id"], 1)
	var cw: Array = runner.call("_combat_world", 7, g.dungeons.start_cell(target["id"], 1), [], false)
	var world: WorldMap = cw[0]
	var hero: Hero = cw[1]
	_check(hero.in_dungeon() and hero.cell != first["up"], "the hero starts a cell or two inside the mouth, not on it")
	var left_at := -1.0
	var t := 0.0
	for i in 150:  # 15 s
		hero.fatigue = 0.0
		hero.step(0.1)
		t += 0.1
		if not hero.in_dungeon() and left_at < 0.0:
			left_at = t
	_check(left_at < 0.0 or left_at > 8.0, "the hero left the mine after %.1f s" % left_at)
	world.free()
