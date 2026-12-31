class_name TownsfolkSchedule
extends RefCounted
## A townsperson's day as data (roadmap 14.5): the routine that picks what to do next (errands,
## home, the tavern, a guard's beat, a farmer's fields; set by SettlementTown._assign_routines),
## and where they are in it. An Npc node walks it on screen; off screen, and while nobody is near
## enough for the node to exist, it runs here without pathfinding: a trip takes the straight-line
## (octile) distance x `detour` / walking speed, then they are there.
##
## SettlementStreamer keeps one per townsperson of the home city, so people are found where their
## day has taken them (not back at home) when their part of town streams in again.
##
## Roadmap 14.9: staff and the watch have a routine "shift" (day / night / all; see _plan_shift and
## data/settlement/roles.json): on duty at their work spots (or a guard's patrol), off duty asleep,
## at the tavern, home or on errands.

const NO_CELL := Vector2i(-99999, -99999)

enum Mode { REST, TRIP }

var npc_name := ""
var role := ""
var home: Vector2i
var wander := 4  # tiles from home; -1 = anywhere in town
var town_area: Rect2i
## Indoor workers (shopkeepers) keep to this floor area; empty = anywhere nearby.
var stay_in := Rect2i()
var routine: Dictionary = {}
var rest_time_min := 2.0
var rest_time_max := 7.0
var speed := 1.7 * Walker.PACE  # cells a second
var rng := RandomNumberGenerator.new()

var cell: Vector2i
var mode := Mode.REST
var rest_left := 0.0
var face := NO_CELL  # what they face while they stay (NO_CELL: keep facing as they are)
var seat := NO_CELL  # the tavern seat they sit on
var at_table: Array = []  # ... with a table before it: [what they sit on, what they sit at]
var seat_from := NO_CELL  # and the cell they walked to for it, where `cell` stays: the seat, or the floor beside a booth
var next: Dictionary = {}  # the plan of the trip under way: {to, kind, dwell, face, margin[, seat]}
var trip_from: Vector2i
var trip_to: Vector2i
var trip_left := 0.0
var trip_total := 0.0
var patrol_i := 0
var anchor := NO_CELL  # on duty (14.9): the work spot strolls stay round
var trips := 0  # (stats: trips made without pathfinding)
var held := NO_CELL  # the square or tavern spot reserved in Npc.seat_taken (idle townsfolk)


func _init(spec: Dictionary, default_area: Rect2i, rng_seed: int) -> void:
	npc_name = String(spec.get("name", ""))
	role = String(spec.get("role", ""))
	home = spec.get("home", Vector2i.ZERO)
	wander = int(spec.get("wander", 4))
	town_area = spec.get("area", default_area)
	stay_in = spec.get("stay_in", Rect2i())
	routine = spec.get("routine", {})
	if stay_in.has_area():
		rest_time_min = 6.0  # behind the counter: they don't pace about
		rest_time_max = 16.0
	rng.seed = rng_seed
	cell = home
	trip_from = home
	trip_to = home
	patrol_i = rng.randi_range(0, 9)
	if not (routine.get("work", []) as Array).is_empty() and routine["work"][0] == home:
		anchor = home  # (staff start on their work spot: free to stroll round it at once)
	rest_left = rng.randf_range(0.0, rest_time_max)  # don't all start walking at once


## When the town comes into being, a guest of a tavern sits at a table and the minstrel plays: they do not walk there from their doors first.
func settle() -> void:
	var stage: Dictionary = routine.get("stage", routine.get("stall", {})) if on_duty() else {}
	var seats: Array = [stage] if not stage.is_empty() else routine.get("seats", []) if not routine.has("shift") else []
	if seats.is_empty():
		if routine.has("idle") and BuildingShape.layout_version >= SettlementLayout.NEW_LOTS:  # (the market is full of people from the start)
			var ip := _idle_plan(Npc.phase)
			if not ip.is_empty():
				cell = ip.get("seat_from", ip["to"])
				arrive(ip)
				rest_left *= rng.randf_range(0.3, 1.0)
		return
	var p := _seat_plan(seats)
	if p.is_empty():
		return
	if not stage.is_empty():
		p["face"] = Vector2i(stage["face"])
	cell = p["seat_from"]
	arrive(p)
	rest_left *= rng.randf_range(0.3, 1.0)


