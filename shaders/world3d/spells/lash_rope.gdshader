shader_type spatial;
// The whip itself: a rope of white fire from the hand to its tip, which lags behind, with flames that trail off it.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
#include "res://shaders/world3d/spells/lash.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
instance uniform vec3 hand = vec3(0.0, 1.1, 0.0);
varying float past;

vec3 rope(float u) {
	float out_ = 1.0 - pow(1.0 - clamp(age / (wake + 0.07), 0.0, 1.0), 2.0);
	float r = u * reach * out_;
	float a = where_at(age - lag * u * u);
	float t = max(age - wake - sweep - lag * 0.7, 0.0);
	a -= t * 2.2 * u;  // it runs on a little when the swing is over
	float curl = (1.0 - smoothstep(0.0, wake + 0.08, age)) * u;
	vec3 p = vec3(sin(yaw + a), 0.0, cos(yaw + a)) * r;
	p.y = mix(hand.y, 0.62, smoothstep(0.0, 0.8, u)) + 0.20 * sin(u * 9.0 - age * 26.0) * u + curl * 1.5 * sin(u * 3.0);
	p += vec3(cos(yaw + a), 0.0, -sin(yaw + a)) * 0.16 * sin(u * 13.0 - age * 34.0) * u;
	return mix(hand, p, smoothstep(0.0, 0.22, u));
}

void vertex() {
	float u = UV.x;
	past = max(age - wake - sweep - lag, 0.0) / 0.22;
	vec4 p = VIEW_MATRIX * MODEL_MATRIX * vec4(rope(u), 1.0);
	vec3 way = (VIEW_MATRIX * MODEL_MATRIX * vec4(rope(min(u + 0.02, 1.0)) - rope(max(u - 0.02, 0.0)), 0.0)).xyz;
	vec2 side = normalize(vec2(-way.y, way.x) + vec2(0.00001, 0.0));
	float w = mix(0.10, 0.60, smoothstep(0.0, 0.40, u)) * (1.0 - 0.72 * smoothstep(0.62, 1.0, u));
	p.xy += side * (UV.y - 0.5) * 2.0 * w;
	p.z += 0.25;
	VERTEX = p.xyz;
	POSITION = PROJECTION_MATRIX * p;
}

void fragment() {
	float u = UV.x, x = UV.y * 2.0 - 1.0;
	if (w3_voxel > 0.0) {
		u = (floor(u * 60.0) + 0.5) / 60.0;
		x = (floor(x * 5.0) + 0.5) / 5.0;
	}
	float n = texture(flow, vec2(x * 0.22 + 0.3, u * 1.9 - age * 3.4)).b;
	float n2 = texture(flow, vec2(x * 0.45 - 0.2, u * 4.2 - age * 5.2)).b;
	float d = abs(x + (n - 0.5) * 0.35);
	float heart = exp(-d * d * 26.0);
	float body = clamp(1.0 - d * 1.05 + (n - 0.5) * 0.9 + (n2 - 0.5) * 0.7, 0.0, 1.0) * (1.0 - smoothstep(0.75, 1.0, abs(x)));
	float ends = smoothstep(0.0, 0.05, u) * (1.0 - smoothstep(0.94, 1.0, u));
	float h = clamp(max(heart * 1.1, body * 0.78) - past * (0.75 + 0.7 * n), 0.0, 1.0) * ends * smoothstep(0.0, 0.05, age);
	float cover = smoothstep(0.05, 0.30, h);
	ALBEDO = ramp(h, low, mid, hot) * cover * 1.45;
	ALPHA = cover * 0.75;
	PREMUL_ALPHA_FACTOR = 1.0;
}
