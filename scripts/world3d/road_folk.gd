class_name RoadFolk
extends Node3D
## Who travels the trade roads (S4-06): now and then a trader comes along with the owner's covered wagon, a harnessed horse between its shafts, at its head the trader with the
## halter's rope in the hand, behind it a companion. They come from beyond the picture, keep to the road, make room for the hero or wait for him, and go out of the picture on the
## other side; at night the lantern under the wagon's roof burns. Only to be looked at: nothing in the game knows of them. Part of WaysideLayer; --roadfolk=0 leaves the roads empty.

const SIZE := 1.45  # of the wagon (the owner, 1 January: so large that a horse fits between its shafts)
const HITCH := 1.78  # units from the wagon's middle to the horse's
const FRONT := -0.12  # its axles, from its middle
const BACK := -2.05
const WHEELS := Vector2(0.297, 0.432) * SIZE  # how large: front, back
const LAMP := Vector3(0.36, 1.465, 0.21) * SIZE  # the lantern that hangs at its front
const PACE := 1.22  # units a second
const COMES := 24.0  # units from the hero where they begin ...
const GOES := 34.0  # ... and end
const REACH := 46  # cells round him in which a road is looked for
const LONG := 42.0  # units that a stretch of road must have
const ROOM := 1.75  # units between the hero and the wagon's middle when they pass each other
const WAIT := [25.0, 80.0]  # seconds between one and the next
const DYED := 0.72  # how much of its dye a canopy takes: the rest is the canvas itself, grey from wind and sun
const LEATHER := Vector3(0.17, 0.10, 0.055)

# Its wheels in the model itself: side, height and place along it of the hub, how large.
const HUBS := [[-1.0, 0.4442, -1.4080, 0.4390], [1.0, 0.4259, -1.4146, 0.4242], [-1.0, 0.3040, -0.0855, 0.2944], [1.0, 0.3090, -0.0797, 0.2987]]

static var on := -1
static var _cut: Array[ArrayMesh] = []  # the wagon without its wheels, its wheels

var layer: WaysideLayer
var rest := 6.0  # seconds until somebody may come
var party := {}
var _before := {}  # the looks of the last one
var _rng := RandomNumberGenerator.new()
var _time := 0.0


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--roadfolk=0" in OS.get_cmdline_user_args())
	return on == 1


func setup(of: WaysideLayer) -> void:
	layer = of
	name = "RoadFolk"
	_rng.randomize()


func step(delta: float) -> void:
	if not wanted() or layer.hero == null or delta <= 0.0:
		return
	_time += delta
	if party.is_empty():
		rest -= delta
		if rest <= 0.0:
			rest = 4.0
			var way := way_near(layer.hero.cell)
			if not way.is_empty():
				begin(way, COMES)
		return
	_go(delta)


# --- the way ----------------------------------------------------------------------------------------------------------------

## The longest stretch of trade road round a cell that comes past it, as points in the middle of its cells; empty if there is none to travel.
func way_near(here: Vector2i) -> PackedVector2Array:
	var gen := layer.world.generator
	var there := {}
	for q: Vector3i in gen.roads._net_in(Rect2i(here - Vector2i.ONE * REACH, Vector2i.ONE * REACH * 2)):
		var c := Vector2i(q.x, q.y)
		if not there.has(c) and gen.roads.is_road(c) and gen.tile_at(c) == WorldGenerator.Tile.ROAD:
			there[c] = true
	var nearest := Vector2i.ZERO
	var far := 1 << 30
	for c: Vector2i in there:
		if (c - here).length_squared() < far:
			far = (c - here).length_squared()
			nearest = c
	if there.size() < 20 or far > 15 * 15:
		return PackedVector2Array()
	var a := _last(there, nearest)[0] as Vector2i
	var found := _last(there, a)
	var c: Vector2i = found[0]
	var back: Dictionary = found[1]
	var out := PackedVector2Array()
	while true:
		out.append(Vector2(c) + Vector2(0.5, 0.5))
		if c == a:
			break
		c = back[c]
	for turn in 6:  # (the corners of its cells rounded)
		var was := out.duplicate()
		for i in range(1, out.size() - 1):
			out[i] = (was[i - 1] + was[i] * 2.0 + was[i + 1]) * 0.25
	return out if length_of(out) >= LONG else PackedVector2Array()


