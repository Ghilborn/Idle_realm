shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 fluid-simulated pyroclastic explosion shader (CombatFx, S5-22, v9).
// Samples our 2048x2048 (8x8) GPU Navier-Stokes + Vorticity Confinement fluid flipbook:
//   R = incandescent blackbody temperature, G = vorticity flame-front ridges,
//   B = volcanic charcoal soot density, A = crisp fluid optical mask.
// Computes per-pixel 3D billowing cloud normals via 4-tap finite differences on the fluid density
// so dying internal firelight sculpts blazing molten highlights across rolling dark charcoal smoke!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

global uniform vec3 w3_sky;
global uniform float w3_voxel;

uniform sampler2D flipbook : filter_linear_mipmap, repeat_disable;
uniform vec3 core_color : source_color = vec3(1.0, 0.96, 0.82);
uniform vec3 mid_color : source_color = vec3(1.0, 0.44, 0.05);
uniform vec3 edge_color : source_color = vec3(0.78, 0.10, 0.015);
uniform vec3 smoke_color : source_color = vec3(0.042, 0.032, 0.036);

instance uniform float power = 1.0;
instance uniform float burst_u = 0.0;   // 0..1 explosion lifetime (~0.88s)
instance uniform float age = 0.0;
instance uniform float spread = 0.62;
instance uniform float phase = 0.0;

varying vec2 v_uv;
varying float v_u;
varying float v_layer;
varying float v_seed;
varying float v_flip_x;

vec4 sample_frame(vec2 cell_uv, float frame_idx) {
	float fi = clamp(frame_idx, 0.0, 63.0);
	float col = mod(fi, 8.0);
	float row = floor(fi / 8.0);
	// Keep 1px inset inside each 256x256 tile so bilinear filtering never bleeds across frames.
	vec2 inset = clamp(cell_uv, vec2(0.004), vec2(0.996));
	vec2 atlas_uv = (vec2(col, row) + inset) / 8.0;
	return texture(flipbook, atlas_uv);
}

vec4 sample_fluid(vec2 cell_uv, float u) {
	// Nonlinear Diablo 4 micro-timing: explosive fast frames 0..18, lingering curling smoke frames 18..63!
	float f_cont = pow(clamp(u, 0.0, 1.0), 0.78) * 62.0;
	float f0 = floor(f_cont);
	float f1 = min(f0 + 1.0, 63.0);
	float frac = fract(f_cont);
	return mix(sample_frame(cell_uv, f0), sample_frame(cell_uv, f1), frac);
}

void vertex() {
	// INSTANCE_CUSTOM: x = azimuth [0..1], y = layer/tier [0..1], z = scale_mult [0.5..1.2], w = seed/delay [0..1]
	vec4 r = INSTANCE_CUSTOM;
	bool is_hero = r.y < 0.15;
	v_layer = r.y;
	v_seed = fract(r.w * 7.13 + phase);
	v_flip_x = (r.w > 0.5 && !is_hero) ? -1.0 : 1.0;

	float delay = is_hero ? 0.0 : (r.w * 0.055);
	float dur = is_hero ? 1.0 : (0.84 + 0.22 * r.z);
	float u = clamp((burst_u - delay) / max(dur, 0.1), 0.0, 1.0);
	v_u = u;

	float ang = r.x * 6.2831853 + phase * 6.2831853;
	float elev = mix(-0.08, 0.72, r.y);
	vec3 dir = normalize(vec3(cos(ang), elev, sin(ang)));

	float snap = 1.0 - exp(-u * 6.2);
	float dist = spread * (is_hero ? 0.0 : ((0.14 + 0.34 * r.y) * snap));
	float rise = spread * (is_hero ? 0.20 : (0.14 + 0.36 * r.y)) * pow(max(u, 0.0001), 0.85);
	vec3 local_pos = dir * dist + vec3(0.0, rise, 0.0);

	// Compact hero footprint expanding quickly on detonation then swelling gently as smoke curls upward.
	float grow = mix(0.62, 1.38, pow(max(u, 0.0001), 0.36));
	float sz = spread * (is_hero ? 1.32 : (0.82 + 0.38 * r.z)) * grow;

	// Slight organic tilt per side lobe so the multi-layer explosion reads truly 3D from isometric camera!
	float tilt = is_hero ? ((phase - 0.5) * 0.22) : ((r.x - 0.5) * 1.15);
	float cs = cos(tilt);
	float sn = sin(tilt);
	vec2 q = VERTEX.xy;
	vec2 rq = vec2(q.x * cs - q.y * sn, q.x * sn + q.y * cs);

	vec4 view_pos = VIEW_MATRIX * MODEL_MATRIX * vec4(local_pos, 1.0);
	// Pull hero layer slightly toward camera so blazing core cuts crisply through backing billows.
	view_pos.z += is_hero ? 0.10 : ((r.y - 0.5) * 0.16);
	view_pos.xy += rq * sz;

	v_uv = vec2(q.x * 0.5 * v_flip_x + 0.5, 0.5 - q.y * 0.5);
	POSITION = PROJECTION_MATRIX * view_pos;
	VERTEX = view_pos.xyz;
}

