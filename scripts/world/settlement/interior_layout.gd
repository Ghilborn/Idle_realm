class_name InteriorLayout
extends RefCounted
## Interior layout of one settlement building (roadmap 14.4, design §6.1a). Pure data, deterministic
## from hash([seed, building.id]). Rules: data/settlement/furniture.json; rooms and furniture tags per
## building type: data/settlement/building_types.json.
##
## Steps: footprint = building rect minus a 1-cell wall ring; stairs (when stories > 1); rooms by BSP
## split of the footprint, weighted by the type's min_cells (the public room takes the street door);
## interior doors on cell edges (a random spanning tree plus at most one extra link); furniture per
## room, every placement checked by a flood fill (all walkable cells and every door reachable, every
## piece reachable from a free side); then seats, beds, workstations and NPC anchors.
##
## Room walls are thin: they lie on the edges between cells of different rooms, and an interior door
## is the edge between `cell` and `to` (both cells stay clear). The street door `cell` is in the wall
## ring and `to` is the cell just inside. Only levels 0 and 1 are laid out (a third storey is roof
## and exterior height for now). Cellar rooms are not dug yet: they become optional ground rooms.
##
## Output (all cells are world cells):
##   {id, type, rect, empty, floors[], seats[], beds[], workstations{craft: []}, npc_anchors[],
##    dropped_rooms[], problems[], ms}
##   floor: {level, rooms[] {id, type, cells, rect, public, entry}, doors[] {id, cell, to, dir, between, kind},
##           stairs[] {id, cells, from_level, to_level, dir, foot, landing}, openings[],
##           furniture[] {id, tag, cell, size, facing, room, role_anchor, use_cell, staff_cell, craft}}

const FURNITURE_PATH := "res://data/settlement/furniture.json"
const TYPES_PATH := "res://data/settlement/building_types.json"
const DIRS: Array[Vector2i] = [Vector2i(0, -1), Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0)]
const DIR_NAMES: Array[String] = ["N", "E", "S", "W"]
const NONE := Vector2i(-1, -1)
const DEFAULT_SIZES := [[1, 1]]
const CAND_SAMPLE := 16  ## slots scored per piece in big rooms
const SEAT_WAYS_FROM := 9  ## layout version from which a bench in the wall row is slid onto (seat_ways); older worlds keep their seats as they are
const EXTRAS_FROM := 9  ## layout version from which a type's "extras" are set down once its rooms stand (_extras); older worlds keep their rooms as they are
const EXTRA_TRIES := 24
const FURNISH_FROM := 9  ## layout version from which a type with a file in FURNISH_DIR is furnished by it (_compose_room); older worlds keep their rooms as they are
const FLAW_TRIES := 8  ## so many dice for a composed room to come out without a bare corner; then the best will do
const FURNISH_DIR := "res://data/world3d/furnish/"
const MAX_TRIES := 10  ## best candidates flood-checked per piece

## Cell states on a floor grid.
const FREE := 0
const BLOCK := 1  ## furniture
const RESV := 2   ## walkable, kept clear (doors, stair foot, landing, staff gap)
const HOLE := 3   ## stairs (floor 0) or the opening above them (floor 1)
const SOFT := 4   ## walkable furniture (carpet, banner, ring)

static var _rules: Dictionary = {}
static var _types: Dictionary = {}
static var _furnish: Dictionary = {}  ## type -> its file in FURNISH_DIR, _common.json merged under it; {} when it has none
static var _furnish_lock := Mutex.new()  ## (houses are planned on other threads too)


## One storey being laid out, in building-local cells (0,0 = rect.position; the ring is wall).
class Floor:
	var level := 0
	var w := 0
	var h := 0
	var room_of := PackedInt32Array()
	var state := PackedByteArray()
	var rooms: Array = []
	var doors: Array = []
	var door_edges: Dictionary = {}
	var entry := Vector2i.ZERO
	var keep_clear: Array = []
	var pieces: Array = []
	var holes: Array = []
	var walkable := 0
	## The building's border row (its outer wall ring) as the kit draws it: floor on screen, the wall on its OUTER
	## edge. Furniture against an outer BACK wall (north or west) stands with its back row here, flush on the drawn
	## wall (owner 2026-12-07); nobody walks it. Per cell: index of the room in front of it, else -1.
	var wall_row := PackedInt32Array()

	func _init(lv: int, ww: int, hh: int) -> void:
		level = lv
		w = ww
		h = hh
		room_of.resize(w * h)
		room_of.fill(-1)
		state.resize(w * h)
		state.fill(0)


static func rules() -> Dictionary:
	if _rules.is_empty():
		_rules = GameData.load_json(FURNITURE_PATH)
		_types = GameData.load_json(TYPES_PATH).get("types", {})
	return _rules


static func type_def(type: String) -> Dictionary:
	rules()
	return BuildingShape.versioned(_types.get(type, {}))


## True when the turning stair fits a corner of the part holding the street door of `building` (a settlement
## building dict with rect, door, facing, and parts and notches when shaped): walls on its outer sides, the cell before
## its foot and the landing past its head inside (layout 8 on, owner 2026-12-20: every two-storey building fits one;
## SettlementLayout nudges or drops a shape that does not).
static func turn_stair_fits(building: Dictionary) -> bool:
	var rect: Rect2i = building.rect
	var W := rect.size.x
	var H := rect.size.y
	if W < 3 or H < 3:
		return false
	var inner := Rect2i(1, 1, W - 2, H - 2)
	var facing := maxi(0, DIR_NAMES.find(String(building.get("facing", "S"))))
	var dc: Vector2i = Vector2i(building.get("door", rect.position)) - rect.position
	match facing:
		0: dc = Vector2i(clampi(dc.x, 1, W - 2), 0)
		1: dc = Vector2i(W - 1, clampi(dc.y, 1, H - 2))
		2: dc = Vector2i(clampi(dc.x, 1, W - 2), H - 1)
		3: dc = Vector2i(0, clampi(dc.y, 1, H - 2))
	var entry := dc - DIRS[facing]
	var sc := _shape_context(building, rect, entry)
	if BuildingShape.is_shaped(building) and sc.is_empty():
		return false
	var main: Rect2i = sc.parts[sc.main] if not sc.is_empty() else inner
	var region: Array = sc.get("parts", [inner])
	return not _pick_stairs_flush(main, region, W, H, entry, RandomNumberGenerator.new()).is_empty()


static func generate(building: Dictionary, seed_value: int) -> Dictionary:
	var t0 := Time.get_ticks_usec()
	rules()
	var type := String(building.get("type", ""))
	var tdef: Dictionary = BuildingShape.versioned(_types.get(type, {}))
	var way := way_of(type, seed_value, int(building.get("id", 0)))
	var plan := furnish_plan(type, way)
	var plain := tdef
	if not plan.is_empty():
		tdef = _planned(tdef, plan, building)
		tdef["shut"] = plan.get("shut", [])
	var cfg: Dictionary = _rules.get("layout", {})
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([seed_value, int(building.get("id", 0))])
	var rect: Rect2i = building.rect
	var out := {"id": building.get("id", 0), "type": type, "rect": rect, "empty": false, "floors": [], "seats": [],
		"beds": [], "workstations": {}, "npc_anchors": [], "dropped_rooms": [], "problems": [], "ms": 0.0}
	if way != "":
		out["way"] = way  # (who lives here: Furnish hangs their things on the walls)
	var stories := int(building.get("stories", 1))
	var W := rect.size.x
	var H := rect.size.y
	var inner := Rect2i(1, 1, W - 2, H - 2)
	if stories <= 0 or tdef.is_empty() or inner.size.x < 1 or inner.size.y < 1:
		out.empty = true
		out.ms = (Time.get_ticks_usec() - t0) / 1000.0
		return out
	# The street door: a wall cell on the facing side (moved off a corner), and the cell inside it.
	var facing := maxi(0, DIR_NAMES.find(String(building.get("facing", "S"))))
	var dc: Vector2i = Vector2i(building.get("door", rect.position)) - rect.position
	match facing:
		0: dc = Vector2i(clampi(dc.x, 1, W - 2), 0)
		1: dc = Vector2i(W - 1, clampi(dc.y, 1, H - 2))
		2: dc = Vector2i(clampi(dc.x, 1, W - 2), H - 1)
		3: dc = Vector2i(0, clampi(dc.y, 1, H - 2))
	var entry := dc - DIRS[facing]
	var sc := _shape_context(building, rect, entry)
	if BuildingShape.is_shaped(building) and sc.is_empty():
		out.empty = true
		out.problems.append("shaped building: the street door is not inside its walls")
		out.ms = (Time.get_ticks_usec() - t0) / 1000.0
		return out
	# Rooms and furniture. A tight lot can leave a room too small or too cramped (a corridor round
	# the stairs) for a piece it must have, such as a bedroom's bed: then the floors are laid out
	# again with other dice and the best try is kept (one with nothing missing, else the fewest
	# missing pieces, then the fewest rooms dropped). The first try uses the building's own seed,
	# so buildings that fit at once are unchanged.
	var best := {}
	var tries := maxi(1, int(cfg.get("layout_tries", 8)))
	var pcfg: Dictionary = _rules.get("pieces", {})  # (the shared rules: a building's own stations do not add re-rolls)
	for room_tags: Variant in (tdef.get("furniture", {}) as Dictionary).values():
		for tg: Variant in room_tags:
			var pr: Dictionary = pcfg.get(String(tg), {})
			if String(pr.get("place", "")) == "set":
				tries = maxi(tries, int(cfg.get("set_layout_tries", 48)))  # (a forge must find its back wall: more dice)
			elif pr.get("wall_strict", false) and pr.get("required", false):
				tries = maxi(tries, int(cfg.get("station_layout_tries", 16)))  # (a station on a back wall: some more dice)
	for attempt in tries:
		var bid := int(building.get("id", 0))
		rng.seed = hash([seed_value, bid]) if attempt == 0 else hash([seed_value, bid, "retry", attempt])
		var sca := sc
		var keep_stairs := BuildingShape.layout_version >= int(cfg.get("stair_side_landing_before", 8))
		if not sc.is_empty() and attempt >= tries / 2 and not keep_stairs:
			sca = sc.duplicate()
			sca["no_stairs"] = true  # (a part too small for the stairs: one floor)
		# (layout 8 on, owner 2026-12-20: every two-storey building keeps its stairs; later tries take another corner)
		var a := _attempt(tdef, cfg, rng, W, H, inner, entry, stories, sca, keep_stairs and attempt > 0)
		if best.is_empty() or a.score < best.score:
			best = a
		if best.missing == 0 and int(best.get("moved", 0)) == 0 and not best.failed and (int(best.flaws) == 0 or attempt >= FLAW_TRIES):
			break
	# A trade's own stations must be there (owner 2026-12-08: every blacksmith has a forge, an anvil and a
	# smelter). Still missing one after the tries above: lay out again with only the stations in their rooms
	# (the lesser furniture there makes way), with more dice.
	var own: Array = tdef.get("stations", [])
	if not own.is_empty() and (int(best.get("missing", 0)) > 0 or bool(best.get("failed", false))):
		var lean := _stations_only(tdef, own)
		for attempt in int(cfg.get("station_rescue_tries", 64)):
			rng.seed = hash([seed_value, int(building.get("id", 0)), "stations", attempt])
			var keep := BuildingShape.layout_version >= int(cfg.get("stair_side_landing_before", 8))
			var a := _attempt(lean, cfg, rng, W, H, inner, entry, stories, sc if attempt < 32 or sc.is_empty() or keep else _no_stairs(sc),
				keep and attempt > 0)
			if a.score < best.score:
				best = a
			if a.missing == 0 and not a.failed:
				break
		# New worlds: every smithy has all three, whatever its shape (the owner). Then its workshop is one hall without a shop beside it.
		if tdef.has("composed") and (int(best.missing) > 0 or bool(best.failed)):
			var hall := _stations_only(plain, own)
			hall["rooms"] = (hall.rooms as Array).filter(func(r: Dictionary) -> bool: return (hall.furniture.get(r.type, []) as Array).any(func(t: Variant) -> bool: return own.has(t)))
			hall["wing_room"] = (hall.rooms as Array)[0].type  # (and its wing belongs to it: the smelter may stand there)
			if bool(plan.get("hall_full", false)):  # (the trades: once the station stands, the rest of the workshop comes round it)
				hall["composed"] = hall.get("composed", {})
				hall["own_pieces"] = plan.pieces
				for r: Dictionary in hall.rooms:
					if tdef.composed.has(r.type):
						hall.composed[r.type] = (tdef.composed[r.type] as Dictionary).duplicate(true)
						hall.composed[r.type].focal = []
			for attempt in int(cfg.get("station_rescue_tries", 64)):
				rng.seed = hash([seed_value, int(building.get("id", 0)), "hall", attempt])
				var a := _attempt(hall, cfg, rng, W, H, inner, entry, stories, sc, attempt > 0)
				if not a.failed and own.all(func(t: Variant) -> bool: return (a.floors[0] as Floor).pieces.any(func(q: Dictionary) -> bool: return q.tag == t)):
					a.missing = 0
					a.score = 0
					a.problems = []
				if a.score < best.score:
					best = a
				if a.missing == 0 and not a.failed:
					break
	var extras: Array = tdef.get("extras", [])
	if BuildingShape.layout_version >= EXTRAS_FROM and not extras.is_empty() and not best.floors.is_empty():
		# Room for all a trade keeps: other dice are tried too, as long as the rooms come out no worse without it.
		var dice := hash([seed_value, int(building.get("id", 0)), "extras"])
		var got := _extras(best.floors[0], extras, dice)
		for attempt in EXTRA_TRIES:
			if got == (1 << extras.size()) - 1:
				break
			rng.seed = hash([dice, attempt])
			var a := _attempt(tdef, cfg, rng, W, H, inner, entry, stories, sc, BuildingShape.layout_version >= int(cfg.get("stair_side_landing_before", 8)))
			if a.floors.is_empty() or a.score > best.score:
				continue
			var more := _extras(a.floors[0], extras, dice)
			if more > got:
				best = a
				got = more
	out.dropped_rooms = best.dropped_rooms
	out.problems = best.problems
	if best.floors.is_empty():
		out.empty = true
		out.ms = (Time.get_ticks_usec() - t0) / 1000.0
		return out
	var floors: Array = best.floors
	var stair: Dictionary = best.stair
	rng.state = best.rng_state
	# Output.
	var off := rect.position
	var stair_out := {}
	if floors.size() > 1:
		stair_out = {"id": 0, "cells": _world(stair.cells, off), "from_level": 0, "to_level": 1, "dir": DIR_NAMES[stair.dir],
			"foot": stair.foot + off, "landing": stair.landing + off}
		if stair.has("turn"):
			stair_out["turn"] = DIR_NAMES[stair.turn]
		if stair.has("foot_in"):
			stair_out["foot_in"] = stair.foot_in + off
			stair_out["landing_in"] = stair.landing_in + off
			if bool(stair.get("side_landing", false)):
				stair_out["side_landing"] = true
	for fl: Floor in floors:
		out.floors.append(_floor_out(fl, off, stair_out, dc, facing))
		if way != "":
			out.floors[-1]["way"] = way
	if plan.has("shut"):
		_open_rooms(out, plan.shut)
	_collect_roles(floors, out, off)
	if BuildingShape.layout_version >= SEAT_WAYS_FROM:
		seat_ways(out)
	_npc_anchors(floors, tdef, out, off, rng)
	out.ms = (Time.get_ticks_usec() - t0) / 1000.0
	return out


## What a trade keeps beside its stations: the type's `extras`, [[room, tag], ...] in order of worth (the smithy's bellows, trough, coal and
## swords). They go into the finished ground floor `fl`, where nothing gives way for them: best into the row of the back walls, where nobody
## walks, else against a wall inside, else ("loose") free on the floor. Never before a station or counter, on a cell somebody uses a piece
## from, or where it would cut the room; what finds no such place is left out. Rules of a piece (furniture.json): "side_of": the piece at
## whose end it stands, in line; "off": best away from this one; "within": [tag, cells], no farther off than that; "near_all": as near as may
## be to all of these. -> which found a place, the first counting most: 0b1101 = all but the second.
static func _extras(fl: Floor, extras: Array, dice: int) -> int:
	var rng := RandomNumberGenerator.new()
	rng.seed = dice
	var got := 0
	var next := 0
	for q: Dictionary in fl.pieces:
		next = maxi(next, int(q.id) + 1)
	var ways := _ways(fl)
	for want: Array in extras:
		got <<= 1
		var tag := String(want[1])
		if fl.pieces.any(func(q: Dictionary) -> bool: return q.tag == tag and fl.rooms[q.room].type == want[0]):
			got |= 1  # (a composed room has it already: "beside")
			continue
		var rule: Dictionary = _rules.get("pieces", {}).get(tag, {})
		var kept := {}  # (cells somebody works on or stands at to use something)
		for q: Dictionary in fl.pieces:
			kept[_access_cell(fl, q)] = true
			if q.role == "workstation" or q.role == "counter":
				for c: Vector2i in _front_row(Rect2i(q.pos, q.size), q.facing):
					kept[c] = true
			if q.tag == "anvil":
				for d in DIRS:
					kept[q.pos + d] = true
		var cands: Array = []
		for ri in fl.rooms.size():
			if String(fl.rooms[ri].type) != String(want[0]):
				continue
			var R: Rect2i = (fl.rooms[ri].rect as Rect2i).grow(1)
			for y in range(maxi(R.position.y, 0), mini(R.end.y, fl.h)):
				for x in range(maxi(R.position.x, 0), mini(R.end.x, fl.w)):
					var c := Vector2i(x, y)
					var i := y * fl.w + x
					var in_row: bool = fl.wall_row[i] == ri
					if fl.state[i] != FREE or kept.has(c) or not (in_row or fl.room_of[i] == ri):
						continue
					for f: int in [2, 1]:
						var back := c - DIRS[f]
						if not _in_room(fl, ri, c + DIRS[f]):
							continue
						var s := _extra_worth(fl, ri, rule, c, f)
						# (its back to a wall whose face the player sees; never a step off the drawn wall)
						var free := not in_row and (_in_room(fl, ri, back) or fl.wall_row[back.y * fl.w + back.x] == ri)
						if s <= -100.0 or (not in_row and rule.get("back_wall_only", false)) or (free and not rule.get("loose", false)):
							continue
						cands.append({"c": c, "f": f, "ri": ri, "free": free, "s": s + (4.0 if in_row else (-6.0 if free else 0.0)) + rng.randf() * 0.5})
		cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.s > b.s)
		for k: Dictionary in cands:
			var p := {"tag": tag, "room": k.ri, "blocks": true, "role": "", "craft": "", "gap": [], "kids": 0, "pos": k.c, "size": Vector2i.ONE, "facing": k.f, "id": next}
			var host := _piece_of(fl, k.ri, String(rule.get("side_of", "")))
			if not host.is_empty() and (k.c.x > host.pos.x if k.f == 2 else k.c.y < host.pos.y):
				p.flip = true  # (its other end toward the forge)
			if k.free:
				p.loose = true
			_apply(fl, p)
			var now := _ways(fl)
			if _room_ok(fl, k.ri) and _no_longer(ways, now):
				ways[next] = now.get(next, 0)
				next += 1
				got |= 1
				break
			_revert(fl, p)
	return got


## How many steps it is from the entry to where each piece is used: id -> steps.
static func _ways(fl: Floor) -> Dictionary:
	var w := fl.w
	var e := fl.entry.y * w + fl.entry.x
	var steps := {e: 0}
	var todo := PackedInt32Array([e])
	var at := 0
	while at < todo.size():
		var i := todo[at]
		at += 1
		for d in DIRS:
			var c := Vector2i(i % w, i / w) + d
			var j := c.y * w + c.x
			if c.x < 0 or c.y < 0 or c.x >= w or c.y >= fl.h or steps.has(j) or fl.room_of[j] < 0 or not _walk(fl.state[j]) \
					or (fl.room_of[j] != fl.room_of[i] and not fl.door_edges.has(mini(i, j) * 100000 + maxi(i, j))):
				continue
			steps[j] = steps[i] + 1
			todo.append(j)
	var out := {}
	for p: Dictionary in fl.pieces:
		var use := _access_cell(fl, p)
		if use != NONE:
			out[p.id] = steps.get(use.y * w + use.x, 1 << 20)
	return out


static func _no_longer(before: Dictionary, after: Dictionary) -> bool:
	for id: int in before:
		if int(after.get(id, 1 << 20)) > int(before[id]) + 1:
			return false
	return true


static func _piece_of(fl: Floor, ri: int, tag: String) -> Dictionary:
	for q: Dictionary in fl.pieces:
		if q.tag == tag and q.room == ri:
			return q
	return {}


## How well a one-cell piece with this rule would stand at c, facing f; -100 or less: not at all.
static func _extra_worth(fl: Floor, ri: int, rule: Dictionary, c: Vector2i, f: int) -> float:
	var s := 0.0
	var r := Rect2i(c, Vector2i.ONE)
	if rule.has("side_of"):
		var host := _piece_of(fl, ri, String(rule.side_of))
		if host.is_empty() or host.facing != f:
			return -100.0
		var hr := Rect2i(host.pos, host.size)
		var along := f % 2 == 0
		var in_line: bool = (c.y >= hr.position.y and c.y < hr.end.y) if along else (c.x >= hr.position.x and c.x < hr.end.x)
		if not in_line or _rect_dist(hr, r) != 1:
			return -100.0
		var shy := _piece_of(fl, ri, String(rule.get("off", "")))
		if not shy.is_empty():
			s += minf(_rect_dist(Rect2i(shy.pos, shy.size), r), 4.0)
	if rule.has("within"):
		var to := _piece_of(fl, ri, String(rule.within[0]))
		var far := 99 if to.is_empty() else _rect_dist(Rect2i(to.pos, to.size), r)
		if far > int(rule.within[1]):
			return -100.0
		s -= far
	for tag: String in rule.get("near_all", []):
		var to := _piece_of(fl, ri, tag)
		if not to.is_empty():
			s -= _rect_dist(Rect2i(to.pos, to.size), r)
	for d: Dictionary in fl.doors:
		s -= 2.0 if maxi(absi(d.a.x - c.x), absi(d.a.y - c.y)) <= 1 or maxi(absi(d.b.x - c.x), absi(d.b.y - c.y)) <= 1 else 0.0
	return s


