class_name MonsterSpawner
extends Node
## Places monsters in the world. Each 16x16 chunk is a spawn *area* with a number of
## monster slots (more in dangerous biomes, none in or near town). Whenever a slot
## spawns, it picks a random open spot in its area and a random monster kind for the
## biome there, so monsters never appear in the same place twice. A killed monster's
## slot refills after a random delay (respawn_range in data/combat.json, 30 s to 10 min),
## never right next to the hero. Monsters leave with their chunk and return when it reloads.

var world: WorldMap
var hero: Hero

var _alive: Dictionary = {}  # slot id (Vector3i: chunk x, chunk y, index) -> Monster
var _dead_until: Dictionary = {}  # slot id -> hero clock time it may respawn
var _slot_cache: Dictionary = {}  # chunk -> Array[Dictionary] {id, chunk}
var _rng := RandomNumberGenerator.new()
var _respawn_check := 0.0


func setup(world_map: WorldMap, target: Hero) -> void:
	world = world_map
	hero = target
	_rng.seed = hash([world.generator.world_seed, "spawner"])
	world.chunk_loaded.connect(_on_chunk_loaded)
	world.chunk_unloaded.connect(_on_chunk_unloaded)
	for chunk: Vector2i in world.loaded_chunks():
		_on_chunk_loaded(chunk)


## Monster slots of a chunk. How many slots an area has is fixed by the world seed and
## its biome's density; where and what spawns is decided fresh each time.
func slots_for_chunk(chunk: Vector2i) -> Array[Dictionary]:
	if _slot_cache.has(chunk):
		return _slot_cache[chunk]
	var out: Array[Dictionary] = []
	var gen := world.generator
	var size := world.chunk_size
	var center := chunk * size + Vector2i(size / 2, size / 2)
	if Dungeons.is_dungeon(center):
		out = _dungeon_slots(chunk)
		_slot_cache[chunk] = out
		return out
	if Upstairs.is_upstairs(center):
		_slot_cache[chunk] = out
		return out  # no monsters upstairs
	if gen.town.edge_distance(center) < -(8 + size):
		var r := RandomNumberGenerator.new()
		r.seed = hash([gen.world_seed, "monsters", chunk.x, chunk.y])
		var density: Dictionary = Combat.monster_data().get("density", {})
		var d := float(density.get(WorldGenerator.BIOME_KEYS[gen.biome_at(center)], 0.5))
		var count := int(d) + (1 if r.randf() < d - int(d) else 0)
		for i in count:
			out.append({"id": Vector3i(chunk.x, chunk.y, i), "chunk": chunk})
	# Locations whose centre is in this chunk bring their own garrison (and boss).
	var area := Rect2i(chunk * size, Vector2i(size, size))
	for p in gen.pois.pois_in_rect(area):
		if not area.has_point(p["center"]) or (p["monsters"] as Dictionary).is_empty():
			continue
		for i in int(p["monster_count"]):
			out.append({"id": Vector3i(chunk.x, chunk.y, 100 + i), "chunk": chunk, "poi": p, "kind": ""})
		if String(p["boss"]) != "":
			out.append({"id": Vector3i(chunk.x, chunk.y, 199), "chunk": chunk, "poi": p, "kind": p["boss"], "boss": true})
	_slot_cache[chunk] = out
	return out


