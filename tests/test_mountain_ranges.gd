extends RefCounted
## Mountain ranges (owner request 2026-11-28, biome scale 2): broad, winding, branching bands 150-500 tiles wide, chains
## thousands of tiles long, 10-15% of the land, with walkable passes so no open land is sealed off; interiors may be
## solid rock. Old saves keep the blobs.

const STEP := 24  # grid step (tiles) of the coarse maps
const N := 500  # cells across (12,000 tiles)

static var _grids: Dictionary = {}  # seed -> PackedByteArray of rock cells (cached: several tests use them)

var runner: Object


func _init(the_runner: Object) -> void:
	runner = the_runner


func _check(cond: bool, msg: String) -> void:
	runner.call("_check", cond, msg)


func _mountains(seed_value: int) -> Mountains:
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	return Mountains.new(seed_value, (runner.get("_world_cfg") as Dictionary).get("mountains", {}))


## 1 = rock, on an N x N grid of STEP tiles centred on the home city.
func _grid(seed_value: int) -> PackedByteArray:
	if _grids.has(seed_value):
		return _grids[seed_value]
	var m := _mountains(seed_value)
	var grid := PackedByteArray()
	grid.resize(N * N)
	for y in N:
		for x in N:
			grid[y * N + x] = 1 if m.is_rock(Vector2i((x - N / 2) * STEP, (y - N / 2) * STEP)) else 0
	_grids[seed_value] = grid
	return grid


## 10-15% of the land, on 3 seeds.
func coverage() -> void:
	for seed_value in [7, 11, 3]:
		var grid := _grid(seed_value)
		var rock := 0
		for v in grid:
			rock += v
		var share := 100.0 * rock / (N * N)
		_check(share >= 10.0 and share <= 15.0, "seed %d: mountains cover %.1f%% of the land (want 10-15)" % [seed_value, share])


## The home city is clear of mountains and has a face within reach, on several seeds.
func near_home() -> void:
	for seed_value in [7, 11, 3, 21, 5]:
		var m := _mountains(seed_value)
		var inside := 0
		for y in range(-200, 201, 8):
			for x in range(-200, 201, 8):
				if Vector2(x, y).length() < m.town_clear and m.is_rock(Vector2i(x, y)):
					inside += 1
		_check(inside == 0, "seed %d: %d mountain samples inside the town's clearing" % [seed_value, inside])
		var d := m.town_distance()
		_check(d <= m.max_town_distance + 40.0, "seed %d: the nearest mountain is %.0f tiles from home" % [seed_value, d])


## Distance (in cells) of every solid cell of a grid to the nearest open one, by a two-sweep chamfer.
func _inner_distance(grid: PackedByteArray, w: int) -> PackedFloat32Array:
	var dist := PackedFloat32Array()
	dist.resize(w * w)
	for i in w * w:
		dist[i] = 1e6 if grid[i] == 1 else 0.0
	for pass_i in 2:
		var dd := 1 if pass_i == 0 else -1
		for yi in w:
			var y := yi if pass_i == 0 else w - 1 - yi
			for xi in w:
				var x := xi if pass_i == 0 else w - 1 - xi
				var v := dist[y * w + x]
				for o: Vector2i in [Vector2i(-dd, 0), Vector2i(0, -dd), Vector2i(-dd, -dd), Vector2i(dd, -dd)]:
					var nx: int = x + o.x
					var ny: int = y + o.y
					if nx >= 0 and ny >= 0 and nx < w and ny < w:
						v = minf(v, dist[ny * w + nx] + (1.0 if o.x == 0 or o.y == 0 else 1.4142))
				dist[y * w + x] = v
	return dist


## Old saves keep the old blobs (the same field as without `ranges`), and the new ones differ.
func old_scale_unchanged() -> void:
	var cfg: Dictionary = (runner.get("_world_cfg") as Dictionary).get("mountains", {})
	var plain := cfg.duplicate()
	plain.erase("ranges")
	WorldGenerator.biome_scale = 1
	var old := Mountains.new(7, cfg)
	var ref := Mountains.new(7, plain)
	WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
	var fresh := Mountains.new(7, cfg)
	var bad := 0
	var diff := 0
	for y in range(-3000, 3000, 30):
		for x in range(-3000, 3000, 30):
			var c := Vector2i(x, y)
			if old.is_rock(c) != ref.is_rock(c):
				bad += 1
			if old.is_rock(c) != fresh.is_rock(c):
				diff += 1
	_check(bad == 0, "an old-scale world keeps its mountain blobs (%d cells differ)" % bad)
	_check(diff > 500, "a new world has different mountains (%d cells)" % diff)


