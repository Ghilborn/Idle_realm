class_name WorldCache
extends RefCounted
## A world cache (next to the character's save, "<save>.world"): the expensive memo tables a world fills in from its
## seed (the biome sites, lakes and rivers, the planned cities and towns, the trade roads and every road routed so far).
## They are pure functions of the seed and the data files, so a world rebuilt from them is the same world, only made
## in a fraction of the time. A missing, corrupt or stale file (other seed, biome scale, layout version, data files or
## CACHE_VERSION) is ignored and the world is made the long way; the game then writes a fresh one.
##
## Reading and writing happen on worker threads. `Writer` takes the copy a table a frame on the main thread (so that
## no frame stalls and nothing changes under the worker), then encodes and writes on a worker (ThreadJobs).

## Bump when the meaning of a cached table changes (the data files are hashed into the key already).
const CACHE_VERSION := 1
const MAGIC := "IRWC"
const EXT := ".world"

static var _data_hash := 0


## Where a character's cache lives.
static func path_for(save_path: String) -> String:
	return save_path.get_basename() + EXT


## What a cache must match to be used for a world of this seed (call after the statics are set: biome scale, layout version).
static func key_for(seed_value: int) -> Dictionary:
	return {"v": CACHE_VERSION, "seed": seed_value, "scale": WorldGenerator.biome_scale, "layout": BuildingShape.layout_version,
		"data": _hash_of_data()}


static func _hash_of_data() -> int:
	if _data_hash != 0:
		return _data_hash
	var h := 17
	for dir in ["res://data", "res://data/settlement"]:
		var d := DirAccess.open(dir)
		if d == null:
			continue
		var files := Array(d.get_files())
		files.sort()
		for f: String in files:
			if f.ends_with(".json") and f != "roof_ok.json":  # (roof_ok: art only, and big)
				h = hash([h, f, FileAccess.get_file_as_string(dir + "/" + f).hash()])
	_data_hash = h if h != 0 else 1
	return _data_hash


# --- what is cached ---------------------------------------------------------------------------------------

## The tables: [name, object, property, lock or null, deep]. `deep` where the table's values are changed after they are
## stored (the roads grow); the others only gain entries, so a shallow copy is a safe snapshot.
static func tables(gen: WorldGenerator) -> Array:
	var out: Array = []
	var sl: Mutex = gen._sites_lock
	for p: String in ["_class3_cache", "_nb3", "_sites3", "_cands3", "_region_blocks", "_region_small"]:
		out.append(["gen." + p, gen, p, sl, false])
	if gen.water != null:
		for p: String in ["_cand", "_lakes", "_rivers", "_river_boxes", "_blocks"]:
			out.append(["water." + p, gen.water, p, gen.water._lock, false])
	if gen.sites != null:
		for p: String in ["_candidates", "_plans", "_linked_memo", "_rng_memo", "_slot_memo", "_pair_memo", "_block_memo", "_partner_memo", "_home_roles_memo", "_mine_region_memo", "_mine_entrance_memo"]:
			out.append(["sites." + p, gen.sites, p, gen.sites._lock, false])
		out.append(["sites._home_roles_done", gen.sites, "_home_roles_done", gen.sites._lock, false])
	if gen.roads != null:
		for p: String in ["_net", "_group_net", "_cells"]:
			out.append(["roads." + p, gen.roads, p, null, true])
		for p: String in ["_linked", "_plans", "_ready_regions", "_trade_pts", "_hw_cache", "_hazards"]:
			out.append(["roads." + p, gen.roads, p, null, false])
		out.append(["roads.links", gen.roads, "links", null, true])
	return out


## Puts a read cache into a generator being made: the early tables (before the home city is laid out: biomes, water,
## sites) with `roads` false, the roads once they exist with `roads` true.
static func apply(gen: WorldGenerator, data: Dictionary, roads: bool) -> void:
	for t: Array in tables(gen):
		var name: String = t[0]
		if name.begins_with("roads.") != roads or not data.has(name):
			continue
		var obj: Object = t[1]
		var prop: String = t[2]
		var v: Variant = data[name]
		var lock: Mutex = t[3]
		if lock != null:
			lock.lock()
		if name == "roads.links":
			(obj.get(prop) as Array).assign(v)
		else:
			obj.set(prop, v)
		if lock != null:
			lock.unlock()


# --- file --------------------------------------------------------------------------------------------------

## The cached tables of `path` when it is a valid cache for `seed_value`, else {}.
static func read(path: String, seed_value: int) -> Dictionary:
	if not FileAccess.file_exists(path):
		return {}
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		return {}
	var bytes := f.get_buffer(f.get_length())
	f.close()
	return decode(bytes, seed_value)


