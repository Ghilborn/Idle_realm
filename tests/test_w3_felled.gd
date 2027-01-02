extends RefCounted
## World rebuild: felled trees and their stumps (FelledTrees, S4-02). Found by tests/run_tests.gd.

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func cases() -> Array:
	return [["world3d: felled trees: a cut tree is the whole tree in two parts", cut], ["world3d: felled trees: only an emptied tree is down, and only until it is back", record],
		["world3d: felled trees: a felled tree is not drawn and hides nothing", left_out], ["world3d: felled trees: leaves and chips are never more than one draw holds", scraps],
		["world3d: felled trees: palms, Joshua trees and dead trees fall too", others], ["world3d: felled trees: what crumbles or fades is the same material with one more switch", crumbles],
		["world3d: felled trees: nobody chops a high mushroom", mushrooms], ["world3d: felled trees: a stump fades soon after its tree and is gone", stump]]


func cut() -> void:
	for id: String in ["tr_oak_b", "tr_birch_a", "tr_pine_a", "tr_willow_b"]:
		_check(FelledTrees.can(id), id + " can be felled")
		var a := Pieces3D.mesh_of(id, 0).surface_get_arrays(0)
		var thick := float(Pieces3D.about()[id].trunk)
		var high := TreeCut.height(thick)
		var c := TreeCut.cut(a, high, thick)
		_check(c.wide > thick * 0.6 and c.wide < thick * 2.2, "%s: the cut is %.2f wide, its trunk %.2f" % [id, c.wide, thick])
		var low := 0.0
		for k: int in c.stump[Mesh.ARRAY_INDEX]:
			low = maxf(low, (c.stump[Mesh.ARRAY_VERTEX][k] as Vector3).y)
		_check(low < high + 0.12, "%s: its stump ends at the cut, not at %.2f" % [id, low])
		var under := 0
		for k: int in c.top[Mesh.ARRAY_INDEX]:
			under += int((c.top[Mesh.ARRAY_VERTEX][k] as Vector3).y < high - 0.12 and TreeCut._layer(c.top[Mesh.ARRAY_COLOR][k]) in TreeCut.WOOD)
		_check(under == 0, "%s: no wood of what falls stays below the cut (%d corners)" % [id, under])
		var many := (c.stump[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
		_check(many > 60 and many < 900, "%s: a stump of %d triangles" % [id, many])
	_check(not FelledTrees.can("tr_oak_giant") and not FelledTrees.can("tr_bush_hazel"), "the giant oak and bushes are not felled")


func record() -> void:
	_check(FelledTrees._is_down({"left": 0, "regrow_at": 100.0}, 50.0), "emptied: it is down")
	_check(not FelledTrees._is_down({"left": 0, "regrow_at": 100.0}, 100.0), "its time is over: it stands again")
	_check(not FelledTrees._is_down({"left": 2, "regrow_at": 100.0}, 50.0), "half chopped: it stands")
	_check(not FelledTrees._is_down({"left": 0, "regrow_at": 100.0, "removed": true}, 50.0), "a rock that was mined away is no tree")


func left_out() -> void:
	var p := Plants3D.new()
	p.set_chunk(Vector2i(2, 3), {"tr_oak_b": [Transform3D(Basis(), Vector3(4.1, 0.0, 5.1)), Transform3D(Basis(), Vector3(8.0, 0.0, 9.0))]}, {}, 0.02)
	var cell := Vector2i(36, 53)
	var t := p.tree_on(cell)
	_check(not t.is_empty() and t[0] == "tr_oak_b", "the tree on a cell is found")
	_check(p.crowns(Vector2i(2, 3)).size() == 2, "two crowns")
	p.leave_out({cell: true})
	_check(p.crowns(Vector2i(2, 3)).size() == 1, "a felled tree hides nothing")
	_check(not p.tree_on(cell).is_empty(), "but it is known where it stood")
	p.leave_out({cell: true}, {cell: true})
	var feet: PackedFloat32Array = []
	for tile: Array in p._chunks[Vector2i(2, 3)].values():
		feet.append_array(p._left(tile[0][Plants3D.FEET], p.bare))
	_check(feet.size() == 12, "once its stump is gone the dark at its foot is too")
	p.leave_out({})
	_check(p.crowns(Vector2i(2, 3)).size() == 2, "and it comes back")
	p.free()


func scraps() -> void:
	var s := Scraps3D.new(20)
	for i in 50:
		s.throw(Vector3(i, 0, 0), 1.0, Vector3.UP, 0.1, Color.WHITE, false)
	_check(s.multimesh.visible_instance_count == 20 and s.multimesh.instance_count == 20, "never more than there is room for")
	s.step(0.1)
	_check(s.visible, "they are seen while they fly")
	s.step(Scraps3D.LIFE + 1.0)
	_check(not s.visible, "and cost nothing afterwards")
	s.free()


func others() -> void:
	for id: String in ["tr_palm_a", "tr_palm_b", "de_joshua", "de_joshua_b", "sw_dead_0", "sw_dead_1", "sw_dead_2", "sw_dead_3"]:
		_check(FelledTrees.can(id), id + " can be felled")
		var stiff := FelledTrees.is_stiff(id)
		var unit: float = FelledTrees.STIFF[FelledTrees._family(id)][1] if stiff else 1.0
		var thick := FelledTrees._trunk(id)
		var high := FelledTrees.cut_high(id)
		var c := TreeCut.cut(FelledTrees._model(id, 1).surface_get_arrays(0), high, thick, true, stiff, unit)
		_check(c.wide > thick * 0.45 and c.wide < thick * 2.2, "%s: the cut is %.3f wide, its trunk %.3f" % [id, c.wide, thick])
		_check((c.stump[Mesh.ARRAY_INDEX] as PackedInt32Array).size() > 20 and (c.top[Mesh.ARRAY_INDEX] as PackedInt32Array).size() > 300, id + ": a stump and a tree")
		var low := INF
		for k: int in c.top[Mesh.ARRAY_INDEX]:
			low = minf(low, (c.top[Mesh.ARRAY_VERTEX][k] as Vector3).y)
		_check(low > high - 0.06, "%s: nothing of what falls stays below the cut (%.2f, %.2f)" % [id, low, high])
		_check(c.has("caps") == stiff, id + ": its cut has a material of its own if it is not of leaves")
		if stiff:
			var lean := FelledTrees._rests({"points": c.top[Mesh.ARRAY_VERTEX], "high": high, "wide": c.wide}, Transform3D(), Vector2(1, 0))
			_check(lean >= 0.0 and lean < 1.0, "%s: it comes to lie on its crown (%.2f)" % [id, lean])


func crumbles() -> void:
	for path: String in ["set_lit", "leaf"]:
		var code: String = (load("res://shaders/world3d/%s.gdshader" % path) as Shader).code
		_check(FelledTrees.crumbling(code).count("crumble") >= 3, path + ": it can crumble")
		_check(FelledTrees.fainting(code).contains("ALPHA = faint;") and FelledTrees.fainting(code).contains("depth_draw_always"), path + ": it can fade")


## What the 3D swamp puts up as a mushroom is no wood to the game, and everything else on a cell of trees still is.
func mushrooms() -> void:
	_check(not FelledTrees.can("sw_tree_0"), "no mushroom falls")
	var gen := WorldCache.shared(7, runner.get("_world_cfg"))
	var was := World3DView._wanted
	var wood := WoodLayer.on
	World3DView._wanted = 1
	var map := WorldMap.new()
	map.generator = gen
	var bog := Bog.new()
	bog.world = map
	var nodes := ResourceNodes.new(gen)
	var seen := [0, 0]
	var wrong := 0
	for y in range(350, 400):
		for x in range(-140, -60):
			var c := Vector2i(x, y)
			if gen.biome_at(c) != WorldGenerator.Biome.SWAMP or gen.tile_at(c) != WorldGenerator.Tile.TREE or Gathering.in_settlement(gen, c):
				continue
			var job := {"sets": {}, "lamps": []}
			bog._tree(c, Vector2.ZERO, gen.cell_random(c, 71), gen.cell_random(c, 72), Basis(), job)
			var is_one: bool = job.sets.keys().any(func(k: Array) -> bool: return k[0] == "tree")
			seen[int(is_one)] += 1
			wrong += int(is_one != SwampLayer.is_mushroom(gen, c)) + int((Gathering.kind_at(gen, c) == "") != is_one)
			if is_one and seen[1] < 20:
				nodes._state[c] = {"left": 2, "regrow_at": 600.0}  # (half chopped in an old save)
				wrong += int(nodes.available(c, 0.0))
				nodes.forget(c)
				wrong += int(nodes.available(c, 0.0))
	World3DView._wanted = was
	WoodLayer.on = wood
	_check(seen[0] > 50 and seen[1] > 10, "a swamp has mushrooms and other growth (%s)" % [seen])
	_check(wrong == 0, "%d cells where the game and the picture do not agree" % wrong)
	bog._small.free()
	bog.free()
	map.free()


class Bog extends SwampLayer:
	func _ground(_c: Vector2i, _off := Vector2.ZERO) -> float:
		return 0.0


func stump() -> void:
	_check(FelledTrees.STAYS > FelledTrees.GONE and FelledTrees.STAYS < FelledTrees.GONE + 2.0, "it goes soon after the trunk")
	var f := FelledTrees.new()
	FelledTrees.stuff()
	var d := {"id": "tr_birch_b", "tree": Transform3D(), "way": Vector2.RIGHT}
	f._fade(Vector2i(3, 4), d, 0.0)
	_check(f._fading.size() == 1 and f.get_child_count() == 2, "a stump and its splinters fade")
	f._step_fading(FelledTrees.FADES * 0.5)
	var m: ShaderMaterial = f._fading[Vector2i(3, 4)].stuffs[0]
	_check(absf(float(m.get_shader_parameter("faint")) - 0.5) < 0.01, "half way it is half gone")
	f._step_fading(FelledTrees.FADES)
	_check(f._fading.is_empty(), "then it is gone")
	f.finish()
	for n: Node in [f.scraps, f._seen, f._shade]:
		n.free()
	for n in f.get_children():
		n.free()
	f.free()
