shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Refractive Glass-Ice Shards with Top-Down Crumble & Fracture (CombatFx, S5-22, v4).
// Uses real screen-space refraction (`hint_screen_texture`) so cobblestones warp through translucent glacial sapphire glass,
// develops bright white internal stress fractures right before shattering, and BREAKS APART from top-down as
// tumbling 3D ice chunks burst outward (`spell_ice_debris.gdshader`) — NEVER shrinks back into the ground!
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform vec3 core_color : source_color = vec3(0.92, 0.99, 1.0);
uniform vec3 mid_color : source_color = vec3(0.32, 0.76, 1.0);
uniform vec3 edge_color : source_color = vec3(0.06, 0.22, 0.54);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.6;
instance uniform float phase = 0.0;

varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec3 v_obj;
varying float v_tip;
varying float v_u;
varying float v_shatter;
varying float v_seed;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

void vertex() {
	// INSTANCE_CUSTOM: x = azimuth [0..1], y = radial tier [0..1], z = height scale [0..1], w = seed [0..1]
	vec4 r = INSTANCE_CUSTOM;
	v_seed = fract(r.w * 7.13 + phase);
	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float rad_frac = mix(0.32, 0.94, r.y);
	float start_u = pow(rad_frac, 1.45) * 0.34;
	float u = clamp((life_u - start_u) / max(1.0 - start_u, 0.25), 0.0, 1.0);
	v_u = u;

	// Erupts crisply UPWARD (0..0.14), holds proud frozen height (0.14..0.52), then SHATTERS/CRUMBLES (0.52..0.68)!
	// Notice: `h_scale` NEVER shrinks back down into the ground!
	float emerge = 1.0 - exp(-u * 22.0);
	float shatter_u = clamp((u - 0.48) / 0.20, 0.0, 1.0);
	v_shatter = shatter_u;

	float h_scale = emerge * (0.48 + 0.68 * r.z) * mix(1.12, 0.78, r.y);
	float w_scale = emerge * (0.17 + 0.14 * r.w) * mix(1.05, 0.76, r.y);

	v_tip = clamp(VERTEX.y, 0.0, 1.0);
	v_obj = VERTEX;
	vec3 local_p = vec3(VERTEX.x * w_scale, VERTEX.y * h_scale, VERTEX.z * w_scale);

	// Slight pre-shatter micro-tremor right before breaking apart!
	float shake = smoothstep(0.32, 0.50, u) * (1.0 - shatter_u) * 0.025;
	local_p.x += sin(u * 140.0 + r.w * 40.0) * shake;
	local_p.z += cos(u * 130.0 + r.x * 40.0) * shake;

	float tilt = mix(0.28, 0.66, r.y) + (r.w - 0.5) * 0.22;
	float ct = cos(tilt);
	float st = sin(tilt);
	vec3 tilted = vec3(local_p.x * ct + local_p.y * st, -local_p.x * st + local_p.y * ct, local_p.z);
	vec3 tilted_n = normalize(vec3(NORMAL.x * ct + NORMAL.y * st, -NORMAL.x * st + NORMAL.y * ct, NORMAL.z));

	float ca = cos(ang);
	float sa = sin(ang);
	vec3 rot_p = vec3(tilted.x * ca - tilted.z * sa, tilted.y, tilted.x * sa + tilted.z * ca);
	vec3 rot_n = normalize(vec3(tilted_n.x * ca - tilted_n.z * sa, tilted_n.y, tilted_n.x * sa + tilted_n.z * ca));

	float dist = radius * rad_frac;
	vec3 final_p = vec3(ca * dist, -0.02 * (1.0 - emerge), sa * dist) + rot_p;

	VERTEX = final_p;
	v_wpos = (MODEL_MATRIX * vec4(final_p, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(rot_n, 0.0)).xyz);
}

void fragment() {
	if (v_u <= 0.005 || v_shatter >= 0.99) {
		discard;
	}
	// Jagged crystal fracture break-up from TOP DOWN as the shard crumbles into falling 3D ice chunks!
	float n_crack = vnoise2(v_obj.xy * 6.5 + vec2(v_seed * 19.0, v_obj.z * 5.2));
	float n_fine = vnoise2(v_obj.xz * 14.0 + vec2(v_obj.y * 11.0, v_seed * 7.3));
	float crack_lines = pow(max(1.0 - abs((n_crack * 0.65 + n_fine * 0.35) * 2.0 - 1.0), 0.0001), 4.2);

	// Top breaks away first (v_tip = 1.0) down to the stump, raggedly along fracture lines!
	float break_front = 1.08 - v_shatter * 1.25;
	if (v_tip + (n_crack - 0.5) * 0.28 > break_front) {
		discard;
	}

	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 3.0);

	// Real screen-space crystal refraction warping the cobblestones behind the ice!
	vec3 vn = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	vec2 refr_uv = clamp(SCREEN_UV + vn.xy * 0.018 * (0.55 + 0.45 * (1.0 - ndv)), vec2(0.002), vec2(0.998));
	vec3 bg = texture(screen_tex, refr_uv).rgb;

	// Sculpted glacial lighting: deep cold sapphire absorption + crisp specular bevels + internal frost fractures!
	vec3 key_d = normalize(vec3(-0.58, 0.72, 0.38));
	vec3 rim_d = normalize(vec3(0.60, 0.45, -0.65));
	float facet = clamp(dot(wn, key_d), 0.0, 1.0);
	float back_l = clamp(dot(wn, rim_d), 0.0, 1.0);
	float spec = pow(clamp(dot(reflect(-key_d, wn), vw), 0.0, 1.0), 36.0);

	// Internal stress cracks light up crisply right before shattering!
	float stress = smoothstep(0.26, 0.50, v_u);
	float frost_vein = crack_lines * (0.14 + 0.58 * stress);

	// Rich deep glacial sapphire-teal crystal glass body (NOT pale white paper!)
	vec3 ice_tint = mix(vec3(0.02, 0.11, 0.29), vec3(0.10, 0.44, 0.82), facet * 0.72 + back_l * 0.28);
	vec3 glass = mix(bg * vec3(0.22, 0.48, 0.82), ice_tint, 0.66 + 0.24 * fres);
	vec3 edge_hi = mix(mid_color * 0.95, core_color * 1.35, fres * 0.65 + v_tip * 0.35);

	vec3 col = glass
		+ edge_hi * (fres * 0.52 + spec * 1.10 + pow(v_tip, 3.2) * 0.16)
		+ core_color * (frost_vein * 0.68);

	// Crisp fracture seam highlight right along the crumbling break-edge!
	float break_rim = smoothstep(break_front - 0.10, break_front, v_tip + (n_crack - 0.5) * 0.28) * step(0.02, v_shatter);
	col += core_color * break_rim * 1.15;

	ALBEDO = col * power;
	ALPHA = clamp(0.86 + 0.12 * fres, 0.0, 0.96);
}