## One try at the rooms and furniture of every floor, with `rng` as it stands. Returns {floors
## (empty: the ground floor did not fit), stair, missing (required pieces that found no place),
## failed (a floor could not be laid out), score (lower is better), dropped_rooms, problems,
## rng_state}.
static func _attempt(tdef: Dictionary, cfg: Dictionary, rng: RandomNumberGenerator, W: int, H: int,
		inner: Rect2i, entry: Vector2i, stories: int, sc: Dictionary = {}, stair_vary := false) -> Dictionary:
	var out := {"dropped_rooms": [], "problems": []}
	if tdef.has("wing_room"):
		cfg = cfg.duplicate()
		cfg["wing_room"] = tdef["wing_room"]
	if tdef.has("max_room_cells"):  # (a big tavern's taproom is one hall, not a taproom and storerooms)
		cfg = cfg.duplicate()
		cfg["max_room_cells"] = tdef["max_room_cells"]
	if not sc.is_empty():
		inner = sc.parts[sc.main]  # (the main part: it holds the street door and the stairs)
	var ground: Array = []
	var upper: Array = []
	var upper_default: Array = cfg.get("upper_by_default", [])
	var back_rooms := {}  # (rooms with a station that stands only on a wall facing SW or SE: given a back corner)
	var pcfg := _pieces_for(tdef)
	var furn_by_room: Dictionary = tdef.get("furniture", {})
	for rt: String in furn_by_room:
		for tg: Variant in furn_by_room[rt]:
			var pr: Dictionary = pcfg.get(String(tg), {})
			if pr.get("wall_strict", false) and pr.get("required", false):
				back_rooms[rt] = true
	for spec: Dictionary in tdef.get("rooms", []):
		var optional := bool(spec.get("optional", false))
		if optional and rng.randf() > float(cfg.get("optional_room_chance", 0.7)):
			continue
		var fl := String(spec.get("floor", ""))
		var up := fl == "upper" or (fl == "" and upper_default.has(spec.type))
		var n := 1 if optional else int(spec.get("count", 1))
		for k in n:
			var back := back_rooms.has(String(spec.type))
			var item := {"type": String(spec.type), "optional": optional or fl == "cellar", "back": back, "min": int(spec.get("min_cells", 4)),
				"weight": float(spec.get("min_cells", 4)) * (float(cfg.get("back_room_share", 1.5)) if back else 1.0)}
			if spec.has("corner"):
				item["corner"] = spec.corner
			if up:
				upper.append(item)
			else:
				ground.append(item)
	var stair := {}
	if stories > 1 and not bool(sc.get("no_stairs", false)):
		stair = _pick_stairs(inner, entry, rng, cfg, sc.get("parts", []), W, H, stair_vary)
	if stair.is_empty():
		if not bool(tdef.get("drop_upper_without_stairs", false)):  # (a big tavern's guest rooms never share its taproom floor)
			ground.append_array(upper)
		upper = []
	var ctx := {"next_room": 0, "next_door": 1, "next_piece": 0, "budget": 0, "split_failed": false, "missing": 0}
	var failed := false
	var floors: Array = []
	var f0 := Floor.new(0, W, H)
	var keep0: Array = []
	if not stair.is_empty():
		for c: Vector2i in stair.cells:
			f0.state[c.y * W + c.x] = HOLE
		f0.holes = stair.cells
		var foot_in: Vector2i = stair.get("foot_in", stair.foot)
		f0.keep_clear = [foot_in]
		if foot_in != stair.foot:
			f0.state[stair.foot.y * W + stair.foot.x] = RESV  # (the cell before the foot in a back wall's border row)
		if stair.has("turn"):
			var nook: Vector2i = stair.cells[0] + DIRS[stair.turn]  # (the open cell inside the turn, by the handrail: kept clear)
			if inner.has_point(nook):
				f0.keep_clear.append(nook)
		if stair.has("landing_in"):
			# (the head's art reaches over the cell under the landing: nothing stands there on the ground floor)
			if stair.landing_in != stair.landing:
				f0.state[stair.landing.y * W + stair.landing.x] = RESV
			else:
				f0.keep_clear.append(stair.landing)
		keep0 = [_bbox(stair.cells + [foot_in])]
	var shared: Array = []
	var main_items := ground
	if not sc.is_empty():
		var main_clear: Array = sc.clear.get(sc.main, [])
		f0.keep_clear.append_array(main_clear)
		for c: Vector2i in main_clear:
			keep0.append(Rect2i(c, Vector2i.ONE))
		shared = _share_items(ground, sc)
		main_items = shared[sc.main]
	if not _layout_floor(f0, inner, main_items, entry, keep0, rng, cfg, out, ctx):
		out.problems.append("ground floor could not be laid out")
		return {"floors": [], "stair": stair, "missing": 0, "flaws": 0, "failed": true, "score": 1 << 30,
			"dropped_rooms": out.dropped_rooms, "problems": out.problems, "rng_state": rng.state}
	if not sc.is_empty():
		for pi in sc.parts.size():
			if pi == sc.main:
				continue
			var pf := Floor.new(0, W, H)
			var pclear: Array = sc.clear.get(pi, [])
			pf.keep_clear = pclear.duplicate()
			var pkeep: Array = []
			for c: Vector2i in pclear:
				pkeep.append(Rect2i(c, Vector2i.ONE))
			if not _layout_floor(pf, sc.parts[pi], shared[pi], sc.entries[pi], pkeep, rng, cfg, out, ctx):
				out.problems.append("a wing could not be laid out")
				return {"floors": [], "stair": stair, "missing": 0, "flaws": 0, "failed": true, "score": 1 << 30,
					"dropped_rooms": out.dropped_rooms, "problems": out.problems, "rng_state": rng.state}
			_merge_floor(f0, pf, sc.parts[pi])
		_join_parts(f0, sc, ctx)
	floors.append(f0)
	if not stair.is_empty():
		var f1 := Floor.new(1, W, H)
		for c: Vector2i in stair.cells:
			f1.state[c.y * W + c.x] = HOLE
		f1.holes = stair.cells
		if upper.is_empty():
			upper = [{"type": String(cfg.get("empty_upper_room", "loft")), "weight": 4.0, "optional": false}]
		var landing_in: Vector2i = stair.get("landing_in", stair.landing)
		if landing_in != stair.landing:
			f1.state[stair.landing.y * W + stair.landing.x] = RESV  # (the landing in a back wall's border row)
		if _layout_floor(f1, inner, upper, landing_in, [_bbox(stair.cells + [landing_in])], rng, cfg, out, ctx):
			if not sc.is_empty() and tdef.has("composed"):
				_upper_wings(f1, sc, tdef.get("shut", []), rng, cfg, out, ctx)
			floors.append(f1)
		else:
			out.problems.append("upper floor could not be laid out")
			failed = true
	# Furniture.
	var furn: Dictionary = tdef.get("furniture", {})
	var extra: Dictionary = cfg.get("extra_room_furniture", {})
	var pieces_cfg := pcfg
	var craft_service := ""
	for s: String in tdef.get("services", []):
		if s.begins_with("craft:"):
			craft_service = s.trim_prefix("craft:")
			break
	ctx["upstairs"] = floors.size() > 1
	for fl: Floor in floors:
		_mark_wall_rows(fl)
	_place_sets(floors[0], furn, pieces_cfg, rng, ctx, craft_service, out)
	if tdef.has("composed"):
		_other_rooms(floors, tdef)
		_room_for_the_light(floors[0], tdef, pieces_cfg, rng)
		_room_in_front(floors[0], tdef.get("shut", []), tdef, floors.slice(1).any(func(f: Floor) -> bool: return f.rooms.any(func(r: Dictionary) -> bool: return r.type == "bedroom")))
		if not (tdef.get("move_all", []) as Array).is_empty():
			_room_for_the_light(floors[0], tdef, pieces_cfg, rng)  # (once more: a room with walls of its own may have changed places with one of them)
		if tdef.get("merge", false):
			for fl: Floor in floors:
				_merge_rooms(fl, tdef.get("shut", []))
	for fl: Floor in floors:
		for ri in fl.rooms.size():
			var rt := String(fl.rooms[ri].type)
			var tags: Array = furn.get(rt, extra.get(rt, []))
			if (tdef.get("composed", {}) as Dictionary).has(rt):
				_compose_room(fl, ri, tdef.composed[rt], pieces_cfg, rng, ctx, craft_service, out)
				continue
			_furnish_room(fl, ri, tags, pieces_cfg, cfg, rng, ctx, craft_service, out)
			if (tdef.get("after", {}) as Dictionary).has(rt):
				RoomSets.compose(fl, ri, tdef.after[rt], pieces_cfg, ctx)
	for rt: Variant in out.dropped_rooms:
		if back_rooms.has(String(rt)):
			ctx.missing += 1  # (a room left out with its required station, the tailor's loom room: other dice)
	var score: int = (1000 if failed else 0) + int(ctx.missing) * 100 + int(ctx.get("moved", 0)) * 20 + out.dropped_rooms.size()
	score += int(ctx.get("flaws", 0)) * 3
	if stories > 1 and floors.size() < 2 and BuildingShape.layout_version >= int(cfg.get("stair_side_landing_before", 8)):
		score += 500  # (no stairs: one floor only when every try with stairs fails)
	return {"floors": floors, "stair": stair, "missing": ctx.missing, "moved": int(ctx.get("moved", 0)), "flaws": int(ctx.get("flaws", 0)), "failed": failed, "score": score,
		"dropped_rooms": out.dropped_rooms, "problems": out.problems, "rng_state": rng.state}


## The upper floor over the wings of a shaped building: a room each, of the kind of the largest open room of the main part, joined as below.
static func _upper_wings(f1: Floor, sc: Dictionary, shut: Array, rng: RandomNumberGenerator, cfg: Dictionary, out: Dictionary, ctx: Dictionary) -> void:
	var type := "loft"
	var most := 0
	for r: Dictionary in f1.rooms:
		var n: int = r.cells.size() + (0 if r.type in shut else 1000)
		if n > most:
			most = n
			type = r.type
	for pi in sc.parts.size():
		if pi == sc.main:
			continue
		var pf := Floor.new(1, f1.w, f1.h)
		var clear: Array = sc.clear.get(pi, [])
		pf.keep_clear = clear.duplicate()
		if _layout_floor(pf, sc.parts[pi], [{"type": type, "weight": 4.0, "optional": false}], sc.entries[pi], clear.map(func(c: Vector2i) -> Rect2i: return Rect2i(c, Vector2i.ONE)), rng, cfg, out, ctx):
			_merge_floor(f1, pf, sc.parts[pi])
	_join_parts(f1, sc, ctx)


# --- Shaped buildings (L, T, U, court: roadmap 14.12 B1) -----------------------------------------

## For a building with `parts`: the inner parts (building-local cells inside the walls, abutting
## each other: the border between two is a thin room wall with a door), which one holds the street
## entry, the door tree {pa, pb, a, b} (every part joined to the main one), each part's entry
## cell and the cells it must keep clear. {} for plain rectangles (or no usable entry).
static func _shape_context(building: Dictionary, rect: Rect2i, entry: Vector2i) -> Dictionary:
	if not BuildingShape.is_shaped(building):
		return {}
	var notches: Array = []
	for n in building.get("notches", []):
		notches.append(Rect2i(Rect2i(n).position - rect.position, Rect2i(n).size))
	var parts: Array = BuildingShape.inner_region(Rect2i(Vector2i.ZERO, rect.size), notches)
	var main := BuildingShape.part_of(parts, entry)
	if main < 0:
		return {}
	var pairs: Dictionary = {}  # Vector2i(i, j) -> [[a, b], ...] with a in part i, b in part j (i < j)
	for j: Dictionary in BuildingShape.inner_joins(parts):
		var lo: int = mini(j.pa, j.pb)
		var hi: int = maxi(j.pa, j.pb)
		var key := Vector2i(lo, hi)
		if not pairs.has(key):
			pairs[key] = []
		pairs[key].append([j.a, j.b] if j.pa == lo else [j.b, j.a])
	var joins: Array = []
	var seen := {main: true}
	var queue: Array = [main]
	var entries := {main: entry}
	var clear := {}
	while not queue.is_empty():
		var i: int = queue.pop_front()
		for k in parts.size():
			if seen.has(k):
				continue
			var key := Vector2i(mini(i, k), maxi(i, k))
			if not pairs.has(key):
				continue
			var list: Array = pairs[key]
			var pr: Array = list[list.size() / 2]
			var a: Vector2i = pr[0] if i < k else pr[1]  # in part i
			var b: Vector2i = pr[1] if i < k else pr[0]  # in part k
			joins.append({"pa": i, "pb": k, "a": a, "b": b})
			seen[k] = true
			queue.append(k)
			entries[k] = b
			for q in [[i, a], [k, b]]:
				if not clear.has(q[0]):
					clear[q[0]] = []
				clear[q[0]].append(q[1])
	if seen.size() != parts.size():
		return {}
	return {"parts": parts, "main": main, "joins": joins, "entries": entries, "clear": clear}


## The ground-floor room items shared out over the parts by area: item lists per part index (the
## main part first takes the front of the list: the public room).
static func _share_items(items: Array, sc: Dictionary) -> Array:
	var parts: Array = sc.parts
	var order: Array = [sc.main]
	for i in parts.size():
		if i != sc.main:
			order.append(i)
	var total_area := 0
	for r: Rect2i in parts:
		total_area += r.get_area()
	var total_w := 0.0
	for it: Dictionary in items:
		total_w += float(it.weight)
	var out: Array = []
	out.resize(parts.size())
	for i in parts.size():
		out[i] = []
	var at := 0
	var acc := 0.0
	var area_acc := 0.0
	for oi in order.size():
		var pi: int = order[oi]
		area_acc += float((parts[pi] as Rect2i).get_area())
		var target := total_w * area_acc / float(total_area)
		var last := oi == order.size() - 1
		while at < items.size() and (last or acc < target - 0.001):
			out[pi].append(items[at])
			acc += float(items[at].weight)
			at += 1
	return out


## Copies the rooms, cells and doors laid out on `src` (a floor of the same grid, one inner part)
## into `dst`.
static func _merge_floor(dst: Floor, src: Floor, part: Rect2i) -> void:
	var base := dst.rooms.size()
	for y in range(part.position.y, part.end.y):
		for x in range(part.position.x, part.end.x):
			var i := y * dst.w + x
			dst.state[i] = src.state[i]
			dst.room_of[i] = src.room_of[i] + base if src.room_of[i] >= 0 else -1
	for r: Dictionary in src.rooms:
		r.public = false
		dst.rooms.append(r)
	for d: Dictionary in src.doors:
		d.ra += base
		d.rb += base
		dst.doors.append(d)
		var ia: int = d.a.y * dst.w + d.a.x
		var ib: int = d.b.y * dst.w + d.b.x
		dst.door_edges[mini(ia, ib) * 100000 + maxi(ia, ib)] = true
	dst.keep_clear.append_array(src.keep_clear)
	dst.walkable += src.walkable
	dst.holes.append_array(src.holes)


## Doors on the borders between the parts (thin walls: the door is the edge between two cells).
static func _join_parts(fl: Floor, sc: Dictionary, ctx: Dictionary) -> void:
	for j: Dictionary in sc.joins:
		var ia: int = j.a.y * fl.w + j.a.x
		var ib: int = j.b.y * fl.w + j.b.x
		fl.doors.append({"id": ctx.next_door, "a": j.a, "b": j.b, "ra": fl.room_of[ia], "rb": fl.room_of[ib]})
		ctx.next_door += 1
		fl.door_edges[mini(ia, ib) * 100000 + maxi(ia, ib)] = true
		for c: Vector2i in [j.a, j.b]:
			fl.state[c.y * fl.w + c.x] = RESV


# --- Stairs ---------------------------------------------------------------------------------------

## The stairs of a two-storey floor: the turning stair (owner 2026-12-20: every indoor stair turns, in a corner,
## against the walls) where a corner fits one, else (cfg stair_turn false) the old straight run.
static func _pick_stairs(inner: Rect2i, entry: Vector2i, rng: RandomNumberGenerator, cfg: Dictionary, others: Array = [],
		W := 0, H := 0, vary := false) -> Dictionary:
	if bool(cfg.get("stair_turn", true)):
		var region: Array = others if not others.is_empty() else [inner]
		var st := _pick_stairs_flush(inner, region, W, H, entry, rng, vary)
		if not st.is_empty() or BuildingShape.layout_version >= int(cfg.get("stair_side_landing_before", 8)):
			return st
		# (saves laid out before layout 8 keep their buildings: where no corner takes the stair flush, it stands in the
		# room as before, a narrow part stepping off the top sideways)
		return _pick_stairs_turn(inner, entry, rng, others, true)
	return _pick_stairs_straight(inner, entry, rng, cfg, others)


## The turning stair flush on the walls (owner 2026-12-20: no gap between stair and wall). The kit draws the back walls
## (north, west) on the outer edge of the building's border row, so a stair against one stands IN that row (as furniture
## does), its outer side on the drawn wall; a front wall (south, east) is a cut-away stub drawn over its row, so a stair
## against one stands in the room cell before it. Each cell of the 2 x 2 corner is: "in" (a cell of the main part
## `inner`), "ring" (the border row of a back wall: in the building, in no inner part, outside past its north or west
## side) or neither. Every stair cell, the cell before the foot and the landing past the head are "in" or "ring"; every
## outer side is the drawn wall: outside past a ring cell, a front stub past an "in" one. At least `stair_back_walls`
## outer walls are back walls (the back corner first). The foot and the landing get their room cell (foot_in,
## landing_in: themselves when "in", else the room cell in front of them).
## `vary`: any fitting place, picked by the dice (a later layout try, when the best place left a station or room out).
static func _pick_stairs_flush(inner: Rect2i, region: Array, W: int, H: int, entry: Vector2i, rng: RandomNumberGenerator,
		vary := false) -> Dictionary:
	if W <= 0 or H <= 0:
		W = inner.end.x + 1
		H = inner.end.y + 1
	var N := Vector2i(0, -1)
	var Wd := Vector2i(-1, 0)
	var in_region := func(c: Vector2i) -> bool:
		return BuildingShape.contains(region, c)
	var outside := func(c: Vector2i) -> bool:  # (off the grid or in a notch: no inner cell within one step, diagonals too)
		if c.x < 0 or c.y < 0 or c.x >= W or c.y >= H:
			return true
		for dy in [-1, 0, 1]:
			for dx in [-1, 0, 1]:
				if in_region.call(c + Vector2i(dx, dy)):
					return false
		return true
	var is_ring := func(c: Vector2i) -> bool:  # a back wall's border row cell (never the street door beside the entry)
		if c.x < 0 or c.y < 0 or c.x >= W or c.y >= H or in_region.call(c) or outside.call(c):
			return false
		if absi(c.x - entry.x) + absi(c.y - entry.y) <= 1:
			return false
		if outside.call(c + Vector2i(0, 1)) or outside.call(c + Vector2i(1, 0)):
			return false  # (the corner where a back wall meets a front stub: the stub is drawn over it)
		return outside.call(c + N) or outside.call(c + Wd)
	var usable := func(c: Vector2i) -> bool:
		return inner.has_point(c) or is_ring.call(c)
	var walled := func(c: Vector2i, v: Vector2i) -> int:  # 2: a back wall, 1: a front stub, 0: no wall (a gap or a wing)
		var o := c + v
		if is_ring.call(c):
			if v == N or v == Wd:
				return 2 if outside.call(o) else 0
			return 1 if not in_region.call(o) and not outside.call(o) else 0  # (along a back wall up to a front stub)
		if v == N or v == Wd:
			return 0  # (an "in" cell's north or west neighbour is room or the ring row: a gap)
		if in_region.call(o) or outside.call(o):
			return 0
		return 1
	var room_cell := func(c: Vector2i) -> Vector2i:  # the room cell in front of a ring cell
		if inner.has_point(c):
			return c
		for v: Vector2i in [Vector2i(0, 1), Vector2i(1, 0)]:
			if inner.has_point(c + v):
				return c + v
		return Vector2i(-1, -1)
	var need_backs := int(_rules.get("layout", {}).get("stair_back_walls", 1))
	var best := {}
	var best_score := -INF
	for ky in range(inner.position.y - 1, inner.end.y + 1):
		for kx in range(inner.position.x - 1, inner.end.x + 1):
			var k := Vector2i(kx, ky)
			if not usable.call(k):
				continue
			for d in 4:
				var dv := DIRS[d]
				for t in [(d + 1) % 4, (d + 3) % 4]:
					var tv := DIRS[t]
					var foot_c := k - dv
					var head := k + tv
					var foot := k - dv * 2
					var landing := k + tv * 2
					var ok := true
					for c in [foot_c, head, foot, landing]:
						if not usable.call(c):
							ok = false
					if not ok:
						continue
					var cells: Array = [foot_c, k, head]
					if cells.has(entry) or foot == entry or landing == entry:
						continue
					var foot_in: Vector2i = room_cell.call(foot)
					var landing_in: Vector2i = room_cell.call(landing)
					if foot_in.x < 0 or landing_in.x < 0 or cells.has(foot_in) or cells.has(landing_in):
						continue
					var backs := 0
					for e: Array in [[k, dv], [k, -tv], [foot_c, -tv], [head, dv]]:
						var w: int = walled.call(e[0], e[1])
						if w == 0:
							ok = false
							break
						backs += int(w == 2)
					if not ok or backs < need_backs * 2:
						continue  # (stair_back_walls counts walls: each wall holds two of the four outer sides)
					var score := 50.0 * backs + float(absi(k.x - entry.x) + absi(k.y - entry.y)) + rng.randf() * (1000.0 if vary else 1.5)
					if absi(foot_in.x - entry.x) + absi(foot_in.y - entry.y) <= 1:
						score -= 3.0
					if score > best_score:
						best_score = score
						best = {"cells": cells, "dir": d, "turn": t, "side": (t + 2) % 4, "foot": foot, "landing": landing,
							"foot_in": foot_in, "landing_in": landing_in}
	return best


## A turning stair over three cells of a room corner (kit v4 sheet stairs4_l): the foot cell climbing d along one
## wall, the turn cell in the corner, the head cell climbing t along the other wall. Its outer sides stand against
## the two walls; the fourth cell of the 2 x 2 (inside the turn) stays open floor. Walked in from the cell before the
## foot, left at the top onto the upper floor's cell past the head (the landing).
static func _pick_stairs_turn(inner: Rect2i, entry: Vector2i, rng: RandomNumberGenerator, others: Array = [], side_ok := false) -> Dictionary:
	var best := {}
	var best_score := -INF
	# (layout 8 on: only in the back corner, its outer sides on the north and west walls the kit draws; the front walls are
	# cut-away stubs with nothing in their row)
	var back_only := BuildingShape.layout_version >= int(_rules.get("layout", {}).get("stair_back_corner_from", 8))
	for d in 4:
		var dv := DIRS[d]
		for t in [(d + 1) % 4, (d + 3) % 4]:
			var tv := DIRS[t]
			var backs := int(dv == Vector2i(0, -1) or dv == Vector2i(-1, 0)) + int(tv == Vector2i(0, 1) or tv == Vector2i(1, 0))
			if back_only and backs < int(_rules.get("layout", {}).get("stair_back_walls", 2)):
				continue
			# the corner: the wall past it in d and behind it in -t
			var k := Vector2i(
				inner.end.x - 1 if dv.x > 0 else (inner.position.x if dv.x < 0 else (inner.position.x if tv.x > 0 else inner.end.x - 1)),
				inner.end.y - 1 if dv.y > 0 else (inner.position.y if dv.y < 0 else (inner.position.y if tv.y > 0 else inner.end.y - 1)))
			var foot_c := k - dv
			var head := k + tv
			var foot := k - dv * 2
			var landing := k + tv * 2
			var side_landing := false
			if not inner.has_point(landing) and side_ok:
				landing = head - dv  # (a narrow part: step off the top sideways, over the cell inside the turn)
				side_landing = true
			var ok := true
			for c in [foot_c, head, foot, landing]:
				if not inner.has_point(c):
					ok = false
			if not ok:
				continue
			var cells: Array = [foot_c, k, head]
			if cells.has(entry) or foot == entry or landing == entry:
				continue
			var walled := true
			for c in [k + dv, k - tv, foot_c - tv, head + dv]:
				if BuildingShape.contains(others, c):
					walled = false  # (a shaped building: that side runs into a wing, not a wall)
			if not walled:
				continue
			var score := float(absi(k.x - entry.x) + absi(k.y - entry.y)) + rng.randf() * 1.5
			if absi(foot.x - entry.x) + absi(foot.y - entry.y) <= 1:
				score -= 3.0
			if side_landing:
				score -= 100.0  # (only where no corner lets the top step lead straight on)
			if back_only:
				score += 50.0 * backs  # (the back corner first)
			if score > best_score:
				best_score = score
				best = {"cells": cells, "dir": d, "turn": t, "side": (t + 2) % 4, "foot": foot, "landing": landing, "side_landing": side_landing}
	return best


