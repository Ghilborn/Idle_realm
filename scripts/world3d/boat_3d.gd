class_name Boat3D
extends WorldLayer3D
## The hero's boat (S5-09): the harbour's own sailing boat (ha_cog, that lies at its berth until he takes it out), seen sailing in 3D wherever the game's voyage has it (Sailing,
## Boat). The game moves it from cell to cell and knows two ways to lie; here it runs in curves, heels when it turns, and rides the swell. He rows it out of the harbour with two
## long oars, lays them in on open water and takes the tiller, stands at the rail to fish, and rows it in again. At dusk he lights the owner's lantern on its staff at the stern.
## Its whole hull stirs the water (boat_wake_sim.gdshader): a bow wave, foam along its strakes, a wake that closes slowly behind it. --boat3d=0 switches all of it off.
## Lengths along the boat: x to the bow, z to starboard, nought at its middle on the keel.

const DEEP := 0.44  # units that it lies in the water (Pier3D.HARBOUR_BOATS)
const DECK := 0.84
const HATCH := 1.025
const ROWS_AT := Vector3(-1.32, HATCH, 0.0)
const STEERS_AT := Vector3(-2.42, DECK, 0.46)
const FISHES_AT := Vector3(-1.06, DECK, 0.80)  # starboard; the other side mirrored
const TILLER := Vector3(-2.64, 1.97, 0.02)
const PIN := Vector3(-1.02, 1.335, 1.265)  # where the block with the oar's pins stands on the rail
const PIVOT := 0.135  # the oar over that block
const IN := 1.12  # from the pivot to his hand along the oar
const REACH := 2.15  # and to the middle of the blade's end
const LAID := [Vector3(-0.35, DECK + 0.045, 0.93), Vector3(-0.35, DECK + 0.045, -0.93)]
const STAFF := Vector3(-3.42, 2.06, -0.50)
const LANTERN := Vector3(-3.55, 3.30, -0.50)  # its foot
const GLASS := Vector3(-3.70, 3.57, -0.50)
const GOODS := Pier3D.ON_DECK

const ROWS := 7  # cells of the way that he rows, from where no pier is in the way of the oars
const CLEAR := 3  # cells that an oar needs beside the boat
const TURN := 0.85  # radians a second at most
const LAG := 2.6  # units that it may be away from where the game has it
const STROKE := 2.7  # seconds
const HALF := Vector2(3.72, 1.30)

const SIDE := 288  # texels of the water's field to a side
const TEXEL := 0.10  # units
const SPEED := 0.80  # units a second that a wave runs
const CALM := 9.0  # seconds after it lies still

static var on := -1
static var aboard: Boat3D  # while the hero is on it

var boat: Node3D
var at := Vector2.ZERO  # its middle, in cells
var yaw := 0.0
var moved := Vector3.ZERO  # how far he stands from where the game has him
var rowing := 1.0  # 1 at the oars, 0 at sea

var _trip: Dictionary
var _turns := 0.0  # radians a second
var _pace := 0.0  # units a second through the water
var _heel := 0.0
var _t := 0.0
var _beat := 0.0  # of the stroke, 0 to 1
var _oars: Array[Node3D] = []
var _tips: Array[Vector2] = [Vector2.INF, Vector2.INF]
var _pose: BoatPose
var _seat := Vector3.ZERO  # where he stands, on the boat
var _free := 0  # the first cell of the way where it is clear of the pier
var _from := Vector3.INF  # the plank he comes from
var _walks := 0.0
var _light := -1
var _halo: ShaderMaterial
var _flame: Node3D
var _under: MeshInstance3D
var _glow: MeshInstance3D
var _pier: Pier3D
var _berth := -1

var _fields: Array[SubViewport] = []
var _stuff: Array[ShaderMaterial] = []
var _first := 0
var _corner := Vector2.ZERO
var _which := 0
var _busy := 0.0
var _shown := 0.0
var _water: Water3D


static func wanted() -> bool:
	if on < 0:
		on = int(World3DView.wanted() and not "--boat3d=0" in OS.get_cmdline_user_args())
	return on == 1


