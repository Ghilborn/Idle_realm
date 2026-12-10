class_name ItemColors
extends RefCounted
## The colour an item's name is shown in, by rarity. Gear: its tier (white plain, green uncommon,
## blue magic, yellow rare, purple unique). Gathered resources: by the skill they need, yellow
## for those that open at 60% and purple at 80% or more (the rest plain). Gold: gold.

const PLAIN := Color(0.95, 0.93, 0.85)
const GOLD := Color("f2c14e")
const RESOURCE_YELLOW := Color("ffd84a")
const RESOURCE_PURPLE := Color("c58cff")

static var _required: Dictionary = {}  # resource id -> skill % it needs


static func of(id: String) -> Color:
	if id == "gold":
		return GOLD
	if Gear.is_gear(id):
		var props := Gear.props(id)
		if props.is_empty() or (MagicItems.tier_of(props) == 0 and not Gear.is_unique(id)):
			return PLAIN
		return MagicItems.color_for(props)
	var req := required(id)
	if req >= 80.0:
		return RESOURCE_PURPLE
	if req >= 60.0:
		return RESOURCE_YELLOW
	return PLAIN


## The gathering skill a resource needs (0 for ordinary ones).
static func required(id: String) -> float:
	if _required.is_empty():
		var d := Gathering.data()
		for kind in ["mining", "lumberjacking", "fishing", "foraging"]:
			for it: Dictionary in (d.get(kind, {}) as Dictionary).get("rare", []):
				_required[String(it["id"])] = float(it.get("required", 0))
		_required["_"] = 0.0
	return float(_required.get(id, 0.0))


## "Rare find!", "Magic item!"... for the flourish over the hero's head.
static func caption(id: String) -> String:
	if Gear.is_gear(id):
		var props := Gear.props(id)
		if Gear.is_unique(id):
			return "Unique item!"
		return "%s item!" % MagicItems.tier_name(props).capitalize() if not props.is_empty() else "Found!"
	return "Rare find!"
