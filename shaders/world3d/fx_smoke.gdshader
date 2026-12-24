shader_type spatial;
// Soft puffs that rise, grow, bend with the wind and fade: chimney smoke, smoke over a fire, steam. One quad an instance.
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
uniform float rise = 3.0;   // units
uniform float life = 6.0;   // seconds
uniform float small = 0.35;  // size at the start, units
uniform float big = 1.5;    // and at the end
uniform float thick = 0.35;
uniform vec2 wind = vec2(0.5, -0.25);  // units a second, x and z, felt more the higher it is
uniform vec3 tone = vec3(0.62, 0.61, 0.60);
varying float age;
varying float seed;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void vertex() {
	seed = INSTANCE_CUSTOM.y;
	age = fract(TIME / life + INSTANCE_CUSTOM.x);
	float s = mix(small, big, sqrt(age));
	vec3 up = vec3(0.0, 1.0, 0.0) * age * rise;
	vec3 blow = vec3(wind.x, 0.0, wind.y) * age * age * life * (0.8 + 0.4 * seed);
	blow += vec3(sin(TIME * 0.7 + seed * 6.3), 0.0, cos(TIME * 0.6 + seed * 6.3)) * 0.08 * age * rise;
	vec4 at = VIEW_MATRIX * vec4((MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).xyz + up + blow, 1.0);
	at.xy += VERTEX.xy * s;
	POSITION = PROJECTION_MATRIX * at;
	VERTEX = at.xyz;
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float puff = 1.0 - smoothstep(0.25, 1.0, length(p) + (noise(p * 1.8 + seed * 9.0 + TIME * 0.12) - 0.5) * 0.7);
	ALBEDO = tone * (w3_sky + w3_sun * 0.45);
	ALPHA = puff * thick * smoothstep(0.0, 0.12, age) * (1.0 - smoothstep(0.45, 1.0, age));
}
