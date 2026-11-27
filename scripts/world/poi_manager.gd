class_name PoiManager
extends Node
## Brings locations to life as their chunks stream in: creates their props, buildings
## and resident NPCs, removes them when every chunk they touch has unloaded, keeps them
## hidden until explored, and tells the hero when a location is first seen.

var world: WorldMap
var hero: Hero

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
		var wanted: Array[Dictionary] = [{"cell": lay["up"], "kind": "stairs_up"}]
		if lay.has("down"):
			wanted.append({"cell": lay["down"], "kind": "stairs_down"})
		for ch: Dictionary in lay["chests"]:
			wanted.append({"cell": ch["cell"], "kind": "chest"})
		if lay.has("smelter"):
			wanted.append({"cell": lay["smelter"], "kind": "forge"})
		for c: Vector2i in (lay.get("ores", {}) as Dictionary):
			wanted.append({"cell": c, "kind": "ore_vein"})
		for c: Vector2i in (lay.get("decor", {}) as Dictionary):
			wanted.append({"cell": c, "kind": "stalagmite"})
		for w in wanted:
			if not rect.has_point(w["cell"]):
				continue
			var prop := PropArt.new()
			prop.dungeons = world.generator.dungeons
			prop.setup(world, w["cell"], w["kind"])
			prop.visible = world.is_shown(w["cell"])
			world.add_child(prop)
			nodes.append(prop)
		if bool(lay.get("mineable", false)):
			var edges := CaveEdges.new()
			world.add_child(edges)
			edges.setup(world, lay, rect)
			nodes.append(edges)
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


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	for n: Node in _dungeon_nodes.get(chunk, []):
		if is_instance_valid(n):
			n.queue_free()
	_dungeon_nodes.erase(chunk)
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


## An extra city (roadmap 14.10) streams its buildings, walls, props and townsfolk like the home
## city: a SettlementStreamer of its own while any of its chunks is loaded.
func _city_streamer(p: Dictionary) -> SettlementStreamer:
	var st := SettlementStreamer.new()
	st.secondary = true
	st.name = "City_%s" % String(p["name"])
	add_child(st)
	st.setup(world, p["town"])
	return st


func _spawn_nodes(p: Dictionary) -> Array[Node2D]:
	var nodes: Array[Node2D] = []
	var use_cemetery_kit := String(p.get("type", "")) == "cemetery" and p.has("cemetery_kit") and CemeteryKit.is_available()
	var use_camp_kit := String(p.get("type", "")) == "camp" and p.has("camp_kit") and CampKit.is_available()
	var use_fort_kit := String(p.get("type", "")) == "fort" and p.has("fort_kit") and FortKit.is_available()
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
	for b: Dictionary in p.get("outbuildings", []):
		var ob := Building.new()
		ob.setup(world, b)
		world.add_child(ob)
		nodes.append(ob)
	var k := 0
	for a: Dictionary in p.get("animals", []):
		var animal := Animal.new()
		animal.setup(world, String(a["kind"]), a["area"], hash([p["id"], "animal", k]))
		world.add_child(animal)
		nodes.append(animal)
		k += 1
	var i := 0
	for w: Dictionary in p.get("walls", []):
		var wb := WallBlock.new()
		var wd: Dictionary = w.duplicate()
		if p.get("town") is SettlementTown:
			wd.merge(WallBlock.kit_info(p["town"], wd))  # the run / corner pieces need the neighbours
		wb.setup(world, wd)
		world.add_child(wb)
		nodes.append(wb)
	for spec: Dictionary in p["npc_specs"]:
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, spec, hash([p["id"], i]))
		nodes.append(npc)
		i += 1
	return nodes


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
			if n.visible:
				continue
			var at: Vector2i = n.cell if n is PropArt else (n.get_meta("cell", Vector2i(-99999, 0)) as Vector2i)
			if revealed.has(at) or world.exploration.is_explored(at):
				n.visible = true
		if hero != null:
			hero.discover_poi(p)
