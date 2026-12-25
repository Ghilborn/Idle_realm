extends SceneTree
const S := ["e8b48c", "da9668", "c07a4e", "9a5c38", "6f4128"]
const H := ["6b412a", "2b211c", "a8743c", "8a3d22", "c9a35c", "4a3326", "8f8a84"]
var who: Array = []
var n := 0
var arg := {}
var clock := SkyClock.new()
var ground := Ground3D.new()
func _initialize() -> void:
	_go.call_deferred()
func _go() -> void:
	for a in OS.get_cmdline_user_args(): arg[a.trim_prefix("--").get_slice("=",0)] = a.get_slice("=",1)
	Iso3D.origin = Vector2i.ZERO
	var env := WorldEnvironment.new(); env.environment = SkyClock.film(); root.add_child(env)
	clock.environment = env.environment
	clock.sun = SkyClock.make_sun(); clock.live_sun = true; root.add_child(clock.sun)
	var cam := Camera3D.new(); root.add_child(cam)
	root.msaa_3d = Viewport.MSAA_4X
	root.add_child(ground)
	ground.low = -0.05
	ground.setup_made(Rect2i(-1, -1, 2, 2), func(_c: Vector2i) -> int: return Ground3D.MAIN_STREET)
	ground.work(Vector2.ZERO, 0)
	Quality3D.apply(5, root, clock, null)
	clock.apply(clock.at(float(arg.get("hour", "12"))))
	var ids: Array = arg.ids.split(",")
	var row := int(arg.get("row", "8"))
	var rows := ceili(ids.size() / float(row))
	var gap := 1.15
	Iso3D.aim(cam, Vector3(0, 0.8, 0), float(arg.get("wide", str(row * gap + 0.4))) * Iso3D.PX * float(root.size.y) / float(root.size.x))
	for i in ids.size():
		var id: String = ids[i]
		var a := Actor3D.new("townsfolk")
		root.add_child(a)
		a.clock = clock
		a.facing = [6, 6, 5, 6, 6, 5][i % 6] if not arg.has("face") else int(arg.face)
		if arg.has("full"):
			a.queue_free()
			a = Actor3D.new("hero")
			root.add_child(a)
			a.clock = clock
			a.facing = 6
			var def: Dictionary = PeopleLook.data()["sheets"][id]
			a.dress(id.begins_with("f_"), HeroLook.dress({}, String(def.outfit), id.begins_with("f_")), String(def.get("hair", "")), S[(i * 3) % 5], H[(i * 2) % 7])
		else:
			Crowd.dress(a.body, id, S[(i * 3) % 5], H[(i * 2) % 7]); a._find_lit()
		if arg.has("far"): (a.body._mounted_slots["crowd"][0] as MeshInstance3D).mesh = a.body._mounted_slots["crowd"][0].get_meta("meshes")[1]
		a.play(arg.get("clip", "stance"))
		var x := (i % row - (row - 1) / 2.0) * gap
		var y := (i / row - (rows - 1) / 2.0) * 3.3
		a.place = Vector3(x * 0.7071 + y * 0.7071, 0, -x * 0.7071 + y * 0.7071)
		who.append(a)
func _process(_d: float) -> bool:
	if who.is_empty(): return false
	n += 1
	ground.work(Vector2.ZERO, 0)
	for a in who: a.step(0.07)
	if n == 14:
		root.get_texture().get_image().save_png(arg.out)
		print("SHOT ", arg.out)
		quit()
	return false
