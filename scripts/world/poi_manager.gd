class_name PoiManager
extends Node
## Brings locations to life as their chunks stream in: creates their props, buildings
## and resident NPCs, removes them when every chunk they touch has unloaded, keeps them
## hidden until explored, and tells the hero when a location is first seen.

## A town's outdoor props shown by PoiManager (see _spawn_nodes).
const TOWN_LANDMARKS := ["well", "fountain", "stall", "gallows", "hitching_post", "fishing_boat", "net_rack", "spoil_heap", "ore_yard", "lantern", "minstrel"] + TownDressing.KINDS + TownYards.KINDS

## With WorldMap.draws false: what the 3D side has to show, as SettlementStreamer tells it for the home city (an extra
## city's streamer is passed on here, so whoever listens needs only this and the home city's). Its kinds, and besides:
##   place     a whole location: the POI's dictionary (type, rect, ...), before its parts    animals and people keep nodes
##   dungeon   {layout, rect}: the part of a dungeon level that lies in this chunk
##   building  also crypts, ruins and outbuildings         prop  also {cell, kind, style, meta} in dungeons
## A location comes and goes as a whole, so an item's chunk may be one that is not loaded (yet).
signal item_made(chunk: Vector2i, item: Dictionary)
signal item_freed(chunk: Vector2i, item: Dictionary)
var made_3d: Dictionary = {}  # chunk -> Array of the items that stand now

var world: WorldMap
var hero: Hero

var _items: Dictionary = {}  # poi id or dungeon chunk (as [chunk]) -> Array of its items
var _active: Dictionary = {}  # poi id (region) -> {poi, chunks: {chunk: true}, nodes: Array[Node2D], streamer}
var _dungeon_nodes: Dictionary = {}  # dungeon-space chunk -> Array of stairs and chest props


func setup(world_map: WorldMap, target: Hero) -> void:
	world = world_map
	hero = target
	world.chunk_loaded.connect(_on_chunk_loaded)
	world.chunk_unloaded.connect(_on_chunk_unloaded)
	world.cells_revealed.connect(_on_cells_revealed)
	for chunk: Vector2i in world.loaded_chunks():
		_on_chunk_loaded(chunk)


func active_pois() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for a: Dictionary in _active.values():
		out.append(a["poi"])
	return out


func _chunk_rect(chunk: Vector2i) -> Rect2i:
	return Rect2i(chunk * world.chunk_size, Vector2i(world.chunk_size, world.chunk_size))


func _on_chunk_loaded(chunk: Vector2i) -> void:
	if Dungeons.is_dungeon(chunk * world.chunk_size):
		_load_dungeon_chunk(chunk)
		return
	for p in world.generator.pois.pois_in_rect(_chunk_rect(chunk)):
		var id: Vector2i = p["id"]
		if not _active.has(id):
			if p["type"] == "city":
				var none: Array[Node2D] = []
				_active[id] = {"poi": p, "chunks": {}, "nodes": none, "streamer": _city_streamer(p)}
			else:
				_active[id] = {"poi": p, "chunks": {}, "nodes": _spawn_nodes(p)}
		_active[id]["chunks"][chunk] = true
		var st: SettlementStreamer = _active[id].get("streamer")
		if st != null:
			st._on_chunk_loaded(chunk)  # (idempotent; the streamer may have connected mid-signal)


## Stairs, chests, and dungeon art of every dungeon level touched by a chunk.
func _load_dungeon_chunk(chunk: Vector2i) -> void:
	var rect := _chunk_rect(chunk)
	var seen := {}
	var layouts: Array[Dictionary] = []
	for sample: Vector2i in [
		rect.position,
		Vector2i(rect.end.x - 1, rect.position.y),
		Vector2i(rect.position.x, rect.end.y - 1),
		rect.end - Vector2i.ONE,
	]:
		if not Dungeons.is_dungeon(sample):
			continue
		var at := Dungeons.locate(sample)
		var key := [at["region"], at["level"]]
		if seen.has(key):
			continue
		seen[key] = true
		var lay := world.generator.dungeons.level(at["region"], at["level"])
		if not lay.is_empty():
			layouts.append(lay)
	if layouts.is_empty():
		return
	var nodes: Array[Node2D] = []
	for lay in layouts:
		if not world.draws:
			_give_3d([chunk], "dungeon", rect.position, {"layout": lay, "rect": rect})
		var wanted: Array[Dictionary] = []
		if bool(lay.get("organic", false)):
			_mine_props(lay, wanted)  # caves and mines: tunnels, no stairs
		else:
			wanted.append({"cell": lay["up"], "kind": "stairs_up"})
			if lay.has("down"):
				wanted.append({"cell": lay["down"], "kind": "stairs_down"})
		for ch: Dictionary in lay["chests"]:
			wanted.append({"cell": ch["cell"], "kind": "chest"})
		if lay.has("smelter"):
			wanted.append({"cell": lay["smelter"], "kind": "forge"})
		for c: Vector2i in (lay.get("decor", {}) as Dictionary):
			wanted.append({"cell": c, "kind": "stalagmite", "meta": {"mine": bool(lay.get("organic", false))}})
		for w in wanted:
			if not rect.has_point(w["cell"]):
				continue
			if not world.draws:
				w["style"] = String(lay.get("style", ""))
				_give_3d([chunk], "prop", w["cell"], w)
				continue
			var prop := PropArt.new()
			prop.dungeons = world.generator.dungeons
			for mk: String in (w.get("meta", {}) as Dictionary):
				prop.set_meta(mk, w["meta"][mk])
			prop.setup(world, w["cell"], w["kind"])
			if String(lay.get("style", "")) == "swamp_cave" and (w["kind"] == "stairs_up" or w["kind"] == "stairs_down"):
				prop.modulate = Color(0.36, 0.35, 0.27)
			elif String(lay.get("style", "")) == "corrupted_oasis" and (w["kind"] == "stairs_up" or w["kind"] == "stairs_down"):
				prop.modulate = Color(1.08, 0.86, 0.62)
			prop.visible = world.is_shown(w["cell"])
			world.add_child(prop)
			nodes.append(prop)
		if not world.draws:
			pass
		elif Dungeons.is_cave_style(lay):
			var lstyle := String(lay.get("style", ""))
			var is_swamp := lstyle == "swamp_cave"
			var is_oasis := lstyle == "corrupted_oasis"
			if is_swamp:
				var bog_floor := CaveEdges.BogFloor.new()
				world.add_child(bog_floor)
				bog_floor.setup(world, lay, rect)
				nodes.append(bog_floor)
			elif is_oasis:
				var blood_floor := CaveEdges.BloodPoolFloor.new()
				world.add_child(blood_floor)
				blood_floor.setup(world, lay, rect)
				nodes.append(blood_floor)
			if is_swamp or MineWalls.index().is_empty():
				var edges := CaveEdges.new()  # (the bog keeps the old cut-out outline)
				world.add_child(edges)
				edges.setup(world, lay, rect)
				nodes.append(edges)
			else:
				var walls := MineWalls.new()
				world.add_child(walls)
				walls.setup(world, lay, rect)
				nodes.append(walls)
			if is_swamp:
				var bkit := BogKit.new()
				world.add_child(bkit)
				bkit.setup_dungeon(world, lay, rect)
				nodes.append(bkit)
			elif is_oasis:
				var ckit := CorruptedOasisKit.new()
				world.add_child(ckit)
				ckit.setup_dungeon(world, lay, rect)
				nodes.append(ckit)
		elif String(lay.get("style", "")) == "crypt":
			var kit := DungeonKit.new()
			world.add_child(kit)
			kit.setup(world, lay, rect)
			nodes.append(kit)
		var mi := 0
		for spec: Dictionary in lay.get("npc_specs", []):
			var home: Vector2i = spec["home"]
			if rect.has_point(home):
				var npc := Npc.new()
				world.add_child(npc)
				npc.setup(world, spec, hash([lay["region"], lay["level"], "miner", mi]))
				npc.visible = world.is_shown(home)
				npc.set_meta("cell", home)
				nodes.append(npc)
			mi += 1
	_dungeon_nodes[chunk] = nodes