## A straight 1-wide run hugging a side wall, its top step against an end wall. Rising dir d, side s.
static func _pick_stairs_straight(inner: Rect2i, entry: Vector2i, rng: RandomNumberGenerator, cfg: Dictionary, others: Array = []) -> Dictionary:
	var best := {}
	var best_score := -INF
	for d in 4:
		var dv := DIRS[d]
		var along := inner.size.y if d % 2 == 0 else inner.size.x
		var across := inner.size.x if d % 2 == 0 else inner.size.y
		if across < 2:
			continue
		var length := int(cfg.get("stair_long", 3)) if along >= 5 else int(cfg.get("stair_short", 2))
		if along < length + 1:
			continue
		for s in [(d + 1) % 4, (d + 3) % 4]:
			var sv := DIRS[s]
			var top := Vector2i(
				inner.end.x - 1 if (dv.x > 0 or sv.x > 0) else inner.position.x,
				inner.end.y - 1 if (dv.y > 0 or sv.y > 0) else inner.position.y)
			var cells: Array = []
			for k in range(length - 1, -1, -1):
				cells.append(top - dv * k)  # bottom first
			var foot: Vector2i = top - dv * length
			var landing: Vector2i = top - sv
			if cells.has(entry) or foot == entry or landing == entry:
				continue
			if BuildingShape.contains(others, top + dv):
				continue  # (a shaped building: the top step runs into a wing, not a wall)
			var mid: Vector2i = cells[cells.size() / 2]
			var score := float(absi(mid.x - entry.x) + absi(mid.y - entry.y)) + rng.randf() * 1.5
			if absi(foot.x - entry.x) + absi(foot.y - entry.y) <= 1:
				score -= 3.0
			if score > best_score:
				best_score = score
				best = {"cells": cells, "dir": d, "side": s, "foot": foot, "landing": landing}
	return best


# --- Rooms ----------------------------------------------------------------------------------------

static func _layout_floor(fl: Floor, inner: Rect2i, items_in: Array, entry: Vector2i, keep: Array,
		rng: RandomNumberGenerator, cfg: Dictionary, out: Dictionary, ctx: Dictionary) -> bool:
	fl.entry = entry
	var items := items_in.duplicate(true)
	if items.is_empty():
		items = [{"type": String(cfg.get("wing_room", "living_room")), "weight": 4.0, "optional": false}]
	if fl.level == 0:
		var pubs: Array = cfg.get("public_rooms", [])
		for k in items.size():
			if pubs.has(items[k].type):
				items.push_front(items.pop_at(k))
				break
	var area := 0
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			if fl.state[y * fl.w + x] != HOLE:
				area += 1
	# Big floors with few rooms get filler rooms (castle upper floor: more than the royal chambers).
	var fillers: Array = cfg.get("filler_rooms", {}).get("ground" if fl.level == 0 else "upper", [])
	var max_cells := int(cfg.get("max_room_cells", 48))
	var nf := 0
	while not fillers.is_empty() and items.size() < int(cfg.get("max_rooms", 10)) and area > max_cells * items.size():
		items.append({"type": String(fillers[nf % fillers.size()]), "weight": 9.0, "optional": true})
		nf += 1
	var min_cells := int(cfg.get("min_room_cells", 4))
	while items.size() > 1 and items.size() * min_cells > area:
		_drop_room(items, out)
	while true:
		for attempt in 4:
			if attempt > 0 and ctx.split_failed:
				break  # the split itself failed: these rooms do not fit, drop one
			if _try_partition(fl, inner, items, keep, rng, cfg, ctx):
				for r: Dictionary in fl.rooms:
					r.id = ctx.next_room
					ctx.next_room += 1
				for d: Dictionary in fl.doors:
					d.id = ctx.next_door
					ctx.next_door += 1
				return true
		if items.size() <= 1:
			return false
		_drop_room(items, out)
	return false


static func _drop_room(items: Array, out: Dictionary) -> void:
	var k := -1
	for j in range(items.size() - 1, 0, -1):
		if items[j].optional:
			k = j
			break
	if k < 0:
		k = items.size() - 1
	out.dropped_rooms.append(items[k].type)
	items.remove_at(k)


static func _try_partition(fl: Floor, inner: Rect2i, items: Array, keep: Array, rng: RandomNumberGenerator,
		cfg: Dictionary, ctx: Dictionary) -> bool:
	# Reset.
	fl.rooms = []
	fl.doors = []
	fl.door_edges = {}
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var i := y * fl.w + x
			fl.room_of[i] = -1
			if fl.state[i] != HOLE:
				fl.state[i] = FREE
	var leaves: Array = []
	ctx.budget = 60
	ctx.split_failed = false
	leaves = _corner_room(fl, inner, items, keep, rng)
	var bitten: Array = [leaves[1][0]] if not leaves.is_empty() else []  # (the first room goes round the one in its corner)
	if leaves.is_empty() and not _split(fl, inner, items, fl.entry, keep, rng, cfg, leaves, ctx):
		ctx.split_failed = true
		return false
	for li in leaves.size():
		var r: Rect2i = leaves[li][0]
		var cells: Array = []
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				if li == 0 and not bitten.is_empty() and (bitten[0] as Rect2i).has_point(Vector2i(x, y)):
					continue
				var i := y * fl.w + x
				fl.room_of[i] = li
				if fl.state[i] != HOLE:
					cells.append(Vector2i(x, y))
		fl.rooms.append({"id": -1, "type": leaves[li][1].type, "rect": r, "cells": cells, "public": false,
			"entry": NONE, "resv": [], "walk": cells.size(), "pieces": [], "item": leaves[li][1]})
	var start := fl.room_of[fl.entry.y * fl.w + fl.entry.x]
	if start < 0:
		return false
	fl.rooms[start].public = true
	_back_swap(fl, start)
	fl.rooms[start].entry = fl.entry
	for r: Dictionary in fl.rooms:
		if r.cells.size() < (1 if fl.rooms.size() == 1 else 2) or not _room_connected(fl, r):
			return false
	if not _connect_rooms(fl, inner, start, rng, cfg, ctx):
		return false
	# Keep doors, the entry and the stair foot/landing clear.
	var clear: Array = [fl.entry]
	clear.append_array(fl.keep_clear)
	for d: Dictionary in fl.doors:
		clear.append(d.a)
		clear.append(d.b)
	for c: Vector2i in clear:
		var i := c.y * fl.w + c.x
		if fl.state[i] == HOLE or fl.room_of[i] < 0:
			return false
		fl.state[i] = RESV
		var rr: Dictionary = fl.rooms[fl.room_of[i]]
		if not rr.resv.has(c):
			rr.resv.append(c)
	fl.walkable = 0
	for r: Dictionary in fl.rooms:
		fl.walkable += r.cells.size()
	return true  # each room is connected and the doors form a spanning tree, so the floor is too


## The owner's pictures (27 December): the bedroom stands in the corner towards the viewer, so that its two inner walls are behind it, and the rest of the
## floor is one room round it. "corner": the sizes it may have, the best first. -> [[rect, item], ...] as _split gives them, [] when it does not fit.
static func _corner_room(fl: Floor, inner: Rect2i, items: Array, keep: Array, rng: RandomNumberGenerator) -> Array:
	if items.size() != 2 or not items[1].has("corner"):
		return []
	var fits: Array = []
	for size: Array in items[1].corner:
		var r := Rect2i(inner.end - Vector2i(size[0], size[1]), Vector2i(size[0], size[1]))
		var side := inner.size - r.size
		if side.x == 1 or side.x < 0 or side.y < 3 or inner.get_area() - r.get_area() < int(items[0].get("min", 4)):
			continue
		if r.grow(1).has_point(fl.entry) or keep.any(func(k: Rect2i) -> bool: return r.grow(1).intersects(k)):
			continue
		fits.append(r)
	if fits.is_empty():
		return []
	return [[inner, items[0]], [fits[mini(rng.randi_range(0, 3) / 2, fits.size() - 1)], items[1]]]


## tdef with every room that holds one of `own` (the building's stations) furnished with its stations and other
## required pieces only (the Mages Guild's cauldron stays): the lesser furniture there makes way.
static func _stations_only(tdef: Dictionary, own: Array) -> Dictionary:
	var lean := tdef.duplicate(true)
	# (Optional rooms are left out too: their floor goes to the rooms that must hold the stations.)
	lean["rooms"] = (lean.get("rooms", []) as Array).filter(func(r: Dictionary) -> bool: return not bool(r.get("optional", false)))
	var furn: Dictionary = lean.get("furniture", {})
	var pieces: Dictionary = _rules.get("pieces", {})
	var keep := func(t: Variant) -> bool: return own.has(t) or bool((pieces.get(String(t), {}) as Dictionary).get("required", false))
	for rt: String in furn:
		var tags: Array = furn[rt]
		if tags.any(func(t: Variant) -> bool: return own.has(t)):
			furn[rt] = tags.filter(keep)
			if (lean.get("composed", {}) as Dictionary).has(rt):  # (the same for a room that is composed)
				var all: Dictionary = lean.composed[rt]
				lean.composed[rt] = {"focal": all.get("focal", []), "stations": all.get("stations", []), "lean": true}
	return lean


static func _no_stairs(sc: Dictionary) -> Dictionary:
	var s := sc.duplicate()
	s["no_stairs"] = true
	return s


## The piece rules for building type tdef: its own trade stations ("stations" in building_types.json, the carpenter's
## workbench) are required there, though optional elsewhere (owner 2026-12-08: every trade has its station).
static func _pieces_for(tdef: Dictionary) -> Dictionary:
	var base: Dictionary = _rules.get("pieces", {})
	if tdef.has("own_pieces"):
		base = base.duplicate()
		base.merge(tdef.own_pieces, true)
	var own: Array = tdef.get("stations", [])
	var ovr: Dictionary = tdef.get("piece_overrides", {})
	if own.is_empty() and ovr.is_empty():
		return base
	var res := base.duplicate()
	for tg: String in ovr:
		var r0: Dictionary = (base.get(tg, {}) as Dictionary).duplicate()
		r0.merge(ovr[tg], true)
		res[tg] = r0
	for tg: Variant in own:
		var r: Dictionary = (base.get(String(tg), {}) as Dictionary).duplicate()
		r["required"] = true
		res[String(tg)] = r
	return res


## A room whose station stands only on a wall facing SW or SE (the bakehouse's oven, the laboratory's table) trades
## places with another room when it has no back wall of the building and that room has one (owner 2026-12-08): the
## stations go on the back walls the player sees, without laying the floor out again.
static func _back_swap(fl: Floor, start: int) -> void:
	for i in fl.rooms.size():
		var a: Dictionary = fl.rooms[i]
		if i == start or not bool(a.item.get("back", false)) or _touches_back(a.rect):
			continue
		for j in fl.rooms.size():
			var b: Dictionary = fl.rooms[j]
			if j == start or bool(b.item.get("back", false)) or not _touches_back(b.rect):
				continue
			if b.cells.size() < int(a.item.get("min", 4)) or a.cells.size() < int(b.item.get("min", 4)):
				continue
			var t: String = a.type
			a.type = b.type
			b.type = t
			var it: Dictionary = a.item
			a.item = b.item
			b.item = it
			break


## True when room rect r reaches the building's back (north or west) wall: its border row is the wall row.
static func _touches_back(r: Rect2i) -> bool:
	return r.position.y <= 1 or r.position.x <= 1


static func _split(fl: Floor, r: Rect2i, items: Array, entry: Vector2i, keep: Array, rng: RandomNumberGenerator,
		cfg: Dictionary, out: Array, ctx: Dictionary) -> bool:
	if items.size() == 1:
		out.append([r, items[0]])
		return true
	ctx.budget -= 1
	if ctx.budget <= 0:
		return false
	var min_side := int(cfg.get("min_room_side", 2))
	var min_cells := int(cfg.get("min_room_cells", 4))
	var total := 0.0
	for it: Dictionary in items:
		total += float(it.weight)
	var ks: Array = []
	var acc := 0.0
	for k in range(1, items.size()):
		acc += float(items[k - 1].weight)
		ks.append([absf(acc / total - 0.5), k, acc / total])
	ks.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var axes: Array = [0, 1] if r.size.x > r.size.y or (r.size.x == r.size.y and rng.randf() < 0.5) else [1, 0]
	var e := _clamp_to(r, entry)
	for kk: Array in ks:
		var k: int = kk[1]
		for ax: int in axes:
			var length := r.size.x if ax == 0 else r.size.y
			var other := r.size.y if ax == 0 else r.size.x
			if length < 2 * min_side:
				continue
			# Floor cells (not stair holes) before each cut position along this axis.
			var cum := _usable_prefix(fl, r, ax)
			var usable: int = cum[length]
			var has_holes := usable < length * other
			# The first group (holding the public room) goes to the side with the entry.
			var frac := float(kk[2])
			var epos := (e.x - r.position.x) if ax == 0 else (e.y - r.position.y)
			var first_low := epos + 0.5 <= length * frac or epos + 0.5 <= length * 0.5
			var low_frac := frac if first_low else 1.0 - frac
			var low_n := k if first_low else items.size() - k
			var want := clampf(low_frac + rng.randf_range(-0.07, 0.07), 0.0, 1.0)
			var cut := roundi(length * want)
			if has_holes:
				cut = _cut_for_share(cum, want * usable)  # share out floor cells, not rect area
			cut = maxi(cut, epos + 1) if first_low else mini(cut, epos)  # keep the entry on the first group's side
			cut = _fix_cut(cut, r, ax, keep, min_side, length)
			if cut < 0:
				continue
			if cum[cut] < min_cells * low_n or usable - cum[cut] < min_cells * (items.size() - low_n):
				continue
			var a := Rect2i(r.position, Vector2i(cut, other)) if ax == 0 else Rect2i(r.position, Vector2i(other, cut))
			var b := Rect2i(r.position + Vector2i(cut, 0), Vector2i(length - cut, other)) if ax == 0 \
				else Rect2i(r.position + Vector2i(0, cut), Vector2i(other, length - cut))
			var near := a if first_low else b
			var far := b if first_low else a
			if not near.has_point(e):
				continue
			var mark := out.size()
			if _split(fl, near, items.slice(0, k), e, keep, rng, cfg, out, ctx) \
					and _split(fl, far, items.slice(k), _clamp_to(far, e), keep, rng, cfg, out, ctx):
				return true
			out.resize(mark)
	return false


## cum[c] = floor cells (not HOLE) of r in the first c columns (ax 0) or rows (ax 1); cum[length] is all.
static func _usable_prefix(fl: Floor, r: Rect2i, ax: int) -> PackedInt32Array:
	var length := r.size.x if ax == 0 else r.size.y
	var other := r.size.y if ax == 0 else r.size.x
	var cum := PackedInt32Array()
	cum.resize(length + 1)
	cum[0] = 0
	for c in length:
		var n := 0
		for o in other:
			var x := r.position.x + (c if ax == 0 else o)
			var y := r.position.y + (o if ax == 0 else c)
			if fl.state[y * fl.w + x] != HOLE:
				n += 1
		cum[c + 1] = cum[c] + n
	return cum


## The cut whose floor-cell count on the low side is closest to `share` (ties: the higher cut, as roundi).
static func _cut_for_share(cum: PackedInt32Array, share: float) -> int:
	var best := 0
	var best_d := INF
	for c in cum.size():
		var d := absf(cum[c] - share)
		if d <= best_d + 0.0001:
			best_d = minf(d, best_d)
			best = c
	return best


## Moves a cut so it never runs through a keep box (the stair run with its foot or landing).
static func _fix_cut(cut: int, r: Rect2i, ax: int, keep: Array, min_side: int, length: int) -> int:
	cut = clampi(cut, min_side, length - min_side)
	var base := r.position.x if ax == 0 else r.position.y
	for kb: Rect2i in keep:
		if not kb.intersects(r):
			continue
		var lo := (kb.position.x if ax == 0 else kb.position.y) - base
		var hi := lo + (kb.size.x if ax == 0 else kb.size.y)
		if cut > lo and cut < hi:
			var ok_lo := lo >= min_side and lo <= length - min_side
			var ok_hi := hi >= min_side and hi <= length - min_side
			if ok_lo and (not ok_hi or cut - lo <= hi - cut):
				cut = lo
			elif ok_hi:
				cut = hi
			else:
				return -1
	return cut


static func _room_connected(fl: Floor, r: Dictionary) -> bool:
	var cells: Array = r.cells
	if cells.is_empty():
		return false
	var w := fl.w
	var n := w * fl.h
	var e: int = cells[0].y * w + cells[0].x
	var ri := fl.room_of[e]
	var seen := PackedByteArray()
	seen.resize(n)
	var room_of := fl.room_of
	var state := fl.state
	var stack := PackedInt32Array([e])
	seen[e] = 1
	var count := 1
	while not stack.is_empty():
		var i := stack[stack.size() - 1]
		stack.remove_at(stack.size() - 1)
		var x := i % w
		for d in 4:
			var j := -1
			match d:
				0: j = i - w
				1: j = i + 1 if x + 1 < w else -1
				2: j = i + w
				3: j = i - 1 if x > 0 else -1
			if j < 0 or j >= n or seen[j] == 1 or room_of[j] != ri or state[j] == HOLE:
				continue
			seen[j] = 1
			count += 1
			stack.append(j)
	return count == cells.size()


static func _connect_rooms(fl: Floor, inner: Rect2i, start: int, rng: RandomNumberGenerator, cfg: Dictionary, ctx: Dictionary) -> bool:
	var n := fl.rooms.size()
	if n == 1:
		return true
	var edges := {}
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var i := y * fl.w + x
			if fl.state[i] == HOLE:
				continue
			for dv: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				var c := Vector2i(x, y) + dv
				if not inner.has_point(c):
					continue
				var j := c.y * fl.w + c.x
				if fl.state[j] == HOLE or fl.room_of[i] == fl.room_of[j]:
					continue
				var ra := fl.room_of[i]
				var rb := fl.room_of[j]
				var key := mini(ra, rb) * 1000 + maxi(ra, rb)
				if not edges.has(key):
					edges[key] = []
				edges[key].append([Vector2i(x, y), c])
	var visited := {start: true}
	var used := {}
	while visited.size() < n:
		var frontier: Array = []
		for key: int in edges:
			if visited.has(key / 1000) != visited.has(key % 1000):
				frontier.append(key)
		if frontier.is_empty():
			return false
		frontier.sort()
		var key: int = frontier[rng.randi_range(0, frontier.size() - 1)]
		used[key] = true
		var child := key % 1000 if visited.has(key / 1000) else key / 1000
		visited[child] = true
		var door := _add_door(fl, edges[key], rng, ctx)
		fl.rooms[child].entry = door.a if fl.room_of[door.a.y * fl.w + door.a.x] == child else door.b
	if rng.randf() < float(cfg.get("extra_link_chance", 0.5)):
		var spare: Array = []
		for key: int in edges:
			if not used.has(key) and edges[key].size() >= 2:
				spare.append(key)
		if not spare.is_empty():
			spare.sort()
			_add_door(fl, edges[spare[rng.randi_range(0, spare.size() - 1)]], rng, ctx)
	return true


static func _add_door(fl: Floor, pairs: Array, rng: RandomNumberGenerator, ctx: Dictionary) -> Dictionary:
	var k := pairs.size() / 2
	if pairs.size() > 3:
		k = clampi(k + rng.randi_range(-1, 1), 1, pairs.size() - 2)
	if fl.rooms.any(func(r: Dictionary) -> bool: return r.item.has("corner")):  # (its door in the side wall, toward the viewer: the back wall is the bed's)
		var aside: Array = range(pairs.size()).filter(func(i: int) -> bool: return pairs[i][0].y == pairs[i][1].y)
		k = aside[-1] if not aside.is_empty() else 0
	var a: Vector2i = pairs[k][0]
	var b: Vector2i = pairs[k][1]
	var ia := a.y * fl.w + a.x
	var ib := b.y * fl.w + b.x
	var door := {"id": -1, "a": a, "b": b, "ra": fl.room_of[ia], "rb": fl.room_of[ib]}
	fl.doors.append(door)
	fl.door_edges[mini(ia, ib) * 100000 + maxi(ia, ib)] = true
	return door


# --- Walkability ----------------------------------------------------------------------------------

static func _walk(s: int) -> bool:
	return s == FREE or s == RESV or s == SOFT


## True when every walkable cell of room ri is reachable from the room's entry and every blocking
## piece in it has a walkable cell beside it. Doors, the entry and the stair ends are kept clear and
## the whole floor was checked once after the split (_flood_ok), so this keeps the floor connected.
static func _room_ok(fl: Floor, ri: int) -> bool:
	var room: Dictionary = fl.rooms[ri]
	var w := fl.w
	var n := w * fl.h
	var e: int = room.entry.y * w + room.entry.x
	if not _walk(fl.state[e]):
		return false
	var stamp := 1
	var seen := PackedByteArray()
	seen.resize(n)
	var room_of := fl.room_of
	var state := fl.state
	var stack := PackedInt32Array([e])
	seen[e] = stamp
	var count := 1
	while not stack.is_empty():
		var i := stack[stack.size() - 1]
		stack.remove_at(stack.size() - 1)
		var x := i % w
		for d in 4:
			var j := -1
			match d:
				0: j = i - w
				1: j = i + 1 if x + 1 < w else -1
				2: j = i + w
				3: j = i - 1 if x > 0 else -1
			if j < 0 or j >= n or seen[j] == stamp or room_of[j] != ri:
				continue
			var st := state[j]
			if st == BLOCK or st == HOLE:
				continue
			seen[j] = stamp
			count += 1
			stack.append(j)
	if count != room.walk:
		return false
	for p: Dictionary in room.pieces:
		if p.blocks and not _has_access(fl, p):
			return false
	return true