static func data() -> Dictionary:
	return NavGrid.data().get("offscreen", {})


# --- choosing (shared by the node and the off-screen run) -------------------------------------------

## True while a worker with a shift (roadmap 14.9: routine "shift" day / night / all) is on duty in
## `phase` (day: Morning and Midday; night: Evening and Night).
func on_duty(phase: String = Npc.phase) -> bool:
	match String(routine.get("shift", "")):
		"all":
			return true
		"day":
			return phase == "Morning" or phase == "Midday"
		"night":
			return phase == "Evening" or phase == "Night"
		"hours":
			if routine.has("hired") and not Npc.hero_sells:
				return false
			return Npc.hour >= float(routine["hours"][0]) and Npc.hour < float(routine["hours"][1])
	return false


## What to do next from the routine: {to, kind, dwell, face, margin[, seat, seat_from]} (a seat is reserved in
## Npc.seat_taken), or {} for a stroll (no routine, or nothing in it for now).
func plan(gen: WorldGenerator) -> Dictionary:
	if routine.is_empty():
		return {}
	if routine.has("shift"):
		return _plan_shift()
	var phase := Npc.phase
	var evening := phase == "Evening"
	var night := phase == "Night"
	if routine.has("idle"):  # no trade: a square by day, the tavern by night
		var ip := _idle_plan(phase)
		if not ip.is_empty():
			return ip
	# A seat at the tavern: patrons always, evening drinkers in the evening (some stay late).
	var seats: Array = routine.get("seats", [])
	if seats.is_empty() and (evening or (night and rng.randf() < 0.3)):
		seats = routine.get("evening_seats", [])
	if not seats.is_empty() and rng.randf() < _seat_chance(seats):
		var sp := _seat_plan(seats)
		if not sp.is_empty():
			return sp
	var inside: Vector2i = routine.get("inside", home)
	if (night or (evening and role != "guard")) and routine.has("inside"):
		return _go(inside, "home", rng.randf_range(40.0, 90.0), inside)
	match role:
		"guard":
			var beat: Array = routine.get("patrol", [])
			if beat.is_empty():
				return {}
			patrol_i = (patrol_i + 1) % beat.size()
			var post: Vector2i = beat[patrol_i]
			return _go(post, "post", rng.randf_range(5.0, 14.0), post + Vector2i(1, 1))
		"farmer":
			var fields: Array = routine.get("fields", [])
			if fields.is_empty():
				return {}
			var crop: Vector2i = fields[rng.randi_range(0, fields.size() - 1)]
			var spot := _beside(gen, crop)
			return {} if spot == NO_CELL else _go(spot, "work", rng.randf_range(18.0, 40.0), crop)
	# Townsfolk: an errand, or a while at home.
	var errands: Array = routine.get("errands", [])
	if not errands.is_empty() and rng.randf() < 0.75:
		var to: Vector2i = errands[rng.randi_range(0, errands.size() - 1)]
		return _go(to, "errand", rng.randf_range(10.0, 26.0), to + Vector2i(-1, -1))
	return _go(inside, "home", rng.randf_range(15.0, 35.0), inside)