## Props of a MineLayout level (placeholder art, drawn in code): the tunnel mouth (level 1's `up`) or
## the bottom of the way up (`up` below), the decline, timbers, wall torches, rails and crystals.
static func _mine_props(lay: Dictionary, wanted: Array[Dictionary]) -> void:
	var entry_dir: Vector2i = lay["entry_dir"]
	wanted.append({"cell": lay["up"], "kind": "tunnel_mouth" if int(lay["level"]) == 1 else "decline", "meta": {"dir": -entry_dir, "mine": true}})
	if lay.has("down"):
		wanted.append({"cell": lay["down"], "kind": "decline", "meta": {"dir": lay["decline_dir"], "mine": true}})
	for t: Dictionary in lay.get("timbers", []):
		wanted.append({"cell": t["cell"], "kind": "timber", "meta": {"dir": t["dir"], "along": t["along"], "mine": true}})
	for t: Dictionary in lay.get("torches", []):
		# torches only on tall back walls (their face looks +x or +y): no torch on a rim or on a wall seen from behind
		if MineProps.facing(t["face"] as Vector2i) != "" and MineWalls.cell_state(lay["floor_cells"] as Dictionary, t["cell"] as Vector2i) == MineWalls.T:
			wanted.append({"cell": t["cell"], "kind": "wall_torch", "meta": {"face": t["face"], "mine": true}})
	var full_track: Array = lay.get("track", [])
	# the decline's ramp covers the cell in front of it: the rails end at a stop beam at the top of the slope
	var track: Array = []
	for tc: Vector2i in full_track:
		var near_decline := false
		for dcell: Variant in [lay.get("down", null), lay["up"] if int(lay["level"]) > 1 else null]:
			if dcell is Vector2i and maxi(absi(tc.x - (dcell as Vector2i).x), absi(tc.y - (dcell as Vector2i).y)) <= 1:
				near_decline = true
		if not near_decline:
			track.append(tc)
	var plan := MineProps.plan_track(track)
	for i in track.size():
		var c: Vector2i = track[i]
		var a: Vector2i = (track[mini(i + 1, track.size() - 1)] as Vector2i) - (track[maxi(i - 1, 0)] as Vector2i)
		var meta := {"along": Vector2i(1, 0) if absi(a.x) >= absi(a.y) else Vector2i(0, 1), "mine": true}
		if plan.has(c):
			meta["seg"] = plan[c]["seg"]
			meta["ties"] = plan[c]["ties"]
		wanted.append({"cell": c, "kind": "rails", "meta": meta})
	for c: Vector2i in plan:  # (the smoothed curve cuts corners: its pieces in cells beside the track)
		if not track.has(c):
			wanted.append({"cell": c, "kind": "rails", "meta": {"along": Vector2i(1, 0), "mine": true, "seg": plan[c]["seg"], "ties": plan[c]["ties"]}})
	# one minecart on a straight stretch about a third of the way along the track (mines only: caves have no track)
	for i in range(maxi(track.size() / 3, 3), track.size() - 3):
		var d1: Vector2i = (track[i + 2] as Vector2i) - (track[i] as Vector2i)
		if d1 == (track[i] as Vector2i) - (track[i - 2] as Vector2i) and d1.x * d1.y == 0 and (absi(d1.x) == 2 or absi(d1.y) == 2):
			wanted.append({"cell": track[i], "kind": "minecart", "meta": {"along": Vector2i(1, 0) if d1.x != 0 else Vector2i(0, 1), "mine": true}})
			break


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	for n: Node in _dungeon_nodes.get(chunk, []):
		if is_instance_valid(n):
			n.queue_free()
	_dungeon_nodes.erase(chunk)
	_free_3d([chunk])
	for id: Vector2i in _active.keys():
		var a: Dictionary = _active[id]
		(a["chunks"] as Dictionary).erase(chunk)
		if (a["chunks"] as Dictionary).is_empty():
			for n: Node in a["nodes"]:
				if is_instance_valid(n):
					n.queue_free()
			var st: Node = a.get("streamer")
			if st != null and is_instance_valid(st):
				st.queue_free()  # (frees the city's buildings, props, walls and townsfolk)
			_active.erase(id)
			_free_3d(id)


## An extra city (roadmap 14.10) streams its buildings, walls, props and townsfolk like the home
## city: a SettlementStreamer of its own while any of its chunks is loaded.
func _city_streamer(p: Dictionary) -> SettlementStreamer:
	var st := SettlementStreamer.new()
	st.secondary = true
	st.name = "City_%s" % String(p["name"])
	add_child(st)
	st.item_made.connect(func(chunk: Vector2i, item: Dictionary) -> void:
		WorldMap.keep_item(made_3d, item)
		item_made.emit(chunk, item))
	st.item_freed.connect(func(chunk: Vector2i, item: Dictionary) -> void:
		WorldMap.drop_item(made_3d, item)
		item_freed.emit(chunk, item))
	st.setup(world, p["town"])
	return st


## Tells the 3D side about something of `owner` (a POI's id, or [chunk] in a dungeon).
func _give_3d(owner_key: Variant, kind: String, cell: Vector2i, data: Dictionary) -> void:
	var item := world.item_3d(kind, cell, data)
	if not _items.has(owner_key):
		_items[owner_key] = []
	(_items[owner_key] as Array).append(item)
	WorldMap.keep_item(made_3d, item)
	item_made.emit(item["chunk"], item)


func _free_3d(owner_key: Variant) -> void:
	var gone: Array = _items.get(owner_key, [])
	_items.erase(owner_key)
	for item: Dictionary in gone:
		WorldMap.drop_item(made_3d, item)
		item_freed.emit(item["chunk"], item)


## _spawn_nodes without pictures: the bare buildings (doors, who is inside), animals and people; the rest is told.
func _spawn_undrawn(p: Dictionary) -> Array[Node2D]:
	var nodes: Array[Node2D] = []
	var id: Vector2i = p["id"]
	_give_3d(id, "place", (p["rect"] as Rect2i).get_center(), p)
	for b: Dictionary in p["buildings"] + p.get("outbuildings", []):
		if bool(b.get("plot", false)):
			continue
		_give_3d(id, "building", (b["rect"] as Rect2i).end - Vector2i.ONE, b)
		if p.has("cemetery_kit") and String(b.get("id", "")) == "crypt":
			continue  # (a picture only, as below)
		var node := Building.new()
		node.setup(world, b)
		node.visible = not b.has("door_front") or world.is_shown(b["door_front"])
		node.set_meta("cell", b.get("door_front", (b["rect"] as Rect2i).position))
		world.add_child(node)
		nodes.append(node)
	for pr: Dictionary in p["props"]:
		_give_3d(id, "prop", pr["cell"], pr)
	var town := p.get("town") as SettlementTown
	if String(p.get("type", "")) == "town" and town != null:
		for tp: Dictionary in town.props:
			if String(tp["kind"]) in TOWN_LANDMARKS and town.building_at(tp["cell"]).is_empty():
				_give_3d(id, "prop", tp["cell"], tp)
	if String(p.get("type", "")) in ["town", "village"] and town != null:
		for pr: Dictionary in town.piers():
			_give_3d(id, "pier", pr["start"], pr)
	var walls: Array = p.get("walls", [])
	if p.has("fort_3d"):
		walls = FortShape.of(world.generator, p).wall_pieces
	for w: Dictionary in walls:
		var wd: Dictionary = w.duplicate()
		if town != null:
			wd.merge(WallBlock.kit_info(town, wd))
		_give_3d(id, "wall", (wd["rect"] as Rect2i).end - Vector2i.ONE, wd)
	_spawn_living(p, nodes)
	return nodes


func _spawn_nodes(p: Dictionary) -> Array[Node2D]:
	if not world.draws:
		return _spawn_undrawn(p)
	var nodes: Array[Node2D] = []
	var use_cemetery_kit := String(p.get("type", "")) == "cemetery" and p.has("cemetery_kit") and CemeteryKit.is_available()
	var use_camp_kit := String(p.get("type", "")) == "camp" and p.has("camp_kit") and CampKit.is_available()
	var use_fort_kit := String(p.get("type", "")) == "fort" and p.has("fort_kit") and FortKit.is_available()
	var is_swamp_grotto := String(p.get("type", "")) == "swamp_grotto" and p.has("swamp_grotto_kit")
	var is_corrupted_oasis := String(p.get("type", "")) == "corrupted_oasis" and p.has("corrupted_oasis_kit")
	if use_cemetery_kit:
		var kit := CemeteryKit.new()
		world.add_child(kit)
		kit.setup(world, p)
		nodes.append(kit)
	if use_camp_kit:
		var ckit := CampKit.new()
		world.add_child(ckit)
		ckit.setup(world, p)
		nodes.append(ckit)
	if use_fort_kit:
		var fkit := FortKit.new()
		world.add_child(fkit)
		fkit.setup(world, p)
		nodes.append(fkit)
	if is_swamp_grotto:
		var gkit := BogKit.new()
		world.add_child(gkit)
		gkit.setup_grotto(world, p)
		nodes.append(gkit)
	if is_corrupted_oasis:
		var okit := CorruptedOasisKit.new()
		world.add_child(okit)
		okit.setup_surface(world, p)
		nodes.append(okit)
	# Spawn buildings BEFORE props so indoor props (e.g. Fort Barracks chest) see
	# `Building._with_interior` during `PropArt.setup` and join `building_parts`.
	for b: Dictionary in p["buildings"]:
		if bool(b.get("plot", false)):
			continue
		if use_cemetery_kit and String(b.get("id", "")) == "crypt":
			continue
		var node := Building.new()
		node.setup(world, b)
		node.visible = world.is_shown(b["door_front"])
		node.set_meta("cell", b["door_front"])
		world.add_child(node)
		nodes.append(node)
	for pr: Dictionary in p["props"]:
		if use_cemetery_kit and (bool(pr.get("kit_handled", false)) or String(pr["kind"]) in ["fence", "grave", "standing_stone", "brazier", "lantern"]):
			continue
		if use_camp_kit and (bool(pr.get("kit_handled", false)) or String(pr["kind"]) in ["tent", "campfire"]):
			continue
		if use_fort_kit and (bool(pr.get("kit_handled", false)) or String(pr["kind"]) in ["campfire", "brazier", "crate"]):
			continue
		if is_swamp_grotto and BogKit.has_entrance() and bool(pr.get("kit_handled", false)):
			continue
		if is_corrupted_oasis and bool(pr.get("kit_handled", false)):
			continue
		var prop := PropArt.new()
		if String(pr["kind"]) == "chest":
			prop.dungeons = world.generator.dungeons
			if use_cemetery_kit:
				prop.cemetery_kit_chest = true
			elif use_camp_kit or use_fort_kit:
				prop.kit_chest = true
				prop.kit_chest_facing = String(pr.get("facing", "S"))
		prop.setup(world, pr["cell"], pr["kind"])
		prop.visible = world.is_shown(pr["cell"])
		world.add_child(prop)
		nodes.append(prop)
	# A town (no SettlementStreamer of its own) shows its outdoor landmarks: they were never made, so its wells and
	# stalls were invisible blocks on a bare patch. (Indoor props are the interiors' furniture.)
	if String(p.get("type", "")) == "town" and p.get("town") != null:
		var tn: SettlementTown = p["town"]
		for tp: Dictionary in tn.props:
			if not (String(tp["kind"]) in TOWN_LANDMARKS) or not tn.building_at(tp["cell"]).is_empty():
				continue
			var lm := PropArt.new()
			lm.setup(world, tp["cell"], String(tp["kind"]))
			lm.set_meta("size", int(tp.get("size", 2)))
			lm.visible = world.is_shown(tp["cell"])
			world.add_child(lm)
			nodes.append(lm)
	# Towns and villages by water: their big pier and its boats (docs/plans/docks.md; cities: SettlementStreamer).
	if String(p.get("type", "")) in ["town", "village"] and p.get("town") is SettlementTown and DockView.is_available():
		for pr: Dictionary in (p["town"] as SettlementTown).piers():
			var dv := DockView.new()
			world.add_child(dv)
			dv.setup(world, pr)
			nodes.append(dv)
	for b: Dictionary in p.get("outbuildings", []):
		var ob := Building.new()
		ob.setup(world, b)
		world.add_child(ob)
		nodes.append(ob)
	for w: Dictionary in p.get("walls", []):
		var wb := WallBlock.new()
		var wd: Dictionary = w.duplicate()
		if p.get("town") is SettlementTown:
			wd.merge(WallBlock.kit_info(p["town"], wd))  # the run / corner pieces need the neighbours
		wb.setup(world, wd)
		world.add_child(wb)
		nodes.append(wb)
	_spawn_living(p, nodes)
	return nodes


