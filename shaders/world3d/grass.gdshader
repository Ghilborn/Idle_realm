shader_type spatial;
// Grass that stands: tufts of eight blades (Grass3D), on lawns a few short ones, in meadows and long patches more and higher ones.
// Everything about a blade is made here from a few numbers, so a tuft costs 16 floats and its mesh is shared by all.
// VERTEX.xz: foot of the blade in its tuft, UV: across (-1 to 1) and along (0 to 1), UV2: the way it leans (as an angle, 0 to 1), its dice;
// CUSTOM0.x: 1 = a stalk with a seed head, .y: how wide it is there, .z: how much wider blades are (fewer ones, further away), .w: how much lighter. INSTANCE_CUSTOM: height, dice, 1 near a border, how long the patch is.
render_mode ambient_light_disabled, cull_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_wind;  // the way it blows (world x, z; length 1), strength 0 to 1, how gusty 0 to 1
global uniform vec4 w3_hero;  // the hero's feet; w = 0: nobody

#include "res://shaders/world3d/ground_lies.gdshaderinc"

const vec3 CAMERA_RIGHT = vec3(0.7071068, 0.0, -0.7071068);
const vec3 ROOTS[3] = {vec3(0.0137, 0.0423, 0.0070), vec3(0.0232, 0.0802, 0.0103), vec3(0.0123, 0.0343, 0.0060)};
const vec3 TIPS[3] = {vec3(0.1912, 0.3916, 0.0423), vec3(0.2623, 0.4793, 0.0513), vec3(0.1589, 0.3515, 0.0369)};

uniform sampler2D heights : filter_nearest, repeat_enable;  // as the ground has it
uniform float level_high = 0.8165;

varying vec3 lies;  // the normal of the ground below
varying vec3 at;
varying vec3 colour;
varying float high;  // 0 at the foot, 1 at the tip
varying float open;
varying float deep;  // how dark it is between the blades
varying float dim;

float high_at(ivec2 p) {
	return texelFetch(heights, p & ivec2(511), 0).r * level_high;
}

