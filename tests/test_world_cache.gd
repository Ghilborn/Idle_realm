extends RefCounted
## The world cache (WorldCache): a world rebuilt from a cache is the same world (planned cities and towns, lakes and
## rivers, roads, a picture of the roads), and a stale, corrupt or foreign cache is ignored.

var runner: Object

## seed -> {digest, file bytes, make_ms}: the long way is made once for the tests.
static var _memo: Dictionary = {}
## Each seed (and each test process: the check runs several at once) writes its own file, so two tests never share one.
static func _file(tag: String) -> String:
	return "user://test_world_cache_%s_%d.world" % [tag, OS.get_process_id()]


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _made(seed_value: int, cache: Dictionary) -> WorldGenerator:
	var g := WorldGenerator.new(seed_value, runner.get("_world_cfg"), cache)
	var at := g.town.spawn_cell
	var guard := 0
	while not g.roads.warm_step(at, 60000) and guard < 100000:
		guard += 1
	return g


func _cells_dump(g: WorldGenerator) -> String:
	var chunks: Array = g.roads._cells.keys()
	chunks.sort()
	var parts := PackedStringArray()
	for ch: Vector2i in chunks:
		var d: Dictionary = g.roads._cells[ch]
		var cells: Array = d.keys()
		cells.sort()
		var s := PackedStringArray()
		for c: Vector2i in cells:
			s.append("%d,%d=%d" % [c.x, c.y, d[c]])
		parts.append("%s:%s" % [str(ch), ",".join(s)])
	return "|".join(parts)


func _digest(g: WorldGenerator) -> String:
	var parts := PackedStringArray()
	parts.append(str(g.sites.town_plans_in(Rect2i(-2500, -2500, 5000, 5000))))
	parts.append(str(g.sites.city_plans_in(Rect2i(-4000, -4000, 8000, 8000))))
	parts.append(str(g.sites.highways_near(Rect2i(-1000, -1000, 2000, 2000)).map(func(h: Dictionary) -> String: return h["key"])))
	parts.append(str(g.water.lakes_in(Rect2(-3000, -3000, 6000, 6000))))
	parts.append(_cells_dump(g))
	parts.append(str(g.roads.links))
	parts.append(str(g.town.exits))
	var t := g.town  # (the home city's layout and relief come from the cache too)
	parts.append(var_to_str([t._k, t._relief, t.buildings, t.npc_specs, t.props, t.gates, t.field_cells, t.wall_pieces, t.island_pieces]))
	var pic := PackedByteArray()  # (a picture of the roads round the start, one pixel per 5 tiles)
	for y in range(-700, 700, 5):
		for x in range(-700, 700, 5):
			pic.append(1 if g.roads.is_road(Vector2i(x, y)) else 0)
	parts.append(str(pic.get_string_from_ascii().md5_text()))
	for y in range(-1200, 1200, 97):
		for x in range(-1200, 1200, 97):
			parts.append(str(g.natural_tile(Vector2i(x, y))))
	return "\n".join(parts).md5_text()


## The long way, once per seed: the digest, and the cache file the game itself would write.
func _long(seed_value: int) -> Dictionary:
	if _memo.has(seed_value):
		return _memo[seed_value]
	SettlementTown.clear_caches()  # (else a town that an earlier test planned with an old kit pinned is handed out: its hitching posts stand elsewhere)
	var t0 := Time.get_ticks_msec()
	var a := _made(seed_value, {})
	var made_ms := Time.get_ticks_msec() - t0
	a.town.service_nearest("bank", a.town.spawn_cell)  # (so the cache holds a walk field to a service)
	var w := WorldCache.Writer.new(a, _file(str(seed_value)))
	var guard := 0
	while not w.step() and guard < 600000:
		guard += 1
		OS.delay_msec(1)
	w.release()
	var bytes := FileAccess.get_file_as_bytes(_file(str(seed_value)))
	var rec := {"digest": _digest(a), "bytes": bytes, "made_ms": made_ms}
	_memo[seed_value] = rec
	return rec


