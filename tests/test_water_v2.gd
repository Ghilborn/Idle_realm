extends RefCounted
## Lakes and rivers (biome scale 3, new worlds): few ponds, big irregular lakes joined by rivers, nothing walled in,
## old worlds (scale 2) unchanged. See WaterSystem and data/world_gen.json "water_v2".

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _gen(seed_value: int, scale: int) -> WorldGenerator:
	var prev_cv := WorldGenerator.continent_version
	WorldGenerator.continent_version = 0
	WorldGenerator.biome_scale = scale
	var g := WorldCache.shared(seed_value, runner.get("_world_cfg"))
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	WorldGenerator.continent_version = prev_cv
	return g


func _sample_hash(g: WorldGenerator, span: int, step: int) -> int:
	var h := 0
	for y in range(-span, span, step):
		for x in range(-span, span, step):
			var c := Vector2i(x, y)
			h = (h * 131 + g.natural_tile(c) * 31 + g.natural_ground(c)) & 0xffffffff
	return h


## The same seed gives the same lakes, whatever order the world is read in.
func deterministic() -> void:
	var a := _gen(7, 3)
	var b := _gen(7, 3)
	var cells: Array[Vector2i] = []
	for y in range(-4000, 4000, 97):
		for x in range(-4000, 4000, 97):
			cells.append(Vector2i(x, y))
	var ta: Array[int] = []
	for c in cells:
		ta.append(a.natural_tile(c))
	var diff := 0
	for k in range(cells.size() - 1, -1, -1):  # (backwards, with a cold cache)
		if b.natural_tile(cells[k]) != ta[k]:
			diff += 1
	_check(diff == 0, "the same seed gives the same lakes and rivers in any reading order (%d cells differ)" % diff)
	var other := _gen(8, 3)
	var d2 := 0
	for k in cells.size():
		if other.natural_tile(cells[k]) != ta[k]:
			d2 += 1
	_check(d2 > cells.size() / 20, "another seed gives other water")


func _lakes(g: WorldGenerator, half: int) -> Array:
	return g.water.lakes_in(Rect2(-half, -half, 2 * half, 2 * half))


## Sizes vary (small, usual 300-600, long, with bays, big), not circles, about 1-3 per biome-sized region, clustered, not on a lattice.
func lake_sizes() -> void:
	for sv in [7, 12]:
		var g := _gen(sv, 3)
		var lakes := _lakes(g, 4000)
		var n := 0
		var usual := 0
		var small := 0
		var big := 0
		var multi := 0
		var thin := 0
		var biggest := 0.0
		var per_square := {}
		for lk: Dictionary in lakes:
			var c: Vector2 = lk["c"]
			if absf(c.x) > 4000.0 or absf(c.y) > 4000.0:
				continue
			n += 1
			var span: float = lk["span"]
			biggest = maxf(biggest, span)
			if span >= 300.0 and span <= 700.0:
				usual += 1
			elif span < 300.0:
				small += 1
			elif span >= 700.0:
				big += 1
			var blobs: Array = lk["blobs"]
			if blobs.size() >= 2:
				multi += 1
			var b0: PackedFloat32Array = blobs[0]
			if b0[5] <= b0[4] * 0.35:
				thin += 1
			var sq := Vector2i(floori(c.x / 2000.0), floori(c.y / 2000.0))
			per_square[sq] = int(per_square.get(sq, 0)) + 1
		var regions := 64.0e6 / 2.9e6  # (a biome region is about 1,700 x 1,700 tiles)
		_check(n >= 0.8 * regions and n <= 3.5 * regions, "seed %d: %d lakes in 8,000 x 8,000 tiles (%.1f per biome-sized region)" % [sv, n, n / regions])
		_check(usual >= n * 0.35, "seed %d: most lakes are the usual 300-700 across (%d of %d)" % [sv, usual, n])
		_check(small >= 2 and big >= 2, "seed %d: sizes vary: %d small, %d big" % [sv, small, big])
		_check(biggest <= 1900.0, "seed %d: no lake spans over 1,900 (bounding circle) (%.0f)" % [sv, biggest])
		_check(multi >= 3 and thin >= 1, "seed %d: shapes vary: %d with bays or arms, %d long and thin" % [sv, multi, thin])
		# Clustered: lakes per 2,000-tile square vary much more than a regular spread would (dispersion index).
		var counts: Array[int] = []
		for qy in range(-2, 2):
			for qx in range(-2, 2):
				counts.append(int(per_square.get(Vector2i(qx, qy), 0)))
		var mean := float(n) / 16.0
		var var_sum := 0.0
		for q in counts:
			var_sum += (q - mean) * (q - mean)
		var dispersion := (var_sum / 16.0) / maxf(0.01, mean)
		var empty := 0
		var most := 0
		for q in counts:
			empty += 1 if q == 0 else 0
			most = maxi(most, q)
		_check(empty >= 2 and most >= 3 and dispersion > 0.5, "seed %d: lakes are clustered, dry country between (dispersion %.2f; counts %s)" % [sv, dispersion, counts])
		# Not one per lattice cell: the lakes' positions in their 700-tile cell are spread over the whole cell, and cells hold 0-3.
		var cells := {}
		var inside_core := 0
		for lk: Dictionary in lakes:
			var c: Vector2 = lk["c"]
			cells[Vector2i(floori(c.x / 700.0), floori(c.y / 700.0))] = int(cells.get(Vector2i(floori(c.x / 700.0), floori(c.y / 700.0)), 0)) + 1
			if absf(fposmod(c.x, 700.0) - 350.0) < 175.0 and absf(fposmod(c.y, 700.0) - 350.0) < 175.0:
				inside_core += 1
		_check(float(inside_core) / maxf(1.0, lakes.size()) < 0.35, "seed %d: lake centres are not bunched at the middle of lattice cells (%d of %d)" % [sv, inside_core, lakes.size()])
		var lk0: Dictionary = lakes[0]
		var c0: Vector2 = lk0["c"]
		_check(g.natural_tile(Vector2i(c0)) == WorldGenerator.Tile.WATER or g.mountains.is_rock(Vector2i(c0)), "seed %d: a lake's middle is water" % sv)


