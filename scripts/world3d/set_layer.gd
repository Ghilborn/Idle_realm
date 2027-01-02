class_name SetLayer
extends WorldLayer3D
## The buildings of the running game (docs/plans/world_rebuild, S2-15; GUIDE.md 3.5): a finished set (SetNode) where the building's
## dictionary names one, a house from the kit (KitHouse) for every other, and a plain block (Grey3D.Block) for what neither can build.
## All three have the same functions, so nothing below asks which one it is: open, prepare, prepared, step, join, storey, raised, veil, hole.
##
## The house the hero is in opens (its floor too), whatever stands before his room on the screen nearly goes, and a house he is behind
## gets a soft hole round him. At night the windows go dark house by house as the people in them sleep.

const STAY := 8.0  # cells the hero goes on before a house whose chunk has gone is freed
const NEAR_DOOR := 3  # cells from the door: its rooms are made ready (sooner, when his way leads through it)
const DOORS_TO := 40.0  # cells from the hero: farther doors stay as they are
const VEIL_S := 0.45
const HOLE_S := 0.35
const DIM_S := 2.0  # a household's lamps go out
const EMBERS := 0.3  # the fires after midnight
const BED := 0.6  # hours: so long there is still light in the bedroom when it is dark downstairs
const EARLY := {"blacksmith": 1.6, "tavern": 1.4, "inn": 1.4, "provisioner": 1.1, "fishmonger": 1.8}  # hours before dawn that work begins there
const LIT_EVERY := 12  # cells from door to door: never a longer dark stretch
const UNSEEN_STEP := 0.3  # seconds: and one that is not in the picture
const STILL_STEP := 0.066  # seconds: a house where nothing opens or shuts only flickers
const NIGHT_LIFE := ["tavern", "inn", "brothel"]  # never dark
const MAIN_USEC := 3000
const ARRAYS: Array[String] = ["library", "models_in", "models_out"]  # the pictures the kit wears


## One building of the game, there or on its way.
class Lot:
	var b: Dictionary
	var item: Dictionary
	var rect: Rect2i
	var parts: Array[Rect2i] = []
	var node: Node3D  # null while it is made
	var coat := {}  # DesertShell: the house of the kit that stands there while the set is closed, {}: none
	var shell: KitHouse
	var kind := ""  # set, kit, block
	var eave := 2.4
	var slope := 0.7
	var gone_at := -1.0  # how far the hero was when its chunk went; -1 = its chunk is here
	var veil := 0.0
	var hole := 0.0
	var lamps := 1.0  # strength of B and A it should have now
	var fires := 1.0
	var awake := Vector2.ONE  # the windows downstairs and upstairs
	var waited := 0.0
	var door := 0.0  # how far its street door stands open
	var waits := false  # SetLibrary keeps its plan for it (wait_for)


var covers: Array[ScreenSieve.Cover] = []  # the houses of the kit that hide what stands behind them
var covers_for := 0  # counts up whenever there are others
var _covered := -1
var _others: Array[ScreenSieve.Cover] = []  # what else hides things: city walls (WallLayer)
var _others_for := 0

const HOLE := 4.5  # units round the hero, on the screen, where the hole before him is clear (set_lit.gdshader)

var houses: Array[Lot] = []
var open_house: Lot
var made := 0  # so far (tests, the probe)
var slowest_ms := 0.0  # the slowest house put up so far

var _at := {}  # cell -> Lot
var _level := 0  # the hero's floor in it
var _before := {}  # Lot -> true: stands before the hero's room
var _looked := []  # what _before was reckoned for
var _night_wait := 0.0
var _warm := -1


func setup(the_view: World3DView) -> void:
	super.setup(the_view)
	KitHouse.read_sheets()
	SetLibrary.ask(ARRAYS)
	for id: String in _loose():
		ResourceLoader.load_threaded_request(Pieces3D.file_of(id))
	_warm = WorkerThreadPool.add_task(KitHouse.warm, false, "KitHouse.warm")


## The loose things of dress.json. (Scenes are asked for and fetched by the main thread: a load() on another thread leaves the engine a
## token behind for each.)
static func _loose() -> Dictionary:
	var out := {}
	for groups: Variant in Pieces3D.dress_book().values():
		if groups is Dictionary:
			for slot: Array in (groups as Dictionary).values():
				for g: Array in slot:
					for t: Array in g[1]:
						out[String(t[0])] = true
	return out


