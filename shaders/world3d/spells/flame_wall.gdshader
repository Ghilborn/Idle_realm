shader_type spatial;
// Fire that stands on the ground (Flamestrike): rows across the view, one behind the other, and in each of them tongues that shoot up, wave
// about and tear off. UV: metres along the row, metres up; UV2: lower (-1) or taller (+1)
// than chance has it here, the row's dice.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled, skip_vertex_transform;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
#include "res://shaders/world3d/spells/lash.gdshaderinc"
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
varying vec2 at;
varying vec2 more;

void vertex() {
	at = VERTEX.xz;
	more = UV2;
	vec4 p = MODELVIEW_MATRIX * vec4(VERTEX, 1.0);
	p.y += UV.y - 0.10;
	p.z += 0.10;
	VERTEX = p.xyz;
	POSITION = PROJECTION_MATRIX * p;
}

float soft(vec2 uv) {
	return textureLod(flow, uv, 3.0).r - 0.5;
}

// Tongues side by side, `cell` wide.
float tongues(vec2 p, float t, float cell, float seed, float top) {
	float best = 0.0, c = floor(p.x / cell);
	for (float k = -1.0; k < 1.5; k += 1.0) {
		float i = c + k, d = dice(i + seed), d2 = dice(i + seed + 57.3);
		float v = p.y / (top * mix(0.45, 1.0, d) * (0.70 + 0.30 * sin(6.2832 * (t * mix(1.1, 1.9, d2) + d))));
		float cv = clamp(v, 0.0, 1.0);
		float x = (i + 0.25 + 0.5 * d2) * cell + cell * (0.30 * sin(v * 3.6 - t * 8.0 + d * 40.0) * v + (d2 - 0.5) * 0.7 * v * v);
		float wide = cell * mix(0.60, 0.95, d2) * sqrt(clamp(1.0 - v, 0.0, 1.0)) * (0.75 + 1.2 * cv * (1.0 - cv));
		best = max(best, clamp(1.0 - abs(p.x - x) / max(wide, 0.0001), 0.0, 1.0) * (1.0 - smoothstep(0.55, 1.0, v)) * (1.0 - 0.30 * v));
	}
	return best;
}

void fragment() {
	float r = length(at);
	float a = atan(at.x, at.y) - yaw;
	a -= 6.2831853 * floor(a / 6.2831853 + 0.5);
	float edge = soft(at * 0.21 + more.y);
	float t = age - when(a, r) - 0.02;
	// it stays within what the whip swept, with a torn edge
	float in_ = smoothstep(0.0, 0.10, arc * 0.5 - abs(a) + edge * 0.20) * smoothstep(0.55, 0.95, r + edge * 0.5) * (1.0 - smoothstep(reach * 0.97, reach * 1.04, r + edge * 0.7));
	float dies = smoothstep(0.55, 1.75, t + edge * 0.9);
	if (t < 0.0 || in_ <= 0.0 || dies >= 1.0) {
		discard;
	}
	vec2 p = vec2(UV.x + more.y * 17.0, UV.y - 0.10);
	if (w3_voxel > 0.0) {
		p = (floor(p / 0.07) + 0.5) * 0.07;
	}
	float s = more.y * 3.1 + age;
	// in places it burns high, in places low; it leaps up and sinks away
	float tall = 0.42 + 1.30 * smoothstep(-0.16, 0.30, soft(vec2(UV.x * 0.115 + more.y * 7.0, more.y * 3.0 + age * 0.05)));
	tall = mix(tall, more.x > 0.0 ? 1.35 : 0.26, abs(more.x)) * smoothstep(0.0, 0.14, t) * mix(1.0, 0.40, dies);
	if (p.y > 2.1 * tall) {
		discard;
	}
	float x = p.x + (soft(vec2(p.x * 0.22, p.y * -0.20 + s * 0.55)) * 0.46 + soft(vec2(p.x * 0.60 + 0.3, p.y * -0.40 + s)) * 0.18) * clamp(p.y * 1.2, 0.0, 1.0) * sqrt(min(tall, 1.0));
	float f = max(tongues(vec2(x, p.y), s, 0.50, 3.0, 1.95 * tall), 0.92 * tongues(vec2(x + 0.21, p.y), s * 1.2, 0.26, 11.0, 1.15 * tall));
	float streak = texture(flow, vec2(x * 0.55, p.y * -0.34 + s * 0.85)).b * 0.6 + texture(flow, vec2(x * 1.15 + 0.4, p.y * -0.62 + s * 1.35)).b * 0.4;
	float h = f * 1.20 - (1.0 - streak) * mix(0.46, 1.0, clamp(p.y / (1.2 * tall), 0.0, 1.0)) + 0.16 * (1.0 - smoothstep(0.0, 0.35 * tall, p.y));
	h -= 0.40 * smoothstep(0.02, 0.24, soft(vec2(UV.x * 0.34 + more.y * 5.0, more.y * 9.0)));  // here and there only embers are left
	h = clamp(h - dies * 0.50, 0.0, 1.0) * in_ * smoothstep(-0.06, 0.10, p.y + soft(vec2(p.x * 0.9, s * 0.3 + p.x * 0.13)) * 0.30);
	float cover = smoothstep(0.02, 0.16, h);
	ALBEDO = ramp(h * 0.90, low, mid, hot) * cover * 0.85;
	ALPHA = cover * mix(0.72, 0.60, h);
	PREMUL_ALPHA_FACTOR = 1.0;
}
