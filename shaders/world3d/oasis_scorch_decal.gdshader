shader_type spatial;
// Realistic Charred Soot & Grey Ash Scorch Decal over Sunlit Desert Sand Dunes (S5-14, BogOasis3D, v3).
// Blends organically onto real Ground3D desert sand dunes ONLY right beneath active brush/timber fires
// and erupting obsidian crystal rifts: darkened charcoal soot + dusty ash ring + tiny pinpoint
// smoldering embers at the hot fire heart (ZERO fake neon lava cracks!).
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 soot_color : source_color = vec3(0.032, 0.026, 0.024);
uniform vec3 ash_color : source_color = vec3(0.16, 0.14, 0.13);
uniform vec3 ember_color : source_color = vec3(1.0, 0.36, 0.06);
uniform float ember_strength = 0.85;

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

	float n1 = snoise(world_pos.xz * 1.45 + vec2(2.7, 5.1));
	float n2 = snoise(world_pos.xz * 4.2 - vec2(4.1, 1.9));
	float n3 = snoise(world_pos.xz * 9.5 + vec2(1.3, 8.2));

	float edge = r + (n1 - 0.5) * 0.42 + (n2 - 0.5) * 0.18;
	float scorch = 1.0 - smoothstep(0.18, 0.94, edge);
	if (scorch < 0.015) {
		discard;
	}

	// Outer dusty grey ash rim -> deep charred charcoal soot center!
	float char_core = smoothstep(0.28, 0.72, scorch);
	vec3 col = mix(ash_color * (0.75 + 0.50 * n2), soot_color * (0.65 + 0.70 * n3), char_core);

	// Tiny subtle glowing charcoal ember specks ONLY right in the hottest core beneath active flames!
	float coal_hot = smoothstep(0.62, 0.92, scorch) * smoothstep(0.74, 0.94, n3) * smoothstep(0.45, 0.82, n2);
	float pulse = 0.62 + 0.38 * sin(TIME * 2.8 + world_pos.x * 3.1 + world_pos.z * 2.7);
	col += ember_color * coal_hot * pulse * ember_strength * 1.45;

	ALBEDO = col;
	ALPHA = clamp(scorch * (0.74 + 0.22 * n2), 0.0, 0.88);
}
