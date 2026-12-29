shader_type spatial;
// Dark Dried-Blood Crimson Corruption Stain & Creeping Tendrils over Desert Sand (S5-14, BogOasis3D, v5).
// Matched to reference art: deep matte wine-crimson / dried-blood corruption staining the sand
// around shadowed rock alcoves, twisted dead roots, and crimson crystal clusters — ZERO burning or flames!
render_mode ambient_light_disabled, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 stain_dark : source_color = vec3(0.15, 0.014, 0.022);
uniform vec3 stain_mid : source_color = vec3(0.38, 0.042, 0.048);
uniform vec3 vein_tint : source_color = vec3(0.52, 0.055, 0.065);

varying vec3 world_pos;

const mat2 ROT = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));

float snoise(vec2 p) {
	float v = sin(p.x * 1.13 + sin(p.y * 0.91 + 0.6)) * 0.36;
	v += cos(p.y * 1.27 - sin(p.x * 1.07 - 1.1)) * 0.32;
	vec2 q = ROT * p * 2.03 + vec2(2.4, -1.7);
	v += sin(q.x * 1.19 + cos(q.y * 1.31)) * 0.20;
	vec2 r = ROT * q * 1.97 + vec2(-3.2, 4.1);
	v += cos(r.x * 1.11 - sin(r.y * 1.23)) * 0.12;
	return v * 0.5 + 0.5;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	if (r > 1.0) {
		discard;
	}

	float n1 = snoise(world_pos.xz * 1.35 + vec2(2.7, 5.1));
	float n2 = snoise(world_pos.xz * 3.8 - vec2(4.1, 1.9));
	float n3 = snoise(world_pos.xz * 8.6 + vec2(1.3, 8.2));
	// Organic creeping root-vein filaments radiating outward through the desert sand!
	float vein = pow(max(1.0 - abs(n2 * 2.0 - 1.0), 0.0001), 3.0);

	float edge = r + (n1 - 0.5) * 0.48 + (n2 - 0.5) * 0.22 - vein * 0.16;
	float stain = 1.0 - smoothstep(0.14, 0.92, edge);
	if (stain < 0.015) {
		discard;
	}

	float core = smoothstep(0.24, 0.78, stain);
	vec3 alb = mix(stain_mid * (0.72 + 0.48 * n2), stain_dark * (0.68 + 0.60 * n3), core);
	alb = mix(alb, vein_tint, vein * 0.42 * smoothstep(0.10, 0.65, stain));

	// Grounded under desert canyon light + subtle crystal LightGrid bounce (rich dried-blood crimson, zero neon!).
	vec2 g_uv = (world_pos.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	float in_g = step(0.0, g_uv.x) * step(g_uv.x, 1.0) * step(0.0, g_uv.y) * step(g_uv.y, 1.0);
	vec3 lamp = texture(w3_grid, clamp(g_uv, vec2(0.0), vec2(1.0))).rgb * w3_grid_rect.w * in_g;
	vec3 lit = vec3(0.48, 0.36, 0.32) + w3_sun * 0.55 + lamp * 0.16;

	ALBEDO = vec3(0.0);
	EMISSION = alb * lit;
	ALPHA = clamp(stain * (0.86 + 0.14 * n2) + vein * stain * 0.24, 0.0, 0.94);
	ROUGHNESS = 0.85;
}

void light() {
}
