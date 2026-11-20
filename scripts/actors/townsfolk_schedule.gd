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
var next: Dictionary = {}  # the plan of the trip under way: {to, kind, dwell, face, margin[, seat]}
var trip_from: Vector2i
var trip_to: Vector2i
var trip_left := 0.0
var trip_total := 0.0
var patrol_i := 0
var trips := 0  # (stats: trips made without pathfinding)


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
	rest_left = rng.randf_range(0.0, rest_time_max)  # don't all start walking at once


static func data() -> Dictionary:
	return NavGrid.data().get("offscreen", {})


# --- choosing (shared by the node and the off-screen run) -------------------------------------------

## What to do next from the routine: {to, kind, dwell, face, margin[, seat]} (a seat is reserved in
## Npc.seat_taken), or {} for a stroll (no routine, or nothing in it for now).
func plan(gen: WorldGenerator) -> Dictionary:
	if routine.is_empty():
		return {}
	var phase := Npc.phase
	var evening := phase == "Evening"
	var night := phase == "Night"
	# A seat at the tavern: patrons always, evening drinkers in the evening (some stay late).
	var seats: Array = routine.get("seats", [])
	if seats.is_empty() and (evening or (night and rng.randf() < 0.3)):
		seats = routine.get("evening_seats", [])
	if not seats.is_empty() and rng.randf() < 0.85:
		var free: Array = seats.filter(func(s: Dictionary) -> bool: return not Npc.seat_taken.has(s["cell"]))
		if not free.is_empty():
			var s: Dictionary = free[rng.randi_range(0, free.size() - 1)]
			Npc.seat_taken[s["cell"]] = self
			return {"to": s["cell"], "kind": "sit", "dwell": rng.randf_range(35.0, 90.0), "face": s["face"],
				"seat": s["cell"], "margin": 24}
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
	for _attempt in 12:
		var target: Vector2i
		if wander < 0:
			target = Vector2i(
				rng.randi_range(town_area.position.x, town_area.end.x - 1),
				rng.randi_range(town_area.position.y, town_area.end.y - 1))
		else:
			target = home + Vector2i(rng.randi_range(-wander, wander), rng.randi_range(-wander, wander))
		if stay_in.has_area() and not stay_in.has_point(target):
			continue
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
		if cell != p["seat"]:
			release_seat(p["seat"])
			face = NO_CELL
			rest_left = rng.randf_range(rest_time_min, rest_time_max)
			return
		seat = cell
	face = p["face"]
	rest_left = float(p["dwell"])


func stand_up() -> void:
	if seat != NO_CELL:
		release_seat(seat)
		seat = NO_CELL


## Gives up a seat reserved (or sat on) by this townsperson.
func release_seat(c: Vector2i) -> void:
	if Npc.seat_taken.get(c) == self:
		Npc.seat_taken.erase(c)


func rest_random() -> void:
	mode = Mode.REST
	face = NO_CELL
	rest_left = rng.randf_range(rest_time_min, rest_time_max)


# --- off screen ------------------------------------------------------------------------------------

## Seconds a trip from `a` to `b` takes off screen.
func travel_time(a: Vector2i, b: Vector2i) -> float:
	var dx := absi(a.x - b.x)
	var dy := absi(a.y - b.y)
	var octile := float(maxi(dx, dy)) + 0.41421356 * float(mini(dx, dy))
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