func _notification(what: int) -> void:
	if what == NOTIFICATION_PREDELETE:  # (no thread may outlive it; finish() comes only when the view was in the tree)
		finish()


func finish() -> void:
	_warmed()
	for h in houses:
		_waits_no_more(h)
		if h.node == null and (h.kind == "kit" or not h.coat.is_empty()):
			KitHouse.problem_of(h.b if h.kind == "kit" else h.coat)  # (waits for its thread)
	KitHouse.forget()
	ShadowBody.forget()
	OneSkin.forget()
	Grey3D.drop_material()


## All that the first house would otherwise load in the middle of a frame.
func _warmed() -> void:
	if _warm >= 0:
		WorkerThreadPool.wait_for_task_completion(_warm)
		_warm = -1
		SetLibrary.hold(ARRAYS)
		for a in ARRAYS:
			for room in 2:
				KitHouse._material(a, room == 1)
			SetLibrary.piece_material(a)
		SeeThrough.inside(Pieces3D.leaf_material())
		for id: String in _loose():
			var scene := ResourceLoader.load_threaded_get(Pieces3D.file_of(id))
			if scene != null:
				Pieces3D.mesh_of(id)
		for kind: String in ["flame", "candle", "embers", "sparks", "dust", "moths", "hearth_smoke", "steam", "chimney_smoke", "shaft"]:
			Fx3D.make(kind, Vector3.ZERO).free()


# --- coming and going ------------------------------------------------------------------------------------------------------

func wants(kind: String) -> bool:
	return kind == "building"


func add_item(item: Dictionary) -> Variant:
	var b: Dictionary = item.data
	for old in houses:
		if old.rect == b.rect:
			if old.gone_at >= 0.0 and is_same(old.b, b):  # back before it was freed
				old.gone_at = -1.0
				old.item = item
				return old
			_free(old)
			break
	_warmed()
	var h := Lot.new()
	h.b = b
	h.item = item
	h.rect = b.rect
	h.parts = BuildingShape.parts_of(b)
	var id := String(b.get("set", ""))
	if id != "" and not SetCatalogue.info(id).is_empty() and not SetCatalogue.from_kit(id):
		h.kind = "set"
		SetLibrary.wait_for(id, SetLibrary.plan_of(_side(b)), 1)
		h.waits = true
		if DesertShell.wears(b):
			h.coat = DesertShell.coat(b)
			SetLibrary.ask(KitHouse.own_arrays(h.coat))
			KitHouse.request(h.coat)
	elif b.has("door") and (b.get("placeholder", false) or b.get("kit_house", false)):
		h.kind = "kit"
		SetLibrary.ask(KitHouse.own_arrays(b))
		KitHouse.request(b)
	else:
		h.kind = "block"
	houses.append(h)
	for p in h.parts:
		for y in range(p.position.y, p.end.y):
			for x in range(p.position.x, p.end.x):
				_at[Vector2i(x, y)] = h
	return h


## Its chunk went: it stays a little, in case the hero turns round. (Torn down or built over while he watches: at once.)
func drop_item(item: Dictionary, what: Variant) -> void:
	var h: Lot = what
	if not houses.has(h) or not is_same(h.item, item):
		return
	if view.has_chunk(item.chunk):
		_free(h)
	else:
		h.gone_at = _far(h)


func _free(h: Lot) -> void:
	houses.erase(h)
	for c: Vector2i in _at.keys():
		if _at[c] == h:
			_at.erase(c)
	if h.node != null:
		_others_for += 1
		h.node.queue_free()
		if h.shell != null:
			h.shell.queue_free()
	elif h.kind == "kit" or not h.coat.is_empty():
		KitHouse.problem_of(h.b if h.kind == "kit" else h.coat)
	_waits_no_more(h)
	if open_house == h:
		open_house = null
	_looked = []


func _waits_no_more(h: Lot) -> void:
	if h.waits:
		h.waits = false
		SetLibrary.wait_for(String(h.b.set), SetLibrary.plan_of(_side(h.b)), -1)


func is_ready(chunk: Vector2i) -> bool:
	return not houses.any(func(h: Lot) -> bool: return h.node == null and h.gone_at < 0.0 and h.item.chunk == chunk) and (open_house == null or not open_house.node.busy())


func house_at(cell: Vector2i) -> Node3D:
	var h: Lot = _at.get(cell)
	return h.node if h != null and h.node != null and h.kind != "block" else null


func _side(b: Dictionary) -> String:
	return String(SetCatalogue.DOOR_SIDES.find_key(b.get("door_side", "+y")))


