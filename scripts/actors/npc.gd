class_name Npc
extends Walker
## A townsperson. Shopkeepers keep to their shop floor. Everyone else follows a routine (set by
## Town._assign_routines) through the day: townsfolk run errands to the shops, the market and the
## well, and go home in the evening; some spend their evenings at the tavern; farmers work the
## fields; guards walk a beat. At each stop they stay a while, facing what they came for. Tavern
## patrons (and evening drinkers) sit at the bar, the tables and the booths, and chat.
## Shows their name above their head.
##
## Roadmap 14.5: what to do next is chosen by a TownsfolkSchedule (data; SettlementStreamer keeps
## one per townsperson of the home city). On screen the node walks real paths, asked of the
## PathQueue (it stands a frame or two while it waits). Off screen (`use_view` on and outside
## `view`) it doesn't path: the schedule makes the trip in time and the node is hidden until it is
## there. Coming on screen mid-trip, a path from the trip's start is queued and it appears that far
## along it.

## The part of the day ("Morning", "Midday", "Evening", "Night"), set by Main from the hero's day.
static var phase := "Midday"
## Seats in use: cell -> who sits there (a TownsfolkSchedule, or the hero).
static var seat_taken: Dictionary = {}
## What the camera shows, in WorldMap-local pixels, grown by a margin (SettlementStreamer sets it
## each frame). With use_view false (tests, tools) every townsperson counts as on screen.
static var view := Rect2()
static var use_view := false

const SIT_DROP := 9.0  # how far the sprite sinks when sitting
const NO_CELL := Vector2i(-99999, -99999)

var npc_name := ""
var role := ""
var home: Vector2i
var wander := 4  # tiles from home; -1 = anywhere in town
var town_area: Rect2i
## Indoor workers (shopkeepers) keep to this floor area; empty = anywhere nearby.
var stay_in := Rect2i()
var routine: Dictionary = {}
var sched: TownsfolkSchedule

var _next := {}  # what to do on arriving (a TownsfolkSchedule plan)
var _seat := NO_CELL  # where the sprite is drawn sitting
var _chat_left := 0.0
var _ticket: PathQueue.Ticket = null  # a path asked for and not answered yet
var _ticket_plan := {}  # what that path is for ({kind: "stroll"} for a stroll)
var _ghost := false  # the schedule runs this townsperson (off screen: no paths)
var _materialising := false  # coming on screen mid-trip: waiting for the path to appear on
var _handed_over := false  # freed by the streamer: the schedule lives on (and keeps its seat)
var _in_cell := NO_CELL  # hidden_indoors cache: the cell, the Building.indoors_version and the answer
var _in_ver := -1
var _in_hidden := false


# --- Miners in caves and mines: hero-built figures (they can swing a pick and hold a torch), at work -------

var is_miner := false
var _miner_task := -1
var _miner_frames: Array = []
var _miner_look: Array = []  # [layers, weapon, offhand]


## A miner's clothes: a random mix of the hero's clothing sheets (they already hold the pick swing, so miners
## add no art), with hair, skin and leather colours like the townsfolk's. {layers, tints, ...}.
static func miner_clothes(female: bool, rng_seed: int) -> Dictionary:
	var rng := RandomNumberGenerator.new()
	rng.seed = rng_seed
	var look := PeopleLook.townsperson("general", female, "pickaxe", rng_seed)
	var tints: Dictionary = look["tints"]
	var pre := HeroLook.prefix(female)
	var layers: Array[String] = [pre + "base"]
	for slot: Array in MINER_PIECES:
		var piece := String(slot[rng.randi_range(0, slot.size() - 1)])
		if piece != "" and HeroSprites.has_layer(pre + piece):
			layers.append(pre + piece)
	var styles := PeopleLook.styles(female)
	layers.append(PeopleLook.hair_layer(female, String((styles[rng.randi_range(0, styles.size() - 1)] as Dictionary)["id"])))
	var colours := {"feet": tints["legs"], "armor": tints["legs"], "hair": tints["hair"], "skin": tints["skin"]}
	return {"layers": layers, "weapon": "pickaxe", "female": female, "tints": colours}


