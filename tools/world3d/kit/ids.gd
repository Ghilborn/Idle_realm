extends SceneTree
## Which kit pieces do the settlements need (docs/plans/world_rebuild/stages/stage_2.md, S2-09)? Plans every building of the
## home city, the nearest other city, one town of each shape, six villages and the player's own houses of a world and counts
## each piece id per wall style.
##
##   godot --headless --path . --script res://tools/world3d/kit/ids.gd -- --seed=7      one world: build/world3d/kit/ids_7.json
##   godot --headless --path . --script res://tools/world3d/kit/ids.gd -- --report [--styles=timber,fieldstone] [--list]
##        all worlds counted so far: what stands how often, and which ids have no model. Ends in IDS OK or IDS FAIL.
##
## All ten worlds at once and the report: bash tools/world3d/kit/ids.sh [--list]
## How a piece finds its model is told by find() below: kit.json "pieces" holds "<sheet>/<id>", or "<id>" alone where every sheet shares it.

const DIR := "res://build/world3d/kit/"
const VIEWS := [["full", {"mode": "full"}], ["open", {"mode": "full", "door_open": true}], ["inside", {"mode": "inside"}], ["occluded", {"mode": "occluded"}]]
const NEAR := 2600  # how far from the start towns and cities are looked for

var counts := {}  # style -> {"sheet/id": how many}
var houses := {}  # style -> how many buildings
var types := {}
var samples: Array = []


func _init() -> void:
	KitHouse.begin()
	var seed_value := 0
	var report := false
	var styles := PackedStringArray(["timber", "fieldstone"])
	var list := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--seed="):
			seed_value = int(a.trim_prefix("--seed="))
		elif a.begins_with("--styles="):
			styles = a.trim_prefix("--styles=").split(",")
		report = report or a == "--report"
		list = list or a == "--list"
	quit(_report(styles, list) if report else _count(seed_value))


## The row of kit.json for a piece of the generator, {} when it has none.
static func find(kit: Dictionary, sheet: String, id: String) -> Dictionary:
	var pieces: Dictionary = kit.pieces
	return pieces.get(sheet.trim_prefix("kit4/") + "/" + id, pieces.get(id, {}))


func _count(seed_value: int) -> int:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR))
	BuildingKit.reset()
	var gen := WorldGenerator.new(seed_value, GameData.load_json("res://data/world_gen.json"))
	var places := {"city": 1, "town": 0, "village": 0}
	_town(gen.town.buildings, seed_value, "city")
	var area := Rect2i(-NEAR, -NEAR, NEAR * 2, NEAR * 2)
	for plan: Dictionary in gen.sites.city_plans_in(area).slice(0, 1):
		_town(gen.sites.town_for(plan).buildings, seed_value, "city")
		places.city += 1
	var shapes := {}
	for plan: Dictionary in gen.sites.town_plans_in(area):
		if not shapes.has(plan.get("shape", "")):
			shapes[plan.get("shape", "")] = true
			_town(gen.sites.town_for_plan(plan).buildings, seed_value, "town")
			places.town += 1
	for p: Dictionary in gen.pois.pois_in_rect(Rect2i(-NEAR, -NEAR, NEAR * 2, NEAR * 2)):
		if p.type == "village" and p.get("town") != null and places.village < 6:
			_town(p.town.buildings, seed_value, "village")
			places.village += 1
	_town(_homes(seed_value), seed_value, "home")
	var f := FileAccess.open(DIR + "ids_%d.json" % seed_value, FileAccess.WRITE)
	f.store_string(JSON.stringify({"seed": seed_value, "places": places, "houses": houses, "types": types, "counts": counts, "samples": samples}))
	f.close()
	print("IDS seed ", seed_value, " places ", places, " houses ", houses)
	return 0


## The houses a hero can buy, with their door on each side the camera sees (House.building()).
func _homes(seed_value: int) -> Array:
	var out: Array = []
	for d: Dictionary in GameData.load_json("res://data/housing.json").deeds:
		for east: bool in [false, true]:
			var r := Rect2i(seed_value * 40, 0, int(d.size[0]), int(d.size[1]))
			var door := Vector2i(r.end.x - 1, r.position.y + r.size.y / 2) if east else Vector2i(r.position.x + r.size.x / 2, r.end.y - 1)
			out.append({"id": "house", "rect": r, "door": door, "door_front": door + (Vector2i(1, 0) if east else Vector2i(0, 1)), "door_side": "+x" if east else "+y",
				"type": "home_" + String(d.id).trim_prefix("deed_"), "district": "residential", "sid": hash([r, "home"]) & 0x7fffffff, "vseed": 0,
				"stories": int(d.get("stories", 1)), "box_stories": int(d.get("stories", 1)), "placeholder": true})
	return out