func _far(h: Lot) -> float:
	var c := World3DView.ground_of(hero.cell)
	return Vector2(c).distance_to(Vector2(c.clamp(h.rect.position, h.rect.end - Vector2i.ONE)))


## Puts up what is ready, the nearest first, until the time is used.
func _put_up(budget: int) -> void:
	var t0 := Time.get_ticks_usec()
	while true:
		var best: Lot = null
		for h in houses:
			if h.node == null and (best == null or _far(h) < _far(best)) and _is_there(h):
				best = h
		if best == null:
			return
		var t := Time.get_ticks_usec()
		_put(best)
		slowest_ms = maxf(slowest_ms, (Time.get_ticks_usec() - t) / 1000.0)
		if Time.get_ticks_usec() - t0 > budget:
			return


func _is_there(h: Lot) -> bool:
	match h.kind:
		"set":
			if not h.coat.is_empty() and not (KitHouse.ready(h.coat) and SetLibrary.came(KitHouse.own_arrays(h.coat))):
				return false
			return SetLibrary.ready(String(h.b.set), SetLibrary.plan_of(_side(h.b)))
		"kit":
			return KitHouse.ready(h.b) and SetLibrary.came(KitHouse.own_arrays(h.b))
	return true


func _put(h: Lot) -> void:
	var up := Iso3D.up_of_px(int(h.b.get("level", 0)) * Heights.level_px())
	if h.kind == "kit" and KitHouse.problem_of(h.b) != "":
		print("SetLayer: a block for %s at %s: %s" % [h.b.get("type", h.b.get("id", "?")), h.rect.position, KitHouse.problem_of(h.b)])
		h.kind = "block"
	match h.kind:
		"set":
			var s := SetNode.new()
			s.clock = view.clock
			s.setup(String(h.b.set), _side(h.b), h.rect.position, int(h.b.get("sid", 0)))
			s.wear(String(h.b.get("skin", "")))
			s.position.y = up + s.raised()
			h.node = s
			if not h.coat.is_empty() and KitHouse.problem_of(h.coat) == "":
				_put_shell(h)
				s.in_shell(String(BuildingKit.look(h.coat).get("k4", "")) == "adobe")
			else:
				s.want_rim(h.b)
				if DesertShell.tiles(h.b):
					s.in_desert()
			if DesertCastle.hues(h.b):
				s.in_sandstone()
			if String(h.b.set) in BarnWagon.SETS:
				BarnWagon.dress(s.part_node(BarnWagon.PART))
			if HomeCoat.wears(h.b):
				s.in_coat(String(h.b.coat))
		"kit":
			SetLibrary.hold(KitHouse.own_arrays(h.b))
			var k := KitHouse.new()
			k.clock = view.clock
			k.shadows = view.shadows
			k.setup(h.b)
			h.node = k
		_:
			var g := Grey3D.Block.new()
			g.setup(h.b, up)
			h.node = g
	h.node.by_itself = false
	h.node.lamps = float(view.clock.now.lamps)
	add_child(h.node)
	_waits_no_more(h)
	h.node.join(view.grid)
	if h.shell != null:
		add_child(h.shell)
		h.shell.join(view.grid)
	made += 1
	_others_for += 1
	var top := 0.0
	var outer := _outer(h)
	for mi: MeshInstance3D in outer._parts.values():
		if mi.mesh != null:
			top = maxf(top, mi.mesh.get_aabb().end.y)
	h.eave = outer.eave()
	if outer is KitHouse and (outer as KitHouse).flat():
		top = minf(top, h.eave + 0.6)
	h.slope = maxf(0.0, top - h.eave) / maxf(1.0, mini(h.parts[0].size.x, h.parts[0].size.y) * 0.5)
	_looked = []
	_night_wait = 0.0
	_light(h, 100.0)


## The house of the kit that hides a finished set as long as it is closed (DesertShell).
func _put_shell(h: Lot) -> void:
	SetLibrary.hold(KitHouse.own_arrays(h.coat))
	var k := KitHouse.new()
	k.shell = true
	k.clock = view.clock
	k.shadows = view.shadows
	k.setup(h.coat)
	k.by_itself = false
	k.lamps = float(view.clock.now.lamps)
	h.shell = k


## What is seen of it from the street.
func _outer(h: Lot) -> Node3D:
	return h.shell if h.shell != null else h.node


