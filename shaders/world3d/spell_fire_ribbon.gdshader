shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Sculpted 3D Liquid-Fire & Plasma Vortex Ribbons (CombatFx, S5-22, v8).
// Drives real curved 3D ribbon meshes across 3 cinematic modes:
//   mode 0.0 = Flamestrike 6-strand helical tornado fire ribbons whipping upward out of the cracked earth!
//   mode 1.0 = Meteor 4-strand supersonic aerodynamic plasma & fire ribbons peeling off the Mach-20 hood!
//   mode 2.0 = Meteor 6-strand arching volcanic lava-fountain eruption arcs bursting out of the crater!
// High-speed fluid erosion carves razor-sharp tearing liquid-fire filaments with ZERO hard polygon edges!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.80);
uniform vec3 mid_color : source_color = vec3(1.0, 0.38, 0.03);
uniform vec3 edge_color : source_color = vec3(0.68, 0.06, 0.01);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;
instance uniform float mode = 0.0;

varying vec2 v_uv;
varying float v_strand;
varying vec3 v_wnrm;
varying vec3 v_wpos;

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

float fbm2(vec2 p) {
	return vnoise2(p) * 0.54 + vnoise2(p * 2.15 + vec2(4.3, -5.7)) * 0.30 + vnoise2(p * 4.4 + vec2(-6.1, 3.9)) * 0.16;
}

void vertex() {
	v_uv = UV;
	v_strand = COLOR.r;
	vec3 p = VERTEX;
	vec3 n = NORMAL;

	if (mode < 0.5) {
		// MODE 0: Flamestrike 6-strand swirling tornado vortex ribbons!
		// Fast upward eruption (0..0.18), sustained furious spiral rotation, organic top-out burnout!
		float erupt = clamp(pow(life_u / 0.18, 0.68), 0.0, 1.0);
		float spin = age * (4.6 + 1.4 * v_strand) + phase * 6.2831853;
		float cs = cos(spin);
		float sn = sin(spin);
		// Subtle organic sinusoidal flutter whipping along the tall fire ribbons!
		float sway = sin(UV.x * 9.0 - age * 14.0 + v_strand * 6.283) * 0.09 * UV.x;
		float r_pulse = (0.86 + 0.20 * sin(age * 8.5 + UV.x * 5.0 + v_strand * 6.283)) * mix(0.65, 1.0, erupt);
		vec3 rp = vec3((p.x * cs - p.z * sn) * r_pulse + sway, p.y * erupt, (p.x * sn + p.z * cs) * r_pulse + sway * 0.7);
		vec3 rn = normalize(vec3(n.x * cs - n.z * sn, n.y, n.x * sn + n.z * cs));
		p = rp;
		n = rn;
	} else if (mode < 1.5) {
		// MODE 1: Meteor asymmetric turbulent supersonic fire ribbons whipping organically off the rock!
		float spin = age * (6.2 + 2.8 * v_strand) + phase * 6.2831853;
		float cs = cos(spin);
		float sn = sin(spin);
		float turb_x = sin(UV.x * 8.5 - age * 22.0 + v_strand * 9.4) * 0.11 * UV.x;
		float turb_y = cos(UV.x * 10.2 - age * 19.0 + v_strand * 6.1) * 0.11 * UV.x;
		vec3 rp = vec3(p.x * cs - p.y * sn + turb_x, p.x * sn + p.y * cs + turb_y, p.z);
		vec3 rn = normalize(vec3(n.x * cs - n.y * sn, n.x * sn + n.y * cs, n.z));
		p = rp;
		n = rn;
	} else {
		// MODE 2: Meteor 6-strand arching volcanic lava-fountain eruption arcs bursting out of the crater!
		float bu = clamp(life_u, 0.0, 1.0);
		float expand = 0.28 + 0.85 * pow(bu, 0.45);
		float droop = -0.35 * bu * bu * UV.x;
		p = vec3(p.x * expand, max(p.y * expand + droop, 0.02), p.z * expand);
	}

	VERTEX = p;
	v_wpos = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(n, 0.0)).xyz);
}

