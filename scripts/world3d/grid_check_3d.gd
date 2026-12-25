class_name GridCheck3D
extends Node2D
## --grid3d=1: proof that the 3D world lies exactly under the 2D one. The borders of the cells round the hero are drawn in 2D (red,
## the first half of each edge) and in 3D (blue, whole): where they agree every line runs on from red to blue. Prints the
## largest distance on the screen between the two, over all corners and all frames so far.

const AROUND := 14  # cells
const EVERY := 60  # frames between two prints

var worst := 0.0  # pixels of the 720 x 1280 screen
var frames := 0

var _view: World3DView
var _lines := MeshInstance3D.new()
var _middle := Vector2i.MAX


func setup(view: World3DView) -> void:
	_view = view
	name = "GridCheck3D"
	process_priority = 101
	z_index = 50
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.albedo_color = Color(0.1, 0.75, 1.0)
	m.no_depth_test = true
	m.render_priority = 100
	_lines.material_override = m
	_lines.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	view.add_child.call_deferred(_lines)


## The corner between cells (x - 1, y - 1) and (x, y), in 2D pixels.
func corner(c: Vector2i) -> Vector2:
	return (_view.world.map_to_local(c) + _view.world.map_to_local(c - Vector2i.ONE)) / 2.0


func corner_3d(c: Vector2i) -> Vector3:
	return Iso3D.place(c) - Vector3(0.5, 0.0, 0.5)


## How far apart the two worlds are on the screen, in pixels, over the corners in view.
func measure() -> float:
	var far := 0.0
	var turn := _view.world.get_global_transform_with_canvas()
	var h := _view.hero.cell
	for y in range(-AROUND, AROUND + 1, 2):
		for x in range(-AROUND, AROUND + 1, 2):
			far = maxf(far, (turn * corner(h + Vector2i(x, y))).distance_to(_view.rig.camera.unproject_position(corner_3d(h + Vector2i(x, y)))))
	return far


func _process(_delta: float) -> void:
	if _view.hero.cell.distance_squared_to(_middle) > 16 or _middle == Vector2i.MAX:
		_middle = _view.hero.cell
		var im := ImmediateMesh.new()
		im.surface_begin(Mesh.PRIMITIVE_LINES)
		for i in range(-AROUND, AROUND + 1):
			for e: Array in [[Vector2i(i, -AROUND), Vector2i(i, AROUND)], [Vector2i(-AROUND, i), Vector2i(AROUND, i)]]:
				im.surface_add_vertex(corner_3d(_middle + e[0]))
				im.surface_add_vertex(corner_3d(_middle + e[1]))
		im.surface_end()
		_lines.mesh = im
		queue_redraw()
	worst = maxf(worst, measure())
	frames += 1
	if frames % EVERY == 0:
		print("GRID3D frame %d: 2D and 3D at most %.4f px apart (now %.4f), hero at %s, zoom %.3f" % [frames, worst, measure(), _view.hero.cell, _view.camera.zoom.x])


func _draw() -> void:
	for y in range(-AROUND, AROUND):
		for x in range(-AROUND, AROUND):
			var c := _middle + Vector2i(x, y)
			for to: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN]:
				draw_line(corner(c), corner(c).lerp(corner(c + to), 0.5), Color(1.0, 0.15, 0.1), -1.0)
