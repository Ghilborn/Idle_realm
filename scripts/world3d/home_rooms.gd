class_name HomeRooms
extends RefCounted
## The rooms of the hero's own house, told to KitHouse the way InteriorLayout tells it those of a town house: rooms drawn by hand (DRAWN) with
## what the hero has bought (House.furniture). The hero walks the inner cells (House.interior); what stands along the walls stands in the outer row,
## where nobody walks. The walls between the rooms are told to Interiors (home_walls).

const LIKE := "house"  # its furniture is that of an ordinary home (data/world3d/kit.json, "new")
const WAY := "hero"  # and what hangs on its walls: that way of living in data/world3d/furnish/house.json (his own weapons)
const LONE := {"id": -1, "role_anchor": "", "craft": "", "blocks": true, "host_face": -1, "shift": Vector2.ZERO, "on_front": false, "staff_cell": Vector2i(-1, -1)}


## What stands in his rooms, drawn for a door in the south wall (with one in the east wall the drawing is turned over): [tag, x, y, wide, deep, facing, what he must have
## bought]. x and y below 0 count from the east and the south; "fire" is his forge, or the hearth of one who has none: ONE chimney (the owner, 29 December), "bench" his other
## trade. "hall" is the room of the street door; a house of two floors has its stairs in the north-west corner.
const DRAWN := {
	"one": [["fire", 1, 0, 2, 1, "S"], ["bed", -2, 0, 1, 2, "S", "bed"], ["nightstand", -1, 0, 1, 1, "S"], ["suit_plate", 0, 0, 1, 1, "S", "trophy_rack"], ["bench", 0, 1, 1, 2, "E"],
		["table", 0, -2, 1, 1, "S", "table_chairs"], ["chair", 1, -2, 1, 1, "W", "table_chairs"], ["chest", 0, -1, 1, 1, "N", "storage_chest"], ["chest_low", -1, 2, 1, 1, "W"], ["grain_barrel", -1, -1, 1, 1, "N"]],
	"hall_low": [["fire", 1, 0, 2, 1, "S"], ["suit_plate", 0, 0, 1, 1, "S", "trophy_rack"], ["bookshelf", 3, 0, 1, 1, "S"], ["bench", 0, 1, 1, 2, "E"], ["table", 0, -2, 1, 1, "S", "table_chairs"],
		["chair", 1, -2, 1, 1, "W", "table_chairs"], ["chair", 0, -3, 1, 1, "S", "table_chairs"], ["grain_barrel", 0, -1, 1, 1, "N"], ["chest_low", 1, -1, 1, 1, "N"]],
	"sleep": [["bed", -2, 0, 1, 2, "S", "bed"], ["nightstand", -1, 0, 1, 1, "S"], ["wardrobe", -3, 0, 1, 1, "S"], ["chest", -1, 2, 1, 1, "W", "storage_chest"], ["chest_low", -1, -2, 1, 1, "W"], ["washstand", -2, -1, 1, 1, "N"]],
	"hall": [["fire", 0, 3, 1, 2, "E"], ["bookshelf", 3, 0, 1, 1, "S"], ["suit_plate", 4, 0, 1, 1, "S", "trophy_rack"], ["shield_wall", 5, 0, 1, 1, "S"], ["reading_chair", 1, -2, 1, 1, "N", "big"], ["chest", 0, -1, 1, 1, "N", "storage_chest"],
		["potted_tree", 0, 5, 1, 1, "E"], ["table", 3, 3, 1, 1, "S", "big"], ["chair", 2, 3, 1, 1, "E", "big"], ["chair", 3, 2, 1, 1, "S", "big"], ["chair", 3, 4, 1, 1, "N", "big"]],
	"work": [["bench", -3, 0, 2, 1, "S"], ["bench", -2, 0, 2, 1, "S"], ["hutch", -3, 0, 1, 1, "S"], ["anvil", -1, 1, 1, 1, "W", "forge"], ["cask_rack", -1, 0, 1, 1, "S"], ["table", -1, 2, 1, 1, "S", "small"], ["chair", -2, 2, 1, 1, "E", "small"],
		["grain_barrel", -1, 3, 1, 1, "W"], ["low_crates", -1, -1, 1, 1, "N", "small"]],
	"store": [["crate_stack", -2, 4, 1, 1, "S"], ["sack_pile", -1, 4, 1, 1, "S"], ["chest", -1, -2, 1, 1, "W", "storage_chest"], ["keg_stack", -1, 5, 1, 1, "W"]],
	"study": [["bookshelf", 3, 0, 1, 1, "S", "bookshelf"], ["globe", 4, 0, 1, 1, "S", "big"], ["bookshelf", 5, 0, 1, 1, "S", "big"], ["desk", 0, 3, 1, 1, "E"], ["suit_leather", 0, -2, 1, 1, "E", "trophy_rack"], ["reading_chair", 1, -2, 1, 1, "N", "small"],
		["couch", 0, 4, 1, 2, "E", "big"], ["map_table", 3, 3, 2, 1, "S", "big"], ["chest_low", 1, -1, 1, 1, "N"]],
	"arms": [["suit_steel", -2, 4, 1, 1, "S", "trophy_rack"], ["bow_wall", -3, 4, 1, 1, "S"], ["shield_wall", -1, 4, 1, 1, "S"], ["chest", -1, -2, 1, 1, "W", "storage_chest"], ["chest_low", -1, -1, 1, 1, "N"]],
}


