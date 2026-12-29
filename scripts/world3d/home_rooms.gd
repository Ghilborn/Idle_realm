class_name HomeRooms
extends RefCounted
## The rooms of the hero's own house, told to KitHouse the way InteriorLayout tells it those of a town house: one room on each floor with
## what the hero has bought (House.furniture). Only the picture: the hero walks the inner cells (House.interior), and what stands along the
## walls stands in the outer row, where nobody walks.

const LIKE := "house"  # its furniture is that of an ordinary home (data/world3d/kit.json, "new")
const WAY := "hero"  # and what hangs on its walls: that way of living in data/world3d/furnish/house.json (his own weapons)
const SUITS := ["suit_plate", "suit_leather", "suit_steel"]  # his armour on figures
const LONE := {"id": -1, "role_anchor": "", "craft": "", "blocks": true, "host_face": -1, "shift": Vector2.ZERO, "on_front": false, "staff_cell": Vector2i(-1, -1)}


static func layout_of(b: Dictionary) -> Dictionary:
	if not b.has("home"):
		return Interiors.layout_of(b)
	var r: Rect2i = b.rect
	var has: Dictionary = b.home
	var tall := int(b.get("stories", 1)) >= 2
	var floors: Array = []
	for level in (2 if tall else 1):
		var cells: Array[Vector2i] = []
		for y in range(r.position.y + 1, r.end.y - 1):
			for x in range(r.position.x + 1, r.end.x - 1):
				cells.append(Vector2i(x, y))
		var room := {"id": 0, "type": "bedroom" if level == 1 else "living_room", "cells": cells, "rect": r.grow(-1), "public": level == 0, "entry": b.inside}
		var f := {"level": level, "rooms": [room], "doors": [], "stairs": [], "openings": [], "furniture": [], "way": WAY}
		if level == 0:
			f.doors = [{"id": 0, "cell": b.door, "to": b.inside, "dir": "N" if b.door_side == "+y" else "W", "between": [0, "street"], "kind": "street"}]
		if tall:
			var p := r.position
			var up := {"id": 0, "cells": [p + Vector2i(0, 1), p, p + Vector2i(1, 0)], "from_level": 0, "to_level": 1, "dir": "N", "foot": p + Vector2i(0, 2), "landing": p + Vector2i(2, 0), "turn": "E",
				"foot_in": p + Vector2i(1, 2), "landing_in": p + Vector2i(2, 1)}
			f.stairs = [up]
			if level == 1:
				f.openings = up.cells.duplicate()
		f.furniture = _set_out(r, has, level, tall, b)
		floors.append(f)
	return {"id": int(b.sid), "type": b.type, "rect": r, "empty": false, "floors": floors, "seats": [], "beds": [], "workstations": [], "npc_anchors": [], "dropped_rooms": [], "problems": [], "ms": 0.0, "way": WAY}


## Where the hero's own bed stands: its first cell and the floor, or NO_BED.
const NO_BED := Vector3i(0, 0, -1)


static func bed_of(b: Dictionary) -> Vector3i:
	if not b.has("home"):
		return NO_BED
	var floors: Array = layout_of(b).floors
	for level in floors.size():
		for p: Dictionary in floors[level].furniture:
			if p.tag == "bed":
				return Vector3i(p.cell.x, p.cell.y, level)
	return NO_BED


