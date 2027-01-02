class_name ActorLayer
extends WorldLayer3D
## Everybody who walks the world, in 3D: a body (Actor3D) for each Walker and Animal under the WorldMap, there as long as they
## are (docs/plans/world_rebuild/GUIDE.md 5.6). The game moves and animates them as ever; this only looks. Of their 2D picture
## only the body and its shadow are hidden: names, bars, badges, speech and whatever glows stay on top.

const SIGHT := &"in_sight"
const LOOK_EACH := 10  # frames
const MAKE_USEC := 3000  # so long a frame new bodies are made while he plays; the others come in the next frames
static var names := 1.0  # how much of the names over the heads shows (WatchMode lets them go)
var _owed := {}  # who is out of the picture -> the seconds since they were last placed
const HOUSE_WAIT := 0.3  # seconds until somebody who stands still asks again which house they are in

var _thrown := {}  # Actor3D -> FlameShadow
var bodies := {}  # Walker or Animal -> Actor3D (null: not set up by the game yet)

var crowd := Crowd.new()  # the townsfolk among them

var houses: SetLayer
const STEP_BACK := 0.62  # cells between where he fishes and the middle of his cell
var _ashore := Vector2.ZERO  # that step, in screen pixels
var _hero_floor := 0.0
var _stands := {}  # Npc who stands still -> [2D place, how far it is raised, where that is in 3D, height of the floor, which way the ground faces, frames until it is asked again]
const STAND_EACH := 20  # frames (the ground may still be loading)
const FIRE_EACH := 4  # frames until somebody asks again which flame is the strongest near them
var _fires := {}  # Actor3D -> [that flame, frames left]
var _dressed: Array = []  # what the hero wears in 3D
var _asked := {}  # -> [cell, seconds since]
var _live := DisplayServer.get_name() != "headless"
var _feet := MultiMeshInstance3D.new()  # the dark under everybody's feet, one draw call


func setup(the_view: World3DView) -> void:
	super.setup(the_view)
	for l in view.layers:
		if l is SetLayer:
			houses = l
	_feet.name = "Feet"
	_feet.multimesh = MultiMesh.new()
	_feet.multimesh.transform_format = MultiMesh.TRANSFORM_3D
	_feet.multimesh.use_custom_data = true
	_feet.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_feet.extra_cull_margin = 1000.0  # (it is set anew every frame: nobody need reckon its box)
	_feet.custom_aabb = AABB(-Vector3.ONE, Vector3.ONE * 2.0)
	add_child(_feet)
	world.child_entered_tree.connect(_came)
	world.child_exiting_tree.connect(_went)
	for n in world.get_children():
		_came(n)


## The key of data/world3d/actors.json for somebody. (Townsfolk without a body in assets/world3d/crowd are "person", a card.)
static func kind_of(n: Node2D) -> String:
	if n is Hero:
		return "hero"
	if n is Monster:
		return (n as Monster).kind
	if n is Animal:
		return "own_horse" if not (n as Animal).horse_look.is_empty() else (n as Animal).kind
	if n is Npc and Crowd.has(Crowd.id_of((n as Npc).look)):
		return "townsfolk"
	return "person"


func _came(n: Node) -> void:
	if (n is Walker or n is Animal) and not bodies.has(n):
		bodies[n] = null  # (the game sets them up only after they are in the tree: see step)


func _went(n: Node) -> void:
	if not bodies.has(n):
		return
	if bodies[n] != null:
		crowd.leave(bodies[n])
		_owed.erase(bodies[n])
		(bodies[n] as Node).queue_free()
	bodies.erase(n)
	_stands.erase(n)
	_asked.erase(n)
	if n == hero:
		_dressed = []


func _make(n: Node2D) -> void:
	var holder: Node2D = (n as Walker).visual if n is Walker else n
	if holder == null or (n is Animal and (n as Animal)._world == null):
		return
	var kind := kind_of(n)
	if not _live and kind in ["hero", "own_horse", "townsfolk"]:
		kind = "person"  # (no screen: no models)
	var a := Actor3D.new(kind)
	a.clock = view.clock
	add_child(a)
	a.give_spot()
	bodies[n] = a
	var sprites := ActorCard.sprites_of(holder)
	if a.card != null:
		a.wear(sprites)
	elif a.body == null:
		a.groom((n as Animal).horse_look)
	elif n is Npc:
		a.dress_as((n as Npc).look)
		crowd.add(a)
	for s in sprites:
		s.visible = false
	var shadow := holder.get_node_or_null("Shadow") as Node2D
	if shadow != null:
		shadow.visible = false
	holder.visible = true if n is Walker else n.visible  # (what hangs on the body shows again)


