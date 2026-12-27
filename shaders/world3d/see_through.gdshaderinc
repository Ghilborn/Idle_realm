// What stands between the hero and the camera goes evenly see-through in a circle round him (the owner, 2026-12-27: "just fade the area in
// front of the hero"): trunks, boughs, leaves and caps alike, by the same rule. It is not real blending: all layers of a crown
// leave out the SAME samples of a pixel, so ten leaves behind each other cover no more than one and nothing has to be sorted (SeeThrough).
global uniform float w3_samples;  // how many samples a pixel has
const float SEE_LEFT = 0.375;  // how much is left in the middle

// How much is gone here, 0 to 1. `where`: the place; `foot`: where the thing stands; `hero`: w3_hero. A thing fades as a whole as he passes behind it.
float see_through(vec3 where, vec3 foot, vec4 hero) {
	if (hero.w <= 0.0) {
		return 0.0;
	}
	vec3 d = where - hero.xyz - vec3(0.0, 0.9, 0.0);  // from the middle of his body, measured on the screen
	vec2 s = vec2(dot(d, vec3(0.7071068, 0.0, -0.7071068)), dot(d, vec3(-0.3535534, 0.8660254, -0.3535534)));
	float before = max(smoothstep(0.0, 0.8, foot.x - hero.x + foot.z - hero.z), smoothstep(0.2, 1.4, d.x + d.z));  // (or it hangs over him from behind)
	return (1.0 - SEE_LEFT) * before * (1.0 - smoothstep(0.55, 1.05, length(s) / hero.w));
}

// --- version 5: a picture of its own (FrontLayer) ---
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
	vec3 d = where - hero.xyz - vec3(0.0, 0.9, 0.0);
	vec2 s = vec2(dot(d, vec3(0.7071068, 0.0, -0.7071068)), dot(d, vec3(-0.3535534, 0.8660254, -0.3535534)));
	return vec2(max(smoothstep(0.0, 0.8, foot.x - hero.x + foot.z - hero.z), smoothstep(0.2, 1.4, d.x + d.z)), circle(length(s) / hero.w));
}

// The picture has no room for another number, but light stays below 3: what is added says in 64 steps how far a thing is NOT yet before him.
// (0 adds nothing and "not at all" only a little blue: the most common ones keep their colours to the full.)
vec3 carry(vec2 front) {
	int n = front.y > 0.0 ? int((1.0 - front.x) * 63.0 + 0.5) : 0;
	n = n == 63 ? 1 : n > 0 ? n + 1 : 0;
	return vec3(float(n >> 4), float((n >> 2) & 3), float(n & 3)) * 3.0;
}

float carried(inout vec3 c) {
	vec3 d = clamp(floor(c / 3.0), 0.0, 3.0);
	c -= d * 3.0;
	float n = d.x * 16.0 + d.y * 4.0 + d.z;
	return n == 1.0 ? 1.0 : max(n - 1.0, 0.0) / 63.0;
}

// Another threshold for each pixel: a checker at the half, and grain instead of a grid at all other levels.
float grain(ivec2 p) {
	const float B[4] = {0.0, 0.5, 0.75, 0.25};
	return B[(p.y & 1) * 2 + (p.x & 1)] + 0.25 * fract(52.9829189 * fract(dot(vec2(p), vec2(0.06711056, 0.00583715))));
}

const float HALF = 0.25;  // ALPHA for half of a pixel's samples: exactly on the edge (ALPHA_SCISSOR_THRESHOLD + ALPHA_ANTIALIASING_EDGE), which Godot turns into a half

// How much of this pixel is drawn. With 2 or more samples a pixel: none, half or all of them, and a fine checker gives the levels between, so that
// a quarter is half a pixel in every other one. Without (Quality3D.samples): whole pixels, a quarter is every second one of every second row.
float share_of_samples(float gone, ivec2 p) {
	if (w3_samples < 1.5) {
		return 1.0 - gone > grain(p) ? 1.0 : 0.0;
	}
	float left = (1.0 - gone) * 2.0;
	float n = floor(left);
	n += left - n > grain(p) ? 1.0 : 0.0;
	return n < 0.5 ? 0.0 : n < 1.5 ? HALF : 1.0;
}