## The cell furthest along the road from `from`, and the way back to it.
static func _last(there: Dictionary, from: Vector2i) -> Array:
	var back := {from: from}
	var line: Array[Vector2i] = [from]
	var i := 0
	while i < line.size():
		var c := line[i]
		i += 1
		for d: Vector2i in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1), Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
			if there.has(c + d) and not back.has(c + d):
				back[c + d] = c
				line.append(c + d)
	return [line.back(), back]


static func length_of(way: PackedVector2Array) -> float:
	var out := 0.0
	for i in range(1, way.size()):
		out += way[i].distance_to(way[i - 1])
	return out


## The place so many units along the way, and which way it runs there.
static func along(way: PackedVector2Array, s: float) -> Array:
	for i in range(1, way.size()):
		var l := way[i].distance_to(way[i - 1])
		if s <= l or i == way.size() - 1:
			return [way[i - 1].lerp(way[i], s / maxf(l, 0.001)), (way[i] - way[i - 1]).normalized()]
		s -= l
	return [way[0], Vector2.RIGHT]


# --- who comes --------------------------------------------------------------------------------------------------------------

## They come along `way`, from so far from the hero.
func begin(way: PackedVector2Array, from: float, backwards := _rng.randf() < 0.5) -> bool:
	if backwards:
		way.reverse()
	var me := _hero_at()
	var all := length_of(way)
	var s := -1.0
	var near := 0.0  # where the way comes nearest to him
	var least := INF
	for i in int(all):
		var d := (along(way, i)[0] as Vector2).distance_to(me)
		if d < least:
			least = d
			near = i
	for i in range(int(near), -1, -1):
		if (along(way, i)[0] as Vector2).distance_to(me) >= from:
			s = i
			break
	if s < 5.0:
		return false
	SetLibrary.ask(["models_big", "models_harness"])
	SetLibrary.hold(["models_big", "models_harness"])
	party = {"way": way, "s": s, "all": all, "pace": PACE, "aside": 0.0, "rolled": 0.0, "dice": _rng.randi(), "look": _looks()}
	var start: Vector2 = along(way, s)[0]
	party.rear = along(way, maxf(0.0, s - HITCH + BACK))[0]
	party.at = start
	party.made = 0
	visible = false
	return true


## Its horse's coat and the colour of its canopy, by chance and for the whole way: all coats that horses have, all colours of the market's cloth and the canvas as it is
## painted. Never the coat or the colour of the party before it.
func _looks() -> Dictionary:
	var coats: Array = Horses.data()["coats"].map(func(c: Array) -> String: return c[0])
	var dyes: Array = PieceLayer.DYES.keys()
	coats.erase(_before.get("coat"))
	dyes.erase(_before.get("dye"))
	_before = {"coat": coats[_rng.randi() % coats.size()], "dye": dyes[_rng.randi() % dyes.size()]}
	return _before


## The party is made out of sight, a part in each frame: wagon, horse, trader, companion.
func _make_on() -> void:
	var t := Time.get_ticks_usec()
	match int(party.made):
		0: _make_wagon()
		1: _make_horse()
		2, 3: _make_folk(int(party.made) - 2)
	party.made += 1
	visible = party.made >= 4
	print_verbose("RoadFolk: part %d made in %.1f ms" % [party.made, (Time.get_ticks_usec() - t) / 1000.0])


func _make_wagon() -> void:
	var p := party
	var wagon := PieceLayer.piece("st_wagon_full", Vector3.ZERO)
	wagon.mesh = cut()[0]
	wagon.material_override = PieceLayer.skin("models_big").duplicate()
	var dye: Color = PieceLayer.DYES[p.look.dye]
	if dye.a > 0.0:
		wagon.material_override.set_shader_parameter("canopy", Color(dye, DYED))  # (linear already, like those of the market)
	add_child(wagon)
	p.wagon = wagon
	var wheels := MeshInstance3D.new()
	wheels.name = "Wheels"
	wheels.mesh = cut()[1]
	p.stuff = PieceLayer.skin("models_big").duplicate()
	wheels.material_override = p.stuff
	wagon.add_child(wheels)
	p.dark = MeshInstance3D.new()
	p.dark.mesh = PieceLayer.flat()
	p.dark.material_override = PieceLayer.spot()
	p.dark.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(p.dark)
	p.traces = []
	for i in 2:
		var t := PieceLayer.piece("hn_trace", Vector3.ZERO)
		add_child(t)
		p.traces.append(t)
	p.net = ImmediateMesh.new()
	p.rope = MeshInstance3D.new()
	p.rope.mesh = p.net
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/world3d/fishing_line.gdshader")
	m.set_shader_parameter("tint", LEATHER * 1.6)
	m.set_shader_parameter("breadth", 0.024)
	p.rope.material_override = m
	p.rope.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.rope.custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))
	add_child(p.rope)
	_make_lantern()
	p.folk = []


