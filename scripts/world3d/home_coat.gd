class_name HomeCoat
extends RefCounted
## The same homes in other walls and roofs (the owner, 1 January 2027: "Repeat house designs is fine, just make sure the exterior style and roof vary."). A finished home keeps its
## shape, its rooms, its furniture, its lamps and their stored light; only the surfaces of its walls and its roof outside are others of the library, as the
## castle of the desert is of sandstone (DesertCastle). Neighbours of one design never wear the same. Green country only. Approved 1 January 2027 ("Varied Street is approved"); --homecoats=0: as before.
## (Houses of the kit round them, as in the desert, were tried first: beside finished houses they look plain.)

const HOMES := ["lane_house", "lane_tall", "lane_corner"]
const STYLES := ["", "brick", "ochre", "boards", "stone"]  # "": its own look
# surface -> the one in its place (GUIDE.md 5.2): 0 plaster, 2 the field stones of the foot; 14, 15, 17 are the roofs of the three homes
const COATS := {
	"brick": {0: 7, 14: 15, 15: 14, 17: 14},
	"ochre": {0: 1, 14: 17, 15: 17, 17: 15},
	"boards": {0: 11, 14: 16, 15: 16, 17: 16},
	"stone": {0: 2, 14: 16, 15: 14, 17: 15},
}
const NEAR := 30.0  # cells

static var on := -1  # 0 or 1 once it is known; tests set it
static var _mats := {}


static func wanted() -> bool:
	if on < 0:
		on = int(not "--homecoats=0" in OS.get_cmdline_user_args())
	return on == 1 and SetCatalogue.in_towns()


static func wears(b: Dictionary) -> bool:
	return String(b.get("coat", "")) != "" and wanted()


## Gives every home of a town its walls: of those that fit the one that its neighbours wear least, above all neighbours of the same design.
static func deal(town: SettlementTown) -> void:
	if not wanted():
		return
	var given: Array = []  # [set, style, centre]
	for b: Dictionary in town.buildings:
		if not String(b.get("set", "")) in HOMES or not b.has("door") or DesertCity.is_house(b):
			continue
		var at := Vector2((b.rect as Rect2i).get_center())
		var best := ""
		var least := INF
		for i in STYLES.size():
			var style: String = STYLES[i]
			var worth := float(posmod(hash([int(b.get("sid", 0)), int(b.get("vseed", 0)), "coat", style]), 1000)) / 4000.0
			for g: Array in given:
				if g[1] == style:
					worth += (3.0 if g[0] == b.set else 1.0) * maxf(0.0, 1.0 - at.distance_to(g[2]) / NEAR) + (0.3 if g[0] == b.set else 0.1)
			if worth < least:
				least = worth
				best = style
		given.append([b.set, best, at])
		if best != "":
			b["coat"] = best


## What this part of it wears; null: what it always wears (its rooms; plants and things, which have pictures of their own).
static func material(style: String, id: String, plan: String, swap: bool, part: String) -> ShaderMaterial:
	if part.begins_with("in_") or part.begins_with("up_in_") or SetLibrary.TWINS.has(part.right(2)):
		return null
	var m := SetLibrary.material(id, plan, swap, part)
	var key := [m, style]
	if not _mats.has(key):
		var own := m.duplicate() as ShaderMaterial
		var drawn := PackedInt32Array(range(64))
		for layer: int in COATS[style]:
			drawn[layer] = COATS[style][layer]
		own.set_shader_parameter("use_skin", true)
		own.set_shader_parameter("skin", drawn)
		if _mats.size() > 64:
			_mats.clear()
		_mats[key] = own
	return _mats[key]
