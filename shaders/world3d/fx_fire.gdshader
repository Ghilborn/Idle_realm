shader_type spatial;
// An open fire with depth: tongues of flame that rise from a bed of coals, bend, pinch and tear off at their tips. The quad only holds the
// picture: for every pixel each tongue is met at its own depth, and how thick it is there says how hot it looks, so tongues pass before
// and behind each other. White-hot inside, orange where the flame is thin (the owner's reference of 2026-12-27).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
instance uniform float power = 1.0;  // the light of this fire now, about 1 (FireLight)
instance uniform float phase = 0.0;
instance uniform float fades = 0.0;  // 1: what it hangs on or stands on goes see-through before the hero (FrontLayer), and so must the fire
global uniform vec4 w3_hero;
#include "res://shaders/world3d/see_through.gdshaderinc"
varying flat float stays;
instance uniform vec2 lie = vec2(0.0);  // the way its hearth lies: across the picture, towards the camera (0 = round)
varying flat float slope;
uniform vec2 room = vec2(1.0, 1.5);  // the quad, in units
uniform float bed = 0.20;  // how wide the coals are, from their middle
uniform float high = 0.765;  // how high the flames go
const int MANY = 6;
const int FRONT = 5;
// where they stand on the coals (x, towards the camera), how tall, how wide; from the front to the back
const vec4 TONGUE[MANY] = {vec4(-0.42, 0.55, 0.40, 0.36), vec4(0.48, 0.42, 0.50, 0.40), vec4(-0.05, 0.10, 1.00, 0.70), vec4(-0.68, -0.10, 0.56, 0.42), vec4(0.70, -0.25, 0.46, 0.40), vec4(0.16, -0.60, 0.72, 0.48)};
// the see-through sheet at the front rim, before the coals (the owner's wish): low, thin flames; y is measured from its own quad
const vec4 SHEET[FRONT] = {vec4(-0.80, -0.36, 0.34, 0.44), vec4(0.76, -0.30, 0.40, 0.46), vec4(-0.46, -0.08, 0.50, 0.62), vec4(0.50, -0.02, 0.44, 0.60), vec4(0.04, 0.08, 0.58, 0.66)};
// a torch: one gathered flame out of a few tongues, on a head as wide as a fist
const int TMANY = 4;
const int TFRONT = 2;
const vec4 TORCH[TMANY] = {vec4(-0.34, 0.40, 0.52, 0.74), vec4(0.38, 0.16, 0.64, 0.78), vec4(-0.02, 0.00, 1.00, 1.18), vec4(0.10, -0.50, 0.80, 0.90)};
const vec4 TSHEET[TFRONT] = {vec4(-0.30, 0.10, 0.44, 0.86), vec4(0.32, 0.18, 0.38, 0.84)};
uniform bool torch = false;
uniform bool bare = false;  // no basket hides its foot: it draws in and fades there
varying flat float front;

void vertex() {
	front = COLOR.r;
	slope = dot(lie, lie) > 0.1 ? -0.57735 * lie.y / lie.x * length(MODEL_MATRIX[0].xyz) / length(MODEL_MATRIX[1].xyz) : 0.0;  // of the hearth's line in the picture
	vec2 before = before_him(MODEL_MATRIX[3].xyz, MODEL_MATRIX[3].xyz, w3_hero);
	stays = 1.0 - fades * 0.94 * before.x * before.y;
}

uint stir(uint n) {  // whole numbers: the same on every phone, and in every place it is asked for
	n = (n ^ 61u) ^ (n >> 16u);
	n *= 9u;
	n = n ^ (n >> 4u);
	n *= 668265261u;
	return n ^ (n >> 15u);
}

float dice(float i) {
	return float(stir(uint(int(i) + 100000)) & 65535u) / 65535.0;
}

float wave(float x) {  // 0 to 1
	float f = fract(x);
	return mix(dice(floor(x)), dice(floor(x) + 1.0), f * f * (3.0 - 2.0 * f));
}

float cell(vec2 p) {
	return float(stir(uint(int(p.x) + 100000) + stir(uint(int(p.y) + 100000))) & 65535u) / 65535.0;
}

float rough(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(cell(i), cell(i + vec2(1.0, 0.0)), f.x), mix(cell(i + vec2(0.0, 1.0)), cell(i + vec2(1.0, 1.0)), f.x), f.y);
}

