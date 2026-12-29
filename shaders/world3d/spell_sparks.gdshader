shader_type spatial;
// Velocity-stretched embers, magic sparks, and impact starburst particles (CombatFx, S5-22).
// One MultiMeshInstance3D (1 draw call). INSTANCE_CUSTOM = (phase, angle, speed/radius, size/seed).
// mode = 0: helical trailing embers behind moving projectile (emitted in world space or local wake).
// mode = 1: radial explosive impact starburst with gravity & ground bounce.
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
	vec4 r = INSTANCE_CUSTOM;  // x: phase [0..1], y: angle [0..1], z: speed [0..1], w: size [0..1]
	float ang = r.y * 6.2831853;
	float spd = 0.45 + 0.85 * r.z;
	float sz = (0.022 + 0.036 * r.w) * mix(1.0, 1.35, mode);
	vec3 pos = vec3(0.0);
	vec3 vel = vec3(0.0, 1.0, 0.0);
	float life_u = 0.0;

	if (mode < 0.5) {
		// Helical wake trailing along local +Z (bolt travels along local -Z).
		life_u = fract(age * (1.35 + 0.95 * r.z) + r.x);
		float dist = life_u * 2.55 * spread * spd;
		float rad = (0.09 + life_u * 0.44 * (0.55 + 0.75 * r.w)) * spread;
		float swirl = ang + life_u * (4.2 + 3.0 * r.w) * (r.w > 0.5 ? 1.0 : -1.0);
		float rise = life_u * life_u * 0.52 * spread;  // thermal buoyancy
		pos = vec3(cos(swirl) * rad, sin(swirl) * rad * 0.82 + rise, dist);
		// Tangent velocity for realistic motion stretch.
		vel = vec3(-sin(swirl) * 0.55, cos(swirl) * 0.45 + 0.65 * life_u, 2.35 * spd);
		float twinkle = 0.65 + 0.35 * sin(age * 28.0 + r.x * 62.8);
		v_alpha = smoothstep(0.0, 0.08, life_u) * (1.0 - smoothstep(0.45, 1.0, life_u)) * twinkle;
		v_heat = clamp(1.0 - life_u * 1.15 + r.w * 0.22, 0.0, 1.0);
	} else {
		// Explosive radial impact starburst:
		//  - Fast tier (r.w < 0.35): supersonic golden-white plasma streaks flashing outward on impact.
		//  - Heavy tier (r.w >= 0.35): glowing molten embers & cinder chunks arcing under gravity and bouncing.
		bool fast_ray = r.w < 0.35;
		float dur = fast_ray ? (0.18 + 0.16 * r.x) : (0.44 + 0.46 * r.x);
		life_u = clamp(burst_age / dur, 0.0, 1.0);
		float elev = fast_ray
			? (-0.18 + 0.92 * fract(r.w * 11.7 + r.x * 5.3))
			: (0.28 + 1.05 * fract(r.w * 7.13 + r.x * 3.1));
		vec3 dir = normalize(vec3(cos(ang), elev, sin(ang)));
		float v0 = (fast_ray ? (4.6 + 4.4 * r.z) : (1.9 + 3.6 * r.z)) * spread;
		float g = fast_ray ? 2.4 : 7.2;
		float t = burst_age;
		pos = dir * (v0 * t * (fast_ray ? (1.0 - 0.38 * life_u) : 1.0)) + vec3(0.0, -0.5 * g * t * t, 0.0);
		vel = dir * v0 + vec3(0.0, -g * t, 0.0);
		// Bounce molten embers near ground level (local y = -0.88).
		float floor_y = -0.88;
		if (!fast_ray && pos.y < floor_y) {
			pos.y = floor_y + (floor_y - pos.y) * 0.40;
			vel.y = abs(vel.y) * 0.40;
		}
		sz *= fast_ray ? 1.15 : (0.95 + 0.65 * r.w);
		float twinkle = fast_ray ? 1.0 : (0.68 + 0.32 * sin(burst_age * 34.0 + r.x * 62.8));
		v_alpha = step(0.001, burst_age) * (1.0 - smoothstep(fast_ray ? 0.25 : 0.48, 1.0, life_u)) * twinkle;
		v_heat = clamp((fast_ray ? 1.15 : 1.0) - life_u * 1.15 + (1.0 - r.z) * 0.16, 0.0, 1.0);
	}

	// Screen-space velocity-stretched spark quad.
	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(pos, 1.0);
	vec3 view_vel = (VIEW_MATRIX * MODEL_MATRIX * vec4(vel, 0.0)).xyz;
	vec2 dir2 = length(view_vel.xy) > 0.001 ? normalize(view_vel.xy) : vec2(0.0, 1.0);
	vec2 perp2 = vec2(-dir2.y, dir2.x);
	float v_mag = length(view_vel.xy);
	float stretch = mix(2.6, (mode > 0.5 && r.w < 0.35) ? 9.5 : 5.6, clamp(v_mag * 0.32, 0.0, 1.0));
	view_pos.xy += (perp2 * VERTEX.x * sz + dir2 * VERTEX.y * sz * stretch);
	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

void fragment() {
	vec2 p = UV * 2.0 - 1.0;
	float r = length(p);
	float core = exp(-r * r * 6.2) * (1.0 - smoothstep(0.68, 1.0, r));
	vec3 col = mix(edge_color * 1.75, mid_color * 2.45, smoothstep(0.12, 0.56, v_heat));
	col = mix(col, core_color * 3.45, smoothstep(0.58, 0.92, v_heat));
	ALBEDO = col * core * v_alpha * power * 1.38;
}