void fragment() {
	if (v_u <= 0.001 || v_u >= 0.999) {
		discard;
	}
	vec2 uv = v_uv;
	if (w3_voxel > 0.0) {
		float st = clamp(w3_voxel * 0.65, 0.015, 0.045);
		uv = floor(uv / st) * st + st * 0.5;
	}

	vec4 s = sample_fluid(uv, v_u);
	if (s.a < 0.012) {
		discard;
	}

	float temp = s.r;
	float ridge = s.g;
	float soot = s.b;
	float dens = s.a;

	// 4-tap finite-difference 3D normal on the simulated fluid smoke/density topography!
	// This is how Diablo 4 & Houdini Pyro flipbooks get sculpted 3D cauliflower clouds lit from within!
	float eps = 0.014;
	float sR = sample_fluid(uv + vec2(eps, 0.0), v_u).b;
	float sL = sample_fluid(uv - vec2(eps, 0.0), v_u).b;
	float sD = sample_fluid(uv + vec2(0.0, eps), v_u).b;
	float sU = sample_fluid(uv - vec2(0.0, eps), v_u).b;
	vec3 nrm = normalize(vec3((sL - sR) * 5.2, (sD - sU) * 5.2, 0.52));

	// Vector from this pixel toward the blazing detonation heart (0.50, 0.58) in flipbook space.
	vec2 to_heart = vec2(0.50, 0.58) - uv;
	float dist_heart = length(to_heart);
	vec3 heart_dir = normalize(vec3(to_heart.x, -to_heart.y, 0.32));

	// 1. Sculpted dark volcanic charcoal soot with cool night sky top-rim & blazing internal-fire backlighting!
	float sky_l = clamp(dot(nrm, normalize(vec3(-0.32, 0.85, 0.42))) * 0.55 + 0.45, 0.0, 1.0);
	float face_fire = clamp(dot(nrm, heart_dir) * 0.65 + 0.35, 0.0, 1.0);
	float ember_decay = exp(-v_u * 3.8) * (1.0 - smoothstep(0.42, 0.82, v_u));
	float backlit_mask = face_fire * exp(-dist_heart * 3.2) * (0.35 + 0.85 * ridge) * ember_decay;

	vec3 soot_rgb = smoke_color * (0.28 + 0.82 * sky_l) + w3_sky * (0.10 + 0.22 * sky_l);
	// Blazing molten orange-crimson firelight scattering through the undersides & crevices of the dark smoke!
	vec3 internal_glow = mix(edge_color * 1.65, mid_color * 2.45, clamp(backlit_mask * 1.75, 0.0, 1.0)) * backlit_mask * 1.95;
	soot_rgb += internal_glow;

	// 2. Physically-inspired AgX blackbody fire ramp (rich Diablo 4 fiery tangerine-orange wrapping a crisp white-gold core!).
	float heat = clamp(temp * 1.18 + ridge * 0.44 * smoothstep(0.06, 0.45, temp), 0.0, 1.50);
	vec3 fire_rgb = mix(edge_color * 1.55, mid_color * 2.15, smoothstep(0.12, 0.60, heat));
	fire_rgb = mix(fire_rgb, core_color * 2.35, smoothstep(0.84, 1.32, heat));
	// Crisp single-beat ignition punch in the very first 0.05s (Diablo 4 kinetic snap without washing out peak flame!).
	float ignite_snap = exp(-v_u * 30.0) * smoothstep(0.45, 0.98, heat);
	fire_rgb += core_color * ignite_snap * 1.15;

	// High-contrast blend: blazing fire cuts crisply through thick dark charcoal smoke!
	float fire_w = smoothstep(0.14, 0.62, heat) * (1.0 - smoothstep(0.56, 0.92, v_u));
	float soot_w = clamp(smoothstep(0.05, 0.42, soot) * dens * 0.92, 0.0, 0.92);
	float fade = smoothstep(0.0, 0.02, v_u) * (1.0 - smoothstep(0.76, 1.0, v_u));

	float a_fire = clamp(fire_w * dens * fade * 0.96, 0.0, 0.96);
	float a_soot = clamp(soot_w * fade * (v_layer < 0.15 ? 0.90 : 0.72), 0.0, 0.90);

	// Premultiplied alpha: fire glows brightly while dark soot physically occludes night cobblestones behind!
	vec3 premul = fire_rgb * a_fire + (1.0 - a_fire * 0.88) * (soot_rgb * a_soot);
	float alpha = a_fire + (1.0 - a_fire) * a_soot;

	float vis = clamp(power, 0.0, 1.5);
	ALBEDO = premul * vis;
	ALPHA = clamp(alpha * min(vis, 1.0), 0.0, 0.98);
	PREMUL_ALPHA_FACTOR = 1.0;
}
