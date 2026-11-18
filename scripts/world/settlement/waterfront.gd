class_name SettlementWaterfront
extends RefCounted
## Where a SettlementLayout meets water: quays along the inner banks of a river, extra
## bridges where the quays and side streets reach the river, water gates through the sea wall
## onto the harbour strip, and quays with piers in the docks.

const K := SettlementLayout.Kind

var lay: SettlementLayout


func _init(layout: SettlementLayout) -> void:
	lay = layout


## Land cells' distance (4-connected) to the sea, up to `limit` (-1 beyond, or no sea).
func measure_sea_distance(limit: int) -> void:
	var n := lay.kind.size()
	var w := lay.size.x
	lay.sea_dist.resize(n)
	lay.sea_dist.fill(-1)
	var queue: Array[int] = []
	for i in n:
		if lay.sea[i] == 1:
			lay.sea_dist[i] = 0
			queue.append(i)
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		if lay._on_border(i) or lay.sea_dist[i] >= limit:
			continue
		for qi in [i - 1, i + 1, i - w, i + w]:
			if lay.sea_dist[qi] < 0 and lay.kind[qi] != K.WATER and lay.kind[qi] != K.ROCK:
				lay.sea_dist[qi] = lay.sea_dist[i] + 1
				queue.append(qi)


## Distance (4-connected, over land) to any water, up to `limit`; -1 beyond.
func water_distance(limit: int) -> PackedInt32Array:
	var n := lay.kind.size()
	var w := lay.size.x
	var out := PackedInt32Array()
	out.resize(n)
	out.fill(-1)
	var queue: Array[int] = []
	for i in n:
		if lay.kind[i] == K.WATER or lay.kind[i] == K.WATER_GATE:
			out[i] = 0
			queue.append(i)
	var head := 0
	while head < queue.size():
		var i := queue[head]
		head += 1
		if lay._on_border(i) or out[i] >= limit:
			continue
		for qi in [i - 1, i + 1, i - w, i + w]:
			if out[qi] < 0 and lay.kind[qi] != K.ROCK:
				out[qi] = out[i] + 1
				queue.append(qi)
	return out


## A quay along each inner bank of the river: a street two cells deep.
func river_quays() -> void:
	var w := lay.size.x
	var quay: Array[int] = []
	for i in lay.kind.size():
		if lay.kind[i] != K.GRASS or lay.inside[i] == 0 or lay._on_border(i):
			continue
		for o in [-1, 1, -w, w]:
			var qi: int = i + o
			if lay.kind[qi] == K.WATER and lay.sea[qi] == 0:
				quay.append(i)
				var back: int = i - o
				if lay.kind[back] == K.GRASS and lay.inside[back] == 1 and lay.height[back] == lay.height[i]:
					quay.append(back)
				break
	for i in quay:
		lay.kind[i] = K.SIDE
	if not quay.is_empty():
		lay.streets.append({"class": "quay", "cells": quay.size()})


