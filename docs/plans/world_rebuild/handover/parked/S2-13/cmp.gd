extends SceneTree
var n := 0
const S := ["da9668", "e8b48c", "9a5c38", "6f4128"]
const H := ["8f8a84", "c9a35c", "8a3d22", "2b211c"]
var who: Array = []
var clock := SkyClock.new()
var arg := {}
func _initialize() -> void:
	for a in OS.get_cmdline_user_args(): arg[a.trim_prefix("--").get_slice("=",0)] = a.get_slice("=",1)
	var id: String = arg.look
	Iso3D.origin = Vector2i.ZERO
	var env := WorldEnvironment.new(); env.environment = SkyClock.film(); root.add_child(env)
	clock.environment = env.environment
	clock.sun = SkyClock.make_sun(); clock.live_sun = true; root.add_child(clock.sun)
	root.add_child(GroundPatch.make(Rect2(-30,-30,60,60), Rect2(0,0,0,0), func(_x: float, _z: float) -> float: return 1.0, 5))
	var cam := Camera3D.new(); root.add_child(cam)
	root.msaa_3d = Viewport.MSAA_4X
	Quality3D.apply(5, root, clock, null)
	Engine.max_fps = 0
	clock.apply(clock.at(float(arg.get("hour","12"))))
	Iso3D.aim(cam, Iso3D.at(Vector2i.ZERO, 0.8 if float(arg.zoom) > 2 else 0.5), 1280.0 / float(arg.zoom) * float(arg.get("k","1")))
	var def: Dictionary = PeopleLook.data()["sheets"][id]
	var female := id.begins_with("f_")
	var rows := [["card", 0], ["full", 1], ["crowd", 2]]
	var faces := [6, 5, 3] if arg.get("faces","") == "" else Array(arg.faces.split(",")).map(func(x: String) -> int: return int(x))
	var step: float = float(arg.get("gap", "1.5"))
	var list: Array = arg.get("kinds","card,crowd").split(",")
	for r in list.size():
		for f in faces.size():
			var a := Actor3D.new("person" if list[r] == "card" else "townsfolk")
			root.add_child(a)
			a.clock = clock
			a.facing = faces[f]
			var clip: String = arg.get("clip", "stance")
			if list[r] == "card":
				var s := AnimatedSprite2D.new()
				s.sprite_frames = HeroSprites.build_cached(["folk_" + id] as Array[String], "", HeroSprites.WALK_ONLY_COLUMNS)
				HeroSprites.fit(s)
				HeroSprites.set_tints(s, {"skin": [Color(S[f])], "hair": [Color(H[f])]})
				s.play("%s_%s" % [clip, HeroSprites.DIR_NAMES[faces[f]]]); s.pause(); s.frame = 2
				a.wear([s] as Array[Node2D]); a.card.follow()
			elif list[r] == "full":
				a.dress(female, HeroLook.dress(def.get("holds", {}), String(def.outfit), female), String(def.get("hair", "")), "da9668", "4a3326")
				a.play(clip)
			else:
				Crowd.dress(a.body, id, S[f], H[f]); a._find_lit()
				a.play(clip)
				if arg.has("far"): (a.body._mounted_slots["crowd"][0] as MeshInstance3D).mesh = a.body._mounted_slots["crowd"][0].get_meta("meshes")[1]
			var across := (r * faces.size() + f - (list.size() * faces.size() - 1) / 2.0) * step
			a.place = Vector3(0.5, 0, 0.5) + Vector3(across, 0, -across) * 0.7071
			who.append(a)
func _process(d: float) -> bool:
	n += 1
	for a in who: a.step(0.12)
	if n == 9:
		root.get_texture().get_image().save_png(arg.out)
		quit()
	return false
