shader_type spatial;
// The burnt land round the Sunken Maw: laid over the sand, black at the pit, ragged where it ends, and the light of the pit on it by night.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D noise : repeat_enable, filter_linear_mipmap;
#include "res://shaders/world3d/maw_hole.gdshaderinc"
uniform float reach = 24.0;
varying vec3 at_;

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 d = at_.xz - maw.xz;
	float from_lip = length(d) - mouth_at(atan(d.y, d.x));
	if (from_lip < -0.07) {
		discard;
	}
	float r = length(d) / reach;
	float n = texture(noise, at_.xz * 0.021).r * 0.55 + texture(noise, at_.xz * 0.083).r * 0.30 + texture(noise, at_.xz * 0.31).r * 0.15;
	float burnt = smoothstep(0.06, -0.20, r - 0.44 - n * 0.75 + 0.05);
	float crack = 1.0 - smoothstep(0.0, 0.022, abs(texture(noise, at_.xz * 0.11 + 0.3).r - 0.5));
	vec3 c = vec3(0.014, 0.011, 0.011) * (0.55 + 0.9 * n) * (1.0 - 0.6 * crack);
	vec3 lamp = texture(w3_grid, (at_.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	ALBEDO = c * (w3_sky * 1.2 + w3_sun * 0.55 + lamp);
	ALPHA = burnt * (0.90 + 0.08 * crack) * (1.0 - smoothstep(0.86, 1.0, r));
}
