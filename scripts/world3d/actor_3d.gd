class_name Actor3D
extends Node3D
## Somebody in the 3D world: a body at a cell, lit by the place it stands in (docs/plans/world_rebuild/GUIDE.md 3.3, 5.6).
## Set cell_pos, height, facing, house and clock, then call step(delta) every frame. data/world3d/actors.json says what the body
## is: "hero3d" (body: ActorRig, who can also ride), "horse" (horse: Horse3D) or "card" (card: ActorCard), which is what a kind
## that is not in the table gets.

const FILE := "res://data/world3d/actors.json"
const BUILT := 1.90 * ActorRig.RIG_HEIGHT_SCALE_M  # how tall ActorRig stands by itself, in units
const CHEST := 1.1  # where the light is read
const FAR := 0.25  # units walked before it is read again
const MUCH := 0.02  # or when the light itself changed by this share
const LOD_FULL := 3  # below this quality step a body's triangles may be as large as LOD_LIGHT says: they are still under two pixels
const LOD_HORSE := 0.12  # (large smooth forms, 90,000 triangles whole)
const LOD_LIGHT := 0.3
const LIT := preload("res://shaders/world3d/actor_lit.gdshader")
const FLAME := 0.30  # the size of a torch's fire
const GLIDE := 0.15  # seconds to the new light

var kind := "hero"
var body: ActorRig  # null for a horse alone and for a card
var shade := ShadowBody.new(self)  # throws the shadows of those in many parts
var horse: Horse3D  # the one ridden, or the body itself
var card: ActorCard
var cell_pos := Vector2.ZERO  # in cells, whole numbers = the middle of a cell
var height := 0.0  # of the floor, in units
var place := Vector3.INF  # the feet in 3D: goes before cell_pos and height (World3DView.place_of)
var heading := NAN  # which way he looks, radians about up (0 = +z), when he may turn freely: then `facing` is not read
var facing := 6  # HeroSprites row: 0 to 7 = W, NW, N, NE, E, SE, S, SW on the screen
var house: Node3D  # (SetNode or KitHouse): the building they are in, or null outdoors
var clock: SkyClock
var lying := false  # on the back, the head towards -z

var _cube: Array[Vector3] = []
var _goal: Array[Vector3] = []
var _read_at := Vector3.INF
var _read_tones: Array[Vector3] = []
var _read_house: Node3D
var _shadow: MeshInstance3D
var spot_dark := 0.5  # how dark it is
var was_at := Vector2.INF
var pace := 0.0  # units a second, smoothed
var _laid := Basis()  # its shadow on level ground
var _spot := 0.95  # how wide the shadow under the feet is
var _holder: Node3D
var _saddled := ""  # what the horse ridden looks like
var _lit: Array[GeometryInstance3D] = []
var _lod_for := -1

var burns := false  # holds a lit torch
var _flame: Node3D
var throws := true  # a real shadow
var by_fire := false  # has stood so near to a flame that it threw one (FlameShadow)
var seen := true  # on the screen (townsfolk beyond it stand still)
var _faced := -1
var _lay := false

static var _table := {}


func _init(what := "hero") -> void:
	kind = what
	if _table.is_empty():
		_table = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	var about: Dictionary = _table.get(kind, {"body": "card"})
	_spot = float(about.get("shadow", _spot))
	_holder = Node3D.new()
	_holder.name = "Size"
	add_child(_holder)
	if about.body == "hero3d":
		_holder.scale = Vector3.ONE * float(about.height) / BUILT
		body = ActorRig.new()
		body.lit_shader = LIT
		_holder.add_child(body)
	elif about.body == "horse":
		_holder.scale = Vector3.ONE * float(_table.hero.height) / BUILT  # (made to the hero's measure)
		_bring_horse()
	else:
		card = ActorCard.new()
		_holder.add_child(card)
	_shadow = MeshInstance3D.new()
	var q := PlaneMesh.new()
	q.size = Vector2.ONE
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/foot_shadow.gdshader")
	q.material = m
	_shadow.mesh = q
	_shadow.position.y = 0.02
	_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_shadow)
	_lay_shadow()


