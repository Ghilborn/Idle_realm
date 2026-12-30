shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Tumbling 3D Ice Shatter Chunks & Frost Crumble (CombatFx, S5-22, v4).
// 128 faceted 3D angular ice chunks (1 MultiMesh draw call) that burst out of every Frost Nova shard
// at the exact moment it cracks, tumbling end-over-end under real gravity, bouncing & skittering across
// the cobblestones, then sublimating cleanly into cold mist!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.92, 0.99, 1.0);
uniform vec3 mid_color : source_color = vec3(0.38, 0.80, 1.0);
uniform vec3 edge_color : source_color = vec3(0.08, 0.26, 0.62);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.6;
instance uniform float phase = 0.0;

varying vec3 v_wpos;
varying vec3 v_wnrm;
varying float v_alpha;

void vertex() {
	// INSTANCE_CUSTOM: x = shard azimuth [0..1], y = shard radial tier [0..1], z = chunk height/speed [0..1], w = chunk seed [0..1]
	vec4 r = INSTANCE_CUSTOM;
	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float rad_frac = mix(0.32, 0.94, r.y);
	float start_u = pow(rad_frac, 1.45) * 0.34;
	float u_shard = clamp((life_u - start_u) / max(1.0 - start_u, 0.25), 0.0, 1.0);

	// Chunks spawn staggered as the shard fractures top-down (u_shard = 0.48..0.64)!
	float born = 0.47 + (1.0 - r.z) * 0.14;
	float dt = max(0.0, (u_shard - born) * 0.82); // seconds since chunk broke off
	float life_chunk = 0.42 + 0.26 * r.w;
	float cu = clamp(dt / life_chunk, 0.0, 1.0);

	if (u_shard <= born || cu >= 1.0) {
		v_alpha = 0.0;
		VERTEX = vec3(0.0);
		v_wpos = vec3(0.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
	} else {
		float dist = radius * rad_frac;
		float init_h = (0.14 + 0.72 * r.z) * mix(1.08, 0.72, r.y);
		vec3 origin = vec3(cos(ang) * dist, init_h, sin(ang) * dist);

		// Burst outward & slightly upward from the breaking shard, then fall under real gravity & bounce!
		float spread_a = ang + (r.w - 0.5) * 1.45;
		float v_out = 0.75 + 1.85 * fract(r.w * 7.13 + r.z * 3.1);
		float v_up = 0.65 + 1.45 * r.z;
		vec3 vel = vec3(cos(spread_a) * v_out, v_up, sin(spread_a) * v_out);

		float g = 9.8;
		vec3 pos = origin + vel * dt + vec3(0.0, -0.5 * g * dt * dt, 0.0);
		// Bounce & clatter realistically off the cobblestones (y = 0.04)!
		if (pos.y < 0.04) {
			float under = 0.04 - pos.y;
			pos.y = 0.04 + under * 0.34 * exp(-dt * 2.5);
			// Friction slows sliding along the ground after impact
			pos.xz = origin.xz + vel.xz * (dt * 0.72);
		}

		// Rapid 3D end-over-end tumble spin!
		float rx = dt * (8.0 + 14.0 * r.w) + r.x * 6.283;
		float ry = dt * (6.0 + 12.0 * r.z) + r.w * 6.283;
		float cx = cos(rx); float sx = sin(rx);
		float cy = cos(ry); float sy = sin(ry);

		float sz = (0.048 + 0.072 * fract(r.w * 5.3)) * (1.0 - smoothstep(0.68, 1.0, cu) * 0.55);
		vec3 p = VERTEX * sz;
		vec3 p1 = vec3(p.x, p.y * cx - p.z * sx, p.y * sx + p.z * cx);
		vec3 p2 = vec3(p1.x * cy + p1.z * sy, p1.y, -p1.x * sy + p1.z * cy);

		vec3 n1 = vec3(NORMAL.x, NORMAL.y * cx - NORMAL.z * sx, NORMAL.y * sx + NORMAL.z * cx);
		vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy, n1.y, -n1.x * sy + n1.z * cy));

		VERTEX = pos + p2;
		v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
		v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
		v_alpha = smoothstep(0.0, 0.05, cu) * (1.0 - smoothstep(0.58, 1.0, cu));
	}
}

void fragment() {
	if (v_alpha <= 0.01) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.4);

	vec3 key_d = normalize(vec3(-0.55, 0.75, 0.35));
	float facet = clamp(dot(wn, key_d), 0.0, 1.0);
	float spec = pow(clamp(dot(reflect(-key_d, wn), vw), 0.0, 1.0), 22.0);

	vec3 body = mix(vec3(0.02, 0.12, 0.32), vec3(0.14, 0.52, 0.88), facet);
	vec3 col = body + core_color * (fres * 0.45 + spec * 0.95);
	float a = clamp(v_alpha * (0.84 + 0.14 * fres), 0.0, 0.94);

	ALBEDO = col * a * power;
	ALPHA = a;
	PREMUL_ALPHA_FACTOR = 1.0;
}
