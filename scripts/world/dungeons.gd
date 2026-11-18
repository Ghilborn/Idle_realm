class_name Dungeons
extends RefCounted
## Instanced dungeons (data/dungeons.json). Each dungeon belongs to a location (a
## cemetery's crypt, or a cave, mine or tomb) and has 1-3 levels generated from the seed:
## rooms joined by corridors, up stairs in the first room, down stairs (or the boss and
## its treasure) in the last.
##
## Levels live in their own far-away part of the world grid ("dungeon space", x >= BASE_X),
## so pathfinding, fog of war, monsters and rendering all work unchanged inside them.
## Moving between spaces goes through portals: the entrance <-> level 1's up stairs, and
## each level's down stairs <-> the next level's up stairs.

const DATA_PATH := "res://data/dungeons.json"
const BASE_X := 100_000  # far beyond any walkable surface, near enough for float precision
const REGION_STRIDE := 300  # dungeon-space block per location region (x and y)
const LEVEL_STRIDE := 100  # levels sit side by side inside the block
const REGION_OFFSET := 200  # keeps block indices positive; locations beyond +-190 regions get no dungeon

var _gen_ref: WeakRef
var _levels: Dictionary = {}  # [region, level] -> layout Dictionary
## Chests that have been opened (shared by everyone): cell -> true.
var opened: Dictionary = {}
## One-time bosses (dungeon bosses, camp captains) that have been beaten: slot id -> true.
var defeated_bosses: Dictionary = {}
## Dungeons whose boss is dead: location region -> true (unlocks the boss chest).
var boss_defeated: Dictionary = {}


## Bosses (and the chests they guard) come back BOSS_RESET seconds (24 hours) after they fall.
const BOSS_RESET := 86400.0


## When something is stamped as beaten or opened: the clock (the books keep this).
static func day_of(clock: float) -> float:
	return clock


## True if `key` in `book` (defeated_bosses, boss_defeated, opened) fell less than 24 hours ago.
## (Older saves kept `true` or a day number: those bosses are back.)
static func beaten_today(book: Dictionary, key: Variant, clock: float) -> bool:
	var v: Variant = book.get(key, null)
	return v != null and v is float and clock - float(v) < BOSS_RESET


## Seconds until a beaten boss in `region` is back (0 if it is about now).
func boss_back_in(region: Vector2i, clock: float) -> float:
	var v: Variant = boss_defeated.get(region, null)
	return maxf(0.0, BOSS_RESET - (clock - float(v))) if v is float else 0.0


## A chest opened already? A boss's chest fills again each day, with the boss.
func is_opened(chest: Dictionary, clock: float) -> bool:
	var c: Vector2i = chest["cell"]
	if bool(chest.get("boss", false)):
		return beaten_today(opened, c, clock)
	return opened.has(c)

static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


func _init(generator: WorldGenerator) -> void:
	_gen_ref = weakref(generator)


func _g() -> WorldGenerator:
	return _gen_ref.get_ref()


static func is_dungeon(cell: Vector2i) -> bool:
	return cell.x >= BASE_X


## {region, level} for a dungeon-space cell.
static func locate(cell: Vector2i) -> Dictionary:
	var lx := cell.x - BASE_X
	var region := Vector2i(floori(float(lx) / REGION_STRIDE) - REGION_OFFSET, floori(float(cell.y) / REGION_STRIDE) - REGION_OFFSET)
	var level := posmod(lx, REGION_STRIDE) / LEVEL_STRIDE + 1
	return {"region": region, "level": level}


## Top-left cell of a level's grid.
static func origin(region: Vector2i, level: int) -> Vector2i:
	return Vector2i(BASE_X + (region.x + REGION_OFFSET) * REGION_STRIDE + (level - 1) * LEVEL_STRIDE,
		(region.y + REGION_OFFSET) * REGION_STRIDE)


## "world" for the overworld, or "region.x,region.y,level" for a dungeon level.
static func space_key(cell: Vector2i) -> String:
	if not is_dungeon(cell):
		return "world"
	var l := locate(cell)
	return "%d,%d,%d" % [l["region"].x, l["region"].y, l["level"]]


