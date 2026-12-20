class_name Farming
extends RefCounted
## Farming (owner 2026-12-20, the gathering and crafting plan v8; data/farming.json): the hero grows crops and fruit on
## its own land (Land). Seeds and saplings come from the General Store, or now and then from a harvest. Plants grow in
## real time (unix seconds, so they grow while the game is closed too); an annual crop is cut with the Sickle and the
## cell replanted, a fruiting plant (2 x 2 cells; grapes 1) is picked by hand and fruits again. Farming rises from 0 to
## 100% by planting and harvesting, and opens new plants (unlock).
##
## The hero's farm is hero.farm: {anchor cell -> {id, at (unix planted), last (unix last harvest, 0 = never)}}; a 2 x 2
## plant's anchor is its north-west cell. Everything here is static and reads the hero, so tests drive it directly.

const DATA_PATH := "res://data/farming.json"
const SKILL := "farming"
const KIND := "farming"

static var _data := {}
static var _by_id := {}
static var _by_seed := {}
static var _by_item := {}
## Tests: the "now" in unix seconds (0 = the system clock).
static var now_override := 0.0


static func data() -> Dictionary:
	if _data.is_empty():
		_data = GameData.load_json(DATA_PATH)
		_by_id.clear()
		_by_seed.clear()
		_by_item.clear()
		for p: Dictionary in _data.get("plants", []):
			_by_id[String(p["id"])] = p
			_by_seed[String(p["seed"])] = p
			_by_item[item_of(p)] = p
	return _data


static func now() -> float:
	return now_override if now_override > 0.0 else Time.get_unix_time_from_system()


static func plants() -> Array:
	return data().get("plants", [])


static func plant_def(id: String) -> Dictionary:
	data()
	return _by_id.get(id, {})


static func item_of(p: Dictionary) -> String:
	return String(p.get("item", p["id"]))


static func is_seed(id: String) -> bool:
	data()
	return _by_seed.has(id)


static func plant_of_seed(id: String) -> Dictionary:
	data()
	return _by_seed.get(id, {})


static func is_produce(id: String) -> bool:
	data()
	return _by_item.has(id)


static func cells_of(p: Dictionary) -> int:
	return int(p.get("cells", 1))


static func is_tree(p: Dictionary) -> bool:
	return cells_of(p) > 1


static func is_perennial(p: Dictionary) -> bool:
	return String(p.get("group", "")) == "fruit"


static func needs_sickle(p: Dictionary) -> bool:
	return not is_perennial(p)  # (grasses and crops are cut; fruit is picked by hand)


static func _lerp(pair: Array, skill: float) -> float:
	return lerpf(float(pair[0]), float(pair[1]), clampf(skill / 100.0, 0.0, 1.0))


static func work_seconds(task: String, skill: float) -> float:
	return _lerp((data().get("work_seconds", {}) as Dictionary).get(task, [5.0, 3.0]), skill)


# --- The land --------------------------------------------------------------------------------------

## "desert" for land mostly in the desert, else "meadow": which plants grow there.
static func land_biome(hero: Hero) -> String:
	if not Land.has_land(hero):
		return "meadow"
	var gen := hero.world().generator
	var r := Land.rect_of(hero)
	var c := r.position + r.size / 2
	return "desert" if String(WorldGenerator.BIOME_KEYS[gen.biome_at(c)]) == "desert" else "meadow"


## Plants the hero may plant now: open by its Farming and growing on its land's biome.
static func plantable(hero: Hero) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var biome := land_biome(hero)
	var skill := hero.skills.value(SKILL)
	for p: Dictionary in plants():
		if float(p.get("unlock", 0)) <= skill and (p.get("biomes", []) as Array).has(biome):
			out.append(p)
	return out