## The animals and people of a location, added to `nodes`.
func _spawn_living(p: Dictionary, nodes: Array[Node2D]) -> void:
	var k := 0
	for a: Dictionary in p.get("animals", []):
		var animal := Animal.new()
		animal.setup(world, String(a["kind"]), a["area"], hash([p["id"], "animal", k]))
		world.add_child(animal)
		nodes.append(animal)
		k += 1
	var i := 0
	for spec: Dictionary in p["npc_specs"]:
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, spec, hash([p["id"], i]))
		nodes.append(npc)
		i += 1


func _on_cells_revealed(cells: Array[Vector2i]) -> void:
	var revealed := {}
	for c in cells:
		revealed[c] = true
	for nodes: Array in _dungeon_nodes.values():
		for n in nodes:
			if not is_instance_valid(n):
				continue
			if n is PropArt and not (n as PropArt).visible and revealed.has((n as PropArt).cell):
				(n as PropArt).visible = true
			elif n is Npc and not (n as Npc).visible:
				var at: Vector2i = (n as Npc).cell
				var home_cell: Vector2i = n.get_meta("cell", Vector2i(-99999, 0)) as Vector2i
				if revealed.has(at) or revealed.has(home_cell):
					(n as Npc).visible = true
			elif n is DungeonKit:
				(n as DungeonKit).on_cells_revealed(cells)
			elif n is CaveEdges.BogFloor:
				(n as CaveEdges.BogFloor).on_cells_revealed(cells)
			elif n is CaveEdges.BloodPoolFloor:
				(n as CaveEdges.BloodPoolFloor).on_cells_revealed(cells)
			elif n is BogKit:
				(n as BogKit).on_cells_revealed(cells)
			elif n is CorruptedOasisKit:
				(n as CorruptedOasisKit).on_cells_revealed(cells)
	if _active.is_empty():
		return
	for a: Dictionary in _active.values():
		var p: Dictionary = a["poi"]
		var rect: Rect2i = p["rect"]
		var touched := false
		for c in cells:
			if rect.has_point(c):
				touched = true
				break
		if not touched:
			continue
		for n: Node2D in a["nodes"]:
			if not is_instance_valid(n):
				continue
			if n is CemeteryKit:
				(n as CemeteryKit).on_cells_revealed(cells)
				continue
			if n is CampKit:
				(n as CampKit).on_cells_revealed(cells)
				continue
			if n is FortKit:
				(n as FortKit).on_cells_revealed(cells)
				continue
			if n is BogKit:
				(n as BogKit).on_cells_revealed(cells)
				continue
			if n is CorruptedOasisKit:
				(n as CorruptedOasisKit).on_cells_revealed(cells)
				continue
			if n.visible:
				continue
			var at: Vector2i = n.cell if n is PropArt else (n.get_meta("cell", Vector2i(-99999, 0)) as Vector2i)
			if revealed.has(at) or world.exploration.is_explored(at):
				n.visible = true
		if hero != null:
			hero.discover_poi(p)