## Bands are broad: for the rock (area-weighted), the local band width (twice the radius of the widest disc of rock
## covering the cell) is mostly 150-500 tiles.
func band_width() -> void:
	for seed_value in [7, 11, 3]:
		var grid := _grid(seed_value)
		var inner := _inner_distance(grid, N)
		var width := PackedFloat32Array()  # widest disc covering each rock cell (tiles across)
		width.resize(N * N)
		for y in range(1, N - 1):
			for x in range(1, N - 1):
				var d := inner[y * N + x]
				if grid[y * N + x] == 0 or d < 1.5:
					continue
				var is_max := true
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						if inner[(y + dy) * N + x + dx] > d:
							is_max = false
				if not is_max:
					continue
				var r := int(ceil(d))
				for dy in range(-r, r + 1):
					for dx in range(-r, r + 1):
						var nx := x + dx
						var ny := y + dy
						if nx >= 0 and ny >= 0 and nx < N and ny < N and dx * dx + dy * dy <= d * d:
							width[ny * N + nx] = maxf(width[ny * N + nx], 2.0 * d * STEP)
		var total := 0
		var in_range := 0
		var wide := 0
		var narrow := 0
		for i in N * N:
			if grid[i] == 0:
				continue
			total += 1
			var w := width[i]
			if w >= 150.0 and w <= 500.0:
				in_range += 1
			elif w > 500.0:
				wide += 1
			else:
				narrow += 1
		var frac := float(in_range) / maxf(1.0, total)
		_check(frac >= 0.5, "seed %d: %.0f%% of the rock is in bands 150-500 wide (%.0f%% wider, %.0f%% narrower; want 50%% or more)" % [seed_value, 100.0 * frac, 100.0 * wide / maxf(1.0, total), 100.0 * narrow / maxf(1.0, total)])


## Chains run long and fork: closing the passes (about 70 tiles), some connected stretches of rock are over 2,000 tiles
## long (the longest walk through them), and there are junctions: a rock cell where a circle of radius 400 crosses three
## or more separate arms.
func chains_and_junctions() -> void:
	for seed_value in [7, 11, 3]:
		var grid := _grid(seed_value)
		var closed := PackedByteArray()
		closed.resize(N * N)
		for y in N:
			for x in N:
				if grid[y * N + x] == 1:
					for dy in range(-2, 3):
						for dx in range(-2, 3):
							var nx := x + dx
							var ny := y + dy
							if nx >= 0 and ny >= 0 and nx < N and ny < N and dx * dx + dy * dy <= 5:
								closed[ny * N + nx] = 1
		var seen := PackedByteArray()
		seen.resize(N * N)
		var longest := 0.0
		var long_chains := 0
		for start in N * N:
			if closed[start] == 0 or seen[start] == 1:
				continue
			var far1 := _walk(closed, start, seen)  # (marks the component, returns its farthest cell from `start`)
			var far2 := _walk(closed, int(far1[0]), PackedByteArray())
			var length: float = float(far2[1]) * STEP
			longest = maxf(longest, length)
			if length >= 2000.0:
				long_chains += 1
		_check(long_chains >= 2, "seed %d: %d chains over 2,000 tiles long (longest %.0f; want at least 2)" % [seed_value, long_chains, longest])
		var m := _mountains(seed_value)
		var junctions := 0
		for y in range(0, N, 5):
			for x in range(0, N, 5):
				if grid[y * N + x] == 0:
					continue
				var c := Vector2((x - N / 2) * STEP, (y - N / 2) * STEP)
				var arms := 0
				var prev := m.is_rock(Vector2i(c + Vector2(400, 0)))
				for k in range(1, 33):
					var a := TAU * k / 32.0
					var cur := m.is_rock(Vector2i(c + Vector2(cos(a), sin(a)) * 400.0))
					if cur and not prev:
						arms += 1
					prev = cur
				if arms >= 3:
					junctions += 1
		_check(junctions >= 3, "seed %d: %d junction samples (three arms or more; want at least 3)" % [seed_value, junctions])


