class_name Sailing
extends RefCounted
## Minimal sailing (data/sailing.json, owner decision 2026-12-09): the hero walks to a dock, boards the cog (the sailboat)
## moored there, sails by itself to deep ocean, fishes from the deck and sails back. No steering.
##
## Two halves:
##  * statics: where a trip goes. `trip_for` finds, for one berth of a pier, the water path (a breadth-first search
##    over water cells, in a fixed order, so the same seed always gives the same path) to the nearest deep-ocean cast
##    spot; `find_trip` picks the nearest usable one for a hero; `fish_plan` is the brain's candidate (a normal
##    Act.FISH plan with a `trip` in it: the hero walks to the `embark` cell, and Hero._begin_work starts the voyage).
##  * an instance is one voyage in progress (Hero.voyage): BOARD -> OUT -> FISH -> BACK -> LAND -> DONE. The hero stays
##    in State.WORKING with its Act.FISH plan all the way; Hero.step hands the frame to `step`, the fishing phase runs the
##    ordinary cast flow (Hero._fish_tick) with Hero.on_boat true, and Hero._on_work_finished asks `work_finished`.
## A save made mid-voyage records the embark cell (Hero.save_cell) and no plan: on loading the hero stands on the pier.

enum Phase { BOARD, OUT, FISH, BACK, LAND, DONE }

const DATA_PATH := "res://data/sailing.json"
const DIRS: Array[Vector2i] = [Vector2i(1, 0), Vector2i(0, 1), Vector2i(-1, 0), Vector2i(0, -1),
	Vector2i(1, 1), Vector2i(-1, 1), Vector2i(-1, -1), Vector2i(1, -1)]

static var _data: Dictionary = {}
static var _trip_gen: WorldGenerator = null
static var _trips: Dictionary = {}  # "pier start|berth index" -> trip ({} = none)


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
	return _data


static func num(key: String, fallback: float) -> float:
	return float(data().get(key, fallback))


# --- Where a trip goes --------------------------------------------------------------------------------

## True on open deep-ocean water (Fishing's deep_ocean): a shoal the hero can fish from a boat, anywhere there.
static func is_open_sea(gen: WorldGenerator, cell: Vector2i) -> bool:
	return gen.tile_at(cell) == WorldGenerator.Tile.WATER and Fishing.water_kind(gen, cell) == "deep_ocean"


## Fish units in a node of open sea.
static func open_sea_units() -> Vector2i:
	var u: Array = data().get("open_sea_units", [10, 16])
	return Vector2i(int(u[0]), int(u[1]))


static func _is_water(gen: WorldGenerator, c: Vector2i) -> bool:
	return gen.tile_at(c) == WorldGenerator.Tile.WATER and not gen.is_deck(c)


## Iso pixel position of a cell centre relative to cell (0, 0) (the same as WorldMap.map_to_local differences).
static func px(c: Vector2i) -> Vector2:
	return Vector2(float(c.x - c.y) * 32.0, float(c.x + c.y) * 16.0)


## The same for fractional cell coordinates.
static func pxf(c: Vector2) -> Vector2:
	return Vector2((c.x - c.y) * 32.0, (c.x + c.y) * 16.0)


## The cell step toward the viewer across the hull (the side the hero stands on, in front of the sails and hull): the
## hull lies along x (axis u) or y (axis v).
static func front_side(axis: String) -> Vector2i:
	return Vector2i(0, 1) if axis == "u" else Vector2i(1, 0)


## Where the hero stands on deck relative to the hull's centre (px): near the rail on the front side.
static func deck_px(axis: String) -> Vector2:
	return pxf(Vector2(front_side(axis))) * num("deck_side", 0.7)


## Where the cog's centre lies when moored in `rect` (px relative to the centre of its berth cell `berth`).
static func berth_off(rect: Rect2i, berth: Vector2i) -> Vector2:
	var c := Vector2(rect.position) + Vector2(rect.size - Vector2i.ONE) * 0.5
	return pxf(c) - px(berth)


