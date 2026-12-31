shader_type spatial;
// What a stroke of lightning leaves on the ground: a burnt star whose cracks glow and go out.
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;
#include "res://shaders/world3d/spells/kit.gdshaderinc"
uniform sampler2D frost : filter_linear_mipmap, repeat_enable;
uniform sampler2D flow : filter_linear_mipmap, repeat_enable;
uniform vec3 hot : source_color;
uniform vec3 mid : source_color;
uniform vec3 low : source_color;
uniform float born = 0.2;
uniform float stays = 1.6;
uniform float turn = 0.0;
instance uniform float age = 0.0;

void fragment() {
	float t = age - born;
	if (t < 0.0) {
		discard;
	}
	vec2 p = blocks((UV * 2.0 - 1.0) * 2.3, 1.0);
	float r = length(p), a = atan(p.y, p.x) + turn;
	float n = texture(flow, p * 0.23 + turn).r;
	// rays, each of its own length
	float rays = texture(flow, vec2(a / 6.2831853 * 2.0, 0.37 + r * 0.05)).r;
	float fine = texture(flow, vec2(a / 6.2831853 * 6.0 + n * 0.15, 0.11 + r * 0.10)).r;
	float far = 0.45 + 1.9 * pow(clamp(rays * 0.65 + fine * 0.45, 0.0, 1.0), 2.2);
	far *= 1.0 - exp(-t * 26.0);
	float burnt = 1.0 - smoothstep(far * 0.12, far, r + (n - 0.5) * 0.35);
	float crack = texture(frost, p * 0.42 + turn).r;
	float heat = clamp(burnt * (exp(-t * 5.5) * 0.8 + smoothstep(0.35, 0.85, crack) * exp(-t * 1.9) * 1.0), 0.0, 1.0);
	float flash = exp(-t * 9.0) * exp(-r * r * 1.1);
	float ring = exp(-pow((r - 2.2 * (1.0 - exp(-t * 7.0))) / 0.16, 2.0)) * exp(-t * 6.0);
	float fades = 1.0 - smoothstep(stays, stays + 0.8, t);
	ALBEDO = ramp(heat, mid * 0.55, mid, hot) * heat * smoothstep(0.05, 0.35, heat) * burnt * 1.2 + mix(mid, hot, 0.4) * (flash * 2.0 + ring * 0.55) * smoothstep(2.3, 1.9, r);
	ALPHA = burnt * 0.52 * fades;
	PREMUL_ALPHA_FACTOR = 1.0;
}
