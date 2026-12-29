class_name House
extends RefCounted
## The hero's house: which deed it was built from, where it stands, what's stored in it
## and what furniture it has. Perks come from the deed (data/housing.json) and furniture.

var deed_id := ""
var rect := Rect2i()
var storage := Inventory.new(0.0)
var furniture: Dictionary = {}  # furniture id -> count
var built_at := 0.0
var side := "+y"  # which visible wall the door is in: "+y" (front-left) or "+x" (front-right); city plots pick the one nearer the street (CityPlots.door_side)
var level := 0  # height level of the ground it stands on (city plots can be raised, 14.7)
var node: Building  # the drawn house (null in headless tests without a map)
var props: Array = []  # garden props standing round the house (PropArt nodes)


func _init(deed: String, where: Rect2i) -> void:
	deed_id = deed
	rect = where
	storage.capacity = capacity()


func def() -> Dictionary:
	return Housing.deed(deed_id)


func tier() -> int:
	return int(def().get("tier", 0))


func kind_name() -> String:
	return String(def().get("name", "House"))


func title(owner_name: String) -> String:
	return "%s's %s" % [owner_name, kind_name()]


## The door, in the middle of the front-left (y = max) wall, like town buildings.
func door() -> Vector2i:
	if side == "+x":
		return Vector2i(rect.end.x - 1, rect.position.y + rect.size.y / 2)
	return Vector2i(rect.position.x + rect.size.x / 2, rect.end.y - 1)


## One step out through the door.
func out_step() -> Vector2i:
	return Vector2i(1, 0) if side == "+x" else Vector2i(0, 1)


func door_front() -> Vector2i:
	return door() + out_step()


func center() -> Vector2i:
	return rect.position + rect.size / 2


## The walkable floor inside the walls (like a town shop's), and the spot just inside the door
## where the hero settles in.
func interior() -> Rect2i:
	return rect.grow(-1)


func inside() -> Vector2i:
	return door() - out_step()


func stories() -> int:
	return int(def().get("stories", 1))


## Where the hero rests at home: the bedroom upstairs in a house with more than one storey,
## else just inside the door.
func rest_spot() -> Vector2i:
	if stories() >= 2 and interior().get_area() >= 4:
		return Upstairs.room_spot({"interior": interior()}, 1)
	return inside()


## Storage space in stones: the deed's own plus storage chests.
func capacity() -> float:
	var cap := float(def().get("storage", 0))
	for id: String in furniture:
		var f := Housing.furniture(id)
		if String(f.get("effect", "")) == "storage":
			cap += float(f.get("amount", 0)) * int(furniture[id])
	return cap


## How much faster resting is at home (a bed adds to the deed's own comfort).
func rest_multiplier() -> float:
	var m := float(def().get("rest", 1.0))
	for id: String in furniture:
		var f := Housing.furniture(id)
		if String(f.get("effect", "")) == "rest":
			m += float(f.get("amount", 0)) * int(furniture[id])
	return m


## Crafting stations are furniture (a forge, a carpentry bench, a loom) the hero builds
## or buys; each takes one of the deed's station slots.
func has_station(station: String) -> bool:
	return stations().has(station)


func stations() -> Array[String]:
	var out: Array[String] = []
	for id: String in furniture:
		var f := Housing.furniture(id)
		if String(f.get("effect", "")) == "station" and int(furniture[id]) > 0:
			out.append(String(f.get("station", "")))
	return out


func station_slots() -> int:
	return int(def().get("station_slots", 0))


func free_station_slots() -> int:
	return station_slots() - stations().size()


## How homely the house is: a little for the house itself, plus its bed and decorations.
func comfort() -> float:
	var c := float(tier())
	for id: String in furniture:
		var f := Housing.furniture(id)
		c += float(f.get("comfort", 2.0 if String(f.get("effect", "")) == "rest" else 0.0)) * int(furniture[id])
	return c


func comfort_word() -> String:
	var c := comfort()
	return "Bare" if c < 3.0 else ("Plain" if c < 6.0 else ("Cosy" if c < 10.0 else ("Homely" if c < 15.0 else "Splendid")))


func furniture_count(id: String) -> int:
	return int(furniture.get(id, 0))


func add_furniture(id: String) -> void:
	furniture[id] = furniture_count(id) + 1
	storage.capacity = capacity()


## Building info for the Building node (same shape as town buildings).
func building_info(owner_name: String) -> Dictionary:
	var d := def()
	return {
		"id": "house",
		"name": title(owner_name),
		"rect": rect,
		"door": door(),
		"door_front": door_front(),
		"door_side": side,
		"interior": interior(),
		"inside": inside(),
		"walls": String(d.get("walls", "wood")),
		"roof": String(d.get("roof", "thatch")),
		"stories": int(d.get("stories", 1)),
		"sign": "home",
		"level": level,
		# kit v4 (owner 2026-12-20: the player's houses redrawn in the new kit): drawn by BuildingKit like a settlement
		# building, its style from the deed (data/building_kit.json kit4 type_styles "home_<deed>")
		"kit_house": true,
		"type": "home_" + String(d.get("id", "deed_cottage")).trim_prefix("deed_"),
		"district": "residential",
		"sid": hash([rect, "home"]) & 0x7fffffff,
		"vseed": 0,
		"box_stories": int(d.get("stories", 1)),
		"home": furniture.duplicate(),  # (what the 3D view sets out in it: HomeRooms)
	}