## What a miner may have on, in draw order: boots, legs, shirt, a jerkin over it ("" = none).
const MINER_PIECES: Array = [["boots_traveller", "boots_leather", "boots_noble"], ["legs_traveller", "legs_noble", "legs_leather"],
	["shirt_traveller", "shirt_noble"], ["", "", "armor_leather"]]


static func miner_look(female: bool, clothes: Dictionary = {}) -> Array:
	var offhand := "torch" if HeroSprites.has_layer("torch") else ""
	var worn: Dictionary = clothes if not clothes.is_empty() else miner_clothes(female, 0)
	return [worn["layers"], "pickaxe", offhand]


## Swaps in the miner's full sheets (made on a worker thread the first time) and gives them their torch light.
func _become_miner(female: bool, rng_seed: int) -> void:
	is_miner = true
	var clothes := miner_clothes(female, rng_seed)
	_miner_look = miner_look(female, clothes)
	HeroSprites.set_tints(_sprite, PeopleLook.tints(clothes))
	var layers: Array[String] = []
	layers.assign(_miner_look[0])
	var light := Lighting.add(self, 150.0, Color(1.0, 0.67, 0.36), Vector2(-10, -46), 0.14, 0.0)
	light.base_energy = 1.0
	if HeroSprites.is_cached(layers, "pickaxe", HeroSprites.COLUMNS, String(_miner_look[2])) or DisplayServer.get_name() == "headless":
		_wear_miner(HeroSprites.build_cached(layers, "pickaxe", HeroSprites.COLUMNS, String(_miner_look[2])))
		return
	var offhand := String(_miner_look[2])
	var made := _miner_frames
	_miner_task = ThreadJobs.start(func() -> void: made.append(HeroSprites.build(layers, "pickaxe", HeroSprites.COLUMNS, offhand)), "miner look")


func _wear_miner(frames: SpriteFrames) -> void:
	_sprite.sprite_frames = frames
	_sprite.visible = true
	HeroSprites.fit(_sprite)
	_animate()


func _check_miner_frames() -> void:
	if _miner_task < 0 or not ThreadJobs.is_done(_miner_task):
		return
	ThreadJobs.wait(_miner_task)
	_miner_task = -1
	var layers: Array[String] = []
	layers.assign(_miner_look[0])
	HeroSprites.put_cached(layers, "pickaxe", _miner_frames[0], HeroSprites.COLUMNS, String(_miner_look[2]))
	_wear_miner(_miner_frames[0])


## The rock next to the miner (straight neighbours first), or NO_CELL.
func _rock_beside() -> Vector2i:
	for off: Vector2i in [Vector2i(1, 0), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(1, -1), Vector2i(-1, -1), Vector2i(1, 1), Vector2i(-1, 1)]:
		if not _world.generator.is_walkable(cell + off):
			return cell + off
	return NO_CELL


## Swings at the rock for a while (picked up again after a breather).
func _mine_a_while() -> void:
	var rock := _rock_beside()
	work(_rng.randf_range(7.0, 14.0), "swing", rock if rock != NO_CELL else cell + Vector2i(1, 0))


func _on_work_finished() -> void:
	if is_miner:
		rest(_rng.randf_range(1.0, 2.5))
		return
	super._on_work_finished()