## Idle townsfolk (roles.json "squares"): by day a spot in an open square (standing, beside a bench or
## chatting with whoever's nearest), in the Evening and Night a tavern seat, else a standing spot in the
## tavern; {} otherwise (the usual errands and home). Spots are reserved in Npc.seat_taken.
func _idle_plan(phase: String) -> Dictionary:
	var cfg: Dictionary = SettlementTown.roles_data().get("squares", {})
	if phase == "Morning" or phase == "Midday" or (phase == "Evening" and Npc.hour < float(routine.get("shop_until", 0.0))):
		if rng.randf() >= float(cfg.get("day_chance", 0.85)):
			return {}
		var spots: Array = routine["idle"]
		var faces: Array = routine.get("idle_face", [])
		var browse: Array = routine.get("idle_browse", [])
		var rents: Array = routine.get("idle_rent", [])
		# Browse a stall (or wander to a free spot) by the configured share; never the cell they just left.
		var want_browse := rng.randf() < float(routine.get("browse_share", cfg.get("browse_share", 0.6)))
		var start := rng.randi_range(0, spots.size() - 1)
		for pass_i in 2:
			for k in spots.size():
				var i := (start + k) % spots.size()
				var c: Vector2i = spots[i]
				var is_b: bool = i < browse.size() and bool(browse[i])
				if (is_b != want_browse and pass_i == 0) or c == cell or i < rents.size() and bool(rents[i]) and not Npc.hero_sells:  # (nobody looks at an empty stall)
					continue
				if Npc.seat_taken.has(c) and Npc.seat_taken[c] != self:
					continue
				held = c
				Npc.seat_taken[c] = self
				var dw: Array = cfg.get("browse_dwell", [8.0, 25.0]) if is_b else cfg.get("dwell", [20.0, 60.0])
				return _go(c, "idle", rng.randf_range(float(dw[0]), float(dw[1])), Vector2i(faces[i]) if i < faces.size() else NO_CELL)
		return {}
	if routine.has("listen") and Npc.hour > 17.0 and Npc.hour < float(routine["listen_until"]) and rng.randf() < float(cfg.get("listen_share", 0.5)):
		for i in routine["listen"].size():  # a song first
			var c: Vector2i = routine["listen"][i]
			if c != cell and not Npc.seat_taken.has(c):
				held = c
				Npc.seat_taken[c] = self
				return _go(c, "idle", minf(rng.randf_range(60.0, 180.0), (float(routine["listen_until"]) - Npc.hour) * 30.0), Vector2i(routine["listen_face"]))  # (at night an hour is 30 seconds)
	if rng.randf() >= float(cfg.get("night_chance", 0.9)):
		return {}
	var sp := _seat_plan(routine.get("evening_seats", []))
	if not sp.is_empty():
		return sp
	for st: Dictionary in routine.get("tavern_stands", []):
		var c: Vector2i = st["cell"]
		if Npc.seat_taken.has(c) and Npc.seat_taken[c] != self:
			continue
		held = c
		Npc.seat_taken[c] = self
		var nd: Array = cfg.get("night_dwell", [60.0, 150.0])
		return _go(c, "idle", rng.randf_range(float(nd[0]), float(nd[1])), st["face"])
	return {}


## How often a guest with these seats to choose from sits down rather than strolls about.
func _seat_chance(seats: Array) -> float:
	return float(SettlementTown.roles_data().get("table_chance", 0.85)) if seats[0].has("table") else 0.85


## A free seat of `seats` ({cell, face[, from]}), reserved, as a plan; {} when all are taken.
func _seat_plan(seats: Array) -> Dictionary:
	var free: Array = seats.filter(func(s: Dictionary) -> bool: return not Npc.seat_taken.has(s["cell"]) or Npc.seat_taken[s["cell"]] == self)
	if free.is_empty():
		return {}
	if routine.has("stall") and free[0] == routine["stall"]:  # (a merchant goes home at closing time, not when the next customer leaves)
		Npc.seat_taken[free[0]["cell"]] = self
		var left := (float(routine["hours"][1]) - Npc.hour) * float(Life.data().get("day_seconds", 1800.0)) / 24.0
		return {"to": free[0]["from"], "kind": "sit", "dwell": minf(rng.randf_range(35.0, 90.0), maxf(left, 1.0)), "face": Vector2i(free[0]["face"]), "seat": free[0]["cell"],
			"seat_from": free[0]["from"], "margin": 24, "at_table": []}
	var s := _by_company(seats, free) if seats[0].has("table") else free[rng.randi_range(0, free.size() - 1)] as Dictionary
	Npc.seat_taken[s["cell"]] = self
	var stay: Array = SettlementTown.roles_data().get("table_dwell", [35.0, 90.0]) if int(s.get("table", -1)) >= 0 else [35.0, 90.0]
	return {"to": s.get("from", s["cell"]), "kind": "sit", "dwell": rng.randf_range(float(stay[0]), float(stay[1])), "face": s["face"],
		"seat": s["cell"], "seat_from": s.get("from", s["cell"]), "margin": 24, "at_table": s.get("at", [])}


