class_name ScreenSieve
## What of the things that stand still is in the picture, reckoned in the picture's own two directions: the camera never turns, so where a
## place lies on the screen is one sum for each direction (docs/plans/world_rebuild, S2-37; GUIDE.md 8.4). And what stands wholly behind a
## closed house is not drawn: Cover is one such house.

const RIGHT := Vector3(0.70710678, 0.0, -0.70710678)
const UP := Vector3(-0.35355339, 0.8660254, -0.35355339)
const TO_CAMERA := Vector3(0.6123724, 0.5, 0.6123724)


## A closed house: its walls as one box for each part, and under the ridge a lower box that no roof is smaller than. In cells of the world.
class Cover:
	extends RefCounted
	var lot: Object  # SetLayer.Lot
	var boxes: Array[AABB] = []

	## Nothing is open, thin or holed: whatever is behind it is hidden.
	func solid() -> bool:
		return lot.node != null and lot.veil == 0.0 and lot.hole == 0.0 and lot.node.state == "closed" and not lot.node.busy()

	func hides(p: Vector3) -> bool:
		for b in boxes:
			var into := (b.position - p) / TO_CAMERA
			var out := (b.end - p) / TO_CAMERA
			if minf(out.x, minf(out.y, out.z)) > maxf(0.05, maxf(into.x, maxf(into.y, into.z))):
				return true
		return false

	## All corners of a box of things behind this one house.
	func hides_all(b: AABB) -> bool:
		for i in 8:
			if not hides(b.get_endpoint(i)):
				return false
		return true


static func on_screen(p: Vector3) -> Vector2:
	return Vector2(p.dot(RIGHT), p.dot(UP))


## The middle and half the size, on the screen, of a box.
static func frame(b: AABB) -> Rect2:
	var c := on_screen(b.get_center())
	var h := Vector2((b.size.x + b.size.z) * 0.35355339, (b.size.x + b.size.z) * 0.17677670 + b.size.y * 0.4330127)
	return Rect2(c - h, h * 2.0)


## The houses that hide this box when they are closed.
static func behind(b: AABB, covers: Array[Cover]) -> Array[Cover]:
	var out: Array[Cover] = []
	for c in covers:
		if c.hides_all(b):
			out.append(c)
	return out