## A cheap sufficient test after placing p: the walkable cells round it (same room) form one unbroken
## arc, so nothing was cut off; p and its neighbours still have a free side. False means "not sure".
static func _quick_ok(fl: Floor, ri: int, p: Dictionary) -> bool:
	if not p.blocks:
		return true
	var r := Rect2i(p.pos, p.size)
	var x0 := r.position.x - 1
	var y0 := r.position.y - 1
	var x1 := r.end.x
	var y1 := r.end.y
	var w := fl.w
	var h := fl.h
	var room_of := fl.room_of
	var state := fl.state
	# Ring cells clockwise from the top-left corner (-1: off the grid, closed; a piece in the wall row has its
	# ring partly outside the building).
	var ring := PackedInt32Array()
	for x in range(x0, x1 + 1):
		ring.append(_idx(x, y0, w, h))
	for y in range(y0 + 1, y1 + 1):
		ring.append(_idx(x1, y, w, h))
	for x in range(x1 - 1, x0 - 1, -1):
		ring.append(_idx(x, y1, w, h))
	for y in range(y1 - 1, y0, -1):
		ring.append(_idx(x0, y, w, h))
	var n := ring.size()
	var arcs := 0
	var open := 0
	var prev := false
	var first := false
	var side_open := false
	for k in n:
		var i := ring[k]
		var o := i >= 0 and room_of[i] == ri and state[i] != BLOCK and state[i] != HOLE
		if k == 0:
			first = o
		elif o and not prev:
			arcs += 1
		if o:
			open += 1
			# Orthogonal neighbours of the piece are the ring cells that are not corners.
			var cx := i % w
			var cy := i / w
			if (cx == x0 or cx == x1) != (cy == y0 or cy == y1):
				side_open = true
		prev = o
	if first and not prev:
		arcs += 1
	if open == n:
		arcs = 1
	if arcs != 1 or not side_open:
		return false
	for q: Dictionary in fl.rooms[ri].pieces:
		if q != p and q.blocks and _rect_dist(r, Rect2i(q.pos, q.size)) <= 2 and not _has_access(fl, q):
			return false
	return true


static func _idx(x: int, y: int, w: int, h: int) -> int:
	return y * w + x if x >= 0 and y >= 0 and x < w and y < h else -1


static func _has_access(fl: Floor, p: Dictionary) -> bool:
	var r := Rect2i(p.pos, p.size)
	for x in range(r.position.x, r.end.x):
		if _open_cell(fl, x, r.position.y - 1, p.room) or _open_cell(fl, x, r.end.y, p.room):
			return true
	for y in range(r.position.y, r.end.y):
		if _open_cell(fl, r.position.x - 1, y, p.room) or _open_cell(fl, r.end.x, y, p.room):
			return true
	return false


static func _open_cell(fl: Floor, x: int, y: int, ri: int) -> bool:
	if x < 0 or y < 0 or x >= fl.w or y >= fl.h:
		return false
	var i := y * fl.w + x
	return fl.room_of[i] == ri and _walk(fl.state[i])


## True when every walkable cell is reachable from the floor's entry (so every door, the stair foot
## and the landing are) and every blocking piece has a reachable cell beside it in its room.
static func _flood_ok(fl: Floor) -> bool:

	var w := fl.w
	var seen := PackedByteArray()
	seen.resize(w * fl.h)
	var e := fl.entry.y * w + fl.entry.x
	if not _walk(fl.state[e]):
		return false
	var stack := PackedInt32Array([e])
	seen[e] = 1
	var count := 1
	while not stack.is_empty():
		var i := stack[stack.size() - 1]
		stack.remove_at(stack.size() - 1)
		var x := i % w
		var ri := fl.room_of[i]
		for d in 4:
			var j := -1
			match d:
				0: j = i - w if i >= w else -1
				1: j = i + 1 if x + 1 < w else -1
				2: j = i + w if i + w < w * fl.h else -1
				3: j = i - 1 if x > 0 else -1
			if j < 0 or seen[j] == 1 or fl.room_of[j] < 0 or not _walk(fl.state[j]):
				continue
			if fl.room_of[j] != ri and not fl.door_edges.has(mini(i, j) * 100000 + maxi(i, j)):
				continue
			seen[j] = 1
			count += 1
			stack.append(j)
	if count != fl.walkable:
		return false
	for p: Dictionary in fl.pieces:
		if p.blocks and _access_cell(fl, p) == NONE:
			return false
	return true


## A walkable cell beside the piece in its room, preferring its front.
static func _access_cell(fl: Floor, p: Dictionary) -> Vector2i:
	var r := Rect2i(p.pos, p.size)
	var fv := DIRS[p.facing]
	var fronts: Array = []
	var others: Array = []
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			for d in 4:
				var n := Vector2i(x, y) + DIRS[d]
				if r.has_point(n) or n.x < 0 or n.y < 0 or n.x >= fl.w or n.y >= fl.h:
					continue
				var i := n.y * fl.w + n.x
				if fl.room_of[i] != p.room or not _walk(fl.state[i]):
					continue
				if DIRS[d] == fv:
					fronts.append(n)
				else:
					others.append(n)
	if not fronts.is_empty():
		return fronts[fronts.size() / 2]
	if not others.is_empty():
		return others[0]
	return NONE


# --- Furniture ------------------------------------------------------------------------------------

static func _furnish_room(fl: Floor, ri: int, tags: Array, pieces_cfg: Dictionary, cfg: Dictionary,
		rng: RandomNumberGenerator, ctx: Dictionary, craft_service: String, out: Dictionary) -> void:
	var room: Dictionary = fl.rooms[ri]
	var ordered: Array = []
	for pass_i in 4:
		for tag: String in tags:
			var rule: Dictionary = pieces_cfg.get(tag, {})
			var req := bool(rule.get("required", false))
			var beside := String(rule.get("place", "")) == "beside"
			var corner := String(rule.get("place", "")) == "front_corner"  # (after the piece it stands beside)
			if (pass_i == 0 and req and not corner) or (pass_i == 1 and corner) or (pass_i == 2 and not req and not beside) or (pass_i == 3 and not req and beside):
				ordered.append(tag)
	var max_fill := float(cfg.get("max_fill", 0.5))
	var ncells: int = room.cells.size()
	for tag: String in ordered:
		var rule: Dictionary = BuildingShape.versioned(pieces_cfg.get(tag, {"sizes": [[1, 1]], "place": "wall"}))
		var req := bool(rule.get("required", false))
		var mx := int(rule.get("max", 1))
		var mn := int(rule.get("min", 1 if req else 0))
		var target := mx
		if rule.has("per_cells"):
			target = clampi(maxi(1, ncells / int(rule.per_cells)), mn, mx)
		var placed := 0
		var pl := String(rule.get("place", ""))
		if (pl == "front_corner" or pl == "set") and fl.pieces.any(func(q: Dictionary) -> bool: return q.tag == tag):
			continue  # (laid down already as one set, before the rest: _place_sets)
		if pl == "set":
			continue  # (_place_sets found no spot for it: counted missing there)
		var uniq := bool(rule.get("unique", false))
		if uniq and (ctx.get("unique", {}) as Dictionary).has(tag):
			continue  # (one of each station in a building, owner 2026-12-07: another room already has it)
		for k in target:
			if not (req and k < mn) and _room_fill(fl, ri) >= max_fill * ncells:
				break
			if not _place_one(fl, ri, tag, rule, rng, ctx, craft_service):
				break
			placed += 1
		if uniq and placed > 0:
			if not ctx.has("unique"):
				ctx["unique"] = {}
			ctx["unique"][tag] = true
		if req and (placed == 0 or (placed < mn and bool(rule.get("strict_min", false)))):
			ctx.missing += 1
			out.problems.append("no %s in %s (floor %d, %d cells)" % [tag, room.type, fl.level, ncells])


# --- Composed rooms (layout version 9, S3-37) --------------------------------------------------------

## How this type's rooms are furnished in new worlds, {} when they are furnished as before (an older world, or no file). The file:
##   "layout": the rooms, as in building_types.json; "from_cells", "to_cells": only in a house whose ground floor has so many cells; "stories": 1 or 2 (or more), "shaped": with wings or without;
##   "wing_room": what a wing is that gets none of these; "extras": in place of the type's own (_extras);
##   "rooms": {room type: {focal, group, by_fire, stations, corners, walls, small, fill}}, lists of furniture tags, see _compose_room;
##   "pieces": rules of its own for some tags, over furniture.json; "clutter": what only the picture shows (Furnish).
## Homes of one plan differ by who lives in them: "ways" of the plan ([{"way": name, "often": n, "rooms": ..., "sides": ...}]). They take turns
## from house to house, so that neighbours live differently. "" where a type knows only one way.
static func way_of(type: String, seed_value: int, id: int) -> String:
	var ways: Array = furnish_plan(type).get("ways", [])
	var turns: Array[String] = []
	for w: Dictionary in ways:
		for k in int(w.get("often", 1)):
			turns.append(String(w.way))
	return "" if turns.is_empty() else turns[posmod(id * 3 + hash(seed_value), turns.size())]


static func furnish_plan(type: String, way := "") -> Dictionary:
	if way != "":
		var key := type + "#" + way
		_furnish_lock.lock()
		var known: Dictionary = _furnish.get(key, {})
		_furnish_lock.unlock()
		if not known.is_empty() or BuildingShape.layout_version < FURNISH_FROM:
			return known if BuildingShape.layout_version >= FURNISH_FROM else {}
		var own := furnish_plan(type).duplicate(true)
		for w: Dictionary in own.get("ways", []):
			if w.way == way:
				for room: String in w.get("rooms", {}):
					(own.rooms[room] as Dictionary).merge(w.rooms[room], true)
				for room: String in own.rooms:
					if w.has("signs"):
						own.rooms[room]["signs"] = w.signs if room != "bedroom" else (w.signs as Array).filter(func(t: String) -> bool: return String(own.pieces.get(t, {}).get("place", "wall")) == "wall" or t == "dress_form")
				for room: String in w.get("sides", {}):
					(own.clutter.sides as Dictionary)[room] = w.sides[room]
		_furnish_lock.lock()
		_furnish[key] = own
		_furnish_lock.unlock()
		return own
	if BuildingShape.layout_version < FURNISH_FROM or type.begins_with("_"):
		return {}
	_furnish_lock.lock()
	if not _furnish.has(type):
		var file := FURNISH_DIR + type + ".json"
		var plan: Dictionary = {}
		if FileAccess.file_exists(file):
			var common := GameData.load_json(FURNISH_DIR + "_common.json")
			plan = GameData.load_json(file)
			for part: String in ["pieces", "clutter"]:
				var all: Dictionary = (common.get(part, {}) as Dictionary).duplicate()
				all.merge(plan.get(part, {}), true)
				plan[part] = all
			plan["common"] = common
		_furnish[type] = plan
	var out: Dictionary = _furnish[type]
	_furnish_lock.unlock()
	return out


## `tdef` with the rooms and pieces of its plan.
static func _planned(tdef: Dictionary, plan: Dictionary, building: Dictionary) -> Dictionary:
	var out := tdef.duplicate()
	if plan.has("layout"):
		var cells := 0
		for part: Rect2i in BuildingShape.parts_of(building):
			cells += maxi(part.size.x - 2, 1) * maxi(part.size.y - 2, 1)
		out["rooms"] = (plan.layout as Array).filter(func(r: Dictionary) -> bool: return cells >= int(r.get("from_cells", 0)) and cells < int(r.get("to_cells", 1 << 20)) \
				and (not r.has("shaped") or BuildingShape.is_shaped(building) == bool(r.shaped)) and (not r.has("stories") or mini(int(building.get("stories", 1)), 2) == int(r.stories)))
	out["own_pieces"] = plan.pieces
	if plan.has("after"):  # (its rooms are laid out as ever; then their walls are lined)
		out["after"] = plan.after
		return out
	out["composed"] = plan.rooms
	for part: String in ["wing_room", "extras", "max_room_cells", "move_all", "instead", "once", "upstairs", "biggest", "merge"]:
		if plan.has(part):
			out[part] = plan[part]
	return out


## Furnishes a room as a picture is composed (GUIDE.md 6.1, 6.4): first the one light, on a back wall at the end of the longest view from the
## door; the main group within three cells of it; the stations; something tall in every corner that has a back wall; the way through is kept
## free; the walls are filled from the back corner outward; small things last. Nothing stands with its back to a front wall.
static func _compose_room(fl: Floor, ri: int, want: Dictionary, pieces_cfg: Dictionary, rng: RandomNumberGenerator, ctx: Dictionary,
		craft_service: String, out: Dictionary) -> void:
	var room: Dictionary = fl.rooms[ri]
	var most := float(room.cells.size()) * float(want.get("fill", 0.45))
	ctx["notch_ok"] = want.has("corners_on")
	var put := func(tag: String, worth: Callable) -> Dictionary:
		var rule: Dictionary = pieces_cfg.get(tag, {"sizes": [[1, 1]], "place": "wall"})
		if rule.get("unique", false) and fl.pieces.any(func(q: Dictionary) -> bool: return q.tag == tag):
			return {}
		return fl.pieces[-1] if _put(fl, ri, tag, rule, rng, ctx, craft_service, worth) else {}
	# The light.
	var focal := {}
	for tag: String in want.get("focal", []):
		focal = _piece_of(fl, ri, tag)  # (a forge stands already: _place_sets)
		if focal.is_empty():
			focal = put.call(tag, func(c: Dictionary) -> float: return _focal_worth(fl, ri, c) + (_one_end_open(fl, ri, c) if tag == "counter" else _in_the_middle(fl, ri, c) if want.has("aisle") else 0.0))
		if focal.is_empty() and pieces_cfg.get(tag, {}).get("required", false) and _place_one(fl, ri, tag, pieces_cfg[tag], rng, ctx, craft_service):
			focal = fl.pieces[-1]  # (no back wall for it, a counter in a narrow wing: as before)
		if not focal.is_empty():
			break
	if focal.is_empty() and not (want.get("focal", []) as Array).is_empty() and pieces_cfg.has("floor_light"):
		put.call("floor_light", func(c: Dictionary) -> float: return _isle_worth(fl, ri, c))  # (no wall for a fire: a tall candlestick lights the room)
	if focal.is_empty() and not (want.get("focal", []) as Array).is_empty() and not _piece_of(fl, ri, "floor_light").is_empty():
		pass
	elif focal.is_empty() and not (want.get("focal", []) as Array).is_empty() and not fl.pieces.any(func(q: Dictionary) -> bool: return q.tag in want.focal):  # (a wing beside the room that has it goes without)
		ctx.missing += 1
		out.problems.append("nothing for the light in %s (floor %d, %d cells)" % [room.type, fl.level, room.cells.size()])
	var fire := Rect2i(focal.pos, focal.size) if not focal.is_empty() else Rect2i(room.entry, Vector2i.ONE)
	# (the ends of a forge are kept for its bellows: _extras)
	var ends: Array[int] = []
	if not focal.is_empty() and focal.tag == "forge" and not want.get("lean", false):
		var along := DIRS[(int(focal.facing) + 1) % 4].abs()
		for c: Vector2i in [focal.pos - along, focal.pos + (Vector2i(focal.size) - Vector2i.ONE) * along + along]:
			for back: Vector2i in [Vector2i.ZERO, DIRS[focal.facing]]:
				var i := (c + back).y * fl.w + (c + back).x
				if Rect2i(0, 0, fl.w, fl.h).has_point(c + back) and fl.state[i] == FREE:
					fl.state[i] = RESV
					ends.append(i)
	var alone: bool = not fl.rooms.any(func(r: Dictionary) -> bool: return r.type == "bedroom") and fl.level == 0 and not ctx.get("upstairs", false)
	for tag: String in (want.get("one_room", []) as Array if alone and not focal.is_empty() else []):
		# (a bed in a house of one room: in a corner away from the light, else in the wing; before the fire only when there is no other place)
		var rule: Dictionary = pieces_cfg.get(tag, {})
		var good := not (put.call(tag, func(c: Dictionary) -> float: return _aside_worth(fl, ri, c, focal)) as Dictionary).is_empty()
		for k in fl.rooms.size():
			if not good and k != ri:
				good = _put(fl, k, tag, rule, rng, ctx, craft_service, func(c: Dictionary) -> float: return _aside_worth(fl, k, c, focal))
		if not good:
			ctx["flaws"] = int(ctx.get("flaws", 0)) + 3
			if not _place_one(fl, ri, tag, rule, rng, ctx, craft_service) and rule.get("required", false):
				ctx.missing += 1
				out.problems.append("no %s in %s (floor %d, %d cells)" % [tag, room.type, fl.level, room.cells.size()])
	var asked := {}  # (four beds asked for are four beds)
	for tag: String in want.get("stations", []):
		asked[tag] = int(asked.get(tag, 0)) + 1
		var there: int = (room.pieces as Array).filter(func(q: Dictionary) -> bool: return q.tag == tag).size()
		if there < asked[tag] and (there == 0 or room.cells.size() >= 7 * asked[tag]) and not _place_one(fl, ri, tag, pieces_cfg.get(tag, {}), rng, ctx, craft_service) \
				and pieces_cfg.get(tag, {}).get("required", false) and there == 0:
			ctx.missing += 1
			out.problems.append("no %s in %s (floor %d, %d cells)" % [tag, room.type, fl.level, room.cells.size()])
	for tag: String in want.get("beside", []):  # (what belongs to the light and the stations, before anything else takes its place)
		put.call(tag, func(c: Dictionary) -> float:
			if _in_room(fl, ri, c.pos):  # (only in the row of the back walls, where nobody walks; else _extras looks for a place)
				return -INF
			var s := 0.0
			for q: Dictionary in room.pieces:
				if q.role == "workstation" and q.tag != "anvil":
					s -= _rect_dist(Rect2i(q.pos, q.size), Rect2i(c.pos, c.size))
			return s)
	for g: Dictionary in want.get("with", []):  # (what belongs to a station: the nightstand at the head of the bed, the chest at its foot)
		if not _piece_of(fl, ri, String(g.of)).is_empty():
			_beside(fl, ri, g, pieces_cfg, put)
	# The group before it.
	for g: Dictionary in want.get("group", []):
		if room.cells.size() < int(g.get("from_cells", 0)) or (g.has("instead_of") and not _piece_of(fl, ri, String(g.instead_of)).is_empty()):
			continue
		var host: Dictionary = put.call(String(g.tag), func(c: Dictionary) -> float: return _group_worth(fl, ri, c, focal))
		if host.is_empty():
			ctx["flaws"] = int(ctx.get("flaws", 0)) + int(g.get("flaw", 1))
			continue
		if g.has("bench"):  # (a bench along the side toward the viewer)
			_beside(fl, ri, {"tag": g.bench, "at": "along", "of": g.tag}, pieces_cfg, put)
		var seat := String(g.get("seat", ""))
		if seat != "":
			var rule: Dictionary = (pieces_cfg.get(seat, {}) as Dictionary).duplicate()
			rule["per_host"] = int(g.get("seats", 2))
			if not String(g.tag) in rule.get("beside", []):  # (a round table has its own chairs)
				rule["beside"] = [String(g.tag)]
			for k in int(g.get("seats", 2)):
				if not _place_one(fl, ri, seat, rule, rng, ctx, craft_service):
					break
	if want.has("sets"):
		RoomSets.compose(fl, ri, want.sets, pieces_cfg, ctx)
	# What tells who lives here, before cupboards take the walls: the first two that find a place in the house.
	for tag: String in want.get("signs", []):
		if fl.pieces.filter(func(q: Dictionary) -> bool: return q.tag in want.signs).size() >= 2:
			break
		if String(pieces_cfg.get(tag, {}).get("place", "wall")) == "wall":
			put.call(tag, func(c: Dictionary) -> float: return -INF if c.facing != 1 and c.facing != 2 else -0.3 * _rect_dist(Rect2i(c.pos, c.size), fire))
		else:
			var low: Dictionary = put.call(tag, func(c: Dictionary) -> float: return _front_worth(fl, ri, c))
			if not low.is_empty():
				low.facing = 2
				low.loose = true
	var aisle: Array[int] = []
	if want.has("aisle") and not focal.is_empty():
		for how: Dictionary in (want.aisle if want.aisle is Array else [want.aisle]):
			aisle.append_array(_lay_aisle(fl, ri, how, focal, put))
	if room.cells.size() >= int(want.get("rows_from", 0)):  # (only in a big one)
		_lay_rows(fl, ri, want.get("rows", []), pieces_cfg, put, int(want.get("row_gap", 1)))
	if fl.rooms[ri].cells.size() >= int(want.get("row_twice", 9999)):  # (a great hall: a second line of tables)
		_lay_rows(fl, ri, want.rows, pieces_cfg, put, int(want.get("row_gap", 1)))
	if want.has("around"):
		_benches_round(fl, ri, want.around, put)
	if want.has("row_bench"):
		_row_benches(fl, ri, String(want.rows[0]), String(want.row_bench), put)
	if want.has("rows_b"):  # (a second block of them: pews on both sides of the way)
		_lay_rows(fl, ri, want.rows_b, pieces_cfg, put)
	for tag: String in want.get("by_fire", []):
		var one: Dictionary = put.call(tag, func(c: Dictionary) -> float: return _fireside_worth(fl, ri, c, focal))
		if not one.is_empty() and not focal.is_empty():
			one.facing = _toward(Rect2i(one.pos, one.size), focal.pos + focal.size / 2)
	# The corners, and the way through.
	var tall: Array = want.get("corners", [])
	var next := rng.randi_range(0, maxi(0, tall.size() - 1)) if want.get("corners_vary", true) else 0
	for corner: Vector2i in corners_of(fl, ri):
		if _corner_held(fl, ri, corner):
			continue
		var done := false
		for k in tall.size():
			if not (put.call(String(tall[(next + k) % tall.size()]), func(c: Dictionary) -> float: return 1.0 + (2.0 if want.get("corners_on", "") == "N" and c.facing == 2 else 0.0) if _holds(c, corner) else -INF) as Dictionary).is_empty():
				next += k + 1
				done = true
				break
		if not done and not tall.is_empty():
			ctx["flaws"] = int(ctx.get("flaws", 0)) + 1
	var held := _keep_way(fl, ri, focal)
	# A big room has islands in its middle ("middle"), one for every "isle_cells" cells (14), with a way round each.
	var isles: Array = want.get("middle", [])
	for k in mini(isles.size(), room.cells.size() / int(want.get("isle_cells", 14))):
		put.call(String(isles[k]), func(c: Dictionary) -> float: return _isle_worth(fl, ri, c))
	if room.get("outer_only", false) and want.has("open") and _cands(fl, ri, {"sizes": [[1, 1]], "faces": [1.0, 2.0], "back_wall_only": true, "outer_strict": true, "required": true}, "wall", rng, 0).size() < 3:
		var stand: Array = want.get("open", [])  # (a wing open to the rest, with no wall of its own at its back: things that stand free)
		for k in mini(stand.size(), room.cells.size() / 8):
			put.call(String(stand[k]), func(c: Dictionary) -> float: return _isle_worth(fl, ri, c))
	# The walls from the back corner outward, then the small things. "tag@N", "tag@W": rather on that wall, "tag@N@far": at its far end.
	var back: Vector2i = room.rect.position
	for name_: String in (want.get("walls", []) as Array) + (want.get("walls_alone", []) as Array if fl.rooms.size() == 1 else []):
		var tag := name_.get_slice("@", 0)
		var side: int = {"N": 2, "W": 1}.get(name_.get_slice("@", 1), 0) if name_.contains("@") else 0
		var pull := 0.4 if name_.ends_with("@far") else -0.6
		if _floor_fill(fl, ri) < most:
			put.call(tag, func(c: Dictionary) -> float: return -INF if c.facing != 1 and c.facing != 2 else pull * _dist(Rect2i(c.pos, c.size), back) + (0.8 if _touches(fl, ri, c) else 0.0) + (3.0 if c.facing == side else 0.0))
	for g: Dictionary in want.get("then", []):
		if room.cells.size() >= int(g.get("from_cells", 0)) and not _piece_of(fl, ri, String(g.of)).is_empty():
			_beside(fl, ri, g, pieces_cfg, put)
	# Low things along the walls toward the viewer, which are cut down to their foot: barrels, sacks, crates.
	for tag: String in want.get("front", []):
		if _floor_fill(fl, ri) < most:
			var low: Dictionary = put.call(tag, func(c: Dictionary) -> float: return _front_worth(fl, ri, c))
			if not low.is_empty():
				low.facing = 2
				low.loose = true
				if bool(want.get("front_tight", false)):  # (drawn up to the wall, over the border row that nobody walks)
					for d: int in [1, 2]:
						if _front_row(Rect2i(low.pos, low.size), d).any(func(q: Vector2i) -> bool: return fl.room_of[q.y * fl.w + q.x] == -1):
							low["shift"] = (low.get("shift", Vector2.ZERO) as Vector2) + Vector2(DIRS[d]) * FRONT_TIGHT
	for tag: String in want.get("small", []):
		if _floor_fill(fl, ri) < most:
			put.call(tag, func(c: Dictionary) -> float: return (1.5 if _touches(fl, ri, c) else 0.0) - 0.15 * _rect_dist(Rect2i(c.pos, c.size), fire))
	for i: int in held + ends + aisle:
		if fl.state[i] == RESV:
			fl.state[i] = FREE


