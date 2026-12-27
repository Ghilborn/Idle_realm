extends SceneTree
# where do most houses of a style stand in one view? and: which towns/villages have the style
func _init() -> void:
	var a := {}
	for q in OS.get_cmdline_user_args(): a[q.get_slice("=",0)] = q.get_slice("=",1)
	var sd := int(a["--seed"])
	BuildingKit.reset()
	var gen := WorldGenerator.new(sd, GameData.load_json("res://data/world_gen.json"))
	var area := Rect2i(-2600,-2600,5200,5200)
	var towns := [["home city", gen.town]]
	for p: Dictionary in gen.sites.city_plans_in(area).slice(0, 2): towns.append(["city", gen.sites.town_for(p)])
	var shapes := {}
	for p: Dictionary in gen.sites.town_plans_in(area):
		if not shapes.has(p.get("shape","")):
			shapes[p.get("shape","")] = 1
			towns.append(["town " + String(p.get("shape","")), gen.sites.town_for_plan(p)])
	var v := 0
	for p: Dictionary in gen.pois.pois_in_rect(area):
		if p.type == "village" and p.get("town") != null and v < 8:
			v += 1
			towns.append(["village", p.town])
	for t: Array in towns:
		var all: Array = []
		var n := {}
		for b: Dictionary in t[1].buildings:
			if not bool(b.get("placeholder", false)) or bool(b.get("plot", false)): continue
			var s := KitHouse.style_of(b)
			n[s] = int(n.get(s,0)) + 1
			var c := Rect2(b.rect).get_center()
			all.append([s, c, b])
		var best := {}
		for one: Array in all:
			for dx in range(-9, 10, 3):
				for dy in range(-9, 10, 3):
					var at := Vector2i(one[1]) + Vector2i(dx, dy)
					if all.any(func(o: Array) -> bool: return Rect2i(o[2].rect).grow(1).has_point(at)): continue
					var k := {}
					for o: Array in all:
						var d: Vector2 = o[1] - Vector2(at)
						if absf(d.x - d.y) * 32.0 < 420.0 and absf(d.x + d.y) * 16.0 < 700.0: k[o[0]] = int(k.get(o[0],0)) + 1
					for s: String in k:
						if not best.has(s) or k[s] * 100 + k.values().reduce(func(x,y): return x+y) > best[s][0]: best[s] = [k[s] * 100 + k.values().reduce(func(x,y): return x+y), at]
		var w := ""
		for s: String in n:
			var lone := 0
			for o: Array in all:
				if o[0] != s: continue
				var plan: Object = BuildingKit.steep_plan(o[2], BuildingKit.look(o[2]), BuildingShape.parts_of(o[2]))
				if plan != null and plan.get("prims") != null and not JoinedRoof.lone(plan).is_empty(): lone += 1; w += " LONE:%s:%s@%s" % [s, o[2].type, o[2].rect]
			print("SEED %d %s %s: %s %d houses, %d lone, densest %s" % [sd, t[0], t[1].buildings[0].rect.position, s, n[s], lone, best.get(s, [])])
		if a.has("--list"): print(w.replace(" LONE", "\nLONE"))
	quit()
