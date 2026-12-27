extends SceneTree
## the lab with a horse in it, any size of picture. --horse=x,z,facing(deg) --breed= --pics=name:open:hour:atx,atz:zoom;...  --out=dir
var o := {}
func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--"):
			o[a.get_slice("=", 0).substr(2)] = a.substr(a.find("=") + 1) if a.contains("=") else "1"
	_run.call_deferred()
func _run() -> void:
	var lab = load("res://scenes/world3d_lab.tscn").instantiate()
	root.add_child(lab)
	await process_frame
	lab.panel.visible = false
	lab.follow = false
	lab.cam.position_smoothing_enabled = false
	var horse: Actor3D = null
	if o.has("horse"):
		var q: PackedStringArray = str(o.horse).split(",")
		horse = Actor3D.new("horse")
		if horse.horse == null:
			horse.free()
			horse = Actor3D.new("hero")
			horse._holder.scale = Vector3.ONE / 1.055
			horse.body.visible = false
			horse._bring_horse()
		lab.add_child(horse)
		horse.clock = lab.clock
		horse.horse.apply_look({"breed": o.get("breed", "destrier"), "coat_name": o.get("coat", "Bay")}, o.get("saddle", "0") == "1")
		horse._find_lit()
		horse.cell_pos = Vector2(lab.HOME) + Vector2(float(q[0]), float(q[1])) - Vector2(0.5, 0.5)
		horse.in_house = null
		horse.horse.set_facing(int(q[2]))
	var base_zoom: Vector2 = lab.cam.zoom / float(lab._args.get("zoom", "1"))
	for pic: String in str(o.get("pics", "a:0:14")).split(";"):
		var p := pic.split(":")
		var to: String = "closed" if p[1] == "0" else "in"
		lab.building.open(to)
		lab.building.step(3.0)
		lab.building.step(3.0)
		lab.hour = float(p[2])
		if lab.walk != null:
			if to == "in": lab.walk.place_hero(lab.building.inside())
			else: lab.walk.place_hero(lab.building.outside() + (lab.building.outside() - lab.building.door()) * 2)
		if p.size() > 3 and p[3] != "":
			lab._args["at"] = p[3]
		else:
			lab._args.erase("at")
		lab.look_at_set()
		lab.cam.zoom = base_zoom * (float(p[4]) if p.size() > 4 else 1.0)
		lab.cam.reset_smoothing()
		if horse != null:
			horse.visible = p.size() <= 5 or p[5] != "nohorse"
		for i in 24:
			await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("%s/%s.png" % [o.get("out", "/tmp/inn"), p[0]])
		print("SHOT ", p[0], " calls ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " triangles ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
		if o.has("count"):
			var was := [RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)]
			lab.building.visible = false
			for i in 4: await process_frame
			await RenderingServer.frame_post_draw
			print("SHARE of the set ", p[0], " draws ", was[0] - RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " triangles ", was[1] - RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
			lab.building.visible = true
	quit()