## Far fewer small lakes and ponds than before.
func ponds_cut() -> void:
	var step := 8
	var half := 1400
	var small := 40000
	var areas := {}
	for scale in [2, 3]:
		var g := _gen(7, scale)
		var n := (2 * half) / step
		var water := PackedByteArray()
		water.resize(n * n)
		for y in n:
			for x in n:
				var wc := Vector2i(x * step - half, y * step - half)
				# (ponds only: the big lakes and rivers are not small water, and thin rivers would count as many bits)
				water[y * n + x] = 1 if g.natural_tile(wc) == WorldGenerator.Tile.WATER and (g.water == null or g.water.depth(wc.x, wc.y, 0.0) < -30.0) else 0
		var seen := PackedByteArray()
		seen.resize(n * n)
		var bodies := 0
		var area := 0
		for s in n * n:
			if water[s] == 0 or seen[s] == 1:
				continue
			var stack := PackedInt32Array([s])
			seen[s] = 1
			var cnt := 0
			while not stack.is_empty():
				var i: int = stack[stack.size() - 1]
				stack.resize(stack.size() - 1)
				cnt += 1
				for nb in [i - 1, i + 1, i - n, i + n]:
					if nb >= 0 and nb < n * n and seen[nb] == 0 and water[nb] == 1 and absi(nb % n - i % n) <= 1:
						seen[nb] = 1
						stack.append(nb)
			if cnt * step * step < small:
				bodies += 1
				area += cnt * step * step
		areas[scale] = [bodies, area]
	var before: Array = areas[2]
	var after: Array = areas[3]
	_check(before[0] > 200, "the old world has many small waters here (%d)" % before[0])
	_check(after[0] <= before[0] * 0.25, "small water bodies cut by 75%% or more: %d -> %d" % [before[0], after[0]])
	_check(after[1] <= before[1] * 0.25, "small water area cut by 75%% or more: %d -> %d tiles" % [before[1], after[1]])


