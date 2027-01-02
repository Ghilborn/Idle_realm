class_name Fishing3D
extends WorldLayer3D
## The hero's line and float (S5-09): a thin line in the light of the day from the end of his rod to a cork float that rides the water. He throws it out in a bow, it sends its
## ripples over the real water (the field of WakeLayer, aboard that of the boat), dips at a nibble, and when a fish fights it goes under and tears about, the line taut, with
## spray where it runs. The game says what happens (FishingLine, whose flat picture is hidden); only how it looks is made here. On the boat and on land;
## --fishing3d=1 shows it on the boat only, --fishing3d=0 nowhere.

const BITS := 22  # of the line
const SIZE := 1.5  # of the float: as large as it must be to be seen from up here
const SWIMS := 0.055  # how much of it stands over the water less when it swims (its middle, for size 1)
const FLIES := 0.55  # seconds of a throw
const DROP := 0.42  # the float under the rod's end while he carries it
const BREADTH := 0.011

static var on := -1  # 0: nowhere, 1: on the boat, 2: on land too
static var stir: Array[Vector4] = []  # what it does to the water now: [place in cells and push, breadth in units, froth, how hard it strikes]

var _line: MeshInstance3D
var _net := ImmediateMesh.new()
var _float: MeshInstance3D
var _stuff: ShaderMaterial
var _wake: WakeLayer
var _actors: ActorLayer
var _t := 0.0
var _was := "idle"
var _since := 0.0  # in this state
var _from := Vector3.ZERO  # where the throw began
var _at := Vector3.ZERO  # the float, in 3D
var _hangs := Vector2.ZERO  # how it swings under the rod
var _swings := Vector2.ZERO
var _tip_was := Vector3.INF
var _out := 0.0  # 0: on the rod, 1: in the water
var _pull := 0.0
var _splash := 0.0
var _last := Vector2.INF
var _held := false


static func wanted() -> bool:
	if on < 0:
		var args := OS.get_cmdline_user_args()
		on = 0 if not World3DView.wanted() or "--fishing3d=0" in args else 1 if "--fishing3d=1" in args else 2
	return on >= 1


static func here(h: Hero) -> bool:  # is it drawn where he stands now?
	return wanted() and (h.on_boat or on == 2)


func setup(the_view: World3DView) -> void:
	super(the_view)
	if not wanted():
		return
	_stuff = ShaderMaterial.new()
	_stuff.shader = preload("res://shaders/world3d/fishing_line.gdshader")
	_line = MeshInstance3D.new()
	_line.name = "Line"
	_line.mesh = _net
	_line.material_override = _stuff
	_line.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_line.custom_aabb = AABB(Vector3(-4096, -64, -4096), Vector3(8192, 128, 8192))
	_line.visible = false
	add_child(_line)
	RenderingServer.frame_pre_draw.connect(_late)


func _exit_tree() -> void:
	if RenderingServer.frame_pre_draw.is_connected(_late):
		RenderingServer.frame_pre_draw.disconnect(_late)


## The body moves after the layers have taken their step: right before the picture is drawn the line is tied to where the rod ends now (while he throws it that is a hand's breadth).
func _late() -> void:
	if _line == null or not _line.visible or not is_inside_tree():
		return
	var l := hero._fishing_line
	var tip := _tip()
	if l == null or not is_instance_valid(l) or tip == Vector3.INF:
		return
	if l.state == "carried":
		_at = _hung(tip)
		_float.position = _at
	_draw_line(tip, l)


