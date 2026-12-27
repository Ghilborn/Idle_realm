shader_type spatial;
// Pines (Conifer3D): flat branches with a picture of needles, a bark trunk. COLOR.rgb: how open the place in the crown is, COLOR.a: 0 = bark, 1 = needles. UV2.x: how far it swings.
render_mode ambient_light_disabled, cull_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_wind;
uniform sampler2D branch : source_color, repeat_disable, filter_linear_mipmap;
uniform vec3 dye = vec3(1.0);  // (the spruces of the mountains are darker and bluer)
uniform float own = 0.0;  // 1: `dye` alone, without the pines' own warm drift
varying vec3 at;
varying vec3 tint;
void vertex() {
	vec3 foot = MODEL_MATRIX[3].xyz;
	vec3 p = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float t = TIME * 1.1 - dot(foot.xz, w3_wind.xy) * 0.3;
	p.xz += w3_wind.xy * w3_wind.z * (0.010 * VERTEX.y * VERTEX.y * 0.35 + UV2.x * 0.05) * (0.6 + 0.4 * sin(t) + 0.2 * sin(t * 2.7 + VERTEX.x));
	p.y += sin(t * 1.9 + VERTEX.x * 3.0 + VERTEX.z * 2.0) * UV2.x * 0.03 * w3_wind.z;
	at = p;
	float dice = fract(sin(dot(foot.xz, vec2(12.98, 78.23))) * 43758.5);
	tint = mix(mix(vec3(0.92, 1.0, 0.95), vec3(1.12, 1.03, 0.80), dice), vec3(0.92 + 0.16 * dice), own) * dye;
	VERTEX = (inverse(MODEL_MATRIX) * vec4(p, 1.0)).xyz;
}
void fragment() {
	vec4 b = texture(branch, UV);
	vec3 alb = b.rgb * tint * vec3(2.3, 2.15, 1.7);
	if (COLOR.a > 0.5) {
		if (b.a < 0.42) {
			discard;
		}
	} else {
		float s = fract(sin(floor(UV.x * 9.0) * 12.9) * 437.5) * 0.4 + 0.3 * sin(UV.y * 40.0 + UV.x * 30.0) * 0.4;
		alb = vec3(0.090, 0.058, 0.038) * (0.8 + s);
	}
	vec3 nw = normalize((INV_VIEW_MATRIX * vec4(NORMAL, 0.0)).xyz);
	float open = COLOR.r;
	vec3 lit = w3_sky * (0.45 + 0.55 * max(nw.y, 0.0)) * open + w3_sun * 0.13 * open;
	lit += texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	ALBEDO = alb * mix(0.35, 1.0, open);
	ROUGHNESS = 0.85;
	EMISSION = alb * lit;
}
void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT) * 0.75 + 0.25, 0.0) * ATTENUATION * LIGHT_COLOR / PI;
}