## Which houses stand there. (Only those of the kit: a finished set can have an open yard.)
func _know_covers() -> void:
	if _covered == _others_for:
		return
	_covered = _others_for
	var there := houses.filter(func(h: Lot) -> bool: return h.node != null and (h.kind == "kit" or h.shell != null))
	covers_for += 1
	covers.clear()
	for h: Lot in there:
		var c := ScreenSieve.Cover.new()
		c.lot = h
		for i in h.parts.size():
			var r := Rect2(h.parts[i]).grow(-0.1)
			var eave := h.eave if i == 0 else minf(h.eave, KitHouse.EAVES)
			c.boxes.append(AABB(Vector3(r.position.x, h.node.position.y - 0.5, r.position.y), Vector3(r.size.x, eave + 0.5, r.size.y)))
			if h.slope > 0.4:  # (a quarter of the way in from its edges any roof but a flat one has risen so far)
				var d := minf(r.size.x, r.size.y) * 0.25
				var q := r.grow(-d)
				q.position += HouseShapes.shift(h.b if h.shell == null else h.coat)
				c.boxes.append(AABB(Vector3(q.position.x, h.node.position.y, q.position.y), Vector3(q.size.x, eave + minf(h.slope, 1.0) * d * 0.8, q.size.y)))
		covers.append(c)
	covers.append_array(_others)


func set_others(list: Array[ScreenSieve.Cover]) -> void:
	_others = list
	_others_for += 1


# --- every frame -----------------------------------------------------------------------------------------------------------

func step(delta: float) -> void:
	_know_covers()
	var cam := view.rig.camera
	if cam.is_inside_tree():
		var seen := cam.get_viewport().get_visible_rect().size
		var half := Vector2(cam.size * 0.5 * seen.x / maxf(seen.y, 1.0), cam.size * 0.5) + Vector2(0.2, 0.2)
		var picture := Rect2(ScreenSieve.on_screen(cam.position) - half, half * 2.0)
		for h in houses:
			if h.node != null and _outer(h) is KitHouse:
				(_outer(h) as KitHouse).sift(picture)
	_put_up(MAIN_USEC if delta > 0.0 else 40000)  # (nothing moves behind a loading screen)
	for i in range(houses.size() - 1, -1, -1):
		if houses[i].gone_at >= 0.0 and _far(houses[i]) > houses[i].gone_at + STAY:
			_free(houses[i])
	_open_his(delta)
	_night(delta)
	var at := view.place_of(hero)
	var outside := open_house == null and hero.visible
	var cut := false  # one house hides him: then all that stands before him opens, or its neighbours would jut into the circle
	if outside:
		for h in houses:
			cut = cut or h.node != null and _hides(h, at)
	for h in houses:
		if h.node == null:
			continue
		var before := 1.0 if _before.has(h) else 0.0
		var hides := 1.0 if cut and _in_front(h, at) else 0.0
		var moves := h.veil != before * SetNode.VEILED or h.hole != hides
		h.veil = move_toward(h.veil, before * SetNode.VEILED, delta / VEIL_S)
		h.hole = move_toward(h.hole, hides, delta / HOLE_S)
		h.node.veil = h.veil
		h.node.hole = h.hole
		h.node.hero = at
		if h.shell != null:
			h.shell.veil = h.veil
			h.shell.hole = h.hole
			h.shell.hero = at
		if h.kind != "block" and _far(h) < DOORS_TO:
			var open_ := Door3D.share(h.b)
			moves = moves or open_ != h.door
			h.door = open_
			h.node.swing(open_)
			if h.shell != null:
				h.shell.swing(open_)
		_light(h, delta)
		h.waited += delta
		var seen_ := not (_outer(h) is KitHouse) or (_outer(h) as KitHouse).in_picture()
		if moves or h == open_house or delta == 0.0 or h.waited > (STILL_STEP if seen_ else UNSEEN_STEP) or seen_ and h.node.busy():
			h.node.lamps = float(view.clock.now.lamps)
			h.node.step(h.waited)
			if h.shell != null:
				h.shell.lamps = h.node.lamps
				h.shell.step(h.waited)
			h.waited = 0.0


