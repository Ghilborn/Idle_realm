class_name LotSplitter
extends RefCounted
## Splits SettlementLayout wards into street blocks and packs street-facing lots into them.
##  - split_ward(): while a piece is longer (along its principal axis, an oriented bounding
##    box) than the district's block size, cut it across with a 2-wide side street; a block
##    thick enough for two rows of plots gets a 1-wide alley down its middle (the plot backs).
##  - pack_block(): walks the block's street frontage (main streets and squares first, then
##    side streets, then alleys) and puts a building on each free stretch: front on the
##    street, depth into the block, door on a front cell that opens onto the street.

const K := SettlementLayout.Kind

var lay: SettlementLayout
var block_of := PackedInt32Array()  # block number per cell, -1 = none
var reserved := PackedByteArray()  # 1 = kept clear (gaps between buildings)
var blocks: Array[PackedInt32Array] = []
var cuts: Array[Dictionary] = []  # {class, a, b}: side streets and alleys cut through wards
var _mark := PackedInt32Array()
var _stamp := 0
var _level := 0  # the level of the building being placed: footprints never straddle a cliff
var _yard_doors := false  # back buildings may open onto a yard (the way to them is across it)
## > 0: along stepped (diagonal) street edges, lots claim the wedge in front as a porch, up to
## this many cells deep plus one (SettlementLayout sets it from settlements.json "porch").
var porch_back := 0


func _init(layout: SettlementLayout) -> void:
	lay = layout
	var n := lay.size.x * lay.size.y
	block_of.resize(n)
	block_of.fill(-1)
	reserved.resize(n)
	reserved.fill(0)
	_mark.resize(n)
	_mark.fill(0)


## 4-connected pieces of `cells` that are still open ground (GRASS), each on one level.
func components(cells: PackedInt32Array, open_kind: int = K.GRASS) -> Array[PackedInt32Array]:
	var w := lay.size.x
	var n := _mark.size()
	_stamp += 1
	var member := _stamp
	for i in cells:
		if lay.kind[i] == open_kind:
			_mark[i] = member
	_stamp += 1
	var seen := _stamp
	var out: Array[PackedInt32Array] = []
	for i in cells:
		if _mark[i] != member:
			continue
		var comp := PackedInt32Array()
		var stack: Array[int] = [i]
		_mark[i] = seen
		while not stack.is_empty():
			var j: int = stack.pop_back()
			comp.append(j)
			var hj := lay.height[j]
			var x := j % w
			for q in [j - 1 if x > 0 else -1, j + 1 if x < w - 1 else -1, j - w, j + w]:
				if q >= 0 and q < n and _mark[q] == member and lay.height[q] == hj:
					_mark[q] = seen
					stack.append(q)
		out.append(comp)
	return out


func split_ward(cells: PackedInt32Array, dcfg: Dictionary, rng: RandomNumberGenerator, depth: int = 0) -> void:
	var block_max := float(dcfg.get("block", 24))
	var alley_min := float(dcfg.get("alley_min", 18))
	if lay.building_gap > 0:
		alley_min = float(dcfg.get("alley_min_gap", alley_min))  # (blocks stay deep enough for a big lot with a gap)
	for comp in components(cells):
		if comp.size() < 6:
			blocks.append(comp)
			continue
		var st := _stats(comp)
		var major: Vector2 = st.major
		var minor: Vector2 = st.minor
		if st.ext_major > block_max and depth < 7:
			var p: Vector2 = st.centroid + major * rng.randf_range(-0.12, 0.12) * float(st.ext_major)
			_cut(comp, p, major, float(lay.tcfg.get("side_half", 1.0)), K.SIDE, "side")  # (open cities: 1.5 = 3 wide)
			split_ward(comp, dcfg, rng, depth + 1)
		elif st.ext_minor >= alley_min and st.ext_major >= alley_min * 0.7:
			_cut(comp, st.centroid, minor, 0.75, K.ALLEY, "alley")
			for piece in components(comp):
				blocks.append(piece)
		else:
			blocks.append(comp)


