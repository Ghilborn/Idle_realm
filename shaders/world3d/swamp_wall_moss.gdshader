shader_type spatial;
// AAA Feathered Hanging Swamp Cave Moss Tendrils Shader (S5-13, BogOasis3D, R4/v10).
// Smooth top-and-bottom organic tendril masking (ZERO rectangular card edges!), velvety olive-emerald sheen,
// gentle cave-draft sway, and responsive LightGrid glow from cyan/purple mushrooms & warm candle!
render_mode ambient_light_disabled, cull_disabled;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 moss_root : source_color = vec3(0.055, 0.115, 0.042);
uniform vec3 moss_mid : source_color = vec3(0.115, 0.225, 0.072);
uniform vec3 moss_tip : source_color = vec3(0.195, 0.325, 0.110);

const vec3 LUMA = vec3(0.30, 0.59, 0.11);

varying vec3 world_pos;
varying vec2 v_uv;
varying float v_seed;

float h21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.3);
	return fract(p.x * p.y);
}

float vn(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), u.x), mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), u.x), u.y);
}

void vertex() {
	v_uv = UV;
	v_seed = COLOR.r;
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float sway = sin(TIME * 0.85 + wp.x * 0.9 + wp.z * 0.7 + v_seed * 6.283) * 0.038 * v_uv.y * v_uv.y;
	VERTEX.x += sway;
	VERTEX.z += sway * 0.6;
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = v_uv;
	// Feathered multi-strand moss tendrils with organic irregular top root line AND ragged bottom tips (ZERO box edges!).
	float top_wob = 0.08 + 0.16 * vn(vec2(uv.x * 7.5 + v_seed * 13.1, 1.3));
	float side_fade = sin(clamp(uv.x, 0.0, 1.0) * 3.14159265);
	float strand_a = vn(vec2(uv.x * 13.0 + v_seed * 11.3, uv.y * 2.0));
	float strand_b = vn(vec2(uv.x * 28.0 - v_seed * 7.1, uv.y * 5.2 + strand_a * 0.8));
	float fine_strands = smoothstep(0.28, 0.68, strand_a * 0.55 + strand_b * 0.45);
	float length_reach = 0.22 + 0.74 * (strand_a * 0.65 + strand_b * 0.35) * pow(side_fade, 0.55);

	float top_mask = smoothstep(top_wob, top_wob + 0.14, uv.y);
	float bot_mask = smoothstep(length_reach, length_reach - 0.18, uv.y);
	float density = top_mask * bot_mask * (0.45 + 0.75 * fine_strands) * pow(side_fade, 0.35);
	if (density < 0.28) {
		discard;
	}

	float tip_t = clamp((uv.y - top_wob) / max(length_reach - top_wob, 0.15), 0.0, 1.0);
	vec3 alb = mix(moss_root, moss_mid, smoothstep(0.05, 0.65, strand_b * 0.55 + tip_t * 0.55));
	alb = mix(alb, moss_tip, smoothstep(0.50, 0.96, tip_t * 0.70 + strand_b * 0.45));

	vec2 g_uv = (world_pos.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * ge.x * ge.y;
	vec3 direct = (l0 * 0.88) / (1.0 + dot(l0, LUMA) * 0.48);
	vec3 amb = vec3(0.22, 0.27, 0.23) * (0.68 + 0.48 * (1.0 - tip_t * 0.35));

	ALBEDO = vec3(0.0);
	ROUGHNESS = 0.94;
	SPECULAR = 0.0;
	EMISSION = alb * (amb + direct * 0.85);
}

void light() {
	// Sealed mossy cavern.
}
