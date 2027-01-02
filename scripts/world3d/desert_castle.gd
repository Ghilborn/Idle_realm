class_name DesertCastle
extends RefCounted
## The castle of a desert city: its grey stone outside takes the hue of sandstone, as the city walls have (S5-36; the owner, 1 January 2027: "yes on making
## castle sandstone. It can just be rehued like the walls"). Its shape, its rooms and all its light stay. Green towns keep their grey. --desertcastle=0: grey.

static var on := -1  # 0 or 1 once it is known
static var _stones := {}


static func wanted() -> bool:
	if on < 0:
		on = int(not "--desertcastle=0" in OS.get_cmdline_user_args())
	return on == 1


static func hues(b: Dictionary) -> bool:
	return wanted() and String(b.get("type", "")) == "castle" and b.has("set") and DesertCity.is_house(b)


## What this part of it wears; null: what it always wears (its rooms; statues and plants, which have pictures of their own).
static func stone(id: String, plan: String, swap: bool, part: String) -> ShaderMaterial:
	if part.begins_with("in_") or part.begins_with("up_in_") or SetLibrary.TWINS.has(part.right(2)):
		return null
	var m := SetLibrary.material(id, plan, swap, part)
	if not _stones.has(m):
		var own := m.duplicate() as ShaderMaterial
		own.set_shader_parameter("stone_hue", DesertCity.hue())
		own.set_shader_parameter("dressed", true)
		if _stones.size() > 24:
			_stones.clear()
		_stones[m] = own
	return _stones[m]
