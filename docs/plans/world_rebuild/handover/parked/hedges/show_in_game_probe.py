p='/home/claude/idle_realm/scripts/world3d/piece_layer.gd'
s=open(p).read()
a="		_plants.set_chunk(chunk, job[0], cfg().foot, LIFT)\n"
assert s.count(a)==1
s=s.replace(a,'''		if OS.has_environment("HEDGE"):
			var v := OS.get_environment("HEDGE").split(",")
			var o := Vector2i(int(v[0]), int(v[1]))
			var cells := {}
			for i in int(v[2]):
				if i != int(v[4]):
					cells[o + Vector2i(i, int(v[3]))] = true
			for i in int(v[3]):
				cells[o + Vector2i(int(v[2]) - 1, i)] = true
			var laid := Hedges3D.plan(cells)
			var land := func(c: Vector2i) -> float: return Iso3D.up_of_px((world.generator.height_at(c) + world.generator.land_level(Vector2(c))) * Heights.level_px())
			for id: String in job[0]:
				job[0][id] = (job[0][id] as Array).filter(func(t: Transform3D) -> bool: return not cells.keys().any(func(c: Vector2i) -> bool: return Vector2(t.origin.x + chunk.x * n, t.origin.z + chunk.y * n).distance_to(Vector2(c)) < 0.8) or Plants3D.is_tree(id))
			for c: Vector2i in laid:
				if Rect2i(chunk * n, Vector2i(n, n)).has_point(c):
					var id: String = laid[c][0]
					if not job[0].has(id):
						job[0][id] = []
					job[0][id].append(Transform3D(Basis(Vector3.UP, deg_to_rad(laid[c][1])), Vector3(c.x - chunk.x * n, land.call(c), c.y - chunk.y * n)))
			var g := o + Vector2i(int(v[4]), int(v[3]))
			if Rect2i(chunk * n, Vector2i(n, n)).has_point(g) and int(v[4]) > 0:
				var gate := Node3D.new()
				gate.position = Iso3D.place(g, land.call(g))
				_set_pieces(gate, [["st_fence_wood_gate", 0.0, 0.0, 0.0, 0.76]], 0.0)
				add_child(gate)
'''+a)
open(p,'w').write(s)
