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


## Mine props: the smooth rail curve has no gaps, torches and timbers stand on back walls of mines only, caves have no track, cart or torch, stalagmite groups are rare, ore overlays are off.
func props() -> void:
	_check(not MineWalls.overlays_ready(), "no ore or crystal overlays are drawn on the wall (owner, 2026-12-03)")
	_check(MineProps.facing(Vector2i(0, 1)) == "a" and MineProps.facing(Vector2i(1, 0)) == "b" and MineProps.facing(Vector2i(0, -1)) == "", "sprite facings")
	# an L-shaped track: the curve is one polyline, each cell's piece overlaps the next, steps are small
	var track: Array[Vector2i] = []
	for i in 10:
		track.append(Vector2i(i, 0))
	for j in range(1, 10):
		track.append(Vector2i(9, j))
	var plan := MineProps.plan_track(track)
	var worst := 0.0
	var owners := {}  # absolute point (rounded) -> the cells whose pieces hold it
	for c: Vector2i in plan:
		var seg: PackedVector2Array = plan[c]["seg"]
		_check(seg.size() >= 2, "every rail piece has at least two points: %s" % c)
		for k in seg.size():
			var key := Vector2i(roundi((Vector2(c) + seg[k]).x * 1000.0), roundi((Vector2(c) + seg[k]).y * 1000.0))
			if not owners.has(key):
				owners[key] = {}
			(owners[key] as Dictionary)[c] = true
			if k > 0:
				worst = maxf(worst, seg[k].distance_to(seg[k - 1]))
	_check(worst < 0.2, "the rail curve's steps are small (largest %.3f cells)" % worst)
	var joined := 0
	for c: Vector2i in plan:
		var seg2: PackedVector2Array = plan[c]["seg"]
		for p: Vector2 in [seg2[0], seg2[seg2.size() - 1]]:
			var key2 := Vector2i(roundi((Vector2(c) + p).x * 1000.0), roundi((Vector2(c) + p).y * 1000.0))
			if (owners[key2] as Dictionary).size() > 1:
				joined += 1
	_check(joined >= 2 * (plan.size() - 1) - 2, "neighbouring rail pieces share their end points: no gaps through the turn (%d joins, %d cells)" % [joined, plan.size()])
	_check(plan.has(Vector2i(0, 0)) and plan.has(Vector2i(9, 9)), "the curve reaches both ends of the track")
	var sample := 0
	var groups := 0
	for x in 40:
		for y in 40:
			sample += 1
			if MineProps.stalagmite_variant(Vector2i(x, y)) < 3:
				groups += 1
	_check(float(groups) / float(sample) < 0.16, "stalagmite groups are rare (%d of %d)" % [groups, sample])
	var carts := 0
	for kind: String in ["mine", "cave"]:
		for sd in [3, 7, 11]:
			var lay := MineLayout.generate(sd, kind, 1, 3)
			var wanted: Array[Dictionary] = []
			PoiManager._mine_props(lay, wanted)
			var has_track := false
			for w: Dictionary in wanted:
				if w["kind"] in ["minecart", "rails", "timber", "wall_torch"]:
					has_track = true
					if w["kind"] == "minecart":
						carts += 1
			if kind == "cave":
				_check(not has_track, "a plain cave has no rails, cart, timber or torches (seed %d)" % sd)
	_check(carts > 0, "mines get a minecart on their track")