## Sets down one thing in its place by another: {"tag", "at", "of"}. "head": beside its back end, its back to the same wall; "foot": before it, turned as it is;
## "front": before it, turned to it (a chair at a desk); "along": down its long side toward the viewer, turned to it (a bench); "before": two cells before it,
## with room to walk between; "nook": near it, turned to the room; "side": next to it, wherever there is room.
static func _beside(fl: Floor, ri: int, g: Dictionary, pieces_cfg: Dictionary, put: Callable) -> void:
	var host := _piece_of(fl, ri, String(g.of))
	var at := String(g.at)
	var hr := Rect2i(host.pos, host.size)
	var way: Vector2i = DIRS[host.facing]
	var open := _front_row(hr, host.facing)
	var one: Dictionary = put.call(String(g.tag), func(c: Dictionary) -> float:
		var r := Rect2i(c.pos, c.size)
		var far := _rect_dist(hr, r)
		match at:
			"head":
				var line: int = absi((c.pos.y - host.pos.y) if way.x == 0 else (c.pos.x - host.pos.x))
				return 1.0 if c.facing == host.facing and far == 1 and line == 0 else -INF
			"foot", "front":
				return 1.0 if open.has(c.pos) and (c.size == Vector2i.ONE or open.has(c.pos + Vector2i(c.size) - Vector2i.ONE)) else -INF
			"along":
				if c.size != host.size or absi(c.pos.x - host.pos.x) + absi(c.pos.y - host.pos.y) != 1 or far != 1:
					return -INF
				return 1.0 if c.pos.x + c.pos.y > host.pos.x + host.pos.y else 0.0
			"before":
				var row: Array = open.map(func(q: Vector2i) -> Vector2i: return q + way)
				return -absf(r.get_center().x - hr.get_center().x) - absf(r.get_center().y - hr.get_center().y) if far == 2 and row.any(func(q: Vector2i) -> bool: return r.has_point(q)) \
						and (c.size.x > c.size.y) == (way.x == 0) else -INF
			"nook":
				return -float(far) if far <= 2 and not open.has(c.pos) else -INF
		return 1.0 if far == 1 and not open.has(c.pos) else -INF)
	if one.is_empty():
		return
	if at != "head":
		one.loose = true
	match at:
		"foot", "before", "side":
			one.facing = host.facing
		"front", "along":
			one.facing = _toward(Rect2i(one.pos, one.size), hr.position + hr.size / 2) if at == "front" else (0 if one.pos.y > host.pos.y else (2 if one.pos.y < host.pos.y else (3 if one.pos.x > host.pos.x else 1)))
		"nook":
			one.facing = 2 if one.pos.y <= hr.position.y + 1 and way == DIRS[2] else 1


const FRONT_TIGHT := 1.12  # cells


## Tables for customers ("rows"), all turned the same way, one behind the other with a way of one cell between and round them (the owner, 28 December).
## If not all of them have room, as many as do.
static func _lay_rows(fl: Floor, ri: int, tags: Array, pieces_cfg: Dictionary, put: Callable, gap := 1) -> void:
	var room: Dictionary = fl.rooms[ri]
	var R: Rect2i = room.rect
	var aim := Vector2(R.position) + Vector2(R.size) * Vector2(0.52, 0.60)
	for n in range(tags.size(), 0, -1):
		for si in (pieces_cfg.get(String(tags[0]), {}).get("sizes", [[2, 1]]) as Array).size():
			var best: Array[Rect2i] = []
			var most := -INF
			for along_x: bool in [true, false]:
				var size: Array = pieces_cfg[String(tags[0])].sizes[si]
				var big := Vector2i(size[0], size[1]) if along_x else Vector2i(size[1], size[0])
				var step := Vector2i(0, big.y + gap) if along_x else Vector2i(big.x + gap, 0)
				for y in range(R.position.y, R.end.y):
					for x in range(R.position.x, R.end.x):
						var all: Array[Rect2i] = []
						for k in n:
							all.append(Rect2i(Vector2i(x, y) + step * k, big))
						if not all.all(func(r: Rect2i) -> bool: return _fits(fl, ri, r)):
							continue
						var whole := all[0].merge(all[-1])
						var good := 0.0
						for c: Vector2i in _ring(whole):  # (a way round them all)
							if not _in_room(fl, ri, c) or fl.state[c.y * fl.w + c.x] == BLOCK:
								good -= 100.0
						for r in all:
							good -= 5.0 * _behind(fl, ri, r)
							for q: Dictionary in room.pieces:  # (a second block goes on in the lines of the first)
								if q.tag == tags[0] and (q.pos.y == r.position.y if along_x else q.pos.x == r.position.x) and (q.size.x > q.size.y) == along_x:
									good += 8.0
						for d: Vector2i in room.resv:
							good -= 2.0 if _dist(whole, d) <= 1 else 0.0
						good -= (Vector2(whole.position) + Vector2(whole.size) * 0.5).distance_to(aim)
						if good > most:
							most = good
							best = all
			if most < -90.0:
				continue
			for k in n:
				var r := best[k]
				var one: Dictionary = put.call(String(tags[k]), func(c: Dictionary) -> float: return 1.0 if c.pos == r.position and c.size == r.size else -INF)
				if not one.is_empty():
					one.facing = 2 if (r.size.x > r.size.y) != bool(pieces_cfg[String(tags[0])].get("lengthwise", false)) else 1  # (a bed lies along its place)
					one.loose = true
			return


## A bench along both long sides of each table of a row (_lay_rows with a gap of three cells).
static func _row_benches(fl: Floor, ri: int, table: String, bench: String, put: Callable) -> void:
	for t: Dictionary in (fl.rooms[ri].pieces as Array).filter(func(q: Dictionary) -> bool: return q.tag == table):
		var r := Rect2i(t.pos, t.size)
		var along := Vector2i(1, 0) if r.size.x > r.size.y else Vector2i(0, 1)
		var out := Vector2i.ONE - along
		for side: int in [-1, 1]:
			var one: Dictionary = put.call(bench, func(c: Dictionary) -> float:
				var o := Rect2i(c.pos, c.size)
				if (o.size.x > o.size.y) != (along.x == 1) or (o.position - r.position) * out != out * side:
					return -INF
				var off := (Vector2(o.position) + Vector2(o.size) * 0.5 - Vector2(r.position) - Vector2(r.size) * 0.5) * Vector2(along)
				return -INF if absf(off.x + off.y) > 1.0 else 1.0 - absf(off.x + off.y))
			if not one.is_empty():
				one.facing = DIRS.find(-out * side)
				one.loose = true


## What stands in the middle of a hall has benches on all four sides, looking at it, and something at its corners:
## {"of", "tag", "gap": free cells between, "corner"}.
static func _benches_round(fl: Floor, ri: int, how: Dictionary, put: Callable) -> void:
	var host := _piece_of(fl, ri, String(how.of))
	if host.is_empty():
		var mid := Rect2(fl.rooms[ri].rect).get_center()
		host = put.call(String(how.of), func(c: Dictionary) -> float: return -Rect2(c.pos, c.size).get_center().distance_to(mid))
	if host.is_empty():
		return
	var gap := int(how.get("gap", 1))
	var r := Rect2i(host.pos, host.size).grow(gap)  # (the benches stand just outside this)
	if how.has("corner"):
		for at: Vector2i in [r.position - Vector2i.ONE, Vector2i(r.end.x, r.position.y - 1), Vector2i(r.position.x - 1, r.end.y), r.end]:
			put.call(String(how.corner), func(c: Dictionary) -> float: return 1.0 if c.pos == at else -INF)
	for d in 4:
		for k in 3:
			var one: Dictionary = put.call(String(how.tag), func(c: Dictionary) -> float:
				var o := Rect2i(c.pos, c.size)
				var long_x := d % 2 == 0
				if o.size.x == o.size.y or (o.size.x > o.size.y) != long_x:
					return -INF
				var fits: bool = [o.end.y == r.position.y, o.position.x == r.end.x, o.position.y == r.end.y, o.end.x == r.position.x][d]
				var from := o.position.x - r.position.x if long_x else o.position.y - r.position.y
				var most := (r.size.x if long_x else r.size.y) - 2
				return -float(from) if fits and from >= 0 and from <= most else -INF)
			if not one.is_empty():
				one.facing = (d + 2) % 4
				one.loose = true


## From what a hall is made for (the altar, the throne) a way runs straight down the room, with things in pairs on both sides of it:
## {"tag", "first": cells before the first pair, "step", "pairs", "deep": how many beside each other, "out": cells left free beside the way, "facing"}. The cells of the way, kept free till the room is done.
static func _lay_aisle(fl: Floor, ri: int, how: Dictionary, focal: Dictionary, put: Callable) -> Array[int]:
	var kept: Array[int] = []
	var v := DIRS[focal.facing]
	var a := v.abs()
	a = Vector2i(a.y, a.x)
	var r := Rect2i(focal.pos, focal.size)
	var wide := r.size.x * a.x + r.size.y * a.y
	var out := int(how.get("out", 0))
	var front := r.position + (Vector2i(v.x * r.size.x, v.y * r.size.y) if v.x + v.y > 0 else v)
	var length := 0
	while length < 24 and range(wide).all(func(n: int) -> bool: return _in_room(fl, ri, front + v * length + a * n)):
		for n in wide:
			var i := (front + v * length + a * n).y * fl.w + (front + v * length + a * n).x
			if fl.state[i] == FREE:
				fl.state[i] = RESV
				kept.append(i)
		length += 1
	for k in int(how.get("pairs", 4)):
		var on := int(how.get("first", 2)) + k * int(how.get("step", 2))
		if on >= length - 1:
			break
		for d in int(how.get("deep", 1)):
			for side: int in [-1, 1]:
				var one: Dictionary = put.call(String(how.tag), func(c: Dictionary) -> float:
					var o := Rect2i(c.pos, c.size)
					var w := o.size.x * a.x + o.size.y * a.y
					var rel: Vector2i = o.position - front
					var x := rel.x * a.x + rel.y * a.y
					if o.size.x * o.size.y != w or rel * v.abs() != v * on:
						return -INF
					return 1.0 if x == (wide + d * w + out if side > 0 else -w * (d + 1) - out) else -INF)
				if not one.is_empty():
					one.facing = int(how.get("facing", (int(focal.facing) + 2) % 4))
					one.loose = true
	return kept


static func _ring(r: Rect2i) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	for y in range(r.position.y - 1, r.end.y + 1):
		for x in range(r.position.x - 1, r.end.x + 1):
			if not r.has_point(Vector2i(x, y)):
				out.append(Vector2i(x, y))
	return out


## Along a wall toward the viewer, away from the ways in, best in a row.
static func _front_worth(fl: Floor, ri: int, c: Dictionary) -> float:
	var r := Rect2i(c.pos, c.size)
	var walls := 0
	for d: int in [1, 2]:
		for q: Vector2i in _front_row(r, d):
			walls += 1 if Rect2i(0, 0, fl.w, fl.h).has_point(q) and fl.room_of[q.y * fl.w + q.x] == -1 else 0
	if walls == 0:
		return -INF
	for d: Vector2i in fl.rooms[ri].resv:
		if _dist(r, d) <= 1:
			return -INF
	var s := 1.5 * mini(walls, 2)
	for p: Dictionary in fl.rooms[ri].pieces:
		s += (6.0 if p.has("shift") else 2.5) if _rect_dist(Rect2i(p.pos, p.size), r) == 1 and p.get("loose", false) else 0.0  # (in a row, as in the pictures)
	return s


## In a furnished house of a new world a wall stands between two rooms only round the bedroom in the corner toward the viewer: it is behind the
## room, as in the owner's pictures. Everywhere else it would hide what lies behind it, so there the rooms are open to each other. (No low walls: the owner, 27 December.)
static func _open_rooms(out: Dictionary, shut: Array) -> void:
	for f: Dictionary in out.floors:
		var room_of := {}
		for r: Dictionary in f.rooms:
			for c: Vector2i in r.cells:
				room_of[c] = r
		var edge: Array = []
		var front := {}  # room -> are all its inner walls behind it?
		for c: Vector2i in room_of:
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				if room_of.has(c + d) and room_of[c + d].id != room_of[c].id:
					edge.append([c, c + d])
					front[room_of[c].id] = false
					front[room_of[c + d].id] = front.get(room_of[c + d].id, true)
		var doors := {}
		for d: Dictionary in f.doors:
			doors[[d.cell, d.to]] = d
			doors[[d.to, d.cell]] = d
		for e: Array in edge:
			var b: Dictionary = room_of[e[1]]
			if b.type in shut and front[b.id]:
				continue
			if doors.has(e):
				doors[e]["open"] = true
			else:
				f.doors.append({"id": 9000 + f.doors.size(), "cell": e[0], "to": e[1], "dir": DIR_NAMES[DIRS.find(e[1] - e[0])], "between": [room_of[e[0]].id, b.id], "kind": "interior", "open": true})


## Inner walls stand only behind a room, seen from the camera: a room that must have all of its walls ("shut": the bedroom) changes places with
## one that has none before it, best one that the street door does not lead into (the owner, 28 December: no half walled bedrooms).
static func _room_in_front(fl: Floor, shut: Array, tdef: Dictionary, beds_above := false) -> void:
	var before := {}  # room -> is there another one between it and the camera?
	for y in fl.h:
		for x in fl.w:
			var a := fl.room_of[y * fl.w + x]
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				if a >= 0 and x + d.x < fl.w and y + d.y < fl.h:
					var b := fl.room_of[(y + d.y) * fl.w + x + d.x]
					if b >= 0 and b != a:
						before[a] = true
	for ri in fl.rooms.size():
		if not String(fl.rooms[ri].type) in shut or not before.has(ri):
			continue
		var best := -1
		for k in fl.rooms.size():
			var type := String(fl.rooms[k].type)
			if k == ri or before.has(k) or type in shut or fl.rooms[k].cells.size() < 4 or not (tdef.composed.get(type, {}) as Dictionary).get("focal", []).is_empty() or (tdef.composed.get(type, {}) as Dictionary).has("needs") or fl.room_of[fl.entry.y * fl.w + fl.entry.x] == k:
				continue
			if best < 0 or fl.rooms[k].cells.size() > fl.rooms[best].cells.size():
				best = k
		if best >= 0:
			var was := String(fl.rooms[best].type)
			fl.rooms[best].type = fl.rooms[ri].type
			fl.rooms[ri].type = was
		elif beds_above and fl.rooms[ri].type == "bedroom":  # (it would lie open to the hall, and there are beds upstairs)
			fl.rooms[ri].type = String((tdef.get("once", {}) as Dictionary).get("bedroom", tdef.get("wing_room", "storeroom")))
		elif fl.rooms[ri].type == "bedroom" and not _at_back(fl, ri):  # (no walls to be had for it: then at least the bed stands at one of the house's own)
			for k in fl.rooms.size():
				var type := String(fl.rooms[k].type)
				if k != ri and not type in shut and _at_back(fl, k) and (tdef.composed.get(type, {}) as Dictionary).get("focal", []).is_empty() and not (tdef.composed.get(type, {}) as Dictionary).has("needs"):
					fl.rooms[k].type = "bedroom"
					fl.rooms[ri].type = type
					break
	for ri in fl.rooms.size():  # (_open_rooms: all other inner walls are left out, so nothing may lean on them)
		fl.rooms[ri]["outer_only"] = not (String(fl.rooms[ri].type) in shut and not before.has(ri))


## Rooms of one kind beside each other with no wall between them are one room ("merge"): its things stand in one line and not in two halves.
static func _merge_rooms(fl: Floor, shut: Array) -> void:
	while true:
		var pair := _two_of_a_kind(fl, shut)
		if pair == NONE:
			return
		var a := pair.x
		var b := pair.y
		var between: Array = fl.doors.filter(func(d: Dictionary) -> bool: return d.ra in [a, b] and d.rb in [a, b])
		fl.doors = fl.doors.filter(func(d: Dictionary) -> bool: return not d in between)
		if fl.room_of[fl.entry.y * fl.w + fl.entry.x] == b:  # (the one with the street door stays)
			var t := a
			a = b
			b = t
		var one: Dictionary = fl.rooms[a]
		var gone: Dictionary = fl.rooms[b]
		one.cells.append_array(gone.cells)
		one.rect = (one.rect as Rect2i).merge(gone.rect)
		one.walk += gone.walk
		one.public = one.public or gone.public
		for c: Vector2i in gone.resv:
			if not c in one.resv:
				one.resv.append(c)
		for c: Vector2i in between.map(func(d: Dictionary) -> Vector2i: return d.a) + between.map(func(d: Dictionary) -> Vector2i: return d.b):
			if c != fl.entry and not fl.doors.any(func(d: Dictionary) -> bool: return d.a == c or d.b == c):
				one.resv.erase(c)
				if fl.state[c.y * fl.w + c.x] == RESV:
					fl.state[c.y * fl.w + c.x] = FREE
		for p: Dictionary in gone.pieces:
			one.pieces.append(p)
		fl.rooms.remove_at(b)
		var now := func(i: int) -> int: return -1 if i < 0 else (a if i == b else i) - int((a if i == b else i) > b)
		for i in fl.room_of.size():
			fl.room_of[i] = now.call(fl.room_of[i])
			fl.wall_row[i] = now.call(fl.wall_row[i])
		for p: Dictionary in fl.pieces:
			p.room = now.call(p.room)
		for d: Dictionary in fl.doors:
			d.ra = now.call(d.ra)
			d.rb = now.call(d.rb)


## Two rooms of one kind that touch, or NONE.
static func _two_of_a_kind(fl: Floor, shut: Array) -> Vector2i:
	for y in fl.h:
		for x in fl.w:
			var a := fl.room_of[y * fl.w + x]
			if a < 0 or String(fl.rooms[a].type) in shut:
				continue
			for d: Vector2i in [Vector2i(1, 0), Vector2i(0, 1)]:
				if x + d.x < fl.w and y + d.y < fl.h:
					var b := fl.room_of[(y + d.y) * fl.w + x + d.x]
					if b >= 0 and b != a and fl.rooms[a].type == fl.rooms[b].type:
						return Vector2i(a, b)
	return NONE


## Does the room lie at a far wall of the house, for some cells?
static func _at_back(fl: Floor, ri: int) -> bool:
	var n := 0
	for c: Vector2i in fl.rooms[ri].cells:
		for d: Vector2i in [Vector2i(-1, 0), Vector2i(0, -1)]:
			n += 1 if not Rect2i(0, 0, fl.w, fl.h).has_point(c + d) or fl.room_of[(c.y + d.y) * fl.w + c.x + d.x] == -1 else 0
	return n >= 3


## The plan of a type may ask for other rooms than the building's list: "instead" {kind: kind} everywhere, "upstairs" {kind: kind} on the ground floor
## of a house that has another floor (guests sleep above), "once" {kind: kind} for all but the biggest of that kind.
static func _other_rooms(floors: Array, tdef: Dictionary) -> void:
	var instead: Dictionary = tdef.get("instead", {})
	var once: Dictionary = tdef.get("once", {})
	var above: Dictionary = tdef.get("upstairs", {}) if floors.size() > 1 else {}
	for fl: Floor in floors:
		var biggest := {}
		for r: Dictionary in fl.rooms:
			r.type = instead.get(r.type, r.type)
			if fl.level == 0:
				r.type = above.get(r.type, r.type)
			if once.has(r.type) and (not biggest.has(r.type) or r.cells.size() > biggest[r.type].cells.size()):
				biggest[r.type] = r
		for r: Dictionary in fl.rooms:
			if biggest.has(r.type) and biggest[r.type] != r:
				r.type = once[r.type]
		var chief := String(tdef.get("biggest", ""))  # (the shop of a shop is its biggest room, not the wing beside it)
		var had: Array = fl.rooms.filter(func(r: Dictionary) -> bool: return r.type == chief)
		if fl.level == 0 and not had.is_empty():
			var most: Dictionary = fl.rooms.reduce(func(p: Dictionary, q: Dictionary) -> Dictionary: return q if q.cells.size() > p.cells.size() else p)
			if not most in had:
				had[0].type = most.type
				most.type = chief


## A room whose light finds no back wall (a narrow wing behind the door) gives its name to the biggest room that has one ("may_move").
static func _room_for_the_light(fl: Floor, tdef: Dictionary, pieces_cfg: Dictionary, rng: RandomNumberGenerator) -> void:
	var settled := {}  # ("move_all": the kinds of rooms that all get a back wall, the first one first; else only the first room that needs one)
	var order: Array = range(fl.rooms.size())
	var first: Array = tdef.get("move_all", [])
	order.sort_custom(func(a: int, b: int) -> bool:
		var pa := first.find(String(fl.rooms[a].type))
		var pb := first.find(String(fl.rooms[b].type))
		pa = 99 if pa < 0 else pa
		pb = 99 if pb < 0 else pb
		return pa < pb or pa == pb and a < b)
	for ri: int in order:
		var type := String(fl.rooms[ri].type)
		var want: Dictionary = tdef.composed.get(type, {})
		if not want.get("may_move", false) or settled.has(ri) or settled.has(type):
			continue
		var best := -1
		for k in fl.rooms.size():
			if settled.has(k) or not first.is_empty() and k != ri and String(fl.rooms[k].type) in tdef.get("shut", []):
				continue
			for tag: String in want.get("needs", want.get("focal", [])):  # ("needs": the station that has to stand at a back wall)
				var rule: Dictionary = (pieces_cfg[tag] as Dictionary).duplicate()
				rule.merge({"required": true, "outer_strict": true}, true)
				if (k == ri or best != ri and (best < 0 or fl.rooms[k].cells.size() > fl.rooms[best].cells.size())) and not _cands(fl, k, rule, "wall", rng, 0).is_empty():
					best = k
		if best >= 0 and best != ri:
			var was := String(fl.rooms[best].type)
			fl.rooms[best].type = type
			fl.rooms[ri].type = was if fl.rooms[ri].cells.size() >= 4 else String(tdef.get("wing_room", "storeroom"))
		if first.is_empty():
			return
		settled[type] = true
		settled[best if best >= 0 else ri] = true