func _town(buildings: Array, seed_value: int, kind: String) -> void:
	for b: Dictionary in buildings:
		if not bool(b.get("placeholder", false)) or bool(b.get("plot", false)):
			continue
		var lk := BuildingKit.look(b)
		var style := String(lk.get("k4", "kit3"))
		houses[style] = int(houses.get(style, 0)) + 1
		var tk := style + "/" + String(b.type)
		types[tk] = int(types.get(tk, 0)) + 1
		if not counts.has(style):
			counts[style] = {}
		var once := {}
		var keep := {}
		for view: Array in VIEWS:
			var row: Array = []
			for p: Dictionary in BuildingKit.assemble(b, (view[1] as Dictionary).merged({"roofs": KitHouse.planner(style)})):
				var key := String(p.sheet) + "/" + String(p.id)
				var at := "%s %.2f %.2f %.1f" % [key, p.u, p.v, p.z]
				if not once.has(at):  # (the views share most pieces)
					once[at] = true
					counts[style][key] = int(counts[style].get(key, 0)) + 1
				var one := {"id": p.id, "sheet": p.sheet, "u": snappedf(p.u, .001), "v": snappedf(p.v, .001), "z": snappedf(p.z, .01), "role": p.role}
				if p.get("dir") is Vector2i:
					one["dir"] = [p.dir.x, p.dir.y]
				if p.has("clip"):
					one["clip"] = p.clip
				if p.has("turned"):
					one["turned"] = true
				if p.has("foot"):
					one["foot"] = (p.foot as Array).map(func(q: Vector3) -> Array: return [q.x, q.y, q.z])
				row.append(one)
			keep[view[0]] = row
		if int(types[tk]) <= 2:  # (some whole buildings, for tools/world3d/kit/sheet.gd)
			var r: Rect2i = b.rect
			samples.append({"type": b.type, "style": style, "place": kind, "seed": seed_value, "sid": b.get("sid", 0), "rect": [r.position.x, r.position.y, r.size.x, r.size.y],
				"parts": BuildingShape.parts_of(b).map(func(q: Rect2i) -> Array: return [q.position.x, q.position.y, q.size.x, q.size.y]),
				"door": [b.door.x, b.door.y], "storeys": lk.storeys, "flat": bool(lk.get("k4_flat", false)), "views": keep})


func _report(styles: PackedStringArray, list: bool) -> int:
	var all := {}
	var seeds: Array = []
	var stand := {}
	var kinds := {}
	for name_ in DirAccess.get_files_at(DIR):
		if not (name_.begins_with("ids_") and name_.ends_with(".json")):
			continue
		var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(DIR + name_))
		seeds.append(int(d.seed))
		for k: String in d.places:
			kinds[k] = int(kinds.get(k, 0)) + int(d.places[k])
		for s: String in d.houses:
			stand[s] = int(stand.get(s, 0)) + int(d.houses[s])
		for s: String in d.counts:
			if not all.has(s):
				all[s] = {}
			for i: String in d.counts[s]:
				all[s][i] = int(all[s].get(i, 0)) + int(d.counts[s][i])
	seeds.sort()
	var kit: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/world3d/kit.json"))
	print("worlds ", seeds, " places ", kinds, " buildings ", stand)
	var bad := 0
	for s in styles:
		var ids: Array = (all.get(s, {}) as Dictionary).keys()
		ids.sort_custom(func(a: String, b: String) -> bool: return all[s][a] > all[s][b] if all[s][a] != all[s][b] else a < b)
		var missing: Array = []
		var models := {}
		for i: String in ids:
			var m := find(kit, i.get_base_dir(), i.get_file())
			var files: Array = [] if m.is_empty() else (m.mesh if m.mesh is Array else [m.mesh])
			var there := not files.is_empty()
			for one: String in files:
				if one != "":  # ("": drawn by another piece, nothing to place)
					models[one] = true
					there = there and FileAccess.file_exists("res://assets/world3d/kit/%s.glb" % one)
			if not there:
				missing.append(i)
			if list:
				print("%7d  %-46s %s" % [all[s][i], i, files if there else "MISSING"])
		bad += missing.size()
		print("%s: %d ids, %d without a model, %d models%s" % [s, ids.size(), missing.size(), models.size(), "" if missing.is_empty() else ": " + ", ".join(missing)])
	print("IDS OK" if bad == 0 and seeds.size() >= 10 else ("IDS FAIL: %d ids without a model" % bad if bad > 0 else "IDS FAIL: only %d worlds counted" % seeds.size()))
	return 0 if bad == 0 and seeds.size() >= 10 else 1