## Footbridges and cart bridges across the river between the quays, spread out along it.
func side_bridges(rng: RandomNumberGenerator) -> void:
	var t := lay.tcfg
	var br := lay._vr("bridges", [2, 4])
	var want := rng.randi_range(br.x, br.y)
	var span := int(t.get("bridge_span", 12))
	var spacing := float(t.get("bridge_spacing", 22))
	var centres: Array[Vector2] = []
	# The main streets' bridges count.
	var seen := {}
	for i in lay.kind.size():
		if lay.kind[i] == K.BRIDGE and not seen.has(i):
			var sum := Vector2.ZERO
			var stack: Array[int] = [i]
			var cnt := 0
			seen[i] = true
			while not stack.is_empty():
				var j: int = stack.pop_back()
				sum += Vector2(lay.cell(j))
				cnt += 1
				for o in [-1, 1, -lay.size.x, lay.size.x]:
					var q: int = j + o
					if q >= 0 and q < lay.kind.size() and lay.kind[q] == K.BRIDGE and not seen.has(q):
						seen[q] = true
						stack.append(q)
			centres.append(sum / cnt)
	var cands: Array[Vector3i] = []  # x, y, facing
	for i in lay.kind.size():
		if lay.kind[i] != K.SIDE or lay.inside[i] == 0 or lay._on_border(i):
			continue
		var c := lay.cell(i)
		for f in 4:
			var q: Vector2i = c + SettlementLayout.DIRS[f]
			if lay.kind[lay.idx(q)] == K.WATER and lay.sea[lay.idx(q)] == 0:
				cands.append(Vector3i(c.x, c.y, f))
	for k in range(cands.size() - 1, 0, -1):  # a seeded shuffle
		var j := rng.randi_range(0, k)
		var tmp := cands[k]
		cands[k] = cands[j]
		cands[j] = tmp
	var placed := 0
	for cv in cands:
		if placed >= want:
			break
		var c := Vector2i(cv.x, cv.y)
		var dir: Vector2i = SettlementLayout.DIRS[cv.z]
		var lat := Vector2i(-dir.y, dir.x)
		if centres.any(func(p: Vector2) -> bool: return p.distance_to(Vector2(c)) < spacing):
			continue
		var lengths: Array[int] = []
		for lane in [Vector2i.ZERO, lat]:
			var s: Vector2i = c + lane
			if not lay.has(s) or not SettlementLayout.is_street_kind(lay.kind[lay.idx(s)]):
				lengths.append(-1)
				continue
			var tt := 1
			while tt <= span and lay.has(s + dir * tt) and lay.kind[lay.idx(s + dir * tt)] == K.WATER and lay.sea[lay.idx(s + dir * tt)] == 0:
				tt += 1
			var land: Vector2i = s + dir * tt
			if tt > span or not lay.has(land) or lay.inside[lay.idx(land)] == 0 and lay.kind[lay.idx(land)] == K.GRASS:
				lengths.append(-1)
				continue
			var lk := lay.kind[lay.idx(land)]
			if not (lk == K.GRASS or lk == K.SIDE or lk == K.MAIN) or absi(int(lay.height[lay.idx(land)]) - int(lay.height[lay.idx(s)])) > 1:
				lengths.append(-1)
				continue
			lengths.append(tt)
		if lengths[0] < 2 or lengths[0] != lengths[1]:
			continue
		var hh := lay.height[lay.idx(c)]
		for lane in [Vector2i.ZERO, lat]:
			for tt in range(1, lengths[0]):
				var q: Vector2i = c + lane + dir * tt
				lay.kind[lay.idx(q)] = K.BRIDGE
				lay.height[lay.idx(q)] = hh
			var land: Vector2i = c + lane + dir * lengths[0]
			if lay.kind[lay.idx(land)] == K.GRASS:
				lay.kind[lay.idx(land)] = K.SIDE
		centres.append(Vector2(c + dir * (lengths[0] / 2)))
		lay.streets.append({"class": "bridge", "a": c, "b": c + dir * lengths[0]})
		placed += 1


## Openings in the sea-facing runs of the town wall onto the harbour strip, each with a lane
## inward to the nearest street.
func sea_water_gates(rng: RandomNumberGenerator) -> void:
	if not lay.sea.has(1):
		return
	var wr := lay._vr("water_gates", [1, 3])
	var want := rng.randi_range(wr.x, wr.y)
	var spacing := float(lay.tcfg.get("water_gate_spacing", 20))
	var chosen: Array[Vector2i] = []
	for i in lay.kind.size():
		if chosen.size() >= want:
			break
		if lay.kind[i] != K.WALL or lay.wall_owner[i] != SettlementWalls.TOWN or lay._on_border(i):
			continue
		var c := lay.cell(i)
		for f in 4:
			var d: Vector2i = SettlementLayout.DIRS[f]
			if not _water_gate_ok(c, d) or chosen.any(func(p: Vector2i) -> bool: return Vector2(p).distance_to(Vector2(c)) < spacing):
				continue
			var lat := Vector2i(-d.y, d.x)
			var mate := c + lat
			if not _water_gate_ok(mate, d):
				mate = c - lat
				if not _water_gate_ok(mate, d):
					continue
			var members: Array[int] = [i, lay.idx(mate)]
			for m in members:
				lay.kind[m] = K.GATE
			# The harbour side: a short stretch of quay street out from the gate.
			for m in members:
				var o: Vector2i = lay.cell(m) - d
				if lay.kind[lay.idx(o)] == K.GRASS:
					lay.kind[lay.idx(o)] = K.SIDE
			_lane_inward(members, d)
			lay.gates.append({"cell": c, "cells": 2, "main": false, "members": members, "type": "water_gate"})
			chosen.append(c)
			break


## A wall cell with the city on the `d` side and the harbour strip on the other.
func _water_gate_ok(c: Vector2i, d: Vector2i) -> bool:
	if not lay.has(c) or lay.kind[lay.idx(c)] != K.WALL or lay.wall_owner[lay.idx(c)] != SettlementWalls.TOWN:
		return false
	var a := c + d
	var b := c - d
	if not lay.has(a) or not lay.has(b):
		return false
	var ai := lay.idx(a)
	var bi := lay.idx(b)
	return lay.inside[ai] == 1 and lay.kind[ai] == K.GRASS and lay.kind[bi] == K.GRASS and lay.inside[bi] == 0 \
		and lay.sea_dist[bi] >= 0 and lay.sea_dist[bi] <= 10 and lay.height[ai] == lay.height[c.y * lay.size.x + c.x]


