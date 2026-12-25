extends "res://scripts/dev/ground_look.gd"
## Pictures of the kerb (Kerb3D, stages/stage_2.md S2-41) on the ground, beside the game. As ground_look, with the views
##   sample: one grass island, a street with corners, a lowered stretch and an end, alone; and every view of ground_look with the kerb laid.
##   godot --path . --resolution 1080x1620 res://scenes/kerb_look.tscn -- --shot=/tmp/kerb --views=sample,street --looks=day,night

var kerb: Kerb3D


func _view(view: String) -> void:
	if kerb != null:
		kerb.free()
		kerb = null
	if view != "sample":
		await super(view)
		return
	_clear()
	Iso3D.origin = Vector2i.ZERO
	middle = Vector2(6, 5)
	ground = Ground3D.new()
	add_child(ground)
	ground.setup_made(Rect2i(-2, -2, 5, 5), func(c: Vector2i) -> int:
		return Ground3D.MAIN_STREET if sample_kind(c) == KerbLines.PAVED else GroundBlend.TURF)
	ground.work(middle, 0)
	_lamp(Vector2(8.3, 7.4), 1.6, 8.0)
	for look: String in String(args.get("looks", "day")).split(","):
		for zoom: String in String(args.get("zoom", "1.0")).split(","):
			await _picture(view, look, float(zoom))


func _picture(view: String, look: String, zoom: float) -> void:
	if kerb == null and not args.has("nokerb"):
		_lay_kerb(view)
	if args.has("cell"):  # a cell so many pixels wide, to be held against a picture of the 2D game
		zoom = float(args.cell) / 64.0 * 1280.0 / ArtScale.zoom(0.7143) / get_viewport().get_texture().get_size().y
	await super(view, look, zoom)


func _lay_kerb(view: String) -> void:
	var t0 := Time.get_ticks_usec()
	kerb = Kerb3D.new()
	add_child(kerb)
	if view == "sample" or view == "tile":
		kerb.lines = sample_lines()
	else:
		kerb.lines = KerbLines.of_town(gen.town, gen, ground.world_kind)
	kerb.height_at = ground.height_at
	var most := 0
	var longest := 0
	var c0 := Vector2i(floori(middle.x / 16.0), floori(middle.y / 16.0))
	for y in range(-2, 3):
		for x in range(-2, 3):
			var t := Time.get_ticks_usec()
			kerb.load_chunk(c0 + Vector2i(x, y))
			longest = maxi(longest, Time.get_ticks_usec() - t)
			most = maxi(most, kerb.triangles(c0 + Vector2i(x, y)))
	print("KERB %s: %d us in all, longest chunk %d us, most triangles in a chunk %d" % [view, Time.get_ticks_usec() - t0, longest, most])
	if args.has("list"):
		_list()
	if ground.has_method("set_kerb"):
		ground.call("set_kerb", kerb.lines)
		ground.work(middle, 0)


## Where the islands and the lowered stones of the town are.
func _list() -> void:
	for i: Dictionary in gen.town.layout.islands:
		print("ISLAND at=%s cells %d" % [gen.town.origin + Vector2i(i.centre), i.cells.size()])
	var b: Rect2i = gen.town.bounds
	var many := {KerbLines.KERB: 0, KerbLines.LOW: 0}
	for y in range(b.position.y, b.end.y):
		for x in range(b.position.x, b.end.x):
			var c := Vector2i(x, y)
			for d: Vector2i in Ground3D.AROUND:
				var what := kerb.lines.border(c, c + d)
				if what != KerbLines.NONE:
					many[what] += 1
				if what == KerbLines.LOW:
					print("LOW at=%s %s to %d" % [c, d, kerb.lines.kind(c + d)])
	print("BORDERS kerb %d, lowered %d" % [many[KerbLines.KERB], many[KerbLines.LOW]])


## A street with a crossing, corners both ways, a slanting edge, a door's lowered stones and a round island.
static func sample_kind(c: Vector2i) -> int:
	if Rect2i(0, 0, 12, 10).has_point(c):
		if c.y < 2 and c.x < 7 or c.y < 1:
			return KerbLines.LOOSE
		if c.x >= 9 and c.y >= 6:
			return KerbLines.LOOSE
		if c.x < 6 and c.y >= 4 + c.x / 2 + 3:
			return KerbLines.LOOSE
		return KerbLines.PAVED
	return KerbLines.LOOSE if c.y < 0 or c.y >= 10 else KerbLines.PAVED


static func sample_lines() -> KerbLines:
	var l := KerbLines.new(sample_kind, func(c: Vector2i) -> bool: return c.y == 1 and c.x in [2, 3])
	var ring := PackedVector2Array()
	for i in 40:
		var q := Vector2.from_angle(TAU * i / 40.0)
		ring.append(Vector2(5.6, 4.4) + Vector2(2.3 * signf(q.x) * pow(absf(q.x), 0.8), 1.05 * q.y))
	l.add_ring(ring)
	return l