## Does the hull stir the water now? (Then the small field round his feet rests: WakeLayer.)
static func stirs() -> bool:
	return aboard != null and is_instance_valid(aboard) and aboard._busy > 0.0


## What he has in his hands aboard: nothing at the oars and the tiller, his rod at the rail.
static func holds(he: Hero) -> String:
	return "none" if aboard != null and he.voyage != null and he.voyage.phase != Sailing.Phase.FISH else he._held_tool


static func way_of(turned: float) -> Vector2:  # the way the bow points, on the ground
	return Vector2(cos(turned), -sin(turned))


static func yaw_to(way: Vector2) -> float:
	return atan2(-way.y, way.x)


func _exit_tree() -> void:
	if aboard == self:
		aboard = null


func step(delta: float) -> void:
	if not wanted():
		return
	var v := hero.voyage
	if v == null or v.boat == null or not is_instance_valid(v.boat):
		if boat != null:
			_leave()
		_still(delta)
		return
	if boat == null or not is_same(v.trip, _trip):
		_board(v)
	v.boat.visible = false  # (its flat picture)
	if delta > 0.0:
		_t += delta
		_sail(v, delta)
	_lie()
	_row(v, delta)
	_burn(v)
	_stir(delta)


# --- the boat itself -----------------------------------------------------------------------------------------------------

func _cells_of(px: Vector2) -> Vector2:
	var p := Iso3D.from_px(px, view.zero)
	return Vector2(p.x, p.z) + Vector2(Iso3D.origin)


func _board(v: Sailing) -> void:
	if boat != null:
		_leave()
	aboard = self
	_trip = v.trip
	SetLibrary.ask(["models_dock", "models_boat"])
	SetLibrary.hold(["models_dock", "models_boat"])
	_make()
	at = _cells_of(v.boat.position)
	_find_berth(v)
	yaw = _pier._boats[_berth].rotation.y if _pier != null else yaw_to(Vector2(1, 0) if String(v.trip.axis) == "u" else Vector2(0, 1))
	if _pier != null:
		_pier.cast_off(_berth, true)
	_from = Vector3.INF
	_seat = STEERS_AT
	rowing = 0.0
	_free = 0
	for i in (_trip.path as Array).size():
		for y in range(-CLEAR, CLEAR + 1):
			for x in range(-CLEAR, CLEAR + 1):
				if world.generator.is_deck(_trip.path[i] + Vector2i(x, y)):
					_free = i + 1
	_turns = 0.0
	_pace = 0.0
	if v.phase == Sailing.Phase.BOARD:
		_from = view.place_of(hero)
	else:  # (a save from the middle of a trip)
		rowing = 1.0 if _rows(v) else 0.0
		_seat = _station(v)
		if v._heading != Vector2.ZERO:
			yaw = yaw_to(Vector2(Iso3D.across(v._heading).x, Iso3D.across(v._heading).z))


func _find_berth(v: Sailing) -> void:
	_pier = null
	_berth = -1
	for p: Node in get_tree().get_nodes_in_group("piers_3d"):
		var i: int = (p as Pier3D).berth_of(v.trip.rect)
		if i >= 0:
			_pier = p
			_berth = i


func _leave() -> void:
	if _pier != null and is_instance_valid(_pier):
		_pier.cast_off(_berth, false, yaw)
	if _light >= 0:
		view.grid.remove(_light)
		_light = -1
	for l: Node in view.layers:
		if l is ActorLayer and (l as ActorLayer).bodies.has(hero):
			((l as ActorLayer).bodies[hero] as Actor3D).heading = NAN
	if is_instance_valid(_pose):
		_pose.queue_free()
	_pose = null
	for n: Node in [boat, _under, _glow]:
		n.queue_free()
	boat = null
	aboard = null
	_oars.clear()
	_trip = {}