func setup(world: WorldMap, spec: Dictionary, rng_seed: int, schedule: TownsfolkSchedule = null) -> void:
	obeys_locks = false  # townsfolk have keys: night locks only keep the hero (and monsters) out
	sched = schedule
	if sched == null:
		sched = TownsfolkSchedule.new(spec, spec.get("area", world.generator.town.bounds), rng_seed)
	npc_name = sched.npc_name
	role = sched.role
	home = sched.home
	wander = sched.wander
	town_area = sched.town_area
	stay_in = sched.stay_in
	routine = sched.routine
	move_speed_tiles = 1.7
	rest_time_min = sched.rest_time_min
	rest_time_max = sched.rest_time_max
	var body: Array[String] = []
	for layer in spec.get("body", ["clothes", "male_head1"]):
		body.append(String(layer))
	var look: Dictionary = spec.get("look", {})
	if not look.is_empty() and PeopleLook.has_art(look):
		body.assign([String(look["outfit"])])
	else:
		look = {}
	var weapon := String(spec.get("weapon", "")) if look.is_empty() else String(look["weapon"])
	var frames := HeroSprites.build_cached(body, weapon, HeroSprites.WALK_ONLY_COLUMNS)
	setup_walker(world, sched.cell, frames, rng_seed)
	var miner := role == "miner" and Dungeons.is_dungeon(sched.cell) and HeroSprites.has_layer("hero_m_base")
	if not look.is_empty() and not miner:
		PeopleLook.dress(_sprite, look)
	_rng = sched.rng  # one random stream for the node and its schedule
	name = "Npc_%s" % npc_name.validate_node_name()
	if sched.mode == TownsfolkSchedule.Mode.TRIP:
		_ghost = true  # made mid-trip (streamed in): the schedule finishes it, or it appears on it
		rest(INF)
	else:
		_take_rest()
	if miner:
		_sprite.visible = false  # (until the miner's own sheets are ready)
		_become_miner(posmod(rng_seed, 2) == 1 if not look.has("outfit") else String(look["outfit"]).ends_with("_f"), rng_seed)
		_mine_a_while()


static func on_screen_at(pos: Vector2) -> bool:
	return not use_view or view.has_point(pos)


func _on_screen() -> bool:
	return on_screen_at(position)


## True while the schedule runs this townsperson off screen (no paths).
func is_ghost() -> bool:
	return _ghost


func step(delta: float) -> void:
	_check_miner_frames()
	if _ghost:
		_step_ghost(delta)
	elif _ticket != null:
		if PathQueue.of(_world.generator).poll(_world.generator, _ticket):
			var t := _ticket
			_ticket = null
			_on_path(t.path, _ticket_plan)
	# Hidden in the fog (villagers out in the wilds, when fog is on), and while making a trip off screen.
	# Indoors (a building the hero is not in, so not cut away): hidden, or they would show over its
	# walls and roof (Building.hidden_indoors, cached per cell).
	if cell != _in_cell or Building.indoors_version != _in_ver:
		_in_cell = cell
		_in_ver = Building.indoors_version
		_in_hidden = Building.hidden_indoors(cell)
	visible = _world.is_shown(cell) and not (_ghost and sched.mode == TownsfolkSchedule.Mode.TRIP) and not _in_hidden
	if _seat != NO_CELL and state == State.RESTING:
		_chat_left -= delta
		if _chat_left <= 0.0:
			_chat_left = _rng.randf_range(9.0, 22.0)
			if visible:
				var lines: Array = Life.data()["chat"].get("tavern_talk", [])
				if not lines.is_empty():
					Speech.say(self, String(lines[_rng.randi_range(0, lines.size() - 1)]), Color("cfe0ff"), 2.2)
	super.step(delta)
	if not _ghost:
		sched.cell = cell


func _on_rest_finished() -> void:
	if is_miner:
		_mine_a_while()
		return
	if _ticket != null or _ghost:
		return  # waiting for a path, or the schedule runs things
	if _seat != NO_CELL:
		_stand_up()
	sched.stand_up()
	sched.cell = cell
	if not _on_screen():
		# Off screen: the schedule makes the next trip without a path.
		_ghost = true
		sched.mode = TownsfolkSchedule.Mode.REST
		sched.rest_left = 0.0
		rest(INF)
		_step_ghost(0.0)
		return
	var p := sched.plan(_world.generator)
	if p.is_empty():
		_stroll()
		return
	if p["to"] == cell:
		_arrive(p)
		return
	_ask(p["to"], int(p["margin"]), p)


