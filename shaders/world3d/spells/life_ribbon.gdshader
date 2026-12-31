shader_type spatial;
// Heal and Cure: streams of light that wind up round the caster like comets. Each has a bright head and thins out to nothing behind it, so none
// of them ends anywhere. UV.x: from its tail to its head, UV.y: across, COLOR.r: which, COLOR.g: how thick.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
uniform float dark = 0.0;  // how much it covers what is behind it (against bright stone)
instance uniform float age = 0.0;
varying float live;
varying float back;

const float TAIL = 0.80;

vec3 at(float p, float k, float d) {
	float a = (k + p * mix(1.35, 1.95, d)) * 6.2831853 + age * 0.9;
	float r = mix(0.30, 0.74, pow(sin(clamp(p * 0.86 + 0.08, 0.0, 1.0) * 3.14159), 0.8)) + mix(-0.10, 0.12, fract(d * 5.3)) + 0.05 * sin(p * 9.0 + d * 20.0 + age * 2.0);
	return vec3(cos(a) * r, 0.05 + p * 2.05 + 0.04 * sin(p * 12.0 + d * 30.0), sin(a) * r);
}

void vertex() {
	float k = COLOR.r, d = fract(k * 7.31 + 0.13), s = UV.x;
	float head = (age - 0.02 - d * 0.22) * (1.30 + 0.25 * d);
	float p = head - (1.0 - s) * TAIL;
	vec4 q = VIEW_MATRIX * MODEL_MATRIX * vec4(at(p, k, d), 1.0);
	vec3 way = (VIEW_MATRIX * MODEL_MATRIX * vec4(at(p + 0.01, k, d) - at(p - 0.01, k, d), 0.0)).xyz;
	vec2 side = normalize(vec2(-way.y, way.x) + vec2(0.00001, 0.0));
	float w = COLOR.g * pow(s, 0.75) * pow(1.0 - smoothstep(0.80, 1.0, s), 0.7) + 0.004;
	live = smoothstep(0.0, 0.12, p) * (1.0 - smoothstep(0.98, 1.14, p)) * s * mix(0.40, 1.0, smoothstep(0.08, 0.16, COLOR.g));
	back = smoothstep(-0.6, 0.6, -normalize(way).x);  // where it runs behind him
	q.xy += side * (UV.y - 0.5) * 2.0 * w;
	VERTEX = q.xyz;
	POSITION = PROJECTION_MATRIX * q;
}

void fragment() {
	float x = UV.y * 2.0 - 1.0, s = UV.x;
	if (w3_voxel > 0.0) {
		x = (floor((x * 0.5 + 0.5) * 7.0) + 0.5) / 3.5 - 1.0;
		s = (floor(s * 60.0) + 0.5) / 60.0;
	}
	float silk = texture(flow, vec2(x * 0.30 + 0.2, s * 1.6 - age * 1.1)).b;
	float core = exp(-pow((x + (silk - 0.5) * 0.45) * 7.5, 2.0)) * (0.45 + 0.9 * silk);
	float veil = exp(-x * x * 3.2) * (1.0 - smoothstep(0.75, 1.0, abs(x))) * (0.35 + 1.0 * smoothstep(0.30, 0.80, silk));
	float bright = live * mix(1.0, 0.38, back) * (1.0 + 1.5 * exp(-pow((1.0 - s) / 0.10, 2.0)));
	vec3 col = mix(mid, hot, 0.72) * core * 1.55 + mix(low, mid, 0.75) * veil * 1.75;
	ALBEDO = col * bright;
	ALPHA = clamp((core * 0.6 + veil * mix(0.30, 0.95, dark)) * live, 0.0, 0.95);
	PREMUL_ALPHA_FACTOR = 1.0;
}
