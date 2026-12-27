class_name JoinedRoof
extends "res://scripts/world/roof_plan.gd"
## The roofs of the 3D view: like RoofPlan's, but no small roof stands by itself against the end of the main one. An L-shaped house whose long part
## sticks out by two or three cells got a little gable there, its ridge beside the main gable's wall and joined to nothing (the owner, 2026-12-27: "some
## weird structure that doesn't make sense"). The main roof is turned instead: its ridge runs across the long part, and what sticks out is a lower wing
## whose ridge runs into its slope. Houses without such a piece keep the roof that they have. The old 2D view asks RoofPlan itself.

const PLAIN := preload("res://scripts/world/roof_plan.gd")


static func make(parts: Array[Rect2i], type: String, seed_value: int, door_side: String, c: Dictionary = {}) -> RefCounted:
	var plain: RefCounted = PLAIN.make(parts, type, seed_value, door_side, c)
	if lone(plain).is_empty():
		_cap_the_runs(plain)
		return plain
	var base := config(c)
	for sh: Dictionary in base["sheets"]:
		var p := new()
		p.cfg = base.duplicate(true)
		p.cfg["hmax"] = int(sh["hmax"])
		p.cfg["wall_m"] = int(sh["wall_m"])
		p.sheet = String(sh["name"])
		p.pitch = float(sh["pitch"])
		p._plan(parts, type, seed_value, door_side, "A" if plain.family == "B" or (plain.family == "D" and c.has("gabled")) else plain.family)  # (B: a hipped end, which a wing may meet; D: hipped wings)
		if p.supported and p.problems == 0:
			_cap_the_runs(p)
			return p
	return plain


## RoofPlan lays ridge tiles over a wing's own part only: here they go on to where the wing's ridge dies in the main slope.
static func _cap_the_runs(plan: RefCounted) -> void:
	for k: int in plan.prims.size():
		var own: Rect2i = plan.prims[k]["own"]
		var dom: Rect2i = plan.prims[k]["dom"]
		var along := int(plan.prims[k]["axis"])
		var line := (float(own.position[1 - along] + own.end[1 - along]) - 1.0) / 2.0
		for a in range(dom.position[along], dom.end[along]):
			var p := Vector2(a, line) if along == 0 else Vector2(line, a)
			var top: Array = plan.at(p.x, p.y)
			var mine: Array = plan._prim_at(k, p.x, p.y)
			var id := "r%s_cap" % "xy"[along]
			if (a < own.position[along] or a >= own.end[along]) and not mine.is_empty() and float(top[0]) < float(mine[0]) + 0.01 \
					and not plan.pieces.any(func(q: Dictionary) -> bool: return String(q.id).begins_with(id) and Vector2(q.u, -q.v).distance_to(p) < 0.1):
				plan._add(id, p.x, p.y, plan.top_of(k), 3, Vector2i(p.floor()))


## The roofs of a plan that stand by themselves: lower than the main one, and neither end of their ridge runs into another roof.
static func lone(plan: RefCounted) -> Array[int]:
	var out: Array[int] = []
	for k: int in plan.prims.size():
		if k != plan.dominant and not _runs_in(plan.cells, plan.prims[k]["own"], int(plan.prims[k]["axis"])):
			out.append(k)
	return out


static func _runs_in(footprint: Dictionary, r: Rect2i, axis: int) -> bool:
	for t in (r.size.y if axis == 0 else r.size.x):
		var ends: Array[Vector2i] = [Vector2i(r.position.x - 1, r.position.y + t), Vector2i(r.end.x, r.position.y + t)]
		if axis == 1:
			ends = [Vector2i(r.position.x + t, r.position.y - 1), Vector2i(r.position.x + t, r.end.y)]
		if footprint.has(ends[0]) or footprint.has(ends[1]):
			return true
	return false


## Every wing's ridge stands square to the main one, whichever way that one runs; the way in which all of them run into another roof is taken.
func _assign(parts: Array[Rect2i], dom_k: int, _door_side: String, hmax: int) -> Dictionary:
	var best := {}
	var d := parts[dom_k]
	for axis: int in ([0, 1] if d.size.x > d.size.y else [1, 0]):
		var top := float(d.size.y if axis == 0 else d.size.x) / 2.0
		var bad := 0 if top <= hmax + EPS else 1
		var out: Array[Dictionary] = []
		for k in parts.size():
			var r := parts[k]
			var most := minf(top, hmax)
			if k != dom_k:
				var half := float(r.size.x if axis == 0 else r.size.y) / 2.0
				most = maxf(1.0, most - 0.5)
				if half > most + EPS or not _runs_in(cells, r, 1 - axis):
					bad += 1
			out.append({"own": r, "dom": r, "axis": axis if k == dom_k else 1 - axis, "hmax": most, "hip_lo": false, "hip_hi": false, "hipend": false, "part": k})
		if best.is_empty() or bad < int(best.bad):
			best = {"prims": out, "bad": bad}
	return best
