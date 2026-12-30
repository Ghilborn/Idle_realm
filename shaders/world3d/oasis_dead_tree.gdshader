shader_type spatial;
// Corrupted Oasis Gnarled Desert Dead-Tree Bark Shader (S5-14, v22 pass 4).
// Uses Idle Realm's real high-resolution sculpted bark textures (tr_bark.png + tr_bark_nrm.png)
// tinted to weathered sun-bleached charcoal-walnut desert driftwood with deep fissured relief,
// warm sunlit highlights, dusty desert bounce GI, and crimson root-base corruption!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D bark_col : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D bark_nrm : repeat_enable, filter_linear_mipmap_anisotropic;

uniform vec3 wood_tint : source_color = vec3(0.46, 0.36, 0.27);
uniform vec3 root_stain : source_color = vec3(0.18, 0.045, 0.042);
uniform vec3 ambient_col = vec3(0.24, 0.155, 0.105);
uniform float sun_strength = 1.15;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 LUMA = vec3(0.30, 0.59, 0.11);

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec3 world_tan;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 up_ref = abs(world_nrm.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
	world_tan = normalize(cross(up_ref, world_nrm));
}

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(world_nrm);
	vec3 wt = normalize(world_tan);
	vec3 wb = normalize(cross(wn, wt));

	vec2 buv = vec2(UV.x * 2.0, UV.y * 0.72);
	vec3 bc = texture(bark_col, buv).rgb;
	vec3 bn_tex = texture(bark_nrm, buv).xyz * 2.0 - 1.0;
	vec3 bn = normalize(wn + wt * bn_tex.x * 0.72 + wb * bn_tex.y * 0.72);

	// Weathered sun-bleached grey-walnut desert bark with deep dark crevices!
	float b_lum = dot(bc, LUMA);
	vec3 weathered = mix(vec3(b_lum), bc, 0.45) * wood_tint * 2.05;
	// Subtle dry wind-blown desert dust catching on upward-facing gnarls
	float dust = smoothstep(0.42, 0.86, bn.y) * 0.28;
	vec3 alb = mix(weathered, vec3(0.56, 0.42, 0.29), dust);
	// Dark dried-crimson corruption wicking up the lowest root crown near the ground!
	float root_h = 1.0 - smoothstep(0.32, 0.92, at.y);
	alb = mix(alb, root_stain * (0.65 + 0.70 * b_lum), root_h * 0.58);

	vec2 g_uv = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 direct = (l0 * (0.45 + 0.55 * max(bn.y, 0.0))) / (1.0 + dot(l0, LUMA) * 0.58);

	float key = clamp(dot(bn, normalize(vec3(-0.30, 0.85, -0.35))) * 0.65 + 0.46, 0.24, 1.18);
	float rim = pow(1.0 - clamp(dot(bn, TO_CAMERA), 0.0, 1.0), 2.8) * 0.30;

	ALBEDO = alb;
	ROUGHNESS = 0.88;
	SPECULAR = 0.08;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = alb * (ambient_col * (key + rim) + direct * 0.42);
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT) * 0.84 + 0.16, 0.0, 1.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_strength / PI;
}