func step(delta: float) -> void:
	if hero != null and not bodies.is_empty():  # (the ground the camera goes by: World3DView._aim)
		var at := view.place_of(hero)
		_hero_floor = _floor_of(hero, at) - view.settle(at, hero)
	var near: Array = []  # [how far, who, their body]
	var mid := view.place_of(hero) if hero != null else Vector3.ZERO
	var making := 0
	for n: Node2D in bodies:
		if bodies[n] == null and (making < MAKE_USEC or delta == 0.0 or n == hero):
			var t := Time.get_ticks_usec()
			_make(n)
			making += Time.get_ticks_usec() - t
		var a: Actor3D = bodies[n]
		if a == null:
			continue
		a.visible = n.visible and _floor_shows(n) and not (n == hero and CombatFx.hero_gone())
		if a.visible:
			var looks: bool = n == hero or not a.has_meta(SIGHT) or (Engine.get_process_frames() + a.get_instance_id() % 997) % LOOK_EACH == 0
			if not looks and not a.get_meta(SIGHT):
				a.visible = false  # (nobody sees them: placed again when they are looked for again)
				_owed[a] = float(_owed.get(a, 0.0)) + delta
				continue
			_follow(n, a, delta + float(_owed.get(a, 0.0)))
			_owed.erase(a)
			if n != hero:
				if looks:
					a.set_meta(SIGHT, in_sight(a))  # (asked now and then: a tenth of a millisecond for each of them)
				a.visible = a.get_meta(SIGHT)
			if not a.lying and a.visible:
				near.append([0.0 if n == hero else 1.0 + a.position.distance_squared_to(mid), n, a])
	_dark(near)
	if view.grid != null and hero != null:
		view.grid.people(_shadows(near, delta), Vector2(mid.x, mid.z))
	crowd.step(delta, Iso3D.from_px(hero.position, view.zero) if hero != null else Vector3.ZERO)


func _dark(near: Array) -> void:
	var spots := PackedFloat32Array()
	for one: Array in near:
		if _feet.multimesh.mesh == null:
			_feet.multimesh.mesh = (one[2] as Actor3D)._shadow.mesh
			_feet.set_instance_shader_parameter("dark", 0.0)
		(one[2] as Actor3D).spot(spots)
	if spots.is_empty():
		_feet.multimesh.visible_instance_count = 0
	else:
		Plants3D.fill(_feet.multimesh, spots, 16)


## Are they, or the shadow they throw, in the picture and not wholly behind a closed house? Their bodies move, so the engine draws them, three
## times over, wherever they are near. (Whoever steps out from behind a house comes a little early: the box is larger than they are.)
func in_sight(a: Actor3D) -> bool:
	var cam := view.rig.camera if view.rig != null else null
	if cam == null or not cam.is_inside_tree():
		return true
	var size := a.bulk()
	var half := 1.6 if a.horse != null else maxf(size.x, 0.6)
	var box := AABB(a.position - Vector3(half, 0.0, half), Vector3(half * 2.0, size.y + 0.3, half * 2.0))
	var seen := cam.get_viewport().get_visible_rect().size
	var reach := Vector2(cam.size * 0.5 * seen.x / maxf(seen.y, 1.0), cam.size * 0.5)
	if not Rect2(ScreenSieve.on_screen(cam.position) - reach, reach * 2.0).grow(FlameShadow.LONGEST).intersects(ScreenSieve.frame(box)):
		return false
	if houses == null or houses.covers.is_empty():
		return true
	var o := Vector3(Iso3D.origin.x, 0.0, Iso3D.origin.y)
	var points: Array[Vector3] = []
	for i in 8:
		points.append(box.get_endpoint(i) + o)
	if a.horse != null:  # (long and narrow, its head high in front)
		points.clear()
		var way_ := Basis(Vector3.UP, ActorRig.yaw_of(a.facing))
		for p: Vector3 in [Vector3(0.4, 0.0, 1.6), Vector3(0.2, 2.1, 1.6), Vector3(0.4, 1.8, 0.4), Vector3(0.4, 1.5, -1.6), Vector3(0.4, 0.0, -1.6)]:
			points.append(a.position + o + way_ * p)
			points.append(a.position + o + way_ * Vector3(-p.x, p.y, p.z))
		if a.body != null:
			points.append(a.position + o + Vector3.UP * 2.9)
	if view.clock != null and view.clock.live_sun and view.clock.now.has("sun_dir"):
		var way: Vector3 = view.clock.now.sun_dir
		if way.y < -0.1:
			points.append(a.position + o + Vector3(way.x, 0.0, way.z) / -way.y * size.y)
	var edge := Rect2(ScreenSieve.on_screen(cam.position) - reach, reach * 2.0).grow(0.3)
	return not points.all(func(p: Vector3) -> bool: return not edge.has_point(ScreenSieve.on_screen(p - o)) or houses.covers.any(func(c: ScreenSieve.Cover) -> bool:
		return c.hides(p) and (c.solid() or houses.beside_hole(c, p - o))))


