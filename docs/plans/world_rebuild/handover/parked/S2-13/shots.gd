extends SceneTree
# --what=tied|bed|farm|crowd|sit : sets something up in the running game, takes /tmp/s_<what>.png
var t := 0.0
var stage := 0
var what := ""
var smith: Npc
var old: Actor3D
var out := ""
var at := Vector2i.MAX
var f := 0
var extra: Array[Actor3D] = []
func _initialize() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--out="): out = a.get_slice("=", 1)
		if a.begins_with("--at="): at = Vector2i(int(a.get_slice("=",1).get_slice(",",0)), int(a.get_slice("=",1).get_slice(",",1)))
		if a.begins_with("--what="): what = a.get_slice("=", 1)
	change_scene_to_file.call_deferred("res://scenes/main.tscn")
func _process(d: float) -> bool:
	t += d
	print('FR ', Time.get_ticks_msec(), ' ', stage, ' ', f, ' ', m0())
	var m := current_scene
	if m == null or m.name != "Main": return false
	var h: Hero = m.hero
	if stage == 0 and t > 3.0 and h != null:
		stage = 1; t = 0.0
		match what:
			"tied":
				var best := Vector2i.MAX
				for hp in m.world.generator.town.layout.hitching_posts:
					var c: Vector2i = hp if hp is Vector2i else hp["cell"]
					if best == Vector2i.MAX or (c - h.cell).length() < (best - h.cell).length(): best = c
				h.horse["where"] = "post"; h.horse["post"] = best
				var side: Vector2i = m.world.generator.town.post_side(best)
				h.teleport(side + Vector2i(-2, 1))
				h._tend_post_horse()
				h._update_mount()
				print("SHOT post ", best, " horse at ", side)
			"up":
				var best := {}
				for b in m.world.generator.town.buildings:
					if Upstairs.floors(b) > 1 and b.get("name") != "Castle" and (best.is_empty() or ((b.rect as Rect2i).position - h.cell).length() < ((best.rect as Rect2i).position - h.cell).length()): best = b
				h.teleport(Upstairs.room_spot(best, 1))
				print("SHOT up in ", best.get("name"), " ", h.cell)
			"bed":
				h.teleport(h.bed_cell() + Vector2i(1, 1))
				h._go_to_bed()
				print("SHOT bed ", h.bed_cell(), " ", h._abed)
			"smith", "smith2":
				var best: Npc = null
				for n in m.world.get_children():
					if n is Npc and String(n.look.get("outfit","")) == "folk_m_blacksmith" and not n.is_queued_for_deletion() and (best == null or (n.cell - h.cell).length() < (best.cell - h.cell).length()): best = n
				if best: h.teleport(best.cell + Vector2i(2, 0)); smith = best; print("SHOT ", best.name, " ", best.cell, " ", best.role)
				else: print("SHOT none")
			"folk":
				var best: Npc = null
				for n in m.world.get_children():
					if n is Npc and n.visible and (best == null or (n.cell - h.cell).length() < (best.cell - h.cell).length()): best = n
				if best: h.teleport(best.cell + Vector2i(1, 0))
			"farm":
				var best: Animal = null
				for n in m.world.get_children():
					if n is Animal and (best == null or n.position.distance_to(h.position) < best.position.distance_to(h.position)): best = n
				if best: h.teleport(m.world.local_to_map(best.position) + Vector2i(1, 1))
				print("SHOT animal ", best)
	if stage == 1 and smith != null and t > 1.0:
		var w = m.world
		if at == Vector2i.MAX:
			at = w.local_to_map(w.get_global_transform_with_canvas().affine_inverse() * Vector2(480, 960))
			print("SHOT street ", at)
		if old == null:
			h.teleport(at)
			h.set_process(false)
			smith.set_process(false)
			old = Actor3D.new("person")
			for k in 3:
				var x: Actor3D = old if k == 0 else Actor3D.new("person" if k == 1 else "townsfolk")
				m.view3d.add_child(x); x.clock = m.view3d.clock; extra.append(x)
				if k == 2:
					x.dress_as(smith.look); x.facing = 5; x.play("walk")
				else:
					var sp := AnimatedSprite2D.new()
					sp.sprite_frames = smith._sprite.sprite_frames; HeroSprites.fit(sp); HeroSprites.set_tints(sp, PeopleLook.tints(smith.look))
					sp.play("stance_s" if k == 0 else "run_se"); sp.pause(); sp.frame = 2
					x.wear([sp] as Array[Node2D]); x.card.follow()
			t = 1.1
		if f >= 11: root.msaa_3d = Viewport.MSAA_4X; root.scaling_3d_scale = 1.0
		for l in smith.find_children('*', 'Label', true, false): l.visible = false
		if '2.2' in str(OS.get_cmdline_user_args()): h.visible = false
		else: pass
		var mid: Vector2 = w.map_to_local(at) + Vector2(1, 24)
		for o in w.get_children():
			if o is Npc and o != smith: o.set_process(false); o.position += Vector2(0, -9000) if o.position.y > -5000 else Vector2.ZERO
		smith.cell = at; smith.position = mid + Vector2(-19, 0); smith._facing = 6; smith._sprite.play("stance_s"); smith.visible = true
		for k in 3:
			extra[k].place = Iso3D.from_px(mid + Vector2([-58, 19, 58][k], 0), m.view3d.zero); extra[k].step(0.1)
		f += 1
	if stage == 1 and (smith == null or f > 4) and t > 3.5 and (f > 14 or m.view3d.view_ready(m.world.view_chunks(m._view_rect()))):
		root.get_texture().get_image().save_png(out if out != "" else "/tmp/s_%s.png" % what)
		quit(); stage = 2
	return false

func m0() -> String:
	var m := current_scene
	if m == null or m.name != "Main" or stage < 1 or f < 5: return ""
	var out2 := ""
	for l in m.view3d.find_children("*", "WorldLayer3D", true, false):
		pass
	return str(m.view3d.view_ready(m.world.view_chunks(m._view_rect())))
