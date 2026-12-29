class_name RoomSets
extends RefCounted
## Rooms put together from sets (plans "sets", the owner, 29 December: no lost furniture in the middle of the floor). A set is what belongs together and
## stands in a line: a wall lined from end to end, tables one behind the other with their benches, a counter that is closed all round, low things
## along the front. InteriorLayout._compose_room calls it after the light and the stations, with what the plan of the room says:
##   {"op": "line", "side": "N" | "W", "tags": [...], "from": "far", "again": true, "most": n}   "" in the tags leaves a cell free
##   {"op": "grid", "tag", "bench" or "chair", "gap", "most", "way": "x" | "z"}      tables in straight rows; "in": [x0, y0, x1, y1] (0..1) keeps them to a part of the room
##   {"op": "counter"}                                             the counter's open end gets a turn and a gate
##   {"op": "edge", "tags": [...]}                                 along the two walls toward the viewer
##   {"op": "one", "tag", "at": [0..1, 0..1]}                      one thing at a place of the room
## Any of them may have "from_cells" and "to_cells": rooms of that size only.

const WALLS := {"N": 2, "W": 1}  # side -> the way its things look


static func compose(fl: InteriorLayout.Floor, ri: int, sets: Array, pieces_cfg: Dictionary, ctx: Dictionary) -> void:
	_bay_walls(fl, ri)
	for s: Dictionary in sets:
		var n: int = fl.rooms[ri].cells.size()
		if n < int(s.get("from_cells", 0)) or n > int(s.get("to_cells", 9999)):
			continue
		match String(s.op):
			"line": _line(fl, ri, s, pieces_cfg, ctx)
			"grid":
				var left := int(s.get("most", 99))
				if s.has("bench") or s.has("chair") or s.has("each"):  # (a large room holds more tables: one to so many cells)
					left = maxi(left, mini(n / int(s.get("each", 18)), 12))
				for k in 4:  # (a room round a corner has a block of them on each side)
					var n_ := _grid(fl, ri, s, pieces_cfg, ctx, left)
					left -= n_
					if n_ == 0 or left <= 0:
						break
			"counter": _close_counter(fl, ri, ctx)
			"edge": _edge(fl, ri, s, pieces_cfg, ctx)
			"one": _one(fl, ri, s, pieces_cfg, ctx)


## The back rows of the far walls that are not on the edge of the room's rectangle (a bay beside the main part), as InteriorLayout._mark_wall_rows
## marks the others.
static func _bay_walls(fl: InteriorLayout.Floor, ri: int) -> void:
	for cell: Vector2i in fl.rooms[ri].cells:
		for into: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
			var c := cell - into
			if c.x < 0 or c.y < 0 or cell == fl.entry:
				continue
			var i := c.y * fl.w + c.x
			if fl.room_of[i] != -1 or fl.wall_row[i] != -1 or fl.state[i] != InteriorLayout.FREE or fl.state[cell.y * fl.w + cell.x] == InteriorLayout.HOLE:
				continue
			var beside := false
			for q: Vector2i in [c + Vector2i(into.y, into.x), c - Vector2i(into.y, into.x), c - into]:
				beside = beside or q.x >= 0 and q.y >= 0 and q.x < fl.w and q.y < fl.h and fl.room_of[q.y * fl.w + q.x] >= 0
			if not beside:
				fl.wall_row[i] = ri


## Sets one piece down on exactly these cells. The back row of a thing at a wall may be the row nobody walks. {} when it cannot stand there.
static func stamp(fl: InteriorLayout.Floor, ri: int, tag: String, r: Rect2i, facing: int, pieces_cfg: Dictionary, ctx: Dictionary) -> Dictionary:
	var inside := false
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if x < 0 or y < 0 or x >= fl.w or y >= fl.h:
				return {}
			var i := y * fl.w + x
			if fl.state[i] != InteriorLayout.FREE or fl.room_of[i] != ri and not (fl.room_of[i] == -1 and fl.wall_row[i] == ri):
				return {}
			inside = inside or fl.room_of[i] == ri
	var rule: Dictionary = pieces_cfg.get(tag, {})
	var p := {"tag": tag, "room": ri, "blocks": bool(rule.get("blocks", true)), "role": String(rule.get("role", "")), "craft": String(rule.get("craft", "")), "gap": [], "front": [],
		"kids": 0, "seat_ends": bool(rule.get("seat_ends", false)), "pos": r.position, "size": r.size, "facing": facing}
	InteriorLayout._apply(fl, p)
	if p.blocks and inside and not InteriorLayout._quick_ok(fl, ri, p) and not InteriorLayout._room_ok(fl, ri):
		InteriorLayout._revert(fl, p)
		return {}
	p.id = ctx.next_piece
	ctx.next_piece += 1
	return p


