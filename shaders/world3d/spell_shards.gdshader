shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Erupting 3D Crystalline Glacier Shards (CombatFx, S5-22, v3).
// Rich deep sapphire-cobalt translucent glacier crystal facets: dark navy-indigo shadow faces,
// vivid icy-cyan lit faces, and razor-thin sparkling white Fresnel edges (ZERO white blowout!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.92, 0.99, 1.0);
uniform vec3 mid_color : source_color = vec3(0.32, 0.72, 1.0);
uniform vec3 edge_color : source_color = vec3(0.08, 0.24, 0.74);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float radius = 2.6;
instance uniform float phase = 0.0;

varying vec3 v_wpos;
varying vec3 v_wnrm;
varying float v_tip;
varying float v_u;

void vertex() {
	vec4 r = INSTANCE_CUSTOM;
	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float rad_frac = mix(0.30, 0.94, r.y);
	float start_u = pow(rad_frac, 1.55) * 0.42;
	float u = clamp((life_u - start_u) / max(1.0 - start_u, 0.25), 0.0, 1.0);
	v_u = u;

	float emerge = 1.0 - exp(-u * 18.0);
	float melt = 1.0 - smoothstep(0.62, 1.0, u);
	float h_scale = emerge * melt * (0.50 + 0.78 * r.z) * mix(1.16, 0.78, r.y);
	float w_scale = emerge * (0.85 + 0.15 * melt) * (0.14 + 0.13 * r.w) * mix(1.04, 0.74, r.y);

	v_tip = clamp(VERTEX.y, 0.0, 1.0);
	vec3 local_p = vec3(VERTEX.x * w_scale, VERTEX.y * h_scale, VERTEX.z * w_scale);

	float tilt = mix(0.34, 0.74, r.y) + (r.w - 0.5) * 0.22;
	float ct = cos(tilt);
	float st = sin(tilt);
	vec3 tilted = vec3(local_p.x * ct + local_p.y * st, -local_p.x * st + local_p.y * ct, local_p.z);
	vec3 tilted_n = normalize(vec3(NORMAL.x * ct + NORMAL.y * st, -NORMAL.x * st + NORMAL.y * ct, NORMAL.z));

	float ca = cos(ang);
	float sa = sin(ang);
	vec3 rot_p = vec3(tilted.x * ca - tilted.z * sa, tilted.y, tilted.x * sa + tilted.z * ca);
	vec3 rot_n = normalize(vec3(tilted_n.x * ca - tilted_n.z * sa, tilted_n.y, tilted_n.x * sa + tilted_n.z * ca));

	float dist = radius * rad_frac;
	vec3 final_p = vec3(ca * dist, -0.04 * (1.0 - emerge), sa * dist) + rot_p;

	VERTEX = final_p;
	v_wpos = (MODEL_MATRIX * vec4(final_p, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(rot_n, 0.0)).xyz);
}

void fragment() {
	if (v_u <= 0.005 || v_u >= 0.995) {
		discard;
	}
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres_sharp = pow(1.0 - ndv, 3.8);

	// High-contrast glacial crystal facet shading: deep navy-sapphire shadow bevels + rich cyan lit faces!
	vec3 key_d = normalize(vec3(-0.62, 0.65, 0.44));
	float facet = clamp(dot(wn, key_d), 0.0, 1.0);
	float spec = pow(clamp(dot(reflect(-key_d, wn), vw), 0.0, 1.0), 28.0);
	float fade = 1.0 - smoothstep(0.68, 1.0, v_u);

	vec3 shadow_ice = vec3(0.015, 0.055, 0.19);
	vec3 lit_ice = mix(vec3(0.05, 0.24, 0.64), mid_color * 0.82, facet * 0.85 + v_tip * 0.22);
	vec3 body = mix(shadow_ice, lit_ice, 0.12 + 0.88 * facet);
	vec3 rim = mix(mid_color * 1.15, core_color * 1.55, fres_sharp * 0.72 + v_tip * 0.28);

	vec3 col = body + rim * (fres_sharp * 0.95 + spec * 1.15 + pow(v_tip, 2.8) * 0.35);
	// High opacity so bright ground mandala beneath does NOT wash out the sculpted crystal facets!
	float alpha = clamp((0.88 + 0.10 * fres_sharp) * fade, 0.0, 0.96);

	ALBEDO = col * alpha;
	ALPHA = alpha;
	PREMUL_ALPHA_FACTOR = 1.0;
}