func _make_horse() -> void:
	var horse := Actor3D.new("own_horse")
	horse.clock = layer.view.clock
	add_child(horse)
	horse.groom({"breed": "destrier", "coat_name": party.look.coat}, false)
	for h: Array in [["hn_collar", "chest"], ["hn_back_pad", "chest"], ["hn_breeching", "pelvis"], ["hn_halter", "head"]]:
		_put_on(horse.horse, h[0], h[1])
	party.horse = horse


func _make_folk(i: int) -> void:
	var p := party
	var who := Actor3D.new("townsfolk")
	who.clock = layer.view.clock
	add_child(who)
	var look := {}
	for k in 8:  # (no desert robes in the green country)
		look = PeopleLook.townsperson(["merchant", "labourer"][i], (int(p.dice) >> (3 + i)) % 2 == 1, int(p.dice) + i + k * 7)
		if not String(look.outfit).contains("desert"):
			break
	who.dress_as(look)
	who.body._anim_player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	Crowd._fine(who, true)  # (only two of them: never the coarse body that Crowd has for the distance)
	p.folk.append(who)


func _make_lantern() -> void:
	var p := party
	p.light = -1
	p.flame = Fx3D.make("flame", Vector3.ZERO, 0.075)
	add_child(p.flame)
	p.halo = ShaderMaterial.new()
	p.halo.shader = preload("res://shaders/world3d/halo.gdshader")
	p.halo.set_shader_parameter("glass", 0.55)
	p.glow = MeshInstance3D.new()
	p.glow.mesh = QuadMesh.new()
	(p.glow.mesh as QuadMesh).size = Vector2.ONE * 2.2
	p.glow.material_override = p.halo
	p.glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	p.glow.rotation_degrees = Iso3D.TILT
	add_child(p.glow)


## The owner's wagon in two: what stays still and what turns. In the model wheels and bed are one skin, grown together where the wheel passes the bed; a wheel is therefore
## made of its free lower half, twice.
static func cut() -> Array[ArrayMesh]:
	if not _cut.is_empty():
		return _cut
	var from := Pieces3D.mesh_of("st_wagon_full")
	var still := SurfaceTool.new()
	var turns := SurfaceTool.new()
	still.begin(Mesh.PRIMITIVE_TRIANGLES)
	turns.begin(Mesh.PRIMITIVE_TRIANGLES)
	for surface in from.get_surface_count():
		var a := from.surface_get_arrays(surface)
		var v: PackedVector3Array = a[Mesh.ARRAY_VERTEX]
		var n: PackedVector3Array = a[Mesh.ARRAY_NORMAL]
		var t: PackedFloat32Array = a[Mesh.ARRAY_TANGENT] if a[Mesh.ARRAY_TANGENT] != null else PackedFloat32Array()
		var c: PackedColorArray = a[Mesh.ARRAY_COLOR] if a[Mesh.ARRAY_COLOR] != null else PackedColorArray()
		var uv: PackedVector2Array = a[Mesh.ARRAY_TEX_UV]
		var uv2: PackedVector2Array = a[Mesh.ARRAY_TEX_UV2] if a[Mesh.ARRAY_TEX_UV2] != null else PackedVector2Array()
		var ix: PackedInt32Array = a[Mesh.ARRAY_INDEX]
		for k in range(0, ix.size(), 3):
			var mine := -1
			var most := 0.0
			var mid := (v[ix[k]] + v[ix[k + 1]] + v[ix[k + 2]]) / 3.0
			for h in 4:
				var inside := 0
				var far := 0.0
				for j in 3:
					var q := v[ix[k + j]]
					var r := Vector2(q.y - float(HUBS[h][1]), q.z - float(HUBS[h][2])).length() / float(HUBS[h][3])
					far = maxf(far, r)
					inside += int(q.x * float(HUBS[h][0]) > 0.44 and r < 1.06)
				if inside == 3 or inside == 2 and far < 1.3 or inside > 0 and far < 0.3:
					mine = h
					most = far
			if mine < 0:
				for j in 3:
					_corner(still, ix[k + j], v, n, t, c, uv, uv2, Basis(), Vector3.ZERO)
			elif mid.y < float(HUBS[mine][1]) + 0.012 and most < 1.06:
				var hub := Vector3(0.0, HUBS[mine][1], HUBS[mine][2])
				for turned in 2:
					for j in 3:
						_corner(turns, ix[k + j], v, n, t, c, uv, uv2, Basis(Vector3.RIGHT, PI * turned), hub)
	_cut = [still.commit(), turns.commit()]
	return _cut