## The house he is in, and his floor of it.
func _open_his(delta: float) -> void:
	var here := World3DView.ground_of(hero.cell)
	var now: Lot = _at.get(here)
	if now != null and now.node == null:
		now = null
	var level := int(Upstairs.locate(hero.cell).floor)
	if now != open_house and open_house != null:
		open_house.node.open("closed")
		if open_house.shell != null:
			open_house.shell.open("closed")
		open_house = null
	for h in houses:
		if h.node != null and h != open_house and (h == now or _goes_in(h, here)):
			h.node.prepare()
	if now != null and (now.node.prepared() or delta == 0.0) and (now != open_house or level != _level):
		now.node.open("up_in" if level > 0 else "in")
		if now.shell != null:
			now.shell.open(now.node.state)
		open_house = now
	_level = level
	view.rig.room = open_house.rect if open_house != null else Rect2i()
	var look := [open_house, level]
	if look != _looked:
		_looked = look
		_before.clear()
		if open_house != null:
			for h in houses:
				if h.node != null and h != open_house and _stands_before(h, open_house, level):
					_before[h] = true


func _goes_in(h: Lot, here: Vector2i) -> bool:
	if not h.b.has("door"):
		return false
	var d := ((h.b.door as Vector2i) - here).abs()
	return maxi(d.x, d.y) <= NEAR_DOOR or (hero.state == Walker.State.WALKING and hero._path.has(h.b.door))


# --- what hides what -------------------------------------------------------------------------------------------------------

const OVER := 0.3  # how far the roof stands out


## Is a point of the 3D world behind this house, seen from the camera? By its walls up to the eave and a slope to the ridge, which may
## run either way: rather a yes too many, since the hole only takes away what really lies between.
func _covers(h: Lot, p: Vector3) -> bool:
	var ground := h.node.position.y
	var q := Vector2(p.x, p.z) + Vector2(Iso3D.origin)
	var t := 0.3
	while t < 9.0:  # (cells towards the camera; the line of sight climbs 0.816 with each)
		var c := q + Vector2(t, t)
		for r in h.parts:
			var deep := Vector2(minf(c.x - r.position.x, r.end.x - c.x), minf(c.y - r.position.y, r.end.y - c.y))
			if minf(deep.x, deep.y) > -OVER and p.y - ground + t * 0.8165 < h.eave + clampf(maxf(deep.x, deep.y), 0.0, minf(r.size.x, r.size.y) * 0.5) * h.slope:
				return true
		t += 0.4
	return false


## Enough of the hero to look for him.
func _hides(h: Lot, at: Vector3) -> bool:
	return _in_front(h, at) and _far(h) <= 8.0 and (_covers(h, at + Vector3.UP * 0.9) or _covers(h, at + Vector3.UP * 1.6))


## Near enough to reach into the circle round him, and on the camera's side.
func _in_front(h: Lot, at: Vector3) -> bool:
	return _far(h) <= 12.0 and h.rect.end.x > floori(at.x) + Iso3D.origin.x and h.rect.end.y > floori(at.z) + Iso3D.origin.y


## Does a house stand before somebody at `p`, so that his name would hang over its roof? Not where it is open or thinned out, nor in the
## hole round the hero.
func hidden(p: Vector3) -> bool:
	var head := p + Vector3.UP * 1.4
	var c := Vector2i(floori(p.x), floori(p.z)) + Iso3D.origin
	for h in houses:
		if h.node == null or h == open_house or h.veil > 0.5 or h.rect.has_point(c) or h.rect.end.x <= c.x or h.rect.end.y <= c.y \
				or h.rect.position.x > c.x + 9 or h.rect.position.y > c.y + 9 or not _covers(h, head):
			continue
		if h.hole < 0.5 or _from_him(head) > HOLE:
			return true
	return false


## How far from the middle of the hole round the hero, on the screen.
func _from_him(p: Vector3) -> float:
	var d := p - view.place_of(hero) - Vector3.UP
	return Vector2((d.x - d.z) * sqrt(0.5), d.y * Iso3D.PX_UP / Iso3D.PX - (d.x + d.z) * sqrt(0.125)).length()


## Is this a shut house that is only open round the hero, and `p` well outside that hole?
func beside_hole(c: ScreenSieve.Cover, p: Vector3) -> bool:
	var h: Lot = c.lot as Lot
	return h != null and h.node != null and h.veil == 0.0 and h.node.state == "closed" and not h.node.busy() and _from_him(p) > HOLE + 0.5


func _stands_before(h: Lot, his: Lot, level: int) -> bool:
	var a := his.rect
	if h.rect.end.x <= a.position.x or h.rect.end.y <= a.position.y or h.rect.position.x > a.end.x + 9 or h.rect.position.y > a.end.y + 9:
		return false
	var n := 0
	var up: float = his.node.position.y + level * float(his.node.storey())
	for r in his.parts:
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				n += int(_covers(h, Iso3D.at(Vector2i(x, y), up)))
				if n > 1:
					return true
	return false