func _make() -> void:
	boat = Node3D.new()
	boat.name = "Boat"
	add_child(boat)
	var hull := PieceLayer.piece("ha_cog", Vector3.ZERO)
	var sail: ShaderMaterial = PieceLayer.skin("models_dock").duplicate()
	sail.set_shader_parameter("sail", 1.0)
	hull.material_override = sail
	boat.add_child(hull)
	for g: Array in GOODS:
		boat.add_child(PieceLayer.piece(g[0], Vector3(g[1], DECK, g[2]), g[3], g[4]))
	# What belongs to him, in one mesh: the pins on the rails, the staff with its lantern.
	var st := SurfaceTool.new()
	st.append_from(Pieces3D.mesh_of("bt_oar_pins"), 0, Transform3D(Basis(Vector3.UP, 0.10), PIN))
	st.append_from(Pieces3D.mesh_of("bt_oar_pins"), 0, Transform3D(Basis(Vector3.UP, -0.10), PIN * Vector3(1, 1, -1)))
	st.append_from(Pieces3D.mesh_of("bt_stern_staff"), 0, Transform3D(Basis(), STAFF))
	st.append_from(Pieces3D.mesh_of("bt_lantern"), 0, Transform3D(Basis(Vector3.UP, -PI * 0.5), LANTERN))
	st.append_from(Pieces3D.mesh_of("bt_stern_rim"), 0, Transform3D(Basis(), Vector3(-3.6975, 0, 0)))
	var gear := MeshInstance3D.new()
	gear.name = "Gear"
	gear.mesh = st.commit()
	gear.material_override = PieceLayer.skin("models_boat")
	boat.add_child(gear)
	for i in 2:
		var oar := PieceLayer.piece("bt_sweep_oar", Vector3.ZERO)
		boat.add_child(oar)
		_oars.append(oar)
	# The light of the lantern: its flame, the shine in the air, the pool on deck and water (LightGrid).
	_flame = Fx3D.make("flame", GLASS + Vector3(0, -0.10, 0), 0.055)
	boat.add_child(_flame)
	PieceLayer._spots()
	_halo = ShaderMaterial.new()
	_halo.shader = preload("res://shaders/world3d/halo.gdshader")
	_halo.set_shader_parameter("glass", 0.55)
	_glow = MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2.ONE * 3.0
	_glow.mesh = q
	_glow.material_override = _halo
	_glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_glow.rotation_degrees = Iso3D.TILT
	add_child(_glow)
	# The dark water under it.
	_under = MeshInstance3D.new()
	_under.mesh = PieceLayer.flat()
	var dark: ShaderMaterial = PieceLayer.spot().duplicate()
	dark.render_priority = 1
	_under.material_override = dark
	_under.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(_under)
	_tips = [Vector2.INF, Vector2.INF]


func _rows(v: Sailing) -> bool:
	var i := -1  # so many cells from its berth
	if v.phase == Sailing.Phase.OUT:
		i = v._ri
	elif v.phase == Sailing.Phase.BACK:
		i = v._route.size() - v._ri
	return i >= _free and i < _free + ROWS


## The place on its way some units ahead of where the game has it.
func _ahead(v: Sailing, far: float) -> Vector2:
	var p := _cells_of(v.boat.position)
	for i in range(v._ri, v._route.size()):
		var n := Vector2(v._route[i]) + Vector2(0.5, 0.5)
		var d := p.distance_to(n)
		if d >= far:
			return p.move_toward(n, far)
		far -= d
		p = n
	return p


