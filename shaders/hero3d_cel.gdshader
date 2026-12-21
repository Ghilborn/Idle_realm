shader_type spatial;
render_mode unshaded, cull_back;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform vec3 light_dir = vec3(-0.62, 0.68, 0.39); // upper-left isometric key light
uniform vec3 light_color : source_color = vec3(1.0, 0.96, 0.88);
uniform vec3 shadow_color : source_color = vec3(0.46, 0.50, 0.62);
uniform vec3 rim_color : source_color = vec3(0.95, 0.95, 1.0);
uniform float hue_shift = 0.0;
uniform float sat_boost = 1.0;
uniform float tier_tint_mix = 0.0;
uniform vec3 tier_tint : source_color = vec3(1.0, 1.0, 1.0);
uniform float dither_strength = 0.08;

varying vec3 v_world_normal;

vec3 rotate_hue(vec3 col, float angle) {
	const vec3 k = vec3(0.577350269);
	float cos_a = cos(angle);
	return col * cos_a + cross(k, col) * sin(angle) + k * dot(k, col) * (1.0 - cos_a);
}

float bayer4x4(vec2 frag_coord) {
	int x = int(mod(frag_coord.x, 4.0));
	int y = int(mod(frag_coord.y, 4.0));
	int idx = x + y * 4;
	if (idx == 0) return 0.0 / 16.0;
	if (idx == 1) return 8.0 / 16.0;
	if (idx == 2) return 2.0 / 16.0;
	if (idx == 3) return 10.0 / 16.0;
	if (idx == 4) return 12.0 / 16.0;
	if (idx == 5) return 4.0 / 16.0;
	if (idx == 6) return 14.0 / 16.0;
	if (idx == 7) return 6.0 / 16.0;
	if (idx == 8) return 3.0 / 16.0;
	if (idx == 9) return 11.0 / 16.0;
	if (idx == 10) return 1.0 / 16.0;
	if (idx == 11) return 9.0 / 16.0;
	if (idx == 12) return 15.0 / 16.0;
	if (idx == 13) return 7.0 / 16.0;
	if (idx == 14) return 13.0 / 16.0;
	return 5.0 / 16.0;
}

void vertex() {
	v_world_normal = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec4 tex = texture(albedo_tex, UV);
	if (tex.a < 0.5) {
		discard;
	}

	vec3 base_col = tex.rgb;
	if (abs(hue_shift) > 0.001) {
		base_col = rotate_hue(base_col, hue_shift);
	}
	if (abs(sat_boost - 1.0) > 0.001) {
		float luma = dot(base_col, vec3(0.299, 0.587, 0.114));
		base_col = mix(vec3(luma), base_col, sat_boost);
	}
	if (tier_tint_mix > 0.001) {
		base_col = mix(base_col, base_col * tier_tint, tier_tint_mix);
	}

	vec3 n = normalize(v_world_normal);
	float ndl = clamp(dot(n, normalize(light_dir)), 0.0, 1.0);
	float lit = ndl + (bayer4x4(FRAGCOORD.xy) - 0.5) * dither_strength;

	vec3 light = (lit > 0.62) ? light_color
		: (lit > 0.26) ? mix(shadow_color, light_color, 0.58)
		: shadow_color;

	// Subtle rim light using view-space normal
	vec3 vn = normalize(NORMAL);
	float rim = step(0.72, 1.0 - max(vn.z, 0.0)) * smoothstep(0.1, 0.5, ndl + 0.3);

	ALBEDO = base_col * light + rim_color * rim * 0.25;
}
