shader_type spatial;
// Velocity-stretched embers, magic sparks, and 3-tier AAA impact burst particles (CombatFx, S5-22, v8).
// One MultiMeshInstance3D (1 draw call). INSTANCE_CUSTOM = (phase, angle, speed/radius, size/seed).
// mode = 0: helical trailing embers behind moving projectile.
// mode = 1: 3-tier explosive starburst:
//   - fast needles (r.w < 0.28): blazing supersonic spark needles flashing outward (0..0.22s)
//   - floating cinders (0.28..0.60): glowing ember flakes drifting & swirling upward in the smoke plume (0.10..1.05s)
//   - heavy sparks (r.w >= 0.60): bright molten droplets arcing with gravity & bouncing off cobblestones!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.80);
uniform vec3 mid_color : source_color = vec3(1.0, 0.50, 0.08);
uniform vec3 edge_color : source_color = vec3(0.78, 0.12, 0.02);

instance uniform float power = 1.0;
instance uniform float age = 0.0;
instance uniform float burst_age = 0.0;
instance uniform float mode = 0.0;        // 0 = flight trail embers, 1 = impact burst sparks
instance uniform float spread = 1.0;      // spatial scale in world units

varying float v_heat;
varying float v_alpha;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;  // x: phase [0..1], y: angle [0..1], z: speed [0..1], w: size/tier [0..1]
	float ang = r.y * 6.2831853;
	float spd = 0.45 + 0.85 * r.z;
	float sz = (0.018 + 0.030 * r.w) * mix(1.0, 1.18, mode);
	vec3 pos = vec3(0.0);
	vec3 vel = vec3(0.0, 1.0, 0.0);
	float life_u = 0.0;
	float stretch_cap = 5.0;

	if (mode < 0.5) {
		// Helical wake trailing along local +Z (bolt travels along local -Z).
		life_u = fract(age * (1.35 + 0.95 * r.z) + r.x);
		float dist = life_u * 2.55 * spread * spd;
		float rad = (0.09 + life_u * 0.44 * (0.55 + 0.75 * r.w)) * spread;
		float swirl = ang + life_u * (4.2 + 3.0 * r.w) * (r.w > 0.5 ? 1.0 : -1.0);
		float rise = life_u * life_u * 0.52 * spread;
		pos = vec3(cos(swirl) * rad, sin(swirl) * rad * 0.82 + rise, dist);
		vel = vec3(-sin(swirl) * 0.55, cos(swirl) * 0.45 + 0.65 * life_u, 2.35 * spd);
		float twinkle = 0.65 + 0.35 * sin(age * 28.0 + r.x * 62.8);
		v_alpha = smoothstep(0.0, 0.08, life_u) * (1.0 - smoothstep(0.45, 1.0, life_u)) * twinkle;
		v_heat = clamp(1.0 - life_u * 1.15 + r.w * 0.22, 0.0, 1.0);
	} else {
		bool fast_ray = r.w < 0.28;
		bool cinder = r.w >= 0.28 && r.w < 0.60;
		float t = burst_age;
		if (fast_ray) {
			float dur = 0.14 + 0.14 * r.x;
			life_u = clamp(t / dur, 0.0, 1.0);
			float elev = -0.15 + 0.95 * fract(r.w * 11.7 + r.x * 5.3);
			vec3 dir = normalize(vec3(cos(ang), elev, sin(ang)));
			float v0 = (4.2 + 4.4 * r.z) * spread;
			pos = dir * (v0 * t * (1.0 - 0.42 * life_u)) + vec3(0.0, -1.2 * t * t, 0.0);
			vel = dir * v0;
			sz *= 0.85;
			stretch_cap = 11.0;
			v_alpha = step(0.001, t) * (1.0 - smoothstep(0.20, 1.0, life_u));
			v_heat = clamp(1.18 - life_u * 1.15, 0.0, 1.15);
		} else if (cinder) {
			// Glowing hot ash cinders spiraling gently upward inside the dark smoke plume!
			float dur = 0.55 + 0.50 * r.x;
			life_u = clamp(t / dur, 0.0, 1.0);
			float sw = ang + t * (2.6 + 2.4 * r.z) * (r.x > 0.5 ? 1.0 : -1.0);
			float rad = spread * (0.18 + 0.95 * r.z) * (1.0 - exp(-t * 4.5));
			float rise = spread * (0.35 + 1.55 * r.z) * pow(max(life_u, 0.0001), 0.78);
			pos = vec3(cos(sw) * rad, rise, sin(sw) * rad);
			vel = vec3(-sin(sw) * 0.5, 1.4, cos(sw) * 0.5);
			sz *= 0.80 + 0.55 * fract(r.w * 9.3);
			stretch_cap = 1.8;
			float twinkle = 0.45 + 0.55 * sin(t * 22.0 + r.x * 62.8);
			v_alpha = smoothstep(0.02, 0.12, life_u) * (1.0 - smoothstep(0.50, 1.0, life_u)) * twinkle;
			v_heat = clamp(0.88 - life_u * 0.95 + 0.15 * twinkle, 0.0, 1.0);
		} else {
			// Heavy molten sparks arcing under gravity & bouncing cleanly off cobblestones!
			float dur = 0.42 + 0.48 * r.x;
			life_u = clamp(t / dur, 0.0, 1.0);
			float elev = 0.30 + 1.05 * fract(r.w * 7.13 + r.x * 3.1);
			vec3 dir = normalize(vec3(cos(ang), elev, sin(ang)));
			float v0 = (2.1 + 3.8 * r.z) * spread;
			float g = 7.6;
			pos = dir * (v0 * t) + vec3(0.0, -0.5 * g * t * t, 0.0);
			vel = dir * v0 + vec3(0.0, -g * t, 0.0);
			float floor_y = -0.88;
			if (pos.y < floor_y) {
				pos.y = floor_y + (floor_y - pos.y) * 0.42;
				vel.y = abs(vel.y) * 0.42;
			}
			sz *= 0.85 + 0.55 * (r.w - 0.60);
			stretch_cap = 6.0;
			float twinkle = 0.65 + 0.35 * sin(t * 36.0 + r.x * 62.8);
			v_alpha = step(0.001, t) * (1.0 - smoothstep(0.45, 1.0, life_u)) * twinkle;
			v_heat = clamp(1.02 - life_u * 1.12, 0.0, 1.0);
		}
	}

	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(pos, 1.0);
	vec3 view_vel = (VIEW_MATRIX * MODEL_MATRIX * vec4(vel, 0.0)).xyz;
	vec2 dir2 = length(view_vel.xy) > 0.001 ? normalize(view_vel.xy) : vec2(0.0, 1.0);
	vec2 perp2 = vec2(-dir2.y, dir2.x);
	float v_mag = length(view_vel.xy);
	float stretch = mix(1.4, stretch_cap, clamp(v_mag * 0.32, 0.0, 1.0));
	view_pos.xy += (perp2 * VERTEX.x * sz + dir2 * VERTEX.y * sz * stretch);
	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float core = exp(-r * r * 6.8) * (1.0 - smoothstep(0.66, 1.0, r));
	vec3 col = mix(edge_color * 1.75, mid_color * 2.45, smoothstep(0.12, 0.56, v_heat));
	col = mix(col, core_color * 3.45, smoothstep(0.58, 0.94, v_heat));
	ALBEDO = col * core * v_alpha * power * 1.38;
}
