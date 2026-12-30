shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 3D Upturned Fractured Lava-Earth Crater Slabs & Levitating Embers (CombatFx, S5-22, v8).
// Drives 16 chiseled flat-faceted 3D basalt/cobblestone crater slabs erupting & tilting outward around the glowing
// magma pit (instances 0..15, w < 0.5) PLUS 14 smaller molten rock chunks levitating & tumbling in Flamestrike's
// fiery updraft before crashing back to the stones (instances 16..29, w >= 0.5)!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.76);
uniform vec3 mid_color : source_color = vec3(1.0, 0.40, 0.04);
uniform vec3 edge_color : source_color = vec3(0.68, 0.08, 0.015);
uniform vec3 stone_color : source_color = vec3(0.085, 0.074, 0.070);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float radius = 0.88;
instance uniform float phase = 0.0;
instance uniform float levitate_enable = 1.0; // 1.0 = Flamestrike updraft chunks on; 0.0 = Meteor crater rim only

varying vec3 v_wnrm;
varying vec3 v_wpos;
varying vec3 v_to_ctr;
varying float v_alpha;
varying float v_heat;
varying float v_y_local;
varying float v_seed;

void vertex() {
	// INSTANCE_CUSTOM: x = azimuth [0..1], y = size/height [0..1], z = ring jitter/speed [0..1], w = type (<0.5 slab, >=0.5 levitating rock)
	vec4 r = INSTANCE_CUSTOM;
	float is_lev = r.w >= 0.5 ? 1.0 : 0.0;
	v_seed = fract(r.x * 17.3 + r.y * 9.1 + phase);
	float az = r.x * 6.2831853 + phase * 6.2831853;

	if (is_lev < 0.5) {
		// 16 Chiseled 3D Upturned Fractured Crater Slabs bursting out of the glowing cobblestones!
		// Snap up sharply (0.0..0.10), hold firm while inferno/impact rages, then sink & cool cleanly (0.76..1.0)!
		float pop_in = smoothstep(0.0, 0.09, life_u);
		float pop_curve = 1.0 - pow(1.0 - pop_in, 3.0);
		float sink_out = 1.0 - smoothstep(0.76, 1.0, life_u);
		float env = pop_curve * sink_out;

		if (env <= 0.005) {
			v_alpha = 0.0;
			v_heat = 0.0;
			v_y_local = 0.0;
			VERTEX = vec3(0.0);
			v_wnrm = vec3(0.0, 1.0, 0.0);
			v_wpos = vec3(0.0);
			v_to_ctr = vec3(0.0, 1.0, 0.0);
		} else {
			float ring_r = radius * (0.68 + 0.34 * r.z);
			float sx = mix(0.14, 0.26, r.y) * (radius / 0.88);
			float sy = mix(0.15, 0.30, r.y) * (radius / 0.88) * env;
			float sz = mix(0.13, 0.22, r.z) * (radius / 0.88);

			// Anchor slab bottom at y = 0, tilt outward away from the magma pit like violently pried cobblestones!
			vec3 p = vec3(VERTEX.x * sx, (VERTEX.y + 0.5) * sy, VERTEX.z * sz);
			v_y_local = clamp(VERTEX.y + 0.5, 0.0, 1.0);

			// Tilt outward around local X axis (0.45..0.85 rad)
			float tilt = mix(0.42, 0.84, r.y) * pop_curve;
			float ct = cos(tilt); float st = sin(tilt);
			vec3 pt = vec3(p.x, p.y * ct - p.z * st, p.y * st + p.z * ct);
			vec3 nt = normalize(vec3(NORMAL.x, NORMAL.y * ct - NORMAL.z * st, NORMAL.y * st + NORMAL.z * ct));

			// Rotate around Y to face radially inward toward the glowing lava pit!
			float ca = cos(az); float sa = sin(az);
			vec3 pr = vec3(pt.x * ca - pt.z * sa, pt.y - 0.02, pt.x * sa + pt.z * ca);
			vec3 nr = normalize(vec3(nt.x * ca - nt.z * sa, nt.y, nt.x * sa + nt.z * ca));

			vec3 ctr = vec3(sin(az) * ring_r, 0.0, cos(az) * ring_r);
			VERTEX = ctr + pr;
			v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
			v_wnrm = normalize((MODEL_MATRIX * vec4(nr, 0.0)).xyz);
			vec3 pit_w = (MODEL_MATRIX * vec4(0.0, 0.08, 0.0, 1.0)).xyz;
			v_to_ctr = normalize(pit_w - v_wpos + vec3(1e-4));
			v_alpha = smoothstep(0.0, 0.05, env);
			v_heat = (1.0 - smoothstep(0.48, 0.96, life_u));
		}
	} else {
		// 14 Smaller Molten Basalt Chunks spiraling upward in Flamestrike's violent updraft, then falling back!
		if (levitate_enable < 0.5 || life_u <= 0.04 || life_u >= 0.98) {
			v_alpha = 0.0;
			v_heat = 0.0;
			v_y_local = 0.5;
			VERTEX = vec3(0.0);
			v_wnrm = vec3(0.0, 1.0, 0.0);
			v_wpos = vec3(0.0);
			v_to_ctr = vec3(0.0, 1.0, 0.0);
		} else {
			float delay = r.z * 0.24;
			float lu = clamp((life_u - delay) / 0.72, 0.0, 1.0);
			if (lu <= 0.0 || lu >= 1.0) {
				v_alpha = 0.0;
				v_heat = 0.0;
				v_y_local = 0.5;
				VERTEX = vec3(0.0);
				v_wnrm = vec3(0.0, 1.0, 0.0);
				v_wpos = vec3(0.0);
				v_to_ctr = vec3(0.0, 1.0, 0.0);
			} else {
				// Parabolic levitation in the vortex: lifts smoothly up to 1.8m while orbiting, then drops back!
				float h_arc = sin(lu * 3.14159265) * mix(0.95, 2.25, r.y);
				float orb_ang = az + lu * (4.8 + 2.5 * r.z);
				float orb_r = radius * mix(0.48, 1.08, sin(lu * 3.14159265) * 0.75 + r.z * 0.25);
				float sz = mix(0.038, 0.082, r.y);

				float rx = age * (4.5 + 3.5 * r.z) + v_seed * 6.283;
				float ry = age * (3.2 + 2.8 * r.y) + az;
				float cx = cos(rx); float sx_r = sin(rx);
				float cy = cos(ry); float sy_r = sin(ry);
				vec3 p0 = VERTEX * vec3(1.18, 0.76, 0.92) * sz;
				vec3 p1 = vec3(p0.x, p0.y * cx - p0.z * sx_r, p0.y * sx_r + p0.z * cx);
				vec3 p2 = vec3(p1.x * cy + p1.z * sy_r, p1.y, -p1.x * sy_r + p1.z * cy);

				vec3 n1 = vec3(NORMAL.x, NORMAL.y * cx - NORMAL.z * sx_r, NORMAL.y * sx_r + NORMAL.z * cx);
				vec3 n2 = normalize(vec3(n1.x * cy + n1.z * sy_r, n1.y, -n1.x * sy_r + n1.z * cy));

				vec3 ctr = vec3(cos(orb_ang) * orb_r, max(h_arc, sz * 0.5), sin(orb_ang) * orb_r);
				VERTEX = ctr + p2;
				v_wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
				v_wnrm = normalize((MODEL_MATRIX * vec4(n2, 0.0)).xyz);
				vec3 axis_w = (MODEL_MATRIX * vec4(0.0, h_arc, 0.0, 1.0)).xyz;
				v_to_ctr = normalize(axis_w - v_wpos + vec3(1e-4));
				v_y_local = 0.25;
				v_alpha = smoothstep(0.0, 0.08, lu) * (1.0 - smoothstep(0.84, 1.0, lu));
				v_heat = (1.0 - smoothstep(0.35, 0.95, lu));
			}
		}
	}
}