## Asks the path queue for a way to `to`; stands until it answers. To or from an upper floor (B4):
## first to the stairs (Upstairs.next_portal: the top step of the flight, or the way down), then
## through them (_on_arrived) and on from the other side.
func _ask(to: Vector2i, margin: int, p: Dictionary) -> void:
	var via := _via(to)
	if not via.is_empty():
		if via["portal"] == cell:
			_place(via["arrive"])
			_ask(to, margin, p)
			return
		var q := p.duplicate()
		q["via"] = via
		to = via["portal"]
		p = q
	_ticket = PathQueue.of(_world.generator).request(cell, to, margin, not obeys_locks)
	_ticket_plan = p
	rest(INF)


## The flight of stairs to take first on the way to `to` ({portal, arrive}), or {} (same floor).
func _via(to: Vector2i) -> Dictionary:
	if not Upstairs.is_upstairs(cell) and not Upstairs.is_upstairs(to):
		return {}
	return _world.generator.upstairs.next_portal(cell, to)


func _on_path(path: Array[Vector2i], p: Dictionary) -> void:
	if path.is_empty():
		if p.has("seat"):
			sched.release_seat(p["seat"])
		if String(p.get("kind", "stroll")) == "stroll":
			rest()
		else:
			_stroll()  # no way there: the old aimless stroll instead
		return
	_next = p
	follow(path)


## The old aimless stroll, for anyone without a routine (and as a fallback).
func _stroll() -> void:
	var to := sched.stroll_target(_world.generator)
	if to == NO_CELL:
		rest()
		return
	_ask(to, 6, {"to": to, "kind": "stroll", "margin": 6})


func _on_arrived() -> void:
	if _next.is_empty():
		rest()
		return
	var n := _next
	_next = {}
	if n.has("via"):
		var via: Dictionary = n["via"]
		n.erase("via")
		if cell == via["portal"]:
			_place(via["arrive"])  # up (or down) the stairs
			if n["to"] == cell:
				_arrive(n)
			else:
				_ask(n["to"], int(n.get("margin", 24)), n)
			return
	_arrive(n)


func _arrive(p: Dictionary) -> void:
	sched.cell = cell
	sched.arrive(p)
	_take_rest()


## Rests as the schedule says: sitting if on its seat, facing what they came for.
func _take_rest() -> void:
	if sched.seat != NO_CELL and sched.seat == cell and _seat == NO_CELL:
		_seat = cell
		_sprite.position.y += SIT_DROP
		_chat_left = _rng.randf_range(2.0, 10.0)
		queue_redraw()
	var face: Vector2i = sched.face
	if face != NO_CELL and face != cell:
		_facing = HeroSprites.dir_for(_world.map_to_local(face) - _world.map_to_local(cell))
	rest(sched.rest_left)


func _stand_up() -> void:
	_seat = NO_CELL
	_sprite.position.y -= SIT_DROP
	queue_redraw()


# --- off screen (roadmap 14.5) ---------------------------------------------------------------------

func _step_ghost(delta: float) -> void:
	var was_trip := sched.mode == TownsfolkSchedule.Mode.TRIP
	sched.advance(_world.generator, delta)
	if sched.mode == TownsfolkSchedule.Mode.REST and (was_trip or cell != sched.cell):
		_place(sched.cell)
	if _seat != NO_CELL and (sched.seat != cell or sched.mode == TownsfolkSchedule.Mode.TRIP):
		_stand_up()
	if _materialising:
		if _ticket != null and PathQueue.of(_world.generator).poll(_world.generator, _ticket):
			var t := _ticket
			_ticket = null
			_appear_on(t.path)
		return
	if _on_screen_soon():
		_wake()


## On screen, or (mid-trip) where the trip has got to as the crow flies would be.
func _on_screen_soon() -> bool:
	if not use_view:
		return true
	if sched.mode != TownsfolkSchedule.Mode.TRIP:
		return _on_screen()
	var a := _world.map_to_local(sched.trip_from)
	var b := _world.map_to_local(sched.trip_to)
	return on_screen_at(a.lerp(b, sched.trip_progress()))


