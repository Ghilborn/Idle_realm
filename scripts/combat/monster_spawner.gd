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
## When on (main.gd, after the first load), a chunk's slots are tried a few a frame by spawn_step
## instead of all at once as it loads (100-500 ms a chunk on new ground). Tests leave it off.
var slice_spawns := false
const SPAWN_BUDGET_USEC := 3000
var _queue: Array[Vector2i] = []  # loaded chunks whose slots are still to be tried
var _pending: Array[Dictionary] = []  # slots of the chunk being worked on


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
		var d := float(density.get(spawn_key(gen, center), 0.5))
		var count := int(d) + (1 if r.randf() < d - int(d) else 0)
		for i in count:
			out.append({"id": Vector3i(chunk.x, chunk.y, i), "chunk": chunk})
	# Locations whose centre is in this chunk bring their own garrison (and boss).
	var area := Rect2i(chunk * size, Vector2i(size, size))
	for p in gen.pois.pois_in_rect(area):
		if not area.has_point(p["center"]):
			continue
		var mlist: Array = p.get("monster_list", [])
		if not mlist.is_empty():
			for i in mlist.size():
				out.append({"id": Vector3i(chunk.x, chunk.y, 100 + i), "chunk": chunk, "poi": p, "kind": String(mlist[i])})
		elif not (p["monsters"] as Dictionary).is_empty():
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
	var kinds: Dictionary = spec.get("monsters", {})
	var boss_kind := String(spec.get("boss", ""))
	if kinds.is_empty() and boss_kind == "":
		return out
	var per := float(Dungeons.data().get("tiles_per_monster", 45))
	var rooms: Array = lay["rooms"]
	for ri in range(1, rooms.size()):
		var room: Rect2i = rooms[ri]
		if not area.has_point(room.get_center()):
			continue
		if not kinds.is_empty():
			var n := maxi(1, roundi(room.get_area() / per))
			if room == lay["boss_room"] and boss_kind != "":
				n = mini(n, 3)  # Keep colossal boss caverns focused on the boss fight (at most 3 escorts).
			for i in n:
				out.append({"id": Vector3i(chunk.x, chunk.y, ri * 10 + i), "chunk": chunk, "room": room,
					"kinds": kinds, "kind": "", "level": at["level"]})
		if room == lay["boss_room"] and boss_kind != "":
			out.append({"id": Vector3i(chunk.x, chunk.y, 999), "chunk": chunk, "room": room,
				"kinds": {}, "kind": boss_kind, "level": at["level"], "boss": true, "region": at["region"]})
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
	# Fort Bandit Captain boss spawns inside the enterable Barracks interior (fallback to courtyard).
	var fort_barracks_rect := Rect2i()
	if not poi.is_empty() and String(poi.get("type", "")) == "fort":
		var barracks := {}
		for b: Dictionary in poi.get("buildings", []):
			if b.has("interior") and String(b.get("id", "")) == "barracks":
				barracks = b
				fort_barracks_rect = b["rect"]
				break
		if bool(slot.get("boss", false)) and not barracks.is_empty():
			var interior: Rect2i = barracks["interior"]
			var inside_door: Vector2i = barracks.get("inside", Vector2i(-99999, -99999))
			var entry_room := {}
			var blay := Interiors.layout_of(barracks)
			if not blay.is_empty():
				for rm: Dictionary in (blay["floors"][0] as Dictionary).get("rooms", []):
					var rcells: Array = rm.get("cells", [])
					if inside_door in rcells:
						for rc: Vector2i in rcells:
							entry_room[rc] = true
						break
			var chest_cells := {}
			for ch: Dictionary in poi.get("chests", []):
				chest_cells[ch["cell"]] = true
			var entry_preferred: Array[Vector2i] = []
			var preferred: Array[Vector2i] = []
			var fallback: Array[Vector2i] = []
			for iy in range(interior.position.y, interior.end.y):
				for ix in range(interior.position.x, interior.end.x):
					var ic := Vector2i(ix, iy)
					if not gen.is_walkable(ic):
						continue
					if hero != null and Vector2(ic - hero.cell).length() < 4.0:
						continue
					fallback.append(ic)
					if ic != inside_door and not chest_cells.has(ic):
						preferred.append(ic)
						if entry_room.has(ic):
							entry_preferred.append(ic)
			var pool := entry_preferred if not entry_preferred.is_empty() else (preferred if not preferred.is_empty() else fallback)
			if not pool.is_empty():
				var picked := pool[_rng.randi_range(0, pool.size() - 1)]
				return {"cell": picked, "kind": String(slot["kind"])}
	for _try in 12:
		var c: Vector2i
		if poi.is_empty():
			c = chunk * size + Vector2i(_rng.randi_range(0, size - 1), _rng.randi_range(0, size - 1))
			if not gen.pois.poi_at(c).is_empty():
				continue  # locations have their own garrisons
		elif String(poi.get("type", "")) == "fort" and not bool(slot.get("boss", false)):
			var fc: Vector2i = poi["center"]
			var fr: int = int(poi["radius"])
			var inner := Rect2i(fc - Vector2i(fr - 1, fr - 1), Vector2i(fr * 2 - 1, fr * 2 - 1))
			c = inner.position + Vector2i(_rng.randi_range(0, inner.size.x - 1), _rng.randi_range(0, inner.size.y - 1))
			if fort_barracks_rect.has_area() and fort_barracks_rect.has_point(c):
				continue  # keep regular courtyard bandits strictly inside fort walls and outside Barracks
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
		var kind := Combat.pick_monster(spawn_key(gen, c), _rng.randf())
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
	if slice_spawns and hero != null:
		spawn_step()
	_respawn_check -= delta
	if _respawn_check > 0.0 or hero == null:
		return
	_respawn_check = 2.0
	for chunk: Vector2i in world.loaded_chunks():
		if slice_spawns:
			_enqueue(chunk)
			continue
		for s in slots_for_chunk(chunk):
			_try_spawn(s)