func step(delta: float) -> void:
	stir.clear()
	if not wanted():
		return
	var l := hero._fishing_line
	var tip := _tip()
	if l == null or not is_instance_valid(l) or l.state == "idle" or not hero.visible or tip == Vector3.INF or not here(hero):
		if _line.visible:
			if l != null and is_instance_valid(l):
				l.visible = true
			_line.visible = false
			if _float != null:
				_float.visible = false
		_was = "idle"
		_out = 0.0
		_tip_was = Vector3.INF
		return
	if not _held:
		_held = true
		SetLibrary.ask(["models_boat"])
		SetLibrary.hold(["models_boat"])
		_float = PieceLayer.piece("bt_line_float", Vector3.ZERO, 0.0, SIZE)
		add_child(_float)
	l.visible = false  # (its flat picture)
	_line.visible = true
	_float.visible = true
	_t += delta
	if l.state != _was:
		if l.state in ["waiting", "nibble", "fighting"] and not _was in ["waiting", "nibble", "fighting"]:
			_from = _at if _was != "idle" else tip - Vector3(0, DROP, 0)
			_out = 0.0
		_was = l.state
		_since = 0.0
	_since += delta
	_hang(tip, delta)
	match l.state:
		"waiting", "nibble", "fighting":
			_swim(l, tip, delta)
		"caught":
			_out = move_toward(_out, 0.0, delta / 0.4)
			_at = _at.lerp(_hung(tip), 1.0 - exp(-delta * 9.0))
			_float.basis = Basis.from_scale(Vector3.ONE * SIZE)
		_:
			_out = 0.0
			_at = _hung(tip)
			_float.basis = Basis.from_euler(Vector3(_hangs.y * 1.6, 0.0, -_hangs.x * 1.6)) * Basis.from_scale(Vector3.ONE * SIZE)
	_float.position = _at
	_draw_line(tip, l)


func _tip() -> Vector3:
	if _actors == null:
		for l: Node in view.layers:
			if l is ActorLayer:
				_actors = l
			elif l is WakeLayer:
				_wake = l
	var a: Actor3D = _actors.bodies.get(hero) if _actors != null else null
	if a == null or a.body == null or a.horse != null:
		return Vector3.INF
	var end: Vector3 = a.body.rod_end()
	return end - global_position if end != Vector3.INF else Vector3.INF


func _hung(tip: Vector3) -> Vector3:
	return tip + Vector3(_hangs.x, -DROP, _hangs.y)


## It swings under the rod's end as that moves.
func _hang(tip: Vector3, delta: float) -> void:
	if _tip_was != Vector3.INF and delta > 0.0:
		var went := tip - _tip_was
		if went.length() < 1.0:
			_hangs -= Vector2(went.x, went.z)
	_tip_was = tip
	_swings += (-_hangs * 30.0 - _swings * 2.2) * minf(delta, 0.05)
	_hangs = (_hangs + _swings * minf(delta, 0.05)).limit_length(0.30)


## Where the float lies on the water, in 3D.
func _place(l: FishingLine) -> Vector3:
	var p := view.place_of(hero) + Iso3D.across(l._target)
	var here := Vector2(p.x, p.z) + Vector2(Iso3D.origin)
	var water := _wake._water_at(here) if _wake != null else []
	p.y = float(water[0]) if not water.is_empty() else Pier3D.water()
	return p