## What stands where: the largest things first, along the back wall (north) from its middle, then the west wall; the table before the fire.
static func _set_out(r: Rect2i, has: Dictionary, level: int, tall: bool, b: Dictionary) -> Array:
	var out: Array = []
	var gone := {}  # cells that are taken
	if tall:
		for c: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(0, 2), Vector2i(1, 1), Vector2i(1, 2)]:
			gone[r.position + c] = true
	var add := func(tag: String, cell: Vector2i, size: Vector2i, facing: String) -> bool:
		for i in size.x * size.y:
			var c := cell + Vector2i(i % size.x, i / size.x)
			if gone.has(c) or c == b.inside or not r.has_point(c):
				return false
		for i in size.x * size.y:
			gone[cell + Vector2i(i % size.x, i / size.x)] = true
		var p := LONE.duplicate()
		p.merge({"id": out.size(), "tag": tag, "cell": cell, "size": size, "facing": facing, "room": 0, "use_cell": cell}, true)
		out.append(p)
		return true
	var north := func(tag: String, wide: int, deep := 1, from := 0.5) -> bool:  # as near as can be to that share of the back wall
		var xs := range(r.position.x + (0 if deep == 1 else 1), r.end.x - wide)
		var mid := r.position.x + (r.size.x - wide) * from
		xs.sort_custom(func(a: int, c: int) -> bool: return absf(a - mid) < absf(c - mid))
		return xs.any(func(x: int) -> bool: return add.call(tag, Vector2i(x, r.position.y), Vector2i(wide, deep), "S"))
	var west := func(tag: String, wide: int, from := 0.5) -> bool:
		var ys := range(r.position.y + 1, r.end.y - wide)
		var mid := r.position.y + (r.size.y - wide) * from
		ys.sort_custom(func(a: int, c: int) -> bool: return absf(a - mid) < absf(c - mid))
		return ys.any(func(y: int) -> bool: return add.call(tag, Vector2i(r.position.x, y), Vector2i(1, wide), "E"))
	var front := func(tags: Array) -> void:  # low storage along the two cut-away walls, the door left free
		var free: Array[Vector2i] = []
		for x in range(r.position.x + 1, r.end.x):
			free.append(Vector2i(x, r.end.y - 1))
		for y in range(r.end.y - 2, r.position.y + 2, -1):
			free.append(Vector2i(r.end.x - 1, y))
		var k := 0
		for c in free:
			if k < tags.size() and Vector2(c).distance_to(Vector2(b.inside)) > 1.3 and add.call(tags[k], c, Vector2i.ONE, "N" if c.y == r.end.y - 1 else "W"):
				k += 1
	var along := func(tag: String, wide := 1, from := 0.5) -> void:
		if not north.call(tag, wide, 1, from):
			west.call(tag, wide, from)
	if level == 1 or not tall:
		if int(has.get("bed", 0)) > 0:
			if not north.call("bed", 1, 2, 1.0):
				north.call("bed", 1, 2)
			if level == 1 or r.size.x > 5:
				along.call("nightstand", 1, 0.8)
	if level == 1:
		along.call("wardrobe", 1, 0.5)
		along.call(SUITS[2], 1, 0.35)
		for i in maxi(2, int(has.get("storage_chest", 0)) - 1):
			west.call("chest", 1, 0.9)
		along.call("bookshelf", 1, 0.6)
		along.call("wardrobe", 1, 0.2)
		if r.size.x > 7:
			along.call(SUITS[1], 1, 0.7)
			along.call("chest", 1, 0.5)
		front.call(["chest_low", "crate", "chest_low", "chest_low"])
		return out
	if int(has.get("hearth", 0)) > 0:
		if not north.call("hearth", 2, 1, 0.4):
			west.call("hearth", 2)
	if int(has.get("trophy_rack", 0)) > 0:
		along.call(SUITS[0], 1, 1.0)
		if r.size.x > 5:
			along.call(SUITS[1], 1, 0.0 if not tall else 0.8)
		if r.size.x > 7:
			along.call(SUITS[2], 1, 0.9)
	for own: Array in [["forge", "blacksmith"], ["workbench", "workbench"], ["loom", "loom"]]:
		if int(has.get(own[0], 0)) > 0:
			match own[0]:
				"forge":
					along.call("forge", 2)
					along.call("anvil", 1)
				"workbench":
					along.call("workbench", 2)
				"loom":
					along.call("loom", 2)
					along.call("spinning_wheel", 1)
	for i in int(has.get("bookshelf", 0)):
		along.call("bookshelf", 1, 0.0 if not tall else 0.9)
	for i in maxi(1, mini(int(has.get("storage_chest", 0)), 2 if tall else 4)):
		west.call("chest", 1, 0.9)
	if r.size.x > 5:
		along.call("sideboard", 2, 0.7)
		along.call("hutch", 1, 0.6)
	along.call("shelf", 1, 0.5)
	along.call("chest", 1, 0.5)
	if r.size.x > 7:  # two armchairs before the fire
		for p: Dictionary in out.filter(func(q: Dictionary) -> bool: return q.tag == "hearth" and q.facing == "S"):
			for k in 2:
				add.call("reading_chair", p.cell + Vector2i(k, 2), Vector2i.ONE, "N")
	front.call(["barrel", "chest_low", "crate", "chest_low", "grain_barrel", "chest_low"].slice(0, r.size.x))
	if int(has.get("table_chairs", 0)) > 0:
		_table(r, add, gone, b)
	return out


## The table with its chairs in the middle of what floor is left, never in the way from the door.
static func _table(r: Rect2i, add: Callable, gone: Dictionary, b: Dictionary) -> void:
	var best := Vector2i.MAX
	var least := INF
	var inner := r.grow(-1)
	var mid := Vector2(inner.get_center())
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var c := Vector2i(x, y)
			var way_in: bool = c.x == b.inside.x if b.door_side == "+y" else c.y == b.inside.y
			if gone.has(c) or way_in and inner.size.x > 3 or c == b.inside:
				continue
			var far := Vector2(c).distance_to(mid) + (1.0 if way_in else 0.0)
			if far < least:
				least = far
				best = c
	if best == Vector2i.MAX:
		return
	add.call("table", best, Vector2i.ONE, "S")
	var seats := 0
	for w: Array in [[Vector2i(0, -1), "S"], [Vector2i(-1, 0), "E"], [Vector2i(1, 0), "W"], [Vector2i(0, 1), "N"]]:
		if seats < 2 and inner.has_point(best + w[0]) and add.call("chair", best + w[0], Vector2i.ONE, w[1]):
			seats += 1