## The land's cells a plant may stand on, nearest the house door first: inside the fence, not the house or the ring
## round it, not the path from the door to the gate, open walkable ground.
static func free_ground(hero: Hero) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if not Land.has_land(hero):
		return out
	var world := hero.world()
	var land := Land.rect_of(hero)
	var inner := land.grow(-1)
	var keep := Rect2i()
	var door := inner.position + inner.size / 2
	if hero.house != null:
		keep = hero.house.rect.grow(1)
		door = hero.house.door_front()
	var gate := Land.gate(hero)
	for y in range(inner.position.y, inner.end.y):
		for x in range(inner.position.x, inner.end.x):
			var c := Vector2i(x, y)
			if keep.has_point(c):
				continue
			if absi(c.x - gate.x) <= 0 and c.y >= mini(door.y, gate.y) and c.y <= maxi(door.y, gate.y):
				continue  # (the path from the door to the gate)
			if not world.is_walkable(c) or not Housing.FLAT.has(world.generator.tile_at(c)):
				continue
			out.append(c)
	out.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		var da := absi(a.x - door.x) + absi(a.y - door.y)
		var db := absi(b.x - door.x) + absi(b.y - door.y)
		return da < db or (da == db and (a.y < b.y or (a.y == b.y and a.x < b.x))))
	return out


## Every cell taken by a planted plant: cell -> anchor.
static func taken(hero: Hero) -> Dictionary:
	var out := {}
	for at: Vector2i in hero.farm:
		var n := cells_of(plant_def(String(hero.farm[at]["id"])))
		for dy in n:
			for dx in n:
				out[at + Vector2i(dx, dy)] = at
	return out


static func field_cap(hero: Hero) -> int:
	return roundi(_lerp(data().get("field_cells", [6, 36]), hero.skills.value(SKILL)))


static func tree_cap(hero: Hero) -> int:
	return roundi(_lerp(data().get("trees", [2, 8]), hero.skills.value(SKILL)))


static func count(hero: Hero, trees: bool) -> int:
	var n := 0
	for at: Vector2i in hero.farm:
		if is_tree(plant_def(String(hero.farm[at]["id"]))) == trees:
			n += 1
	return n


## A free spot for a plant of n x n cells (its anchor), or (-99999, -99999): crops nearest the door, trees farthest.
static func free_spot(hero: Hero, n: int) -> Vector2i:
	var ground := free_ground(hero)
	var ok := {}
	for c in ground:
		ok[c] = true
	var used := taken(hero)
	var order := ground.duplicate()
	if n > 1:
		order.reverse()
	for c: Vector2i in order:
		var fits := true
		for dy in n:
			for dx in n:
				var cc := c + Vector2i(dx, dy)
				if not ok.has(cc) or used.has(cc):
					fits = false
		if fits:
			return c
	return Vector2i(-99999, -99999)


# --- Growing ---------------------------------------------------------------------------------------

## Seconds from planting (or the last picking of a fruiting plant) until it can be harvested.
static func grow_seconds(p: Dictionary, picked: bool) -> float:
	return 60.0 * float(p.get("regrow_minutes", p.get("grow_minutes", 20)) if picked else p.get("grow_minutes", 20))


## "young" | "maturing" | "mature" (grown, nothing to pick) | "ripe" (ready to harvest) for an entry at time t.
static func stage(e: Dictionary, t: float) -> String:
	var p := plant_def(String(e["id"]))
	if p.is_empty():
		return "young"
	var last := float(e.get("last", 0.0))
	if last > 0.0:
		return "ripe" if t - last >= grow_seconds(p, true) else "mature"
	var f := (t - float(e["at"])) / maxf(1.0, grow_seconds(p, false))
	if f >= 1.0:
		return "ripe"
	if f < float(data().get("young_share", 0.3)):
		return "young"
	return "maturing" if f < float(data().get("maturing_share", 0.65)) or is_perennial(p) else "mature"


static func is_ready(e: Dictionary, t: float) -> bool:
	return stage(e, t) == "ripe"


## Unix time an entry is next ready.
static func ready_at(e: Dictionary) -> float:
	var p := plant_def(String(e["id"]))
	var last := float(e.get("last", 0.0))
	return (last + grow_seconds(p, true)) if last > 0.0 else (float(e["at"]) + grow_seconds(p, false))


## The sprites that show an entry at time t: [base, overlay] (overlay "" when none).
static func sprites(e: Dictionary, t: float) -> Array[String]:
	var p := plant_def(String(e["id"]))
	var sp: Dictionary = p.get("sprites", {})
	var st := stage(e, t)
	match st:
		"young":
			return [String(sp.get("young", "young")), ""]
		"maturing":
			return [String(sp.get("maturing", "")), ""]
		"mature":
			return [String(sp.get("mature", sp.get("maturing", ""))), ""]
	if sp.has("ripe"):
		return [String(sp["ripe"]), ""]
	return [String(sp.get("mature", "")), String(sp.get("fruit", ""))]