func same_world(seed_value: int) -> void:
	var rec := _long(seed_value)
	var bytes: PackedByteArray = rec["bytes"]
	_check(bytes.size() > 1000, "seed %d: the cache file is written (%d bytes)" % [seed_value, bytes.size()])
	var cache := WorldCache.read(_file(str(seed_value)), seed_value)
	_check(not cache.is_empty(), "seed %d: the file just written reads back as a valid cache" % seed_value)
	_check((cache.get("gen.home_layout", PackedByteArray()) as PackedByteArray).size() > 1000, "seed %d: the cache holds the home city's layout" % seed_value)
	SettlementTown.clear_caches()  # (else the town made the long way is simply handed out again)
	var t0 := Time.get_ticks_msec()
	var b := _made(seed_value, cache)
	var ms := Time.get_ticks_msec() - t0
	_check(b.cache_used, "seed %d: the generator reports it used the cache" % seed_value)
	_check(_digest(b) == String(rec["digest"]), "seed %d: plans, lakes, roads and the road picture are the same from the cache" % seed_value)
	var outside := b.town.origin - Vector2i(20, 20)
	_check(not b.town._svc_fields.is_empty() and not b.town.service_nearest("bank", outside).is_empty(),
		"seed %d: from outside the city, a bank is found over the cached walk fields" % seed_value)
	print("    world cache seed %d: %d bytes, made %d ms, from cache %d ms" % [seed_value, bytes.size(), int(rec["made_ms"]), ms])
	DirAccess.remove_absolute(_file(str(seed_value)))


func stale_and_corrupt() -> void:
	var rec := _long(7)
	var bytes: PackedByteArray = rec["bytes"]
	_check(not WorldCache.decode(bytes, 7).is_empty(), "the untouched cache is valid")
	_check(WorldCache.decode(bytes, 8).is_empty(), "another seed's cache is ignored")
	var scale := WorldGenerator.biome_scale
	WorldGenerator.biome_scale = 2
	_check(WorldCache.decode(bytes, 7).is_empty(), "another biome scale's cache is ignored")
	WorldGenerator.biome_scale = scale
	var layout := BuildingShape.layout_version
	BuildingShape.layout_version = layout + 1
	_check(WorldCache.decode(bytes, 7).is_empty(), "another layout version's cache is ignored")
	BuildingShape.layout_version = layout
	var h := WorldCache._data_hash
	WorldCache._data_hash = h + 1  # (a data file changed)
	_check(WorldCache.decode(bytes, 7).is_empty(), "a cache made with other data files is ignored")
	WorldCache._data_hash = h
	var bad := bytes.duplicate()
	bad[bad.size() / 2] = (bad[bad.size() / 2] + 1) & 255
	_check(WorldCache.decode(bad, 7).is_empty(), "a flipped byte is caught")
	_check(WorldCache.decode(bytes.slice(0, bytes.size() / 2), 7).is_empty(), "a cut-short file is ignored")
	_check(WorldCache.decode(PackedByteArray([1, 2, 3]), 7).is_empty(), "garbage is ignored")
	_check(WorldCache.decode(PackedByteArray(), 7).is_empty(), "an empty file is ignored")
	_check(WorldCache.read("user://no_such_cache.world", 7).is_empty(), "a missing file is ignored")
	# a corrupt file on disk: the world is made the long way, and is the same world
	var f := FileAccess.open(_file("stale"), FileAccess.WRITE)
	f.store_buffer(bad)
	f.close()
	var g := WorldGenerator.new(7, runner.get("_world_cfg"), WorldCache.read(_file("stale"), 7))
	_check(not g.cache_used, "a corrupt file on disk gives a normal world")
	_check(g.town.spawn_cell == runner.call("_gen", 7).town.spawn_cell, "...with the same start")
	DirAccess.remove_absolute(_file("stale"))


func same_world_7() -> void:
	same_world(7)


func same_world_12() -> void:
	same_world(12)
