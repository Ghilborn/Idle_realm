class_name PoiManager
extends Node
## Brings locations to life as their chunks stream in: creates their props, buildings
## and resident NPCs, removes them when every chunk they touch has unloaded, keeps them
## hidden until explored, and tells the hero when a location is first seen.

var world: WorldMap
var hero: Hero

var _active: Dictionary = {}  # poi id (region) -> {poi, chunks: {chunk: true}, nodes: Array[Node2D]}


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
	for p in world.generator.pois.pois_in_rect(_chunk_rect(chunk)):
		var id: Vector2i = p["id"]
		if not _active.has(id):
			_active[id] = {"poi": p, "chunks": {}, "nodes": _spawn_nodes(p)}
		_active[id]["chunks"][chunk] = true


func _on_chunk_unloaded(chunk: Vector2i) -> void:
	for id: Vector2i in _active.keys():
		var a: Dictionary = _active[id]
		(a["chunks"] as Dictionary).erase(chunk)
		if (a["chunks"] as Dictionary).is_empty():
			for n: Node in a["nodes"]:
				if is_instance_valid(n):
					n.queue_free()
			_active.erase(id)


func _spawn_nodes(p: Dictionary) -> Array[Node2D]:
	var nodes: Array[Node2D] = []
	for pr: Dictionary in p["props"]:
		var prop := PropArt.new()
		prop.setup(world, pr["cell"], pr["kind"])
		prop.visible = world.exploration.is_explored(pr["cell"])
		world.add_child(prop)
		nodes.append(prop)
	for b: Dictionary in p["buildings"]:
		var node := Building.new()
		node.setup(world, b)
		node.visible = world.exploration.is_explored(b["door_front"])
		node.set_meta("cell", b["door_front"])
		world.add_child(node)
		nodes.append(node)
	var i := 0
	for spec: Dictionary in p["npc_specs"]:
		var npc := Npc.new()
		world.add_child(npc)
		npc.setup(world, spec, hash([p["id"], i]))
		nodes.append(npc)
		i += 1
	return nodes


func _on_cells_revealed(cells: Array[Vector2i]) -> void:
	if _active.is_empty():
		return
	var revealed := {}
	for c in cells:
		revealed[c] = true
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
			if not is_instance_valid(n) or n.visible:
				continue
			var at: Vector2i = n.cell if n is PropArt else (n.get_meta("cell", Vector2i(-99999, 0)) as Vector2i)
			if revealed.has(at) or world.exploration.is_explored(at):
				n.visible = true
		if hero != null:
			hero.discover_poi(p)