## Dungeon rooms whose centre is in this chunk get monsters by size (none in the
## arrival room); the boss room gets the dungeon's boss.
func _dungeon_slots(chunk: Vector2i) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var area := Rect2i(chunk * world.chunk_size, Vector2i(world.chunk_size, world.chunk_size))
	var at := Dungeons.locate(area.get_center())
	var lay := world.generator.dungeons.level(at["region"], at["level"])
	if lay.is_empty():
		return out
	var spec: Dictionary = (Dungeons.data()["types"] as Dictionary).get(lay["type"], {})
	var per := float(Dungeons.data().get("tiles_per_monster", 45))
	var rooms: Array = lay["rooms"]
	for ri in range(1, rooms.size()):
		var room: Rect2i = rooms[ri]
		if not area.has_point(room.get_center()):
			continue
		var n := maxi(1, roundi(room.get_area() / per))
		for i in n:
			out.append({"id": Vector3i(chunk.x, chunk.y, ri * 10 + i), "chunk": chunk, "room": room,
				"kinds": spec.get("monsters", {}), "kind": "", "level": at["level"]})
		if room == lay["boss_room"] and String(spec.get("boss", "")) != "":
			out.append({"id": Vector3i(chunk.x, chunk.y, 999), "chunk": chunk, "room": room,
				"kinds": {}, "kind": spec["boss"], "level": at["level"], "boss": true, "region": at["region"]})
	return out


## A random open spot in a slot's area and a monster kind for it: {cell, kind}, or {} if
## no spot was found this time.
func roll_spawn(slot: Dictionary) -> Dictionary:
	var gen := world.generator
	var size := world.chunk_size
	var chunk: Vector2i = slot["chunk"]
	var poi: Dictionary = slot.get("poi", {})
	if slot.has("room"):
		var room: Rect2i = slot["room"]
		if bool(slot.get("boss", false)):
			var picked := _pick_boss_room_cell(room, gen)
			if picked.is_empty():
				return {}
			var kind: String = slot["kind"] if String(slot["kind"]) != "" else _pick_weighted(slot["kinds"])
			return {"cell": picked[0], "kind": kind, "level": slot["level"]}
		for _try in 12:
			var c := room.position + Vector2i(_rng.randi_range(0, room.size.x - 1), _rng.randi_range(0, room.size.y - 1))
			if not gen.is_walkable(c) or (hero != null and Vector2(c - hero.cell).length() < 6.0):
				continue
			var kind: String = slot["kind"] if String(slot["kind"]) != "" else _pick_weighted(slot["kinds"])
			return {"cell": c, "kind": kind, "level": slot["level"]}
		return {}
	for _try in 12:
		var c: Vector2i
		if poi.is_empty():
			c = chunk * size + Vector2i(_rng.randi_range(0, size - 1), _rng.randi_range(0, size - 1))
			if not gen.pois.poi_at(c).is_empty():
				continue  # locations have their own garrisons
		else:
			var rect: Rect2i = poi["rect"]
			c = rect.position + Vector2i(_rng.randi_range(1, rect.size.x - 2), _rng.randi_range(1, rect.size.y - 2))
		if not gen.is_walkable(c) or gen.town.edge_distance(c) >= -8.0 or gen.is_safe(c):
			continue
		if not poi.is_empty():
			if hero != null and Vector2(c - hero.cell).length() < 12.0:
				continue
			var kind: String = slot["kind"] if String(slot["kind"]) != "" else _pick_weighted(poi["monsters"])
			return {"cell": c, "kind": kind}
		if hero != null and Vector2(c - hero.cell).length() < 12.0:
			continue  # never pop in right next to the hero
		var kind := Combat.pick_monster(WorldGenerator.BIOME_KEYS[gen.biome_at(c)], _rng.randf())
		if kind != "":
			return {"cell": c, "kind": kind}
	return {}


func _pick_boss_room_cell(room: Rect2i, gen: WorldGenerator) -> Array[Vector2i]:
	var tiers: Array[Rect2i] = []
	if room.size.x >= 5 and room.size.y >= 5:
		tiers.append(room.grow(-2))
	if room.size.x >= 3 and room.size.y >= 3:
		tiers.append(room.grow(-1))
	tiers.append(room)
	var center := room.get_center()
	for rect: Rect2i in tiers:
		var valid: Array[Vector2i] = []
		var best_d2 := 1_000_000_000
		for y in range(rect.position.y, rect.end.y):
			for x in range(rect.position.x, rect.end.x):
				var c := Vector2i(x, y)
				if not gen.is_walkable(c) or (hero != null and Vector2(c - hero.cell).length() < 6.0):
					continue
				valid.append(c)
				var d := c - center
				var d2 := d.x * d.x + d.y * d.y
				if d2 < best_d2:
					best_d2 = d2
		if valid.is_empty():
			continue
		var near_best: Array[Vector2i] = []
		for c: Vector2i in valid:
			var d := c - center
			if d.x * d.x + d.y * d.y <= best_d2 + 2:
				near_best.append(c)
		return [near_best[_rng.randi_range(0, near_best.size() - 1)]]
	return []