func _sail(v: Sailing, delta: float) -> void:
	var goal := _cells_of(v.boat.position)
	if at.distance_to(goal) > 12.0:
		at = goal
	var under_way := v.phase == Sailing.Phase.OUT or v.phase == Sailing.Phase.BACK
	var want := yaw
	if under_way:
		var to := _ahead(v, 2.4) - at
		want = yaw_to(to) if to.length() > 0.3 else yaw
	else:  # as it lies along its axis: the bow to whichever end is nearer
		var along := Vector2(1, 0) if v.boat.axis == "u" else Vector2(0, 1)
		want = yaw_to(along if along.dot(way_of(yaw)) >= 0.0 else -along)
		if v.phase == Sailing.Phase.FISH:
			want += 0.035 * sin(_t * 0.23)
		elif v.phase == Sailing.Phase.BOARD and not v.trip.path.is_empty():
			want = yaw  # (clear of the pier first)
	var off := wrapf(want - yaw, -PI, PI)
	var goes := clampf(off * 1.3, -TURN, TURN)
	_turns = lerpf(_turns, goes, 1.0 - exp(-delta * 2.2))
	yaw = wrapf(yaw + _turns * delta, -PI, PI)
	var fore := way_of(yaw)
	var gap := (goal - at).dot(fore)
	var fast := 0.0
	if under_way:
		fast = clampf(Sailing.num("speed_px", 55.0) / 36.0 + gap * 0.7, 0.0, 2.3) * clampf(cos(off) * 1.15, 0.05, 1.0)
	else:
		fast = clampf(gap * 1.2, -0.8, 1.2)
	_pace = lerpf(_pace, fast, 1.0 - exp(-delta * 1.5))
	var was := at
	at += fore * _pace * delta
	at = at.lerp(goal, 1.0 - exp(-delta * (0.30 if under_way else 2.2)))
	at = goal + (at - goal).limit_length(LAG)
	if not under_way:
		_pace = lerpf(_pace, (at - was).dot(fore) / maxf(delta, 0.001), 0.3)
	_heel = lerpf(_heel, _turns * _pace * 0.045 + (1.0 - rowing) * 0.028, 1.0 - exp(-delta * 1.6))
	if absf(off) > 1.1 and under_way:  # he takes an oar to bring it round
		rowing = move_toward(rowing, 1.0, delta / 1.1)
	else:
		rowing = move_toward(rowing, 1.0 if _rows(v) else 0.0, delta / 1.7)


func _lie() -> void:
	var up := Pier3D.water() - DEEP + sin(_t * 0.95) * 0.030 + sin(_t * 0.61 + 1.0) * 0.022
	var surge := sin(_beat * TAU) * 0.008 * rowing
	var b := Basis(Vector3.UP, yaw) * Basis(Vector3.BACK, sin(_t * 0.83 + 0.6) * 0.014 + surge + _pace * 0.006) * Basis(Vector3.RIGHT, sin(_t * 0.72) * 0.018 + _heel)
	boat.transform = Transform3D(b, Vector3(at.x - Iso3D.origin.x, up, at.y - Iso3D.origin.y))
	_under.transform = Transform3D(Basis(Vector3.UP, yaw) * Basis.from_scale(Vector3(HALF.x * 2.55, 1.0, HALF.y * 3.3)), Vector3(at.x - Iso3D.origin.x + 0.16, Pier3D.water() + 0.008, at.y - Iso3D.origin.y - 0.10))


# --- what he does on it --------------------------------------------------------------------------------------------------

func _station(v: Sailing) -> Vector3:
	if v.phase == Sailing.Phase.FISH:
		var node := Vector2(v.trip.node as Vector2i) + Vector2(0.5, 0.5) - at
		var right := Vector2(-way_of(yaw).y, way_of(yaw).x)
		return FISHES_AT * Vector3(1, 1, 1.0 if node.dot(right) > 0.0 else -1.0)
	return STEERS_AT.lerp(ROWS_AT, smoothstep(0.0, 1.0, rowing))