func _enqueue(chunk: Vector2i) -> void:
	if not _queue.has(chunk):
		_queue.append(chunk)


## Works on the queued chunks for about `budget_usec`: nearest the hero first, a slot at a time.
## True once nothing is left.
func spawn_step(budget_usec: int = SPAWN_BUDGET_USEC) -> bool:
	var t0 := Time.get_ticks_usec()
	while Time.get_ticks_usec() - t0 < budget_usec:
		if not _pending.is_empty():
			var slot: Dictionary = _pending.pop_front()
			if _prewarm_slot(slot):  # (a kind's sprite sheets were made: 100-400 ms, a frame to itself)
				_pending.push_front(slot)
				return false
			_try_spawn(slot)
			continue
		if _queue.is_empty():
			return true
		var best := 0
		var from := hero.cell if hero != null else Vector2i.ZERO
		for i in range(1, _queue.size()):
			if Vector2(_queue[i] * world.chunk_size - from).length_squared() < Vector2(_queue[best] * world.chunk_size - from).length_squared():
				best = i
		var chunk := _queue[best]
		_queue.remove_at(best)
		if world.is_chunk_loaded(chunk):
			_pending.assign(slots_for_chunk(chunk))
	return _queue.is_empty() and _pending.is_empty()


## The monster kinds a slot may roll.
func _slot_kinds(slot: Dictionary) -> Array:
	var out: Array = []
	if String(slot.get("kind", "")) != "":
		out.append(String(slot["kind"]))
	if slot.has("poi"):
		out.append_array(((slot["poi"] as Dictionary).get("monsters", {}) as Dictionary).keys())
	elif slot.has("room"):
		out.append_array((slot.get("kinds", {}) as Dictionary).keys())
	else:
		var size := world.chunk_size
		var c: Vector2i = slot["chunk"]
		out.append_array(_biome_kinds(c * size + Vector2i(size / 2, size / 2)))
	return out