## Walk (8-connected, label-correcting FIFO: close enough for a length estimate) over the cells of `grid` that are 1,
## from `start`. Returns [farthest cell, its distance in cells (a diagonal step counts 1.4)]. A non-empty `seen`
## gets the visited cells marked.
func _walk(grid: PackedByteArray, start: int, seen: PackedByteArray) -> Array:
	var dist := {}
	dist[start] = 0.0
	var queue: Array[int] = [start]
	var best := start
	var best_d := 0.0
	var head := 0
	while head < queue.size():
		var i: int = queue[head]
		head += 1
		var di: float = dist[i]
		if di > best_d:
			best_d = di
			best = i
		if not seen.is_empty():
			seen[i] = 1
		var x := i % N
		var y := i / N
		for dy in range(-1, 2):
			for dx in range(-1, 2):
				if dx == 0 and dy == 0:
					continue
				var nx := x + dx
				var ny := y + dy
				if nx < 0 or ny < 0 or nx >= N or ny >= N:
					continue
				var ni := ny * N + nx
				if grid[ni] == 0:
					continue
				var nd := di + (1.0 if dx == 0 or dy == 0 else 1.4142)
				if not dist.has(ni) or float(dist[ni]) > nd + 0.01:
					dist[ni] = nd
					queue.append(ni)
	return [best, best_d]


## Open land stays connected: flood the open cells (8-connected) of the 12,000 x 12,000 map; no open region that is not
## joined to the edge of the map (so to the rest of the world) is larger than a small patch (600 x 600 tiles). Every mine
## and cave mouth lies in connected open land.
func passes_keep_land_connected() -> void:
	var cfg: Dictionary = runner.get("_world_cfg")
	for seed_value in [7, 11, 3]:
		var grid := _grid(seed_value)
		var label := PackedInt32Array()
		label.resize(N * N)
		var sizes: Array[int] = [0]
		var edge: Array[bool] = [false]
		var at: Array[Vector2i] = [Vector2i.ZERO]
		for start in N * N:
			if grid[start] == 1 or label[start] != 0:
				continue
			var id := sizes.size()
			sizes.append(0)
			edge.append(false)
			at.append(Vector2i(((start % N) - N / 2) * STEP, ((start / N) - N / 2) * STEP))
			label[start] = id
			var stack: Array[int] = [start]
			while not stack.is_empty():
				var i: int = stack.pop_back()
				sizes[id] += 1
				var x := i % N
				var y := i / N
				if x == 0 or y == 0 or x == N - 1 or y == N - 1:
					edge[id] = true
				for dy in range(-1, 2):
					for dx in range(-1, 2):
						var nx := x + dx
						var ny := y + dy
						if nx >= 0 and ny >= 0 and nx < N and ny < N:
							var ni := ny * N + nx
							if grid[ni] == 0 and label[ni] == 0:
								label[ni] = id
								stack.append(ni)
		var limit := int(600.0 * 600.0 / (STEP * STEP))
		var sealed := 0
		var sealed_at: Array[Vector2i] = []
		var largest := 0
		for id in range(1, sizes.size()):
			largest = maxi(largest, sizes[id])
			if not edge[id] and sizes[id] > limit:
				sealed += 1
				sealed_at.append(at[id])
		_check(sealed == 0, "seed %d: %d sealed open regions over 600x600 tiles, e.g. at %s (largest open region %d cells)" % [seed_value, sealed, sealed_at.slice(0, 3), largest])
		# mine and cave mouths
		WorldGenerator.biome_scale = WorldGenerator.BIOME_SCALE_CURRENT
		var g := WorldGenerator.new(seed_value, cfg)
		var reg := g.pois.region
		var mouths := 0
		var bad := 0
		var bad_at: Array[Vector2i] = []
		var span := floori(3500.0 / float(reg))  # (mouths within 3,500 tiles of home: placing them all over the map takes minutes)
		for ry in range(-span, span):
			for rx in range(-span, span):
				var poi := g.pois.poi_in_region(Vector2i(rx, ry))
				if poi.is_empty() or not ["mine", "cave"].has(String(poi.get("type", ""))):
					continue
				var mc: Vector2i = poi["center"]
				mouths += 1
				var gx := roundi(float(mc.x) / STEP) + N / 2
				var gy := roundi(float(mc.y) / STEP) + N / 2
				var ok := false
				for dy in range(-5, 6):
					for dx in range(-5, 6):
						var nx := gx + dx
						var ny := gy + dy
						if nx >= 0 and ny >= 0 and nx < N and ny < N and grid[ny * N + nx] == 0:
							var id := label[ny * N + nx]
							if edge[id] or sizes[id] > limit:
								ok = true
				if not ok:
					bad += 1
					bad_at.append(mc)
		_check(mouths >= 5, "seed %d: %d mine and cave mouths found" % [seed_value, mouths])
		_check(bad == 0, "seed %d: %d of %d mine and cave mouths cannot be reached, e.g. %s" % [seed_value, bad, mouths, bad_at.slice(0, 3)])