func _swim(l: FishingLine, tip: Vector3, delta: float) -> void:
	var rest := _place(l)
	if _out < 1.0:  # the throw
		_out = minf(1.0, _out + delta / FLIES)
		var far := Vector2(rest.x - _from.x, rest.z - _from.z).length()
		_at = _from.lerp(rest, _out) + Vector3.UP * (4.0 * _out * (1.0 - _out) * (0.35 + 0.22 * far))
		_float.basis = Basis(Vector3(1, 0, -1).normalized(), _out * TAU) * Basis.from_scale(Vector3.ONE * SIZE)
		if _out >= 1.0:
			_strike(rest, 0.9, -0.30)
			_last = Vector2(rest.x, rest.z)
			_pull = 0.0
		return
	_splash -= delta
	if l.state == "fighting":
		_pull = move_toward(_pull, 1.0, delta * 3.0)
		var shore := Vector3(tip.x, rest.y, tip.z).lerp(rest, 0.38)
		var mid := rest.lerp(shore, l._reel)
		var line := Vector3(rest.x - tip.x, 0, rest.z - tip.z).normalized()
		var side := Vector3(-line.z, 0, line.x)
		var wild := 0.55 + 0.45 * l._strain
		var runs := sin(_t * 2.3) * 0.62 + sin(_t * 3.9 + 1.7) * 0.34
		var out := sin(_t * 1.7 + 0.6) * 0.24 + sin(_t * 5.3) * 0.07
		_at = mid + (side * runs + line * out) * wild * _pull
		var go := Vector2(_at.x, _at.z) - _last
		_last = Vector2(_at.x, _at.z)
		_at.y = rest.y - 0.16 + 0.10 * sin(_t * 6.1)
		var pace := go.length() / maxf(delta, 0.001)
		stir = [Vector4(_last.x + Iso3D.origin.x, _last.y + Iso3D.origin.y, go.x * 2.6, go.y * 2.6), Vector4(0.17, clampf(pace, 0.0, 3.0) * delta * 1.4, 0.05 * sin(_t * 19.0), 0.0)]
		if _splash <= 0.0:
			_splash = lerpf(0.34, 0.16, l._strain)
			_strike(_at, 0.55 + 0.5 * l._strain, -0.14)
		var lean := Vector3(go.x, 0, go.y) / maxf(delta, 0.001) * 0.35
		_float.basis = Basis(Quaternion(Vector3.UP, (Vector3.UP - lean.limit_length(1.2)).normalized())) * Basis.from_scale(Vector3.ONE * SIZE)
		return
	_pull = move_toward(_pull, 0.0, delta * 2.0)
	var bob := sin(_t * 2.3) * 0.012 + sin(_t * 1.37 + 2.0) * 0.010
	var dip := 0.0
	if l.state == "nibble":  # two short tugs and one long
		var k := fposmod(_since, 1.3)
		dip = maxf(exp(-pow((k - 0.15) / 0.07, 2.0)) * 0.6, maxf(exp(-pow((k - 0.42) / 0.07, 2.0)) * 0.7, exp(-pow((k - 0.95) / 0.16, 2.0))))
	dip = maxf(dip, l._dip * 0.8)
	var was := _at.y
	_at = rest + Vector3(sin(_t * 0.31) * 0.05, bob - dip * 0.17 * SIZE, sin(_t * 0.43 + 1.0) * 0.05)
	_last = Vector2(_at.x, _at.z)
	var down := (_at.y - was) / maxf(delta, 0.001)
	stir = [Vector4(_last.x + Iso3D.origin.x, _last.y + Iso3D.origin.y, 0.0, 0.0), Vector4(0.10, 0.0, clampf(down * 0.42, -0.25, 0.25), 0.0)]
	_float.basis = Basis.from_euler(Vector3(0.20 * sin(_t * 1.1) + dip * 0.5, 0.0, 0.16 * sin(_t * 0.83 + 1.0) - dip * 0.3)) * Basis.from_scale(Vector3.ONE * SIZE)


func _strike(p: Vector3, hard: float, down: float) -> void:
	stir = [Vector4(p.x + Iso3D.origin.x, p.z + Iso3D.origin.y, 0.0, 0.0), Vector4(0.15, 0.25 * hard, down, 0.0)]
	if _wake != null and _wake._drops != null:
		_wake._splash(Vector2(p.x, p.z) + Vector2(Iso3D.origin), Vector2.ZERO, p.y, hard)


func _draw_line(tip: Vector3, l: FishingLine) -> void:
	_net.clear_surfaces()
	var end := _at + _float.basis.y.normalized() * 0.085 * SIZE
	var far := tip.distance_to(end)
	var sag := 0.10 * far
	match l.state:
		"fighting": sag = 0.02 * far * (1.0 - l._strain)
		"caught", "carried": sag = 0.0
		"nibble": sag = 0.07 * far
	if _out > 0.0 and _out < 1.0:
		sag = -0.10 * far * sin(_out * PI)  # (it flies after the float in a bow)
	_net.surface_begin(Mesh.PRIMITIVE_TRIANGLE_STRIP)
	for i in BITS + 1:
		var u := float(i) / BITS
		var p := tip.lerp(end, u) - Vector3.UP * (4.0 * u * (1.0 - u) * sag)
		var ahead := tip.lerp(end, u + 0.02) - Vector3.UP * (4.0 * (u + 0.02) * (0.98 - u) * sag)
		if l.state == "fighting":
			p += Vector3.UP * (sin(_t * 70.0 + u * 9.0) * 0.010 * sin(u * PI) * l._strain)
		for s in [-1.0, 1.0]:
			_net.surface_set_normal((ahead - p).normalized())
			_net.surface_set_uv(Vector2(u, s))
			_net.surface_add_vertex(p)
	_net.surface_end()
