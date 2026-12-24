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


## The horse is one 3D model (Horse3D): the hero's own is drawn live, the scenery's from the sheets made of the same model
## (tools/bake_horses.gd). Either way the coat and the mane are dyed and each breed has its own size.
const SHEET := "horse"  # stand and walk, bare
const SADDLED_SHEET := "horse_saddled"
## The picture a live horse is drawn in: game pixels across, and from its lower edge to the ground under the horse.
const FRAME := 192.0
const FRAME_FEET := 44.0


static func sheet(saddled: bool) -> String:
	return SADDLED_SHEET if saddled else SHEET


static func size_of(breed_id: String) -> float:
	return float(breed(breed_id).get("size", 0.92))


## Tints for HeroSprites.set_tints: the sheets mark the coat as "armor" and the mane and tail as "hair".
static func tints(coat_name: String) -> Dictionary:
	var dyes: Dictionary = data()["model"]["dyes"]
	var c: Dictionary = dyes.get(coat_name, dyes["Bay"])
	return {"armor": [Color(String(c["coat"]))], "hair": [Color(String(c["mane"]))]}


## Colours `sprite` (already showing a horse sheet) as a horse of this coat and breed.
static func dress(sprite: AnimatedSprite2D, coat_name: String, breed_id: String) -> void:
	HeroSprites.fit(sprite)
	sprite.scale *= size_of(breed_id)
	HeroSprites.set_tints(sprite, tints(coat_name))


## Lays the round shadow picture (`tex_size`) under a horse facing this way: long as the horse, flat on the ground.
static func shadow_place(facing: int, breed_id: String, tex_size: Vector2) -> Transform2D:
	var yaw := (facing - 6) * PI / 4.0
	var ahead := Vector2(sin(-yaw), cos(yaw) * 0.5) * 48.0 * size_of(breed_id)  # half the horse's length on the screen
	var side := Vector2(cos(yaw), sin(yaw) * 0.5) * 17.0 * size_of(breed_id)
	return Transform2D(ahead / (tex_size.x * 0.5), side / (tex_size.y * 0.5), Vector2(0, 1))