## The oars: in the water one after the other stroke, or laid in along the rails.
func _row(v: Sailing, delta: float) -> void:
	var works := smoothstep(0.55, 1.0, rowing) * (1.0 if v.phase != Sailing.Phase.FISH else 0.0)
	var hard := clampf(absf(_pace) / 1.4 + absf(_turns) * 0.9, 0.25, 1.0) if v.phase != Sailing.Phase.BOARD else 0.25
	_beat = fposmod(_beat + delta / STROKE * lerpf(0.55, 1.0, hard), 1.0)
	for i in 2:
		var s := 1.0 if i == 0 else -1.0
		var turn := clampf(_turns * s * 1.5, -1.0, 1.0)  # (to port the starboard oar pushes, the other backs)
		var beat := _beat
		var swing := -cos(beat * TAU) * 0.29 * hard * (1.0 if turn > -0.6 else -0.7)  # + = his hands are forward, the blade aft
		var dip := smoothstep(-0.25, 0.35, sin(beat * TAU))  # in the water while they go forward
		var pin := Vector3(PIN.x, PIN.y + PIVOT, PIN.z * s)
		var down := lerpf(0.34, 0.565, dip)
		var out := Vector3(-sin(swing) * cos(down), -sin(down), cos(swing) * cos(down) * s)
		var oar := Transform3D(_oar_basis(out, dip), pin)
		var laid := Transform3D(Basis(Vector3.UP, 0.02 * s) * Basis(Vector3.RIGHT, 0.12), LAID[i])
		var k := smoothstep(0.0, 1.0, clampf(rowing * 1.6 - 0.35, 0.0, 1.0)) if v.phase != Sailing.Phase.FISH else 0.0
		_oars[i].transform = laid.interpolate_with(oar, k) if k < 1.0 else oar
		_oars[i].position.y += 0.55 * sin(k * PI)
		if _pose != null:
			var side := "Right" if i == 0 else "Left"
			_pose.grips[side] = boat.transform * (_oars[i].transform * Vector3(-IN, 0.0, 0.0))
			_pose.along[side] = (boat.transform.basis * _oars[i].transform.basis.x).normalized()
		_blade(i, boat.transform * (_oars[i].transform * Vector3(REACH - 0.35, 0.0, 0.0)), dip * works, delta)
	if _pose != null:
		_pose.row = works
		_pose.rocks = -cos(_beat * TAU) * hard
		_pose.steer = clampf(1.0 - rowing * 2.2, 0.0, 1.0) * (1.0 if v.phase != Sailing.Phase.FISH else 0.0) * smoothstep(0.35, 0.05, _seat.distance_to(STEERS_AT))
		_pose.tiller = boat.transform * (TILLER + Vector3(0.0, 0.0, clampf(_turns * 0.45, -0.25, 0.25)))


static func _oar_basis(out: Vector3, dip: float) -> Basis:
	var x := out.normalized()
	var z := x.cross(Vector3.UP).normalized()
	return Basis(x, z.cross(x), z) * Basis(Vector3.RIGHT, lerpf(0.25, 1.45, dip))  # (the blade stands up in the water and lies flat over it)


## Where he stands: asked by ActorLayer for his body, after the boat has moved... `p`: where the game has him.
func seat(a: Actor3D, p: Vector3, delta: float) -> Vector3:
	var v := hero.voyage
	if boat == null or v == null or a.body == null or a.body._skeleton == null:
		moved = Vector3.ZERO
		return p
	if _pose == null or not is_instance_valid(_pose) or _pose.get_parent() != a.body._skeleton:
		_pose = BoatPose.new()
		a.body._skeleton.add_child(_pose)
	var goal := _station(v)
	var was := _seat
	if v.phase == Sailing.Phase.FISH or _seat.distance_to(goal) > 0.9:
		_seat = _seat.move_toward(goal, delta * 1.25)
	else:
		_seat = goal
	var aft := -_seat.x
	var on_hatch := smoothstep(2.18, 1.98, aft) * smoothstep(0.66, 0.50, absf(_seat.z)) * smoothstep(0.75, 0.92, aft)
	_seat.y = lerpf(DECK, HATCH, on_hatch)
	var here := boat.transform * _seat
	var heads := yaw + PI * 0.5
	_walks = lerpf(_walks, _seat.distance_to(was) / maxf(delta, 0.001), 0.3)
	var goes := (_seat - was) * Vector3(1, 0, 1)
	var clip := ""
	if v.phase == Sailing.Phase.BOARD or v.phase == Sailing.Phase.LAND:
		var k := clampf(v._phase_t / maxf(0.01, Sailing.num("board_seconds", 1.4)), 0.0, 1.0)
		if v.phase == Sailing.Phase.LAND:
			k = 1.0 - k
		var plank := view.floor_place(v.landing) + Vector3.UP * Iso3D.up_of_px(DockView.DECK_PX) if _from == Vector3.INF or v.phase == Sailing.Phase.LAND else _from
		var e := smoothstep(0.0, 1.0, k)
		var way := (here - plank) * (1.0 if v.phase == Sailing.Phase.BOARD else -1.0)
		here = plank.lerp(here, e) + Vector3.UP * (0.42 * sin(e * PI))
		if k > 0.03 and k < 0.97:
			heads = atan2(way.x, way.z)
			clip = "walk"
	elif v.phase == Sailing.Phase.FISH:
		var to := Vector2(v.trip.node as Vector2i) + Vector2(0.5, 0.5) - Vector2(here.x, here.z) - Vector2(Iso3D.origin)
		heads = atan2(to.x, to.y)
		if _seat.distance_to(goal) > 0.05:
			clip = "walk"
	elif goes.length() > delta * 0.3:
		var way := boat.transform.basis * goes
		heads = atan2(way.x, way.z)
		clip = "walk"
	a.heading = lerp_angle(a.heading, heads, 1.0 - exp(-delta * 9.0)) if not is_nan(a.heading) else heads
	if clip != "":
		a.play(clip)
	elif v.phase != Sailing.Phase.FISH:
		a.play("stance")
	if clip != "" :
		_pose.row = 0.0
		_pose.steer = 0.0
	for side: String in ["Left", "Right"]:
		var o := -1.0 if side == "Left" else 1.0
		var stand := Vector3(0.20 if side == "Left" else -0.20, 0.0, o * 0.17) if _pose.row > 0.0 else Vector3(0.10 if side == "Left" else -0.12, 0.0, o * 0.16)
		_pose.soles[side] = boat.transform * (_seat + stand)
	moved = here - p
	return here