## The dungeon info of a location region ({type, levels, entrance, name}), or {}.
func dungeon_of(region: Vector2i) -> Dictionary:
	if absi(region.x) > REGION_OFFSET - 10 or absi(region.y) > REGION_OFFSET - 10:
		return {}  # too far out to fit in dungeon space
	var p := _g().pois.poi_in_region(region)
	return p.get("dungeon", {}) if not p.is_empty() else {}


## A level's layout (generated on first use): {region, level, floor_cells: {cell: true},
## rooms: [Rect2i], up: Vector2i, down: Vector2i (or none), boss_room: Rect2i or empty,
## chests: [{cell, locked, boss}], type, levels}.
func level(region: Vector2i, lvl: int) -> Dictionary:
	var key := [region, lvl]
	if _levels.has(key):
		return _levels[key]
	var d := dungeon_of(region)
	var layout := {} if d.is_empty() or lvl < 1 or lvl > int(d["levels"]) else _generate(region, lvl, d)
	_levels[key] = layout
	return layout


func tile_at(cell: Vector2i) -> int:
	var l := locate(cell)
	var lay := level(l["region"], l["level"])
	if lay.is_empty():
		return WorldGenerator.Tile.VOID
	var floor_cells: Dictionary = lay["floor_cells"]
	if (lay.get("ores", {}) as Dictionary).has(cell):
		return WorldGenerator.Tile.ROCK  # an ore outcrop in a mine or cave
	if bool(lay.get("mineable", false)) and not floor_cells.has(cell):
		return WorldGenerator.Tile.VOID  # caves and mines have no built walls: just the dark beyond
	if floor_cells.has(cell):
		if lay.get("smelter", Vector2i(-99999, 0)) == cell:
			return WorldGenerator.Tile.BUILDING  # the mine's smelter
		return WorldGenerator.Tile.BUILDING if (lay["chest_cells"] as Dictionary).has(cell) else WorldGenerator.Tile.ROAD
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if floor_cells.has(cell + Vector2i(dx, dy)):
				return WorldGenerator.Tile.WALL
	return WorldGenerator.Tile.VOID


## A mine or cave: dark cell right beside the cave floor. The floor is drawn on into these (and
## the outline cut by CaveEdges), so the cave's edge is a natural line, not the tiles' zigzag.
func is_cave_rim(cell: Vector2i) -> bool:
	var l := locate(cell)
	var lay := level(l["region"], l["level"])
	if lay.is_empty() or not bool(lay.get("mineable", false)):
		return false
	var fc: Dictionary = lay["floor_cells"]
	if fc.has(cell):
		return false
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			if fc.has(cell + Vector2i(dx, dy)):
				return true
	return false


## Monster danger (1-5) on a dungeon cell: the dungeon's base danger plus depth.
func danger_at(cell: Vector2i) -> int:
	var l := locate(cell)
	var d := dungeon_of(l["region"])
	if d.is_empty():
		return 1
	var spec: Dictionary = (data()["types"] as Dictionary).get(d["type"], {})
	return clampi(int(spec.get("danger", 3)) + int(l["level"]) - 1, 1, 5)


## Is this dungeon wall mineable? (Walls in mines and caves.)
func mineable_wall(cell: Vector2i) -> bool:
	var d := dungeon_of(locate(cell)["region"])
	return not d.is_empty() and bool(((data()["types"] as Dictionary).get(d["type"], {}) as Dictionary).get("mineable", false))


## The next portal on the way from `from` to `to`: {portal: cell to walk to, arrive: cell
## you come out at}, or {} if both are in the same space.
func next_portal(from: Vector2i, to: Vector2i) -> Dictionary:
	if space_key(from) == space_key(to):
		return {}
	if not is_dungeon(from):
		var target := locate(to)
		var d := dungeon_of(target["region"])
		var first := level(target["region"], 1)
		if d.is_empty() or first.is_empty():
			return {}
		return {"portal": d["entrance"], "arrive": first["up"]}
	var here := locate(from)
	var region: Vector2i = here["region"]
	var lvl: int = here["level"]
	var lay := level(region, lvl)
	if lay.is_empty():
		return {}
	if is_dungeon(to):
		var there := locate(to)
		if there["region"] == region and int(there["level"]) > lvl and lay.has("down"):
			return {"portal": lay["down"], "arrive": level(region, lvl + 1)["up"]}
	if lvl == 1:
		return {"portal": lay["up"], "arrive": dungeon_of(region)["entrance"]}
	return {"portal": lay["up"], "arrive": level(region, lvl - 1)["down"]}


