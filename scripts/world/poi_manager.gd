class_name PoiManager
extends Node
## Brings locations to life as their chunks stream in: creates their props, buildings
## and resident NPCs, removes them when every chunk they touch has unloaded, keeps them
## hidden until explored, and tells the hero when a location is first seen.

## A town's outdoor props shown by PoiManager (see _spawn_nodes).
const TOWN_LANDMARKS := ["well", "fountain", "stall", "gallows", "hitching_post"]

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
		for c: Vector2i in (lay.get("ores", {}) as Dictionary):
			wanted.append({"cell": c, "kind": "ore_vein", "meta": {"mine": bool(lay.get("organic", false))}})  # (MineWalls draws a mine's ore itself)
		for c: Vector2i in (lay.get("decor", {}) as Dictionary):
			wanted.append({"cell": c, "kind": "stalagmite", "meta": {"mine": bool(lay.get("organic", false))}})
		for w in wanted:
			if not rect.has_point(w["cell"]):
				continue
			var prop := PropArt.new()
			prop.dungeons = world.generator.dungeons
			for mk: String in (w.get("meta", {}) as Dictionary):
				prop.set_meta(mk, w["meta"][mk])
			prop.setup(world, w["cell"], w["kind"])
			if String(lay.get("style", "")) == "swamp_cave" and (w["kind"] == "stairs_up" or w["kind"] == "stairs_down"):
				prop.modulate = Color(0.36, 0.35, 0.27)
			prop.visible = world.is_shown(w["cell"])
			world.add_child(prop)
			nodes.append(prop)
		if Dungeons.is_cave_style(lay):
			var is_swamp := String(lay.get("style", "")) == "swamp_cave"
			if is_swamp:
				var bog_floor := CaveEdges.BogFloor.new()
				world.add_child(bog_floor)
				bog_floor.setup(world, lay, rect)
				nodes.append(bog_floor)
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
	for c: Vector2i in lay.get("crystals", {}):
		wanted.append({"cell": c, "kind": "crystal", "meta": {"mine": true}})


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
	var is_swamp_grotto := String(p.get("type", "")) == "swamp_grotto" and p.has("swamp_grotto_kit")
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
			elif n is CaveEdges.BogFloor:
				(n as CaveEdges.BogFloor).on_cells_revealed(cells)
			elif n is BogKit:
				(n as BogKit).on_cells_revealed(cells)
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
