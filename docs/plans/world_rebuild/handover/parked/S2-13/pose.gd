extends SceneTree
func _initialize() -> void:
	var vp := root
	root.msaa_3d = Viewport.MSAA_4X
	var cam := Camera3D.new(); root.add_child(cam); cam.projection = Camera3D.PROJECTION_ORTHOGONAL; cam.size = 4.6
	cam.rotation_degrees = Vector3(-30,45,0); cam.position = cam.basis.z * 20.0 + Vector3(0,1,0)
	var l := DirectionalLight3D.new(); l.rotation_degrees = Vector3(-50,20,0); root.add_child(l)
	var e := WorldEnvironment.new(); e.environment = Environment.new(); e.environment.background_mode = Environment.BG_COLOR; e.environment.background_color = Color(.5,.5,.55); e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.environment.ambient_light_color = Color.WHITE; root.add_child(e)
	for i in 7:
		var a := ActorRig.new(); root.add_child(a)
		a.lit_shader = load("res://shaders/world3d/actor_lit.gdshader")
		a._load_rig(false); Crowd.dress(a, "m_blacksmith", "da9668", "4a3326")
		a.set_facing(6)
		a.play_anim("stance"); var ap := a._anim_player
		var len := ap.current_animation_length
		if i == 0: print("LEN ", len, " ", ap.current_animation)
		ap.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
		ap.seek(len * i / 7.0, true); ap.advance(0.2)
		a.position = Vector3(1,0,-1) * (i - 3) * 0.75
		for m in a._mounted_slots["crowd"]: SetProbes.put(m, [Vector3.ONE,Vector3.ONE,Vector3.ONE,Vector3.ONE,Vector3.ONE,Vector3.ONE] as Array[Vector3])
var n := 0
func _process(_d: float) -> bool:
	n += 1
	if n == 4: root.get_texture().get_image().save_png("/tmp/pose.png"); quit()
	return false