## True when every cell round `c` (the hull's width) is open water, not a plank.
static func _clear(gen: WorldGenerator, c: Vector2i) -> bool:
	var r := int(num("clearance", 1))
	for dy in range(-r, r + 1):
		for dx in range(-r, r + 1):
			if not _is_water(gen, c + Vector2i(dx, dy)):
				return false
	return true


## Length in px of a list of cells walked in order.
static func path_px(cells: Array) -> float:
	var total := 0.0
	for i in range(1, cells.size()):
		total += (px(cells[i]) - px(cells[i - 1])).length()
	return total


## The trip from berth `bi` of `pier` (SettlementTown.piers() entry): {embark, berth, axis, rect, path (water cells
## after the berth cell, the last is where the boat stops), cast (that cell), node (the water cell fished), pier}.
## {} when the berth holds no cog, is shut in, or no deep ocean is within reach. Cached per world.
static func trip_for(gen: WorldGenerator, pier: Dictionary, bi: int) -> Dictionary:
	if _trip_gen != gen:
		_trip_gen = gen
		_trips.clear()
	var key := "%s|%d" % [pier["start"], bi]
	if _trips.has(key):
		return _trips[key]
	var trip := _find_trip(gen, pier, bi)
	_trips[key] = trip
	return trip


static func _find_trip(gen: WorldGenerator, pier: Dictionary, bi: int) -> Dictionary:
	var berth: Dictionary = (pier["berths"] as Array)[bi]
	if String(berth["boat"]) != String(data().get("boat", "cog")):
		return {}
	var rect: Rect2i = berth["rect"]
	var start := rect.position + rect.size / 2
	var embark := Vector2i(99999, 0)
	var best := 1 << 30
	for c: Vector2i in pier["cells"]:
		var d := (c - start).length_squared()
		if d < best:
			best = d
			embark = c
	if embark.x == 99999 or best > 9:
		return {}
	var far := float(Fishing.data().get("deep_ocean_distance", 24.0)) + num("offshore_margin", 4.0)
	var max_cells := int(num("max_cells", 9000))
	var max_len := int(num("max_trip_cells", 120))
	var gap := int(num("cast_gap", 4))
	var came := {start: start}
	var depth := {start: 0}
	var axes := {start: String(berth["axis"])}  # (the way the hull lies on reaching a cell)
	var queue: Array[Vector2i] = [start]
	var qi := 0
	var goal := Vector2i(99999, 0)
	var node := Vector2i.ZERO
	while qi < queue.size() and came.size() < max_cells:
		var c := queue[qi]
		qi += 1
		if int(depth[c]) >= max_len:
			continue
		for d in DIRS:
			var n := c + d
			if came.has(n) or not _is_water(gen, n) or not _clear(gen, n):
				continue
			if d.x != 0 and d.y != 0 and not (_is_water(gen, c + Vector2i(d.x, 0)) and _is_water(gen, c + Vector2i(0, d.y))):
				continue  # (no cutting a corner of land)
			came[n] = c
			depth[n] = int(depth[c]) + 1
			axes[n] = Boat.axis_for(px(n) - px(c), String(axes[c]))
			queue.append(n)
			if gen.continent.coast_sdf(float(n.x), float(n.y)) <= -far and Fishing.water_kind(gen, n) == "deep_ocean":
				var spot := _node_near(gen, n, String(axes[n]), gap)
				if spot.x != 99999:
					goal = n
					node = spot
					break
		if goal.x != 99999:
			break
	if goal.x == 99999:
		return {}
	var path: Array[Vector2i] = []
	var at := goal
	while at != start:
		path.push_front(at)
		at = came[at]
	return {"embark": embark, "berth": start, "axis": String(berth["axis"]), "rect": rect, "path": path, "cast": goal,
		"node": node, "pier": pier["start"], "cast_axis": String(axes[goal])}