## Centroid, principal axes (snapped to the grid when nearly straight) and extents.
func _stats(comp: PackedInt32Array) -> Dictionary:
	var w := lay.size.x
	var sum := Vector2.ZERO
	for i in comp:
		sum += Vector2(i % w, int(i / w))
	var c := sum / comp.size()
	var sxx := 0.0
	var syy := 0.0
	var sxy := 0.0
	for i in comp:
		var d := Vector2(i % w, int(i / w)) - c
		sxx += d.x * d.x
		syy += d.y * d.y
		sxy += d.x * d.y
	# Buildings are grid-aligned, so blocks are cut along the grid too (the main streets and
	# ward borders already give the town its irregular shape).
	var ang := snappedf(0.5 * atan2(2.0 * sxy, sxx - syy), PI / 2.0)
	var major := Vector2.from_angle(ang)
	var minor := Vector2(-major.y, major.x)
	var lo_a := INF
	var hi_a := -INF
	var lo_b := INF
	var hi_b := -INF
	for i in comp:
		var d := Vector2(i % w, int(i / w)) - c
		var a := d.dot(major)
		var b := d.dot(minor)
		lo_a = minf(lo_a, a)
		hi_a = maxf(hi_a, a)
		lo_b = minf(lo_b, b)
		hi_b = maxf(hi_b, b)
	return {"centroid": c, "major": major, "minor": minor, "ext_major": hi_a - lo_a + 1.0, "ext_minor": hi_b - lo_b + 1.0}


## Paints the cells of `comp` within `half` of the line through `p` (normal `normal`).
func _cut(comp: PackedInt32Array, p: Vector2, normal: Vector2, half: float, street_kind: int, cls: String) -> void:
	var w := lay.size.x
	var along := Vector2(-normal.y, normal.x)
	var lo := INF
	var hi := -INF
	var a := Vector2i.ZERO
	var b := Vector2i.ZERO
	for i in comp:
		var c := Vector2(i % w, int(i / w))
		var d := (c - p).dot(normal)
		if d >= -half and d < half:
			lay.kind[i] = street_kind
			var t := (c - p).dot(along)
			if t < lo:
				lo = t
				a = Vector2i(c)
			if t > hi:
				hi = t
				b = Vector2i(c)
	if hi >= lo:
		cuts.append({"class": cls, "a": a, "b": b})


## Turns the blocks into lot ground (YARD) and numbers them.
func open_blocks() -> void:
	for bi in blocks.size():
		for i in blocks[bi]:
			if lay.kind[i] == K.GRASS:
				lay.kind[i] = K.YARD
				block_of[i] = bi


func _street_prio(k: int) -> int:
	if k == K.MAIN or k == K.PLAZA or k == K.GATE or k == K.BRIDGE:
		return 0
	if k == K.SIDE or k == K.DOCK:
		return 1
	if k == K.ALLEY:
		return 2
	if _yard_doors and k == K.YARD:
		return 3
	return -1


## Frontage of a block: cells with a street on the same level next to them, as sort keys
## (street class, facing, row, position along the row) so rows fill in order.
func frontage(cells: PackedInt32Array, reach: PackedByteArray = PackedByteArray()) -> PackedInt64Array:
	var w := lay.size.x
	var n := lay.kind.size()
	var keys := PackedInt64Array()
	var prio_of := PackedInt32Array()
	prio_of.resize(SettlementLayout.KIND_NAMES.size())
	for k in prio_of.size():
		prio_of[k] = _street_prio(k)
	var offs: Array[int] = [-w, 1, w, -1]
	for i in cells:
		if lay.kind[i] != K.YARD or reserved[i] == 1:
			continue
		var x := i % w
		var y := int(i / w)
		if x == 0 or x == w - 1 or i < w or i >= n - w:
			continue
		for f in 4:
			var qi := i + offs[f]
			var prio := prio_of[lay.kind[qi]]
			if prio < 0 or lay.height[qi] != lay.height[i]:
				continue
			if prio == 3 and not reach.is_empty() and reach[qi] == 0:
				continue
			var perp := y if f % 2 == 0 else x
			var along := x if f % 2 == 0 else y
			keys.append((((prio * 4 + f) * 1024 + perp) * 1024 + along) * 4 + 0)
	keys.sort()
	return keys