## The cells of a far wall of the room, from the back corner on: those of the row nobody walks, or where that is missing nothing.
static func wall_cells(fl: InteriorLayout.Floor, ri: int, side: String) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var into: Vector2i = InteriorLayout.DIRS[WALLS[side]]
	for y in fl.h:
		for x in fl.w:
			var c := Vector2i(x, y)
			var i := y * fl.w + x
			if fl.wall_row[i] == ri and fl.room_of[i] == -1 and InteriorLayout._in_room(fl, ri, c + into):
				out.append(c)
			elif fl.room_of[i] == ri and not fl.rooms[ri].get("outer_only", false):  # (a wall between two rooms: its things stand on the floor before it)
				var b := c - into
				if b.x >= 0 and b.y >= 0 and fl.room_of[b.y * fl.w + b.x] >= 0 and fl.room_of[b.y * fl.w + b.x] != ri:
					out.append(c)
	out.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return (a.x < b.x or a.x == b.x and a.y < b.y) if side == "N" else (a.y < b.y or a.y == b.y and a.x < b.x))
	return out


static func _line(fl: InteriorLayout.Floor, ri: int, s: Dictionary, pieces_cfg: Dictionary, ctx: Dictionary) -> void:
	var side := String(s.side)
	var facing: int = WALLS[side]
	var cells := wall_cells(fl, ri, side)
	var far := String(s.get("from", "")) == "far"
	if far:
		cells.reverse()
	var tags: Array = s.tags
	var next := 0
	var left := int(s.get("most", 99))
	var skip := 0
	for c in cells:
		if skip > 0:
			skip -= 1
			continue
		if left <= 0 or next >= tags.size() and not s.get("again", false):
			return
		var tag := String(tags[next % tags.size()])
		if tag == "":
			next += 1
			continue
		for size: Array in pieces_cfg.get(tag, {}).get("sizes", [[1, 1]]):
			var big := Vector2i(int(size[0]), int(size[1])) if side == "N" else Vector2i(int(size[1]), int(size[0]))
			var at := c
			if far:
				at -= Vector2i(big.x - 1, 0) if side == "N" else Vector2i(0, big.y - 1)
			var one := stamp(fl, ri, tag, Rect2i(at, big), facing, pieces_cfg, ctx)
			if one.is_empty():
				continue
			skip = int(size[0]) - 1
			next += 1
			left -= 1
			break


