shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Erupting Fire Pillar & Arcane Vortex Shader (CombatFx, S5-22, v2).
// mode = 0: Self-contained raging Flamestrike inferno spire (blazing gold-orange helical fire tongues,
//           dark volcanic charcoal soot tendrils weaving through the upper plume, seamless crater base!)
// mode = 1: Ethereal royal-amethyst Summoning Vortex (rich violet/ultraviolet spiral ribbons without AgX white-out!)
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.80);
uniform vec3 mid_color : source_color = vec3(1.0, 0.44, 0.05);
uniform vec3 edge_color : source_color = vec3(0.76, 0.09, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.05, 0.038, 0.042);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0; // 0 = Flamestrike inferno pillar, 1 = Arcane summon vortex

varying float v_shell;
varying vec3 v_wpos;
varying vec3 v_wnrm;
varying vec2 v_uv;

float snoise2(vec2 p) {
	float v = sin(p.x * 1.37 + cos(p.y * 1.19 + 0.5)) * 0.42;
	v += cos(p.y * 1.71 - sin(p.x * 1.43 - 1.2)) * 0.34;
	v += sin((p.x - p.y) * 2.13 + cos((p.x + p.y) * 1.87)) * 0.24;
	return v * 0.5 + 0.5;
}

float fbm2(vec2 p) {
	float v = snoise2(p) * 0.56;
	v += snoise2(p * 2.14 + vec2(3.7, -5.2)) * 0.29;
	v += snoise2(p * 4.35 + vec2(-6.1, 2.9)) * 0.15;
	return v;
}