# --- Generation ------------------------------------------------------------------

func _generate(region: Vector2i, lvl: int, d: Dictionary) -> Dictionary:
	var spec: Dictionary = (data()["types"] as Dictionary).get(d["type"], {})
	var size := int(data().get("level_size", 80))
	var o := origin(region, lvl)
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([_g().world_seed, "dungeon", region.x, region.y, lvl])
	var rooms_range: Array = spec.get("rooms", [5, 8])
	var room_size: Array = spec.get("room_size", [4, 8])
	var corridor := int(spec.get("corridor", 1))
	var want := rng.randi_range(int(rooms_range[0]), int(rooms_range[1]))

	var rooms: Array[Rect2i] = []
	for _try in 300:
		if rooms.size() >= want:
			break
		var w := rng.randi_range(int(room_size[0]), int(room_size[1]))
		var h := rng.randi_range(int(room_size[0]), int(room_size[1]))
		var r := Rect2i(o + Vector2i(rng.randi_range(3, size - w - 4), rng.randi_range(3, size - h - 4)), Vector2i(w, h))
		if rooms.any(func(x: Rect2i) -> bool: return x.grow(2).intersects(r)):
			continue
		rooms.append(r)
	# Order rooms into a winding chain (nearest neighbour), so the first and last are far apart.
	var chain: Array[Rect2i] = [rooms[0]]
	var left := rooms.slice(1)
	while not left.is_empty():
		var last := chain[chain.size() - 1].get_center()
		left.sort_custom(func(a: Rect2i, b: Rect2i) -> bool: return Vector2(a.get_center() - last).length() < Vector2(b.get_center() - last).length())
		chain.append(left.pop_front())

	var floor_cells := {}
	for r in chain:
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				floor_cells[Vector2i(x, y)] = true
	for i in range(1, chain.size()):
		_corridor(floor_cells, chain[i - 1].get_center(), chain[i].get_center(), corridor, rng)
	# A loop or two so it isn't a single line.
	for _l in rng.randi_range(0, 2):
		if chain.size() > 3:
			var a := rng.randi_range(0, chain.size() - 1)
			var b := rng.randi_range(0, chain.size() - 1)
			if absi(a - b) > 1:
				_corridor(floor_cells, chain[a].get_center(), chain[b].get_center(), 1, rng)

	# Mines and caves: no built walls, just ragged cave ground grown out round the rooms and
	# tunnels, with ore outcrops on the grown edges (never on the core floor, so the way through
	# is always open) and stalagmites here and there.
	var ores := {}
	var decor := {}
	if bool(spec.get("mineable", false)):
		var core := floor_cells.duplicate()
		for pass_i in 2:
			var grow: Array[Vector2i] = []
			for c: Vector2i in floor_cells.keys():
				for dd: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, -1), Vector2i(1, -1), Vector2i(-1, 1)]:
					var n := c + dd
					if floor_cells.has(n) or n.x < o.x + 1 or n.y < o.y + 1 or n.x > o.x + size - 2 or n.y > o.y + size - 2:
						continue
					if posmod(hash([n.x, n.y, pass_i, rng.seed]), 100) < (55 if pass_i == 0 else 30):
						grow.append(n)
			for n in grow:
				floor_cells[n] = true
		# Smooth the ragged growth: fill pockets (a missing cell with floor on three sides), so the
		# chamber is open, not a maze of pillars.
		for _fill in 3:
			var pockets: Array[Vector2i] = []
			for c: Vector2i in floor_cells.keys():
				for dd: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
					var n := c + dd
					if floor_cells.has(n) or n.x < o.x + 1 or n.y < o.y + 1 or n.x > o.x + size - 2 or n.y > o.y + size - 2:
						continue
					var around := 0
					for d2: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
						if floor_cells.has(n + d2):
							around += 1
					if around >= 3:
						pockets.append(n)
			for n in pockets:
				floor_cells[n] = true
		var keep_clear: Array[Vector2i] = [chain[0].get_center(), chain[chain.size() - 1].get_center()]
		for c: Vector2i in floor_cells.keys():
			if core.has(c) or keep_clear.any(func(k: Vector2i) -> bool: return Vector2(c - k).length() < 3.0):
				continue
			var edge := 0
			for dd: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				if not floor_cells.has(c + dd):
					edge += 1
			if edge == 0:
				continue
			var roll := posmod(hash([c.x, c.y, "ore", rng.seed]), 100)
			if roll < 22:
				ores[c] = true
			elif roll < 30:
				decor[c] = true
	var layout := {
		"region": region, "level": lvl, "type": d["type"], "levels": int(d["levels"]),
		"floor_cells": floor_cells, "rooms": chain, "up": chain[0].get_center(), "boss_room": Rect2i(),
		"chests": [], "chest_cells": {},
		"ores": ores, "decor": decor, "mineable": bool(spec.get("mineable", false)),
	}
	var last_room := chain[chain.size() - 1]
	if lvl < int(d["levels"]):
		layout["down"] = last_room.get_center()
	else:
		layout["boss_room"] = last_room

	# Chests in random rooms (never the arrival room), plus the boss's chest.
	var cs: Dictionary = data().get("chests", {})
	var per: Array = cs.get("per_level", [1, 3])
	var locked_chance := float(cs.get("locked_chance", 0.3)) + float(cs.get("locked_per_level", 0.15)) * (lvl - 1)
	for i in rng.randi_range(int(per[0]), int(per[1])):
		var room := chain[rng.randi_range(1, chain.size() - 1)]
		_add_chest(layout, room, rng.randf() < locked_chance, false, rng)
	if layout["boss_room"] != Rect2i():
		_add_chest(layout, last_room, true, true, rng)
	# Mines and caves: a smelter by the way in (level 1), to turn ore into lighter ingots.
	if bool(spec.get("mineable", false)) and lvl == 1:
		var up: Vector2i = layout["up"]
		for off: Vector2i in [Vector2i(2, -1), Vector2i(-2, -1), Vector2i(2, 1), Vector2i(-2, 1), Vector2i(0, -2), Vector2i(0, 2), Vector2i(3, 0), Vector2i(-3, 0)]:
			var c := up + off
			if floor_cells.has(c) and not ores.has(c) and not (layout["chest_cells"] as Dictionary).has(c):
				layout["smelter"] = c
				break
	return layout


