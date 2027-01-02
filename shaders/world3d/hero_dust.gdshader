shader_type spatial;
// Dust that running feet and hooves throw up (HeroFx): soft puffs that leave the heel, spread low over the ground and are gone in a second.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_wind;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform float now;
uniform float life = 1.1;
uniform float large = 1.0;  // (FelledTrees: a cloud, not a puff)
varying float age;
varying flat float seed;
varying flat vec3 tone;
varying flat float strong;
varying flat vec3 lamp;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float value(vec2 p) {
	vec2 i = floor(p), f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {  // INSTANCE_CUSTOM: which way it flies (x, z), born, how much
	age = clamp(mod(now - INSTANCE_CUSTOM.z + 256.0, 256.0) / life, 0.0, 1.0)  /* (HeroFx.ROUND) */;
	seed = fract(INSTANCE_CUSTOM.z * 5.17 + INSTANCE_CUSTOM.x);
	strong = INSTANCE_CUSTOM.w * step(age, 0.999);
	tone = COLOR.rgb;
	float out_ = 1.0 - exp(-3.2 * age);
	vec3 at = MODEL_MATRIX[3].xyz + vec3(INSTANCE_CUSTOM.x, 0.0, INSTANCE_CUSTOM.y) * out_ + vec3(0.0, 0.04 + (0.07 + 0.15 * seed) * out_, 0.0);
	at.xz += w3_wind.xy * w3_wind.z * age * age * 0.35;
	lamp = textureLod(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z, 0.0).rgb * w3_grid_rect.w;
	float size = mix(0.16, 0.56 + 0.40 * seed, sqrt(age)) * step(0.001, strong) * large;
	at.y += (large - 1.0) * 0.10;
	vec4 v = VIEW_MATRIX * vec4(at, 1.0);
	v.xy += VERTEX.xy * size * vec2(1.35, 0.72);
	VERTEX = v.xyz;
	POSITION = PROJECTION_MATRIX * v;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float lump = value(p * 2.1 + seed * 31.0) * 0.6 + value(p * 4.7 - seed * 17.0 + age) * 0.4;
	float puff = (1.0 - smoothstep(0.10, 0.92, length(p))) * smoothstep(0.18, 0.72, lump + 0.28 * (1.0 - length(p)));
	float top = clamp(0.62 + 0.5 * (0.5 - UV.y), 0.0, 1.2);
	ALBEDO = mix(tone, vec3(dot(tone, vec3(0.36))), 0.15) * 0.98 * (w3_sky * 1.25 + w3_sun * 0.85 * top + lamp * 0.7);
	ALPHA = puff * strong * 0.62 * smoothstep(0.0, 0.06, age) * pow(1.0 - age, 1.4);
}