func lean() -> Vector3:
	return boat.transform.basis.y if boat != null else Vector3.UP


# --- its light -----------------------------------------------------------------------------------------------------------

func _burn(_v: Sailing) -> void:
	var lamps := LampKeeper.at_night(float(view.clock.now.get("lamps", 0.0)))
	var glass := boat.transform * GLASS
	var lit := lamps * FireLight.calm(_t, 3.0, 0.04)
	Fx3D.shine(_flame, lit)
	_flame.global_rotation_degrees = Fx3D.FACE
	_glow.visible = lit > 0.02
	_glow.position = glass + PieceLayer.SEEN * 0.4
	_halo.set_shader_parameter("power", lit)
	if lit <= 0.02:
		if _light >= 0:
			view.grid.remove(_light)
			_light = -1
		return
	var tint := Color(1.0, 0.72, 0.38).srgb_to_linear() * 2.1
	if _light < 0:
		_light = view.grid.add(Vector2(glass.x, glass.z), tint, 7.5, 2.1, 3.0)
	view.grid.move(_light, Vector2(glass.x, glass.z))
	view.grid.tint(_light, tint * lit)


# --- the water -----------------------------------------------------------------------------------------------------------

func setup(the_view: World3DView) -> void:
	super(the_view)
	if not wanted():
		return
	for i in 2:
		var v := SubViewport.new()
		v.size = Vector2i(SIDE, SIDE)
		v.disable_3d = true
		v.use_hdr_2d = true
		v.transparent_bg = true
		v.render_target_clear_mode = SubViewport.CLEAR_MODE_NEVER
		v.render_target_update_mode = SubViewport.UPDATE_DISABLED
		var r := ColorRect.new()
		r.size = Vector2(SIDE, SIDE)
		var m := ShaderMaterial.new()
		m.shader = preload("res://shaders/world3d/boat_wake_sim.gdshader")
		r.material = m
		v.add_child(r)
		add_child(v)
		_fields.append(v)
		_stuff.append(m)
	for i in 2:
		_stuff[i].set_shader_parameter("before", _fields[1 - i].get_texture())
		_stuff[i].set_shader_parameter("texel", TEXEL)


var _strokes: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO]
var _strikes: Array[Vector2] = [Vector2.ZERO, Vector2.ZERO]
var _in: Array[bool] = [false, false]