## Dresses the body: the same words as Hero3DSprite.apply_look.
func dress(female: bool, equipment: Dictionary, hair := "", skin := "e5c4a1", hair_colour := "4a3120", tool := "") -> void:
	body.apply_look(female, equipment, hair, skin, hair_colour, tool)
	burns = Gear.is_torch(String(equipment.get("offhand", ""))) and not tool in ["fishing_rod", "none"]
	if horse != null and body._rider_pose == null:  # (another skeleton)
		_seat()
	_find_lit()


## Puts the body on this horse (Hero.horse), or on its own feet with {}.
func ride(on: Dictionary) -> void:
	var look := "" if on.is_empty() else str([on.get("breed"), on.get("coat_name"), on.get("saddle")])
	if look == _saddled or body._skeleton == null:
		return
	_saddled = look
	if on.is_empty():
		horse.queue_free()
		horse = null
		body._rider_pose.queue_free()
		body._rider_pose = null
		body.position = Vector3.ZERO
		body.set_facing(facing)
	else:
		if horse == null:
			_bring_horse()
			horse.set_facing(facing)
		horse.apply_look(on)
		_seat()
	body.riding = horse != null
	_lay_shadow()
	_find_lit()


## Dresses the body as one of the townsfolk (PeopleLook.townsperson).
func dress_as(look: Dictionary) -> void:
	Crowd.dress(body, Crowd.id_of(look), look.tints.skin, look.tints.hair)
	_find_lit()


## Whether the body throws a real shadow; without one the soft spot under the feet is darker.
func throw_shadow(on: bool) -> void:
	if on == throws:
		return
	throws = on
	for gi in _lit:
		if is_instance_valid(gi):
			gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if on and not gi.has_meta("no_sun") else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	for mi: MeshInstance3D in shade.on.values():
		mi.visible = on and Quality3D.step < LOD_FULL
	if not _cube.is_empty():
		_put()


## A horse on its own: dressed as `look` ({breed, coat_name}).
func groom(look: Dictionary, saddled := true) -> void:
	horse.apply_look(look, saddled)
	_find_lit()


## The body is what these 2D sprites show.
func wear(sprites: Array[Node2D]) -> void:
	card.wear(sprites)
	_find_lit()


func _bring_horse() -> void:
	horse = Horse3D.new(LIT)
	_holder.add_child(horse)
	horse.play("stand")


func _seat() -> void:
	if body._rider_pose == null:
		body._rider_pose = RiderPose.new()
		body._skeleton.add_child(body._rider_pose)
	Hero3DSprite.seat(body, horse, body._rider_pose)


## How it stands in the light of a lamp: half its width and its height, in units.
func bulk() -> Vector2:
	if horse != null:
		return Vector2(0.42, 2.3 if body != null else 1.5)
	var about: Dictionary = _table.get(kind, {})
	return Vector2(float(about.get("wide", _spot * 0.48)) / 2.0, float(about.get("tall", 1.65)))


## The ground under the feet leans: its shadow lies on it instead of cutting into it.
func lie_on(ground: Vector3) -> void:
	_shadow.basis = Basis(Quaternion(Vector3.UP, ground)) * _laid


func _lay_shadow() -> void:
	var yaw := ActorRig.yaw_of(facing)
	_shadow.basis = Basis(Vector3.UP, yaw).scaled_local(Vector3(_spot, 1.0, _spot)) if horse == null \
		else Basis(Vector3.UP, yaw).scaled_local(Vector3(1.0, 1.0, 2.5))
	_laid = _shadow.basis
	_shadow.visible = not lying


## Is this a part of the bare body under a piece of clothing, which throws the same shadow?
func _clothed(gi: GeometryInstance3D) -> bool:
	var part := String(gi.name)
	return part.begins_with("body_torso") and body._mounted_slots.has("chest") \
		or (part.begins_with("body_pelvis") or part.begins_with("body_knees") or part.begins_with("body_legs")) and body._mounted_slots.has("legs")