## Tables of one kind in straight rows over the free floor, all turned the same way, as many as have a way round them.
static func _grid(fl: InteriorLayout.Floor, ri: int, s: Dictionary, pieces_cfg: Dictionary, ctx: Dictionary, most: int) -> int:
	var tag := String(s.tag)
	var bench := String(s.get("bench", ""))
	var chair := String(s.get("chair", ""))
	var side := 1 if bench != "" or chair != "" else 0
	var gap := int(s.get("gap", 1))
	var R: Rect2i = fl.rooms[ri].rect
	if s.has("in"):
		var a := Vector2(R.size) * Vector2(float(s["in"][0]), float(s["in"][1]))
		var b := Vector2(R.size) * Vector2(float(s["in"][2]), float(s["in"][3]))
		R = Rect2i(R.position + Vector2i(a.round()), Vector2i((b - a).round()))
	var best: Array[Vector2i] = []
	var best_size := Vector2i.ONE
	var top := 0.0
	for size: Array in pieces_cfg.get(tag, {}).get("sizes", [[1, 1]]):
		for along_x: bool in [true, false]:
			if s.has("way") and along_x != (String(s.way) == "x"):
				continue
			var big := Vector2i(int(size[0]), int(size[1])) if along_x else Vector2i(int(size[1]), int(size[0]))
			var over := Vector2i(0, side) if along_x else Vector2i(side, 0)  # (its benches)
			var step := big + over * 2 + Vector2i(gap, gap)
			for oy in step.y:
				for ox in step.x:
					var all: Array[Vector2i] = []
					var mid := Vector2.ZERO
					for y in range(R.position.y + oy, R.end.y, step.y):
						for x in range(R.position.x + ox, R.end.x, step.x):
							var r := Rect2i(x, y, big.x + over.x * 2, big.y + over.y * 2)
							if R.encloses(r) and _clear(fl, ri, r):
								all.append(Vector2i(x, y) + over)
								mid += Vector2(r.position) + Vector2(r.size) * 0.5
					if all.is_empty():
						continue
					var good := minf(all.size(), most) * float(big.x * big.y) - 0.12 * (mid / all.size()).distance_to(Vector2(R.position) + Vector2(R.size) * 0.5) - 0.01 * all.size()
					if good > top:
						top = good
						best = all
						best_size = big
	if best.size() > most:  # (those nearest to the middle)
		var heart := Vector2(R.position) + Vector2(R.size) * 0.5
		best.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return Vector2(a).distance_squared_to(heart) < Vector2(b).distance_squared_to(heart))
		best.resize(most)
	var long_x := best_size.x >= best_size.y
	var made := 0
	for at in best:
		var t := stamp(fl, ri, tag, Rect2i(at, best_size), (2 if long_x else 1) if not pieces_cfg.get(tag, {}).get("lengthwise", false) else (1 if long_x else 2), pieces_cfg, ctx)
		if t.is_empty():
			continue
		made += 1
		t.loose = true
		for k in [-1, 1]:
			var by := (Vector2i(0, best_size.y if k > 0 else -1) if long_x else Vector2i(best_size.x if k > 0 else -1, 0))
			var look := (0 if k > 0 else 2) if long_x else (3 if k > 0 else 1)
			if bench != "":
				var b := stamp(fl, ri, bench, Rect2i(at + by, Vector2i(best_size.x, 1) if long_x else Vector2i(1, best_size.y)), look, pieces_cfg, ctx)
				if not b.is_empty():
					b.loose = true
			elif chair != "":
				for n in maxi(best_size.x, best_size.y):
					var b := stamp(fl, ri, chair, Rect2i(at + by + (Vector2i(n, 0) if long_x else Vector2i(0, n)), Vector2i.ONE), look, pieces_cfg, ctx)
					if not b.is_empty():
						b.loose = true
	return made


## Free floor of the room, and a way of one cell round it (of this room or an open one beside it).
static func _clear(fl: InteriorLayout.Floor, ri: int, r: Rect2i) -> bool:
	if not InteriorLayout._fits(fl, ri, r):
		return false
	for c: Vector2i in InteriorLayout._ring(r):
		if c.x < 0 or c.y < 0 or c.x >= fl.w or c.y >= fl.h:
			return false
		var i := c.y * fl.w + c.x
		if fl.room_of[i] < 0 or fl.state[i] == InteriorLayout.BLOCK or fl.state[i] == InteriorLayout.HOLE:
			return false
	return true


## The end of the counter that is open: the counter turns there toward the wall, and a gate closes the way in behind it.
static func _close_counter(fl: InteriorLayout.Floor, ri: int, ctx: Dictionary) -> void:
	var p := InteriorLayout._piece_of(fl, ri, "counter")
	if p.is_empty():
		p = InteriorLayout._piece_of(fl, ri, "bar_counter")
	if p.is_empty() or (p.gap as Array).is_empty():
		return
	var on := Vector2i(1, 0) if p.facing % 2 == 0 else Vector2i(0, 1)
	var back: Vector2i = -InteriorLayout.DIRS[p.facing]
	var ends := [[p.pos - on, -1], [p.pos + (p.size as Vector2i) * on, 1]]
	for e: Array in ends:
		var c: Vector2i = e[0]
		var home := _open_room(fl, ri, c)
		if home < 0:
			continue  # (it runs up to the wall here)
		var k := (c + back).y * fl.w + (c + back).x
		if _open_room(fl, ri, c + back) != home or fl.state[k] == InteriorLayout.BLOCK or fl.state[k] == InteriorLayout.HOLE:
			continue
		var turn := stamp(fl, home, "counter_turn", Rect2i(c, Vector2i.ONE), p.facing, {}, ctx)
		if turn.is_empty():
			continue
		turn.flip = int(e[1]) < 0
		var was := fl.state[k]
		fl.state[k] = InteriorLayout.FREE
		var gate := stamp(fl, home, "counter_gate", Rect2i(c + back, Vector2i.ONE), p.facing, {"counter_gate": {"blocks": false}}, ctx)
		if gate.is_empty():
			fl.state[k] = was
		else:
			gate.flip = int(e[1]) < 0
			gate.loose = true


