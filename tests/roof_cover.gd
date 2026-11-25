extends RefCounted
## Roof cover detector: composes the planned roof pieces' alpha masks (sheet PNG at 1/2 scale, anchors, as the game
## places them) and compares them with the projected silhouette of the plan's height field (RoofPlan.at, walls
## included). `holes` counts silhouette pixels (visible, above the eave line) that no piece covers within a
## tolerance (see TOL); `pokes` counts piece pixels (not dormers, chimneys) far outside the silhouette (full runs).
## Used by tests/test_roof_plan.gd (a sample of the buildings; all of them with IDLE_ROOF_COVER_FULL=1) and
## tools/roof_cover.gd (--seed=7 --full --dump=<n>).

const RP := preload("res://scripts/world/roof_plan.gd")
const HW := 32.0
const HH := 16.0
const SPACING := 0.125  # silhouette sample spacing in cells
const TOL := 4  # px (half scale): a piece pixel this near covers a silhouette pixel
const POKE_LIMIT := 60  # px (half scale) of ridge/wall pieces beyond the silhouette: the floating slabs behind a ridge are hundreds
const POKE_BLOCK := 4
const POKE_R := 4  # blocks (16 px): the overhang and the shadow lips

static var _pages: Dictionary = {}  # page file -> [width, height, PackedByteArray rgba]
static var _masks: Dictionary = {}  # sheet/id -> {w, h, ax, ay, bits}


static func _page(path: String) -> Array:
	if not _pages.has(path):
		var img := Image.load_from_file(ProjectSettings.globalize_path(path))
		var entry: Array = []
		if img != null and not img.is_empty():
			img.convert(Image.FORMAT_RGBA8)
			entry = [img.get_width(), img.get_height(), img.get_data()]
		_pages[path] = entry
	return _pages[path]


## The half scale alpha mask of a piece: {w, h, ax, ay (anchor, half px), bits: PackedByteArray}.
static func mask(sheet_name: String, id: String) -> Dictionary:
	var key := sheet_name + "/" + id
	if _masks.has(key):
		return _masks[key]
	var out := {}
	var m: Dictionary = BuildingKit.sheet(sheet_name).get(id, {})
	if not m.is_empty():
		var pg := _page(String(m.get("dir", BuildingKit.dir())) + String(m["page"]))
		if not pg.is_empty():
			var r: Array = m["rect"]
			var a: Array = m["anchor"]
			var sc := float(m.get("scale", BuildingKit.sheet_top(sheet_name).get("scale", 2.0)))
			var k := int(round(sc))  # sheet px per half scale px (2: scale 2.0 drawn at 1/2... game px = sheet px / scale)
			var pw: int = pg[0]
			var data: PackedByteArray = pg[2]
			var w := int(ceil(float(r[2]) / sc))
			var h := int(ceil(float(r[3]) / sc))
			var bits := PackedByteArray()
			bits.resize(w * h)
			for j in h:
				for i in w:
					var on := 0
					for dy in k:
						for dx in k:
							var px := int(r[0]) + int(i * sc) + dx
							var py := int(r[1]) + int(j * sc) + dy
							if px < int(r[0]) + int(r[2]) and py < int(r[1]) + int(r[3]) and data[(py * pw + px) * 4 + 3] > 100:
								on = 1
					bits[j * w + i] = on
			out = {"w": w, "h": h, "ax": int(floor(float(a[0]) / sc)), "ay": int(floor(float(a[1]) / sc)), "bits": bits}
	_masks[key] = out
	return out