## The kinds that may spawn in the chunk round `cell`: its biome's, plus the beach's when the chunk reaches a beach.
func _biome_kinds(cell: Vector2i) -> Array:
	var biomes: Dictionary = Combat.monster_data().get("biomes", {})
	var gen := world.generator
	var out: Array = (biomes.get(WorldGenerator.BIOME_KEYS[gen.biome_at(cell)], {}) as Dictionary).keys()
	var h := world.chunk_size / 2
	for off: Vector2i in [Vector2i.ZERO, Vector2i(-h, -h), Vector2i(h, -h), Vector2i(-h, h), Vector2i(h, h)]:
		if spawn_key(gen, cell + off) == "beach":
			for k in (biomes.get("beach", {}) as Dictionary).keys():
				if not out.has(k):
					out.append(k)
			break
	return out


## The monster table a cell spawns from: "beach" on a beach (when data/monsters.json has one), else its biome's key.
static func spawn_key(gen: WorldGenerator, cell: Vector2i) -> String:
	if gen.continent != null and (Combat.monster_data().get("biomes", {}) as Dictionary).has("beach") and gen.continent.is_beach(cell):
		return "beach"
	return WorldGenerator.BIOME_KEYS[gen.biome_at(cell)]


## Makes the sprite sheets of the first kind of `slot` that has none yet; true if one was made.
func _prewarm_slot(slot: Dictionary) -> bool:
	return _prewarm_kinds(_slot_kinds(slot))


func _prewarm_kinds(kinds: Array) -> bool:
	for kind: String in kinds:
		var def := Combat.monster_def(kind)
		if def.is_empty():
			continue
		var spec := Monster.resolve_sprite_spec(def)
		var body: Array[String] = spec["layers"]
		var cols := int(spec["columns"])
		var weapon := String(def.get("weapon", ""))
		var key := HeroSprites._look_key(body, weapon, cols)
		if HeroSprites.is_ready(key):
			continue
		if DisplayServer.get_name() == "headless":
			HeroSprites.build_cached(body, weapon, cols)
			return true
		# A sheet takes 100-700 ms: composed on a worker thread (one at a time) while the game goes on.
		if _sheet_job < 0 and HeroSprites.bring(body, weapon, cols):
			_sheet_job = ThreadJobs.start(func() -> void:
				var frames := HeroSprites.build(body, weapon, cols)
				_sheet_made.call_deferred(key, frames), "monster sheet")
		return true
	return false


var _sheet_job := -1


func _sheet_made(key: String, frames: SpriteFrames) -> void:
	HeroSprites._cache[key] = frames
	HeroSprites.put_away()
	for l in key.get_slice("|", 0).split(","):
		HeroSprites.release_layer(l)  # (its pages, 44 MB as pixels)
	HeroSprites.let_go()
	ThreadJobs.wait(_sheet_job)
	_sheet_job = -1


## For a jump: makes the sheets of the monsters that live round `cell`, one kind a call. True when all are.
func prewarm_near(cell: Vector2i) -> bool:
	var kinds: Array = []
	var size := world.chunk_size
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			for k in _biome_kinds(cell + Vector2i(dx, dy) * size):
				if not kinds.has(k):
					kinds.append(k)
	return not _prewarm_kinds(kinds)


func pending_chunks() -> int:
	return _queue.size() + (1 if not _pending.is_empty() else 0)


func _on_chunk_loaded(chunk: Vector2i) -> void:
	if slice_spawns:
		_enqueue(chunk)
		return
	for s in slots_for_chunk(chunk):
		_try_spawn(s)


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	_queue.erase(chunk)
	_pending.assign(_pending.filter(func(sl: Dictionary) -> bool: return sl["chunk"] != chunk))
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
