class_name SetProbes
extends RefCounted
## The stored light in the air of one set (the "probes" of its .json), read for people and movable props.
## read() gives the light arriving from six sides (an ambient cube), already mixed for the hour and the fires.

var _origin: Vector3
var _step := 1.0
var _step_y := 1.0
var _size: Vector3i
var _data: PackedFloat32Array  # probe (x, then z, then y) x 6 faces x 8 channels (fire A B C, sky, bounce, sun, bounce m, sun m)
const FACE_OF := [0, 1, 4, 5, 3, 2]  # +x -x +y -y +z -z -> the order in the file (+x -x -z +z +y -y)


func _init(d: Dictionary) -> void:
	var o: Array = d["origin"]
	_origin = Vector3(o[0], o[1], o[2])
	_step = d["step"]
	_step_y = d["step_y"]
	var s: Array = d["size"]
	_size = Vector3i(s[0], s[1], s[2])
	_data = PackedFloat32Array(d["data"])


## `p`: a place in the set's own space (before mirroring). `tones`: six colours x strengths: fire A, B, C, sky, sun
## bounce, sun direct (black when a live sun is on). Returns six colours: from +x, -x, +y, -y, +z, -z; for a mirrored
## set the x and z sides are swapped to fit the world.
func read(p: Vector3, tones: Array[Vector3], mirrored := false) -> Array[Vector3]:
	var gx := clampf((p.x - _origin.x) / _step, 0.0, _size.x - 1.0)
	var gy := clampf((p.y - _origin.y) / _step_y, 0.0, _size.y - 1.0)
	var gz := clampf((_origin.z - p.z) / _step, 0.0, _size.z - 1.0)  # (rows run north from the southmost: Blender's y)
	var sums := PackedFloat32Array()
	sums.resize(48)
	for iy in 2:
		for iz in 2:
			for ix in 2:
				var x := mini(int(gx) + ix, _size.x - 1)
				var y := mini(int(gy) + iy, _size.y - 1)
				var z := mini(int(gz) + iz, _size.z - 1)
				var w := (fposmod(gx, 1.0) if ix else 1.0 - fposmod(gx, 1.0)) * (fposmod(gy, 1.0) if iy else 1.0 - fposmod(gy, 1.0)) \
					* (fposmod(gz, 1.0) if iz else 1.0 - fposmod(gz, 1.0))
				if w <= 0.001:
					continue
				var at := (y * _size.z * _size.x + z * _size.x + x) * 48
				for k in 48:
					sums[k] += _data[at + k] * w
	var out: Array[Vector3] = []
	for f in 6:
		var side := f
		if mirrored:
			side = [4, 5, 2, 3, 0, 1][f]
		var at := int(FACE_OF[side]) * 8
		var c := Vector3.ZERO
		for k in 6:
			c += tones[k] * sums[at + (k if k < 4 or not mirrored else k + 2)]
		out.append(c)
	return out


static func put(gi: GeometryInstance3D, cube: Array[Vector3]) -> void:
	for f in 6:
		gi.set_instance_shader_parameter("cube_%d" % f, cube[f])
