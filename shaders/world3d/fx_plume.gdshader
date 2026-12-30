shader_type spatial;
// Smoke from a chimney (S2-37; owner, 2026-12-26): one ribbon that starts as narrow as the pot, widens, bends with the wind of the trees,
// breaks up and thins out to nothing. Its billows are a picture of noise (tools/world3d/smoke_noise.py) that climbs along it and is bent
// by a second one; the light falls on them from the sun's side. UV.y: 0 at the pot, 1 at the end. One thing to draw, three to five looks
// into one small picture.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_wind;
uniform sampler2D noise : filter_linear_mipmap, repeat_enable, hint_default_white;
uniform float rise = 5.8;      // units from the pot to its end
uniform float drift = 4.4;     // units that a wind of strength 1 has moved it there (times 1 + strength)
instance uniform float pot = 0.12;  // half as wide as the pots at the start ...
uniform float wide = 1.50;     // ... and so at the end
uniform float speed = 0.60;    // units a second at the pot; twice that where it is wide
uniform float thick = 0.68;
uniform vec3 tone = vec3(0.78, 0.77, 0.765);
uniform bool simple = false;   // the lowest quality step
instance uniform float phase = 0.0;
instance uniform float power = 1.0;
varying float run;             // how far along, in sizes of a billow
varying float across;          // how many billows wide half of it is
varying vec2 to_sun;           // the sun's side, across and along the plume

vec3 middle(float h) {
	// Smoke streams steadily downwind with gentle outward-traveling eddies (never snapping backwards upwind!).
	float w_str = clamp(w3_wind.z, 0.0, 1.0);
	float t = TIME * (0.85 + 0.85 * w_str) + phase * 40.0;
	float eddy = 0.94 + 0.08 * sin(t * 1.15 - h * 3.8) * w3_wind.w;
	vec2 blow = w3_wind.xy * drift * (0.25 + w_str * 0.95) * pow(h, 1.32) * eddy;
	float loose = smoothstep(0.05, 0.65, h);
	vec2 cross_w = vec2(-w3_wind.y, w3_wind.x);
	float drift_sway = (sin(t * 1.25 - h * 4.6) + 0.25 * sin(t * 2.1 - h * 9.0)) * mix(0.24, 0.14, w_str) * loose;
	float lift = rise * (1.0 - 0.26 * w_str);
	return vec3(blow.x + cross_w.x * drift_sway, h * lift * (1.0 - 0.12 * h), blow.y + cross_w.y * drift_sway);
}

// How big a billow is at that height: bigger than the plume at the pot, so that they do not race where it is wide.
float billow_size(float w) {
	return 0.30 + 0.62 * w;
}

float half_width(float h) {
	float uneven = 1.0 + 0.20 * smoothstep(0.05, 0.4, h) * sin(h * 11.0 - TIME * 0.62 + phase * 17.0);  // (puffs that climb)
	return mix(pot, wide, pow(h, 1.05)) * uneven;
}

void vertex() {
	float h = UV.y;
	vec3 foot = (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz;
	vec3 a = (VIEW_MATRIX * vec4(foot + middle(h), 1.0)).xyz;
	vec2 way = normalize((VIEW_MATRIX * vec4(middle(h + 0.30) - middle(max(h - 0.30, 0.0)), 0.0)).xy);  // (over a long stretch: a ribbon that turned with every bend would fold)
	way = normalize(mix(vec2(0.0, 1.0), way, smoothstep(0.0, 0.3, h)));
	vec2 side = vec2(way.y, -way.x);
	float w = half_width(h) * 1.25;  // (room for frayed edges)
	a.xy += side * (UV.x * 2.0 - 1.0) * w;
	run = 0.0;
	for (int i = 0; i < 8; i++) {
		run += h * rise * 0.125 / billow_size(half_width(h * (float(i) + 0.5) * 0.125));
	}
	across = half_width(h) / billow_size(half_width(h));
	vec2 s = (VIEW_MATRIX * vec4(-w3_sun_dir, 0.0)).xy;
	to_sun = vec2(dot(s, side), dot(s, way));
	VERTEX = a;
	POSITION = PROJECTION_MATRIX * vec4(a, 1.0);
}

float body(vec2 p, vec2 bend, float blur) {
	float billow = texture(noise, p + bend, blur).r;
	if (!simple) {  // (and the great slow ones that carry them)
		billow = billow * 0.58 + texture(noise, p * 0.47 + bend * 0.6 + vec2(0.37, TIME * 0.012)).r * 0.42;
	}
	return billow;
}

void fragment() {
	float x = (UV.x * 2.0 - 1.0) * 1.25;
	float h = UV.y;
	float w_str = clamp(w3_wind.z, 0.0, 1.0);
	float climb = TIME * speed * (0.42 + 0.45 * w_str);
	vec2 p = vec2(x * across * 0.17 + phase * 7.3, run * 0.17 - climb * 0.41);
	vec2 bend = (vec2(texture(noise, p * 0.7 + vec2(0.0, -climb * 0.35), 3.0).g, simple ? 0.5 : texture(noise, p.yx * 0.6 + vec2(0.5, climb * 0.2), 3.0).g) - 0.5) * mix(0.03, 0.17, smoothstep(0.0, 0.8, h));
	float blur = mix(3.2, 0.8, smoothstep(0.0, 0.4, h));  // (small billows would comb the narrow foot)
	float b = body(p, bend, blur);
	// a round body whose rim the billows eat into, deeper the higher it is, until only wisps are left
	float round_ = 1.0 - x * x;
	float eaten = mix(0.25, 1.25 + 0.35 * w_str, smoothstep(0.02, 0.9, h));
	b = mix(b, 0.55, 0.40 * h);
	float d = round_ * 1.1 - (1.0 - b) * eaten - h * (0.12 + 0.14 * w_str);
	float a = smoothstep(0.0, mix(0.95, 1.25, h), d);
	a *= thick * (1.0 - 0.28 * w_str * smoothstep(0.15, 0.85, h)) * (1.0 + 0.45 * (1.0 - smoothstep(0.0, 0.35, h))) * pow(1.0 - smoothstep(0.15, 1.0, h), 1.1) * smoothstep(0.0, 0.015, h);
	// light: a bright and a shaded side of the whole and of each billow
	float lee = simple ? b : texture(noise, p + bend + to_sun * vec2(across, 1.0) * 0.06, blur).r * 0.58 + b - texture(noise, p + bend, blur).r * 0.58;
	float lit = clamp(0.42 + (b - lee) * 1.6 + x * to_sun.x * 0.80 + (b - 0.5) * 0.35, 0.0, 1.0);
	vec3 light = w3_sky * mix(0.88, 1.0, lit) + w3_sun * mix(0.12, 0.70, lit * lit);
	ALBEDO = tone * light;
	ALPHA = a * power;
}
