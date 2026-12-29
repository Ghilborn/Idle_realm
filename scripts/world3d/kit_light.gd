class_name KitLight
extends RefCounted
## Which lamps burn in a house from the kit (docs/plans/world_rebuild, S2-27; GUIDE.md 6.1 rule 1: one light wins). Pure data, from the
## floor that InteriorLayout planned: every room gets exactly one focal lamp, at most MOST lamps burn on a floor. A fire of the room (hearth, forge, oven)
## comes before a candle on a table or counter, that before a lantern on a far wall. The room with the fire, else the room behind the street
## door, is the one that wins; the lamps of the other rooms are weaker. A hall too big for its one lamp gets up to three weak pools of
## candles on tables far from it, as long as there are lamps left. A lamp has a wide soft middle and falls off to the walls, and none
## puts more than BLEACH on any table top (the kit tavern lost its comparison by tables that were burnt white).
##
## A place is in the house's own space: x and z in cells from the north-west corner of its rect, y up.

const MOST := 6
const MOST_HALL := 11  # in a hall of more than so many cells: a castle
const HALL := 220
const BLEACH := 2.2  # the most light on a table top, as a share of white: brighter ones lose their wood
const CANDLE := Color(1.0, 0.769, 0.502)  # ffc480 and ffa255, as in tavern_hearth
const WARM := Color(1.0, 0.635, 0.333)
## tag -> [strength, how far in front of the middle, height of the flame, its size, how wide the bright middle is], the strongest first
const FIRES := {"cooking_pot": [2.9, 0.55, 0.18, 0.5, 1.5], "stove": [1.9, 0.5, 0.5, 0.0, 1.3], "hearth": [2.9, 0.55, 0.18, 0.5, 1.5], "forge": [2.8, 0.45, 0.66, 0.30, 1.4],
	"oven": [2.5, 0.6, 0.2, 0.4, 1.4], "smelter": [2.2, 0.75, 0.2, 0.2, 1.3], "smoker": [1.9, 0.6, 0.18, 0.4, 1.3]}
const STANDS := ["table", "round_table", "booth", "long_table", "side_table", "small_table", "low_table", "counter", "bar_counter", "scribe_table", "alchemist_table",
	"enchanter_table", "fletching_bench", "chest", "strongbox", "barrel"]  # what may carry the room's candle, the best first
const ISLES := ["goods_table", "work_table"]  # and in new worlds, after a counter (rank 9). Not in STANDS: its order is what the numbers below go by
const OTHERS := {"study_table": 1, "nightstand": 5, "desk": 3, "kitchen_table": 4, "workbench": 9, "sideboard": 6, "kitchen_isle": 4, "long_board": 1, "herb_table": 7, "jewel_case": 8, "reading_table": 3, "cloth_table": 9}  # and in the furnished houses of new worlds
const STICKS := ["floor_light"]
const STACKS := ["crate_stack", "keg_stack", "barrel_stack", "isle_crates", "log_pile", "sack_pile"]  # and where there is nothing else
const TALL := ["shelf", "bookshelf", "wardrobe", "weapon_rack", "tool_rack", "saddle_rack", "armour_stand", "forge", "bellows", "smelter", "oven", "cooking_pot", "hearth", "smoker",
	"loom", "mirror", "hutch", "washstand", "stove", "keg", "bunk", "timber_stack", "fish_rack", "net_rack", "suit_plate", "suit_steel", "suit_leather"]  # no lantern hangs behind these
const WAY := {"S": Vector2(0, 1), "E": Vector2(1, 0), "N": Vector2(0, -1), "W": Vector2(-1, 0)}


