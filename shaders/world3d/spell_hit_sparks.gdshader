shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Material-Specific Hit Sparks & Fall Dust Shader (CombatFx, S5-22).
// mode = 0: Velocity-stretched material sparks/splinters/droplets (metal, stone, wood, flesh, bone, magic)
//           shooting directionally along local +Z (impact normal) with gravity & cobblestone bounces!
// mode = 1: Volumetric 3D billowing fall-dust cloud spheres (expanding radially along the ground,
//           lit smoothly by w3_sky + warm ground bounce so they look sculpted at night AND day!).
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;

uniform vec3 core_color : source_color = vec3(1.0, 0.95, 0.78);
uniform vec3 edge_color : source_color = vec3(1.0, 0.48, 0.10);
uniform float emissive_gain = 2.4;  // >1 for metal/stone/magic sparks, ~0.4 for wood/flesh/bone/dust

instance uniform float power = 1.0;
instance uniform float age = 0.0;
instance uniform float speed = 3.5;
instance uniform float spread = 1.0;
instance uniform float mode = 0.0;  // 0 = hit sparks, 1 = billowing 3D fall dust

varying float v_u;
varying float v_alpha;
varying float v_heat;
varying vec3 v_wnrm;
varying vec3 v_wpos;

float billow3(vec3 p) {
	float v = sin(p.x * 1.8 + cos(p.y * 2.1 + p.z * 1.5)) * 0.45;
	v += cos(p.y * 2.3 - sin(p.z * 1.9 - p.x * 1.7)) * 0.35;
	v += sin((p.x + p.z) * 2.2 + cos(p.y * 2.5)) * 0.20;
	return v * 0.5 + 0.5;
}

void vertex() {
	vec4 r = INSTANCE_CUSTOM; // x = phase/delay, y = azimuth, z = speed/rad, w = size/seed
	float ang = r.y * 6.2831853;

	if (mode < 0.5) {
		// Directional burst of material sparks/splinters/droplets along local +Z with gravity & floor bounce!
		float dur = 0.28 + 0.34 * r.x;
		float u = clamp(age / dur, 0.0, 1.0);
		v_u = u;
		float cone = 0.32 + 0.78 * r.z;
		vec3 dir = normalize(vec3(cos(ang) * cone, sin(ang) * cone * 0.75 + 0.38, 0.65 + 0.85 * r.w));
		float v0 = speed * (0.55 + 0.75 * r.z) * spread;
		float g = 9.4;
		vec3 pos = dir * (v0 * age) + vec3(0.0, -0.5 * g * age * age, 0.0);
		vec3 vel = dir * v0 + vec3(0.0, -g * age, 0.0);
		// Bounce cleanly off cobblestone floor below impact!
		float floor_y = -0.85;
		if (pos.y < floor_y) {
			pos.y = floor_y + (floor_y - pos.y) * 0.40;
			vel.y = abs(vel.y) * 0.40;
		}
		float sz = (0.020 + 0.032 * r.w) * spread * (emissive_gain > 1.0 ? 1.0 : 1.55);
		vec4 vp = VIEW_MATRIX * MODEL_MATRIX * vec4(pos, 1.0);
		vec3 vv = (VIEW_MATRIX * MODEL_MATRIX * vec4(vel, 0.0)).xyz;
		vec2 d2 = length(vv.xy) > 0.001 ? normalize(vv.xy) : vec2(0.0, 1.0);
		vec2 p2 = vec2(-d2.y, d2.x);
		float stretch = mix(1.3, emissive_gain > 1.0 ? 8.5 : 3.2, clamp(length(vv.xy) * 0.28, 0.0, 1.0));
		vp.xy += p2 * VERTEX.x * sz + d2 * VERTEX.y * sz * stretch;
		POSITION = PROJECTION_MATRIX * vp;
		VERTEX = vp.xyz;
		v_alpha = step(0.001, age) * (1.0 - smoothstep(0.42, 1.0, u));
		v_heat = clamp(1.05 - u * 1.15, 0.0, 1.0);
		v_wnrm = vec3(0.0, 1.0, 0.0);
		v_wpos = pos;
	} else {
		// Volumetric 3D billowing fall-dust ring expanding outward along the ground and curling gently upward!
		float delay = r.x * 0.08;
		float dur = 0.56 + 0.28 * r.z;
		float u = clamp((age - delay) / dur, 0.0, 1.0);
		v_u = u;
		float snap = 1.0 - exp(-u * 5.8);
		float dist = spread * (0.22 + 0.92 * r.z) * snap;
		float rise = spread * (0.06 + 0.36 * pow(max(u, 0.0001), 0.72) * (0.6 + 0.6 * r.w));
		vec3 ctr = vec3(cos(ang) * dist, rise, sin(ang) * dist);

		vec3 n_dir = normalize(NORMAL);
		float b = billow3(n_dir * 2.4 + vec3(r.w * 11.0, -u * 2.5, r.x * 7.0));
		float rad = spread * (0.16 + 0.18 * r.w) * mix(0.35, 1.22, pow(max(u, 0.0001), 0.45));
		vec3 pos = ctr + VERTEX * (rad * (0.76 + 0.52 * b));
		pos.y = max(pos.y, 0.02);

		VERTEX = pos;
		vec4 wpos4 = MODEL_MATRIX * vec4(pos, 1.0);
		v_wpos = wpos4.xyz;
		v_wnrm = normalize((MODEL_MATRIX * vec4(n_dir, 0.0)).xyz);
		POSITION = PROJECTION_MATRIX * (VIEW_MATRIX * wpos4);
		v_alpha = smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.50, 1.0, u));
		v_heat = b;
	}
}

void fragment() {
	if (v_alpha <= 0.01) {
		discard;
	}
	if (mode < 0.5) {
		vec2 p = UV * 2.0 - 1.0;
		float r = length(p);
		if (r >= 1.0) {
			discard;
		}
		float core = exp(-r * r * 6.0) * (1.0 - smoothstep(0.62, 1.0, r));
		vec3 col = mix(edge_color, core_color, smoothstep(0.20, 0.85, v_heat));
		if (emissive_gain > 1.0) {
			// Additive glowing sparks (metal, stone, magic)
			ALBEDO = col * emissive_gain * core * v_alpha * power;
			ALPHA = 0.0;
			PREMUL_ALPHA_FACTOR = 1.0;
		} else {
			// Opaque-ish physical flecks (wood splinters, crimson droplets, bone shards)
			float a = clamp(core * 1.45 * v_alpha * power, 0.0, 0.92);
			vec3 lit = col * (0.45 + w3_sky * 1.55);
			ALBEDO = lit * a;
			ALPHA = a;
			PREMUL_ALPHA_FACTOR = 1.0;
		}
	} else {
		// Wispy atmospheric 3D billowing dust puff grounded to night & day lighting!
		vec3 wn = normalize(v_wnrm);
		vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
		float ndv = clamp(dot(wn, vw), 0.0, 1.0);
		float top_l = clamp(dot(wn, normalize(vec3(-0.35, 0.85, 0.35))) * 0.5 + 0.5, 0.0, 1.0);
		float soft = pow(smoothstep(0.14, 0.78, ndv), 1.4) * smoothstep(0.24, 0.82, v_heat);
		float a = clamp(soft * v_alpha * 0.46 * power, 0.0, 0.52);
		vec3 dust_rgb = mix(edge_color * 0.24, core_color * 0.46, top_l) * (0.28 + w3_sky * 1.45);
		ALBEDO = dust_rgb * a;
		ALPHA = a;
		PREMUL_ALPHA_FACTOR = 1.0;
	}
}