## Data-driven Kit v3 (`assets/rendered/buildings3/bog_dungeon.{png,json}`) renderer for both
## underground `bog_cave` dungeon chunks and the overworld `swamp_grotto` ("Sunken Grotto") POI.
## Uses BuildingKit / KitSlab / KitFx (multiply ground shadows at z=-1, additive glows) / LightGlow,
## and falls back cleanly to code-drawn grungy props + real 2D lights if the sheet isn't exported yet.
class BogKit extends Node2D:
	const SHEET := "bog_dungeon"
	const GROTTO_GREEN := Color(0.40, 1.0, 0.52)
	const GROTTO_LANTERN := Color(0.84, 0.92, 1.0)
	const HALF_W := 32.0
	const HALF_H := 16.0
	const STRIP := 4.0
	const SORT_BIAS := 0.02
	## Underground Y-sort forward shift (px): sorts strictly in front of MineWalls back walls (-4),
	## buttresses (-2), and corner walls (+12), while staying behind walkers on nearer cells (+16).
	const UNDERGROUND_SORT_SHIFT := 14.5

	var _world: WorldMap
	var _rect: Rect2i
	var _origin_cell: Vector2i
	var _underground := true
	var _layout: Dictionary = {}
	var _grotto_kit: Dictionary = {}

	var _decal_layer: _BogDrawLayer
	var _fallback_decals: _BogFallbackDecals
	var _ground_fx: Building.KitFx
	var _slabs_tall: Dictionary = {}
	var _slabs_low: Dictionary = {}
	var _lights: Array[LightGlow] = []

	var drawn_prop_count := 0
	var light_count := 0
	var slab_count := 0

	static func has_entrance() -> bool:
		return BuildingKit.has_piece(SHEET, "bog_cave_entrance")

	class _BogDrawLayer extends Node2D:
		var _items: Array = []

		func set_items(items: Array) -> void:
			_items = items
			queue_redraw()

		func _draw() -> void:
			for it: Array in _items:
				draw_texture_rect_region(it[0], it[1], it[2])

	## The green light filling the cave mouth: one soft additive blob (brightest low and deep in the middle,
	## fading to nothing before the arch edges, no outline), laid on the opening's plane. `quad` = the four
	## corners in screen space (left-bottom, left-top, right-top, right-bottom).
	class _MouthGlow extends Node2D:
		static var _tex: Texture2D
		var quad := PackedVector2Array()
		var tint := Color(0.40, 1.0, 0.52)
		var _seen := -1.0

		static func blob() -> Texture2D:
			if _tex == null:
				var w := 128
				var h := 160
				var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
				for y in h:
					for x in w:
						var nx := (float(x) + 0.5) / float(w) * 2.0 - 1.0
						var ny := (float(y) + 0.5) / float(h)  # 0 top .. 1 bottom
						# brightest low and deep (around 62% down), soft all round, clear at the border
						var d := (nx / 0.97) * (nx / 0.97) + ((ny - 0.60) / 0.55) * ((ny - 0.60) / 0.55)
						var a := clampf(1.0 - d, 0.0, 1.0)
						a = a * a * (3.0 - 2.0 * a)
						img.set_pixel(x, y, Color(1, 1, 1, a))
				_tex = ImageTexture.create_from_image(img)
			return _tex

		func _ready() -> void:
			var m := CanvasItemMaterial.new()
			m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
			m.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
			material = m
			z_as_relative = false
			z_index = 1

		func _process(_d: float) -> void:
			if absf(Lighting.night - _seen) > 0.01:
				_seen = Lighting.night
				queue_redraw()

		func _draw() -> void:
			var k := lerpf(0.48, 1.0, clampf(Lighting.night, 0.0, 1.0))
			var c := Color(tint.r, tint.g, tint.b, 0.9 * k)
			draw_polygon(quad, PackedColorArray([c, c, c, c]),
				PackedVector2Array([Vector2(0, 1), Vector2(0, 0), Vector2(1, 0), Vector2(1, 1)]), blob())

	class _BogFallbackDecals extends Node2D:
		var _items: Array = []  # Array of [Vector2 pos, String kind, int seed]

		func set_items(items: Array) -> void:
			_items = items
			queue_redraw()

		func _draw() -> void:
			for it: Array in _items:
				var pos: Vector2 = it[0]
				var kind := String(it[1])
				var h := int(it[2])
				if kind == "bog_plank_walkway":
					# Rotting weathered wooden plank causeway across murky sludge.
					for k in range(-2, 3):
						var py := float(k) * 4.5
						var skew := float((h + k * 7) % 5 - 2) * 0.6
						var col := Color(0.24, 0.19, 0.13, 0.92).darkened(float((h + k) % 3) * 0.08)
						draw_colored_polygon(PackedVector2Array([
							pos + Vector2(-17.0, py - 2.0 + skew),
							pos + Vector2(17.0, py - 2.0 - skew),
							pos + Vector2(17.0, py + 1.5 - skew),
							pos + Vector2(-17.0, py + 1.5 + skew),
						]), col)
				elif kind == "bog_skull_sludge":
					# Half-submerged bleached skulls & bones in stagnant olive-black mire.
					draw_circle(pos + Vector2(-4.0, 0.0), 4.0, Color(0.58, 0.56, 0.46, 0.85))
					draw_circle(pos + Vector2(5.0, 2.0), 3.2, Color(0.50, 0.49, 0.40, 0.80))
					draw_line(pos + Vector2(-8.0, 4.0), pos + Vector2(3.0, -2.0), Color(0.54, 0.52, 0.42, 0.78), 2.0)

	class _BogFallbackProp extends Node2D:
		var kind := ""
		var seed_v := 0

		func _draw() -> void:
			match kind:
				"bog_iron_brazier":
					for x in [-7.0, 0.0, 7.0]:
						draw_line(Vector2(x, 0.0), Vector2(x * 0.55, -18.0), Color(0.22, 0.23, 0.24), 2.2)
					draw_colored_polygon(PackedVector2Array([Vector2(-11, -18), Vector2(0, -24), Vector2(11, -18), Vector2(0, -13)]), Color(0.26, 0.27, 0.29))
					draw_colored_polygon(PackedVector2Array([Vector2(-6, -20), Vector2(6, -20), Vector2(0, -34)]), Color(0.76, 0.88, 0.98, 0.88))
					draw_colored_polygon(PackedVector2Array([Vector2(-3, -21), Vector2(3, -21), Vector2(0, -29)]), Color(0.94, 0.98, 1.0, 0.95))
				"bog_gibbet_post":
					draw_rect(Rect2(-2.5, -58.0, 5.0, 60.0), Color(0.24, 0.20, 0.15))
					draw_rect(Rect2(-2.5, -58.0, 20.0, 4.0), Color(0.22, 0.18, 0.14))
					draw_line(Vector2(14.0, -54.0), Vector2(14.0, -38.0), Color(0.32, 0.34, 0.32), 1.5)
					draw_rect(Rect2(8.0, -38.0, 12.0, 14.0), Color(0.22, 0.23, 0.22), false, 1.5)
				"bog_broken_cart":
					draw_colored_polygon(PackedVector2Array([Vector2(-18, -2), Vector2(12, -10), Vector2(18, -2), Vector2(-12, 6)]), Color(0.28, 0.22, 0.16))
					draw_arc(Vector2(-10, -4), 8.0, 0.0, TAU, 10, Color(0.22, 0.17, 0.12), 2.0)
				"bog_stalagmite_tall":
					var h := 44.0 + float(seed_v % 14)
					draw_colored_polygon(PackedVector2Array([Vector2(-10, 2), Vector2(-5, -h * 0.6), Vector2(0, -h), Vector2(5, -h * 0.55), Vector2(10, 2)]), Color(0.26, 0.24, 0.20))
					draw_colored_polygon(PackedVector2Array([Vector2(0, -h), Vector2(5, -h * 0.55), Vector2(10, 2), Vector2(2, 2)]), Color(0.18, 0.17, 0.14))
				"bog_rot_fungi":
					for off: Array in [[Vector2(-6, 0), 7.0, 11.0], [Vector2(4, 2), 6.0, 9.0], [Vector2(-1, 3), 5.0, 7.0]]:
						var b: Vector2 = off[0]
						var w: float = off[1]
						var fh: float = off[2]
						draw_line(b, b + Vector2(0, -fh), Color(0.34, 0.28, 0.22), 2.2)
						draw_colored_polygon(PackedVector2Array([b + Vector2(-w, -fh + 2), b + Vector2(0, -fh - 4), b + Vector2(w, -fh + 2)]), Color(0.56, 0.28, 0.22, 0.92))

	func setup_dungeon(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
		_world = world
		_layout = lay
		_grotto_kit = {}
		_rect = rect
		_origin_cell = rect.position
		_underground = true
		name = "BogKit_%d_%d" % [rect.position.x, rect.position.y]
		position = world.map_to_local(_origin_cell)
		y_sort_enabled = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		rebuild()

	func setup_grotto(world: WorldMap, poi: Dictionary) -> void:
		_world = world
		_layout = {}
		_grotto_kit = poi.get("swamp_grotto_kit", {})
		_rect = poi.get("rect", Rect2i())
		_origin_cell = poi.get("center", Vector2i.ZERO)
		_underground = false
		name = "SwampGrottoKit_%d_%d" % [_origin_cell.x, _origin_cell.y]
		position = world.map_to_local(_origin_cell)
		y_sort_enabled = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		rebuild()

	func on_cells_revealed(cells: Array[Vector2i]) -> void:
		if _world == null or _world.reveal_all:
			return
		var expanded := _rect.grow(1)
		for c in cells:
			if expanded.has_point(c):
				rebuild()
				return

	func rebuild() -> void:
		for c in get_children():
			remove_child(c)
			c.queue_free()
		_decal_layer = null
		_fallback_decals = null
		_ground_fx = null
		_slabs_tall.clear()
		_slabs_low.clear()
		_lights.clear()
		drawn_prop_count = 0
		light_count = 0
		slab_count = 0

		var show_all := _world == null or _world.reveal_all
		var rows_tall := {}
		var rows_low := {}
		var ground_items: Array = []
		var decal_items: Array = []
		var fb_decals: Array = []

		if not _grotto_kit.is_empty():
			var ent: Dictionary = _grotto_kit.get("entrance", {})
			if not ent.is_empty():
				var er: Rect2i = ent["rect"]
				if show_all or _rect_shown(er):
					var eu := float(ent["u"])
					var ev := float(ent["v"])
					if BuildingKit.has_piece(SHEET, "bog_cave_entrance"):
						var fp := _rel_fp(
							float(er.position.x) - 0.5, float(er.position.y) - 0.5,
							float(er.end.x) - 0.5, float(er.end.y) - 0.5)
						if _emit_piece(SHEET, "bog_cave_entrance", eu, ev, fp, rows_tall, ground_items, "entrance") > -0x7fffffff:
							drawn_prop_count += 1
					# The mouth is 2x its old size: faint green lantern lights on the brackets, and a
					# green witch-light spilling out of the door onto the ground in front.
					_add_light(eu - 1.68, ev + 1.7, 64.0, 55.0, GROTTO_LANTERN, 0.08, 0.35)
					_add_light(eu + 1.68, ev + 1.7, 64.0, 55.0, GROTTO_LANTERN, 0.08, 0.35)
					# The door's light falls only on the ground in front of it: a wedge as wide as the arch,
					# fading out over ~2 cells (nothing beside or behind the door is lit).
					_add_mouth_glow(eu, ev)
					var wedge := _add_light(eu, ev + 1.5, 0.0, 100.0, GROTTO_GREEN, 0.06, 2.4, 0.7)
					wedge.texture = _wedge_texture()
					wedge.texture_scale = 1.0
			for pr: Dictionary in _grotto_kit.get("props", []):
				_place_bog_prop(pr, show_all, rows_tall, rows_low, ground_items, decal_items, fb_decals)
		elif not _layout.is_empty():
			for pr: Dictionary in _layout.get("bog_props", []):
				var c: Vector2i = pr["cell"]
				if not _rect.has_point(c):
					continue
				_place_bog_prop(pr, show_all, rows_tall, rows_low, ground_items, decal_items, fb_decals)
			# Subtle pale guide glow on stairs inside dark swamp caves.
			var up_c: Vector2i = _layout["up"]
			if _rect.has_point(up_c) and (show_all or _world.is_shown(up_c)):
				_add_light(float(up_c.x), float(up_c.y), 18.0, 110.0, Color(0.76, 0.85, 0.92), 0.03, 0.52)
			if _layout.has("down"):
				var dn_c: Vector2i = _layout["down"]
				if _rect.has_point(dn_c) and (show_all or _world.is_shown(dn_c)):
					_add_light(float(dn_c.x), float(dn_c.y), 12.0, 105.0, Color(0.70, 0.80, 0.86), 0.05, 0.48)

		if not decal_items.is_empty():
			_decal_layer = _BogDrawLayer.new()
			_decal_layer.name = "BogDecals"
			_decal_layer.z_as_relative = false
			_decal_layer.z_index = -1
			_decal_layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			add_child(_decal_layer)
			_decal_layer.set_items(decal_items)

		if not fb_decals.is_empty():
			_fallback_decals = _BogFallbackDecals.new()
			_fallback_decals.name = "BogFallbackDecals"
			_fallback_decals.z_as_relative = false
			_fallback_decals.z_index = -1
			add_child(_fallback_decals)
			_fallback_decals.set_items(fb_decals)

		if not ground_items.is_empty():
			_ground_fx = Building.KitFx.new()
			_ground_fx.name = "GroundShadows"
			_ground_fx.setup("ground")
			add_child(_ground_fx)
			_ground_fx.set_items(ground_items, false)

		_sync_slabs(rows_low, _slabs_low, false)
		_sync_slabs(rows_tall, _slabs_tall, true)
		slab_count = _slabs_tall.size() + _slabs_low.size()

	func _place_bog_prop(pr: Dictionary, show_all: bool, rows_tall: Dictionary, rows_low: Dictionary,
			ground_items: Array, decal_items: Array, fb_decals: Array) -> void:
		var c: Vector2i = pr["cell"]
		if not show_all and not _world.is_shown(c):
			return
		var kind := String(pr["kind"])
		var u := float(c.x)
		var v := float(c.y)
		var flat := bool(pr.get("flat", false)) or kind in ["bog_plank_walkway", "bog_skull_sludge"]
		var tall := bool(pr.get("tall", false)) or kind in ["bog_gibbet_post", "bog_stalagmite_tall"]
		var has_art := BuildingKit.has_piece(SHEET, kind)

		if flat:
			if has_art:
				var m: Dictionary = BuildingKit.sheet(SHEET).get(kind, {})
				var tex := BuildingKit.page(m) if not m.is_empty() else null
				if tex != null:
					var at := _p(u, v, 0.0).round()
					decal_items.append([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m)])
					drawn_prop_count += 1
					return
			fb_decals.append([_p(u, v, 0.0), kind, posmod(hash([c.x, c.y, kind]), 1000)])
			drawn_prop_count += 1
			return

		if has_art:
			var fp := _rel_fp(u - 0.4, v - 0.4, u + 0.4, v + 0.4)
			if _emit_piece(SHEET, kind, u, v, fp, rows_tall if tall else rows_low, ground_items, kind) > -0x7fffffff:
				drawn_prop_count += 1
		else:
			var fb := _BogFallbackProp.new()
			fb.kind = kind
			fb.seed_v = posmod(hash([c.x, c.y, kind]), 1000)
			fb.position = _p(u, v, 0.0)
			if tall:
				fb.material = WorldMap.see_through
			add_child(fb)
			drawn_prop_count += 1

		match kind:
			"bog_iron_brazier":
				_add_light(u, v, 28.0, 175.0, Color(0.84, 0.92, 1.0), 0.12, 0.95)
			"bog_rot_fungi":
				_add_light(u, v, 14.0, 85.0, Color(0.75, 0.42, 0.34), 0.05, 0.48)

	func _p(u: float, v: float, z: float = 0.0) -> Vector2:
		var du := u - float(_origin_cell.x)
		var dv := v - float(_origin_cell.y)
		return Vector2((du - dv) * HALF_W, (du + dv) * HALF_H - z)

	func _rel_fp(u0: float, v0: float, u1: float, v1: float) -> Array:
		var ox := float(_origin_cell.x)
		var oy := float(_origin_cell.y)
		return [u0 - ox, v0 - oy, u1 - ox, v1 - oy]

	func _rect_shown(r: Rect2i) -> bool:
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				if _world.is_shown(Vector2i(x, y)):
					return true
		return false

	func _emit_piece(sheet_name: String, id: String, u: float, v: float, fp: Array,
			rows: Dictionary, ground_items: Array, role: String) -> int:
		var m: Dictionary = BuildingKit.sheet(sheet_name).get(id, {})
		var tex := BuildingKit.page(m) if not m.is_empty() else null
		if tex == null:
			return -0x7fffffff
		var at := _p(u, v, 0.0).round()
		var front_n := _cut([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m), id, fp], fp, rows, 0)
		var kp := {"sheet": sheet_name, "id": id, "u": u, "v": v, "z": 0.0, "order": 0.0, "role": role, "part": ""}
		var one: Array[Dictionary] = [kp]
		for g in BuildingKit.glow_pieces(one):
			var gm := BuildingKit.meta(g)
			var gt := BuildingKit.page(gm)
			if gt != null:
				_cut([gt, BuildingKit.dest_rect(gm, at), BuildingKit.src_rect(gm)], fp, rows, 1)
		for sh in BuildingKit.shadow_pieces(one):
			var sm := BuildingKit.meta(sh)
			var st := BuildingKit.page(sm)
			if st == null:
				continue
			if String(sh["role"]) == "shadow_ground":
				var lift_z := float(sh.get("lift", 0.0)) + float(sh.get("ground_z", 0.0))
				var sat := (_p(u, v, float(sh.get("lift", 0.0)) - lift_z) + lift_z * BuildingKit.ground_shift(String(sh["sheet"]))).round()
				ground_items.append([st, BuildingKit.dest_rect(sm, sat), BuildingKit.src_rect(sm)])
			else:
				_cut([st, BuildingKit.dest_rect(sm, at), BuildingKit.src_rect(sm)], fp, rows, 2)
		return front_n

	func _add_light(u: float, v: float, z_px: float, radius: float, color: Color, flicker: float, energy: float, day_floor := 0.0) -> LightGlow:
		var g := Lighting.add(self, radius, color, _p(u, v, z_px), flicker, energy)
		g.day_floor = day_floor
		_lights.append(g)
		light_count += 1
		return g

	## The arch opening (about 2 cells wide, ~2.6 cells high, on the front plane of the mouth), inset a little.
	func _add_mouth_glow(eu: float, ev: float) -> void:
		var g := _MouthGlow.new()
		g.name = "MouthGlow"
		var fv := ev + 1.22
		var hw := 1.0
		# above the threshold slab (z) so the slab's top face is left to the ground wedge
		g.quad = PackedVector2Array([_p(eu - hw, fv, 16.0), _p(eu - hw, fv, 112.0), _p(eu + hw, fv, 112.0), _p(eu + hw, fv, 16.0)])
		add_child(g)

	## A light texture shaped like the door's ground spill, in screen space (the game's +y runs down-left):
	## starts at the centre pixel, as wide as the arch (about 1 cell each side), widening a little and
	## fading over ~2.2 cells.
	static var _wedge: Texture2D

	static func _wedge_texture() -> Texture2D:
		if _wedge != null:
			return _wedge
		var n := 256
		var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
		for py in n:
			for px in n:
				var xs := float(px - n / 2) + 0.5
				var ys := float(py - n / 2) + 0.5
				var du := (xs / HALF_W + ys / HALF_H) * 0.5
				var dv := (ys / HALF_H - xs / HALF_W) * 0.5
				var a := 0.0
				if dv > -0.15:
					var t := clampf(dv / 2.2, 0.0, 1.0)
					var hw := 0.95 + 0.25 * dv
					var side := clampf((hw - absf(du)) / 0.35, 0.0, 1.0)
					var head := clampf((dv + 0.15) / 0.3, 0.0, 1.0)
					a = side * head * pow(1.0 - t, 1.4)
				img.set_pixel(px, py, Color(a, a, a, 1.0))
		_wedge = ImageTexture.create_from_image(img)
		return _wedge

	func _depth_at(fp: Array, x: float) -> float:
		return BuildingKit.front_at(fp, x / HALF_W) - SORT_BIAS

	func _row_y(n: int) -> float:
		return (float(n) + 0.5) * HALF_H

	func _cut(it: Array, fp: Array, rows: Dictionary, kind: int) -> int:
		var dest: Rect2 = it[1]
		var x0 := dest.position.x
		var x1 := dest.end.x
		if x1 <= x0:
			return -0x7fffffff
		var g0 := floorf(x0 / STRIP) * STRIP
		var ncol := ceili((x1 - g0) / STRIP)
		var i := 0
		var run_x := x0
		var cur := 0
		var best := -0x7fffffff
		while i < ncol:
			var a := maxf(x0, g0 + i * STRIP)
			var g := _depth_at(fp, (a + minf(x1, g0 + (i + 1) * STRIP)) * 0.5)
			var n := floori(g)
			if i == 0:
				cur = n
			elif n != cur:
				_put(it, run_x, a, cur, rows, kind)
				best = maxi(best, cur)
				run_x = a
				cur = n
			var room := minf(g - floorf(g), floorf(g) + 1.0 - g)
			i += 1 + maxi(0, floori(room * HALF_W / STRIP - 0.001))
		_put(it, run_x, x1, cur, rows, kind)
		return maxi(best, cur)

	func _put(it: Array, xa: float, xb: float, n: int, rows: Dictionary, kind: int) -> void:
		var dest: Rect2 = it[1]
		var src: Rect2 = it[2]
		var k := src.size.x / dest.size.x
		var o := it.duplicate()
		o[1] = Rect2(xa, dest.position.y - _row_y(n), xb - xa, dest.size.y)
		o[2] = Rect2(src.position.x + (xa - dest.position.x) * k, src.position.y, (xb - xa) * k, src.size.y)
		if not rows.has(n):
			rows[n] = [[], [], []]
		(rows[n][kind] as Array).append(o)

	func _sync_slabs(rows: Dictionary, target: Dictionary, use_see_through: bool) -> void:
		var keys: Array[int] = []
		for n: int in rows:
			keys.append(n)
		keys.sort()
		for n in keys:
			var s := Building.KitSlab.new()
			s.name = "%sSlab%d" % ["Tall" if use_see_through else "Low", n]
			if use_see_through:
				s.material = WorldMap.see_through
			s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			add_child(s)
			s.position = Vector2(0.0, _row_y(n))
			target[n] = s
			var l: Array = rows[n]
			s.set_items(l[0], l[1], l[2], _underground)


