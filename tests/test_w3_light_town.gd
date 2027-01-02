extends RefCounted
## World rebuild: what makes a town light to draw (S3-33): lists of triangles made ahead fit the models they were made for, what nobody sees is left out and
## nothing else, a shadow is drawn once more only for what it falls on. Run from tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func cases() -> Array:
	return [["world3d: the lighter bodies of the townsfolk fit them", bodies], ["world3d: plants without their hidden leaves", leaves], ["world3d: what a thing always hides of itself is left out", unhidden],
		["world3d: a shadow is drawn again only for the trees before the hero that it falls on", front_shadows], ["world3d: pictures of beasts nobody sees are let go", sheets]]


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Run tools/world3d/crowd_middle.gd again when this fails: a body has changed.
func bodies() -> void:
	var about: Resource = load(Crowd.MIDDLE)
	var seen := 0
	for f in ResourceLoader.list_directory(Crowd.DIR):
		if not f.ends_with(".glb"):
			continue
		var id := f.get_basename()
		var scene := (load(Crowd.DIR + f) as PackedScene).instantiate()
		for mi: MeshInstance3D in scene.find_children("near*", "MeshInstance3D", true, false):
			var a := mi.mesh.surface_get_arrays(0)
			var n := (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
			for page: String in ["bodies", "thrown"]:
				var one: Array = (about.get_meta(page) as Dictionary).get(id, [])
				_check(not one.is_empty() and Crowd.fits(a, one), "%s has no lighter body (%s), or has changed since it was made" % [id, page])
				if one.is_empty():
					continue
				var idx: PackedInt32Array = one[2] if page == "bodies" else one[2][Mesh.ARRAY_INDEX]
				match page:
					"bodies":
						_check(idx.size() / 3 < n and idx.size() / 3 > n / 3, "%s: %d triangles of %d" % [id, idx.size() / 3, n])
						_check(Array(idx).max() < int(one[0]), "%s: a corner that is not there" % id)
					"thrown":
						_check(idx.size() / 3 > 600 and idx.size() / 3 <= 2900, "the shadow of %s has %d triangles" % [id, idx.size() / 3])
				seen += 1
			# (no rags from afar: seen from the front and from above it covers what the fine body covers; its rim may lie a little further in)
			for name_: String in [id, id + "_half"]:
				if name_ != id and not ResourceLoader.exists(Crowd.AFAR + name_ + ".res"):
					continue
				var far: ArrayMesh = load(Crowd.AFAR + name_ + ".res")
				_check(far != null and Crowd.fits(a, far.get_meta("of")), "%s has no body for afar, or has changed since it was made" % name_)
				var many := far.surface_get_array_index_len(0) / 3
				_check(many > 2000 and many <= (2900 if name_ == id else 6000), "%s has %d triangles from afar" % [name_, many])
				for side: int in [2, 1]:
					var whole := _covers(mi.mesh, side)
					var left := _covers(far, side)
					var lost := whole.keys().filter(func(c: Vector2i) -> bool: return not left.has(c)).size()
					_check(lost * 100 <= whole.size() * 12, "%s from afar has lost %d of %d places" % [name_, lost, whole.size()])
				seen += 1
		scene.free()
	_check(seen >= 120, "%d bodies" % seen)


## The squares of 3 hundredths of a unit that a body covers, looked at along an axis.
func _covers(m: Mesh, along: int) -> Dictionary:
	var out := {}
	var v := m.get_faces()
	for t in range(0, v.size(), 3):
		var p: Array[Vector2] = []
		for k in 3:
			p.append(Vector2(v[t + k].x, v[t + k].y if along == 2 else v[t + k].z) / 0.03)
		var box := Rect2(p[0], Vector2.ZERO).expand(p[1]).expand(p[2])
		for y in range(floori(box.position.y), floori(box.end.y) + 1):
			for x in range(floori(box.position.x), floori(box.end.x) + 1):
				var c := Vector2i(x, y)
				if not out.has(c) and Geometry2D.is_point_in_polygon(Vector2(c) + Vector2(0.5, 0.5), PackedVector2Array(p)):
					out[c] = true
	return out


## Run tools/world3d/leaves_seen.gd again when this fails: a plant has changed.
func leaves() -> void:
	var cards: Dictionary = load(Plants3D.SEEN_FILE).get_meta("cards")
	for id: String in ["tr_oak_a", "tr_oak_b", "tr_birch_a", "tr_birch_b", "tr_pine_a", "tr_pine_b", "tr_willow_a", "tr_willow_b", "tr_bed_rose", "tr_bed_tall", "tr_bed_white", "tr_bush_green", "tr_bush_bloom", "tr_bush_group"]:
		_check(cards.has(id), "nobody looked which leaves of %s are seen" % id)
	for id: String in cards:
		var a := (Pieces3D.mesh_of(id, 1) as ArrayMesh).surface_get_arrays(0)
		_check(Plants3D.fits(a, cards[id]), "%s has changed since its leaves were looked at" % id)
		Plants3D.thin_bed(id, a)
		var parts := Plants3D.units(id, a)
		_check(parts.size() == (cards[id][2] as PackedInt32Array).size(), "%s: %d parts, %d looked at" % [id, parts.size(), cards[id][2].size()])
		var n := 0
		for p in parts:
			n += p.size()
		_check(n == (a[Mesh.ARRAY_INDEX] as PackedInt32Array).size(), "%s: a part is lost" % id)
		var had := 1 << 30
		for level: int in ([1, 2] if Plants3D.is_tree(id) else [1, 3]):
			var now := (Plants3D.light_mesh(id, level).surface_get_arrays(0)[Mesh.ARRAY_INDEX] as PackedInt32Array).size()
			_check(now < n and now < had and now > n / 10, "%s, level %d: %d corners of %d" % [id, level, now, n])
			had = now


## A small box behind a large one is never seen; one beside it is.
func unhidden() -> void:
	var arrays: Array = []
	arrays.resize(Mesh.ARRAY_MAX)
	var v := PackedVector3Array()
	var nrm := PackedVector3Array()
	var idx := PackedInt32Array()
	var box := BoxMesh.new().get_mesh_arrays()
	for one: Array in [[Vector3.ZERO, 1.0], [-FrontOnly.TO_CAMERA * 1.6, 0.3], [Vector3(1.5, 0.0, -1.5), 0.3]]:
		for i: int in box[Mesh.ARRAY_INDEX]:
			idx.append(i + v.size())
		for i in (box[Mesh.ARRAY_VERTEX] as PackedVector3Array).size():
			v.append(box[Mesh.ARRAY_VERTEX][i] * one[1] + one[0])
			nrm.append(box[Mesh.ARRAY_NORMAL][i])
	arrays[Mesh.ARRAY_VERTEX] = v
	arrays[Mesh.ARRAY_NORMAL] = nrm
	arrays[Mesh.ARRAY_INDEX] = idx
	var seen := FrontOnly.keep(arrays, Basis.IDENTITY)
	var left := FrontOnly.unhidden(seen, Basis.IDENTITY)
	_check((seen[Mesh.ARRAY_INDEX] as PackedInt32Array).size() == 54, "three boxes show %d corners" % (seen[Mesh.ARRAY_INDEX] as PackedInt32Array).size())
	_check((left[Mesh.ARRAY_INDEX] as PackedInt32Array).size() == 36, "%d corners stay, the two boxes that are seen have 36" % (left[Mesh.ARRAY_INDEX] as PackedInt32Array).size())


func front_shadows() -> void:
	var sun := Vector3(1.0, -1.0, 0.0).normalized()
	var tree := ShadowKeeper.seen_by_sun(ShadowKeeper.box_corners(AABB(Vector3(8, 0, 0), Vector3(3, 6, 3))), sun)
	for row: Array in [[Vector3(0, 0, 0), true, "a house up the light"], [Vector3(0, 0, 12), false, "one beside it"], [Vector3(20, 0, 0), false, "one down the light"], [Vector3(-30, 0, 0), false, "one too far away"]]:
		var house := ShadowKeeper.seen_by_sun(ShadowKeeper.box_corners(AABB(row[0], Vector3(5, 5, 5))), sun)
		_check(ShadowKeeper.shades(house, tree) == row[1], "%s: %s expected" % [row[2], row[1]])


func sheets() -> void:
	var frames := SpriteFrames.new()
	HeroSprites._cache["_test_beast"] = frames
	_check(HeroSprites.is_ready("_test_beast") and not HeroSprites.is_ready("_test_none"), "a look is ready or not")
	HeroSprites._asked_at["_test_beast"] -= HeroSprites.UNUSED + 1.0
	HeroSprites.let_go()
	_check(HeroSprites._cache.has("_test_beast"), "a look that somebody wears was let go")
	frames = null
	HeroSprites.let_go()
	_check(not HeroSprites._cache.has("_test_beast"), "a look that nobody wears is kept")
	HeroSprites._asked_at.erase("_test_none")