static func key_cell(key: int) -> Array:
	var along := (key >> 2) & 1023
	var perp := (key >> 12) & 1023
	var f := (key >> 22) & 3
	var c := Vector2i(along, perp) if f % 2 == 0 else Vector2i(perp, along)
	return [c, f]


func _free(q: Vector2i, bid: int) -> bool:
	if not lay.has(q):
		return false
	var qi := lay.idx(q)
	return block_of[qi] == bid and lay.kind[qi] == K.YARD and reserved[qi] == 0 and int(lay.height[qi]) == _level


## Tries to put a building whose front row starts at `c` and faces `f` (index into DIRS).
## Width along the street within `wr`, depth within `dr` (preferring `w_pref`/`d_pref`).
## Returns {rect, door, facing} or {} when it does not fit.
func try_place(c: Vector2i, f: int, wr: Vector2i, dr: Vector2i, w_pref: int, d_pref: int, gap: int) -> Dictionary:
	if not lay.has(c):
		return {}
	var bid := block_of[lay.idx(c)]
	_level = int(lay.height[lay.idx(c)])
	if bid < 0 or not _free(c, bid):
		return {}
	var v: Vector2i = SettlementLayout.DIRS[f]
	var u := Vector2i(1, 0) if f % 2 == 0 else Vector2i(0, 1)
	var run := 0
	while run < wr.y and _free(c + u * run, bid):
		run += 1
	if run < w_pref:
		# Along a slanting street the free stretch may lie the other way: slide back.
		var back := 0
		while run + back < w_pref and _free(c - u * (back + 1), bid):
			back += 1
		c -= u * back
		run += back
	if run < wr.x:
		return {}
	var w := mini(w_pref, run)
	if run - w > 0 and run - w < wr.x and run <= wr.y:
		w = run
	var d := d_pref
	var cols := 0
	for j in w:
		var dep := 0
		while dep < d_pref and _free(c + u * j - v * dep, bid):
			dep += 1
		if dep < dr.x:
			break
		d = mini(d, dep)
		cols += 1
	if cols < wr.x:
		return {}
	w = cols
	# The door: the front cell nearest the middle that opens onto a street on its level, or
	# (porch_back > 0) onto a porch: on a stepped street edge, the free lot cells in front of a
	# column up to the street, at most porch_back + 1 deep.
	var door := Vector2i(-1, -1)
	var best := 999
	var porch: Array[Vector2i] = []
	var door_porch := false
	for j in w:
		var fc := c + u * j
		var col: Array[Vector2i] = []
		var out := fc + v
		while porch_back > 0 and col.size() <= porch_back and _free(out, bid):
			col.append(out)
			out += v
		if not lay.has(out) or (not col.is_empty() and col.size() > porch_back + 1):
			continue
		var oi := lay.idx(out)
		var pr := _street_prio(lay.kind[oi])
		if pr < 0 or lay.height[oi] != lay.height[lay.idx(fc)] or (not col.is_empty() and pr > 2):
			continue
		var corner := w > 2 and (j == 0 or j == w - 1)
		if not col.is_empty():
			porch.append_array(col)
			if corner:
				continue  # never a door in a corner onto a porch (SettlementTown would move it off)
		# Nearest the middle, onto the porch if any, in a corner only when forced.
		var off := absi(2 * j - (w - 1)) + (0 if not col.is_empty() else 100) + (400 if corner else 0)
		if off < best:
			best = off
			door = fc
			door_porch = not col.is_empty()
	if door.x < 0:
		return {}
	if not door_porch:
		porch.clear()  # the door opens onto the street: no porch (the wedge stays lot ground)
	var p0 := c
	var p1 := c + u * (w - 1) - v * (d - 1)
	var rect := Rect2i(Vector2i(mini(p0.x, p1.x), mini(p0.y, p1.y)), Vector2i(absi(p1.x - p0.x) + 1, absi(p1.y - p0.y) + 1))
	if not lay.gap_clear(rect):
		return {}
	gap = maxi(gap, lay.building_gap)
	var g := rect.grow(gap)
	for y in range(g.position.y, g.end.y):
		for x in range(g.position.x, g.end.x):
			var q := Vector2i(x, y)
			if lay.has(q):
				reserved[lay.idx(q)] = 1
	if lay.has(door + v):
		reserved[lay.idx(door + v)] = 1  # nothing is built on a doorstep
	for pc in porch:
		reserved[lay.idx(pc)] = 1
	if not porch.is_empty():
		return {"rect": rect, "door": door, "facing": f, "porch": porch}
	return {"rect": rect, "door": door, "facing": f}