void fragment() {
	vec2 p = vec2((UV.x - 0.5) * room.x, (1.0 - UV.y) * room.y - 0.12);
	float t = mod(TIME, 1000.0) + phase * 5.37;
	vec3 sum = vec3(0.0);
	float clear = 1.0;
	int many = torch ? (front > 0.5 ? TFRONT : TMANY) : (front > 0.5 ? FRONT : MANY);
	for (int k = 0; k < many; k++) {
		vec4 me = torch ? (front > 0.5 ? TSHEET[k] : TORCH[k]) : (front > 0.5 ? SHEET[k] : TONGUE[k]);
		float s = float(k) * 17.3 + 3.1 + front * 211.0;
		vec2 root = me.xy * bed;
		if (slope != 0.0) {  // a row of flames along the back of the hearth, not a round heap
			root = vec2(root.x * 1.9 + root.y * 0.35, 0.0);
			root.y = -root.x * slope / 0.57735 + me.y * bed * 0.25;
		}
		float tall = high * me.z * (0.66 + 0.56 * wave(t * 2.9 + s)) * (0.72 + 0.28 * power);
		float up = p.y + root.y * 0.57735;  // the camera looks 30 degrees down: what is nearer stands lower in the picture
		float v = clamp(up / tall, 0.0, 1.0);
		float gather = 1.0 - mix(0.85, 0.50, front) * smoothstep(0.0, 0.8, v);  // to the middle, where the hot air rises
		up = p.y + root.y * gather * 0.57735;
		float u = up / tall;
		if (u > 1.0 || u < -0.25) {
			continue;
		}
		v = max(u, 0.0);
		// the bends climb with the fire, and so do its bellies and necks
		float bend = ((wave(up * 2.3 - t * 4.3 + s) - 0.5) * 0.36 + (wave(up * 5.1 - t * 8.3 + s * 2.0 + 9.0) - 0.5) * 0.10) * v * (1.30 - 0.45 * v);
		float puff = wave(up * 4.4 - t * 7.2 + s * 3.0);
		float wide = bed * me.w * (0.72 + 0.50 * smoothstep(0.0, 0.20, v)) * pow(1.0 - v, 0.60) * (0.58 + 0.78 * puff) - 0.055 * v * v;
		if (bare) {
			wide *= mix(0.30, 1.0, smoothstep(-0.16, 0.20, u));
		}
		if (wide < 0.003) {
			continue;
		}
		float x = p.x - root.x * gather - bend;
		float frays = rough(vec2(x * 9.0 + s, up * 5.0 - t * 8.0)) * 0.6 + rough(vec2(x * 19.0 - s, up * 10.0 - t * 14.5)) * 0.4;  // licks at its skin
		x /= wide * (1.12 - 0.62 * frays * (0.25 + 0.75 * v));
		float round_ = 1.0 - x * x;
		if (round_ <= 0.0) {
			continue;
		}
		float h = sqrt(round_) * min(1.0, 0.55 + wide * 6.0);  // how much flame lies behind this point: 0 at its skin
		float folds = rough(vec2(x * 1.7 + s * 2.0, up * 6.5 - t * 9.0));  // sheets within
		float base = smoothstep(0.20, -0.02, up);  // young flame between the coals is deep orange
		float hot = clamp(h * (0.80 + 0.42 * folds) - 0.42 * base - 0.34 * v - 0.20 * front, 0.0, 1.0);
		vec3 c = mix(vec3(0.95, 0.13, 0.010), vec3(1.50, 0.46, 0.055), smoothstep(0.10, 0.40, hot));
		c = mix(c, vec3(2.05, 1.12, 0.34), smoothstep(0.38, 0.70, hot));
		c = mix(c, vec3(2.55, 2.12, 1.40), smoothstep(0.66, 1.00, hot));
		float a = smoothstep(0.05, 0.62, h) * mix(0.70, 0.96, smoothstep(0.3, 0.7, hot)) * smoothstep(-0.25, -0.05, u) * (bare ? smoothstep(-0.115, 0.015, p.y - slope * p.x + (front > 0.5 ? 0.02 : 0.0)) : 1.0);
		float thin = mix(0.04, 1.0, pow(1.0 - v, 1.5)) * mix(0.25, 1.0, pow(clamp(1.0 - up / high, 0.0, 1.0), 1.3));
		a *= thin;  // the higher, the thinner, down to next to nothing at the tips (the owner's wish)
		c = mix(vec3(1.85, 0.62, 0.09), c, smoothstep(0.10, 0.62, thin));  // (thin fire is orange, never grey)
		a *= 1.0 - front * (0.42 + 0.30 * v);  // what stands behind it shines through
		sum += clear * a * c;
		clear *= 1.0 - a;
	}
	float a = 1.0 - clear;
	float burns = clamp(power * 2.0, 0.0, 1.0);
	ALBEDO = sum * burns * stays * (0.80 + 0.20 * power);
	ALPHA = a * burns * stays * 0.94;
	PREMUL_ALPHA_FACTOR = 1.0;
}
