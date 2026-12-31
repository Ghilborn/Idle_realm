shader_type spatial;
// Where the whip of fire has passed: the ground is burnt, its cracks glow and go out.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
#include "res://shaders/world3d/spells/lash.gdshaderinc"
uniform sampler2D frost : filter_linear_mipmap, repeat_enable;
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
instance uniform float age = 0.0;
varying vec3 at;

void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float r = mix(0.55, reach * 1.04, UV.y);
	float a = (0.5 - UV.x) * arc * 1.06;
	float t = age - when(a, r);
	if (t < 0.0) {
		discard;
	}
	vec2 p = blocks(at.xz, 1.0);
	float n = texture(flow, p * 0.21).r;
	float n2 = texture(flow, p * 0.63 + 0.4).r;
	// ragged: strongest where the outer half of the whip went
	float band = smoothstep(0.10, 0.62, UV.y) * (1.0 - smoothstep(0.60, 0.98, UV.y + (n2 - 0.5) * 0.7 + (n - 0.5) * 0.5)) * smoothstep(0.0, 0.07, UV.x) * (1.0 - smoothstep(0.93, 1.0, UV.x));
	float burnt = smoothstep(0.32, 0.72, band * 0.75 + n * 0.42 + n2 * 0.12 - 0.10);
	float fades = 1.0 - smoothstep(1.7, 2.7, t);
	float crack = texture(frost, p * 0.34).r;
	float heat = exp(-t * 2.2) * (0.35 + 0.65 * crack) + smoothstep(0.25, 0.8, crack) * exp(-t * 0.75) * 1.1 * smoothstep(0.45, 0.62, n2 + 0.08 * sin(t * 5.0 + n * 20.0));
	heat *= burnt;
	float flash = exp(-t * 9.0) * band;
	ALBEDO = ramp(clamp(heat, 0.0, 1.0), mix(low, mid, 0.75), mid, hot) * heat * smoothstep(0.04, 0.30, heat) * 0.95 + mix(low, mid, 0.6) * flash * 0.55;
	ALPHA = burnt * fades * 0.72;
	PREMUL_ALPHA_FACTOR = 1.0;
}
