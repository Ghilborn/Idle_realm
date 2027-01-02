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

## Bump when the meaning of a cached table changes (the data files and the world-making scripts are hashed
## into the key already).
const CACHE_VERSION := 3
## Data files that play no part in making the world: changing one keeps every player's cache. A new file
## counts until it is listed here.
const DATA_IGNORED: Array[String] = ["acts", "archetypes", "art", "city_plots", "combat", "cooking", "gear", "hero", "horses",
	"fishing", "fishing_chat", "fishing_rod_tips", "fishing_show", "foraging", "housing", "items", "land", "life", "loading_tips", "log", "looks", "magic", "monsters", "nav", "quests", "recipes", "resources", "sailing", "shops",
	"skills", "specials", "spell_aura", "spells", "stats", "sway", "town", "trade", "traits", "water"]
## The scripts that make what is cached (under res://scripts/world/): a change to one makes old caches stale.
const WORLD_SCRIPTS: Array[String] = ["world_generator", "continent_layout", "mountains", "water_system", "world_sites", "town_shapes",
	"roads", "pois", "dungeons", "settlement/settlement_town", "settlement/town_market", "heights", "desert_oases", "desert_dunes", "settlement/settlement",
	"settlement/settlement_layout", "settlement/settlement_site", "settlement/light_plan", "settlement/site_sampler", "settlement/lot_splitter",
	"settlement/fortifications", "settlement/waterfront", "settlement/street_network", "settlement/building_shape",
	"settlement/island_shape", "settlement/island_curve", "settlement/interior_layout", "settlement/room_sets",
	"roof_plan", "../world3d/set_catalogue", "../world3d/house_shapes"]
const MAGIC := "IRWC"
const EXT := ".world"

static var _data_hash := 0


## Where a character's cache lives.
static func path_for(save_path: String) -> String:
	return save_path.get_basename() + EXT


## What a cache must match to be used for a world of this seed (call after the statics are set: biome scale, layout version).
## `gen`: the key of that world as it was made (its own biome scale, layout version, continent version and size), not of the statics now:
## a test may make a world with other statics and set them back before the world is saved.
static func key_for(seed_value: int, gen: WorldGenerator = null) -> Dictionary:
	var sc := WorldGenerator.biome_scale if gen == null else gen._scale
	var cv := WorldGenerator.continent_version if gen == null else gen._continent_version
	var ws := WorldGenerator.world_size if gen == null else gen._world_size
	var key := {"v": CACHE_VERSION, "seed": seed_value, "scale": sc, "layout": BuildingShape.layout_version if gen == null else gen._layout_version,
		"continent_version": cv, "world_size": ws, "data": _hash_of_data()}
	if SettlementLayout.farms_of_sets():
		key["farms"] = 1
	if SetCatalogue.in_towns():
		key["sets"] = hash(SetCatalogue.ids())  # (finished buildings have other doors: the ways to the services differ)
	if HouseShapes.on():
		key["shapes"] = 1  # (bays and chimneys outside are solid)
	if WaysideLayer.wanted():
		key["wayside"] = 1  # (what stands by the roads is solid)
	if DesertShapes.wanted():
		key["desert_shapes"] = 1
	if Pois.camps_wanted():
		key["camps"] = 1
	if WoodLayer.wanted():
		key["woods"] = 1  # (fewer trees in a dense wood)
	if LandPonds.wanted():
		key["ponds"] = 1
		if LandBrooks.wanted():
			key["brooks"] = 1
	if OasisLayer.wanted():
		key["oases"] = 1  # (more palms, and camps that are solid)
	return key


static func _hash_of_data() -> int:
	if _data_hash != 0:
		return _data_hash
	var h := 17
	for dir in ["res://data", "res://data/settlement", "res://data/world3d/sets", "res://data/world3d/kit"]:  # (nothing else of data/world3d: a change of the light must not cost the caches)
		var d := DirAccess.open(dir)
		if d == null:
			continue
		var files := Array(d.get_files())
		files.sort()
		for f: String in files:
			if f.ends_with(".json") and not DATA_IGNORED.has(f.get_basename()):
				h = hash([h, f, FileAccess.get_file_as_string(dir + "/" + f).hash()])
	h = hash([h, TownMarket.times("stall_wagon")])  # (a wagon of another size takes other room on the square)
	for name: String in WORLD_SCRIPTS:
		var path := ("res://scripts/world/%s.gd" % name).simplify_path()
		if not FileAccess.file_exists(path):
			path += "c"  # (an exported game holds the compiled .gdc)
		h = hash([h, name, FileAccess.get_md5(path)])
	_data_hash = h if h != 0 else 1
	return _data_hash


# --- what is cached ---------------------------------------------------------------------------------------