## The nearest throw their own outline from the strongest flame (FlameShadow). -> all others, for the soft shadows of LightGrid.
func _shadows(near: Array, delta: float) -> Array[Vector4]:
	near.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var out: Array[Vector4] = []
	var now: Dictionary = view.clock.now
	var sky := 0.0
	if not now.is_empty():
		var s: Vector3 = now.sky + now.sun * 0.5
		sky = (s.x + s.y + s.z) / 3.0
	var kept := {}
	for i in near.size():
		var n: Node2D = near[i][1]
		var a: Actor3D = near[i][2]
		var at := Vector2(a.position.x, a.position.z)
		if i < FlameShadow.MOST and _live and a.house == null:
			if not _thrown.has(a):
				_thrown[a] = FlameShadow.new(a)
			kept[a] = true
			if (_thrown[a] as FlameShadow).step(delta, _fire_near(a, at, sky), _stands[n][4] if _stands.has(n) else view.lean_at(n as Walker, a.position) if n is Walker else Vector3.UP):
				continue
		var size := a.bulk()
		out.append(Vector4(at.x, at.y, size.x, size.y))
	for a: Variant in _thrown.keys():
		if not kept.has(a):
			(_thrown[a] as FlameShadow).clear()
			_thrown.erase(a)
			_fires.erase(a)
	return out


func _fire_near(a: Actor3D, at: Vector2, sky: float) -> Dictionary:
	var was: Array = _fires.get(a, [{}, 0])
	if was[1] <= 0:
		was = [FlameShadow.strongest(view.grid, at, sky), FIRE_EACH]
	was[1] -= 1
	_fires[a] = was
	return was[0]


## He fishes from the sand and not from the wet edge: a step back from the water he casts into (screen pixels). Not on a pier or a boat.
func _from_water() -> Vector2:
	if hero.state != Walker.State.WORKING or hero._held_tool != "fishing_rod" or not hero.plan.has("node") or view.world.tile_cached(hero.cell) == WorldGenerator.Tile.FLOOR:
		return Vector2.ZERO
	var d := Vector2((hero.plan.node as Vector2i) - hero.cell)
	if d == Vector2.ZERO or d.length() > 3.0:
		return Vector2.ZERO
	d = d.normalized() * STEP_BACK
	return -Vector2((d.x - d.y) * 32.0, (d.x + d.y) * 16.0)