## Data-driven Kit v3 (`assets/rendered/buildings3/corrupted_oasis.{png,json}` + `_glow.png`)
## renderer for BOTH the desert surface sinkhole POI (`corrupted_oasis`) and underground
## "The Sunken Maw" dungeon chunks (`style == "corrupted_oasis"`).
## - Reuses `desert_flora.png` & `desert_ruins.png` directly with `corrupted_prop.gdshader`
##   (0 KB duplicate sheets).
## - Animates rising dark smoke wisps + pulsing crimson abyssal crater glow (`day_floor = 0.7`).
## - Falls back cleanly to code-drawn props & glowing crater abyss when the kit PNG isn't exported yet.
class CorruptedOasisKit extends Node2D:
	const SHEET := "corrupted_oasis"
	const CRIMSON_GLOW := Color(0.88, 0.12, 0.14)
	const PORTAL_RUBY := Color(0.85, 0.10, 0.10)
	const CYAN_FIN_GLOW := Color(0.18, 0.88, 0.92)
	const SAND_STAIR_GLOW := Color(0.95, 0.62, 0.36)
	const HALF_W := 32.0
	const HALF_H := 16.0
	const STRIP := 4.0
	const SORT_BIAS := 0.02
	## Underground Y-sort forward shift (px): sorts strictly in front of MineWalls back walls (-4),
	## buttresses (-2), and corner walls (+12), while staying behind walkers on nearer cells (+16).
	const UNDERGROUND_SORT_SHIFT := 14.5

	static var _char_mat: ShaderMaterial
	static var _ruin_mat: ShaderMaterial
	static var _reused_tex: Dictionary = {}  # sheet_key -> Texture2D
	static var _reused_meta: Dictionary = {}  # sheet_key -> {scale, cell, frames}

	var _world: WorldMap
	var _rect: Rect2i
	var _origin_cell: Vector2i
	var _underground := true
	var _layout: Dictionary = {}
	var _surface_kit: Dictionary = {}

	var _decal_layer: BogKit._BogDrawLayer
	var _fallback_decals: _OasisFallbackDecals
	var _ground_fx: Building.KitFx
	var _slabs_tall: Dictionary = {}
	var _slabs_low: Dictionary = {}
	var _lights: Array[LightGlow] = []
	var _prop_cell_set: Dictionary = {}

	var drawn_prop_count := 0
	var reused_prop_count := 0
	var light_count := 0
	var slab_count := 0

	static func has_crater() -> bool:
		return BuildingKit.has_piece(SHEET, "crater_pit")

	static func charred_material() -> ShaderMaterial:
		if _char_mat == null:
			var sh := load("res://shaders/corrupted_prop.gdshader") as Shader
			if sh != null:
				_char_mat = ShaderMaterial.new()
				_char_mat.shader = sh
				_char_mat.set_shader_parameter("char_tint", Color(0.22, 0.16, 0.18))
				_char_mat.set_shader_parameter("ember_tint", Color(0.60, 0.14, 0.14))
				_char_mat.set_shader_parameter("char_strength", 0.78)
				_char_mat.set_shader_parameter("ember_strength", 0.14)
		return _char_mat

	## Warm weathered sandstone shader for reused desert_ruins (mild soot only, zero purple-rose).
	static func weathered_ruin_material() -> ShaderMaterial:
		if _ruin_mat == null:
			var sh := load("res://shaders/corrupted_prop.gdshader") as Shader
			if sh != null:
				_ruin_mat = ShaderMaterial.new()
				_ruin_mat.shader = sh
				_ruin_mat.set_shader_parameter("char_tint", Color(0.76, 0.58, 0.40))
				_ruin_mat.set_shader_parameter("ember_tint", Color(0.55, 0.36, 0.22))
				_ruin_mat.set_shader_parameter("char_strength", 0.26)
				_ruin_mat.set_shader_parameter("ember_strength", 0.06)
		return _ruin_mat

	static func _reused_info(sheet_key: String) -> Dictionary:
		if not _reused_meta.has(sheet_key):
			var jpath := TerrainArt.DESERT_FLORA_JSON if sheet_key == "desert_flora" else TerrainArt.DESERT_RUIN_JSON
			var tpath := TerrainArt.DESERT_FLORA_SHEET if sheet_key == "desert_flora" else TerrainArt.DESERT_RUIN_SHEET
			var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(jpath)) if FileAccess.file_exists(jpath) else {}
			_reused_meta[sheet_key] = parsed if parsed is Dictionary else {}
			_reused_tex[sheet_key] = load(tpath) as Texture2D if ResourceLoader.exists(tpath) else null
		return _reused_meta[sheet_key]

	class _OasisFallbackDecals extends Node2D:
		var _items: Array = []  # Array of [Vector2 pos, String kind, int seed]

		func set_items(items: Array) -> void:
			_items = items
			queue_redraw()

		func _draw() -> void:
			for it: Array in _items:
				var pos: Vector2 = it[0]
				var h := int(it[2])
				var pts := PackedVector2Array()
				for i in 8:
					var a := TAU * float(i) / 8.0
					var rx := (22.0 + float((h + i * 5) % 6))
					var ry := rx * 0.5
					pts.append(pos + Vector2(cos(a) * rx, sin(a) * ry))
				draw_colored_polygon(pts, Color(0.08, 0.05, 0.065, 0.85))
				draw_line(pos + Vector2(-10.0, -2.0), pos + Vector2(9.0, 3.0), Color(0.75, 0.14, 0.18, 0.42), 1.6)

	class _OasisFallbackProp extends Node2D:
		var kind := ""
		var seed_v := 0

		func _draw() -> void:
			match kind:
				"crater_pit":
					# 12x12 (2x expanded) gaping sinkhole crater rim + abyssal crimson-black chasm.
					var rim := PackedVector2Array()
					var pit := PackedVector2Array()
					for i in 20:
						var a := TAU * float(i) / 20.0
						var w := 1.0 + 0.06 * sin(a * 5.0 + float(seed_v))
						rim.append(Vector2(cos(a) * 348.0 * w, sin(a) * 174.0 * w))
						pit.append(Vector2(cos(a) * 258.0 * w, sin(a) * 129.0 * w + 10.0))
					draw_colored_polygon(rim, Color(0.18, 0.11, 0.12, 0.96))
					draw_colored_polygon(pit, Color(0.03, 0.01, 0.02, 0.98))
					draw_polyline(pit, Color(0.85, 0.14, 0.18, 0.72), 4.0, true)
				"obsidian_fin_cyan_a", "obsidian_fin_cyan_b":
					var flip := -1.0 if kind.ends_with("_b") else 1.0
					draw_colored_polygon(PackedVector2Array([
						Vector2(-12 * flip, 2), Vector2(-6 * flip, -44), Vector2(4 * flip, -62), Vector2(14 * flip, -26), Vector2(10 * flip, 2),
					]), Color(0.09, 0.08, 0.11, 0.96))
					draw_line(Vector2(-2 * flip, -6), Vector2(3 * flip, -52), Color(0.16, 0.88, 0.94, 0.85), 2.4)
					draw_line(Vector2(4 * flip, -12), Vector2(8 * flip, -34), Color(0.24, 0.96, 1.0, 0.65), 1.5)
				"purple_vines_a", "purple_vines_b", "purple_vines_c":
					for k in 3:
						var ang := float(k) * 2.1 + float(seed_v) * 0.2
						var tip := Vector2(cos(ang) * 20.0, sin(ang) * 10.0 - 4.0)
						draw_line(Vector2.ZERO, tip, Color(0.32, 0.12, 0.40, 0.92), 3.2)
						draw_circle(tip * 0.6, 3.2, Color(0.56, 0.18, 0.52, 0.85))
				"sandstone_balustrade_x", "sandstone_balustrade_y":
					var dx := 22.0 if kind.ends_with("_x") else -22.0
					draw_colored_polygon(PackedVector2Array([
						Vector2(-dx, -4), Vector2(dx, 6), Vector2(dx, -10), Vector2(-dx, -20),
					]), Color(0.52, 0.35, 0.24, 0.95))
				"cavern_pillar_a", "cavern_pillar_b":
					var h := 74.0 if kind.ends_with("_a") else 56.0
					draw_rect(Rect2(-12, -h, 24, h + 4), Color(0.48, 0.32, 0.22, 0.96))
					draw_rect(Rect2(-14, -h - 6, 28, 8), Color(0.58, 0.40, 0.28, 0.96))

	## Animated rising soft-feathered volumetric smoke wisps + pulsing ruby-crimson glow
	## rising directly from the gaping central sinkhole crater pit (the dungeon entrance).
	class _CraterSmokeAndGlow extends Node2D:
		static var _blob_tex: Texture2D
		static var _smoke_tex: Texture2D
		var radius_x := 252.0
		var radius_y := 126.0
		var _t := 0.0

		static func blob() -> Texture2D:
			if _blob_tex == null:
				var n := 128
				var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
				for y in n:
					for x in n:
						var nx := (float(x) + 0.5) / float(n) * 2.0 - 1.0
						var ny := (float(y) + 0.5) / float(n) * 2.0 - 1.0
						var d := nx * nx + ny * ny
						var a := clampf(1.0 - d, 0.0, 1.0)
						a = a * a * (3.0 - 2.0 * a)
						img.set_pixel(x, y, Color(1, 1, 1, a))
				_blob_tex = ImageTexture.create_from_image(img)
			return _blob_tex

		## Soft Gaussian-feathered radial smoke puff texture (zero hard circle edges).
		static func smoke_blob() -> Texture2D:
			if _smoke_tex == null:
				var n := 128
				var img := Image.create(n, n, false, Image.FORMAT_RGBA8)
				for y in n:
					for x in n:
						var nx := (float(x) + 0.5) / float(n) * 2.0 - 1.0
						var ny := (float(y) + 0.5) / float(n) * 2.0 - 1.0
						var r2 := nx * nx + ny * ny
						if r2 >= 1.0:
							img.set_pixel(x, y, Color(1, 1, 1, 0.0))
							continue
						# Smooth Gaussian core tapering cleanly to 0 well before the border.
						var edge := clampf(1.0 - r2, 0.0, 1.0)
						var a := exp(-r2 * 3.6) * edge * edge
						img.set_pixel(x, y, Color(1, 1, 1, clampf(a, 0.0, 1.0)))
				_smoke_tex = ImageTexture.create_from_image(img)
			return _smoke_tex

		func _ready() -> void:
			z_as_relative = false
			z_index = 2

		func _process(delta: float) -> void:
			_t += delta
			queue_redraw()

		func _draw() -> void:
			var pulse := 0.74 + 0.26 * sin(_t * 2.4)
			var day_boost := lerpf(0.70, 1.0, clampf(Lighting.night, 0.0, 1.0))
			var g_alpha := 0.54 * pulse * day_boost
			var cy := -6.0
			# Pulsing deep ruby-crimson glow core inside the gaping crater pit.
			var rect := Rect2(-radius_x, -radius_y + cy, radius_x * 2.0, radius_y * 2.0)
			draw_texture_rect(blob(), rect, false, Color(0.88, 0.10, 0.12, g_alpha))
			var inner := Rect2(-radius_x * 0.52, -radius_y * 0.52 + cy, radius_x * 1.04, radius_y * 1.04)
			draw_texture_rect(blob(), inner, false, Color(1.0, 0.26, 0.22, g_alpha * 0.65))
			# Volumetric rising smoke wisps using soft radial-falloff smoke_blob() filling the massive 12x12 chasm.
			var count := 10
			var stex := smoke_blob()
			var btex := blob()
			for i in count:
				var phase := fposmod(_t * 0.24 + float(i) / float(count), 1.0)
				var sx := sin(_t * 0.85 + float(i) * 2.3) * (radius_x * 0.40) + cos(float(i) * 1.7) * (radius_x * 0.26)
				var sy := -phase * 138.0 - 4.0
				var rx := 36.0 + phase * 48.0
				var ry := rx * 0.78
				var sa := sin(phase * PI) * 0.17
				# Warm crimson-ash tint low near the pit, cooling gently into dark charcoal mist as it rises.
				var col := Color(0.28, 0.07, 0.07, sa).lerp(Color(0.08, 0.06, 0.07, sa), clampf(phase * 1.35, 0.0, 1.0))
				draw_texture_rect(stex, Rect2(sx - rx, sy - ry, rx * 2.0, ry * 2.0), false, col)
				if i % 2 == 0:
					var mr := 6.5 * (1.0 - phase * 0.5)
					draw_texture_rect(btex, Rect2(sx * 0.7 - mr, sy * 0.85 - mr, mr * 2.0, mr * 2.0), false, Color(0.96, 0.18, 0.16, sa * 1.4))

	func setup_dungeon(world: WorldMap, lay: Dictionary, rect: Rect2i) -> void:
		_world = world
		_layout = lay
		_surface_kit = {}
		_rect = rect
		_origin_cell = rect.position
		_underground = true
		name = "CorruptedOasisDungeonKit_%d_%d" % [rect.position.x, rect.position.y]
		position = world.map_to_local(_origin_cell)
		y_sort_enabled = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		rebuild()

	func setup_surface(world: WorldMap, poi: Dictionary) -> void:
		_world = world
		_layout = {}
		_surface_kit = poi.get("corrupted_oasis_kit", {})
		_rect = poi.get("rect", Rect2i())
		_origin_cell = poi.get("center", Vector2i.ZERO)
		_underground = false
		_prop_cell_set.clear()
		var crater: Dictionary = _surface_kit.get("crater", {})
		if crater.has("rect"):
			var cr: Rect2i = crater["rect"]
			for cy in range(cr.position.y, cr.end.y):
				for cx in range(cr.position.x, cr.end.x):
					_prop_cell_set[Vector2i(cx, cy)] = true
		for pr: Dictionary in _surface_kit.get("props", []):
			_prop_cell_set[pr["cell"]] = true
		name = "CorruptedOasisSurfaceKit_%d_%d" % [_origin_cell.x, _origin_cell.y]
		position = world.map_to_local(_origin_cell)
		y_sort_enabled = true
		texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		rebuild()

	func on_cells_revealed(cells: Array[Vector2i]) -> void:
		if _world == null or _world.reveal_all:
			return
		var expanded := _rect.grow(1)
		for c in cells:
			if expanded.has_point(c):
				if _prop_cell_set.is_empty() or _prop_cell_set.has(c):
					rebuild()
					return

	func rebuild() -> void:
		for ch in get_children():
			remove_child(ch)
			ch.queue_free()
		_decal_layer = null
		_fallback_decals = null
		_ground_fx = null
		_slabs_tall.clear()
		_slabs_low.clear()
		_lights.clear()
		drawn_prop_count = 0
		reused_prop_count = 0
		light_count = 0
		slab_count = 0

		var show_all := _world == null or _world.reveal_all
		var rows_tall := {}
		var rows_low := {}
		var ground_items: Array = []
		var decal_items: Array = []
		var fb_decals: Array = []

		if not _surface_kit.is_empty():
			var crater: Dictionary = _surface_kit.get("crater", {})
			if not crater.is_empty():
				var cr: Rect2i = crater["rect"]
				if show_all or _rect_shown(cr):
					var cu := float(crater["u"])
					var cv := float(crater["v"])
					var crater_lift := _dune_lift(cu, cv)
					if BuildingKit.has_piece(SHEET, "crater_pit"):
						var fp := _rel_fp(
							float(cr.position.x) - 0.5, float(cr.position.y) - 0.5,
							float(cr.end.x) - 0.5, float(cr.end.y) - 0.5)
						if _emit_piece(SHEET, "crater_pit", cu, cv, fp, rows_low, ground_items, "crater", crater_lift) > -0x7fffffff:
							drawn_prop_count += 1
					else:
						var fb := _OasisFallbackProp.new()
						fb.kind = "crater_pit"
						fb.seed_v = posmod(hash([cr.position.x, cr.position.y]), 1000)
						fb.position = _p(cu, cv, crater_lift)
						fb.z_index = -1
						add_child(fb)
						drawn_prop_count += 1
					# Animated rising dark smoke wisps + pulsing crimson abyssal crater glow (`day_floor = 0.7`).
					var fx := _CraterSmokeAndGlow.new()
					fx.name = "CraterSmokeAndGlow"
					fx.position = _p(cu, cv, crater_lift)
					add_child(fx)
					_add_light(cu, cv, 24.0 + crater_lift, 420.0, CRIMSON_GLOW, 0.12, 1.85, 0.7)
					_add_light(cu - 3.0, cv - 2.5, 18.0 + crater_lift, 260.0, CRIMSON_GLOW, 0.10, 1.15, 0.65)
					_add_light(cu + 2.8, cv + 2.2, 18.0 + crater_lift, 260.0, CRIMSON_GLOW, 0.10, 1.15, 0.65)
			for pr: Dictionary in _surface_kit.get("props", []):
				_place_prop(pr, show_all, rows_tall, rows_low, ground_items, decal_items, fb_decals)
		elif not _layout.is_empty():
			for pr: Dictionary in _layout.get("corrupted_props", []):
				var c: Vector2i = pr["cell"]
				if not _rect.has_point(c):
					continue
				_place_prop(pr, show_all, rows_tall, rows_low, ground_items, decal_items, fb_decals)
			# Localized ruby-crimson glow over blood pools in this chunk (restrained for moody shadow contrast).
			var pool_lights: Array[Vector2i] = []
			for pc: Vector2i in (_layout.get("blood_pools", {}) as Dictionary):
				if not _rect.has_point(pc) or (not show_all and not _world.is_shown(pc)):
					continue
				var too_close := false
				for existing in pool_lights:
					if Vector2(pc - existing).length() < 4.5:
						too_close = true
						break
				if not too_close:
					pool_lights.append(pc)
					_add_light(float(pc.x), float(pc.y), 10.0, 110.0, PORTAL_RUBY, 0.06, 0.42, 0.0)
			# Warm sandstone guide glow on stairs (NO green mist!).
			var up_c: Vector2i = _layout["up"]
			if _rect.has_point(up_c) and (show_all or _world.is_shown(up_c)):
				_add_light(float(up_c.x), float(up_c.y), 20.0, 120.0, SAND_STAIR_GLOW, 0.03, 0.58)
			if _layout.has("down"):
				var dn_c: Vector2i = _layout["down"]
				if _rect.has_point(dn_c) and (show_all or _world.is_shown(dn_c)):
					_add_light(float(dn_c.x), float(dn_c.y), 14.0, 115.0, PORTAL_RUBY, 0.06, 0.52)
			# Ominous ruby-shadow glow across the colossal Level 3 boss cavern center.
			var br: Rect2i = _layout.get("boss_room", Rect2i())
			if br.has_area():
				var bc := br.get_center()
				if _rect.has_point(bc) and (show_all or _world.is_shown(bc)):
					_add_light(float(bc.x), float(bc.y), 28.0, 300.0, PORTAL_RUBY, 0.06, 0.42)

		if not decal_items.is_empty():
			_decal_layer = BogKit._BogDrawLayer.new()
			_decal_layer.name = "OasisDecals"
			_decal_layer.z_as_relative = false
			_decal_layer.z_index = -1
			_decal_layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			add_child(_decal_layer)
			_decal_layer.set_items(decal_items)

		if not fb_decals.is_empty():
			_fallback_decals = _OasisFallbackDecals.new()
			_fallback_decals.name = "OasisFallbackDecals"
			_fallback_decals.z_as_relative = false
			_fallback_decals.z_index = -1
			add_child(_fallback_decals)
			_fallback_decals.set_items(fb_decals)

		if not ground_items.is_empty():
			_ground_fx = Building.KitFx.new()
			_ground_fx.name = "GroundShadows"
			_ground_fx.setup("ground")
			add_child(_ground_fx)
			_ground_fx.set_items(ground_items, false)

		_sync_slabs(rows_low, _slabs_low, false)
		_sync_slabs(rows_tall, _slabs_tall, true)
		slab_count = _slabs_tall.size() + _slabs_low.size()

	## Signed vertical pixel offset matching continuous desert dunes (positive) AND sunken
	## Corrupted Oasis downhill crater bowls (negative) so every prop sits 100% flush on the ground.
	func _dune_lift(u: float, v: float) -> float:
		if _underground or _world == null or _world.generator == null or _world.generator.desert_dunes == null:
			return 0.0
		return _world.generator.desert_dunes.dune_height(Vector2(u, v)) * Heights.level_px()

	func _place_prop(pr: Dictionary, show_all: bool, rows_tall: Dictionary, rows_low: Dictionary,
			ground_items: Array, decal_items: Array, fb_decals: Array) -> void:
		var c: Vector2i = pr["cell"]
		if not show_all and not _world.is_shown(c):
			return
		var kind := String(pr["kind"])
		var sheet_key := String(pr.get("sheet", SHEET))
		var u := float(c.x)
		var v := float(c.y)
		var lift := _dune_lift(u, v)
		var flat := bool(pr.get("flat", false)) or kind in ["scorched_earth_a", "scorched_earth_b"]
		var tall := bool(pr.get("tall", false)) or kind in ["obsidian_fin_cyan_a", "obsidian_fin_cyan_b", "cavern_pillar_a", "cavern_pillar_b"]

		if sheet_key == "desert_flora" or sheet_key == "desert_ruins":
			var is_sandstone := bool(pr.get("sandstone", false)) or sheet_key == "desert_ruins"
			if _place_charred_reused(sheet_key, kind, u, v, lift, is_sandstone):
				reused_prop_count += 1
				drawn_prop_count += 1
			return

		var has_art := BuildingKit.has_piece(SHEET, kind)
		if flat:
			if has_art:
				var m: Dictionary = BuildingKit.sheet(SHEET).get(kind, {})
				var tex := BuildingKit.page(m) if not m.is_empty() else null
				if tex != null:
					if lift > 1.0:
						# On raised outer dunes, sort lifted scorched plates just after the dune strip
						# and just before standing walkers/props on the same diagonal.
						var fp_flat := _rel_fp(u - 0.8, v - 0.8, u + 0.1, v + 0.1)
						if _emit_piece(SHEET, kind, u, v, fp_flat, rows_low, ground_items, kind, lift) > -0x7fffffff:
							drawn_prop_count += 1
							return
					var at := _p(u, v, lift).round()
					decal_items.append([tex, BuildingKit.dest_rect(m, at), BuildingKit.src_rect(m)])
					drawn_prop_count += 1
					return
			fb_decals.append([_p(u, v, lift), kind, posmod(hash([c.x, c.y, kind]), 1000)])
			drawn_prop_count += 1
			return

		if has_art:
			var pad := 0.42
			var fp := _rel_fp(u - pad, v - pad, u + pad, v + pad)
			if _emit_piece(SHEET, kind, u, v, fp, rows_tall if tall else rows_low, ground_items, kind, lift) > -0x7fffffff:
				drawn_prop_count += 1
		else:
			var fb := _OasisFallbackProp.new()
			fb.kind = kind
			fb.seed_v = posmod(hash([c.x, c.y, kind]), 1000)
			var shift_y := UNDERGROUND_SORT_SHIFT if _underground else 0.0
			if absf(lift) > 0.5 or shift_y != 0.0:
				var holder := Node2D.new()
				holder.position = _p(u, v, 0.0) + Vector2(0.0, shift_y)
				fb.position = Vector2(0.0, -lift - shift_y)
				if tall:
					fb.material = WorldMap.see_through
				holder.add_child(fb)
				add_child(holder)
			else:
				fb.position = _p(u, v, 0.0)
				if tall:
					fb.material = WorldMap.see_through
				add_child(fb)
			drawn_prop_count += 1

		match kind:
			"obsidian_fin_cyan_a", "obsidian_fin_cyan_b":
				_add_light(u, v, 34.0 + lift, 115.0, CYAN_FIN_GLOW, 0.06, 0.75, 0.45 if not _underground else 0.0)

	## Draws a reused frame from `desert_flora.png` (charred flora or weathered sandstone rocks)
	## or `desert_ruins.png` (warm weathered sandstone), smoothly lifted by `dune_height` on dunes.
	func _place_charred_reused(sheet_key: String, kind: String, u: float, v: float, lift: float = 0.0,
			use_sandstone: bool = false) -> bool:
		var info := _reused_info(sheet_key)
		var tex: Texture2D = _reused_tex.get(sheet_key)
		var frames: Dictionary = info.get("frames", {})
		var key := kind
		if not frames.has(key) and key == "palm_med" and frames.has("palm_lean"):
			key = "palm_lean"
		if tex == null or not frames.has(key):
			return false
		var f: Dictionary = frames[key]
		var sc := float(info.get("scale", 2.0))
		var cell_px := int(info.get("cell", 128))
		var fc: Array = f["cell"]
		var fs: Array = f["size"]
		var fg: Array = f["ground"]
		var sp := Sprite2D.new()
		sp.texture = tex
		sp.region_enabled = true
		sp.region_rect = Rect2(int(fc[0]) * cell_px, int(fc[1]) * cell_px, int(fs[0]) * cell_px, int(fs[1]) * cell_px)
		sp.centered = false
		sp.offset = -Vector2(float(fg[0]), float(fg[1]))
		sp.scale = Vector2.ONE / sc
		sp.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		var mat := weathered_ruin_material() if use_sandstone else charred_material()
		if mat != null:
			sp.material = mat
		else:
			sp.modulate = Color(0.86, 0.78, 0.68) if use_sandstone else Color(0.28, 0.20, 0.22)
		var shift_y := UNDERGROUND_SORT_SHIFT if _underground else 0.0
		if absf(lift) > 0.5 or shift_y != 0.0:
			# Preserve level-0 Y-sorting anchor on surface; underground shifts forward past MineWalls rock faces.
			var holder := Node2D.new()
			holder.position = _p(u, v, 0.0) + Vector2(0.0, shift_y)
			sp.position = Vector2(0.0, -lift - shift_y)
			holder.add_child(sp)
			add_child(holder)
		else:
			sp.position = _p(u, v, 0.0)
			add_child(sp)
		return true

	func _p(u: float, v: float, z: float = 0.0) -> Vector2:
		var du := u - float(_origin_cell.x)
		var dv := v - float(_origin_cell.y)
		return Vector2((du - dv) * HALF_W, (du + dv) * HALF_H - z)

	func _rel_fp(u0: float, v0: float, u1: float, v1: float) -> Array:
		var ox := float(_origin_cell.x)
		var oy := float(_origin_cell.y)
		return [u0 - ox, v0 - oy, u1 - ox, v1 - oy]

	func _rect_shown(r: Rect2i) -> bool:
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				if _world.is_shown(Vector2i(x, y)):
					return true
		return false

	func _emit_piece(sheet_name: String, id: String, u: float, v: float, fp: Array,
			rows: Dictionary, ground_items: Array, role: String, lift: float = 0.0) -> int:
		var m: Dictionary = BuildingKit.sheet(sheet_name).get(id, {})
		var tex := BuildingKit.page(m) if not m.is_empty() else null
		if tex == null:
			return -0x7fffffff
		var at := _p(u, v, lift).round()
		var drect := BuildingKit.dest_rect(m, at)
		var uni_n := roundi((u - float(_origin_cell.x)) + (v - float(_origin_cell.y)))
		var front_n := 0
		if _underground:
			_put([tex, drect, BuildingKit.src_rect(m), id, fp], drect.position.x, drect.end.x, uni_n, rows, 0)
			front_n = uni_n
		else:
			front_n = _cut([tex, drect, BuildingKit.src_rect(m), id, fp], fp, rows, 0)
		var kp := {"sheet": sheet_name, "id": id, "u": u, "v": v, "z": 0.0, "order": 0.0, "role": role, "part": ""}
		var one: Array[Dictionary] = [kp]
		for g in BuildingKit.glow_pieces(one):
			var gm := BuildingKit.meta(g)
			var gt := BuildingKit.page(gm)
			if gt != null:
				var gd := BuildingKit.dest_rect(gm, at)
				if _underground:
					_put([gt, gd, BuildingKit.src_rect(gm)], gd.position.x, gd.end.x, uni_n, rows, 1)
				else:
					_cut([gt, gd, BuildingKit.src_rect(gm)], fp, rows, 1)
		for sh in BuildingKit.shadow_pieces(one):
			var sm := BuildingKit.meta(sh)
			var st := BuildingKit.page(sm)
			if st == null:
				continue
			if String(sh["role"]) == "shadow_ground":
				if lift <= 1.0:
					var lift_z := float(sh.get("lift", 0.0)) + float(sh.get("ground_z", 0.0))
					var sat := (_p(u, v, float(sh.get("lift", 0.0)) - lift_z + lift) + lift_z * BuildingKit.ground_shift(String(sh["sheet"]))).round()
					ground_items.append([st, BuildingKit.dest_rect(sm, sat), BuildingKit.src_rect(sm)])
			else:
				var sd := BuildingKit.dest_rect(sm, at)
				if _underground:
					_put([st, sd, BuildingKit.src_rect(sm)], sd.position.x, sd.end.x, uni_n, rows, 2)
				else:
					_cut([st, sd, BuildingKit.src_rect(sm)], fp, rows, 2)
		return front_n

	func _add_light(u: float, v: float, z_px: float, radius: float, color: Color, flicker: float, energy: float, day_floor := 0.0) -> LightGlow:
		var g := Lighting.add(self, radius, color, _p(u, v, z_px), flicker, energy)
		g.day_floor = day_floor
		_lights.append(g)
		light_count += 1
		return g

	func _depth_at(fp: Array, x: float) -> float:
		return BuildingKit.front_at(fp, x / HALF_W) - SORT_BIAS

	func _row_y(n: int) -> float:
		return float(n) * HALF_H + UNDERGROUND_SORT_SHIFT if _underground else (float(n) + 0.5) * HALF_H

	func _cut(it: Array, fp: Array, rows: Dictionary, kind: int) -> int:
		var dest: Rect2 = it[1]
		var x0 := dest.position.x
		var x1 := dest.end.x
		if x1 <= x0:
			return -0x7fffffff
		var g0 := floorf(x0 / STRIP) * STRIP
		var ncol := ceili((x1 - g0) / STRIP)
		var i := 0
		var run_x := x0
		var cur := 0
		var best := -0x7fffffff
		while i < ncol:
			var a := maxf(x0, g0 + i * STRIP)
			var g := _depth_at(fp, (a + minf(x1, g0 + (i + 1) * STRIP)) * 0.5)
			var n := floori(g)
			if i == 0:
				cur = n
			elif n != cur:
				_put(it, run_x, a, cur, rows, kind)
				best = maxi(best, cur)
				run_x = a
				cur = n
			var room := minf(g - floorf(g), floorf(g) + 1.0 - g)
			i += 1 + maxi(0, floori(room * HALF_W / STRIP - 0.001))
		_put(it, run_x, x1, cur, rows, kind)
		return maxi(best, cur)

	func _put(it: Array, xa: float, xb: float, n: int, rows: Dictionary, kind: int) -> void:
		var dest: Rect2 = it[1]
		var src: Rect2 = it[2]
		var k := src.size.x / dest.size.x
		var o := it.duplicate()
		o[1] = Rect2(xa, dest.position.y - _row_y(n), xb - xa, dest.size.y)
		o[2] = Rect2(src.position.x + (xa - dest.position.x) * k, src.position.y, (xb - xa) * k, src.size.y)
		if not rows.has(n):
			rows[n] = [[], [], []]
		(rows[n][kind] as Array).append(o)

	func _sync_slabs(rows: Dictionary, target: Dictionary, use_see_through: bool) -> void:
		var keys: Array[int] = []
		for n: int in rows:
			keys.append(n)
		keys.sort()
		for n in keys:
			var s := Building.KitSlab.new()
			s.name = "%sSlab%d" % ["Tall" if use_see_through else "Low", n]
			if use_see_through:
				s.material = WorldMap.see_through
			s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
			add_child(s)
			s.position = Vector2(0.0, _row_y(n))
			target[n] = s
			var l: Array = rows[n]
			s.set_items(l[0], l[1], l[2], _underground)