# --- night -----------------------------------------------------------------------------------------------------------------

func _light(h: Lot, delta: float) -> void:
	h.node.strength.B = move_toward(float(h.node.strength.B), h.lamps, delta / DIM_S)
	h.node.strength.A = move_toward(float(h.node.strength.A), h.fires, delta / DIM_S)
	if h.shell != null:
		h.shell.strength = h.node.strength
	if _outer(h) is KitHouse:
		(_outer(h) as KitHouse).awake = (_outer(h) as KitHouse).awake.move_toward(h.awake, delta / DIM_S)


## The windows of a household through the evening: at supper light downstairs and upstairs only a glow, or none; then up to bed, where a
## lamp burns for BED hours; dark. Before dawn whoever works early lights the ground floor. `late`: hours since nightfall, `off`: when it goes
## to bed. -> [lamps on, (downstairs, upstairs)]
static func evening(type: String, storeys: int, dice: float, late: float, off: float) -> Array:
	var dawn := fposmod(World3DView.DAWN - World3DView.NIGHTFALL, 24.0)
	var up := [0.0, 0.3, 0.55, 1.0][mini(int(dice * 4.0), 3)] as float
	if late > dawn or late < off:
		return [true, Vector2(1.0, up)]
	if late < off + BED:
		return [true, Vector2(0.0, 0.8) if storeys > 1 else Vector2(0.45, 0.0)]
	if late > dawn - float(EARLY.get(type, 0.0)):
		return [true, Vector2(1.0, 0.0)]
	return [false, Vector2.ONE]


## Whose lamps burn now: where somebody is awake, where the sign promises it, and one in every stretch of street.
func _night(delta: float) -> void:
	_night_wait -= delta
	if _night_wait > 0.0:
		return
	_night_wait = 1.0
	var late := fposmod(view.hour - World3DView.NIGHTFALL, 24.0)  # hours since nightfall
	if hero.in_dungeon():
		return
	var night := late < fposmod(World3DView.DAWN - World3DView.NIGHTFALL, 24.0)
	var people := _people() if night else {}
	var dark: Array[Lot] = []
	var lit: Array[Lot] = []
	for h in houses:
		var busy_late: bool = String(h.b.get("type", "")) in NIGHT_LIFE or bool(h.b.get("open_at_night", false))
		var about: Array = people.get(h, [0, 0])  # [who lives or works there, who of them is awake in it]
		var dice := posmod(hash([int(h.b.get("sid", 0)), h.rect.position]), 1000) / 1000.0
		var plan := evening(String(h.b.get("type", "")), int(h.b.get("box_stories", h.b.get("stories", 1))), dice, late, 0.4 + 2.2 * dice)
		var sleeps: bool = night and not busy_late and h != open_house and about[1] == 0 and not plan[0]
		h.awake = Vector2.ONE if busy_late or h == open_house else (plan[1] if about[1] == 0 else evening("", 1, dice, 0.0, 1.0)[1])
		h.lamps = 0.0 if sleeps else 1.0
		h.fires = EMBERS if night and late > 4.0 and not busy_late and about[1] == 0 else 1.0
		(dark if sleeps else lit).append(h)
	if dark.is_empty():
		return
	dark.sort_custom(func(a: Lot, b: Lot) -> bool: return hash(a.rect) < hash(b.rect))
	for h in dark:
		var door: Vector2i = h.b.get("door", h.rect.position)
		if not lit.any(func(o: Lot) -> bool:
				var d := ((o.b.get("door", o.rect.position) as Vector2i) - door).abs()
				return maxi(d.x, d.y) <= LIT_EVERY):
			h.lamps = 1.0
			h.awake = Vector2(1.0, 0.0)  # (one lamp left burning)
			lit.append(h)


func _people() -> Dictionary:
	var out := {}
	for s: SettlementStreamer in view._streamers:
		if not is_instance_valid(s):
			continue
		for i in s.npc_count():
			var who := s.schedule(i)
			var bed: Vector2i = who.routine.get("sleep", who.routine.get("inside", who.home))
			var h: Lot = _at.get(bed)
			var there: Lot = _at.get(who.cell)
			var up := Npc.phase != "Night" or who.on_duty() or who.mode == TownsfolkSchedule.Mode.TRIP
			for one: Lot in ([h] if h == there else [h, there]):
				if one == null:
					continue
				var n: Array = out.get_or_add(one, [0, 0])
				n[0] += 1
				n[1] += int(one == there and up)
	return out