## Along a street that still runs diagonally (a staircase of street cells, where the main
## street had to follow the terrain) a lot's front row steps back: the building stands `back`
## = 1..max_back rows behind frontage cell `c` (facing `f`), and the free lot cells between its
## front row and the street become its porch, column by column (only columns that reach a
## street on their level). The door opens onto the porch, in the middle where it can. Returns
## try_place()'s dict plus "porch" (Array[Vector2i]), or {}.
func try_place_porch(c: Vector2i, f: int, wr: Vector2i, dr: Vector2i, w_pref: int, d_pref: int, gap: int, max_back: int) -> Dictionary:
	if not lay.has(c):
		return {}
	var bid := block_of[lay.idx(c)]
	_level = int(lay.height[lay.idx(c)])
	if bid < 0 or not _free(c, bid):
		return {}
	var v: Vector2i = SettlementLayout.DIRS[f]
	var u := Vector2i(1, 0) if f % 2 == 0 else Vector2i(0, 1)
	for back in range(1, max_back + 1):
		var r0 := c - v * back
		if not _free(r0, bid):
			break
		var lo := 0
		while lo > -wr.y and _free(r0 + u * (lo - 1), bid):
			lo -= 1
		var hi := 0
		while hi < wr.y and _free(r0 + u * (hi + 1), bid):
			hi += 1
		if hi - lo + 1 < wr.x:
			continue
		var w := mini(w_pref, hi - lo + 1)
		@warning_ignore("integer_division")
		var st := clampi(-(w / 2), maxi(lo, 1 - w), mini(0, hi - w + 1))
		var d := d_pref
		var ok := true
		for j in range(st, st + w):
			var dep := 0
			while dep < d_pref and _free(r0 + u * j - v * dep, bid):
				dep += 1
			if dep < dr.x:
				ok = false
				break
			d = mini(d, dep)
		if not ok:
			continue
		var porch: Array[Vector2i] = []
		var door := Vector2i(-1, -1)
		var best := 999
		for j in range(st, st + w):
			var col: Array[Vector2i] = []
			var t := 1
			while t <= max_back + 1 and _free(r0 + u * j + v * t, bid):
				col.append(r0 + u * j + v * t)
				t += 1
			var q := r0 + u * j + v * t
			if col.is_empty() or not lay.has(q):
				continue
			var qi := lay.idx(q)
			if _street_prio(lay.kind[qi]) < 0 or _street_prio(lay.kind[qi]) > 2 or int(lay.height[qi]) != _level:
				continue
			porch.append_array(col)
			if w > 2 and (j == st or j == st + w - 1):
				continue  # (no door in a corner)
			var off := absi(2 * (j - st) - (w - 1))
			if off < best:
				best = off
				door = r0 + u * j
		if door.x < 0:
			continue
		var p1 := r0 + u * (st + w - 1) - v * (d - 1)
		var p0 := r0 + u * st
		var rect := Rect2i(Vector2i(mini(p0.x, p1.x), mini(p0.y, p1.y)), Vector2i(absi(p1.x - p0.x) + 1, absi(p1.y - p0.y) + 1))
		if not lay.gap_clear(rect):
			continue
		gap = maxi(gap, lay.building_gap)
		var g := rect.grow(gap)
		for y in range(g.position.y, g.end.y):
			for x in range(g.position.x, g.end.x):
				if lay.has(Vector2i(x, y)):
					reserved[lay.idx(Vector2i(x, y))] = 1
		for pc in porch:
			reserved[lay.idx(pc)] = 1
		return {"rect": rect, "door": door, "facing": f, "porch": porch}
	return {}