## Guests sit together (the owner, 30 December): rather at a table where one to three others sit, beside or across from them, than at an empty one, and
## where there is no table only when every table is full.
func _by_company(seats: Array, free: Array) -> Dictionary:
	var there := {}  # table -> the places taken at it
	for s: Dictionary in seats:
		if int(s["table"]) >= 0 and Npc.seat_taken.has(s["cell"]) and Npc.seat_taken[s["cell"]] != self:
			if not there.has(s["table"]):
				there[s["table"]] = []
			there[s["table"]].append(s["cell"])
	var weights: Array[float] = []
	var all := 0.0
	var tables := free.any(func(o: Dictionary) -> bool: return int(o["table"]) >= 0)
	for s: Dictionary in free:
		var others: Array = there.get(s["table"], [])
		var w := (0.0 if tables else 1.0) if int(s["table"]) < 0 else 0.1 if others.is_empty() else 0.5 if others.size() > 3 else 6.0
		var near := INF
		for o: Vector2i in others:
			near = minf(near, Vector2(o - s["cell"]).length())
		if near < INF:
			w /= maxf(1.0, near * 0.5)
		if (s.get("at", ["", ""]) as Array)[1] == "bar_counter":
			w *= 0.15  # (at the bar one sits in a row)
		weights.append(w)
		all += w
	var roll := rng.randf() * all
	for i in free.size():
		roll -= weights[i]
		if roll <= 0.0:
			return free[i]
	return free[-1]


## A worker's day (roadmap 14.9, docs/plans/14_9_roles.md). On duty: walk the beat (guards with a
## "patrol"), or go to a work spot and stay; now and then a short stroll round it (anchor). Off
## duty: sleep (day shift at Night, night shift in the Morning), the tavern or home in the evening,
## errands at midday (night shift).
func _plan_shift() -> Dictionary:
	var phase := Npc.phase
	var cfg := SettlementTown.roles_data()
	if on_duty(phase):
		var beat: Array = routine.get("patrol", [])
		if not beat.is_empty():
			anchor = NO_CELL
			patrol_i = (patrol_i + 1) % beat.size()
			var post: Vector2i = beat[patrol_i]
			return _go(post, "post", rng.randf_range(5.0, 14.0), post + Vector2i(1, 1))
		if routine.has("throne"):  # the king: on his throne all day
			var tp := _seat_plan([{"cell": routine["throne"]["cell"], "face": Vector2i(routine["throne"]["face"])}])
			if not tp.is_empty():
				tp["dwell"] = rng.randf_range(90.0, 150.0)
				return tp
		if routine.has("stage"):  # the minstrel: on the crate in the square
			var mp := _seat_plan([routine["stage"]])
			if not mp.is_empty():
				mp["face"] = Vector2i(routine["stage"]["face"])
				return mp
		if routine.has("stall"):  # a merchant: behind the counter
			var sp := _seat_plan([routine["stall"]])
			if not sp.is_empty():
				return sp
		var work: Array = routine.get("work", [])
		if work.is_empty():
			return {}
		var r := int(cfg.get("stroll_radius", 2))
		if anchor != NO_CELL and maxi(absi(cell.x - anchor.x), absi(cell.y - anchor.y)) <= r and not routine.get("still", false) \
				and rng.randf() < float(cfg.get("stroll_chance", 0.3)):
			return {}  # a short stroll round the work spot (stroll_target)
		var i := rng.randi_range(0, work.size() - 1)
		var spot: Vector2i = work[i]
		var faces: Array = routine.get("work_face", [])
		var f: Vector2i = Vector2i(faces[i]) if i < faces.size() else NO_CELL  # (stored as Vector2)
		anchor = spot
		var dw: Array = cfg.get("serve_dwell", [6.0, 16.0]) if routine.has("serves") else cfg.get("dwell", [20.0, 60.0])
		return _go(spot, "work", rng.randf_range(float(dw[0]), float(dw[1])), f)
	anchor = NO_CELL
	var sleep: Vector2i = routine.get("sleep", home)
	var night_shift := String(routine.get("shift", "")) == "night"
	if (night_shift and phase == "Morning") or (not night_shift and phase == "Night"):
		return _go(sleep, "home", rng.randf_range(40.0, 90.0), sleep)
	if not night_shift:  # (Evening, off duty)
		var seats: Array = routine.get("evening_seats", [])
		if not seats.is_empty() and rng.randf() < _seat_chance(seats):
			var sp := _seat_plan(seats)
			if not sp.is_empty():
				return sp
		return _go(sleep, "home", rng.randf_range(30.0, 70.0), sleep)
	var errands: Array = routine.get("errands", [])  # (Midday, night shift)
	if not errands.is_empty() and rng.randf() < 0.5:
		var to: Vector2i = errands[rng.randi_range(0, errands.size() - 1)]
		return _go(to, "errand", rng.randf_range(10.0, 26.0), to + Vector2i(-1, -1))
	return _go(sleep, "home", rng.randf_range(20.0, 45.0), sleep)