func _blade(i: int, tip: Vector3, dip: float, delta: float) -> void:
	var p := Vector2(tip.x, tip.z) + Vector2(Iso3D.origin)
	var wet := dip > 0.4 and tip.y < Pier3D.water() + 0.12
	var go := (p - _tips[i]) / delta if _tips[i] != Vector2.INF and delta > 0.0 and p.distance_to(_tips[i]) < 1.0 else Vector2.ZERO
	_tips[i] = p
	_strokes[i] = Vector4(p.x, p.y, 0.0, 0.0)
	_strikes[i] = Vector2.ZERO
	if i == 0 and not Fishing3D.stir.is_empty():  # (the oars are laid in: his float)
		_strokes[i] = Fishing3D.stir[0]
		_strikes[i] = Vector2(Fishing3D.stir[1].y, Fishing3D.stir[1].z)
		_in[i] = false
		return
	if wet:
		var push := go.limit_length(3.0) * delta * 0.45
		_strokes[i] = Vector4(p.x, p.y, push.x, push.y)
		_strikes[i] = Vector2(clampf(go.length() * 0.6, 0.0, 1.2) * delta * 2.0, 0.0 if _in[i] else -0.05)
		if not _in[i]:
			_strikes[i].x += 0.60
	_in[i] = wet


func _still(delta: float) -> void:
	if _busy > 0.0 and _shown > 0.0 and delta > 0.0:
		_busy -= delta
		_shown = move_toward(_shown, 0.0, delta * 0.3)
		_pace = 0.0
		if _shown <= 0.0:
			_busy = 0.0
		_field(delta, false)


func _stir(delta: float) -> void:
	if delta <= 0.0:
		return
	if _busy <= 0.0:
		_first = 2
		_corner = at - Vector2.ONE * SIDE * TEXEL * 0.5
	_busy = CALM
	_shown = move_toward(_shown, 1.0, delta * 0.5)
	_field(delta, true)


func _field(delta: float, there: bool) -> void:
	if _water == null:
		for l in view.layers:
			if l is Water3D:
				_water = l
	var off := (at + way_of(yaw) * -3.0 - Vector2.ONE * SIDE * TEXEL * 0.5 - _corner) / TEXEL  # (more of the water behind it)
	var by := Vector2(signf(off.x) * floorf(absf(off.x)), signf(off.y) * floorf(absf(off.y))) if off.length() > 6.0 else Vector2.ZERO
	_corner += by * TEXEL
	var t := minf(delta, 0.05)
	var m := _stuff[_which]
	m.set_shader_parameter("shift", by)
	m.set_shader_parameter("fresh", 1.0 if _first > 0 else 0.0)
	m.set_shader_parameter("wave", minf(pow(SPEED * t / TEXEL, 2.0), 0.62))
	m.set_shader_parameter("keep", exp(-t * 0.85))
	m.set_shader_parameter("froth_keep", exp(-t * 0.42))
	m.set_shader_parameter("time_step", t)
	m.set_shader_parameter("gone", smoothstep(0.0, 1.0, _shown))
	m.set_shader_parameter("now", fmod(_t, 100.0))
	var mid := (at - _corner) / TEXEL
	var fore := way_of(yaw)
	m.set_shader_parameter("hull", Vector4(mid.x, mid.y, fore.x, fore.y) if there else Vector4(-999, -999, 1, 0))
	m.set_shader_parameter("hull_is", Vector3(HALF.x, HALF.y, absf(_pace)))
	var blades: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO]
	for i in 2:
		blades[i] = Vector4((_strokes[i].x - _corner.x) / TEXEL, (_strokes[i].y - _corner.y) / TEXEL, _strokes[i].z, _strokes[i].w)
	m.set_shader_parameter("blades", blades)
	m.set_shader_parameter("blade_more", _strikes if there else [Vector2.ZERO, Vector2.ZERO] as Array[Vector2])
	_first = maxi(_first - 1, 0)
	_fields[_which].render_target_update_mode = SubViewport.UPDATE_ONCE
	var rect := Vector4(_corner.x - Iso3D.origin.x, _corner.y - Iso3D.origin.y, 1.0 / (SIDE * TEXEL), _shown)
	for s in (_water._sheets if _water != null else []):
		var w := s.material_override as ShaderMaterial
		w.set_shader_parameter("wake_rect", rect)
		w.set_shader_parameter("wake_map", _fields[_which].get_texture())
	_which = 1 - _which
