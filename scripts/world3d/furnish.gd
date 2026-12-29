class_name Furnish
extends RefCounted
## The small things that make a room look lived in: a rug under the table, bunches of herbs and tools on the walls, what stands on the mantel and
## lies on the floor, and how rich the household is. Only the picture shows them; the game knows of none (what stands in a room for the game:
## InteriorLayout._compose_room). They come from the "clutter" of the type's file in data/world3d/furnish/, so only new worlds have them
## (layout version 9 on), and always the same ones in the same house:
##   "rug": {room type: share of the houses that have one}; "walls": {room type: [model or "" for a bare place, ...]}; "floor": {room type: share};
##   "dressing": {dressing of dress.json: how often}.

const RUG := "carpet"
const RUG_SIZE := Vector2(2.78, 1.90)
const MANTEL := 1.77  # the height of the board over the hearth
const WAYS := {"S": Vector2(0, 1), "E": Vector2(1, 0), "N": Vector2(0, -1), "W": Vector2(-1, 0)}


static func clutter(type: String, way := "") -> Dictionary:
	return InteriorLayout.furnish_plan(type, way).get("clutter", {})


static func _dice(b: Dictionary, what: String) -> float:
	return float(posmod(hash([(b.rect as Rect2i).position, what]), 1000)) / 1000.0


## What the household can afford.
static func dressing(b: Dictionary) -> String:
	if String(b.get("dress", "")) != "":  # (the town says: data/world3d/placement.json)
		return b.dress
	var all: Dictionary = clutter(String(b.get("type", ""))).get("dressing", {})
	var sum := 0.0
	for k: String in all:
		sum += float(all[k])
	var pick := _dice(b, "dressing") * sum
	for k: String in all:
		pick -= float(all[k])
		if pick < 0.0:
			return k
	return "common"


## What hangs on the free walls: kind of room ("house/kitchen") -> models, in turn.
static func walls(type: String) -> Dictionary:
	var out := {}
	var all: Dictionary = clutter(type).get("walls", {})
	for room: String in all:
		out["%s/%s" % [type, room]] = {"mesh": all[room]}
	return out


## The same wall by wall: kind of room -> {"N": [...], "W": [...]} (KitHouse._hang_sides).
static func on_sides(type: String, way := "") -> Dictionary:
	var out := {}
	var all: Dictionary = clutter(type, way).get("sides", {})
	for room: String in all:
		out["%s/%s" % [type, room]] = all[room]
	return out


## Rugs of one floor: [{at: middle, big: Vector2, turn: degrees}]. One lies under the table before the light, as large as the room leaves it.
static func _runner(out: Array[Dictionary], p: Dictionary, cells: Dictionary, corner: Vector2i) -> void:
	var way: Vector2 = WAYS[p.facing]
	var from := Vector2(p.cell - corner) + Vector2(p.size) * 0.5 + way * absf(Vector2(p.size).dot(way)) * 0.5
	var length := 0
	while length < 11 and cells.has(corner + Vector2i((from + way * (length + 0.5)).floor())):
		length += 1
	var n := roundi((length - 0.6) / 2.6)
	for k in n:
		out.append({"at": from + way * (0.3 + (k + 0.5) * (length - 0.6) / n), "big": Vector2((length - 0.6) / n * 1.1, 1.5) if way.y == 0.0 else Vector2(1.5, (length - 0.6) / n * 1.1), "turn": 0.0 if way.y == 0.0 else 90.0})


static func _spread(out: Array[Dictionary], mid: Vector2, big: Vector2, long_x: bool, cells: Dictionary, corner: Vector2i) -> void:
	var a := mid - big * 0.5
	var z := mid + big * 0.5
	for side: Array in [[Vector2(0, 1), 0], [Vector2(0, -1), 1], [Vector2(1, 0), 2], [Vector2(-1, 0), 3]]:  # (never through a wall)
		while z.x - a.x > 0.9 and z.y - a.y > 0.9:
			var p := (a + z) * 0.5 + (side[0] as Vector2) * (z - a) * 0.5 - (side[0] as Vector2) * 0.05
			if cells.has(corner + Vector2i(p.floor())):
				break
			match side[1]:
				0: z.y -= 0.1
				1: a.y += 0.1
				2: z.x -= 0.1
				3: a.x += 0.1
	var new := Rect2(a, z - a)
	if new.size.x > 0.9 and new.size.y > 0.9 and not out.any(func(o: Dictionary) -> bool: return Rect2(o.at - o.big * 0.5, o.big).intersects(new)):
		out.append({"at": (a + z) * 0.5, "big": z - a, "turn": 0.0 if long_x else 90.0})