## {holes, pokes, bounds, flags} for one planned building; pokes only with `with_pokes`.
static func analyze(plan: RefCounted, with_pokes: bool, keep_images: bool = false) -> Dictionary:
	var step := float(BuildingKit.sheet_top(String(plan.sheet)).get("step_px", 39.19))
	var eave := float(BuildingKit.dims("common")["top"])  # (the pieces are modelled with their eave line this high above their anchor row)
	# silhouette samples
	var lo := Vector2(1e9, 1e9)
	var hi := Vector2(-1e9, -1e9)
	for c: Vector2i in plan.cells:
		lo = Vector2(minf(lo.x, c.x - 0.5), minf(lo.y, c.y - 0.5))
		hi = Vector2(maxf(hi.x, c.x + 0.5), maxf(hi.y, c.y + 0.5))
	var nx := int(round((hi.x - lo.x) / SPACING)) + 1
	var ny := int(round((hi.y - lo.y) / SPACING)) + 1
	var hs := PackedFloat32Array()
	hs.resize(nx * ny)
	for i in nx:
		for j in ny:
			hs[i * ny + j] = plan.height_at(lo.x + i * SPACING, lo.y + j * SPACING)
	# screen bounds (render frame x, y -> X = 32 (x + y), Y = 16 (x - y) - step z)
	var x0 := 1 << 20
	var y0 := 1 << 20
	var x1 := -(1 << 20)
	var y1 := -(1 << 20)
	var placed: Array[Dictionary] = []
	for p: Dictionary in plan.pieces:
		var id := String(p["id"])
		var mk: Dictionary = mask(String(plan.sheet) if id != "chimney" else "roofs_common", id)
		if mk.is_empty():
			continue
		var ax_px := int(round(HW * (float(p["u"]) - float(p["v"]))))
		var ay_px := int(round(HH * (float(p["u"]) + float(p["v"])) - float(p["m"]) * step))
		var ox: int = ax_px - int(mk["ax"])
		var oy: int = ay_px - int(mk["ay"])
		placed.append({"id": id, "ox": ox, "oy": oy, "mask": mk, "cell": p["cell"]})
		x0 = mini(x0, ox)
		y0 = mini(y0, oy)
		x1 = maxi(x1, ox + int(mk["w"]))
		y1 = maxi(y1, oy + int(mk["h"]))
	for pt in [Vector2(lo.x, lo.y), Vector2(hi.x, hi.y), Vector2(lo.x, hi.y), Vector2(hi.x, lo.y)]:
		for z in [0.0, 6.0]:
			var sx := int(round(HW * (pt.x + pt.y)))
			var sy := int(round(HH * (pt.x - pt.y) - z * step - eave))
			x0 = mini(x0, sx - 8)
			x1 = maxi(x1, sx + 8)
			y0 = mini(y0, sy - 8)
			y1 = maxi(y1, sy + 8)
	var w := x1 - x0 + 1
	var h := y1 - y0 + 1
	if w <= 0 or h <= 0:
		return {"holes": 0, "pokes": 0, "bounds": Rect2i()}
	# pieces: coverage (all), body coverage (no dormers / chimney)
	var cov := PackedByteArray()
	cov.resize(w * h)
	var body := PackedByteArray()
	body.resize(w * h)
	for q: Dictionary in placed:
		var mk2: Dictionary = q["mask"]
		var mw: int = mk2["w"]
		var mh: int = mk2["h"]
		var bits: PackedByteArray = mk2["bits"]
		var is_body := not (String(q["id"]).begins_with("dormer") or String(q["id"]).begins_with("chimney"))
		for j in mh:
			var yy: int = int(q["oy"]) + j - y0
			if yy < 0 or yy >= h:
				continue
			for i in mw:
				if bits[j * mw + i] == 0:
					continue
				var xx: int = int(q["ox"]) + i - x0
				if xx < 0 or xx >= w:
					continue
				cov[yy * w + xx] = 1
				if is_body:
					body[yy * w + xx] = 1
	# silhouette z-buffer: the nearest point per pixel (view direction 0.612, -0.612, 0.5 in x, y, z)
	var zb := PackedFloat32Array()
	zb.resize(w * h)
	zb.fill(-1e9)
	var zz := PackedFloat32Array()  # height of the nearest point
	zz.resize(w * h)
	var zxy := PackedVector2Array()  # (x, y) of the nearest point
	zxy.resize(w * h)
	for i in nx:
		for j in ny:
			var hh := hs[i * ny + j]
			if hh < 0.0:
				continue
			var low := hh
			for d in [[-1, 0], [1, 0], [0, -1], [0, 1]]:
				var ii: int = i + int(d[0])
				var jj: int = j + int(d[1])
				var nh := -1.0
				if ii >= 0 and ii < nx and jj >= 0 and jj < ny:
					nh = hs[ii * ny + jj]
				low = minf(low, maxf(nh, 0.0))
			var x := lo.x + i * SPACING
			var y := lo.y + j * SPACING
			var z := hh
			while true:
				var sx := int(round(HW * (x + y))) - x0
				var sy := int(round(HH * (x - y) - z * step - eave)) - y0
				var depth := 0.612 * (x - y) + 0.5 * z
				for dx in range(-2, 3):
					for dy in range(-2, 3):
						var px := sx + dx
						var py := sy + dy
						if px >= 0 and px < w and py >= 0 and py < h and depth > zb[py * w + px]:
							zb[py * w + px] = depth
							zz[py * w + px] = z
							zxy[py * w + px] = Vector2(x, y)
				if z <= low + 0.01:
					break
				z = maxf(low, z - 0.12)
	# near piece pixels count for a silhouette pixel
	var near := PackedByteArray()
	near.resize(w * h)
	for y in h:
		for x in w:
			if cov[y * w + x] == 1:
				for dy in range(maxi(0, y - TOL), mini(h, y + TOL + 1)):
					for dx in range(maxi(0, x - TOL), mini(w, x + TOL + 1)):
						near[dy * w + dx] = 1
	var holes := 0
	var hole_px: Array[Vector2i] = []
	var hole_pts: Array[Vector3] = []
	for y in h:
		for x in w:
			var i2 := y * w + x
			if zb[i2] > -1e8 and zz[i2] >= 0.3 and near[i2] == 0:
				holes += 1
				if hole_px.size() < 400:
					hole_px.append(Vector2i(x + x0, y + y0))
				if holes % 97 == 1:
					hole_pts.append(Vector3(zxy[i2].x, zxy[i2].y, zz[i2]))
	var pokes := 0
	var poke_px := PackedByteArray()
	poke_px.resize(w * h)
	if with_pokes:
		var bw := w / POKE_BLOCK + 1
		var bh := h / POKE_BLOCK + 1
		var sb := PackedByteArray()
		sb.resize(bw * bh)
		for y in h:
			for x in w:
				if zb[y * w + x] > -1e8:
					sb[(y / POKE_BLOCK) * bw + x / POKE_BLOCK] = 1
		var ok := PackedByteArray()
		ok.resize(bw * bh)
		for by in bh:
			for bx in bw:
				if sb[by * bw + bx] == 1:
					for dy in range(maxi(0, by - POKE_R), mini(bh, by + POKE_R + 1)):
						for dx in range(maxi(0, bx - POKE_R), mini(bw, bx + POKE_R + 1)):
							ok[dy * bw + dx] = 1
		for y in h:
			for x in w:
				if body[y * w + x] == 1 and ok[(y / POKE_BLOCK) * bw + x / POKE_BLOCK] == 0:
					pokes += 1
					poke_px[y * w + x] = 1
	var poke_by := {}
	if pokes > 0:  # which pieces own the poking pixels (dev output)
		for q: Dictionary in placed:
			var idq := String(q["id"])
			if idq.begins_with("dormer") or idq.begins_with("chimney"):
				continue
			var mq: Dictionary = q["mask"]
			var n := 0
			for j in int(mq["h"]):
				for i in int(mq["w"]):
					if (mq["bits"] as PackedByteArray)[j * int(mq["w"]) + i] == 1:
						var xx: int = int(q["ox"]) + i - x0
						var yy: int = int(q["oy"]) + j - y0
						if xx >= 0 and xx < w and yy >= 0 and yy < h and poke_px[yy * w + xx] == 1:
							n += 1
			if n > 0:
				poke_by["%s@%s" % [idq, q["cell"]]] = n
	var res := {"holes": holes, "pokes": pokes, "poke_by": poke_by, "bounds": Rect2i(x0, y0, w, h), "hole_px": hole_px, "hole_pts": hole_pts}
	if keep_images:
		var img := Image.create(w, h, false, Image.FORMAT_RGBA8)
		for y in h:
			for x in w:
				var col := Color(0, 0, 0, 0)
				if cov[y * w + x] == 1:
					col = Color(0.35, 0.35, 0.45, 1)
				if poke_px[y * w + x] == 1:
					col = Color(0.2, 0.3, 1.0, 1)
				if zb[y * w + x] > -1e8 and zz[y * w + x] >= 0.3:
					col = Color(1, 0.1, 0.1, 1) if near[y * w + x] == 0 else Color(0.6, 0.8, 0.6, 1)
				img.set_pixel(x, y, col)
		res["image"] = img
	return res
