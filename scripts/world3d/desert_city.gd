class_name DesertCity
extends RefCounted
## What a city in the desert wears, as the owner said it on 2026-12-27 (docs/plans/world_rebuild/GUIDE.md 1): sand on the ground, desert
## plants, houses of adobe and sandstone, and fieldstone, castles and city walls as they are but with the hue of sandstone. Clay tile roofs
## stay, thatch becomes flat. The numbers: data/world3d/desert_city.json.
## The owner said yes for every desert city on 27 December. Only the 3D view shows it (begin()); --desertcity=0 leaves it out.

const FILE := "res://data/world3d/desert_city.json"

static var on := -1  # 0 or 1 once it is known; tests set it
static var _gen: WeakRef
static var _cfg := {}


static func wanted() -> bool:
	if on < 0:
		on = int(not "--desertcity=0" in OS.get_cmdline_user_args())
	return on == 1 or BuildingShape.layout_version >= 9  # (the towns of version 9 are made by this rule: S3-02)


static func cfg() -> Dictionary:
	if _cfg.is_empty():
		_cfg = JSON.parse_string(FileAccess.get_file_as_string(FILE))
	return _cfg


## The world whose houses are asked for (BuildingKit knows no world). What was reckoned before that is forgotten.
static func begin(gen: WorldGenerator) -> void:
	_gen = weakref(gen)
	if wanted():
		BuildingKit.forget_looks()


## Does this cell lie in the desert, for the city that stands on it?
static func at(gen: WorldGenerator, cell: Vector2i) -> bool:
	return wanted() and not Dungeons.is_dungeon(cell) and not Upstairs.is_upstairs(cell) and gen.biome_at(cell) == WorldGenerator.Biome.DESERT


static func is_house(b: Dictionary) -> bool:
	if not wanted() or _gen == null or not b.has("rect"):
		return false
	var gen: WorldGenerator = _gen.get_ref()
	return gen != null and at(gen, (b.rect as Rect2i).get_center())


## The kinds of wall for a house there, with their shares: `weights` as every other land has them.
static func styles(weights: Dictionary) -> Dictionary:
	var out := {}
	for s: String in weights:
		var to := String((cfg().styles as Dictionary).get(s, s))
		out[to] = float(out.get(to, 0.0)) + float(weights[s])
	return out


## The ground of a town's cell there, for the kind it has in green country.
static func ground(kind: int) -> int:
	return int((cfg().ground as Dictionary).get(str(kind), kind))


## The hue of sandstone for the grey stones, and how much of their own goes (set_lit.gdshader).
static func hue() -> Vector4:
	var h: Array = cfg().stone.hue
	var light := float(cfg().stone.light)
	return Vector4(h[0] * light, h[1] * light, h[2] * light, cfg().stone.share)