# --- What to do next --------------------------------------------------------------------------------

## The next farm job: {task: "harvest" | "plant", at (anchor), id (plant)} or {} when nothing is to be done now.
## Harvests first (nearest the door), then planting the seeds the hero carries in free spots.
static func next_task(hero: Hero) -> Dictionary:
	if not Land.has_land(hero):
		return {}
	var t := now()
	var has_sickle := hero.has_tool(KIND)
	for at: Vector2i in _sorted_entries(hero):
		var e: Dictionary = hero.farm[at]
		if is_ready(e, t) and (has_sickle or not needs_sickle(plant_def(String(e["id"])))):
			return {"task": "harvest", "at": at, "id": String(e["id"])}
	var p := seed_to_plant(hero)
	if not p.is_empty():
		var at := free_spot(hero, cells_of(p))
		if at != Vector2i(-99999, -99999):
			return {"task": "plant", "at": at, "id": String(p["id"])}
	return {}


static func _sorted_entries(hero: Hero) -> Array:
	var keys := hero.farm.keys()
	var door: Vector2i = hero.house.door_front() if hero.house != null else hero.cell
	keys.sort_custom(func(a: Vector2i, b: Vector2i) -> bool:
		return (a - door).length_squared() < (b - door).length_squared())
	return keys


## A plant the hero has seeds for and room to plant (crops within the field cap, trees within the tree cap).
static func seed_to_plant(hero: Hero) -> Dictionary:
	var crops := count(hero, false)
	var trees := count(hero, true)
	var best := {}
	for p: Dictionary in plantable(hero):
		if int(hero.bag.items.get(String(p["seed"]), 0)) <= 0:
			continue
		if is_tree(p):
			if trees >= tree_cap(hero):
				continue
		elif crops >= field_cap(hero):
			continue
		if best.is_empty() or float(p.get("unlock", 0)) > float(best.get("unlock", 0)):
			best = p
	return best


## Seeds the hero would buy at the General Store now: {seed id: count}. Enough of the crops it can plant to fill the
## free field cells (a mix, the newest opened first), and one sapling when a tree spot is free.
static func seeds_wanted(hero: Hero) -> Dictionary:
	var out := {}
	if not Land.has_land(hero):
		return out
	var can := plantable(hero)
	var crops: Array[Dictionary] = []
	var trees: Array[Dictionary] = []
	for p in can:
		(trees if is_tree(p) else crops).append(p)
	crops.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.get("unlock", 0)) > float(b.get("unlock", 0)))
	var free := field_cap(hero) - count(hero, false)
	for p in crops:
		free -= int(hero.bag.items.get(String(p["seed"]), 0))
	var i := 0
	while free > 0 and not crops.is_empty():
		var p: Dictionary = crops[i % mini(crops.size(), 4)]  # (a mix of the four newest)
		out[String(p["seed"])] = int(out.get(String(p["seed"]), 0)) + 1
		free -= 1
		i += 1
	if count(hero, true) < tree_cap(hero) and not trees.is_empty():
		trees.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.get("unlock", 0)) > float(b.get("unlock", 0)))
		var have := false
		for p in trees:
			if int(hero.bag.items.get(String(p["seed"]), 0)) > 0:
				have = true
		if not have:
			var pick: Dictionary = trees[count(hero, true) % trees.size()]
			out[String(pick["seed"])] = 1
	return out


## Whether the General Store has something for the farm the hero can pay for: a sickle, or seeds (when it farms).
static func wants_store(hero: Hero) -> bool:
	if not farms(hero):
		return false
	var gold := hero.gold + hero.bank_gold
	if not hero.has_tool(KIND) and gold >= int(data().get("sickle_price", 40)):
		return true
	var budget := int(float(gold) * float(data().get("seed_budget_share", 0.25)))
	for sid: String in seeds_wanted(hero):
		if int(plant_of_seed(sid).get("seed_price", 5)) <= budget:
			return true
	return false


## Whether the hero farms at all: it has land, and Farming in its priorities (or the Farming career).
static func farms(hero: Hero) -> bool:
	if not Land.has_land(hero):
		return false
	return hero.orders.career == "farming" or float(hero.priorities.get("farming", 0.0)) > 0.0