## Lays one piece down at the best of all its places, by `worth` (candidate -> how good, -INF: not there). A piece at a wall has a back wall
## (north or west) behind it. The biggest size that fits.
static func _put(fl: Floor, ri: int, tag: String, rule: Dictionary, rng: RandomNumberGenerator, ctx: Dictionary, craft_service: String, worth: Callable) -> bool:
	var all := rule.duplicate()
	all["required"] = true  # (all places are looked at, not a sample)
	var place := String(rule.get("place", "wall"))
	if place == "wall":
		if not all.has("faces"):
			all["faces"] = [1.0, 2.0]
		if fl.rooms[ri].get("outer_only", false):
			all["back_wall_only"] = true
		if all.get("back_wall_only", false):
			all["outer_strict"] = true
		all["notch_ok"] = ctx.get("notch_ok", false)
	elif place != "centre":
		return _place_one(fl, ri, tag, rule, rng, ctx, craft_service)
	var base := {"tag": tag, "room": ri, "blocks": bool(rule.get("blocks", true)), "role": String(rule.get("role", "")),
		"craft": craft_service if rule.get("craft_from_building", false) and craft_service != "" else String(rule.get("craft", "")),
		"gap": [], "kids": 0, "seat_ends": bool(rule.get("seat_ends", false))}
	for strict: bool in ([true, false] if rule.get("gap_behind", false) else [false]):
		all["gap_strict"] = strict
		for si in (rule.get("sizes", DEFAULT_SIZES) as Array).size():
			var cands := _cands(fl, ri, all, place, rng, si)
			for c: Dictionary in cands:
				c.score = float(c.score) * 0.25 + float(worth.call(c))
			cands = cands.filter(func(c: Dictionary) -> bool: return c.score > -INF)
			if _try_cands(fl, ri, cands, base, ctx):
				return true
	return false


## The light stands at the end of the longest view from the way in, not in a corner, with room before it, and never beside a door.
static func _focal_worth(fl: Floor, ri: int, c: Dictionary) -> float:
	var room: Dictionary = fl.rooms[ri]
	var R: Rect2i = room.rect
	var r := Rect2i(c.pos, c.size)
	var free := 0
	var mid: Vector2i = c.pos + c.size / 2
	while free < 6 and _in_room(fl, ri, mid + DIRS[c.facing] * (free + 1)):
		free += 1
	var ends: int = mini(r.position.x - R.position.x, R.end.x - r.end.x) if c.facing % 2 == 0 else mini(r.position.y - R.position.y, R.end.y - r.end.y)
	var s := float(_dist(r, room.entry)) + 0.5 * free + 1.2 * mini(ends, 1)
	for d: Vector2i in room.resv:
		if _dist(r, d) <= 1:
			s -= 3.0
	return s - 3.0 * _behind(fl, ri, Rect2i(c.pos + DIRS[c.facing] * 3, c.size))  # (its table stands there)


## The altar and the throne stand in the middle of their wall, with the longer way before them.
static func _in_the_middle(fl: Floor, ri: int, c: Dictionary) -> float:
	var r := Rect2(c.pos, c.size)
	var R := Rect2(fl.rooms[ri].rect)
	var off := r.get_center() - R.get_center()
	return (-3.0 * absf(off.x) + 0.7 * R.size.y) if c.facing % 2 == 0 else (-3.0 * absf(off.y) + 0.7 * R.size.x)


## A counter runs up to a wall with one end: the keeper goes in and out at the other (the owner, 28 December).
static func _one_end_open(fl: Floor, ri: int, c: Dictionary) -> float:
	var on := Vector2i(1, 0) if c.facing % 2 == 0 else Vector2i(0, 1)
	var shut := 0
	for q: Vector2i in [c.pos - on, c.pos + (c.size as Vector2i) * on]:
		shut += int(not _in_room(fl, ri, q))
	return [0.0, 14.0, -20.0][shut]


## How many cells of r the walls of the bedroom hide, which stands nearer to the viewer.
static func _behind(fl: Floor, ri: int, r: Rect2i) -> int:
	var n := 0
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			for k in [1, 2]:
				var q := Vector2i(x + k, y + k)
				if Rect2i(0, 0, fl.w, fl.h).has_point(q) and fl.room_of[q.y * fl.w + q.x] >= 0 and fl.room_of[q.y * fl.w + q.x] != ri:
					n += 1
					break
	return n


## The table two cells before the light, in line with it.
static func _group_worth(fl: Floor, ri: int, c: Dictionary, focal: Dictionary) -> float:
	var r := Rect2i(c.pos, c.size)
	var s := 0.0
	for d in DIRS:  # (room to sit down)
		s += 0.5 if _open_cell(fl, c.pos.x + d.x * (c.size.x if d.x > 0 else 1), c.pos.y + d.y * (c.size.y if d.y > 0 else 1), ri) else 0.0
	for d: Vector2i in fl.rooms[ri].resv:
		s -= 1.5 if _dist(r, d) <= 1 else 0.0
	s -= 1.5 * _behind(fl, ri, r)
	if focal.is_empty():
		return s
	var fr := Rect2i(focal.pos, focal.size)
	var far := _rect_dist(fr, r)
	var side := absf((c.pos.x + c.size.x * 0.5) - (fr.position.x + fr.size.x * 0.5)) if focal.facing % 2 == 0 else absf((c.pos.y + c.size.y * 0.5) - (fr.position.y + fr.size.y * 0.5))
	return s - INF if far < 2 else s - absf(far - 2) * 1.5 - (6.0 if far > 3 else 0.0) - side * 0.8


## Well away from the light and not in the view of it.
static func _aside_worth(fl: Floor, ri: int, c: Dictionary, focal: Dictionary) -> float:
	var r := Rect2i(c.pos, c.size)
	var fr := Rect2i(focal.pos, focal.size)
	var before := fr
	for k in 4:
		before = before.merge(Rect2i(fr.position + DIRS[focal.facing] * k, fr.size))
	if before.intersects(r) or _rect_dist(fr, r) < 2:
		return -INF
	var s := 0.4 * minf(_rect_dist(fr, r), 5.0)
	for d: Vector2i in fl.rooms[ri].resv:
		s -= 1.0 if _dist(r, d) <= 1 else 0.0
	return s


## An island: open floor beside it, away from the ways in, rather in the front half of the room where the floor is bare.
static func _isle_worth(fl: Floor, ri: int, c: Dictionary) -> float:
	var r := Rect2i(c.pos, c.size)
	var s := 0.0
	var shut := 0
	for d in 4:  # (one side may touch something in a narrow room, but never a near wall)
		for c2: Vector2i in _front_row(r, d):
			if not _in_room(fl, ri, c2):
				shut += 9 if d == 1 or d == 2 else 1
				break
			if fl.state[c2.y * fl.w + c2.x] == BLOCK:
				shut += 1
				break
	if shut > 1:
		return -INF
	s -= 2.5 * shut
	for d: Vector2i in fl.rooms[ri].resv:
		s -= 2.0 if _dist(r, d) <= 1 else 0.0
	for p: Dictionary in fl.rooms[ri].pieces:  # (spread over the floor, not in a row)
		if p.role == "counter" or p.tag == "work_table" or p.tag == "goods_table" or p.tag.begins_with("isle_"):
			s += minf(_rect_dist(Rect2i(p.pos, p.size), r), 5.0) * 1.1
	s -= 6.0 * _behind(fl, ri, r)
	var R: Rect2i = fl.rooms[ri].rect
	return s - 0.6 * (Vector2(r.position) + Vector2(r.size) * 0.5).distance_to(Vector2(R.position) + Vector2(R.size) * 0.58)


## A chair at the fire: at the side of its front, not in the way of the light.
static func _fireside_worth(fl: Floor, ri: int, c: Dictionary, focal: Dictionary) -> float:
	if focal.is_empty():
		return 0.0
	var r := Rect2i(c.pos, c.size)
	var far := _rect_dist(Rect2i(focal.pos, focal.size), r)
	if far > 3 or c.pos in _front_row(Rect2i(focal.pos, focal.size), focal.facing):
		return -INF
	var s := -float(absi(far - 2)) * 1.5
	for d: Vector2i in fl.rooms[ri].resv:
		s -= 2.0 if _dist(r, d) <= 1 else 0.0
	return s


## The room's corners that have a back wall (north or west): the back corner first. The one between two front walls stays open.
static func corners_of(fl: Floor, ri: int) -> Array[Vector2i]:
	var R: Rect2i = fl.rooms[ri].rect
	var out: Array[Vector2i] = []
	for c: Vector2i in [R.position, Vector2i(R.end.x - 1, R.position.y), Vector2i(R.position.x, R.end.y - 1)]:
		if _in_room(fl, ri, c) and not c in out:
			out.append(c)
	return out


## Would this piece stand in that corner: on its cell, or in the wall row behind it?
static func _holds(p: Dictionary, corner: Vector2i) -> bool:
	for y in p.size.y:
		for x in p.size.x:
			var c: Vector2i = p.pos + Vector2i(x, y)
			if c == corner or c + DIRS[p.facing] == corner:
				return true
	return false


## Something tall stands there, or the stairs.
static func _corner_held(fl: Floor, ri: int, corner: Vector2i) -> bool:
	for d in DIRS:
		var c := corner + d
		if c.x >= 0 and c.y >= 0 and c.x < fl.w and c.y < fl.h and fl.state[c.y * fl.w + c.x] == HOLE:
			return true
	return (fl.rooms[ri].pieces as Array).any(func(p: Dictionary) -> bool: return p.blocks and p.role != "seat" and p.tag != "table" and _holds(p, corner))


static func _touches(fl: Floor, ri: int, c: Dictionary) -> bool:
	var r := Rect2i(c.pos, c.size)
	for p: Dictionary in fl.rooms[ri].pieces:
		if p.role != "seat" and p.facing == c.facing and _rect_dist(Rect2i(p.pos, p.size), r) == 1:
			return true
	return false


## Keeps the shortest way free from where one comes in to the light and to every other door and stair of the room. -> the cells it took.
static func _keep_way(fl: Floor, ri: int, focal: Dictionary) -> Array[int]:
	var room: Dictionary = fl.rooms[ri]
	var from := {}
	var todo: Array[Vector2i] = [room.entry]
	from[room.entry] = room.entry
	while not todo.is_empty():
		var c: Vector2i = todo.pop_front()
		for d in DIRS:
			if not from.has(c + d) and _open_cell(fl, c.x + d.x, c.y + d.y, ri):
				from[c + d] = c
				todo.append(c + d)
	var goals: Array = (room.resv as Array).duplicate()
	if not focal.is_empty():
		goals.append(_access_cell(fl, focal))
	var out: Array[int] = []
	for g: Vector2i in goals:
		var c := g
		while from.has(c) and c != room.entry:
			var i := c.y * fl.w + c.x
			if fl.state[i] == FREE:
				fl.state[i] = RESV
				out.append(i)
			c = from[c]
	return out


static func _room_fill(fl: Floor, ri: int) -> int:
	var n := 0
	for p: Dictionary in fl.rooms[ri].pieces:
		if p.blocks:
			n += p.size.x * p.size.y
	return n


## The same for composed rooms: what stands in the wall row takes no floor from the room.
static func _floor_fill(fl: Floor, ri: int) -> int:
	var n := 0
	for p: Dictionary in fl.rooms[ri].pieces:
		if p.blocks:
			for y in p.size.y:
				for x in p.size.x:
					n += 1 if _in_room(fl, ri, p.pos + Vector2i(x, y)) else 0
	return n


static func _place_one(fl: Floor, ri: int, tag: String, rule: Dictionary, rng: RandomNumberGenerator,
		ctx: Dictionary, craft_service: String) -> bool:
	var place := String(rule.get("place", "wall"))
	var base := {"tag": tag, "room": ri, "blocks": bool(rule.get("blocks", true)), "role": String(rule.get("role", "")),
		"craft": craft_service if rule.get("craft_from_building", false) and craft_service != "" else String(rule.get("craft", "")),
		"gap": [], "kids": 0, "seat_ends": bool(rule.get("seat_ends", false))}
	if place == "set":
		return _place_set(fl, ri, rule, base, rng, ctx)
	if place == "partition":
		if _place_bars(fl, ri, base, ctx):
			return true
		place = "wall"
	if place == "runner":
		var cands := _runner_cands(fl, ri, rule)
		if not cands.is_empty():
			return _try_cands(fl, ri, cands, base, ctx)
		place = "centre"
	var free := 0
	var state := fl.state
	for c: Vector2i in fl.rooms[ri].cells:
		if state[c.y * fl.w + c.x] == FREE:
			free += 1
	if free == 0 and place != "front_corner":
		return false
	if place == "beside":
		return _try_cands(fl, ri, _cands(fl, ri, rule, place, rng, -1), base, ctx)
	if place == "front_corner":
		if _try_cands(fl, ri, _cands(fl, ri, rule, place, rng, -1), base, ctx):
			return true
		# (no corner free in a small room: any free cell beside the forge, then anywhere near it)
		if _try_cands(fl, ri, _cands(fl, ri, rule, "beside", rng, -1), base, ctx):
			return true
		# (a forge always has its anvil: in a room with no cell to spare, it takes a front cell and the smith the entry)
		for c in _cands(fl, ri, rule, place, rng, -1):
			var p := base.duplicate()
			p.pos = c.pos
			p.size = c.size
			p.facing = c.facing
			p.gap = []
			_apply(fl, p)
			p.id = ctx.next_piece
			ctx.next_piece += 1
			p.host_face = c.host.facing
			c.host.kids += 1
			return true
		ctx.missing += 1  # (an anvil away from its forge counts as a miss: the floor is laid out again with other dice)
		place = "centre"
	if rule.get("back_wall_only", false) and (rule.get("required", false) or rule.get("role", "") == "workstation") and not rule.get("outer_strict", false):
		# A required piece that shows its back (the forge, the counter) stands against a back wall of the building, the
		# one the player sees, when the room has such a spot (owner 2026-12-07); a partition is not a wall that shows.
		var outer := rule.duplicate()
		outer["outer_strict"] = true
		if _place_one(fl, ri, tag, outer, rng, ctx, craft_service):
			return true
	if rule.has("faces") and not rule.get("faces_relaxed", false):
		# Only the wanted facings first; any facing when the room has no such wall (a forge is never left out).
		var wanted := rule.duplicate()
		wanted["faces_relaxed"] = true
		var strict_faces := rule.duplicate()
		strict_faces["faces_relaxed"] = true
		if _place_one(fl, ri, tag, strict_faces, rng, ctx, craft_service):
			return true
		if rule.has("corner_free"):
			var no_corner := rule.duplicate()  # (a wall of the right side, even with no room for the anvil at a corner)
			no_corner["faces_relaxed"] = true
			no_corner.erase("corner_free")
			if _place_one(fl, ri, tag, no_corner, rng, ctx, craft_service):
				return true
		if rule.get("wall_strict", false):
			return false  # (stations: on a wall facing SW or SE or not at all, owner 2026-12-08; a required one has the floor laid out again)
		wanted.erase("corner_free")
		wanted["place"] = "centre"  # (no wall of the right side: stands free, its fire still toward the screen)
		return _place_one(fl, ri, tag, wanted, rng, ctx, craft_service)
	if String(rule.get("role", "")) == "counter" and not rule.get("gap_strict", false):
		# A counter with room behind it for the keeper (owner 2026-12-07), when the room has one.
		var strict := rule.duplicate()
		strict["gap_strict"] = true
		if _place_one(fl, ri, tag, strict, rng, ctx, craft_service):
			return true
	# Biggest size first; a smaller one only when no bigger one fits.
	var sizes: Array = rule.get("sizes", DEFAULT_SIZES)
	# A loom or spinning wheel only where its chair fits too (owner 2026-12-07); a required one, failing that, alone.
	var seat_tries: Array = [true, false] if rule.get("seat_front", false) and rule.get("required", false) else [bool(rule.get("seat_front", false))]
	for with_seat: bool in seat_tries:
		for si in sizes.size():
			if int(sizes[si][0]) * int(sizes[si][1]) > free:
				continue
			if _try_cands(fl, ri, _cands(fl, ri, rule, place, rng, si), base, ctx, rule if with_seat else {}):
				return true
	return false


## The "set" pieces of the ground floor (the forge and its anvil) go down before any other furniture: in a room
## that lists them first, else in any other room of the floor with a fitting outer wall (largest first), so a
## blacksmith whose forge room has no back wall of the building still gets its forge (owner rule 2026-12-07).
static func _place_sets(fl: Floor, furn: Dictionary, pieces_cfg: Dictionary, rng: RandomNumberGenerator,
		ctx: Dictionary, craft_service: String, out: Dictionary) -> void:
	var done := {}
	for ri in fl.rooms.size():
		for tg: Variant in furn.get(String(fl.rooms[ri].type), []):
			var tag := String(tg)
			var rule: Dictionary = pieces_cfg.get(tag, {})
			if String(rule.get("place", "")) != "set" or done.has(tag):
				continue
			done[tag] = true
			var order: Array = [ri]
			var others: Array = []
			for k in fl.rooms.size():
				if k != ri:
					others.append(k)
			var street := fl.room_of[fl.entry.y * fl.w + fl.entry.x] if fl.entry.x >= 0 and fl.entry.x < fl.w and fl.entry.y >= 0 and fl.entry.y < fl.h else -1
			others.sort_custom(func(a: int, b: int) -> bool:
				if (a == street) != (b == street):
					return b == street  # (the shop by the street door last: it would move inside)
				return fl.rooms[a].cells.size() > fl.rooms[b].cells.size())
			order.append_array(others)
			var base := {"tag": tag, "blocks": bool(rule.get("blocks", true)), "role": String(rule.get("role", "")),
				"craft": craft_service if rule.get("craft_from_building", false) and craft_service != "" else String(rule.get("craft", "")),
				"gap": [], "kids": 0}
			var ok := false
			for k: int in order:
				var b := base.duplicate()
				b.room = k
				if _place_set(fl, k, rule, b, rng, ctx):
					ok = true
					if k != ri:
						# The forge's own room has no back wall of the building: the rooms trade names, so the forge
						# room is where the forge stands; such a try is kept only when no other try does better.
						var t := String(fl.rooms[k].type)
						fl.rooms[k].type = fl.rooms[ri].type
						fl.rooms[ri].type = t
						ctx.moved = int(ctx.get("moved", 0)) + 1
					break
			if not ok:
				ctx.missing += 1
				out.problems.append("no %s against a back wall (floor %d)" % [tag, fl.level])


## A piece and its partner laid down as one asset ("place": "set", owner rules 2026-12-07 for the forge): the host
## stands with its whole back against an outer wall of the building (the cells behind it are wall, not floor), facing
## one of `faces` only (S or E: the fire toward the screen), its partner (`set_with`, the anvil) in front of one END
## of its front row, turned toward the other front cell, which is kept clear for whoever works there. No fallback: when
## the room has no such spot the piece counts as missing and the floor is laid out again with other dice.
static func _place_set(fl: Floor, ri: int, rule: Dictionary, base: Dictionary, rng: RandomNumberGenerator,
		ctx: Dictionary) -> bool:
	# The kit draws a back wall on the OUTER edge of the building's border row of cells (the layout's wall ring), so
	# the host stands IN that row, its back on the wall as drawn, its front on the room (owner 2026-12-07: "against
	# the wall with no gap"); the partner and the smith's cell are the room cells in front of it.
	var R: Rect2i = fl.rooms[ri].rect
	var mate_tag := String(rule.get("set_with", ""))
	var mate_rule: Dictionary = (_rules.get("pieces", {}) as Dictionary).get(mate_tag, {})
	var faces: Array = rule.get("faces", [2])
	var cands: Array = []
	var sizes: Array = rule.get("sizes", [[2, 1]])
	for si in sizes.size():
		var along := int(sizes[si][0])
		var depth := int(sizes[si][1])
		if along < 2:
			continue  # (one front cell for the anvil, one for the smith)
		for fv: Variant in faces:
			var f := int(fv)
			var sz := Vector2i(along, depth) if f % 2 == 0 else Vector2i(depth, along)
			var fd: Vector2i = DIRS[f]
			# The row just outside the room on its back side.
			for y in range(R.position.y - sz.y - 1, R.end.y + 1):
				for x in range(R.position.x - sz.x - 1, R.end.x + 1):
					var r := Rect2i(x, y, sz.x, sz.y)
					if not _in_wall_ring(fl, ri, r, fd):
						continue
					var host := {"pos": r.position, "size": r.size, "facing": f}
					var ends := _front_ends(host)
					for k in ends.size():
						var e: Dictionary = ends[k]
						var work: Vector2i = ends[1 - k].cell
						if not _corner_ok(fl, ri, e.cell) or fl.state[e.cell.y * fl.w + e.cell.x] != FREE:
							continue
						if not (_in_room(fl, ri, work) and _walk(fl.state[work.y * fl.w + work.x])):
							continue
						var s := rng.randf() + (sizes.size() - 1 - si) * 4.0 + _door_term(e.cell, Rect2i(e.cell, Vector2i.ONE).merge(Rect2i(work, Vector2i.ONE)), fl.rooms[ri])
						cands.append({"r": r, "f": f, "anvil": e.cell, "aface": int(e.face), "work": work, "score": s})
	cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.score > b.score)
	for c: Dictionary in cands:
		var work: Vector2i = c.work
		var work_was: int = fl.state[work.y * fl.w + work.x]
		var p := base.duplicate()
		p.pos = c.r.position
		p.size = c.r.size
		p.facing = c.f
		p.gap = [work] if work_was == FREE else []  # (the smith's cell stays clear of later furniture)
		p.in_wall = true
		# In the wall ring: its cells were never walkable floor, so the room's walk count is unchanged.
		var r: Rect2i = c.r
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				fl.state[y * fl.w + x] = BLOCK
		for g: Vector2i in p.gap:
			fl.state[g.y * fl.w + g.x] = RESV
		fl.pieces.append(p)
		fl.rooms[ri].pieces.append(p)
		var m := {"tag": mate_tag, "room": ri, "blocks": bool(mate_rule.get("blocks", true)), "role": String(mate_rule.get("role", "")),
			"craft": String(mate_rule.get("craft", "")), "gap": [], "kids": 0, "pos": c.anvil, "size": Vector2i.ONE,
			"facing": c.aface, "host_face": c.f}
		_apply(fl, m)
		if _room_ok(fl, ri):
			p.id = ctx.next_piece
			m.id = ctx.next_piece + 1
			ctx.next_piece += 2
			p.kids = 1
			if not ctx.has("unique"):
				ctx["unique"] = {}
			ctx["unique"][String(p.tag)] = true
			ctx["unique"][mate_tag] = true
			return true
		_revert(fl, m)
		fl.pieces.pop_back()
		fl.rooms[ri].pieces.pop_back()
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				fl.state[y * fl.w + x] = FREE
		fl.state[work.y * fl.w + work.x] = work_was
	return false


## True when rect r lies in the outer wall of the building behind room ri, facing fd into it: every cell of r is
## wall (in no room, not the stairs, not a door), the cell in front of each cell on its front row is floor of
## room ri, and the cell behind each cell on its back row is outside the building (off the grid or in no room),
## so not an inner wall between two wings.
static func _in_wall_ring(fl: Floor, ri: int, r: Rect2i, fd: Vector2i) -> bool:
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y)
			if c.x < 0 or c.y < 0 or c.x >= fl.w or c.y >= fl.h or fl.wall_row[c.y * fl.w + c.x] != ri or fl.state[c.y * fl.w + c.x] != FREE:
				return false
			if not _in_room(fl, ri, c + fd):
				return false
	return true