## A deep-water cell off the front side of the hull (where the hero stands) at the cast distance: the line goes out over
## the rail into open sea. Tries a few distances; none = this stop is no good.
static func _node_near(gen: WorldGenerator, boat: Vector2i, axis: String, gap: int) -> Vector2i:
	var side := front_side(axis)
	for g: int in [gap, gap - 1, gap + 1, gap + 2]:
		var n := boat + side * g
		if is_open_sea(gen, n):
			return n
	return Vector2i(99999, 0)


## Every pier the hero knows of: the home city's, and those of the towns and villages it has seen.
static func piers_known(hero: Hero) -> Array:
	var out: Array = []
	var gen := hero.world().generator
	out.append_array(gen.town.piers())
	if hero.memory != null:
		for entry: Dictionary in hero.memory.places.values():
			var t: Variant = (entry["poi"] as Dictionary).get("town")
			if t is SettlementTown and t != gen.town:
				out.append_array((t as SettlementTown).piers())
	return out


## The nearest usable trip for a hero (by the walk to the embark cell), or {}.
static func find_trip(hero: Hero) -> Dictionary:
	var gen := hero.world().generator
	var cands: Array[Dictionary] = []
	for pier: Dictionary in piers_known(hero):
		for bi in (pier["berths"] as Array).size():
			var b: Dictionary = (pier["berths"] as Array)[bi]
			if String(b["boat"]) != String(data().get("boat", "cog")):
				continue
			var r: Rect2i = b["rect"]
			cands.append({"pier": pier, "bi": bi, "d": Vector2(r.position + r.size / 2 - hero.cell).length()})
	cands.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a["d"]) < float(b["d"]))
	for c: Dictionary in cands:
		if float(c["d"]) > num("max_walk", 140.0):
			break
		var trip := trip_for(gen, c["pier"], int(c["bi"]))
		if not trip.is_empty():
			return trip
	return {}


## The brain's candidate for fishing at sea: a normal Act.FISH plan whose dest is the embark cell. `w` is the weight
## ordinary fishing has (so a hero only sails when fishing is what it chose to do). {} when there is no trip, the hero
## has no rod, the bag is full, or it sailed lately (the cooldown keeps it from going back and forth).
static func fish_plan(brain: Brain, w: float) -> Dictionary:
	var hero := brain.hero
	if w <= 0.0 or hero.bag.is_full() or not hero.has_tool("fishing") or hero.clock < hero.sail_next_at \
			or hero.voyage != null or hero.in_dungeon() or hero.is_ghost:
		return {}
	var trip := find_trip(hero)
	if trip.is_empty():
		return {}
	var dist := Vector2((trip["embark"] as Vector2i) - hero.cell).length()
	if dist > num("max_walk", 140.0):
		return {}
	var why: Array[String] = ["a boat at the dock", "%d tiles away" % int(dist)]
	var p := brain._plan(Brain.Act.FISH, trip["embark"], trip["node"], w * num("score_factor", 0.9) - brain._travel(dist),
		"Fishing at sea", why, 1.0, "swing")
	p["trip"] = trip
	return p


## Offline play (OfflineProgress._fish): the share of fishing time left after the boat trips, or 1.0 with no boat
## within reach (a fixed round trip per fishing session instead of simulating the voyage).
static func offline_share(hero: Hero) -> float:
	var off: Dictionary = data().get("offline", {})
	var trip := find_trip(hero)
	if trip.is_empty() or Vector2((trip["embark"] as Vector2i) - hero.cell).length() > float(off.get("radius", 90.0)):
		return 1.0
	var fish := num("fish_seconds", 90.0)
	return fish / (fish + float(off.get("round_trip_seconds", 150.0)))


# --- One voyage ----------------------------------------------------------------------------------------

var trip: Dictionary
var phase: Phase = Phase.BOARD
var boat: Boat
var landing: Vector2i  # where the hero steps ashore (and is saved)