func _lane_inward(members: Array[int], d: Vector2i) -> void:
	var w := lay.size.x
	var parent := {}
	var queue: Array[int] = []
	for m in members:
		var s := lay.idx(lay.cell(m) + d)
		parent[s] = -1
		queue.append(s)
	var head := 0
	var goal := -1
	while head < queue.size() and head < 4000 and goal < 0:
		var i := queue[head]
		head += 1
		if lay._on_border(i):
			continue
		for qi in [i - 1, i + 1, i - w, i + w]:
			if parent.has(qi) or members.has(qi):
				continue
			var k := lay.kind[qi]
			if (k == K.MAIN or k == K.SIDE or k == K.PLAZA) and absi(int(lay.height[qi]) - int(lay.height[i])) <= 1:
				goal = i
				break
			if k == K.GRASS and lay.inside[qi] == 1 and lay.height[qi] == lay.height[i]:
				parent[qi] = i
				queue.append(qi)
	if goal < 0:
		return
	var j := goal
	while j >= 0:
		lay.kind[j] = K.SIDE
		j = parent[j]
	for m in members:
		var s := lay.idx(lay.cell(m) + d)
		if lay.kind[s] == K.GRASS:
			lay.kind[s] = K.SIDE


## Street cells (side streets, quays) with water beside them.
func _shore_streets() -> Array[int]:
	var out: Array[int] = []
	var w := lay.size.x
	for i in lay.kind.size():
		if lay.kind[i] != K.SIDE or lay._on_border(i):
			continue
		for o in [-1, 1, -w, w]:
			if lay.kind[i + o] == K.WATER:
				out.append(i)
				break
	return out


## The docks wards: a quay two cells deep along the water, piers out into it.
func build_docks(rng: RandomNumberGenerator) -> void:
	var dcfg: Dictionary = lay.cfg.get("docks", {})
	var spacing := int(dcfg.get("pier_spacing", 9))
	var lr := lay._vr("pier_length", [4, 8], dcfg)
	for d in lay.districts:
		if d.type != "docks":
			continue
		var cells: PackedInt32Array = d._cells
		var quay: Array[int] = []
		for i in cells:
			if lay.kind[i] != K.GRASS:
				continue
			var c := lay.cell(i)
			for dir in SettlementLayout.DIRS:
				var q: Vector2i = c + dir
				if lay.has(q) and lay.kind[lay.idx(q)] == K.WATER:
					quay.append(i)
					var back: Vector2i = c - dir
					if lay.has(back) and lay.ward_of[lay.idx(back)] == lay.ward_of[i] and lay.kind[lay.idx(back)] == K.GRASS:
						quay.append(lay.idx(back))
					break
		for i in quay:
			lay.kind[i] = K.SIDE
		# Piers go out from the quay cells along the ward's waterfront (its own, or the river's).
		var ward_id: int = int(d.id) - 1
		var shore := {}
		for qi in _shore_streets():
			var c0 := lay.cell(qi)
			var near := false
			for dy in range(-3, 4):
				for dx in range(-3, 4):
					var q: Vector2i = c0 + Vector2i(dx, dy)
					if lay.has(q) and lay.ward_of[lay.idx(q)] == ward_id:
						near = true
						break
				if near:
					break
			if near:
				shore[qi] = true
		var starts: Array[Vector2i] = []
		var keys: Array = shore.keys()
		keys.sort()
		for i in keys:
			var c := lay.cell(i)
			for f in 4:
				var dir: Vector2i = SettlementLayout.DIRS[f]
				var lat := Vector2i(-dir.y, dir.x)
				if not lay.has(c + dir) or lay.kind[lay.idx(c + dir)] != K.WATER:
					continue
				if starts.any(func(s: Vector2i) -> bool: return Vector2(s).distance_to(Vector2(c)) < spacing):
					continue
				var length := rng.randi_range(lr.x, lr.y)
				while length >= 3:
					var ok := true
					for tt in range(1, length + 4):
						for side in [Vector2i.ZERO, lat]:
							var q: Vector2i = c + dir * tt + side
							if not lay.has(q) or lay.kind[lay.idx(q)] != K.WATER:
								ok = false
					if ok:
						break
					length -= 1
				if length < 3:
					continue
				for tt in range(1, length + 1):
					for side in [Vector2i.ZERO, lat]:
						var q: Vector2i = c + dir * tt + side
						lay.kind[lay.idx(q)] = K.DOCK
						lay.height[lay.idx(q)] = lay.height[i]
				var a := c + dir
				var b := c + dir * length + lat
				lay.docks.append({"rect": Rect2i(Vector2i(mini(a.x, b.x), mini(a.y, b.y)), Vector2i(absi(b.x - a.x) + 1, absi(b.y - a.y) + 1)), "facing": SettlementLayout.DIR_NAMES[f]})
				starts.append(c)
				break