## Stands a merchant behind the counter of their stall?
func at_stall() -> bool:
	return seat != NO_CELL and routine.has("stall") and routine["stall"]["cell"] == seat


## Sits the minstrel where they play?
func on_stage() -> bool:
	return seat != NO_CELL and routine.has("stage") and routine["stage"]["cell"] == seat


func _go(to: Vector2i, kind: String, dwell: float, face_cell: Vector2i) -> Dictionary:
	return {"to": to, "kind": kind, "dwell": dwell, "face": face_cell, "margin": 24}


## A free walkable cell next to `c` (fields: stand beside the crop), or NO_CELL.
func _beside(gen: WorldGenerator, c: Vector2i) -> Vector2i:
	for d in WorldMap.NEIGHBOURS:
		var n: Vector2i = c + d
		if gen.is_walkable(n):
			return n
	return NO_CELL


## Somewhere to stroll to (the old aimless wander, for anyone without a routine or with nothing to
## do in it): a walkable cell near home (or anywhere in town), inside `stay_in` if set. NO_CELL if
## twelve tries found none.
func stroll_target(gen: WorldGenerator) -> Vector2i:
	# On duty (14.9): round the work spot, inside the workplace.
	var centre := home if anchor == NO_CELL else anchor
	var radius := wander if anchor == NO_CELL else int(SettlementTown.roles_data().get("stroll_radius", 2))
	var keep_in: Rect2i = stay_in if anchor == NO_CELL or not routine.has("work_in") else routine["work_in"]
	for _attempt in 12:
		var target: Vector2i
		if radius < 0:
			target = Vector2i(
				rng.randi_range(town_area.position.x, town_area.end.x - 1),
				rng.randi_range(town_area.position.y, town_area.end.y - 1))
		else:
			target = centre + Vector2i(rng.randi_range(-radius, radius), rng.randi_range(-radius, radius))
		if keep_in.has_area() and not keep_in.has_point(target):
			continue
		if keep_in.has_area() and gen.town != null and gen.town.building_at(target) != gen.town.building_at(centre):
			continue  # (an L-shaped building's box holds street too: a stroll there leads out and round the house)
		if not town_area.has_point(target) or not gen.is_walkable(target) or target == cell:
			continue
		return target
	return NO_CELL