static func _corner(to: SurfaceTool, i: int, v: PackedVector3Array, n: PackedVector3Array, t: PackedFloat32Array, c: PackedColorArray, uv: PackedVector2Array, uv2: PackedVector2Array, b: Basis, hub: Vector3) -> void:
	to.set_normal(b * n[i])
	if not t.is_empty():
		var way := b * Vector3(t[i * 4], t[i * 4 + 1], t[i * 4 + 2])
		to.set_tangent(Plane(way.x, way.y, way.z, t[i * 4 + 3]))
	if not c.is_empty():
		to.set_color(c[i])
	if not uv2.is_empty():
		to.set_uv2(uv2[i])
	to.set_uv(uv[i])
	to.add_vertex(hub + b * (v[i] - hub))


## A piece of the harness, on the bone that carries it.
static func _put_on(horse: Horse3D, id: String, bone: String) -> void:
	var at := BoneAttachment3D.new()
	at.name = id
	horse._skeleton.add_child(at)
	at.bone_name = bone
	var it := PieceLayer.piece(id, Vector3.ZERO)
	it.transform = horse._skeleton.get_bone_global_rest(horse._skeleton.find_bone(bone)).affine_inverse() * horse._skeleton_place().affine_inverse()
	at.add_child(it)


func end() -> void:
	if int(party.get("light", -1)) >= 0:
		layer.view.grid.remove(party.light)
	for n in get_children():
		n.queue_free()
	party = {}
	rest = _rng.randf_range(WAIT[0], WAIT[1]) * (1.0 if not layer.view.clock.now.get("lamps", 0.0) > 0.5 else 2.0)


# --- under way --------------------------------------------------------------------------------------------------------------

func _hero_at() -> Vector2:
	var p := layer.view.place_of(layer.hero)
	return Vector2(p.x, p.z) + Vector2(Iso3D.origin)


func _go(delta: float) -> void:
	var p := party
	if p.made < 4:
		_make_on()
		return
	var me := _hero_at()
	var on_way := along(p.way, p.s)
	var fore: Vector2 = on_way[1]
	# The hero in the way: they go round him as far as the road allows, or stand until he has gone.
	var to := me - (p.at as Vector2)
	var ahead := to.dot(fore)
	var beside := (me - (on_way[0] as Vector2)).dot(Vector2(-fore.y, fore.x))  # + = on their right
	var stops := false
	var aside := 0.28
	if ahead > -5.0 and ahead < 9.0 and absf(beside) < ROOM + 1.0:
		var free := beside - ROOM if beside > 0.0 else beside + ROOM
		if absf(free) > 1.0 or absf(free) > 0.0 and signf(free) == signf(beside):
			free = clampf(free, -1.0, 1.0)
		aside = minf(free, 0.28) if beside > 0.0 else maxf(free, 0.28)
		stops = ahead > 0.3 and ahead < 3.4 and absf(beside - float(p.aside)) < ROOM - 0.55
	elif p.s >= p.all - 1.0:
		stops = true
	p.aside = move_toward(float(p.aside), aside, delta * 0.45 * (0.0 if float(p.pace) < 0.2 else 1.0))
	p.pace = move_toward(float(p.pace), 0.0 if stops else PACE, delta * (1.6 if stops else 0.8))
	p.s = minf(p.s + float(p.pace) * delta, p.all)
	on_way = along(p.way, p.s)
	fore = on_way[1]
	p.at = (p.at as Vector2).lerp((on_way[0] as Vector2) + Vector2(-fore.y, fore.x) * float(p.aside), 1.0 - exp(-delta * 6.0))
	# The wagon is drawn: its back axle follows wherever the horse goes.
	var line := ((p.at as Vector2) - (p.rear as Vector2)).normalized()
	var was: Vector2 = p.rear
	p.rear = (p.at as Vector2) - line * (HITCH - BACK)
	p.rolled = float(p.rolled) + ((p.rear as Vector2) - was).dot(line)
	_stand(line, delta)
	if (p.at as Vector2).distance_to(me) > GOES and ahead < 0.0 or p.at.distance_to(me) > GOES * 2.0:
		end()