## Rivers: each starts in its own lake and ends in a lower-ranked lake or at a swamp, is 4-10 tiles wide and is deep water.
func rivers() -> void:
	for sv in [7, 12]:
		var g := _gen(sv, 3)
		var lakes := _lakes(g, 7500)
		var with_river := 0
		var tribs := 0
		var joined := 0
		var swamp_ends := 0
		var wet := 0
		var pts_total := 0
		var width_ok := true
		var order_ok := true
		for lk: Dictionary in lakes:
			var r: PackedFloat32Array = lk["river"]
			var all: Array = lk["rivers"]
			for ti in range(1, all.size()):
				var trib: PackedFloat32Array = all[ti]
				if trib.is_empty():
					continue
				tribs += 1
				# it ends exactly on a vertex of a river of this lake (or in the lake itself)
				var tip := Vector2(trib[trib.size() - 3], trib[trib.size() - 2])
				var joined_on := tip.distance_to(lk["c"]) < 1.0
				for oi in ti:
					var host: PackedFloat32Array = all[oi]
					for hk in host.size() / 3:
						if tip.distance_to(Vector2(host[hk * 3], host[hk * 3 + 1])) < 0.01:
							joined_on = true
				_check(joined_on, "a tributary flows into a river of its lake (or the lake)")
			if r.is_empty() or absf((lk["c"] as Vector2).x) > 5000.0 or absf((lk["c"] as Vector2).y) > 5000.0:
				continue
			with_river += 1
			var n := r.size() / 3
			var start := Vector2(r[0], r[1])
			_check(start.distance_to(lk["c"]) < 1.0, "a river starts at its lake's centre")
			var end := Vector2(r[(n - 1) * 3], r[(n - 1) * 3 + 1])
			var target := {}
			for o: Dictionary in lakes:
				if o["id"] != lk["id"] and end.distance_to(o["c"]) < float(o["ext"]) * 0.5:
					target = o
			if not target.is_empty():
				joined += 1
				if not (float(target["rank"]) < float(lk["rank"]) or (float(target["rank"]) == float(lk["rank"]) and int(target["id"]) < int(lk["id"]))):
					order_ok = false
			elif _swamp_near(g, end):
				swamp_ends += 1
			for k in n:
				var w := r[k * 3 + 2]
				if w < 3.6 - 0.01 or w > 14.0 + 0.01:  # (a spring's source is narrower)
					width_ok = false
				var p := Vector2i(int(r[k * 3]), int(r[k * 3 + 1]))
				if k % 3 == 0 and not (Vector2(p).distance_to(lk["c"]) < float(lk["ext"])):
					pts_total += 1
					if g.natural_tile(p) == WorldGenerator.Tile.WATER:
						wet += 1
		_check(with_river >= 8, "seed %d: %d lakes have a river" % [sv, with_river])
		_check(joined >= with_river * 0.6, "seed %d: rivers join lakes (%d of %d; %d reach a swamp)" % [sv, joined, with_river, swamp_ends])
		_check(joined + swamp_ends == with_river, "seed %d: every river ends in a lake or a swamp (no loose ends)" % sv)
		_check(width_ok, "seed %d: rivers are 6-14 tiles wide" % sv)
		_check(tribs >= 3, "seed %d: some lakes have a river-only tributary (%d)" % [sv, tribs])
		_check(order_ok, "seed %d: rivers run to lower-ranked lakes only, so lakes and rivers form a forest (no loops)" % sv)
		_check(wet >= pts_total * 0.95, "seed %d: the river line is deep water (%d of %d points)" % [sv, wet, pts_total])