## Fills fl.wall_row: every cell of the building's outer back wall (north or west of a room) with exactly one room cell beside it (the room
## in front), outside behind it (off the grid, or a notch: never an inner wall between two wings), not the street
## door behind the entry, not the stairs.
static func _mark_wall_rows(fl: Floor) -> void:
	var w := fl.w
	var h := fl.h
	fl.wall_row.resize(w * h)
	fl.wall_row.fill(-1)
	var room_of := fl.room_of
	var state := fl.state
	var ex := fl.entry.y * w + fl.entry.x
	for ri in fl.rooms.size():
		var R: Rect2i = fl.rooms[ri].rect
		# Only the back walls (north and west sides of the room): the kit draws those on the border row's outer
		# edge, so the row shows as floor. A front wall (south, east) is a cut-away stub drawn over its row:
		# a piece there would stand on top of the wall (owner 2026-12-07).
		for d: int in [0, 3]:
			var dv: Vector2i = DIRS[d]
			var a := Vector2i(R.position.x, R.position.y - 1) if d == 0 else (Vector2i(R.position.x, R.end.y) if d == 2 else (Vector2i(R.position.x - 1, R.position.y) if d == 3 else Vector2i(R.end.x, R.position.y)))
			var step := Vector2i(1, 0) if d % 2 == 0 else Vector2i(0, 1)
			for k in (R.size.x if d % 2 == 0 else R.size.y):
				var c := a + step * k
				if c.x < 0 or c.y < 0 or c.x >= w or c.y >= h:
					continue
				var i := c.y * w + c.x
				var fi := i - dv.y * w - dv.x
				if room_of[i] != -1 or state[i] == HOLE or room_of[fi] != ri or state[fi] == HOLE or fi == ex:
					continue
				# Only one room cell beside it, and outside behind it (not an inner wall between two wings).
				var sx := c.x + step.x
				var sy := c.y + step.y
				var tx := c.x - step.x
				var ty := c.y - step.y
				if (sx < w and sy < h and room_of[sy * w + sx] >= 0) or (tx >= 0 and ty >= 0 and room_of[ty * w + tx] >= 0):
					continue
				var bx := c.x + dv.x
				var by := c.y + dv.y
				if bx >= 0 and by >= 0 and bx < w and by < h and room_of[by * w + bx] != -1:
					continue
				fl.wall_row[i] = ri


## How much of side d of room rect R is the building's outer wall: 0 none, 1 all of it, 2 some.
static func _side_outer(fl: Floor, ri: int, R: Rect2i, d: int) -> int:
	var dv: Vector2i = DIRS[d]
	var a := Vector2i(R.position.x, R.position.y - 1) if d == 0 else (Vector2i(R.position.x, R.end.y) if d == 2 else (Vector2i(R.position.x - 1, R.position.y) if d == 3 else Vector2i(R.end.x, R.position.y)))
	var step := Vector2i(1, 0) if d % 2 == 0 else Vector2i(0, 1)
	var n := R.size.x if d % 2 == 0 else R.size.y
	var yes := 0
	for k in n:
		var c := a + step * k
		if c.x >= 0 and c.y >= 0 and c.x < fl.w and c.y < fl.h and fl.wall_row[c.y * fl.w + c.x] == ri:
			yes += 1
	return 0 if yes == 0 else (1 if yes == n else 2)


static func _wall_behind(fl: Floor, x: int, y: int, facing: int) -> int:
	var c := Vector2i(x, y) - DIRS[facing]
	if c.x < 0 or c.y < 0 or c.x >= fl.w or c.y >= fl.h:
		return -1
	return fl.wall_row[c.y * fl.w + c.x]


static func _in_room(fl: Floor, ri: int, c: Vector2i) -> bool:
	return c.x >= 0 and c.y >= 0 and c.x < fl.w and c.y < fl.h and fl.room_of[c.y * fl.w + c.x] == ri


## A bench or loom ("seat_front" in its rule) gets a chair on its working side, where whoever works it sits
## (owner 2026-12-07). False when there is no free cell beside it or the room would be cut in two.
static func _seat_in_front(fl: Floor, ri: int, rule: Dictionary, ctx: Dictionary) -> bool:
	if not rule.get("seat_front", false) or rule.get("seat_in_art", false):
		return true  # (no chair: none wanted, or the art has its own stool on the cell in front)
	var host: Dictionary = fl.pieces.back()
	var hr := Rect2i(host.pos, host.size)
	var fronts: Array = []
	var others: Array = []
	var held: Array = host.get("front_held", [])
	for y in range(hr.position.y, hr.end.y):
		for x in range(hr.position.x, hr.end.x):
			for d in 4:
				var c := Vector2i(x, y) + DIRS[d]
				if hr.has_point(c):
					continue
				var mine := held.has(c)  # (a cell kept open in front of this very piece: its chair may stand there)
				if mine:
					fl.state[c.y * fl.w + c.x] = FREE
				var ok := _fits(fl, ri, Rect2i(c, Vector2i.ONE))
				if mine:
					fl.state[c.y * fl.w + c.x] = RESV
				if ok:
					(fronts if d == host.facing else others).append([c, d])
	var row := _front_row(hr, host.facing)
	for cd: Array in fronts + others:
		var c: Vector2i = cd[0]
		var mine := held.has(c)
		if mine:
			fl.state[c.y * fl.w + c.x] = FREE
		var p := {"tag": "chair", "room": ri, "blocks": true, "role": "seat", "craft": "", "gap": [], "kids": 0, "pos": c,
			"size": Vector2i.ONE, "facing": (int(cd[1]) + 2) % 4}
		if row.size() == 2 and row.has(c):
			# A two-cell loom: the chair is drawn half a cell along, centred on the loom (owner 2026-12-08).
			var other: Vector2i = row[1] if row[0] == c else row[0]
			p.shift = Vector2(other - c) * 0.5
		_apply(fl, p)
		if _room_ok(fl, ri):
			p.id = ctx.next_piece
			ctx.next_piece += 1
			if mine:
				held.erase(c)
			return true
		_revert(fl, p)
		if mine:
			fl.state[c.y * fl.w + c.x] = RESV
	return false


static func _try_cands(fl: Floor, ri: int, cands: Array, base: Dictionary, ctx: Dictionary, seat_rule: Dictionary = {}) -> bool:
	for tries in MAX_TRIES:
		var best := -1
		var best_s := -INF
		for k in cands.size():
			if cands[k].score > best_s:
				best_s = cands[k].score
				best = k
		if best < 0:
			break
		var c: Dictionary = cands[best]
		cands[best].score = -INF
		var p := base.duplicate()
		p.pos = c.pos
		p.size = c.size
		p.facing = c.facing
		p.gap = c.gap
		p.front = c.get("front", [])
		_apply(fl, p)
		if _quick_ok(fl, ri, p) or _room_ok(fl, ri):
			p.id = ctx.next_piece
			ctx.next_piece += 1
			if not seat_rule.is_empty() and not _seat_in_front(fl, ri, seat_rule, ctx):
				ctx.next_piece -= 1
				_revert(fl, p)
				continue
			if c.has("host"):
				c.host.kids += 1
				p.host_face = c.host.facing
			return true
		_revert(fl, p)
	return false


static func _apply(fl: Floor, p: Dictionary) -> void:
	var r := Rect2i(p.pos, p.size)
	var n := 0  # (cells of the room's floor: a back row in the wall row was never walked)
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			fl.state[y * fl.w + x] = BLOCK if p.blocks else SOFT
			if fl.room_of[y * fl.w + x] >= 0:
				n += 1
	if p.blocks:
		fl.walkable -= n
		fl.rooms[p.room].walk -= n
	for g: Vector2i in p.gap:
		fl.state[g.y * fl.w + g.x] = RESV
	var held: Array = []  # (the open cells in front of a bench: kept clear of later furniture)
	for c: Vector2i in p.get("front", []):
		if fl.state[c.y * fl.w + c.x] == FREE:
			fl.state[c.y * fl.w + c.x] = RESV
			held.append(c)
	p.front_held = held
	fl.pieces.append(p)
	fl.rooms[p.room].pieces.append(p)


static func _revert(fl: Floor, p: Dictionary) -> void:
	var r := Rect2i(p.pos, p.size)
	var n := 0
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			fl.state[y * fl.w + x] = FREE
			if fl.room_of[y * fl.w + x] >= 0:
				n += 1
	if p.blocks:
		fl.walkable += n
		fl.rooms[p.room].walk += n
	for g: Vector2i in p.gap:
		fl.state[g.y * fl.w + g.x] = FREE
	for c: Vector2i in p.get("front_held", []):
		fl.state[c.y * fl.w + c.x] = FREE
	fl.pieces.pop_back()
	fl.rooms[p.room].pieces.pop_back()


## A cell where the anvil may stand at the forge's front corner: free floor, or a kept-clear one that is not the
## way in.
## The two cells in front of the ends of a piece's front row: [{cell, face (toward the other front cell), out}].
static func _front_ends(host: Dictionary) -> Array:
	var r := Rect2i(host.pos, host.size)
	var f: int = host.facing
	var fd: Vector2i = DIRS[f]
	var a: Vector2i = DIRS[(f + 1) % 4]
	var cells: Array = []
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if not r.has_point(Vector2i(x, y) + fd):
				cells.append(Vector2i(x, y) + fd)
	var out: Array = []
	if cells.size() < 2:
		return out
	cells.sort_custom(func(p: Vector2i, q: Vector2i) -> bool: return p.x * a.x + p.y * a.y < q.x * a.x + q.y * a.y)
	out.append({"cell": cells[0], "face": (f + 1) % 4, "out": -a})
	out.append({"cell": cells[cells.size() - 1], "face": (f + 3) % 4, "out": a})
	return out


## A counter against the wall has no cell behind it: the keeper stands beside it, in line with it.
static func _side_cell(fl: Floor, p: Dictionary) -> Vector2i:
	var r := Rect2i(p.pos, p.size)
	var side: Vector2i = DIRS[(p.facing + 1) % 4]
	for c: Vector2i in [r.position + (side if side.x + side.y > 0 else Vector2i.ZERO) * 0 - side, r.end - Vector2i.ONE + side]:
		if c.x >= 0 and c.y >= 0 and c.x < fl.w and c.y < fl.h and fl.room_of[c.y * fl.w + c.x] == p.room and _walk(fl.state[c.y * fl.w + c.x]):
			return c
	return NONE


