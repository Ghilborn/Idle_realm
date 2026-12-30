shader_type spatial;
// Underground atmospheric particles (BogOasis3D, S5-13 & S5-14):
// mode = 0: Swamp Cave dripping green slime droplets & slow floating bioluminescent bog spores.
// mode = 1: Corrupted Oasis falling desert ceiling sand motes & pulsing crimson/violet corruption embers.
// 1 MultiMesh draw call per room; render_priority = -1 so particles respect FrontLayer transparency cleanly.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform float mode = 0.0;
uniform vec3 color_a : source_color = vec3(0.24, 0.98, 0.36);
uniform vec3 color_b : source_color = vec3(0.74, 1.0, 0.32);
uniform vec3 area_span = vec3(10.0, 2.4, 10.0);

varying vec3 v_col;
varying float v_alpha;
varying float v_streak;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;  // x,z = area pos [0..1], y = phase [0..1], w = type/size seed [0..1]
	vec3 pos = vec3(0.0);
	float sz = 0.032;
	v_streak = 1.0;

	if (mode < 0.5) {
		// Swamp Cave: 45% vertical dripping green slime drops from overhanging cave rims, 55% drifting glowing bog spores.
		bool is_drip = r.w < 0.45;
		if (is_drip) {
			float cycle = 1.15 + 0.85 * r.w;
			float u = fract(TIME / cycle + r.y);
			float y_fall = 1.85 - u * u * 1.82;  // accelerates under gravity!
			pos = vec3((r.x - 0.5) * area_span.x, max(y_fall, 0.04), (r.z - 0.5) * area_span.z);
			sz = 0.022 + 0.018 * r.w;
			v_streak = 2.8 + 4.5 * u;
			v_col = mix(color_a, color_b, 0.45);
			v_alpha = smoothstep(0.0, 0.08, u) * (1.0 - smoothstep(0.82, 1.0, u)) * 0.78;
		} else {
			float t = TIME * (0.45 + 0.40 * r.w) + r.y * 6.28318;
			float px = (r.x - 0.5) * area_span.x + sin(t * 0.9 + r.z * 9.0) * 0.45;
			float pz = (r.z - 0.5) * area_span.z + cos(t * 0.8 + r.x * 7.0) * 0.45;
			float py = 0.25 + fract(r.y + TIME * 0.07 * (0.5 + r.w)) * 1.65;
			pos = vec3(px, py, pz);
			sz = 0.024 + 0.032 * r.w;
			v_streak = 1.0;
			float pulse = 0.45 + 0.55 * sin(TIME * (2.2 + 2.5 * r.w) + r.y * 31.4);
			v_col = mix(color_a, color_b, fract(r.x * 3.7));
			v_alpha = smoothstep(0.25, 0.65, py) * smoothstep(1.90, 1.35, py) * pulse * 0.82;
		}
	} else {
		// Corrupted Oasis: 40% falling fine desert sand shafts from ceiling cracks, 60% rising pulsing red/violet shards/embers.
		bool is_sand = r.w < 0.40;
		if (is_sand) {
			float u = fract(TIME * (0.34 + 0.22 * r.w) + r.y);
			float px = (r.x - 0.5) * area_span.x + sin(TIME * 0.7 + r.y * 12.0) * 0.14;
			float pz = (r.z - 0.5) * area_span.z;
			float py = 2.35 - u * 2.32;
			pos = vec3(px, py, pz);
			sz = 0.018 + 0.014 * r.w;
			v_streak = 3.2;
			v_col = vec3(0.92, 0.74, 0.46);
			v_alpha = smoothstep(0.0, 0.15, u) * (1.0 - smoothstep(0.80, 1.0, u)) * 0.48;
		} else {
			float u = fract(TIME * (0.20 + 0.24 * r.w) + r.y);
			float ang = TIME * 0.8 + r.y * 6.28318;
			float px = (r.x - 0.5) * area_span.x + cos(ang) * 0.35;
			float pz = (r.z - 0.5) * area_span.z + sin(ang) * 0.35;
			float py = 0.18 + u * 1.95;
			pos = vec3(px, py, pz);
			sz = 0.028 + 0.036 * r.w;
			v_streak = 1.45;
			float pulse = 0.50 + 0.50 * sin(TIME * 3.1 + r.y * 23.0);
			v_col = mix(color_a, color_b, step(0.68, r.w));
			v_alpha = smoothstep(0.0, 0.16, u) * (1.0 - smoothstep(0.68, 1.0, u)) * pulse * 0.92;
		}
	}

	vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(pos, 1.0);
	vp.x += VERTEX.x * sz;
	vp.y += VERTEX.y * sz * v_streak;
	POSITION = PROJECTION_MATRIX * vp;
	VERTEX = vp.xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float core = exp(-r * r * 5.8) * (1.0 - smoothstep(0.65, 1.0, r));
	ALBEDO = v_col * core * v_alpha * 1.55;
}
