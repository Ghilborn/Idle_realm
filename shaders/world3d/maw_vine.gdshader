shader_type spatial;
// The purple roots of the Sunken Maw (Maw3D): ribbed bark, a wet shine, a pulse of light in the furrows.
render_mode ambient_light_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
#include "res://shaders/world3d/ground_lies.gdshaderinc"
uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
varying vec3 at_;
varying float night;

void vertex() {
	at_ = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec3 g = texture(grain, UV * vec2(0.9, 0.42)).xyz;
	vec3 g2 = texture(grain, UV * vec2(2.0, 1.7)).xyz;
	float turn = UV.x * 31.416 + UV.y * 3.0 + g.z * 9.0 + g2.z * 4.0;
	float rib = 0.5 + 0.5 * sin(turn);
	vec3 n = normalize(NORMAL + TANGENT * (g.x - 0.5 + 0.42 * cos(turn) + (g2.x - 0.5) * 0.6) + BINORMAL * (g.y + g2.y - 1.0) * 0.8);
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	vec3 alb = mix(vec3(0.030, 0.012, 0.042), vec3(0.115, 0.045, 0.140), rib * 0.6 + g.z * 0.4) * (0.55 + 0.9 * g2.z);
	float dim = night_of(w3_sun);
	vec3 lit = night_grey(w3_sky, dim) * (1.0 + 0.5 * wn.y) * (0.55 + 0.45 * rib);
	vec3 lamp = texture(w3_grid, (at_.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w * (1.0 - 0.75 * smoothstep(0.38, 0.52, w3_sky.g));
	alb = moon_grey(alb, lit, lamp, dim);
	night = dim;
	NORMAL = n;
	ALBEDO = alb;
	ROUGHNESS = 0.38;
	SPECULAR = 0.5;
	float beat = pow(0.5 + 0.5 * sin(UV.y * 1.6 - TIME * 1.5), 6.0);
	EMISSION = alb * (lit + lamp) + vec3(0.62, 0.10, 0.95) * pow(1.0 - rib, 3.0) * (0.02 + 0.16 * beat);
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * night_grey(LIGHT_COLOR, night) * ATTENUATION / PI;
}