func _up(c: Vector2) -> float:
	return layer.view.land_at(c)


func _place(c: Vector2) -> Vector3:
	return Vector3(c.x - Iso3D.origin.x, _up(c), c.y - Iso3D.origin.y)


func _stand(line: Vector2, delta: float) -> void:
	var p := party
	var right := Vector2(-line.y, line.x)
	var mid := (p.rear as Vector2) - line * BACK
	var yaw := atan2(line.x, line.y)
	var goes := float(p.pace) > 0.12
	# The wagon on its four wheels.
	var f := mid + line * FRONT
	var fl := _up(f - right * 0.9)
	var fr := _up(f + right * 0.9)
	var bl := _up((p.rear as Vector2) - right * 0.9)
	var br := _up((p.rear as Vector2) + right * 0.9)
	var z := Vector3(line.x * (FRONT - BACK), (fl + fr - bl - br) * 0.5, line.y * (FRONT - BACK)).normalized()
	var x := Vector3(-right.x * 1.8, (fl + bl - fr - br) * 0.5, -right.y * 1.8).normalized()
	var jolt := (sin(float(p.rolled) * 5.1) * 0.006 + sin(float(p.rolled) * 8.7 + 1.0) * 0.004) * float(p.pace) / PACE
	x = (x + Vector3.UP * jolt).normalized()
	var b := Basis(x, z.cross(x).normalized(), z).orthonormalized()
	var back := Vector3(p.rear.x - Iso3D.origin.x, (bl + br) * 0.5, p.rear.y - Iso3D.origin.y)
	var at := back - z * BACK
	p.wagon.transform = Transform3D(b.scaled_local(Vector3.ONE * SIZE), at)
	p.stuff.set_shader_parameter("wagon", Vector3(fposmod(float(p.rolled) / WHEELS.x, TAU), fposmod(float(p.rolled) / WHEELS.y, TAU), -1.0))
	p.dark.transform = Transform3D(b.scaled_local(Vector3(2.9, 1.0, 4.6)), at + z * (-1.05) + b.y * PieceLayer.LIFT)
	# The horse.
	var h: Actor3D = p.horse
	h.heading = yaw
	h.place = _place(p.at)
	h.horse.motion._aimed = true
	h.horse.motion.yaw = yaw
	h.horse.motion.target = yaw
	h.horse.play("walk" if goes else "stand")
	h.horse._anim.speed_scale = clampf(float(p.pace) / 0.52, 0.5, 2.4) if goes else 1.0
	h.step(delta)
	if not p.has("lift"):  # the shafts rise to the loops that hang from the pad on its back
		var loop: Vector3 = h._holder.transform * h.horse.carried("chest", Vector3(0.335, 1.05, 0.36))
		p.lift = (loop.y / SIZE - 0.33) / ((HITCH + loop.rotated(Vector3.UP, -yaw).z) / SIZE - 0.45)
		(p.wagon.material_override as ShaderMaterial).set_shader_parameter("wagon", Vector3(0.0, 0.0, p.lift))
		print_verbose("RoadFolk: shafts ", p.lift, " loop ", loop)
	# The straps by which it pulls.
	for i in 2:
		var s := 1.0 if i == 0 else -1.0
		var from := h.transform * (h._holder.transform * h.horse.carried("chest", Vector3(s * 0.315, 1.24, 0.845)))
		var end_: Vector3 = p.wagon.transform * Vector3(s * 0.285, 0.50, 0.52)
		var way := end_ - from
		var t := -way.normalized()  # (the piece runs from nought to +z ... and is drawn out to its length)
		var side := Vector3.UP.cross(-t).normalized() * s
		p.traces[i].transform = Transform3D(Basis(side, (-t).cross(side), -t) * Basis.from_scale(Vector3(1, 1, way.length())), from)
	# The people.
	var places := [(p.at as Vector2) + line * 0.95 - right * 0.95, (p.rear as Vector2) - line * 1.55 + right * (0.5 if int(p.dice) % 2 == 0 else -0.5)]
	for i in 2:
		var a: Actor3D = p.folk[i]
		if not p.has("feet"):
			p.feet = places.duplicate()
		var old: Vector2 = p.feet[i]
		p.feet[i] = old.lerp(places[i], 1.0 - exp(-delta * 3.0))
		a.place = _place(p.feet[i])
		a.heading = lerp_angle(a.heading, yaw, 1.0 - exp(-delta * 4.0)) if not is_nan(a.heading) else yaw
		a.play("walk" if goes else "stance")
		a.body._anim_player.speed_scale = clampf(float(p.pace) / ActorLayer.WALK, 0.4, 1.4) if goes else 1.0
		a.body._anim_player.advance(delta)
		Crowd._fine(a, true)
		a.step(delta)
	_rope()
	_burn()