static func _corner_ok(fl: Floor, ri: int, c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= fl.w or c.y >= fl.h or fl.room_of[c.y * fl.w + c.x] != ri or c == fl.rooms[ri].entry:
		return false
	for d: Dictionary in fl.doors:
		if d.a == c or d.b == c:
			return false
	var st: int = fl.state[c.y * fl.w + c.x]
	return st == FREE or st == RESV


static func _fits(fl: Floor, ri: int, r: Rect2i) -> bool:
	var w := fl.w
	if r.position.x < 0 or r.position.y < 0 or r.end.x > w or r.end.y > fl.h:
		return false
	var room_of := fl.room_of
	var state := fl.state
	for y in range(r.position.y, r.end.y):
		var i := y * w + r.position.x
		for x in r.size.x:
			if room_of[i + x] != ri or state[i + x] != FREE:
				return false
	return true


static func _cands(fl: Floor, ri: int, rule: Dictionary, place: String, rng: RandomNumberGenerator, only_size: int) -> Array:
	var room: Dictionary = fl.rooms[ri]
	var R: Rect2i = room.rect
	var sizes: Array = rule.get("sizes", DEFAULT_SIZES)
	var ns := sizes.size()
	var res: Array = []
	var near_tag := String(rule.get("near", ""))
	var prefer_far := String(rule.get("prefer", "")) == "far"
	var face_tag := String(rule.get("face", ""))
	if place == "front_corner":
		# One asset with its host (owner 2026-12-07): the anvil stands in front of one END cell of the forge, turned
		# toward the forge's other front cell, where the smith stands (forge above, anvil beside him).
		for host: Dictionary in fl.pieces:
			if host.room != ri or not rule.get("beside", []).has(host.tag):
				continue
			for e in _front_ends(host):
				if _corner_ok(fl, ri, e.cell):
					res.append({"pos": e.cell, "size": Vector2i.ONE, "facing": e.face, "gap": [], "score": rng.randf(), "host": host})
		return res
	if place == "beside":
		var hosts: Array = rule.get("beside", [])
		var per_host := int(rule.get("per_host", 2))
		var front_only := bool(rule.get("front_only", false))  # (stools: only on the counter's customer side)
		for host: Dictionary in fl.pieces:
			if host.room != ri or not hosts.has(host.tag) or host.kids >= per_host:
				continue
			var hr := Rect2i(host.pos, host.size)
			for y in range(hr.position.y, hr.end.y):
				for x in range(hr.position.x, hr.end.x):
					for d in 4:
						if front_only and d != host.facing:
							continue
						var c := Vector2i(x, y) + DIRS[d]
						if hr.has_point(c) or not _fits(fl, ri, Rect2i(c, Vector2i.ONE)):
							continue
						# Never sit a chair on the host's working side (a desk's front stays for the clerk).
						var s: float = rng.randf() - host.kids * 2.0 + _door_term(c, Rect2i(c, Vector2i.ONE), room)
						res.append({"pos": c, "size": Vector2i.ONE, "facing": (d + 2) % 4, "gap": [], "score": s, "host": host})
		return res
	# Every slot as 7 ints: x, y, size x, size y, facing (-1: toward a target), gap, size index.
	var slots := PackedInt32Array()
	for si in ns:
		if only_size >= 0 and si != only_size:
			continue
		var along := int(sizes[si][0])
		var depth := int(sizes[si][1])
		if place == "centre":
			var shapes: Array = [Vector2i(along, depth)]
			if along != depth:
				shapes.append(Vector2i(depth, along))
			for sz: Vector2i in shapes:
				for y in range(R.position.y, R.end.y - sz.y + 1):
					for x in range(R.position.x, R.end.x - sz.x + 1):
						_slot(slots, x, y, sz.x, sz.y, -1, 0, si)
			continue
		# Wall pieces: back against side d (or one staff cell off it), facing into the room.
		# g -1: the back row in the wall row of an outer wall (flush on the wall as drawn); 0: back on a partition.
		var gaps: Array = [-1, 1, 0] if rule.get("gap_behind", false) else [-1, 0]
		var back_only: bool = rule.get("back_wall_only", false) and (not (rule.get("required", false) or rule.get("role", "") == "workstation") or rule.get("outer_strict", false))
		for d in 4:
			if back_only and (d == 1 or d == 2):
				continue  # (only on the back walls the player sees)
			var sz := Vector2i(along, depth) if d % 2 == 0 else Vector2i(depth, along)
			var f := (d + 2) % 4
			var outer := _side_outer(fl, ri, R, d)  # (0: a partition, 1: all outer wall, 2: both)
			if back_only and outer == 0:
				continue
			for g: int in gaps:
				if (g == -1 and outer == 0) or (g == 0 and outer == 1):
					continue
				match d:
					0:
						for x in range(R.position.x, R.end.x - sz.x + 1):
							_slot(slots, x, R.position.y + g, sz.x, sz.y, f, g, si)
					2:
						for x in range(R.position.x, R.end.x - sz.x + 1):
							_slot(slots, x, R.end.y - sz.y - g, sz.x, sz.y, f, g, si)
					3:
						for y in range(R.position.y, R.end.y - sz.y + 1):
							_slot(slots, R.position.x + g, y, sz.x, sz.y, f, g, si)
					1:
						for y in range(R.position.y, R.end.y - sz.y + 1):
							_slot(slots, R.end.x - sz.x - g, y, sz.x, sz.y, f, g, si)
	# Big rooms: score a seeded sample of the slots (all of them for required and far-wall pieces).
	var n := slots.size() / 7
	var order := PackedInt32Array()
	var sample: bool = not rule.get("required", false) and place != "far_wall" and n > CAND_SAMPLE
	if sample:
		for k in CAND_SAMPLE:
			order.append(rng.randi_range(0, n - 1))
	else:
		order.resize(n)
		for k in n:
			order[k] = k
	var target: Vector2i = room.entry
	if face_tag != "":
		for p: Dictionary in room.pieces:
			if p.tag == face_tag:
				target = p.pos
	var w := fl.w
	var room_of := fl.room_of
	var state := fl.state
	var resv: Array = room.resv
	var wall_row := fl.wall_row
	var back_pref: bool = rule.get("back_wall_only", false)
	var only_faces: Array = rule.get("faces", [])
	var entry: Vector2i = room.entry
	var gap_strict: bool = rule.get("gap_strict", false)
	var no_gap: bool = rule.get("no_gap", false)
	var outer_only: bool = back_pref and (not (rule.get("required", false) or rule.get("role", "") == "workstation") or rule.get("outer_strict", false))
	var flush: bool = rule.get("flush", false)
	var gap_score := 8.0 if rule.get("role", "") == "counter" else 1.5
	var corner_free: bool = rule.get("corner_free", false)
	var front_clear: bool = rule.get("front_clear", false)
	var apart: Array = rule.get("apart", [])
	var pad := int(rule.get("pad", 0))  # (a round table: its four sides stay free floor for the chairs)
	var pack_tag := String(rule.get("pack", ""))  # (a run of this piece along a wall: the booths)
	for k: int in order:
		var o := k * 7
		var px := slots[o]
		var py := slots[o + 1]
		var sx := slots[o + 2]
		var sy := slots[o + 3]
		# Cheap rejections first (no cell reads).
		var g0 := slots[o + 5]
		if (gap_strict and g0 != 1) or (no_gap and g0 == 1):
			continue
		if outer_only:
			var fq := slots[o + 4]
			if not ((fq == 2 and py - 1 - g0 <= 0) or (fq == 1 and px - 1 - g0 <= 0)) and not (g0 == -1 and rule.get("notch_ok", false)):  # (also the outer walls of a wing)
				continue
		if slots[o + 4] >= 0 and not only_faces.is_empty() and not only_faces.has(float(slots[o + 4])):
			continue
		# Inline _fits: every cell in this room and free; a g -1 slot has its back row in this room's wall row.
		var f0 := slots[o + 4]
		var fx := px
		var fy := py
		var fsx := sx
		var fsy := sy
		var fit := true
		if f0 >= 0 and g0 <= 0:
			# The back row: a line of cells on side bd.
			var bd := (f0 + 2) % 4
			var bx := px + (sx - 1 if bd == 1 else 0)
			var by := py + (sy - 1 if bd == 2 else 0)
			var step := 1 if bd % 2 == 0 else w
			var cnt := sx if bd % 2 == 0 else sy
			var bi := by * w + bx
			if g0 == -1:
				if bx < 0 or by < 0 or bx + (cnt - 1 if bd % 2 == 0 else 0) >= w or by + (0 if bd % 2 == 0 else cnt - 1) >= fl.h:
					continue
				for k2 in cnt:
					if wall_row[bi + k2 * step] != ri or state[bi + k2 * step] != FREE:
						fit = false
						break
				if not fit:
					continue
				# (the rest of the rect is checked below)
				match bd:
					0:
						fy += 1
						fsy -= 1
					2:
						fsy -= 1
					3:
						fx += 1
						fsx -= 1
					1:
						fsx -= 1
			else:
				# Back on this room's own wall row: then it must stand in it, never a cell off it.
				var bdv: Vector2i = DIRS[bd]
				var ox := bx + bdv.x
				var oy := by + bdv.y
				if ox >= 0 and oy >= 0 and ox + (cnt - 1 if bd % 2 == 0 else 0) < w and oy + (0 if bd % 2 == 0 else cnt - 1) < fl.h:
					var oi := oy * w + ox
					for k2 in cnt:
						if wall_row[oi + k2 * step] == ri:
							fit = false
							break
				if not fit:
					continue
		for yy in range(fy, fy + fsy):
			var i0 := yy * w + fx
			for xx in fsx:
				if room_of[i0 + xx] != ri or state[i0 + xx] != FREE:
					fit = false
					break
			if not fit:
				break
		if not fit:
			continue
		if pad > 0 and not (_fits(fl, ri, Rect2i(px, py - pad, sx, pad)) and _fits(fl, ri, Rect2i(px, py + sy, sx, pad))
				and _fits(fl, ri, Rect2i(px - pad, py, pad, sy)) and _fits(fl, ri, Rect2i(px + sx, py, pad, sy))):
			continue
		var r := Rect2i(px, py, sx, sy)
		var facing := slots[o + 4]
		var g := slots[o + 5]
		var gap: Array = []
		if g == 1:
			var gr: Rect2i
			match (facing + 2) % 4:
				0: gr = Rect2i(r.position.x, r.position.y - 1, r.size.x, 1)
				2: gr = Rect2i(r.position.x, r.end.y, r.size.x, 1)
				3: gr = Rect2i(r.position.x - 1, r.position.y, 1, r.size.y)
				_: gr = Rect2i(r.end.x, r.position.y, 1, r.size.y)
			if not _fits(fl, ri, gr):
				continue
			for yy in range(gr.position.y, gr.end.y):
				for xx in range(gr.position.x, gr.end.x):
					gap.append(Vector2i(xx, yy))
		var outer_bonus := 0.0
		if back_pref:
			# Wall decoration: only on the back walls the player sees (facing S or E, the back to the building's own
			# outer wall, a gap behind the piece allowed), never against a room partition or a front wall (owner
			# 2026-12-07: nothing floating). Required pieces (the counter) only prefer such a spot.
			var on_outer := (facing == 1 or facing == 2)
			if on_outer:
				if facing == 2:
					on_outer = py - 1 - g <= 0
				else:
					on_outer = px - 1 - g <= 0
			if not on_outer and outer_only:
				continue
			if on_outer:
				outer_bonus = 6.0
		if flush:
			# A bench stands against a back wall of the building (owner 2026-12-07), never with a gap behind it.
			var fo := (facing == 1 or facing == 2) and ((py - 1 - g <= 0) if facing == 2 else (px - 1 - g <= 0))
			outer_bonus = (12.0 if g == 0 else 4.0) if fo else 0.0
		if back_pref and ((facing == 0 and py + sy >= fl.h - 1) or (facing == 3 and px + sx >= w - 1)):
			# Never with its back right on a front wall (owner 2026-12-08): the cut-away wall is drawn under the room, so
			# the piece would stand over it; it stands a row off and InteriorView draws it back toward the wall.
			outer_bonus -= 30.0
		var front: Array = []
		if front_clear and facing >= 0:
			# A bench keeps the cells in front of it open (owner 2026-12-08): free floor of this room, kept for whoever works it.
			if not _front_open(fl, ri, px, py, sx, sy, facing):
				continue
			front = _front_row(r, facing)
		if not apart.is_empty() and _near_any(fl, ri, r, apart):
			continue
		# Keep away from doors and the other kept-clear cells.
		var dd := 99
		for c: Vector2i in resv:
			var ddx := maxi(maxi(px - c.x, 0), c.x - (px + sx - 1))
			var ddy := maxi(maxi(py - c.y, 0), c.y - (py + sy - 1))
			dd = mini(dd, ddx + ddy)
		var door_term := 1.5 if dd >= 99 else minf(dd, 3) * 0.5 - (1.5 if dd <= 1 else 0.0)
		var s := rng.randf() + (ns - 1 - slots[o + 6]) * 2.0 + (gap_score if g == 1 else 0.0) + door_term + outer_bonus
		if pack_tag != "" and facing >= 0:
			# A run of the same piece (the booths): the first in a corner of the room, the next touching the last, so the
			# floor keeps no gaps between them.
			var rg := r.grow(1)
			var touching := false
			var any_same := false
			for q: Dictionary in fl.pieces:
				if q.room == ri and q.tag == pack_tag:
					any_same = true
					var qr := Rect2i(q.pos, q.size)
					if q.facing == facing and rg.intersects(qr):
						touching = true
			if touching:
				s += 10.0
			elif not any_same:
				var near_x := mini(r.position.x - R.position.x, R.end.x - r.end.x) <= 1
				var near_y := mini(r.position.y - R.position.y, R.end.y - r.end.y) <= 1
				if near_x and near_y:
					s += 6.0
		if facing < 0:
			var margin := mini(mini(r.position.x - R.position.x, r.position.y - R.position.y), mini(R.end.x - r.end.x, R.end.y - r.end.y))
			s += minf(margin, 2) * 1.0 + _spread(fl, ri, r) * 0.8
			facing = _toward(r, target)
			if not only_faces.is_empty() and not only_faces.has(float(facing)):
				facing = int(only_faces[0]) if only_faces.has(1.0) and facing == 3 else 2
			# Pieces facing something (pews) turn their long side toward it.
			if face_tag != "" and sx != sy and (sx > sy) != (facing % 2 == 0):
				continue
		elif place == "far_wall":
			# The wall opposite the door, centred on it, facing the door.
			var wd := (facing + 2) % 4
			var mid := (r.position.x + r.size.x * 0.5 - (R.position.x + R.size.x * 0.5)) if wd % 2 == 0 \
				else (r.position.y + r.size.y * 0.5 - (R.position.y + R.size.y * 0.5))
			s += _wall_dist(R, wd, entry) * 2.0 - absf(mid) * 0.8
		elif prefer_far:
			s += _dist(r, entry) * 0.6
		if not only_faces.is_empty() and facing >= 0 and not only_faces.has(float(facing)):
			continue
		if corner_free and facing >= 0:
			# Room for the anvil in front of an end of the piece, without cutting off the cells beyond it.
			var any := false
			for e in _front_ends({"pos": r.position, "size": r.size, "facing": facing}):
				if _corner_ok(fl, ri, e.cell) and not _corner_ok(fl, ri, e.cell + e.out):
					any = true
			if not any:
				continue
		if near_tag != "":
			s -= _near_dist(fl, ri, r, near_tag) * 1.5
		if facing >= 0 and front_clear and front.is_empty():
			# (a centre piece turned only now: its front row must be open too)
			front = _front_row(r, facing)
			var ok2 := true
			for c: Vector2i in front:
				if not _in_room(fl, ri, c) or not _walk(state[c.y * w + c.x]):
					ok2 = false
			if not ok2:
				continue
		res.append({"pos": r.position, "size": r.size, "facing": facing, "gap": gap, "score": s, "front": front})
	return res


## True when piece p shows its back to the camera (facing N or W) one row off the building's front wall (a free
## floor row, then the cut-away stub on the border row): InteriorView draws it a little back toward that wall.
static func _backs_on_front(fl: Floor, p: Dictionary) -> bool:
	var f: int = p.facing
	if f != 0 and f != 3:
		return false
	var bd: Vector2i = DIRS[(f + 2) % 4]
	for c: Vector2i in _front_row(Rect2i(p.pos, p.size), (f + 2) % 4):
		var wc := c + bd
		var o := wc + bd
		if c.x < 0 or c.y < 0 or c.x >= fl.w or c.y >= fl.h or fl.room_of[c.y * fl.w + c.x] != p.room:
			return false
		if wc.x < 0 or wc.y < 0 or wc.x >= fl.w or wc.y >= fl.h or fl.room_of[wc.y * fl.w + wc.x] != -1:
			return false
		if o.x >= 0 and o.y >= 0 and o.x < fl.w and o.y < fl.h:
			return false
	return true


## True when every cell just in front of rect (x, y, sx, sy) facing f is walkable floor of room ri (no allocation: hot).
static func _front_open(fl: Floor, ri: int, x: int, y: int, sx: int, sy: int, f: int) -> bool:
	var fd: Vector2i = DIRS[f]
	var n := sx if f % 2 == 0 else sy
	var cx := x + (0 if f != 1 else sx - 1) + fd.x
	var cy := y + (0 if f != 2 else sy - 1) + fd.y
	var st := Vector2i(1, 0) if f % 2 == 0 else Vector2i(0, 1)
	for k in n:
		if cx < 0 or cy < 0 or cx >= fl.w or cy >= fl.h:
			return false
		var i := cy * fl.w + cx
		if fl.room_of[i] != ri or not _walk(fl.state[i]):
			return false
		cx += st.x
		cy += st.y
	return true


## The cells just in front of rect r facing f (one per cell of its front row).
static func _front_row(r: Rect2i, f: int) -> Array:
	var fd: Vector2i = DIRS[f]
	var out: Array = []
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			var c := Vector2i(x, y) + fd
			if not r.has_point(c):
				out.append(c)
	return out


## True when a piece of room ri tagged one of `tags` is within one cell of rect r (no free cell between them).
static func _near_any(fl: Floor, ri: int, r: Rect2i, tags: Array) -> bool:
	var grown := r.grow(1)
	for p: Dictionary in fl.rooms[ri].pieces:
		if tags.has(p.tag) and grown.intersects(Rect2i(p.pos, p.size)):
			return true
	return false


static func _slot(a: PackedInt32Array, x: int, y: int, sx: int, sy: int, f: int, g: int, si: int) -> void:
	var o := a.size()
	a.resize(o + 7)
	a[o] = x
	a[o + 1] = y
	a[o + 2] = sx
	a[o + 3] = sy
	a[o + 4] = f
	a[o + 5] = g
	a[o + 6] = si


## A strip from the throne's front toward the room's door (the carpet).
static func _runner_cands(fl: Floor, ri: int, rule: Dictionary) -> Array:
	for t: Dictionary in fl.pieces:
		if t.room != ri or t.tag != "throne":
			continue
		var v := DIRS[t.facing]
		var c: Vector2i = t.pos + (v if v.x <= 0 and v.y <= 0 else v * Vector2i(t.size))
		var cells: Array = []
		while cells.size() < int(rule.get("max_len", 6)) and _fits(fl, ri, Rect2i(c, Vector2i.ONE)):
			cells.append(c)
			c += v
		if cells.size() >= 2:
			var bb := _bbox(cells)
			return [{"pos": bb.position, "size": bb.size, "facing": t.facing, "gap": [], "score": 0.0}]
	return []


## Cell bars: a barred line two cells off the wall farthest from the room's door, split into cells of
## three with dividers, each with a gap (its cell door).
static func _place_bars(fl: Floor, ri: int, base: Dictionary, ctx: Dictionary) -> bool:
	var room: Dictionary = fl.rooms[ri]
	var R: Rect2i = room.rect
	var sides: Array = [0, 1, 2, 3]
	sides.sort_custom(func(a: int, b: int) -> bool: return _wall_dist(R, a, room.entry) > _wall_dist(R, b, room.entry))
	for d: int in sides:
		var depth := R.size.y if d % 2 == 0 else R.size.x
		var length := R.size.x if d % 2 == 0 else R.size.y
		if depth < 4 or length < 3:
			continue
		# Local frame: u runs along the wall, v away from it (0 = against the wall).
		var cell_at := func(u: int, v: int) -> Vector2i:
			match d:
				0: return Vector2i(R.position.x + u, R.position.y + v)
				2: return Vector2i(R.position.x + u, R.end.y - 1 - v)
				3: return Vector2i(R.position.x + v, R.position.y + u)
			return Vector2i(R.end.x - 1 - v, R.position.y + u)
		# The longest run of columns whose three cells off the wall are free (doors stay outside).
		var a := -1
		var b := -2
		var run := -1
		for u in length + 1:
			var free := u < length
			if free:
				for v in 3:
					if not _fits(fl, ri, Rect2i(cell_at.call(u, v), Vector2i.ONE)):
						free = false
						break
			if free and run < 0:
				run = u
			elif not free and run >= 0:
				if u - run > b - a + 1:
					a = run
					b = u - 1
				run = -1
		# Posts (1x2 bars against the wall) close the open ends of the run and split it into cells of 3.
		var posts: Array = []
		var lo := a
		var hi := b
		if a > 0:
			posts.append(a)
			lo = a + 1
		if b < length - 1:
			posts.append(b)
			hi = b - 1
		if hi - lo + 1 < 1 or b - a + 1 < 3:
			continue
		for u in range(lo + 3, hi, 4):
			posts.append(u)
		var gaps: Array = []
		var s0 := lo
		var cuts: Array = posts.filter(func(u: int) -> bool: return u > lo and u <= hi)
		cuts.sort()
		for u: int in cuts + [hi + 1]:
			if u > s0:
				gaps.append((s0 + u - 1) / 2)
			s0 = u + 1
		var added: Array = []
		var seg_start := -1
		for u in range(a, b + 2):
			var bar := u <= b and not gaps.has(u)
			if bar and seg_start < 0:
				seg_start = u
			elif not bar and seg_start >= 0:
				added.append(_bar_piece(base, cell_at.call(seg_start, 2), cell_at.call(u - 1, 2), d))
				seg_start = -1
		for u: int in posts:
			added.append(_bar_piece(base, cell_at.call(u, 0), cell_at.call(u, 1), d))
		for p: Dictionary in added:
			_apply(fl, p)
		if _room_ok(fl, ri):
			for p: Dictionary in added:
				p.id = ctx.next_piece
				ctx.next_piece += 1
			return true
		for k in range(added.size() - 1, -1, -1):
			_revert(fl, added[k])
	return false


static func _bar_piece(base: Dictionary, a: Vector2i, b: Vector2i, d: int) -> Dictionary:
	var p := base.duplicate()
	var bb := _bbox([a, b])
	p.pos = bb.position
	p.size = bb.size
	p.facing = (d + 2) % 4
	p.gap = []
	return p


static func _wall_dist(R: Rect2i, d: int, c: Vector2i) -> int:
	match d:
		0: return c.y - R.position.y
		2: return R.end.y - 1 - c.y
		3: return c.x - R.position.x
	return R.end.x - 1 - c.x


static func _door_term(_c: Vector2i, r: Rect2i, room: Dictionary) -> float:
	var best := 99
	for c: Vector2i in room.resv:
		best = mini(best, _dist(r, c))
	if best >= 99:
		return 1.5
	return minf(best, 3) * 0.5 - (1.5 if best <= 1 else 0.0)


static func _spread(fl: Floor, ri: int, r: Rect2i) -> float:
	var best := 3
	for p: Dictionary in fl.rooms[ri].pieces:
		if p.blocks:
			best = mini(best, _rect_dist(r, Rect2i(p.pos, p.size)))
	return best


static func _near_dist(fl: Floor, ri: int, r: Rect2i, tag: String) -> float:
	var best := 99
	for p: Dictionary in fl.rooms[ri].pieces:
		if p.tag == tag:
			best = mini(best, _rect_dist(r, Rect2i(p.pos, p.size)))
	return 0.0 if best >= 99 else float(best)


static func _dist(r: Rect2i, c: Vector2i) -> int:
	var dx := maxi(maxi(r.position.x - c.x, 0), c.x - (r.end.x - 1))
	var dy := maxi(maxi(r.position.y - c.y, 0), c.y - (r.end.y - 1))
	return dx + dy


static func _rect_dist(a: Rect2i, b: Rect2i) -> int:
	var dx := maxi(maxi(a.position.x - b.end.x + 1, 0), b.position.x - a.end.x + 1)
	var dy := maxi(maxi(a.position.y - b.end.y + 1, 0), b.position.y - a.end.y + 1)
	return dx + dy


static func _toward(r: Rect2i, target: Vector2i) -> int:
	var c := Vector2(r.position) + Vector2(r.size) * 0.5
	var v: Vector2 = Vector2(target) + Vector2(0.5, 0.5) - c
	if absf(v.x) > absf(v.y):
		return 1 if v.x > 0 else 3
	return 2 if v.y > 0 else 0


static func _clamp_to(r: Rect2i, c: Vector2i) -> Vector2i:
	return Vector2i(clampi(c.x, r.position.x, r.end.x - 1), clampi(c.y, r.position.y, r.end.y - 1))


static func _bbox(cells: Array) -> Rect2i:
	var mx := Vector2i(cells[0])
	var mn := Vector2i(cells[0])
	for c: Vector2i in cells:
		mx = Vector2i(maxi(mx.x, c.x), maxi(mx.y, c.y))
		mn = Vector2i(mini(mn.x, c.x), mini(mn.y, c.y))
	return Rect2i(mn, mx - mn + Vector2i.ONE)


static func _world(cells: Array, off: Vector2i) -> Array:
	var res: Array = []
	for c: Vector2i in cells:
		res.append(c + off)
	return res


# --- Output ---------------------------------------------------------------------------------------

static func _floor_out(fl: Floor, off: Vector2i, stair_out: Dictionary, street_cell: Vector2i, facing: int) -> Dictionary:
	var rooms: Array = []
	for r: Dictionary in fl.rooms:
		rooms.append({"id": r.id, "type": r.type, "cells": _world(r.cells, off), "rect": Rect2i(r.rect.position + off, r.rect.size),
			"public": r.public, "entry": r.entry + off})
	var doors: Array = []
	if fl.level == 0:
		var pub: Dictionary = fl.rooms[fl.room_of[fl.entry.y * fl.w + fl.entry.x]]
		doors.append({"id": 0, "cell": street_cell + off, "to": fl.entry + off, "dir": DIR_NAMES[(facing + 2) % 4],
			"between": [pub.id, "street"], "kind": "street"})
	for d: Dictionary in fl.doors:
		var v: Vector2i = d.b - d.a
		doors.append({"id": d.id, "cell": d.a + off, "to": d.b + off, "dir": DIR_NAMES[DIRS.find(v)],
			"between": [fl.rooms[d.ra].id, fl.rooms[d.rb].id], "kind": "interior"})
	var furniture: Array = []
	for p: Dictionary in fl.pieces:
		var use := _access_cell(fl, p)
		furniture.append({"id": p.id, "tag": p.tag, "cell": p.pos + off, "size": p.size, "facing": DIR_NAMES[p.facing],
			"room": fl.rooms[p.room].id, "role_anchor": p.role, "craft": p.craft, "blocks": p.blocks, "host_face": int(p.get("host_face", -1)),
			"shift": p.get("shift", Vector2.ZERO), "on_front": _backs_on_front(fl, p),
			"use_cell": (use + off) if use != NONE else NONE, "staff_cell": (p.gap[p.gap.size() / 2] + off) if not p.gap.is_empty() else (_side_cell(fl, p) + off if p.role == "counter" and _side_cell(fl, p) != NONE else NONE)})
		for k: String in ["flip", "loose"]:
			if p.get(k, false):
				furniture[-1][k] = true
	return {"level": fl.level, "rooms": rooms, "doors": doors, "stairs": [stair_out] if not stair_out.is_empty() else [],
		"openings": _world(fl.holes, off) if fl.level > 0 else [], "furniture": furniture}


static func _collect_roles(floors: Array, out: Dictionary, off: Vector2i) -> void:
	for fi in floors.size():
		var fl: Floor = floors[fi]
		var fo: Dictionary = out.floors[fi]
		for k in fl.pieces.size():
			var p: Dictionary = fl.pieces[k]
			var po: Dictionary = fo.furniture[k]
			match p.role:
				"seat":
					for y in p.size.y:
						for x in p.size.x:
							var sf: String = po.facing
							if p.get("seat_ends", false):
								# A booth: the benches are its two end rows along its long side, the table between; each
								# bench seat looks across at the other (not at the wall).
								var long_x: bool = p.size.x >= p.size.y
								var idx: int = x if long_x else y
								var last: int = (p.size.x if long_x else p.size.y) - 1
								if idx != 0 and idx != last:
									continue
								sf = DIR_NAMES[(1 if idx == 0 else 3) if long_x else (2 if idx == 0 else 0)]
							out.seats.append({"cell": p.pos + off + Vector2i(x, y), "floor": fl.level, "room": po.room, "tag": p.tag, "facing": sf})
				"bed":
					out.beds.append({"cell": po.cell, "size": p.size, "floor": fl.level, "room": po.room, "tag": p.tag, "use_cell": po.use_cell})
				"workstation":
					if not out.workstations.has(p.craft):
						out.workstations[p.craft] = []
					out.workstations[p.craft].append({"tag": p.tag, "cell": po.cell, "size": p.size, "floor": fl.level,
						"room": po.room, "use_cell": po.use_cell})


## A booth stands with its back in the wall row (tight in a corner: in two of them), where nobody walks. Whoever sits on a bench
## there walks to `from`, a free floor cell beside the booth's floor, and slides in; `cell` is where they sit. Every such seat of
## the finished layout `out` gets a `from` of its own, the nearest first, so two people never wait on one cell; a seat for which
## none is left goes.
static func seat_ways(out: Dictionary) -> void:
	for fl: Dictionary in out["floors"]:
		var room_of := {}
		for r: Dictionary in fl["rooms"]:
			for c: Vector2i in r["cells"]:
				room_of[c] = r["id"]
		var taken := {}  # cells that are sat on, stood behind, blocked or passed through
		for d: Dictionary in fl["doors"]:
			taken[d["cell"]] = true
			taken[d["to"]] = true
		for st: Dictionary in fl["stairs"]:
			for k: String in ["foot", "foot_in", "landing", "landing_in"]:
				taken[st.get(k, NONE)] = true
		for p: Dictionary in fl["furniture"]:
			taken[p["staff_cell"]] = true
			if p["role_anchor"] == "workstation":
				taken[p["use_cell"]] = true
			if p["blocks"] or p["role_anchor"] == "seat":
				for c: Vector2i in _cells_of(p):
					taken[c] = true
		for p: Dictionary in fl["furniture"]:
			if p["role_anchor"] != "seat":
				continue
			var pr := Rect2i(p["cell"], p["size"])
			var need: Array = (out["seats"] as Array).filter(func(s: Dictionary) -> bool:
				return s["floor"] == fl["level"] and pr.has_point(s["cell"]) and not room_of.has(s["cell"]))
			if need.is_empty():
				continue
			var beside: Array = []
			for c: Vector2i in _cells_of(p):
				for d in DIRS:
					if room_of.has(c) and room_of.get(c + d, -1) == room_of[c] and not taken.has(c + d) and not beside.has(c + d):
						beside.append(c + d)
			# (told apart by the way the piece faces, so that a room and its mirror image are used alike)
			var ahead := DIRS[DIR_NAMES.find(p["facing"])]
			var along := Vector2i(absi(ahead.y), absi(ahead.x))
			var rank := func(v: Vector2i) -> int: return 100 * (v.x * ahead.x + v.y * ahead.y) + v.x * along.x + v.y * along.y
			need.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return rank.call(a["cell"] - pr.position) < rank.call(b["cell"] - pr.position))
			for s: Dictionary in need:
				var best := NONE
				var best_d := 1 << 30
				for c: Vector2i in beside:
					var way: Vector2i = c - s["cell"]
					var d: int = 10000 * way.length_squared() + rank.call(way)
					if d < best_d:
						best_d = d
						best = c
				if best != NONE:
					s["from"] = best
					taken[best] = true
					beside.erase(best)
		out["seats"] = (out["seats"] as Array).filter(func(s: Dictionary) -> bool:
			return s["floor"] != fl["level"] or s.has("from") or room_of.has(s["cell"]))


static func _cells_of(p: Dictionary) -> Array[Vector2i]:
	var res: Array[Vector2i] = []
	for y in range(p["cell"].y, p["cell"].y + p["size"].y):
		for x in range(p["cell"].x, p["cell"].x + p["size"].x):
			res.append(Vector2i(x, y))
	return res


static func _npc_anchors(floors: Array, tdef: Dictionary, out: Dictionary, off: Vector2i, rng: RandomNumberGenerator) -> void:
	var prefs_all: Dictionary = _rules.get("npc_roles", {})
	var used := {}
	var roles: Dictionary = tdef.get("roles", {})
	for role: String in roles:
		for k in int(roles[role]):
			var prefs: Array = prefs_all.get(role, ["@public"]).duplicate()
			prefs.append_array(["@public", "@any", "@shared"])
			var got := {}
			for pref: String in prefs:
				got = _anchor(floors, pref, used, off, rng)
				if not got.is_empty():
					break
			if got.is_empty():
				out.problems.append("no anchor for %s" % role)
				continue
			used[Vector3i(got.cell.x, got.cell.y, got.floor)] = true
			got.role = role
			got.index = k
			out.npc_anchors.append(got)


static func _anchor(floors: Array, pref: String, used: Dictionary, off: Vector2i, rng: RandomNumberGenerator) -> Dictionary:
	var f0: Floor = floors[0]
	if pref == "@door":
		for dv in DIRS:
			var c := f0.entry + dv
			var i := c.y * f0.w + c.x
			if c.x > 0 and c.y > 0 and c.x < f0.w - 1 and c.y < f0.h - 1 and f0.state[i] == FREE \
					and f0.room_of[i] == f0.room_of[f0.entry.y * f0.w + f0.entry.x] and not used.has(Vector3i(c.x + off.x, c.y + off.y, 0)):
				return {"cell": c + off, "floor": 0, "room": f0.rooms[f0.room_of[i]].id, "at": "door"}
		return {}
	if pref.begins_with("@"):
		var want := pref.trim_prefix("@room:") if pref.begins_with("@room:") else ""
		for fl: Floor in floors:
			for r: Dictionary in fl.rooms:
				if (pref == "@public" and not (r.public and fl.level == 0)) or (want != "" and r.type != want):
					continue
				# @any and @shared also take kept-clear cells (doors, the landing); @shared a cell
				# another NPC already uses (tiny buildings with more NPCs than free cells).
				var free: Array = []
				for c: Vector2i in r.cells:
					var st := fl.state[c.y * fl.w + c.x]
					var ok := st == FREE or (pref != "@public" and want == "" and (st == RESV or st == SOFT))
					if ok and (pref == "@shared" or not used.has(Vector3i(c.x + off.x, c.y + off.y, fl.level))):
						free.append(c)
				if not free.is_empty():
					var c: Vector2i = free[rng.randi_range(0, free.size() - 1)]
					return {"cell": c + off, "floor": fl.level, "room": r.id, "at": pref}
		return {}
	for fl: Floor in floors:
		for p: Dictionary in fl.pieces:
			if p.tag != pref:
				continue
			var c: Vector2i
			if p.role == "seat":
				c = p.pos
			elif not p.gap.is_empty():
				c = p.gap[p.gap.size() / 2]
			else:
				c = _access_cell(fl, p)
			if c == NONE or used.has(Vector3i(c.x + off.x, c.y + off.y, fl.level)):
				continue
			return {"cell": c + off, "floor": fl.level, "room": fl.rooms[p.room].id, "at": pref, "piece": p.id}
	return {}