static func decode(bytes: PackedByteArray, seed_value: int) -> Dictionary:
	if bytes.size() < 16 or bytes.slice(0, 4).get_string_from_ascii() != MAGIC:
		return {}
	var size := bytes.decode_u32(4)
	var check := bytes.decode_u32(8)
	var body := bytes.slice(12)
	if size == 0 or size > (1 << 30) or int(hash(body) & 0xFFFFFFFF) != check:
		return {}
	var raw := body.decompress(size, FileAccess.COMPRESSION_ZSTD)
	if raw.size() != size:
		return {}
	var v: Variant = bytes_to_var(raw)
	if not (v is Dictionary):
		return {}
	var d: Dictionary = v
	if d.get("key", {}) != key_for(seed_value) or not (d.get("tables", null) is Dictionary):
		return {}
	return d["tables"]


static func encode(tables_data: Dictionary, seed_value: int) -> PackedByteArray:
	var raw := var_to_bytes({"key": key_for(seed_value), "tables": tables_data})
	var body := raw.compress(FileAccess.COMPRESSION_ZSTD)
	var out := PackedByteArray()
	out.resize(12)
	for i in 4:
		out[i] = MAGIC.unicode_at(i)
	out.encode_u32(4, raw.size())
	out.encode_u32(8, int(hash(body) & 0xFFFFFFFF))
	out.append_array(body)
	return out


## Writes the file (a temporary one, renamed: a crash never leaves half a cache).
static func write_bytes(path: String, bytes: PackedByteArray) -> bool:
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		return false
	f.store_buffer(bytes)
	f.close()
	return DirAccess.rename_absolute(tmp, path) == OK


static func delete(save_path: String) -> void:
	var p := path_for(save_path)
	if FileAccess.file_exists(p):
		DirAccess.remove_absolute(p)


# --- taking the copy, a table a frame -----------------------------------------------------------------------

class Writer extends RefCounted:
	var gen: WorldGenerator
	var path: String
	var seed_value: int
	var _tables: Array
	var _i := 0
	var _got: Dictionary = {}
	var _cell_keys: Array = []  # the road cells are copied a few chunks a call
	var _cell_at := -1
	var _marks := -1  # what the roads looked like when the copy began: a copy over which they changed is begun again
	var _later: Array = []  # the big locked tables: copied on the worker (a copy of one takes ~20 ms)
	var _task := -1
	var done := false

	func _init(generator: WorldGenerator, file_path: String) -> void:
		gen = generator
		path = file_path
		seed_value = generator.world_seed
		_tables = WorldCache.tables(generator)

	func _road_marks() -> int:
		var r: Roads = gen.roads
		return hash([r._linked.size(), r._ready_regions.size(), r._cells.size(), r.links.size(), r._net.size()])

	## One table a call (main thread); true once the file is written.
	func step() -> bool:
		if done:
			return true
		if _i == 0 and _marks < 0 and gen.roads != null:
			_marks = _road_marks()
		if _i < _tables.size():
			if gen.roads != null and gen.roads._busy:
				return false
			var t: Array = _tables[_i]
			var lock: Mutex = t[3]
			if t[0] == "roads._cells":
				var src: Dictionary = gen.roads._cells
				if _cell_at < 0:
					_cell_keys = src.keys()
					_cell_at = 0
					_got["roads._cells"] = {}
				var out: Dictionary = _got["roads._cells"]
				var stop := mini(_cell_at + 24, _cell_keys.size())
				while _cell_at < stop:
					var k: Variant = _cell_keys[_cell_at]
					out[k] = (src[k] as Dictionary).duplicate(true)
					_cell_at += 1
				if _cell_at >= _cell_keys.size():
					_i += 1
				return false
			if lock != null and not bool(t[4]):
				_later.append(t)
				_i += 1
				return false
			if lock != null:
				lock.lock()
			var v: Variant = (t[1] as Object).get(t[2])
			if v is Dictionary or v is Array:
				v = v.duplicate(bool(t[4]))
			if lock != null:
				lock.unlock()
			_got[t[0]] = v
			_i += 1
			return false
		if _task < 0:
			if gen.roads != null and _road_marks() != _marks:  # (the hero opened up new roads meanwhile)
				_i = 0
				_marks = -1
				_got = {}
				_later = []
				_cell_at = -1
				return false
			var got := _got
			var p := path
			var sv := seed_value
			var later := _later
			_task = ThreadJobs.start(func() -> void:
				for t: Array in later:
					var l: Mutex = t[3]
					l.lock()
					var v: Variant = (t[1] as Object).get(t[2])
					if v is Dictionary or v is Array:
						v = v.duplicate(false)
					l.unlock()
					got[t[0]] = v
				WorldCache.write_bytes(p, WorldCache.encode(got, sv)), "world cache")
			return false
		if ThreadJobs.is_done(_task):
			ThreadJobs.wait(_task)
			done = true
		return done

	## Drops the generator reference (it holds nothing of this: a cycle-free exit).
	func release() -> void:
		if _task >= 0:
			ThreadJobs.wait(_task)
		gen = null
		_tables = []
		_got = {}
		_later = []
