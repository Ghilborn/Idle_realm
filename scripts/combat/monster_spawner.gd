class_name MonsterSpawner
extends Node
## Places monsters in the world. Every 16x16 chunk has a fixed, seed-derived set of
## spawn points (more in dangerous biomes, none in or near town). When a chunk loads, its
## living monsters appear; when it unloads, they're removed. Killed monsters come back
## after `respawn_seconds`, but never pop in right next to the hero.

var world: WorldMap
var hero: Hero

var _alive: Dictionary = {}  # spawn id (Vector3i: chunk x, chunk y, index) -> Monster
var _dead_until: Dictionary = {}  # spawn id -> hero clock time it may respawn
var _spawn_cache: Dictionary = {}  # chunk -> Array[Dictionary] {id, cell, kind}
var _respawn_check := 0.0


func setup(world_map: WorldMap, target: Hero) -> void:
	world = world_map
	hero = target
	world.chunk_loaded.connect(_on_chunk_loaded)
	world.chunk_unloaded.connect(_on_chunk_unloaded)
	for chunk: Vector2i in world.loaded_chunks():
		_on_chunk_loaded(chunk)


## Spawn points of a chunk (deterministic from the world seed).
func spawns_for_chunk(chunk: Vector2i) -> Array[Dictionary]:
	if _spawn_cache.has(chunk):
		return _spawn_cache[chunk]
	var out: Array[Dictionary] = []
	var gen := world.generator
	var size := world.chunk_size
	var rng := RandomNumberGenerator.new()
	rng.seed = hash([gen.world_seed, "monsters", chunk.x, chunk.y])
	var center := chunk * size + Vector2i(size / 2, size / 2)
	var density: Dictionary = Combat.monster_data().get("density", {})
	var d := float(density.get(WorldGenerator.BIOME_KEYS[gen.biome_at(center)], 0.5))
	var count := int(d) + (1 if rng.randf() < d - int(d) else 0)
	for i in count:
		for _try in 10:
			var c := chunk * size + Vector2i(rng.randi_range(0, size - 1), rng.randi_range(0, size - 1))
			if not gen.is_walkable(c) or gen.town.clearing.grow(8).has_point(c):
				continue
			var kind := Combat.pick_monster(WorldGenerator.BIOME_KEYS[gen.biome_at(c)], rng.randf())
			if kind != "":
				out.append({"id": Vector3i(chunk.x, chunk.y, i), "cell": c, "kind": kind})
			break
	_spawn_cache[chunk] = out
	return out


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
		for s in spawns_for_chunk(chunk):
			_try_spawn(s, true)


func _on_chunk_loaded(chunk: Vector2i) -> void:
	for s in spawns_for_chunk(chunk):
		_try_spawn(s, false)


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	for s in spawns_for_chunk(chunk):
		var m: Monster = _alive.get(s["id"])
		if m != null and is_instance_valid(m):
			m.queue_free()
		_alive.erase(s["id"])


func _try_spawn(s: Dictionary, far_from_hero_only: bool) -> void:
	var id: Vector3i = s["id"]
	if _alive.has(id):
		return
	var now := hero.clock if hero != null else 0.0
	if float(_dead_until.get(id, -1.0)) > now:
		return
	if far_from_hero_only and hero != null and Vector2(s["cell"] - hero.cell).length() < 14.0:
		return
	var m := Monster.new()
	world.add_child(m)
	m.setup(world, s["kind"], s["cell"], hero, hash(id))
	m.spawn_id = id
	m.died.connect(_on_died)
	_alive[id] = m


func _on_died(m: Monster) -> void:
	_alive.erase(m.spawn_id)
	var now := hero.clock if hero != null else 0.0
	_dead_until[m.spawn_id] = now + float(Combat.data().get("respawn_seconds", 300))