## As fine as the quality step allows, and without a second drawing for the sun of what lies within the shadow of the rest of them.
func _lighten(gi: GeometryInstance3D) -> void:
	var light := Quality3D.step < LOD_FULL
	gi.lod_bias = (LOD_HORSE if horse != null and horse.is_ancestor_of(gi) else LOD_LIGHT) if light else 1.0
	var needless := _clothed(gi) or light and shade.has(gi) or light and ShadowBody.WITHIN.any(func(part: String) -> bool: return String(gi.name).contains(part))
	if needless:
		gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		gi.set_meta("no_sun", true)
	elif gi.has_meta("no_sun"):
		gi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_ON if throws else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		gi.remove_meta("no_sun")


## What looks alike on them is drawn together.
func _join() -> void:
	if card != null:
		return
	_lit.assign(_lit.filter(func(gi: Variant) -> bool: return is_instance_valid(gi)))  # (what hung on a tool that he laid down)
	for one in OneSkin.join(_lit, Quality3D.step < LOD_FULL):
		_lighten(one)
		if not _cube.is_empty() and clock != null:
			SetProbes.put(one, _cube)
			one.set_instance_shader_parameter("indoors", 1.0 if house is SetNode else 0.0)


func _find_lit() -> void:
	_lit.clear()
	for n in ActorRig._walk_tree(_holder):
		if n is MeshInstance3D and not n.is_queued_for_deletion() and not String(n.name).begins_with(FlameShadow.THROWN):
			_lit.append(n)
			_lighten(n)
	_join()
	if not _cube.is_empty() and clock != null:
		_put()


func play(clip: String) -> void:
	body.play_anim(clip)
	if clip == "dine" and body._diner != null and body._diner.air.is_empty() and not _cube.is_empty():
		body._diner.light(_cube)


func step(delta: float) -> void:
	position = place if place != Vector3.INF else Vector3(cell_pos.x - Iso3D.origin.x + 0.5, height, cell_pos.y - Iso3D.origin.y + 0.5)
	_turn(delta)
	_burn()
	var other := card == null and shade.step(Quality3D.step < LOD_FULL)
	if _lod_for != Quality3D.step or other:
		_lod_for = Quality3D.step
		for mi: MeshInstance3D in shade.on.values():
			mi.visible = throws and _lod_for < LOD_FULL
		for gi in _lit:
			if is_instance_valid(gi):
				_lighten(gi)
		_join()
	if clock == null or clock.now.is_empty():
		return
	var tones := _tones()
	if _read_house != house or _read_at == Vector3.INF or _read_at.distance_to(position) > FAR or _changed(tones):
		_goal = light_at(position + Vector3(0.0, CHEST, 0.0), house, tones, clock.now.sun_dir)
		_read_at = position
		_read_tones = tones
		_read_house = house
	if _cube.is_empty():
		_cube = _goal.duplicate()
		_put()
	elif _cube != _goal:
		var t := minf(1.0, delta / GLIDE)
		var near := true
		for f in 6:
			_cube[f] = _cube[f].lerp(_goal[f], t)
			near = near and _cube[f].distance_to(_goal[f]) < 0.002
		if near:
			_cube = _goal.duplicate()
		_put()


## The flame on the torch in the hand: it stands upright whatever the hand does.
func _burn() -> void:
	var at := body.off_hand_end() if burns and not lying else Vector3.INF
	if at == Vector3.INF:
		if _flame != null:
			_flame.visible = false
		return
	if _flame == null:
		_flame = Node3D.new()
		for what: Array in [["flame", FLAME], ["sparks", 1.0]]:
			_flame.add_child(Fx3D.make(what[0], Vector3.ZERO, what[1]))
		add_child(_flame)
	_flame.visible = true
	_flame.global_position = at - Vector3.UP * FLAME * 0.25


