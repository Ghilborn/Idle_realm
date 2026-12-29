// The hole of the Sunken Maw: see maw_rock.gdshader.
uniform vec4 maw = vec4(0.0, 0.0, 0.0, 5.4);  // x, z of its middle in .x and .z, height of its rim, radius
uniform float maw_dice = 0.0;
const vec3 SIGHT = vec3(0.6123724, 0.5, 0.6123724);

float mouth_at(float a) {  // Maw3D.mouth_at is the same
	return maw.w * (1.0 + 0.065 * sin(a * 3.0 + maw_dice) + 0.045 * sin(a * 5.0 + maw_dice * 1.7) + 0.022 * sin(a * 11.0 + maw_dice * 2.3));
}

vec3 in_hole(vec3 p) {
	return p + SIGHT * max((maw.y - p.y) / SIGHT.y, 0.0) * 0.985 + SIGHT * 0.16 * step(p.y, maw.y);
}

bool outside(vec3 p) {
	if (p.y > maw.y) {
		return false;
	}
	vec2 d = (p + SIGHT * ((maw.y - p.y) / SIGHT.y)).xz - maw.xz;
	return length(d) > mouth_at(atan(d.y, d.x));
}