var _t := 0.0
var _phase_t := 0.0
var _from := Vector2.ZERO  # hero position at the start of BOARD / LAND
var _c := Vector2.ZERO  # the hull's centre on the water (px, without the berth offset)
var _route: Array[Vector2i] = []
var _ri := 0
var _seg := 0.0  # px travelled along the current step
var _dock: DockView
var _heading := Vector2.ZERO  # direction of travel (px) while under way


func _init(the_trip: Dictionary) -> void:
	trip = the_trip
	landing = trip["embark"]


## Casts off: the berth's boat leaves the pier (the moored one is hidden, a Boat takes its place).
func begin(hero: Hero) -> void:
	var world := hero._world
	_dock = _dock_of(world)
	if _dock != null:
		_dock.set_berth_away(trip["rect"], true)
	boat = Boat.new()
	world.add_child(boat)
	_c = world.map_to_local(trip["berth"])
	boat.setup(world, String(trip["axis"]), _c + berth_off(trip["rect"], trip["berth"]))
	_from = hero.position
	phase = Phase.BOARD
	_phase_t = 0.0
	hero._work_anim = "stance"
	hero._work_left = 1.0e9
	hero.state = Walker.State.WORKING
	hero._facing = HeroSprites.dir_for(boat.position - hero.position)


func _dock_of(world: WorldMap) -> DockView:
	for n in world.get_tree().get_nodes_in_group("dock_views") if world.is_inside_tree() else []:
		var dv := n as DockView
		if dv != null and dv.pier.get("start", Vector2i.ZERO) == trip["pier"]:
			return dv
	return null


func _bob() -> float:
	return sin(_t * num("bob_speed", 0.5) + 1.3) * num("bob_px", 1.1)


func step(hero: Hero, delta: float) -> void:
	_t += delta
	var bob := _bob()
	var off := berth_off(trip["rect"], trip["berth"])
	var moving := false
	match phase:
		Phase.BOARD:
			_phase_t += delta
			var k := clampf(_phase_t / maxf(0.01, num("board_seconds", 1.4)), 0.0, 1.0)
			var ease := k * k * (3.0 - 2.0 * k)
			boat.position = _c + off * (1.0 - ease)  # (the cog glides from its berth to the cell centre)
			hero.position = _from.lerp(_c + deck_px(boat.axis), ease)
			_lift(hero, k, bob)
			if k >= 1.0:
				hero.on_boat = true
				_set_cell(hero, trip["berth"])
				_route.assign(trip["path"])
				_ri = 0
				_seg = 0.0
				phase = Phase.OUT
		Phase.OUT, Phase.BACK:
			moving = _sail(hero, delta)
			_lift(hero, 1.0, bob)
			if _ri >= _route.size():
				if phase == Phase.OUT:
					_start_fishing(hero)
				else:
					boat.axis = String(trip["axis"])  # (alongside the pier again: the way it was moored)
					boat.queue_redraw()
					_from = hero.position
					_phase_t = 0.0
					phase = Phase.LAND
					_heading = Vector2.ZERO
		Phase.FISH:
			_lift(hero, 1.0, bob)
			hero._fish_tick(delta)
		Phase.LAND:
			_phase_t += delta
			var k := clampf(_phase_t / maxf(0.01, num("board_seconds", 1.4)), 0.0, 1.0)
			var ease := k * k * (3.0 - 2.0 * k)
			var to := hero._world.map_to_local(landing)
			hero.position = _from.lerp(to, ease)
			boat.position = _c + off * ease
			_lift(hero, 1.0 - k, bob)
			if k >= 1.0:
				_set_cell(hero, landing)
				_finish(hero)
	if boat != null:
		boat.bob = bob
		boat.wake_on = moving
		boat.step_fx(delta, _heading if moving else Vector2.ZERO)


func _lift(hero: Hero, k: float, bob: float) -> void:
	hero.boat_lift = maxf(0.01, num("boat_lift_px", 20.0) * k - bob * k)