func _add_chest(layout: Dictionary, room: Rect2i, locked: bool, boss: bool, rng: RandomNumberGenerator) -> void:
	for _try in 10:
		var c := room.position + Vector2i(rng.randi_range(1, room.size.x - 2), rng.randi_range(0, 1))
		if c == layout["up"] or c == layout.get("down", Vector2i(-1, -1)) or (layout["chest_cells"] as Dictionary).has(c):
			continue
		layout["chests"].append({"cell": c, "locked": locked, "boss": boss, "level": layout["level"]})
		layout["chest_cells"][c] = true
		return


static func _corridor(floor_cells: Dictionary, a: Vector2i, b: Vector2i, width: int, rng: RandomNumberGenerator) -> void:
	var corner := Vector2i(b.x, a.y) if rng.randf() < 0.5 else Vector2i(a.x, b.y)
	for seg: Array in [[a, corner], [corner, b]]:
		var p: Vector2i = seg[0]
		var q: Vector2i = seg[1]
		var step := Vector2i(signi(q.x - p.x), signi(q.y - p.y))
		var c := p
		while true:
			for w in width:
				floor_cells[c + Vector2i(w if step.y != 0 else 0, w if step.x != 0 else 0)] = true
			if c == q:
				break
			c += step


## Loot from a chest: {gold, items: {id: count}}.
static func roll_chest(chest: Dictionary, rng: RandomNumberGenerator) -> Dictionary:
	var cs: Dictionary = data().get("chests", {})
	var g: Array = cs.get("gold", [20, 60])
	var lvl := int(chest.get("level", 1))
	var bonus := float(cs.get("boss_bonus", 3.0)) if bool(chest.get("boss", false)) else 1.0
	var gold := roundi((rng.randi_range(int(g[0]), int(g[1])) + float(cs.get("gold_per_level", 40)) * (lvl - 1)) * bonus)
	var items := {}
	for id: String in cs.get("items", {}):
		var chance := float(cs["items"][id]) * bonus * (1.0 + 0.3 * (lvl - 1))
		var n := int(chance) + (1 if rng.randf() < chance - int(chance) else 0)
		if n > 0:
			items[id] = n
	return {"gold": gold, "items": items}
