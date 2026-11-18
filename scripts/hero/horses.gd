class_name Horses
extends RefCounted
## Horses (data/horses.json): breeds, prices, and what a hero's horse is like.
## A hero's horse is a Dictionary {breed, name, coat (Color html), coat_name, bond}.

const PATH := "res://data/horses.json"
static var _data: Dictionary = {}


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(PATH)
	return _data


static func breed(id: String) -> Dictionary:
	return (data()["breeds"] as Dictionary).get(id, {})


## The best breed the hero can afford with `budget` gold ("" for none).
static func best_affordable(budget: int) -> String:
	var best := ""
	var best_price := -1
	var breeds: Dictionary = data()["breeds"]
	for id: String in breeds:
		var p := int(breeds[id]["price"])
		if p <= budget and p > best_price:
			best = id
			best_price = p
	return best


static func cheapest_price() -> int:
	var low := 1 << 30
	for b: Dictionary in (data()["breeds"] as Dictionary).values():
		low = mini(low, int(b["price"]))
	return low


## A new horse of a breed, with a name and coat.
static func make(breed_id: String, rng: RandomNumberGenerator) -> Dictionary:
	var coats: Array = data()["coats"]
	var coat: Array = coats[rng.randi_range(0, coats.size() - 1)]
	var names: Array = data()["names"]
	return {"breed": breed_id, "name": String(names[rng.randi_range(0, names.size() - 1)]),
		"coat": String(coat[1]), "coat_name": String(coat[0]), "bond": 0.0, "where": "hero"}


## Pace when ridden (x walking speed).
static func speed(horse: Dictionary) -> float:
	if horse.is_empty():
		return 1.0
	return float(breed(String(horse["breed"])).get("speed", 1.3)) + float(data().get("bond_speed", 0.1)) * float(horse.get("bond", 0.0))


## "Clover, a Bay Pony".
static func describe(horse: Dictionary) -> String:
	if horse.is_empty():
		return ""
	return "%s, a %s %s" % [horse["name"], String(horse.get("coat_name", "")), String(breed(String(horse["breed"])).get("name", "horse"))]


## The voxel sheet of a horse: its breed in its coat (tools/blender/voxel_animal_sheets.py "h_<breed>_<coat>").
const COAT_KEYS := {"Bay": "bay", "Black": "black", "Chestnut": "chestnut", "Grey": "dapple", "Dun": "dun", "Palomino": "palomino", "White": "white"}


static func sheet(horse: Dictionary) -> String:
	var layer := "horse_%s_%s" % [String(horse.get("breed", "riding_horse")), String(COAT_KEYS.get(String(horse.get("coat_name", "Bay")), "bay"))]
	return layer if HeroSprites.has_layer(layer) else "animal_mount"