## The cell the hero is in (and the hull's centre), the hero standing on deck when aboard.
func _set_cell(hero: Hero, c: Vector2i) -> void:
	hero.cell = c
	_c = hero._world.map_to_local(c)
	hero.position = _c + (deck_px(boat.axis) if hero.on_boat and boat != null else Vector2.ZERO)
	hero.cell_changed.emit(c)


## Moves the boat (and the hero on its deck) along the route by the speed of the boat. True while under way.
func _sail(hero: Hero, delta: float) -> bool:
	var left := num("speed_px", 55.0) * delta
	var world := hero._world
	var moved := false
	while left > 0.0 and _ri < _route.size():
		var next := _route[_ri]
		var from_pos := world.map_to_local(hero.cell)
		var to_pos := world.map_to_local(next)
		var seg_len := from_pos.distance_to(to_pos)
		_heading = to_pos - from_pos
		hero._facing = HeroSprites.dir_for(_heading)
		boat.face(_heading)
		moved = true
		if _seg + left >= seg_len:
			left -= seg_len - _seg
			_seg = 0.0
			_ri += 1
			_set_cell(hero, next)
		else:
			_seg += left
			left = 0.0
			_c = from_pos.lerp(to_pos, _seg / seg_len)
	boat.position = _c
	hero.position = _c + deck_px(boat.axis)
	return moved


## At the cast spot: the boat holds still and the hero fishes for the session (the usual cast flow).
func _start_fishing(hero: Hero) -> void:
	phase = Phase.FISH
	boat.axis = String(trip.get("cast_axis", boat.axis))  # (so the rail the hero stands at faces the open water)
	boat.queue_redraw()
	_set_cell(hero, trip["cast"])
	boat.position = _c
	hero.plan["node"] = trip["node"]
	hero._work_left = num("fish_seconds", 90.0)
	hero._work_total = hero._work_left
	hero._session.clear()
	hero._session_swings = 0
	hero.plan["units_at_start"] = hero._world.resources.units_left(trip["node"], hero.clock)
	_enter_fishing(hero)
	hero.work_message.emit("You cast your line into the deep water.")


## The line's water target relative to the hero's visual (which stands `boat_lift` above the hero's position): the
## bobber lands in the water beyond the rail, not off to one side.
func water_offset(hero: Hero) -> Vector2:
	return hero._world.map_to_local(trip["node"]) - hero.position + Vector2(0.0, num("boat_lift_px", 20.0))


## The line in the water and the first cast (also when a save is loaded in the fishing phase).
func _enter_fishing(hero: Hero) -> void:
	hero._work_anim = "stance"
	hero._hold_tool("fishing_rod")
	hero._facing = HeroSprites.dir_for(hero._world.map_to_local(trip["node"]) - hero.position)
	hero._drop_line()
	hero._make_line(water_offset(hero))
	hero._cast_pause = 0.0
	hero._start_cast()
	hero._fishing_fx_step(0.0)
	hero._set_activity("Fishing at sea…")


## Called by Hero._on_work_finished: the fishing time is over, so turn for home (true), or the voyage has ended (false).
func work_finished(hero: Hero) -> bool:
	if phase != Phase.FISH:
		return false
	hero._drop_line()
	hero.fish_water_kind = ""
	_route.clear()
	var back: Array[Vector2i] = []
	var cells: Array = [trip["berth"]]
	cells.append_array(trip["path"])
	for i in range(cells.size() - 2, -1, -1):
		back.append(cells[i])
	_route = back
	_ri = 0
	_seg = 0.0
	_c = hero._world.map_to_local(hero.cell)
	phase = Phase.BACK
	hero.state = Walker.State.WORKING
	hero._work_left = 1.0e9
	hero._work_anim = "stance"
	hero._hold_tool("")
	return true


func _finish(hero: Hero) -> void:
	phase = Phase.DONE
	hero.on_boat = false
	hero.boat_lift = 0.0
	hero.sail_next_at = hero.clock + num("cooldown_seconds", 1500.0)
	_clear_boat()
	hero.voyage = null
	hero._work_left = 0.0  # (the session ends on this very step: Hero._on_work_finished logs it and ends the plan)