func _follow(n: Node2D, a: Actor3D, delta: float) -> void:
	var up := Iso3D.up_of_px(-(n as Walker).visual.position.y - (n as Walker).over) if n is Walker else 0.0  # (raised ground, a pier, a boat; sunk while wading)
	var nudge := Vector2.ZERO
	if n == hero and a.body != null:
		_spell_pose(a, delta)
		_dress_hero(a)
		_ashore = _ashore.move_toward(_from_water(), delta * 60.0)
		nudge = hero._work_nudge + _ashore
	var p := Iso3D.from_px(n.position, view.zero)
	var still: Array = _stands.get(n, []) if n is Npc and (n as Npc).state != Walker.State.WALKING else []
	if not still.is_empty() and still[0] == n.position and still[1] == up and still[5] > 0:
		p = still[2]
		(n as Walker).over = Iso3D.px_of_up(still[3] - _hero_floor)
		still[5] -= 1
	elif n is Walker:
		p = view.place_of(n, nudge)
		var floor_ := _floor_of(n, p)
		(n as Walker).over = Iso3D.px_of_up(floor_ - _hero_floor)
		p += Vector3.UP * (up - Iso3D.up_of_px((n as Walker).lift()))
		if n is Npc:
			still = [n.position, up, p, floor_, view.lean_at(n as Walker, p), STAND_EACH]
			_stands[n] = still
	if a.card != null:
		a.card.follow(n.modulate)
	elif n == hero:
		if a.lying:  # on the back in the middle of the bed
			var own: Vector3i = HomeRooms.bed_of(hero.house.node.info) if hero.house != null and is_instance_valid(hero.house.node) else HomeRooms.NO_BED
			var where := view.floor_place(hero.bed_cell()) if own.z < 0 else view.floor_place(Upstairs.on_floor(Vector2i(own.x, own.y), own.z)) + Vector3(0.0, 0.0, 0.5)
			p = where + Vector3.UP * (up - Iso3D.up_of_px(Hero.BED_MIDDLE.y)) + Vector3.BACK * Iso3D.up_of_px(Hero.BODY_HALF)
	elif n is Npc:
		var s := (n as Npc)._sprite
		a.facing = (n as Npc)._facing
		a.seen = Npc.on_screen_at(n.position)
		var sits: bool = (n as Npc)._seat != Npc.NO_CELL and n.state == Walker.State.RESTING
		var clip := "lute" if (n as Npc).plays() else "sit" if sits and not (n as Npc).sched.at_stall() else Crowd.clip_of(s.animation)
		if clip == "sit" and a.body != null and not (n as Npc).sched.at_table.is_empty():
			clip = "dine"
			a.body.at_table = _place_at((n as Npc).sched)
		a.play(clip)
	elif n is Animal:
		a.facing = (n as Animal)._dir
		a.horse.play("walk" if (n as Animal).going else "stand")
	if n == hero and CombatFx.hero_leaves() != Vector3.INF:
		p = CombatFx.hero_leaves()
	if n == hero and Boat3D.aboard != null:
		p = Boat3D.aboard.seat(a, p, delta)
	a.place = p
	a.house = _house(n, a, delta)
	a.step(delta)
	if n == hero and a.body != null and (a.body.scale != Vector3.ONE or CombatFx.hero_shape() != Vector3.ONE):
		a.body.scale = CombatFx.hero_shape()
	if n == hero and a.body != null:
		CombatFx.light_up(a.body, CombatFx.hero_light())
	if n == hero and a.body != null:  # (his line hangs from the end of this rod: FishingLine)
		var end := a.body.rod_end() if a.horse == null else Vector3.INF
		var off := end - a.global_position + Iso3D.across(_ashore) + (Boat3D.aboard.moved if Boat3D.aboard != null else Vector3.ZERO)
		hero.rod_at = Vector2((off.x - off.z) * 32.0, (off.x + off.z) * 16.0 - off.y * Iso3D.PX_UP) if end != Vector3.INF else Vector2.INF
	if n is Walker and a.card == null and a.horse == null and a._shadow != null:
		a.lie_on(Boat3D.aboard.lean() if n == hero and Boat3D.aboard != null else still[4] if not still.is_empty() else view.lean_at(n as Walker, p))
	if n is Walker and a.body != null and a.horse == null:
		_step_by_pace(a, p, (n as Walker).state == Walker.State.WALKING, delta)


## How a guest sits: the heights of their seat and table (actors.json "seats" and "tables").
static func _place_at(s: TownsfolkSchedule) -> Dictionary:
	var book := Actor3D._table
	var table: Array = book.tables.get(s.at_table[1], book.tables._)
	return {"seat": float(book.seats.get(s.at_table[0], book.seats._)), "top": float(table[0]), "ahead": float(table[1]), "dice": posmod(hash(s.npc_name), 97) / 97.0}


func _gait(a: Actor3D, clip: String) -> String:
	return "walk" if clip == "run" and a.pace < TO_RUN else clip


const WALK := 1.5  # units a second at which the feet of each clip stand still on the ground
const RUN := 4.35
const TO_RUN := 2.8


## Feet that do not slide: at a stroll the walk, faster the run, each as quick as the way really goes (uphill and in water slower).
func _step_by_pace(a: Actor3D, p: Vector3, walks: bool, delta: float) -> void:
	var player: AnimationPlayer = a.body._anim_player
	if player == null or delta <= 0.0:
		return
	var way := Vector2(p.x, p.z) + Vector2(Iso3D.origin)
	var pace := way.distance_to(a.was_at) / delta
	a.was_at = way
	if not walks or pace > 12.0:  # (standing, working, or set down elsewhere)
		a.pace = 0.0 if not walks else a.pace
		player.speed_scale = 1.0
		return
	a.pace = lerpf(a.pace, pace, 1.0 - exp(-8.0 * delta)) if a.pace > 0.0 else pace
	var clip := a.body._current_kind
	if clip != "run" and clip != "walk":
		player.speed_scale = 1.0
		return
	player.speed_scale = clampf(a.pace / (RUN if clip == "run" else WALK), 0.45, 1.9)