## The lamps of one floor: [{room, main, focal, by ("fire", "candles", "lantern"), group ("A" fire, "B" lamp), at: Vector3, power, reach, flame,
## size, tag, turn, piece (the furniture it stands on or in, else -1)}]. `from`: the cell people come in by; `tops`: piece id -> height of its top;
## `rim`: the cells of the outer rows, behind which the outer walls are drawn.
static func plan(floor_: Dictionary, corner: Vector2i, from: Vector2i, tops: Dictionary, rim: Dictionary) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var rooms: Array = (floor_.get("rooms", []) as Array).duplicate()
	var fires := {}  # room -> its best fire
	for f: Dictionary in floor_.get("furniture", []):
		if FIRES.has(f.tag) and (not fires.has(f.room) or FIRES.keys().find(f.tag) < FIRES.keys().find(fires[f.room].tag)):
			fires[f.room] = f
	var worth := func(r: Dictionary) -> float:
		return (1000.0 + float(FIRES[fires[r.id].tag][0]) * 100.0 if fires.has(r.id) else 0.0) + (500.0 if from in (r.cells as Array) else 0.0) + float((r.cells as Array).size())
	rooms.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return worth.call(a) > worth.call(b))
	for r: Dictionary in rooms.slice(0, MOST):  # (more rooms than lamps: the smallest stay dark)
		var one := _of_room(r, floor_, corner, from, tops, rim, fires.get(r.id, {}))
		if one.tag == "counter" and _goods(floor_, r.id):  # (a big shop of new worlds: its lamp reaches further)
			one.flame = 2.3
		one["room"] = r.id
		one["main"] = out.is_empty()
		one["focal"] = true
		if not one.main:
			one.power *= 0.68
		var far := 0.0
		for c: Vector2i in r.cells:
			far = maxf(far, Vector2(c - corner).distance_to(Vector2(one.at.x - 0.5, one.at.z - 0.5)))
		one["reach"] = clampf(far + 2.2, 3.4, 9.0)
		out.append(one)
	for f: Dictionary in floor_.get("furniture", []):  # a second fire in a room (the smelter beside the forge) glows for itself
		if FIRES.has(f.tag) and out.size() < MOST and fires[f.room].id != f.id and out.any(func(l: Dictionary) -> bool: return l.room == f.room):
			var one := _of_room({}, floor_, corner, from, tops, rim, f)
			one.power *= 0.55
			one.merge({"room": f.room, "main": false, "focal": false, "reach": 3.4}, true)
			out.append(one)
	for r: Dictionary in rooms.slice(0, MOST):
		for i in 3:
			var one := _pool(r, floor_, corner, tops, out) if out.size() < MOST else {}
			if one.is_empty():
				break
			one.merge({"room": r.id, "main": false, "focal": false, "reach": 5.0}, true)
			out.append(one)
		if _goods(floor_, r.id):  # (a shop is lit from wall to wall, not only at its tables)
			for l in out:
				if l.room == r.id and l.group == "B":
					l.flame = maxf(l.flame, 3.4)
					l.reach = maxf(l.reach, 8.0)
		var most := 0.0
		for f: Dictionary in floor_.get("furniture", []):
			if f.room == r.id and rank(f.tag) >= 0:
				most = maxf(most, sum_at(out, r.id, _middle(f, corner)))
		if most > BLEACH:
			for l in out:
				if l.room == r.id:
					l.power *= BLEACH / most
	for f: Dictionary in floor_.get("furniture", []):  # (a tall candlestick burns: the halls of new worlds)
		if f.tag in STICKS and out.size() < most_of(floor_) and out.all(func(l: Dictionary) -> bool: return Vector2(l.at.x, l.at.z).distance_to(_middle(f, corner)) > 3.2):
			var p := _middle(f, corner)
			var stick := {"by": "stick", "group": "B", "at": Vector3(p.x, 1.55, p.y), "power": 1.9, "flame": 2.2, "size": 1.0, "tag": f.tag, "turn": 0.0, "piece": f.id, "room": f.room, "main": false, "focal": false, "reach": 6.0}
			var share := 1.0  # (as much of it as the tables near it bear)
			for t: Dictionary in floor_.get("furniture", []):
				if t.room == f.room and rank(t.tag) >= 0:
					var more := at_place(stick, _middle(t, corner))
					if more > 0.0:
						share = minf(share, (BLEACH - sum_at(out, f.room, _middle(t, corner))) / more)
			if share > 0.25:
				stick.power *= share
				out.append(stick)
	return out


