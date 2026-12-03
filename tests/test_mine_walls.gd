extends RefCounted
## Cave and mine walls (MineWalls). Run from tests/run_tests.gd, e.g.
##   _run("mine walls: ...", preload("res://tests/test_mine_walls.gd").new(self).states)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## F / L / T of the cells round a lone floor cell, and the dual-grid key and variant.
func states() -> void:
	var fc := {Vector2i(5, 5): true}
	_check(MineWalls.cell_state(fc, Vector2i(5, 5)) == MineWalls.F, "floor cell is F")
	_check(MineWalls.cell_state(fc, Vector2i(6, 5)) == MineWalls.L, "rock with floor at (-1,0) screen-up is a low rim")
	_check(MineWalls.cell_state(fc, Vector2i(5, 6)) == MineWalls.L, "rock with floor at (0,-1) is a low rim")
	_check(MineWalls.cell_state(fc, Vector2i(6, 6)) == MineWalls.L, "rock with floor at (-1,-1) is a low rim")
	_check(MineWalls.cell_state(fc, Vector2i(7, 6)) == MineWalls.L, "rock with floor at (-2,-1) is a low rim")
	_check(MineWalls.cell_state(fc, Vector2i(4, 5)) == MineWalls.T, "rock screen-up of the floor (floor at +1,0) is a tall wall")
	_check(MineWalls.cell_state(fc, Vector2i(4, 4)) == MineWalls.T, "rock at (-1,-1) of the floor is a tall wall")
	_check(MineWalls.cell_state(fc, Vector2i(8, 7)) == MineWalls.T, "far rock is T")
	# key = a + 3b + 9c + 27d for (x,y) (x+1,y) (x,y+1) (x+1,y+1)
	var k := MineWalls.key_at(fc, Vector2i(4, 4))  # cells (4,4)=T (5,4)=T (4,5)=T (5,5)=F
	_check(k == 2 + 3 * 2 + 9 * 2 + 27 * 0, "key of a corner with one floor cell: %d" % k)
	_check(MineWalls.key_has_wall(k), "that key has floor and rock")
	_check(not MineWalls.key_has_wall(0), "all floor: no wall piece")
	_check(not MineWalls.key_has_wall(80), "all tall rock: no wall piece (black)")
	_check(MineWalls.variant_of(Vector2i(7, -3)) == Vector2i(1, 1), "variant is the corner mod 2")
	_check(MineWalls.variant_of(Vector2i(-4, 10)) == Vector2i(0, 0), "variant of even corners")


## Every key that occurs in generated levels is in the data file, and (once rendered) every one has all its pieces.
func keys_covered() -> void:
	var listed := {}
	for k in MineWalls.config().get("keys", []):
		listed[int(k)] = true
	_check(not listed.is_empty(), "data/mine_walls.json lists the keys")
	var idx := MineWalls.index()
	for kind: String in ["mine", "cave"]:
		for sd in range(1, 9):
			for lvl in range(1, 4):
				var lay := MineLayout.generate(sd, kind, lvl, 3)
				var fc: Dictionary = lay["floor_cells"]
				for c: Vector2i in fc:
					for dy in range(-2, 2):
						for dx in range(-2, 2):
							var cc := c + Vector2i(dx, dy)
							var key := MineWalls.key_at(fc, cc)
							if not MineWalls.key_has_wall(key):
								continue
							if not listed.has(key):
								_check(false, "%s s%d L%d: key %d at %s is not in data/mine_walls.json (run tools/mine_wall_keys.gd --write)" % [kind, sd, lvl, key, cc])
								return
							if not idx.is_empty() and not (idx["pieces"] as Dictionary).has(MineWalls.piece_name(key, MineWalls.variant_of(cc))):
								_check(false, "key %d variant %s is missing from the wall sheet" % [key, MineWalls.variant_of(cc)])
								return
	_check(true, "keys covered")


## Buttress spots: deterministic, on tall back-wall feet facing floor, never at portals, the track, timbers, torches, ore or crystals, never adjacent along a wall.
func buttresses() -> void:
	var pool: int = (MineWalls.buttress_index().get("pieces", {}) as Dictionary).size()
	_check(pool > 0, "the buttress sheet is rendered (assets/rendered/mine/mine_buttress.json)")
	if pool == 0:
		return
	var total := 0
	for kind: String in ["mine", "cave"]:
		for sd in [3, 7, 11]:
			for lvl in range(1, 4):
				var lay := MineLayout.generate(sd, kind, lvl, 3)
				lay["region"] = Vector2i(sd, 5)
				lay["level"] = lvl
				var fc: Dictionary = lay["floor_cells"]
				var rect := Rect2i(Vector2i.ZERO, lay["size"] as Vector2i)
				var a := MineWalls.buttress_spots(lay, rect)
				var b := MineWalls.buttress_spots(lay, rect)
				_check(a == b, "%s s%d L%d: buttress spots are deterministic" % [kind, sd, lvl])
				# the same spots when asked chunk by chunk
				var parts: Array[Dictionary] = []
				for cy in range(0, rect.size.y, 16):
					for cx in range(0, rect.size.x, 16):
						parts.append_array(MineWalls.buttress_spots(lay, Rect2i(cx, cy, 16, 16).intersection(rect)))
				_check(parts.size() == a.size(), "%s s%d L%d: spots do not depend on how the level is cut into chunks (%d vs %d)" % [kind, sd, lvl, parts.size(), a.size()])
				var blocked := MineWalls._buttress_blocked(lay)
				var seen := {}
				for sp in a:
					total += 1
					var r: Vector2i = sp["rock"]
					var f: Vector2i = sp["floor"]
					_check(not fc.has(r) and MineWalls.cell_state(fc, r) == MineWalls.T, "a buttress stands on tall rock, never on a rim or floor: %s" % r)
					_check(fc.has(f) and f == r + (sp["dir"] as Vector2i), "the rib faces a floor cell: %s" % r)
					_check(not blocked.has(f) and not blocked.has(r), "no buttress near a portal, the track, timbers, torches or ore: %s" % r)
					_check(int(sp["variant"]) >= 0 and int(sp["variant"]) < pool, "variant inside the pool")
					seen[[r, sp["dir"]]] = true
				for sp in a:
					var along := Vector2i(1, 0) if (sp["dir"] as Vector2i).y == 1 else Vector2i(0, 1)
					_check(not seen.has([(sp["rock"] as Vector2i) + along, sp["dir"]]), "two ribs are never side by side: %s" % sp["rock"])
	_check(total > 0, "some buttresses stand in the test levels")