void fragment() {
	if (life_u <= 0.002 || life_u >= 0.998) {
		discard;
	}
	float u = v_uv.x; // 0 = origin (ground / asteroid nose / crater) -> 1 = sweeping tip!
	float v = v_uv.y; // 0..1 across ribbon width
	float across = abs(v * 2.0 - 1.0);

	// High-speed fluid flow & domain-warped tearing flame tongues along each 3D ribbon!
	float speed = mode < 0.5 ? 4.8 : (mode < 1.5 ? 8.5 : 4.2);
	vec2 np = vec2(u * 4.8 - age * speed + v_strand * 7.3 + phase * 11.0, v * 3.4 + v_strand * 5.1);
	vec2 warp = vec2(fbm2(np + vec2(2.3, 4.1)), fbm2(np * 1.35 - vec2(age * 2.6, 6.7))) - 0.5;
	float n1 = fbm2(np + warp * 1.65);
	float n2 = fbm2(np * 2.4 - warp * 1.2 + vec2(-age * 3.2, 3.7));
	float filament = pow(max(1.0 - abs(n1 * 2.0 - 1.0), 0.0001), 2.8);

	// Soft feathered tearing flame edges (strong organic fluid breakup — ZERO rigid geometric ribbons!)
	float edge_jitter = (n1 - 0.5) * 0.82 + (n2 - 0.5) * 0.44;
	float width_mask = 1.0 - smoothstep(0.10, 0.94, across + edge_jitter * 0.72);

	// Clean organic head & tip fade + per-mode lifecycle progression
	float len_mask = smoothstep(0.0, 0.08, u) * (1.0 - smoothstep(0.62, 1.0, u + (n1 - 0.5) * 0.34));
	float env = 1.0;
	if (mode < 0.5) {
		// Flamestrike: fuel cuts off cleanly from ground up during final 0.55s!
		float bot_cut = smoothstep(0.68, 0.98, life_u);
		float cut_m = smoothstep(bot_cut * 0.85, bot_cut * 0.85 + 0.24, u + (n1 - 0.5) * 0.20);
		env = smoothstep(0.0, 0.05, life_u) * (1.0 - smoothstep(0.84, 1.0, life_u)) * mix(1.0, cut_m, smoothstep(0.0, 0.12, bot_cut));
	} else if (mode < 1.5) {
		// Meteor slipstream: blazing during descent, whips away right after impact!
		env = smoothstep(0.0, 0.06, life_u) * (1.0 - smoothstep(0.86, 1.0, life_u));
	} else {
		// Lava fountain arcs: violent surge outward from crater, then breaks into glowing droplets & dies!
		float front = smoothstep(0.0, 0.14, life_u);
		float head_lim = 1.0 - smoothstep(min(life_u * 2.6, 1.0), min(life_u * 2.6 + 0.15, 1.05), u);
		float tail_cut = smoothstep(max(life_u - 0.28, 0.0) * 1.4, max(life_u - 0.28, 0.0) * 1.4 + 0.22, u + (n1 - 0.5) * 0.18);
		env = front * head_lim * tail_cut * (1.0 - smoothstep(0.68, 1.0, life_u));
	}

	float erode = mix(0.24, 0.62, u);
	float shape = width_mask * len_mask * smoothstep(erode, erode + 0.22, n1 * 0.62 + n2 * 0.38 + (1.0 - across) * 0.32) * env;
	if (shape < 0.015) {
		discard;
	}

	// Authentic blackbody liquid-fire color: razor-crisp incandescent gold centerline filament -> orange -> crimson edges!
	float center_hot = (1.0 - smoothstep(0.0, 0.55, across)) * (1.0 - smoothstep(0.10, 0.85, u));
	float heat = clamp(center_hot * 0.65 + filament * 0.58 + (1.0 - u) * 0.28 + (n2 - 0.5) * 0.24 - 0.14, 0.0, 1.18);
	vec3 col = mix(edge_color * 1.35, mid_color * 2.05, smoothstep(0.16, 0.52, heat));
	col = mix(col, mix(mid_color, core_color, 0.72) * 2.45, smoothstep(0.64, 0.90, heat));
	col = mix(col, core_color * 2.95, smoothstep(0.92, 1.14, heat));

	// Pure premultiplied emissive-dominant liquid fire (glows brilliantly over dark cobblestones & smoke!)
	float alpha = clamp(shape * 0.86, 0.0, 0.90);
	ALBEDO = col * shape * power;
	ALPHA = alpha * 0.42;
	PREMUL_ALPHA_FACTOR = 1.0;
}