static func most_of(floor_: Dictionary) -> int:
	var cells := 0
	for r: Dictionary in floor_.get("rooms", []):
		cells += (r.cells as Array).size()
	return MOST_HALL if cells > HALL else MOST


## How gladly a thing carries the candle, 0 the most; -1: not at all.
static func rank(tag: String) -> int:
	return 9 if tag in ISLES else OTHERS.get(tag, STANDS.find(tag))


static func _goods(floor_: Dictionary, room: Variant) -> bool:
	return (floor_.get("furniture", []) as Array).any(func(f: Dictionary) -> bool: return f.room == room and f.tag in ["goods_table", "seed_drawers"])


## The table that lies furthest from every lamp of its room, if that is far enough to need a light of its own.
static func _pool(r: Dictionary, floor_: Dictionary, corner: Vector2i, tops: Dictionary, lamps: Array[Dictionary]) -> Dictionary:
	var best := {}
	var most := 3.0 if _goods(floor_, r.id) else 4.2
	for f: Dictionary in floor_.get("furniture", []):
		if f.room != r.id or not tops.has(f.id) or rank(f.tag) < 0 or (rank(f.tag) > 8 and not f.tag in ISLES):
			continue
		var near := INF
		for l in lamps:
			if l.room == r.id:
				near = minf(near, Vector2(l.at.x, l.at.z).distance_to(_middle(f, corner)))
		if near > most:
			most = near
			best = f
	if best.is_empty():
		return {}
	var out := _candle(best, corner, tops)
	out.power *= 0.7 if _goods(floor_, r.id) else 0.45
	return out


## What all lamps of a room together give a place in it.
static func sum_at(lamps: Array, room: Variant, p: Vector2) -> float:
	var n := 0.0
	for l: Dictionary in lamps:
		if l.room == room:
			n += at_place(l, p)
	return n


## How much of a lamp reaches a place on the floor plan (x, z), walls aside: the sum of shaders/world3d/light_grid.gdshader.
static func at_place(lamp: Dictionary, p: Vector2) -> float:
	var d := Vector2(lamp.at.x, lamp.at.z).distance_to(p)
	if d >= lamp.reach:
		return 0.0
	var k: float = d / lamp.reach
	return lamp.power * (1.0 - k * k) * (1.0 - k * k) / (1.0 + d * d / (lamp.flame * lamp.flame))


static func colour(lamp: Dictionary) -> Color:
	return (WARM if lamp.group == "A" else CANDLE).srgb_to_linear() * float(lamp.power)


static func _middle(f: Dictionary, corner: Vector2i) -> Vector2:
	return Vector2(f.cell - corner) + Vector2(f.size) * 0.5