## Iso3D.origin has moved.
func shift(by: Vector3) -> void:
	position += by
	if _read_at != Vector3.INF:
		_read_at += by


func _turn(delta: float) -> void:
	if horse != null:
		if body == null and not is_nan(heading):  # (before a wagon: RoadFolk)
			horse.motion.aim(heading)
			horse._stand_pivot()
			_laid = Basis(Vector3.UP, heading).scaled_local(Vector3(0.75, 1.0, 1.7))
			_shadow.basis = _laid
		else:
			horse.set_facing(facing)
		horse.step(delta)
		if body != null:
			Hero3DSprite.seat(body, horse, body._rider_pose)
	elif body != null:
		if _faced != facing or lying != _lay:
			body.set_facing(facing)
			if lying:
				body.rotation.y = 0.0
		if not is_nan(heading) and not lying:
			body.rotation.y = heading
			_laid = Basis(Vector3.UP, heading).scaled_local(Vector3(_spot, 1.0, _spot))
			_shadow.basis = _laid
	if facing != _faced or lying != _lay:
		_faced = facing
		_lay = lying
		_holder.rotation.x = -PI / 2.0 if lying else 0.0
		_lay_shadow()


## Fire A, B, C, sky, sun bounce, sun direct (none of it while a live sun shines).
func _tones() -> Array[Vector3]:
	var fire: Dictionary = house.fire if house != null else {"A": Vector3.ZERO, "B": Vector3.ZERO, "C": Vector3.ZERO}
	if house is SetNode:  # a room with a stored sun of its own
		return [fire.A, fire.B, fire.C, clock.now.sky_in, clock.now.sun_in, clock.now.sun_in]
	var out: Array[Vector3] = [fire.A, fire.B, fire.C, clock.now.sky, clock.now.sun, Vector3.ZERO if clock.live_sun else clock.now.sun]
	return out


func _changed(tones: Array[Vector3]) -> bool:
	for i in 6:
		if tones[i].distance_to(_read_tones[i]) > MUCH * maxf(_read_tones[i].length(), 0.05):
			return true
	return false


## The light arriving at a place from +x, -x, +y, -y, +z, -z.
static func light_at(p: Vector3, in_house: Node3D, tones: Array[Vector3], sun_dir: Vector3) -> Array[Vector3]:
	if in_house != null:
		return in_house.air(p, tones)
	var out: Array[Vector3] = []
	for way: Vector3 in [Vector3.RIGHT, Vector3.LEFT, Vector3.UP, Vector3.DOWN, Vector3.BACK, Vector3.FORWARD]:
		out.append(tones[3] * (0.62 + 0.38 * way.y) + tones[4] * 0.16 + tones[5] * maxf(way.dot(-sun_dir), 0.0))  # (as set_lit does for pieces)
	return out


func _put() -> void:
	if body != null and body._diner != null:
		body._diner.light(_cube)
	for gi in _lit:
		if is_instance_valid(gi):
			SetProbes.put(gi, _cube)
			gi.set_instance_shader_parameter("indoors", 1.0 if house is SetNode else 0.0)
	spot_dark = 2.0 if card != null else (0.75 if house != null else (1.3 if clock.live_sun and throws else (0.9 if clock.live_sun else 0.55)))  # (a card throws no other shadow)
	if _shadow.layers != 0:
		_shadow.set_instance_shader_parameter("dark", spot_dark)


## The spot under the feet is drawn by somebody else from now on, together with all others (ActorLayer): its place and how dark it is are asked of spot().
func give_spot() -> void:
	_shadow.layers = 0


## The spot under the feet as a MultiMesh with custom data has it, added to `out`.
func spot(out: PackedFloat32Array) -> void:
	if not _shadow.visible:
		return
	var t := transform * _shadow.transform
	var b := t.basis
	out.append_array([b.x.x, b.y.x, b.z.x, t.origin.x, b.x.y, b.y.y, b.z.y, t.origin.y, b.x.z, b.y.z, b.z.z, t.origin.z, spot_dark, 0.0, 0.0, 0.0])