static func rugs(b: Dictionary, f: Dictionary, corner: Vector2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var share: Dictionary = clutter(String(b.get("type", ""))).get("rug", {})
	for r: Dictionary in f.get("rooms", []):
		if _dice(b, "rug %s" % r.id) >= float(share.get(r.type, 0.0)):
			continue
		var cells := {}
		for c: Vector2i in r.cells:
			cells[c] = true
		for p: Dictionary in f.furniture:  # (a runner from the throne or the altar down the room)
			if p.room == r.id and p.tag in ["throne", "altar"]:
				_runner(out, p, cells, corner)
		if not out.is_empty() and share.get(r.type, 0.0) >= 2.0:
			continue
		var on := {}
		var fire := {}
		for p: Dictionary in f.furniture:
			if p.room != r.id:
				continue
			if p.tag == "hearth" and not clutter(String(b.get("type", ""))).has("sides"):  # (those have theirs under the table)
				fire = p
			elif p.tag in ["table", "round_table"] or on.is_empty() and p.tag == "bed":
				on = p
		if InteriorLayout.furnish_plan(String(b.get("type", ""))).get("rooms", {}).get(r.type, {}).has("sets"):  # (a runner under each row of tables, one before the fire)
			for p: Dictionary in f.furniture:
				if p.room != r.id or not p.tag in ["long_board", "study_table", "gaming_table", "map_table", "jewel_case", "hearth", "bed"]:
					continue
				var way: Vector2 = WAYS[p.facing]
				var flat: bool = way.x == 0.0 if p.tag in ["hearth", "bed"] else p.size.x >= p.size.y
				var span := Vector2(maxi(p.size.x, p.size.y) + 1.2, 2.9) if not p.tag in ["hearth", "bed"] else Vector2(2.6, 1.7)
				var m := Vector2(p.cell - corner) + Vector2(p.size) * 0.5 + (way * (1.75 if p.tag == "hearth" else 0.75) if p.tag in ["hearth", "bed"] else Vector2.ZERO)
				_spread(out, m, span if flat else Vector2(span.y, span.x), flat, cells, corner)
			continue
		if on.is_empty() and fire.is_empty():
			continue
		# Under the table, drawn toward the fire; beside the bed in a room that has none.
		var mid := Vector2.ZERO
		var long_x := true
		if not fire.is_empty():
			var way: Vector2 = WAYS[fire.facing]
			mid = Vector2(fire.cell - corner) + Vector2(fire.size) * 0.5 + way * 1.75
			long_x = way.x == 0.0
		else:
			mid = Vector2(on.cell - corner) + Vector2(on.size) * 0.5
			long_x = on.size.x >= on.size.y
			if on.tag == "bed":
				var way: Vector2 = WAYS[on.facing]
				long_x = way.x == 0.0
				mid += way * 0.75
		var big := RUG_SIZE * 0.86 if long_x else Vector2(RUG_SIZE.y, RUG_SIZE.x) * 0.86
		var lo := Vector2(INF, INF)
		var hi := -lo
		for c: Vector2i in cells:
			lo = lo.min(Vector2(c - corner))
			hi = hi.max(Vector2(c - corner) + Vector2.ONE)
		lo += Vector2(0.1, 0.1)
		hi -= Vector2(0.1, 0.1)
		var a := (mid - big * 0.5).max(lo)  # (never through a wall)
		var z := (mid + big * 0.5).min(hi)
		if z.x - a.x > 0.9 and z.y - a.y > 0.9:
			out.append({"at": (a + z) * 0.5, "big": z - a, "turn": 0.0 if long_x else 90.0})
	return out


## Places for loose things besides the table tops: [{at, slot, room, turn, id, tag}], as KitHouse keeps them.
static func slots(b: Dictionary, f: Dictionary, corner: Vector2i, y: float) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var type := String(b.get("type", ""))
	if clutter(type).is_empty():
		return out
	var taken := {}
	for p: Dictionary in f.get("furniture", []):
		for x in p.size.x:
			for z in p.size.y:
				taken[p.cell + Vector2i(x, z)] = true
	for d: Dictionary in f.get("doors", []):
		taken[d.cell] = true
		taken[d.to] = true
	for p: Dictionary in f.get("furniture", []):
		if p.tag != "hearth":
			continue
		var way: Vector2 = WAYS[p.facing]
		var mid := Vector2(p.cell - corner) + Vector2(p.size) * 0.5 + way * 0.12
		out.append({"at": Vector3(mid.x, y + MANTEL, mid.y), "slot": "mantel", "room": 0.62, "turn": p.facing in ["S", "N"], "id": -2, "tag": "hearth"})
	for r: Dictionary in f.get("rooms", []):
		if _dice(b, "floor %s" % r.id) >= float((clutter(type).get("floor", {}) as Dictionary).get(r.type, 0.0)):
			continue
		var best := Vector2i.ZERO
		var most := -INF
		for c: Vector2i in r.cells:  # (beside something, out of the way: as few open cells round it as may be)
			if taken.has(c):
				continue
			var s := 0.01 * float(posmod(hash([c, "floor"]), 100))
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1)]:
				s += 1.0 if taken.has(c + d) or not c + d in (r.cells as Array) else 0.0
			if s > most:
				most = s
				best = c
		if most > 0.0:
			var at := Vector2(best - corner) + Vector2(0.5, 0.5)
			out.append({"at": Vector3(at.x, y + 0.012, at.y), "slot": "floor", "room": 0.26, "turn": false, "id": -3, "tag": "floor"})
	return out
