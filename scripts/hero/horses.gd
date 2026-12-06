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


## What it costs to get a horse back after its rider died: the breed's "return_fee" (for rare breeds), else the common one.
static func return_fee(horse: Dictionary) -> int:
	return int(breed(String(horse.get("breed", ""))).get("return_fee", data().get("return_fee", 1000)))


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


## One voxel sheet for every horse (tools/blender/render_horse.py: stand, walk, gallop); the coat and the mane
## and tail are tinted, and each breed is drawn at its own size.
const SHEET := "horse_voxel"  # the bare horse; manes and saddles are layers worn over it
const MANE := "horse_mane"
const SADDLE_LAYER := "horse_saddle"
const SIZES := {"pony": 0.82, "riding_horse": 0.92, "destrier": 1.02}
const SEAT_HIGH := 62.0  # the saddle's seat above the ground at size 1
const SEAT_BACK := 8.0  # and behind the middle of the horse
## coat name -> [coat, mane and tail]
const COLOURS := {"Bay": ["6a3418", "1c120c"], "Black": ["1c181a", "0c0a0c"], "Chestnut": ["8e3a14", "5a2008"],
	"Grey": ["9c9892", "55524e"], "Dun": ["b08a4c", "3a2a18"], "Palomino": ["cc9a4a", "e8d8ae"], "White": ["dcd8ce", "c8c2b4"]}


static func sheet(_horse: Dictionary) -> String:
	return SHEET if HeroSprites.has_layer(SHEET) else "animal_horse"


## Where a rider's hips are on a horse of this breed facing this way (a HeroSprites row), from its feet.
static func seat(breed_id: String, facing: int) -> Vector2:
	var size := float(SIZES.get(breed_id, 0.92))
	var ang := (facing - 4) * PI / 4.0
	return Vector2(-cos(ang) * SEAT_BACK, -sin(ang) * 0.5 * SEAT_BACK - SEAT_HIGH) * size


## The sheets of a horse, bottom first.
static func layers(saddled: bool) -> Array[String]:
	var out: Array[String] = [SHEET]
	if saddled and HeroSprites.has_layer(SADDLE_LAYER):
		out.append(SADDLE_LAYER)
	if HeroSprites.has_layer(MANE):
		out.append(MANE)
	return out


## Tints for HeroSprites.set_tints: the sheet marks the coat as "armor" and the mane and tail as "hair".
static func tints(coat_name: String) -> Dictionary:
	var c: Array = COLOURS.get(coat_name, COLOURS["Bay"])
	return {"armor": [Color(String(c[0]))], "hair": [Color(String(c[1]))]}


## Colours `sprite` (already showing the horse sheet, fitted) as a horse of this coat and breed.
static func dress(sprite: AnimatedSprite2D, coat_name: String, breed_id: String) -> void:
	HeroSprites.fit(sprite)
	sprite.scale *= float(SIZES.get(breed_id, 1.12))
	HeroSprites.set_tints(sprite, tints(coat_name))