## The rope from the halter into the trader's hand.
func _rope() -> void:
	var p := party
	var h: Actor3D = p.horse
	var who: Actor3D = p.folk[0]
	var from: Vector3 = h.transform * (h._holder.transform * h.horse.carried("head", Vector3(0.0, 1.50, 1.445)))
	var sk: Skeleton3D = who.body._skeleton
	var hand := who.body._find_bone("mixamorig_RightHand")
	p.net.clear_surfaces()
	if hand < 0:
		return
	var to := global_transform.affine_inverse() * (sk.global_transform * sk.get_bone_global_pose(hand).origin)
	p.rope.position = Vector3.ZERO
	p.net.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	var far := from.distance_to(to)
	for i in 15:
		var u := i / 14.0
		var q := from.lerp(to, u) - Vector3.UP * 4.0 * u * (1.0 - u) * 0.14 * far
		var n := from.lerp(to, u + 0.03) - Vector3.UP * 4.0 * (u + 0.03) * (0.97 - u) * 0.14 * far
		for s in [-1.0, 1.0]:
			p.net.surface_set_normal((n - q).normalized())
			p.net.surface_set_uv(Vector2(u, s))
			p.net.surface_add_vertex(q)
	p.net.surface_end()


func _burn() -> void:
	var p := party
	var lit := LampKeeper.at_night(float(layer.view.clock.now.get("lamps", 0.0))) * FireLight.calm(_time, 5.0, 0.04)
	var glass: Vector3 = p.wagon.transform * (LAMP / SIZE)
	Fx3D.shine(p.flame, lit)
	p.flame.position = glass - Vector3.UP * 0.10 + PieceLayer.SEEN * 0.14
	p.glow.visible = lit > 0.02
	p.glow.position = glass + PieceLayer.SEEN * 0.4
	p.halo.set_shader_parameter("power", lit)
	p.flame.global_rotation_degrees = Fx3D.FACE
	if lit <= 0.02:
		if int(p.light) >= 0:
			layer.view.grid.remove(p.light)
			p.light = -1
		return
	var tint := Color(1.0, 0.70, 0.36).srgb_to_linear() * 1.9
	if int(p.light) < 0:
		p.light = layer.view.grid.add(Vector2(glass.x, glass.z), tint, 6.5, 2.1, 2.2)
	layer.view.grid.move(p.light, Vector2(glass.x, glass.z))
	layer.view.grid.tint(p.light, tint * lit)


## Iso3D.origin has moved.
func shift(by: Vector3) -> void:
	for n: Node3D in get_children():
		if n is Actor3D:
			(n as Actor3D).shift(by)
		else:
			n.position += by