## Drops a voyage that cannot go on (a teleport, a new plan): the hero ashore at the landing, the boat at its berth.
func abort(hero: Hero) -> void:
	if phase == Phase.DONE:
		return
	phase = Phase.DONE
	hero.on_boat = false
	hero.boat_lift = 0.0
	hero.sail_next_at = hero.clock + num("cooldown_seconds", 1500.0)
	hero._drop_line()
	_clear_boat()
	hero.voyage = null
	if hero._world.generator.is_deck(landing) and hero.cell != landing and not _is_land(hero):
		_set_cell(hero, landing)


func _is_land(hero: Hero) -> bool:
	return hero._world.generator.is_walkable(hero.cell)


func _clear_boat() -> void:
	if boat != null and is_instance_valid(boat):
		boat.queue_free()
	boat = null
	if _dock != null and is_instance_valid(_dock):
		_dock.set_berth_away(trip["rect"], false)


# --- Saving, loading and time away -----------------------------------------------------------------------

## The voyage as plain data (SaveGame "voyage"): boat kind, phase, the trip, progress along the route, where the boat is.
func to_dict(hero: Hero) -> Dictionary:
	return {"boat": Boat.KIND, "axis": boat.axis if boat != null else String(trip["axis"]), "phase": int(phase), "trip": trip, "t": _t,
		"phase_t": _phase_t, "ri": _ri, "seg": _seg, "route": _route.duplicate(), "from": _from, "pos": hero.position,
		"on_boat": hero.on_boat, "fish_left": hero._work_left if phase == Phase.FISH else 0.0}


## Puts a saved hero back aboard (SaveGame.restore_hero): the boat at the saved place, the phase and progress as saved.
## Fishing starts a new cast (the one in the water when the game was saved is not kept). A voyage saved in a rowboat (a
## version-12 save from before the cog: no `boat` key, no cast axis) cannot go on: the hero is put ashore at the landing.
static func restore(hero: Hero, d: Dictionary, plan: Dictionary) -> void:
	var trip_d: Dictionary = d["trip"]
	if String(d.get("boat", "rowboat")) != Boat.KIND or not trip_d.has("cast_axis"):
		hero.teleport(trip_d["embark"])
		hero.plan = {}
		return
	var v := Sailing.new(trip_d)
	v.phase = int(d["phase"]) as Phase
	v._t = float(d.get("t", 0.0))
	v._phase_t = float(d.get("phase_t", 0.0))
	v._ri = int(d.get("ri", 0))
	v._seg = float(d.get("seg", 0.0))
	v._route.assign(d.get("route", []))
	v._from = d.get("from", Vector2.ZERO)
	hero.plan = plan.duplicate(true)
	hero.voyage = v
	hero.position = d.get("pos", hero.position)
	hero.on_boat = bool(d.get("on_boat", false))
	hero.state = Walker.State.WORKING
	hero._work_left = 1.0e9
	var world := hero._world
	v._dock = v._dock_of(world)
	if v._dock != null:
		v._dock.set_berth_away(v.trip["rect"], true)
	v._c = world.map_to_local(hero.cell)
	v.boat = Boat.new()
	world.add_child(v.boat)
	var the_axis := String(d.get("axis", trip_d["axis"]))
	v.boat.setup(world, the_axis, v._c)
	if v.phase == Phase.BOARD or v.phase == Phase.LAND:
		v.boat.position = hero.position  # (mid-gangway: the step puts it right next frame)
	hero.boat_lift = maxf(0.01, num("boat_lift_px", 20.0)) if hero.on_boat else 0.01
	if hero.on_boat:
		hero.position = v._c + deck_px(the_axis)
	if v.phase == Phase.FISH:
		hero.plan["node"] = v.trip["node"]
		v._enter_fishing(hero)
		hero._work_left = float(d.get("fish_left", num("fish_seconds", 90.0)))
		hero._work_total = maxf(hero._work_left, 1.0)