func _pick_weighted(table: Dictionary) -> String:
	var total := 0.0
	for k: String in table:
		total += float(table[k])
	var x := _rng.randf() * total
	for k: String in table:
		x -= float(table[k])
		if x < 0.0:
			return k
	return table.keys()[0]


## A random respawn delay in seconds (respawn_range in data/combat.json).
func respawn_delay() -> float:
	var r: Array = Combat.data().get("respawn_range", [30, 600])
	return _rng.randf_range(float(r[0]), float(r[1]))


## Living monsters within `radius` tiles of `cell`.
func monsters_near(cell: Vector2i, radius: float) -> Array[Monster]:
	var out: Array[Monster] = []
	for m: Monster in _alive.values():
		if is_instance_valid(m) and m.is_alive() and Vector2(m.cell - cell).length() <= radius:
			out.append(m)
	return out


func alive_count() -> int:
	return _alive.size()


func _process(delta: float) -> void:
	_respawn_check -= delta
	if _respawn_check > 0.0 or hero == null:
		return
	_respawn_check = 2.0
	for chunk: Vector2i in world.loaded_chunks():
		for s in slots_for_chunk(chunk):
			_try_spawn(s)


func _on_chunk_loaded(chunk: Vector2i) -> void:
	for s in slots_for_chunk(chunk):
		_try_spawn(s)


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	for s in slots_for_chunk(chunk):
		var m: Monster = _alive.get(s["id"])
		if m != null and is_instance_valid(m):
			m.queue_free()
		_alive.erase(s["id"])


func _try_spawn(slot: Dictionary) -> void:
	var id: Vector3i = slot["id"]
	if bool(slot.get("boss", false)) and Dungeons.beaten_today(world.generator.dungeons.defeated_bosses, id, hero.clock if hero != null else 0.0):
		return  # a boss beaten today is back tomorrow
	if _alive.has(id):
		return
	var now := hero.clock if hero != null else 0.0
	if float(_dead_until.get(id, -1.0)) > now:
		return
	var spawn := roll_spawn(slot)
	if spawn.is_empty():
		return  # try again on the next check
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, spawn["kind"], spawn["cell"], hero, _rng.randi(), int(spawn.get("level", 1)))
	m.spawn_id = id
	m.is_boss = bool(slot.get("boss", false))
	m.boss_region = slot.get("region", Vector2i(-99999, 0))
	m.died.connect(_on_died)
	_alive[id] = m


func _on_died(m: Monster) -> void:
	_alive.erase(m.spawn_id)
	if m.is_boss:
		var today: float = Dungeons.day_of(hero.clock if hero != null else 0.0)
		world.generator.dungeons.defeated_bosses[m.spawn_id] = today
		if m.boss_region != Vector2i(-99999, 0):
			world.generator.dungeons.boss_defeated[m.boss_region] = today
		return
	var now := hero.clock if hero != null else 0.0
	_dead_until[m.spawn_id] = now + respawn_delay()


## Takes in a monster placed by something else (a quest villain), so fights and the
## nearby-monster queries see it. It never respawns.
func adopt(m: Monster, key: String) -> void:
	var id := Vector3i(hash(key) % 100000, 777, 1)
	m.spawn_id = id
	_alive[id] = m
	m.died.connect(_on_died)