## At the General Store: a sickle if the hero has none, then the seeds wanted, within a share of its gold.
## Returns the gold spent.
static func shop_visit(hero: Hero) -> int:
	var spent := 0
	if not farms(hero):
		return 0
	if not hero.has_tool(KIND):
		var price := int(data().get("sickle_price", 40))
		if Economy.pay(hero, price):
			hero.bag.add("sickle")
			hero.note("bought", "Sickle", 1, price)
			spent += price
	var budget := int(float(hero.gold + hero.bank_gold) * float(data().get("seed_budget_share", 0.25)))
	var want := seeds_wanted(hero)
	for sid: String in want:
		var p := plant_of_seed(sid)
		var each := int(p.get("seed_price", 5))
		var n := mini(int(want[sid]), (budget - spent) / maxi(1, each))
		if n <= 0:
			continue
		if Economy.pay(hero, n * each):
			hero.bag.add(sid, n)
			hero.note("bought", Inventory.item_name(sid), n, n * each)
			spent += n * each
	return spent


# --- Doing it --------------------------------------------------------------------------------------

## Plants `id` at `at` from a seed in the bag. False if it can't.
static func plant(hero: Hero, at: Vector2i, id: String) -> bool:
	var p := plant_def(id)
	if p.is_empty() or not hero.bag.has(String(p["seed"])):
		return false
	var n := cells_of(p)
	var used := taken(hero)
	for dy in n:
		for dx in n:
			if used.has(at + Vector2i(dx, dy)):
				return false
	hero.bag.remove(String(p["seed"]), 1)
	hero.farm[at] = {"id": id, "at": now(), "last": 0.0}
	hero.skills.use(SKILL, work_seconds("plant", hero.skills.value(SKILL)), hero.rng())
	hero.stats["crops_planted"] = int(hero.stats.get("crops_planted", 0)) + 1
	return true


## Harvests the plant at `at`: its yield into the bag, perhaps a seed (or sapling), Farming practice. An annual crop's
## cell is cleared and replanted at once when the hero carries its seed; a fruiting plant stays and fruits again.
## Returns {item, count, seeds} or {} when nothing was ready.
static func harvest(hero: Hero, at: Vector2i) -> Dictionary:
	if not hero.farm.has(at):
		return {}
	var e: Dictionary = hero.farm[at]
	var p := plant_def(String(e["id"]))
	if p.is_empty() or not is_ready(e, now()):
		return {}
	if needs_sickle(p) and not hero.has_tool(KIND):
		return {}
	var rng := hero.rng()
	var y: Array = p.get("yield", [1, 3])
	var skill := hero.skills.value(SKILL)
	var n := rng.randi_range(int(y[0]), int(y[1])) + (1 if rng.randf() < skill / 200.0 else 0)
	var item := item_of(p)
	var got := 0
	for i in n:
		if hero.bag.is_full():
			break
		hero.bag.add(item)
		got += 1
	var seeds := 0
	if rng.randf() < float(p.get("seed_drop", 0.0)):
		seeds = 1 if is_perennial(p) else rng.randi_range(1, 2)
		hero.bag.add(String(p["seed"]), seeds)
	hero.skills.use(SKILL, work_seconds("harvest", skill), rng)
	hero.stats["crops_harvested"] = int(hero.stats.get("crops_harvested", 0)) + got
	if is_perennial(p):
		e["last"] = now()
	else:
		hero.farm.erase(at)
		plant(hero, at, String(p["id"]))  # (replanted straight away when the seed is in the bag)
	return {"item": item, "count": got, "seeds": seeds}


# --- Saving ----------------------------------------------------------------------------------------

static func to_dict(hero: Hero) -> Array:
	var out: Array = []
	for at: Vector2i in hero.farm:
		var e: Dictionary = hero.farm[at]
		out.append({"x": at.x, "y": at.y, "id": e["id"], "at": e["at"], "last": e.get("last", 0.0)})
	return out


static func restore(hero: Hero, list: Array) -> void:
	hero.farm.clear()
	for d: Dictionary in list:
		if plant_def(String(d.get("id", ""))).is_empty():
			continue
		hero.farm[Vector2i(int(d["x"]), int(d["y"]))] = {"id": String(d["id"]), "at": float(d.get("at", 0.0)), "last": float(d.get("last", 0.0))}