## Back to walking real paths: at once when resting; mid-trip, once the path is found.
func _wake() -> void:
	if sched.mode == TownsfolkSchedule.Mode.REST:
		_ghost = false
		_place(sched.cell)
		_take_rest()
		return
	_materialising = true
	var margin := int(sched.next.get("margin", 24))
	_ticket = PathQueue.of(_world.generator).request(sched.trip_from, sched.trip_to, margin, not obeys_locks)
	_ticket_plan = sched.next


## The path of a trip under way has come: appear as far along it as the trip has got.
func _appear_on(path: Array[Vector2i]) -> void:
	_materialising = false
	_ghost = false
	if sched.mode == TownsfolkSchedule.Mode.REST:  # (got there while the path was found)
		_place(sched.cell)
		_take_rest()
		return
	if path.is_empty():
		sched.finish_trip(_world.generator)  # no real way: they get there all the same
		_place(sched.cell)
		_take_rest()
		return
	var p := sched.next
	var i := clampi(int(sched.trip_progress() * path.size()), 0, path.size() - 1)
	_place(path[i - 1] if i > 0 else sched.trip_from)
	sched.mode = TownsfolkSchedule.Mode.REST
	sched.next = {}
	sched.cell = cell
	_next = p
	state = State.RESTING
	follow(path.slice(i))


func _place(c: Vector2i) -> void:
	_path.clear()
	_step_t = 0.0
	if c == cell:
		return
	cell = c
	position = _world.map_to_local(c)
	cell_changed.emit(cell)


## The streamer is about to free this node: what it was doing goes to the schedule (a walk under
## way becomes a trip of the time the rest of the path takes; a seat stays taken).
func hand_over() -> void:
	_handed_over = true
	if _ticket != null:
		PathQueue.of(_world.generator).cancel(_ticket)
		_ticket = null
		_materialising = false
		if not _ghost:
			if _ticket_plan.has("seat"):
				sched.release_seat(_ticket_plan["seat"])
			sched.cell = cell
			sched.rest_random()
			sched.rest_left = 0.0
		return
	if _ghost:
		return
	sched.cell = cell
	if state == State.WALKING and not _path.is_empty():
		var left := 0.0
		var at := cell
		for c: Vector2i in _path:
			left += 1.41421 if (c.x != at.x and c.y != at.y) else 1.0
			at = c
		var p: Dictionary = _next.duplicate() if not _next.is_empty() else {"kind": "stroll", "margin": 6}
		if p.has("via"):
			p.erase("via")  # (on the way to the stairs: the trip goes on to where they were going)
			left += sched.travel_time(path_end(), p["to"]) * maxf(move_speed_tiles * PACE, 0.01)
		else:
			p["to"] = path_end()
		sched.start_trip(p, left / maxf(move_speed_tiles * PACE, 0.01))
		return
	sched.mode = TownsfolkSchedule.Mode.REST
	sched.rest_left = maxf(_rest_left, 0.0) if state == State.RESTING else 0.0


func _exit_tree() -> void:
	if _ticket != null and _world != null:
		PathQueue.of(_world.generator).cancel(_ticket)
		_ticket = null
	if not _handed_over and sched != null:
		sched.stand_up()  # gone for good (a village unloading, tests): give the seat up


func _ready() -> void:
	queue_redraw()


func _draw() -> void:
	if npc_name == "":
		return
	var font := ThemeDB.fallback_font
	var size := 13
	var w := font.get_string_size(npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var pos := Vector2(-w / 2.0, -HeroSprites.ANCHOR.y + 18.0 + (SIT_DROP if _seat != NO_CELL else 0.0))
	draw_string_outline(font, pos, npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, 3, Color(0, 0, 0, 0.75))
	draw_string(font, pos, npc_name, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color("cfe0ff"))
	if _seat != NO_CELL:  # a mug in hand
		draw_rect(Rect2(Vector2(9, -30), Vector2(6, 7)), Color("c9a24a"))
		draw_rect(Rect2(Vector2(9, -32), Vector2(6, 2.5)), Color("f4f0e0"))
