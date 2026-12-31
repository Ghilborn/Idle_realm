// What stands between the hero and the camera goes evenly see-through in a circle round him: it is drawn as a picture of its own (FrontLayer)
// that front_layer.gdshader lays over the world once. The shaders of what is in it have a part for FRONT_IN (SeeThrough.inside).
const float FRONT_LEFT = 0.20;  // how much of its own light is left in the middle
const float FRONT_SHADE = 0.36;  // and how much of the world's light it still takes away there
const float FRONT_PULL = 25.0;  // units that what is not yet before him is drawn nearer to the camera

float circle(float far) {  // 1 in the middle, 0 at the rim and beyond. `far`: from the middle of his body, 1 = w3_hero.w
	return 1.0 - smoothstep(0.55, 1.05, far);
}

// How much a place counts as before the hero (x), and the circle there (y).
vec2 before_him(vec3 where, vec3 foot, vec4 hero) {
	if (hero.w <= 0.0) {
		return vec2(0.0);
	}
	vec3 d = where - hero.xyz - vec3(0.0, 0.9, 0.0);  // from the middle of his body, measured on the screen
	vec2 s = vec2(dot(d, vec3(0.7071068, 0.0, -0.7071068)), dot(d, vec3(-0.3535534, 0.8660254, -0.3535534)));
	return vec2(max(smoothstep(0.0, 0.8, foot.x - hero.x + foot.z - hero.z), smoothstep(0.2, 1.4, d.x + d.z)), circle(length(s) / hero.w));  // (or it hangs over him from behind)
}

// The picture has no room for another number, but light stays below 3: what is added says in 64 steps how far a thing is NOT yet before him.
// (0 adds nothing and "not at all" only a little blue: the most common ones keep their colours to the full.)
vec3 carry(vec2 front) {
	int n = front.y > 0.0 ? int((1.0 - front.x) * 63.0 + 0.5) : 0;
	n = n == 63 ? 1 : n > 0 ? n + 1 : 0;
	return vec3(float(n >> 4), float((n >> 2) & 3), float(n & 3)) * 3.0;
}

float carried(inout vec3 c) {
	// (the picture keeps numbers near 9 only to 0.008: black plus 3 may come back as 2.998, and without the 0.03 it shines as a bright dot)
	vec3 d = clamp(floor((c + 0.03) / 3.0), 0.0, 3.0);
	c = max(c - d * 3.0, vec3(0.0));
	float n = d.x * 16.0 + d.y * 4.0 + d.z;
	return n == 1.0 ? 1.0 : max(n - 1.0, 0.0) / 63.0;
}

// A threshold for each pixel: a checker at the half, and grain instead of a grid at all other levels.
float grain(ivec2 p) {
	const float B[4] = {0.0, 0.5, 0.75, 0.25};
	return B[(p.y & 1) * 2 + (p.x & 1)] + 0.25 * fract(52.9829189 * fract(dot(vec2(p), vec2(0.06711056, 0.00583715))));
}
