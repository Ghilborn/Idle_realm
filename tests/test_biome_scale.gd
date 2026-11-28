extends RefCounted
## Biome scale (owner request 2026-11-27): new worlds have biome regions ~1,600 tiles across; saves
## made before keep the small patches they were made with (WorldGenerator.biome_scale, saved by SaveGame).

var runner: Object
var PATH := "user://test_save_biome_%d.dat" % OS.get_process_id()


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


## Biome by the OLD rule, from noise made here with the old frequencies (so this does not depend
## on world_gen.json's current numbers).
func _old_biome(seed_value: int, cfg: Dictionary, c: Vector2i) -> int:
	var m := FastNoiseLite.new()
	m.seed = seed_value + 31337
	m.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	m.frequency = 0.0024
	m.fractal_type = FastNoiseLite.FRACTAL_FBM
	m.fractal_octaves = 3
	var r := FastNoiseLite.new()
	r.seed = seed_value + 99991
	r.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	r.frequency = 0.0042
	r.fractal_type = FastNoiseLite.FRACTAL_FBM
	r.fractal_octaves = 2
	var gr := int(cfg["town_grassland_radius"])
	if c.length_squared() <= gr * gr:
		return WorldGenerator.Biome.MEADOW
	if r.get_noise_2d(c.x, c.y) > 0.34:
		return WorldGenerator.Biome.DESERT
	if m.get_noise_2d(c.x, c.y) > 0.12:
		return WorldGenerator.Biome.SWAMP
	return WorldGenerator.Biome.MEADOW


func old_saves_keep_their_biomes() -> void:
	var cfg: Dictionary = runner.get("_world_cfg")
	var seed_value := 7
	# A version-5 save (no biome_scale) migrates to scale 1, and reading it selects that scale.
	var f := FileAccess.open(PATH, FileAccess.WRITE)
	f.store_var({"version": 5, "seed": seed_value, "layout_version": BuildingShape.CURRENT, "world": {}, "hero": {}})
	f.close()
	var d := SaveGame.read(PATH)
	_check(int(d.get("biome_scale", 0)) == 1, "a v5 save is marked as the old biome scale")
	_check(WorldGenerator.biome_scale == 1, "reading it selects the old biome scale")
	var old := WorldGenerator.new(seed_value, cfg)
	var mismatches := 0
	for y in range(-1500, 1500, 25):
		for x in range(-1500, 1500, 25):
			var c := Vector2i(x, y)
			if old.biome_at(c) != _old_biome(seed_value, cfg, c):
				mismatches += 1
	_check(mismatches == 0, "an old save's biomes are unchanged (%d cells differ)" % mismatches)
	# A new game (no save) selects the new scale, which differs from the old.
	SaveGame.delete(PATH)
	SaveGame.read(PATH)
	_check(WorldGenerator.biome_scale == WorldGenerator.BIOME_SCALE_CURRENT, "a new game has the new biome scale")
	var fresh := WorldGenerator.new(seed_value, cfg)
	var diff := 0
	for y in range(-1500, 1500, 25):
		for x in range(-1500, 1500, 25):
			if fresh.biome_at(Vector2i(x, y)) != old.biome_at(Vector2i(x, y)):
				diff += 1
	_check(diff > 100, "the new scale differs from the old one (%d cells)" % diff)
	# A current save keeps what it was saved with.
	f = FileAccess.open(PATH, FileAccess.WRITE)
	f.store_var({"version": SaveGame.VERSION, "seed": seed_value, "layout_version": BuildingShape.CURRENT, "biome_scale": 2, "world": {}, "hero": {}})
	f.close()
	_check(int(SaveGame.read(PATH).get("biome_scale", 0)) == 2 and WorldGenerator.biome_scale == 2, "a current save keeps the new scale")
	SaveGame.delete(PATH)
	# Region size: along a line, biomes change rarely at the new scale.
	var changes := 0
	var prev := fresh.biome_at(Vector2i(-8000, 3000))
	for x in range(-8000, 8000, 20):
		var b := fresh.biome_at(Vector2i(x, 3000))
		if b != prev:
			changes += 1
			prev = b
	_check(changes <= 30, "biome regions are big: %d changes along 16,000 tiles" % changes)
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