void vertex() {
	v_shell = COLOR.r;
	v_uv = UV;
	float h = UV.y;
	float ang = UV.x * 6.2831853;
	float t = age + phase * 11.3;

	float twist = ang + h * (mode > 0.5 ? 5.6 : 4.2) - t * (mode > 0.5 ? 5.5 : 8.2);
	float turb = fbm2(vec2(cos(twist) * 2.1 + sin(twist) * 1.4, h * 4.2 - t * 4.6));
	// Flaring base crown hugging crater -> sculpted roaring waist -> tearing upper fire licks!
	float flare_base = (1.0 - smoothstep(0.0, 0.26, h)) * (mode > 0.5 ? 0.28 : 0.62);
	float taper_top = smoothstep(0.45, 1.0, h) * (mode > 0.5 ? 0.32 : -0.22);
	float wave = (turb - 0.44) * (0.34 + 0.42 * v_shell) * smoothstep(0.0, 0.14, h);

	vec3 pos = VERTEX;
	float r_scale = max(0.28, 1.0 + flare_base + taper_top + wave);
	pos.x *= r_scale;
	pos.z *= r_scale;
	pos.x += sin(h * 4.6 - t * 6.8 + phase * 6.283) * 0.14 * h * (0.5 + v_shell);
	pos.z += cos(h * 4.1 - t * 6.1 + phase * 4.12) * 0.14 * h * (0.5 + v_shell);

	VERTEX = pos;
	v_wpos = (MODEL_MATRIX * vec4(pos, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	float h = v_uv.y;
	float ang = v_uv.x * 6.2831853;
	float t = age + phase * 13.7;
	float u = clamp(life_u, 0.0, 1.0);

	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = abs(dot(wn, vw));

	float spiral = ang + h * (mode > 0.5 ? 6.8 : 4.8) - t * (mode > 0.5 ? 4.6 : 7.0);
	vec2 np = vec2(cos(spiral) * 1.9 + sin(spiral) * 1.2, h * 5.0 - t * (mode > 0.5 ? 3.2 : 6.2));
	vec2 warp = vec2(fbm2(np + vec2(2.3, 4.7)), fbm2(np * 1.45 - vec2(1.9, t * 2.4))) - 0.5;
	float n1 = fbm2(np + warp * 1.55);
	float n2 = fbm2(np * 2.4 - warp * 1.15 + vec2(7.1, -t * 3.4));
	float crack = pow(max(1.0 - abs(n1 * 2.0 - 1.0), 0.0001), 2.4);

	float rise_front = smoothstep(0.0, 0.14, u);
	float height_cap = mix(0.28, 1.05, rise_front) * (1.0 - smoothstep(0.65, 1.0, u) * 0.35);
	float top_cut = 1.0 - smoothstep(height_cap - 0.42, height_cap, h + (n1 - 0.5) * 0.36);
	// Soft jagged bottom integration into cobblestone crater (ZERO clipped white oval ring!)
	float bot_cut = smoothstep(0.0, 0.16, h + (n1 - 0.5) * 0.08);

	float rib1 = pow(max(0.5 + 0.5 * sin(spiral * 3.0 + (n1 - 0.5) * 2.6), 0.0001), 3.4);
	float rib2 = pow(max(0.5 + 0.5 * cos(spiral * 5.0 - h * 3.2 + (n2 - 0.5) * 2.2), 0.0001), 4.2);
	float ribbons = clamp(rib1 * 0.75 + rib2 * 0.48, 0.0, 1.0);

	float erode = mix(0.20 + v_shell * 0.22, 0.84, smoothstep(0.48, 1.0, u));
	float field = n1 * 0.52 + n2 * 0.24 + ribbons * 0.42 + (1.0 - h) * 0.18;
	float shape = smoothstep(erode, erode + 0.16, field) * top_cut * bot_cut;
	if (shape < 0.015) {
		discard;
	}

	float fade = smoothstep(0.0, 0.05, u) * (1.0 - smoothstep(0.68, 1.0, u));
	float edge_soft = smoothstep(0.06, 0.42, ndv + 0.16 * (1.0 - v_shell));

	if (mode < 0.5) {
		// Diablo 4 Flamestrike Spire: fiery volcanic core -> tearing amber-orange ribbons -> dark smoky upper rim!
		float heat = clamp(
			(1.0 - v_shell * 0.55) * (1.0 - h * 0.62)
			+ ribbons * 0.48
			+ crack * 0.36 * (1.0 - u)
			- smoothstep(0.45, 0.98, u) * 0.68
			- (1.0 - ndv) * 0.38,
			0.0, 1.15
		);
		vec3 fire_rgb = mix(edge_color * 1.45, mid_color * 1.95, smoothstep(0.18, 0.58, heat));
		fire_rgb = mix(fire_rgb, core_color * 2.15, smoothstep(0.76, 1.08, heat));

		float fire_w = smoothstep(0.24, 0.64, heat);
		vec3 soot_rgb = smoke_color * (0.30 + w3_sky * 1.35) + edge_color * (0.38 + 0.52 * ribbons) * (1.0 - u) * 0.85;

		float a_fire = clamp(shape * fire_w * edge_soft * fade * 0.92, 0.0, 0.94);
		float a_soot = clamp(shape * smoothstep(0.18, 0.92, v_shell * 0.8 + h * 0.55) * edge_soft * fade * 0.78, 0.0, 0.82);
		vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.82) * (soot_rgb * a_soot);
		float alpha = a_fire + (1.0 - a_fire) * a_soot;
		ALBEDO = premul * power;
		ALPHA = clamp(alpha * min(power, 1.0), 0.0, 0.96);
		PREMUL_ALPHA_FACTOR = 1.0;
	} else {
		// Rich Royal-Amethyst Summon Vortex: crisp violet spiral threads, ZERO washed-out white blob!
		float surge = exp(-pow((u - 0.58) * 7.5, 2.0));
		float energy = clamp(ribbons * 0.78 + (1.0 - v_shell) * 0.32 + surge * 0.42 - h * 0.28, 0.0, 1.12);
		vec3 col = mix(edge_color * 1.45, mid_color * 1.75, smoothstep(0.16, 0.62, energy));
		col = mix(col, core_color * 1.95, smoothstep(0.78, 1.08, energy));
		float a = clamp(shape * edge_soft * fade * (0.36 + 0.48 * ribbons + 0.22 * surge), 0.0, 0.88);
		ALBEDO = col * a * power;
		ALPHA = a * 0.28;
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