static func _of_room(r: Dictionary, floor_: Dictionary, corner: Vector2i, from: Vector2i, tops: Dictionary, rim: Dictionary, fire: Dictionary) -> Dictionary:
	if not fire.is_empty():
		var k: Array = FIRES[fire.tag]
		var way: Vector2 = WAY[fire.facing]
		var p := _middle(fire, corner)
		return {"by": "fire", "group": "A", "at": Vector3(p.x + way.x * k[1], k[2], p.y + way.y * k[1]), "power": k[0], "flame": k[4], "size": k[3], "tag": fire.tag, "turn": 0.0,
			"piece": fire.id}
	var mid := Vector2.ZERO
	for c: Vector2i in r.cells:
		mid += Vector2(c - corner) + Vector2(0.5, 0.5)
	mid /= maxf(1.0, (r.cells as Array).size())
	var door := Vector2(from - corner) + Vector2(0.5, 0.5)
	var best := {}
	var least := INF
	for f: Dictionary in floor_.get("furniture", []):
		var nth := rank(f.tag)
		if f.room != r.id or nth < 0 or not tops.has(f.id):
			continue
		var p := _middle(f, corner)
		var cost := p.distance_to(mid) - 0.25 * p.distance_to(door) + (0.0 if nth < 9 else (1.5 if nth < 13 else 4.0))
		if cost < least:
			least = cost
			best = f
	if not best.is_empty() and rank(best.tag) < 13:
		return _candle(best, corner, tops)
	var hook := _hook(r, floor_, corner, mid, rim)
	if not hook.is_empty():
		return hook
	if best.is_empty():  # (a store room without a far wall: on what is stacked there, not on the floor)
		for f: Dictionary in floor_.get("furniture", []):
			if f.room == r.id and STACKS.has(f.tag) and float(tops.get(f.id, 0.0)) > 0.0 and _middle(f, corner).distance_to(mid) < least:
				least = _middle(f, corner).distance_to(mid)
				best = f
	if not best.is_empty():
		return _candle(best, corner, tops)
	for f: Dictionary in floor_.get("furniture", []):  # (its tall candlestick)
		if f.room == r.id and f.tag in STICKS:
			var p := _middle(f, corner)
			return {"by": "stick", "group": "B", "at": Vector3(p.x, 1.55, p.y), "power": 1.9, "flame": 2.2, "size": 1.0, "tag": f.tag, "turn": 0.0, "piece": f.id}
	return {"by": "candles", "group": "B", "at": Vector3(mid.x, 0.02, mid.y), "power": 1.25, "flame": 1.6, "size": 1.0, "tag": "", "turn": 0.0, "piece": -1}


static func _candle(f: Dictionary, corner: Vector2i, tops: Dictionary) -> Dictionary:
	var p := _middle(f, corner)
	return {"by": "candles", "group": "B", "at": Vector3(p.x, tops[f.id], p.y), "power": 2.7, "flame": 1.5, "size": 1.0, "tag": f.tag, "turn": 0.0, "piece": f.id}


## A lantern on one of the two walls the camera looks at (north and west), where nothing tall stands, as near the room's middle as it can.
static func _hook(r: Dictionary, floor_: Dictionary, corner: Vector2i, mid: Vector2, rim: Dictionary) -> Dictionary:
	var tall := {}
	for f: Dictionary in floor_.get("furniture", []):
		if TALL.has(f.tag):
			for y in f.size.y:
				for x in f.size.x:
					tall[f.cell + Vector2i(x, y)] = true
	var in_room := {}
	for c: Vector2i in r.cells:
		in_room[c] = true
	var in_house := rim.duplicate()
	for o: Dictionary in floor_.rooms:
		for c: Vector2i in o.cells:
			in_house[c] = true
	var best := {}
	var least := INF
	for c: Vector2i in r.cells:
		for n: Array in [[Vector2i(0, -1), 0.0], [Vector2i(-1, 0), 90.0]]:
			var back: Vector2i = c + n[0]  # the cell in the row that the wall is drawn behind
			if in_room.has(back) or tall.has(back) or tall.has(c) or not rim.has(back) or in_house.has(back + n[0]):
				continue
			var p := Vector2(back - corner) + Vector2(0.5, 0.5) + Vector2(n[0]) * 0.36
			var cost := p.distance_to(mid)
			if cost < least:
				least = cost
				var out := -Vector2(n[0])
				best = {"by": "lantern", "group": "B", "at": Vector3(p.x + out.x * 0.26, 1.72, p.y + out.y * 0.26), "power": 2.1, "flame": 1.7, "size": 1.0, "tag": "", "turn": n[1],
					"piece": -1, "hook": Vector3(p.x, 0.0, p.y)}
	return best