## True when frontage cell `c` (facing `f`) lies on a stepped street edge: the street also
## takes the cell beside it along the row, so a full-width front cannot start here.
func stepped_edge(c: Vector2i, f: int) -> bool:
	var u := Vector2i(1, 0) if f % 2 == 0 else Vector2i(0, 1)
	for q in [c + u, c - u]:
		if lay.has(q) and _street_prio(lay.kind[lay.idx(q)]) in [0, 1, 2]:
			return true
	return false


## Fills a block with buildings of district `dcfg`. `add` is called with each placement.
func pack_block(cells: PackedInt32Array, dcfg: Dictionary, rng: RandomNumberGenerator, add: Callable) -> void:
	var wr := _range(dcfg.get("w", [4, 6]))
	var dr := _range(dcfg.get("d", [4, 7]))
	var gr := _range(dcfg.get("gap", [0, 1]))
	var large: Dictionary = dcfg.get("large", {})
	for key in frontage(cells):
		var kc := key_cell(key)
		var c: Vector2i = kc[0]
		_level = int(lay.height[lay.idx(c)])
		if not _free(c, block_of[lay.idx(c)]):
			continue
		var w_r := wr
		var d_r := dr
		if not large.is_empty() and rng.randf() < float(large.get("chance", 0.0)):
			w_r = _range(large.get("w", [8, 10]))
			d_r = _range(large.get("d", [7, 9]))
		var placed := try_place(c, kc[1], Vector2i(wr.x, w_r.y), Vector2i(dr.x, d_r.y), rng.randi_range(w_r.x, w_r.y), rng.randi_range(d_r.x, d_r.y), rng.randi_range(gr.x, gr.y))
		if not placed.is_empty():
			add.call(placed)


## The back plots of a block: small buildings facing its alleys and yards (`bcfg` sizes).
func pack_back(cells: PackedInt32Array, bcfg: Dictionary, rng: RandomNumberGenerator, add: Callable, reach: PackedByteArray) -> void:
	var wr := _range(bcfg.get("w", [2, 4]))
	var dr := _range(bcfg.get("d", [2, 3]))
	var gr := _range(bcfg.get("gap", [1, 1]))
	_yard_doors = true
	for key in frontage(cells, reach):
		if (key >> 24) < 2:
			continue  # street fronts are the front buildings' business
		var kc := key_cell(key)
		var c: Vector2i = kc[0]
		_level = int(lay.height[lay.idx(c)])
		if not _free(c, block_of[lay.idx(c)]):
			continue
		var placed := try_place(c, kc[1], wr, dr, rng.randi_range(wr.x, wr.y), rng.randi_range(dr.x, dr.y), rng.randi_range(gr.x, gr.y))
		if not placed.is_empty():
			add.call(placed)
	_yard_doors = false


static func _range(a: Variant) -> Vector2i:
	var arr: Array = a
	return Vector2i(int(arr[0]), int(arr[1]))