## Time away (OfflineProgress.begin): plays the rest of the voyage out for `real_seconds` of absence: the rest of the sail
## out, fishing for what is left of the session (or the time there is: casts rolled as fishing time away is, deep-ocean
## fish), the sail home and landing. The trip always ends, with the hero ashore and the boat at its berth, even when the
## time was short. Returns {used: seconds, gathered: {id: n}, rares: [names], caught: n, sailed: bool}.
static func catch_up(hero: Hero, real_seconds: float) -> Dictionary:
	var res := {"used": 0.0, "gathered": {}, "rares": [], "caught": 0, "sailed": false}
	var v := hero.voyage
	if v == null:
		return res
	var sp := maxf(1.0, num("speed_px", 55.0))
	var full: Array = [v.trip["berth"]]
	full.append_array(v.trip["path"])
	var t_land := num("board_seconds", 1.4)
	var t_to := 0.0  # seconds before the fishing starts
	var t_fish := 0.0
	var t_back := path_px(full) / sp
	match v.phase:
		Phase.BOARD:
			t_to = maxf(0.0, num("board_seconds", 1.4) - v._phase_t) + path_px(full) / sp
			t_fish = num("fish_seconds", 90.0)
		Phase.OUT:
			var rest: Array = [hero.cell]
			rest.append_array(v._route.slice(v._ri))
			t_to = maxf(0.0, path_px(rest) - v._seg) / sp
			t_fish = num("fish_seconds", 90.0)
		Phase.FISH:
			t_fish = clampf(hero._work_left, 0.0, num("fish_seconds", 90.0))
		Phase.BACK:
			var back: Array = [hero.cell]
			back.append_array(v._route.slice(v._ri))
			t_back = maxf(0.0, path_px(back) - v._seg) / sp
		Phase.LAND:
			t_back = 0.0
			t_land = maxf(0.0, num("board_seconds", 1.4) - v._phase_t)
	var total := t_to + t_fish + t_back + t_land
	res["used"] = minf(real_seconds, total)
	var fish_time := clampf(real_seconds - t_to, 0.0, t_fish)
	var quiet := hero.skills.quiet
	hero.skills.quiet = true
	if fish_time > 0.0:
		_fish_away(hero, fish_time, res)
	hero.skills.quiet = quiet
	hero.clock += float(res["used"])
	v._arrive_ashore(hero)
	res["sailed"] = true
	return res


## `seconds` of casting from the deck: one fish a cast, as in play (OfflineProgress._fish).
static func _fish_away(hero: Hero, seconds: float, res: Dictionary) -> void:
	var rng := hero.rng()
	var casts := int(seconds * 0.8 / Fishing.mean_cast_seconds() + 0.5)
	var skill := hero.skills.value("fishing")
	for i in casts:
		if hero.bag.is_full() or not hero.has_tool("fishing"):
			break
		hero._wear_tool("fishing")
		if not Fishing.roll_landed(skill, rng):
			continue
		var id := Fishing.pick("deep_ocean", skill, rng)
		hero.record_catch(id)
		res["caught"] = int(res["caught"]) + (1 if Fishing.is_fish(id) else 0)
		var g: Dictionary = res["gathered"]
		g[id] = int(g.get(id, 0)) + 1
		if Fishing.is_super_rare(id):
			hero.stats["rare_finds"] += 1
			(res["rares"] as Array).append(Inventory.item_name(id))
	hero.skills.use("fishing", seconds * 0.8, rng)


## The trip is over without being played: ashore at the landing, the boat back at its berth, the plan done.
func _arrive_ashore(hero: Hero) -> void:
	hero._drop_line()
	hero.boat_lift = 0.0
	hero.on_boat = false
	_set_cell(hero, landing)
	phase = Phase.DONE
	hero.sail_next_at = hero.clock + num("cooldown_seconds", 1500.0)
	_clear_boat()
	hero.voyage = null
	hero._finish_plan()