void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	{  // the grass goes up and down with the land
		vec2 q = (foot.xz + origin) * 2.0;
		ivec2 p = ivec2(floor(q));
		vec2 f = q - floor(q);
		float a = high_at(p);
		float b = high_at(p + ivec2(1, 0));
		float d = high_at(p + ivec2(0, 1));
		float e = high_at(p + ivec2(1, 1));
		foot.y += f.x > f.y ? a + (b - a) * f.x + (e - b) * f.y : a + (e - d) * f.x + (d - a) * f.y;
		lies = normalize(vec3(a - b + d - e, 1.0, a - d + b - e));
	}
	float tall = INSTANCE_CUSTOM.x;
	float dice = INSTANCE_CUSTOM.y;
	float patch_ = INSTANCE_CUSTOM.w;
	float one = fract(UV2.y + dice * 7.13);
	float two = fract(UV2.y * 5.7 + dice * 3.31);
	vec2 c = foot.xz + origin;
	vec4 soft = texture(map_soft, c / 256.0);
	open = soft.g;
	if (INSTANCE_CUSTOM.z > 0.5) {  // near a border: does grass really grow here?
		int first;
		int second;
		float lead;
		vec2 to;
		vec2 kerb = texture(kerbs, c / 256.0 + 0.5 / 512.0).rg;
		bool kerbed = kerb.g > 0.5;
		whose(kerbed ? c : ragged_place(c), kerb, 0.0, first, second, lead, to);
		float sure = grown(first, second, lead, to);
		sure = kerbed ? min(sure, (0.5 - kerb.r) * 3.643 - 0.14) : sure - 0.05;
		tall *= smoothstep(-0.02, 0.12, sure) * mix(0.35, 1.0, smoothstep(0.0, 0.9, sure));  // it gets shorter towards a path
	}
	vec4 drift = texture(drifts, c / 96.0);
	vec4 near = texture(drifts, c / 20.0);
	tall *= 1.0 + clamp(near.r * 1.5, -0.35, 0.45) * min(patch_, 1.0);  // clumps
	bool blocky = w3_voxel > 0.0;
	bool stalk = CUSTOM0.x > 0.5;
	bool seeds = stalk;
	float nod = seeds ? smoothstep(0.55, 1.0, two) : 0.0;  // some heads hang
	float t = UV.y;
	float h = tall * (0.62 + 0.50 * one) * (seeds ? 1.0 + 0.25 * two : 1.0);
	float a = (UV2.x + dice) * TAU;
	vec2 lean = vec2(cos(a), sin(a)) * (0.18 + 0.34 * two) * h * (seeds ? 0.5 : 1.0);
	lean += w3_wind.xy * h * 0.10;
	// Wind: gusts run over the meadow, and every blade trembles a little for itself.
	float wave = TIME * 1.35 - dot(foot.xz + origin, w3_wind.xy) * 0.42;
	float gust = 0.35 + 0.65 * smoothstep(-0.4, 1.0, sin(wave) + 0.5 * sin(wave * 2.3 + drift.g * 9.0));
	lean += w3_wind.xy * w3_wind.z * gust * h * 0.55;
	lean += vec2(sin(TIME * 3.1 + one * TAU), cos(TIME * 2.6 + two * TAU)) * w3_wind.z * h * 0.09;
	if (w3_hero.w > 0.0) {  // it parts round the hero's legs
		vec2 away = foot.xz - w3_hero.xz;
		float far = length(away);
		float push = smoothstep(0.75, 0.15, far);
		lean += away / max(far, 0.05) * push * h * 0.9;
		h *= 1.0 - 0.45 * push;
	}
	vec2 side = blocky ? CAMERA_RIGHT.xz : normalize(CAMERA_RIGHT.xz + vec2(-sin(a), cos(a)) * 0.35);
	float wide = (0.012 + 0.002 * min(patch_, 1.0)) * (0.8 + 0.4 * two) * (1.0 - pow(t, 1.8));
	wide = seeds ? CUSTOM0.y * (0.75 + 0.4 * one) : wide * CUSTOM0.z;
	vec3 p = foot + vec3(VERTEX.x, 0.0, VERTEX.z) * mat3(vec3(cos(a), 0.0, sin(a)), vec3(0.0, 1.0, 0.0), vec3(-sin(a), 0.0, cos(a)));
	if (blocky) {
		p.xz = (floor((p.xz + origin) / w3_voxel) + 0.5) * w3_voxel - origin;
		wide = w3_voxel * 0.62 * (seeds && CUSTOM0.y > 0.02 ? 1.0 : 0.6);
		lean *= 0.55;
	}
	p.y += h * (t - 0.16 * t * t);
	p.xz += lean * pow(t, 1.7) + side * UV.x * wide;
	if (nod > 0.0) {
		float over = max(t - 0.6, 0.0) / 0.4;
		p.y -= nod * over * over * h * 0.20;
		p.xz += normalize(lean + vec2(1e-3)) * nod * over * h * 0.16;
	}
	at = p;
	deep = mix(0.92, 0.55, clamp(patch_ * 0.7, 0.0, 1.0));
	high = t;
	int k = int(one * 2.999);
	// The colour of the ground it grows from (loose drifts as there), lighter towards the tip.
	vec3 base = tone[int(texelFetch(map, ivec2(floor(c)) & ivec2(255), 0).r * 255.0 + 0.5)].rgb;
	colour = mix(mix(vec3(0.120, 0.250, 0.030), ROOTS[k] * 1.6, clamp(patch_ * 0.8, 0.0, 1.0)), TIPS[k], pow(t, 0.8)) * base * (0.90 + 0.25 * two);
	colour *= (1.0 + drift.g * 0.60 + near.g * 0.16) * CUSTOM0.w;
	colour *= mix(vec3(1.0), vec3(1.22, 1.0, 0.72), clamp(drift.r * 2.2, -0.6, 1.0));
	colour *= mix(vec3(1.0), vec3(1.18, 1.02, 0.78), clamp(patch_ - 0.4, 0.0, 1.0) * smoothstep(0.5, 1.0, t) * two);  // long grass is a little dry at its tips
	if (seeds && t > 0.78) {
		colour = mix(vec3(0.200, 0.175, 0.062), vec3(0.150, 0.170, 0.055), one) * (0.8 + 0.4 * two);
	}
	if (tall < 0.03) {
		p = foot;
	}
	dim = night_of(w3_sun);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
	NORMAL = lies;
}

void fragment() {
	vec3 alb = colour;
	vec3 tilt = vec3(0.0);
	if (w3_voxel > 0.0) {
		vec3 cell = floor(at / w3_voxel);
		vec3 q = fract(at / w3_voxel) * 2.0 - 1.0;
		float rnd = fract(sin(dot(mod(cell + vec3(origin.x, 0.0, origin.y) / w3_voxel, 256.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
		alb *= (0.90 + 0.2 * rnd) * mix(1.0, 0.82, smoothstep(0.65, 0.95, abs(q.y)));
	}
	float shade = mix(deep, 1.0, smoothstep(0.0, 0.7, high));  // it is dark between the blades
	vec3 nw = normalize(lies + vec3((at.x - floor(at.x) - 0.5) * 0.1, 0.0, 0.0));
	vec3 sky = night_grey(w3_sky, dim) * (1.0 + 0.6 * dim);
	vec3 lit = sky * open;
	lit += w3_sun * (0.16 * open + (1.0 - w3_live_sun) * max(-w3_sun_dir.y, 0.0) * mix(0.35, 1.0, open));
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	lamp = lamp_on_grass(lamp);
	alb = moon_grey(alb, lit, lamp, dim) * hill_light(normalize(lies), w3_sun_dir);
	lit += lamp;
	ALBEDO = alb * shade;
	ROUGHNESS = 0.8;
	NORMAL = normalize((VIEW_MATRIX * vec4(nw, 0.0)).xyz);
	EMISSION = alb * lit * shade;
}

void light() {
	float through = 0.22 * high * max(dot(-VIEW, LIGHT) * 0.5 + 0.5, 0.0);  // sun shines through the tips
	DIFFUSE_LIGHT += (max(dot(NORMAL, LIGHT), 0.0) + through) * ATTENUATION * night_grey(LIGHT_COLOR, dim) / PI;
}