## The height of the floor under somebody at `p`, without what the 2D view lifts them by itself.
func _floor_of(w: Walker, p: Vector3) -> float:
	return p.y - Iso3D.up_of_px(w.lift())


const DRAWN := 0.70  # in the clip of a cast: hands drawn back to the shoulder ...
const THROWN := 0.97  # ... and flung out: the spell leaves here
const AFTER := 0.45  # seconds the hands stay out
const RISES := [2.55, 3.12, 1.5]  # then he gets up: this part of the clip, so much faster
var _casts := false
var _cast_at := -1.0  # where in the clip he is
var _cast_out := 9.0  # seconds since a spell left


## While he speaks a spell his hands draw back, wait, and fling it out in the moment it leaves, however long its words are.
func _spell_pose(a: Actor3D, delta: float) -> void:
	var left := hero.cast_left() if a.horse == null and not a.lying else -1.0
	if left >= 0.0:
		if _cast_at < 0.0:
			_cast_at = 0.0
		_cast_at = maxf(move_toward(_cast_at, DRAWN, delta * (1.0 if _cast_at < DRAWN else 1.8)), THROWN - left)
		_cast_out = 0.0
	elif _cast_at >= 0.0:
		_cast_out += delta
		_cast_at += delta
		if _cast_out > AFTER:
			_cast_at = RISES[0] + (_cast_out - AFTER) * RISES[2]
		if _cast_at > RISES[1] or hero.state == Walker.State.WALKING:
			_cast_at = -1.0
	_casts = _cast_at >= 0.0
	if _casts and a.body != null and a.body._current_kind == "cast":
		a.body._anim_player.seek(_cast_at, true)


func _dress_hero(a: Actor3D) -> void:
	var tool := Boat3D.holds(hero)
	var look := [hero.female, hero.equipment, hero.hair_style, hero.skin_color, hero.hair_color, tool]
	if look != _dressed:
		_dressed = look.duplicate(true)
		a.dress(hero.female, hero.equipment, hero.hair_style, hero.skin_color, hero.hair_color, tool)
	a.ride(hero.horse if hero.is_mounted() else {})
	a.lying = hero._abed
	a.facing = hero._facing
	var walks := hero.state == Walker.State.WALKING
	if a.horse != null:
		a.horse.play("run" if walks else "stand")
	if _casts:
		a.play("cast")
	else:
		a.play("stance" if a.horse != null or a.lying else (_gait(a, hero._walk_anim()) if walks else (hero._work_anim if hero.state == Walker.State.WORKING else "stance")))
	var flat := hero._hero3d  # the live picture of the 2D view: no longer drawn, but it still says where a torch or a rod ends (held_point)
	if flat != null and flat._built and flat._sprite.visible:
		flat._sprite.visible = false
		flat._viewport.render_target_update_mode = SubViewport.UPDATE_DISABLED


## The building that lights them: asked for again when they step onto another cell, and now and then (it may still be loading).
func _house(n: Node2D, a: Actor3D, delta: float) -> Node3D:
	var cell := Vector2i(floori(a.place.x), floori(a.place.z)) + Iso3D.origin
	var was: Array = _asked.get(n, [Vector2i.MAX, 0.0])
	was[1] += delta
	if was[0] == cell and was[1] < HOUSE_WAIT:
		return a.house if is_instance_valid(a.house) else null
	_asked[n] = [cell, 0.0]
	if n is Walker and n != hero and houses != null:  # no name in the air over the roof that hides them
		n.self_modulate.a = 0.0 if n.visible and houses.hidden(a.place) else names
	return view.house_at(cell)


## Those upstairs show only while the hero is on that floor of that house. (Who is hidden in a closed house the game says itself.)
func _floor_shows(n: Node2D) -> bool:
	if not n is Walker or n == hero or not Upstairs.is_upstairs((n as Walker).cell):
		return true
	return Upstairs.is_upstairs(hero.cell) and world.generator.upstairs.space_key((n as Walker).cell) == world.generator.upstairs.space_key(hero.cell)


func shift(by: Vector3) -> void:
	_stands.clear()
	_fires.clear()
	for n: Node2D in bodies:
		if bodies[n] != null:
			(bodies[n] as Actor3D).shift(by)


func finish() -> void:
	if is_instance_valid(world):
		world.child_entered_tree.disconnect(_came)
		world.child_exiting_tree.disconnect(_went)
