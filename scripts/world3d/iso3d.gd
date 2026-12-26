class_name Iso3D
extends RefCounted
## The one place where cells, 2D pixels and 3D units are turned into each other.
## 1 cell = 1 unit. Cell (x, y) lies at 3D (x + 0.5, height, y + 0.5) minus the moving origin.
## The camera looks down 30 degrees, turned 45: a cell is drawn as the 64 x 32 diamond of the 2D view, to the pixel.

const PX := 45.254834  # 2D pixels per unit across the screen: 64 / sqrt(2)
const PX_UP := 39.191835  # 2D pixels per unit of height: PX x cos(30 degrees)
const TILT := Vector3(-30.0, 45.0, 0.0)
const FAR := 120.0  # how far back the camera stands (any distance does: there is no perspective)
const DEEP := 45.0  # what is seen in front of and behind the middle of the screen, along the view
const UNDER := 8.0  # beyond the ground at the upper rim of the screen: valleys, and the drawer that moves the picture
const REBASE := 512  # cells the hero may be from the origin before it moves (float precision)
const ORIGIN_STEP := 768  # the origin lies on whole multiples of this: every pattern of the shaders repeats after it (Ground3D.PERIOD)
const STOREY := 2.1433  # a storey of an ordinary house: 84 pixels

static var origin := Vector2i.ZERO  # the cell drawn at 3D (0, 0): dungeons and upper floors lie 100,000s of cells out


static func at(cell: Vector2i, up := 0.0) -> Vector3:
	return Vector3(cell.x - origin.x + 0.5, up, cell.y - origin.y + 0.5)


## Where a cell is in the 3D world, also one of an upper floor (Upstairs): over the ground plan of its house, as many storeys up.
static func place(cell: Vector2i, up := 0.0, storey := STOREY) -> Vector3:
	if not Upstairs.is_upstairs(cell):
		return at(cell, up)
	var where := Upstairs.locate(cell)
	return at(where.world, up + float(where.floor) * storey)


## The best origin for a hero on this cell of the ground plan.
static func origin_for(cell: Vector2i) -> Vector2i:
	return Vector2i((Vector2(cell) / ORIGIN_STEP).round()) * ORIGIN_STEP


## So many 2D pixels to the side and down the screen, as a way along the ground.
static func across(px: Vector2) -> Vector3:
	return Vector3(px.x / 64.0 + px.y / 32.0, 0.0, px.y / 32.0 - px.x / 64.0)


## A place in 2D view pixels (WorldMap space, on the ground) -> 3D. The cell centre of (0, 0) is at pixel `zero`.
static func from_px(p: Vector2, zero: Vector2, up := 0.0) -> Vector3:
	var q := p - zero
	return Vector3(q.x / 64.0 + q.y / 32.0 + 0.5 - origin.x, up, q.y / 32.0 - q.x / 64.0 + 0.5 - origin.y)


static func px_of_up(up: float) -> float:
	return up * PX_UP


static func up_of_px(px: float) -> float:
	return px / PX_UP


## Puts `cam` over the 2D camera: `centre` = 3D ground point at the middle of the screen, `high` = height of the
## screen in 2D pixels (canvas units / zoom).
static func aim(cam: Camera3D, centre: Vector3, high: float) -> void:
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect = Camera3D.KEEP_HEIGHT
	cam.size = high / PX
	cam.rotation_degrees = TILT
	cam.position = centre + cam.basis.z * FAR
	cam.near = FAR - DEEP  # (close round the ground: the sun's shadow map covers only this)
	cam.far = FAR + minf(DEEP, cam.size * 0.5 / tan(deg_to_rad(-TILT.x)) + UNDER)  # (nothing lies further: every house more in that box is drawn for its shadow)