void fragment() {
	if (v_alpha <= 0.01) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	vec3 to_pit = normalize(v_to_ctr);

	// Real 3D chiseled cobblestone / volcanic basalt facet lighting!
	vec3 sky_d = normalize(vec3(-0.38, 0.84, 0.38));
	float sky_l = clamp(dot(wn, sky_d), 0.0, 1.0);
	float pit_face = clamp(dot(wn, to_pit), 0.0, 1.0);
	float fres = pow(1.0 - clamp(dot(wn, vw), 0.0, 1.0), 2.2);

	// Dark charred street cobblestone / volcanic basalt exterior with subtle micro-grain & moonlight!
	float grain = fract(sin(dot(floor(v_wpos * 28.0), vec3(12.9898, 78.233, 37.719))) * 43758.5453);
	vec3 rock = stone_color * (0.20 + 0.92 * sky_l) * (0.78 + 0.42 * grain) + w3_sky * (0.04 + 0.10 * sky_l);

	// Restrained warm molten firelight rim ONLY along inner fracture walls & bottom roots (ZERO whiteout!)
	float root_lava = (1.0 - smoothstep(0.0, 0.42, v_y_local)) * (0.35 + 0.65 * pit_face);
	float glow = clamp((pit_face * 0.52 + root_lava * 0.72 + fres * 0.18) * v_heat, 0.0, 0.95);
	vec3 fire_bounce = mix(edge_color * 1.15, mid_color * 1.65, smoothstep(0.25, 0.85, glow));

	vec3 col = rock + fire_bounce * glow * 0.58;
	ALBEDO = col * v_alpha * power;
	ALPHA = v_alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