## The tables: [name, object, property, lock or null, deep]. `deep` where the table's values are changed after they are
## stored (the roads grow); the others only gain entries, so a shallow copy is a safe snapshot.
static func tables(gen: WorldGenerator) -> Array:
	var out: Array = []
	var sl: Mutex = gen._sites_lock
	out.append(["gen.home_layout", gen, "home_layout", null, false])
	out.append(["gen.home_relief", gen, "home_relief", null, false])
	out.append(["gen.home_fields", gen, "home_fields", null, false])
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
	LoadDetail.note("Reading the world cache " + path.get_file())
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


static func encode(tables_data: Dictionary, seed_value: int, key: Dictionary = {}) -> PackedByteArray:
	var raw := var_to_bytes({"key": key if not key.is_empty() else key_for(seed_value), "tables": tables_data})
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


# --- worlds shared between tests (dev: tests/run_tests.gd, tools/warm_test_cache.gd) ------------------------------

## Folder of the test world cache (env IDLEREALM_TEST_CACHE, set by tools/check.ps1: kept from run to run in
## .godot/test_worlds, or a fresh folder per run with -ColdCache). Empty = every test makes its worlds the long way.
## A file's name holds its whole key (the data and world-script hash too), so a change to them starts new files.
static var test_dir := OS.get_environment("IDLEREALM_TEST_CACHE")
static var share_on := true  # the runner turns it off for tests that must see a world made from nothing
## The runner sets it for tests that compare two worlds of one seed: their second world of a seed is made from nothing.
## Otherwise a second world of a seed comes from the cache too.
static var again_cold := true
static var _asked: Dictionary = {}  # seeds this test has asked for
static var _kept: Array = []  # [WorldGenerator, was it made from a cache]


static func test_file(seed_value: int, gen: WorldGenerator = null) -> String:
	var k := key_for(seed_value, gen)
	return "%s/s%d_b%d_l%d_c%d_w%d_h%08x%s.world" % [test_dir, seed_value, int(k["scale"]), int(k["layout"]),
		int(k["continent_version"]), int(k["world_size"]), int(k["data"]) & 0xFFFFFFFF, "_sets" if k.has("sets") else ""]


## `WorldGenerator.new(seed, cfg)` for tests: made from the test world cache when there is one (the same world, see
## WorldCache). A second world of a seed in a test that compares worlds (`again_cold`) is made from nothing.
static func shared(seed_value: int, cfg: Dictionary) -> WorldGenerator:
	var t0 := Time.get_ticks_usec()
	if test_dir == "" or not share_on or (again_cold and _asked.has(seed_value)):
		var cold := WorldGenerator.new(seed_value, cfg)
		_count("again" if _asked.has(seed_value) and share_on and test_dir != "" else "scratch", t0)
		return cold
	_asked[seed_value] = true
	var data := read(test_file(seed_value), seed_value)
	var gen := WorldGenerator.new(seed_value, cfg, data)
	_count("cached" if not data.is_empty() else "scratch", t0)
	_kept.append(gen)
	return gen


## Test profiling (the runner prints it per test, then clears it): worlds made by `shared`, from scratch or from the
## cache, or from scratch as a second world of a seed: {"scratch"/"cached"/"again": [count, usec]}. Only the making
## itself; what a world works out later counts
## where it happens.
static var made: Dictionary = {}


static func _count(kind: String, t0: int) -> void:
	var c: Array = made.get(kind, [0, 0])
	made[kind] = [int(c[0]) + 1, int(c[1]) + Time.get_ticks_usec() - t0]


## After a test: what its worlds learnt goes into the test-run cache when it is more than the file holds.
static func share_save() -> void:
	var gens := _kept
	_kept = []
	_asked = {}
	for gen: WorldGenerator in gens:
		save_shared(gen)


static func save_shared(gen: WorldGenerator) -> void:
	if test_dir == "":
		return
	DirAccess.make_dir_recursive_absolute(test_dir)
	var file := test_file(gen.world_seed, gen)
	var part := "%s.%d.tmp" % [file, OS.get_process_id()]
	var w := Writer.new(gen, part)
	var t0 := Time.get_ticks_msec()
	while not w.step():
		if Time.get_ticks_msec() - t0 > 60000:
			break
		OS.delay_msec(1)
	var done := w.done
	w.release()
	if not done:
		DirAccess.remove_absolute(part)
		return
	var old := FileAccess.get_file_as_bytes(file).size() if FileAccess.file_exists(file) else 0
	if FileAccess.get_file_as_bytes(part).size() > old:
		DirAccess.rename_absolute(part, file)
	else:
		DirAccess.remove_absolute(part)


static func delete(save_path: String) -> void:
	var p := path_for(save_path)
	if FileAccess.file_exists(p):
		DirAccess.remove_absolute(p)


# --- taking the copy, a table a frame -----------------------------------------------------------------------

class Writer extends RefCounted:
	var gen: WorldGenerator
	var path: String
	var seed_value: int
	var key: Dictionary  # the world's own cache key (see key_for)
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
		key = WorldCache.key_for(seed_value, generator)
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
			var k := key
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
				WorldCache.write_bytes(p, WorldCache.encode(got, sv, k)), "world cache")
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
