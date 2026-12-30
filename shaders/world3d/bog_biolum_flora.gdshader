shader_type spatial;
// Bioluminescent Swamp Cave Wall Flora Shader (S5-13, BogOasis3D, v3).
// Reuses existing approved high-res plant/flower-bed/agave meshes along the mossy cave walls,
// shading bases in dark wet mossy emerald while petals, fronds, and tips emit luminous
// pulsing cyan-teal & electric seafoam bioluminescence (matching swamp_bright.png / swamp_wide.jpg!).
render_mode ambient_light_disabled, cull_disabled;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D col_tex : source_color, filter_linear_mipmap_anisotropic;
uniform bool use_tex = false;
uniform vec3 base_tint : source_color = vec3(0.04, 0.14, 0.08);
uniform vec3 glow_col_a : source_color = vec3(0.06, 0.88, 0.96);   // electric cyan-teal bioluminescence
uniform vec3 glow_col_b : source_color = vec3(0.20, 0.98, 0.48);   // toxic emerald-seafoam bioluminescence
uniform float glow_power = 1.25;
uniform float alpha_cut = 0.35;

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec3 local_pos;
varying float v_seed;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	local_pos = VERTEX;
	v_seed = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec3 tex_c = vec3(1.0);
	if (use_tex) {
		vec4 s = texture(col_tex, UV);
		if (s.a < alpha_cut) {
			discard;
		}
		tex_c = s.rgb;
	}

	float luma = dot(tex_c, vec3(0.30, 0.59, 0.11));
	// Deep shadowed wet forest-emerald base; lush glowing cyan-teal & electric seafoam bioluminescent frond tips & buds!
	float h_tip = smoothstep(0.18, 0.72, local_pos.y);
	float rad_tip = smoothstep(0.24, 0.68, length(local_pos.xz));
	float bloom_sel = use_tex ? smoothstep(0.22, 0.72, luma) : 0.75;
	float glow_mask = clamp(max(h_tip * 0.92, rad_tip * 0.76) * (0.35 + 0.85 * bloom_sel), 0.0, 1.0);

	float pulse = 0.76 + 0.24 * sin(TIME * 1.9 + world_pos.x * 0.8 + world_pos.z * 0.7 + v_seed * 6.283);
	vec3 g_hue = mix(glow_col_a, glow_col_b, clamp(0.5 + 0.5 * sin(v_seed * 17.3 + world_pos.x * 0.6), 0.0, 1.0));

	vec2 g_uv = (world_pos.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w;

	vec3 alb = base_tint * (0.45 + 0.95 * tex_c);
	vec3 lit = vec3(0.025, 0.070, 0.095) + l0 * 0.55;
	vec3 biolum = g_hue * pow(max(glow_mask, 0.0001), 1.65) * glow_power * pulse;

	ALBEDO = alb;
	ROUGHNESS = 0.72;
	SPECULAR = 0.0;
	EMISSION = alb * lit + biolum;
}

void light() {
}