## Arrived where `p` was going (`cell` is where they are): sit down, face what they came for and
## stay a while. A plan whose seat they didn't reach just rests.
func arrive(p: Dictionary) -> void:
	mode = Mode.REST
	next = {}
	var kind := String(p.get("kind", "stroll"))
	if kind == "stroll":
		face = NO_CELL
		rest_left = rng.randf_range(rest_time_min, rest_time_max)
		return
	if kind == "sit":
		if cell != p["seat_from"]:
			release_seat(p["seat"])
			face = NO_CELL
			rest_left = rng.randf_range(rest_time_min, rest_time_max)
			return
		seat = p["seat"]
		seat_from = cell
		at_table = p.get("at_table", [])
	face = p["face"]
	rest_left = float(p["dwell"])


func stand_up() -> void:
	if held != NO_CELL:
		release_seat(held)
		held = NO_CELL
	if seat != NO_CELL:
		release_seat(seat)
		seat = NO_CELL
		seat_from = NO_CELL


## Gives up a seat reserved (or sat on) by this townsperson.
func release_seat(c: Vector2i) -> void:
	if Npc.seat_taken.get(c) == self:
		Npc.seat_taken.erase(c)


func rest_random() -> void:
	mode = Mode.REST
	face = NO_CELL
	rest_left = rng.randf_range(rest_time_min, rest_time_max)


# --- off screen ------------------------------------------------------------------------------------

## Seconds a trip from `a` to `b` takes off screen (to or from an upper floor, B4: measured on the
## ground plan, plus a flight of stairs per floor between them).
func travel_time(a: Vector2i, b: Vector2i) -> float:
	var stairs := 0.0
	if Upstairs.is_upstairs(a) or Upstairs.is_upstairs(b):
		var la := Upstairs.locate(a)
		var lb := Upstairs.locate(b)
		stairs = float(absi(int(la["floor"]) - int(lb["floor"]))) * GameData.num(data(), "stairs_cells", 4.0)
		a = la["world"]
		b = lb["world"]
	var dx := absi(a.x - b.x)
	var dy := absi(a.y - b.y)
	var octile := float(maxi(dx, dy)) + 0.41421356 * float(mini(dx, dy)) + stairs
	return octile * GameData.num(data(), "detour", 1.25) / maxf(speed, 0.01)


## Sets off on `p` from where they are (`seconds` < 0: the off-screen travel time).
func start_trip(p: Dictionary, seconds: float = -1.0) -> void:
	next = p
	mode = Mode.TRIP
	trip_from = cell
	trip_to = p["to"]
	trip_total = travel_time(cell, trip_to) if seconds < 0.0 else seconds
	trip_left = trip_total
	trips += 1


## Ends the trip under way: there (if the spot is still walkable), arrived.
func finish_trip(gen: WorldGenerator) -> void:
	var p := next
	if gen.is_walkable(trip_to):
		cell = trip_to
	arrive(p)


## How far along the trip under way they are, 0..1.
func trip_progress() -> float:
	return clampf(1.0 - trip_left / maxf(trip_total, 0.001), 0.0, 1.0)


## Lives `dt` seconds of the day off screen: rests, chooses, travels (no pathfinding).
func advance(gen: WorldGenerator, dt: float) -> void:
	var t := dt
	for _guard in 16:
		if mode == Mode.TRIP:
			if trip_left > t:
				trip_left -= t
				return
			t -= trip_left
			trip_left = 0.0
			finish_trip(gen)
			continue
		if rest_left > t:
			rest_left -= t
			return
		t -= rest_left
		rest_left = 0.0
		decide(gen)


## A rest is over: the next thing to do, done off screen (a trip, or staying where they are).
func decide(gen: WorldGenerator) -> void:
	stand_up()
	var p := plan(gen)
	if p.is_empty():
		var to := stroll_target(gen)
		if to == NO_CELL:
			rest_random()
			return
		p = {"to": to, "kind": "stroll", "margin": 6}
	if p["to"] == cell:
		arrive(p)
		return
	start_trip(p)