static func layout_of(b: Dictionary) -> Dictionary:
	if not b.has("home"):
		return Interiors.layout_of(b)
	var r: Rect2i = b.rect
	var has: Dictionary = b.home
	var tall := int(b.get("stories", 1)) >= 2
	var over: bool = b.door_side != "+y"  # (turned over: x for y)
	var size := Vector2i(r.size.y, r.size.x) if over else r.size
	var put := func(c: Vector2i) -> Vector2i: return r.position + (Vector2i(c.y, c.x) if over else c)
	var wing := 0 if size.x < 6 else (2 if size.x == 6 else 3)  # how wide the rooms at the east wall are
	var cut := 4 if tall and size.y >= 8 else 0  # there are two of them, from here on the second
	var floors: Array = []
	for level in (2 if tall else 1):
		var kinds: Array = [["bedroom"], ["living_room", "bedroom"]][mini(wing, 1)] if not tall else ([["living_room", "workshop", "storeroom"], ["study", "bedroom", "armoury_hall"]][level])
		var cells: Array = [[], [], []]
		for y in range(1, size.y - 1):
			for x in range(1, size.x - 1):
				(cells[0 if x < size.x - wing or wing == 0 else (2 if cut > 0 and y >= cut else 1)] as Array).append(put.call(Vector2i(x, y)))
		var rooms: Array = []
		for i in 3:
			if not (cells[i] as Array).is_empty():
				var own: Array[Vector2i] = []
				own.assign(cells[i])
				rooms.append({"id": i, "type": kinds[mini(i, kinds.size() - 1)] if tall or wing > 0 else "living_room", "cells": own, "rect": r.grow(-1), "public": level == 0 and i == 0, "entry": b.inside})
		var f := {"level": level, "rooms": rooms, "doors": [], "stairs": [], "openings": [], "furniture": [], "way": WAY}
		if level == 0:
			f.doors = [{"id": 0, "cell": b.door, "to": b.inside, "dir": "N" if b.door_side == "+y" else "W", "between": [0, "street"], "kind": "street"}]
		if wing > 0:
			for y: int in ([2, size.y - 2] if cut > 0 else [size.y - 3]):
				var from := Vector2i(size.x - wing - 1, y)
				f.doors.append({"id": (f.doors as Array).size(), "cell": put.call(from), "to": put.call(from + Vector2i(1, 0)), "dir": "S" if over else "E", "between": [0, 2 if cut > 0 and y >= cut else 1], "kind": "room"})
		if tall:
			var p := r.position
			var up := {"id": 0, "cells": [p + Vector2i(0, 1), p, p + Vector2i(1, 0)], "from_level": 0, "to_level": 1, "dir": "N", "foot": p + Vector2i(0, 2), "landing": p + Vector2i(2, 0), "turn": "E",
				"foot_in": p + Vector2i(1, 2), "landing_in": p + Vector2i(2, 1)}
			f.stairs = [up]
			if level == 1:
				f.openings = up.cells.duplicate()
		var sets: Array = ["one"] if wing == 0 else (["hall_low", "sleep"] if not tall else [["hall", "work"], ["study", "sleep"]][level] + ([] if cut == 0 else [["store"], ["arms"]][level]))
		f.furniture = _set_out(b, sets, size, wing, over, tall, f.doors)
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