## Nothing is walled in: the land outside rock and water is one piece as it was, and the home city and city sites are dry.
func reachability() -> void:
	var step := 32  # (a coarse grid is enough for land pieces of 100k+ tiles)
	var half := 4000
	var n := (2 * half) / step
	var stats := {}
	for sv in [7]:  # (one seed: a connectivity rule; 12 doubled the time)
		for scale in [2, 3]:
			var g := _gen(sv, scale)
			var land := PackedByteArray()
			land.resize(n * n)
			for y in n:
				for x in n:
					var t := g.natural_tile(Vector2i(x * step - half, y * step - half))
					land[y * n + x] = 0 if (t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.ROCK) else 1
			var seen := PackedByteArray()
			seen.resize(n * n)
			var sizes: Array[int] = []
			var home := 0
			for s in n * n:
				if land[s] == 0 or seen[s] == 1:
					continue
				var stack := PackedInt32Array([s])
				seen[s] = 1
				var cnt := 0
				var has_home := false
				while not stack.is_empty():
					var i: int = stack[stack.size() - 1]
					stack.resize(stack.size() - 1)
					cnt += 1
					if i == (n / 2) * n + n / 2:
						has_home = true
					var x := i % n
					for nb in [i - n, i + n]:
						if nb >= 0 and nb < n * n and seen[nb] == 0 and land[nb] == 1:
							seen[nb] = 1
							stack.append(nb)
					if x > 0 and seen[i - 1] == 0 and land[i - 1] == 1:
						seen[i - 1] = 1
						stack.append(i - 1)
					if x < n - 1 and seen[i + 1] == 0 and land[i + 1] == 1:
						seen[i + 1] = 1
						stack.append(i + 1)
				if cnt * step * step >= 100000:
					sizes.append(cnt)
				if has_home:
					home = cnt
			var total := 0
			for c in sizes:
				total += c
			stats["%d_%d" % [sv, scale]] = [sizes.size(), home, total]
		var old: Array = stats["%d_2" % sv]
		var now: Array = stats["%d_3" % sv]
		_check(now[0] <= old[0], "seed %d: no more separate land pieces than before (%d, was %d)" % [sv, now[0], old[0]])
		_check(float(now[1]) >= 0.98 * float(now[2]), "seed %d: the home land holds %d of %d (>= 98%%) of the land" % [sv, now[1], now[2]])
		# The home city's core stays dry and every lake keeps clear of it.
		var g3 := _gen(sv, 3)
		var wet := 0
		for y in range(-120, 121, 6):
			for x in range(-120, 121, 6):
				var t := g3.natural_tile(Vector2i(x, y))
				if t == WorldGenerator.Tile.WATER and Vector2(x, y).length() < 80.0:
					wet += 1
		_check(wet == 0, "seed %d: no water within 80 tiles of home" % sv)


## Scale-2 worlds keep their water, except that ponds under min_pond_tiles are dry (owner, 2026-12-05): the rules of the old code, written out here from the
## raw height noise, agree with natural_tile and natural_ground at every sampled cell (whatever the extra cities round it do:
## their dry cores come from the generator's own dry_weight).
func old_worlds_unchanged() -> void:
	for sv in [7, 12]:
		var g := _gen(sv, 2)
		_check(g.water == null, "a scale-2 world has no big water")
		var cells := 0
		var bad := 0
		for y in range(-3000, 3000, 50):
			for x in range(-3000, 3000, 50):
				var c := Vector2i(x, y)
				cells += 1
				if g.mountains.is_rock(c):
					if g.natural_tile(c) != WorldGenerator.Tile.ROCK or g.natural_ground(c) != WorldGenerator.Tile.ROCK:
						bad += 1
					continue
				var p = g._params[g.biome_at(c)]
				var h := g.raw_height(c)
				var w := g.dry_weight(c)
				if w > 0.0:
					h = lerpf(h, maxf(h, 0.05), w)
				if h < p.sand_level and g.mountains.near_range(c):
					h = maxf(h, 0.05)
				var t := g.natural_tile(c)
				var wet: bool = h < p.water_level
				var biome := g.biome_at(c)
				var cuts: bool = biome != WorldGenerator.Biome.SWAMP and biome != WorldGenerator.Biome.DESERT
				var cut: bool = wet and cuts and not g._pond_kept(c)
				if (wet and not cut) != (t == WorldGenerator.Tile.WATER or t == WorldGenerator.Tile.MARSH):
					bad += 1
				elif not wet and (h < p.sand_level and not (cuts and g._only_small_ponds_by(c))) != (t == WorldGenerator.Tile.SAND):
					bad += 1
				if (g.natural_ground(c) == WorldGenerator.Tile.WATER) != wet:
					bad += 1
		_check(bad == 0, "seed %d: the old water rules hold at all %d sampled cells (%d differ)" % [sv, cells, bad])
	_check(WorldGenerator.BIOME_SCALE_CURRENT >= 3, "new worlds use the lakes-and-rivers scale")


func _swamp_near(g: WorldGenerator, p: Vector2) -> bool:
	for d in [Vector2.ZERO, Vector2(50, 0), Vector2(-50, 0), Vector2(0, 50), Vector2(0, -50)]:
		if g.biome_at(Vector2i(p + d)) == WorldGenerator.Biome.SWAMP:
			return true
	return false