## The room of a cell that the floor of room ri runs on into without a wall between; -1 where there is a wall.
static func _open_room(fl: InteriorLayout.Floor, ri: int, c: Vector2i) -> int:
	if c.x < 0 or c.y < 0 or c.x >= fl.w or c.y >= fl.h:
		return -1
	var other: int = fl.room_of[c.y * fl.w + c.x]
	return other if other == ri or other >= 0 and fl.rooms[ri].get("outer_only", false) and fl.rooms[other].get("outer_only", false) else -1


static func _edge(fl: InteriorLayout.Floor, ri: int, s: Dictionary, pieces_cfg: Dictionary, ctx: Dictionary) -> void:
	var tags: Array = s.tags
	var next := 0
	for side: int in [2, 1]:  # (the wall toward the viewer on the left, then the one on the right)
		var way: Vector2i = InteriorLayout.DIRS[side]
		var on := Vector2i(1, 0) if side == 2 else Vector2i(0, 1)
		var cells: Array = (fl.rooms[ri].cells as Array).filter(func(c: Vector2i) -> bool: return (c + way).x >= fl.w or (c + way).y >= fl.h or fl.room_of[(c + way).y * fl.w + (c + way).x] == -1)
		cells.sort_custom(func(a: Vector2i, b: Vector2i) -> bool: return a.x + a.y * 100 < b.x + b.y * 100 if side == 2 else a.y + a.x * 100 < b.y + b.x * 100)
		var skip := {}
		for c: Vector2i in cells:
			if skip.has(c):
				continue
			if next >= tags.size():
				if not s.get("again", false):
					return
				next = 0
			var tag := String(tags[next])
			next += 1
			if tag == "":
				continue
			var size: Array = pieces_cfg.get(tag, {}).get("sizes", [[1, 1]])[0]
			var big := Vector2i(int(size[0]), 1) if side == 2 else Vector2i(1, int(size[0]))
			var one := stamp(fl, ri, tag, Rect2i(c, big), (side + 2) % 4 if String(pieces_cfg.get(tag, {}).get("role", "")) == "seat" else 2, pieces_cfg, ctx)
			if one.is_empty():
				next -= 1
				continue
			one.loose = true
			one["shift"] = Vector2(way) * float(s.get("tight", InteriorLayout.FRONT_TIGHT if String(one.role) != "seat" else 0.35))
			for k in int(size[0]):
				skip[c + on * k] = true


static func _one(fl: InteriorLayout.Floor, ri: int, s: Dictionary, pieces_cfg: Dictionary, ctx: Dictionary) -> void:
	var R: Rect2i = fl.rooms[ri].rect
	var at: Array = s.get("at", [0.5, 0.5])
	var aim := Vector2(R.position) + Vector2(R.size) * Vector2(float(at[0]), float(at[1]))
	for size: Array in pieces_cfg.get(String(s.tag), {}).get("sizes", [[1, 1]]):
		var spots: Array[Rect2i] = []
		for big: Vector2i in ([Vector2i(int(size[0]), int(size[1])), Vector2i(int(size[1]), int(size[0]))] if size[0] != size[1] else [Vector2i(int(size[0]), int(size[1]))]):
			for y in range(R.position.y, R.end.y):
				for x in range(R.position.x, R.end.x):
					if _clear(fl, ri, Rect2i(Vector2i(x, y), big)):
						spots.append(Rect2i(Vector2i(x, y), big))
		spots.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return Vector2(a.position).distance_squared_to(aim - Vector2(a.size) * 0.5) < Vector2(b.position).distance_squared_to(aim - Vector2(b.size) * 0.5))
		for r in spots.slice(0, 12):
			var one := stamp(fl, ri, String(s.tag), r, 2 if r.size.x >= r.size.y else 1, pieces_cfg, ctx)
			if not one.is_empty():
				one.loose = true
				return