## The pieces of the drawn rooms, each where it is drawn; what finds no room is left out.
static func _set_out(b: Dictionary, sets: Array, size: Vector2i, wing: int, over: bool, tall: bool, doors: Array) -> Array:
	var out: Array = []
	var r: Rect2i = b.rect
	var has: Dictionary = b.home
	var gone := {b.inside: true}
	if tall:
		for c: Vector2i in [Vector2i(0, 0), Vector2i(1, 0), Vector2i(0, 1), Vector2i(0, 2), Vector2i(1, 1), Vector2i(1, 2), Vector2i(2, 0), Vector2i(2, 1)]:
			gone[r.position + c] = true
	for d: Dictionary in doors:
		gone[d.cell] = true
		gone[d.to] = true
	var trades: Array = []  # (tag, how wide) of what he works at, but the forge
	for own: Array in [["workbench", "workbench"], ["loom", "loom"]]:
		if int(has.get(own[0], 0)) > 0:
			trades.append(own[1])
	if trades.is_empty() and int(has.get("forge", 0)) == 0:
		trades.append("sideboard")
	var big := size.x >= 8
	for kind: String in sets:
		for e: Array in DRAWN[kind]:
			var tag: String = e[0]
			var need: String = e[6] if e.size() > 6 else ""
			if need == "big" and not big or need == "small" and big or not need in ["", "big", "small"] and int(has.get(need, 0)) <= 0:
				continue
			if tag == "fire":
				tag = "forge" if int(has.get("forge", 0)) > 0 else "hearth"
				if tag == "hearth" and int(has.get("hearth", 0)) <= 0:
					continue
			var big_ := Vector2i(e[3], e[4])
			if tag == "bench":
				if int(has.get("forge", 0)) > 0 and not tall:
					tag = "anvil"
					big_ = Vector2i.ONE
				elif trades.is_empty():
					continue
				else:
					tag = trades[0]
			var at := Vector2i(posmod(e[1], size.x), posmod(e[2], 4 if big and tall and kind in ["sleep", "work"] else size.y))  # (4: these end where the second room begins)
			if int(e[1]) < 0 and wing > 0 and at.x < size.x - wing or int(e[1]) >= 0 and wing > 0 and at.x + big_.x > size.x - wing:
				continue  # (not through the wall between two rooms)
			var facing: String = e[5]
			if over:
				at = Vector2i(at.y, at.x)
				big_ = Vector2i(big_.y, big_.x)
				facing = {"N": "W", "W": "N", "S": "E", "E": "S"}[facing]
			at += r.position
			var free := true
			for i in big_.x * big_.y:
				var c := at + Vector2i(i % big_.x, i / big_.x)
				free = free and not gone.has(c) and r.has_point(c)
			if not free:
				continue
			for i in big_.x * big_.y:
				gone[at + Vector2i(i % big_.x, i / big_.x)] = true
			if tag in trades:
				trades.erase(tag)
			var room := 0 if wing == 0 or int(e[1]) >= 0 else (2 if kind in ["store", "arms"] else 1)
			var p := LONE.duplicate()
			p.merge({"id": out.size(), "tag": tag, "cell": at, "size": big_, "facing": facing, "room": room, "use_cell": at}, true)
			out.append(p)
	return out


## The walls between his rooms, for those who walk there: [[cell, the cell behind the wall]], upstairs too.
static func closed_steps(b: Dictionary) -> Array:
	var out: Array = []
	for f: Dictionary in layout_of(b).floors:
		var room_of := {}
		var gates := {}
		for q: Dictionary in f.rooms:
			for c: Vector2i in q.cells:
				room_of[c] = q.id
		for d: Dictionary in f.doors:
			gates[[d.cell, d.to]] = true
		for c: Vector2i in room_of:
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				if room_of.get(c + d, room_of[c]) != room_of[c] and not gates.has([c, c + d]):
					out.append([Upstairs.on_floor(c, f.level), Upstairs.on_floor(c + d, f.level)])
	return out
