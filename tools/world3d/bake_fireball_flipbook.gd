extends SceneTree
## Bakes a 2048x2048 (8x8 frames of 256x256) GPU Navier-Stokes + Vorticity Confinement
## pyroclastic fireball explosion flipbook into res://assets/world3d/fx/fireball_burst_8x8.png.
## Channels:
##   R = incandescent blackbody temperature (white-gold ignition core -> blazing orange -> ruby embers)
##   G = turbulent flame-front / vorticity filament detail
##   B = dense billowing volcanic charcoal soot smoke (also drives 3D normal-gradient lighting)
##   A = crisp combined optical density with clean border fade
##
## Usage:
##   Godot --path . --audio-driver Dummy --resolution 128x128 --script res://tools/world3d/bake_fireball_flipbook.gd

const CELL := 256
const GRID := 8
const FRAMES := GRID * GRID
const SUBSTEPS := 4
const JACOBI_ITERS := 24
const OUT_PATH := "res://assets/world3d/fx/fireball_burst_8x8.png"

const GLSL_INJECT := """
#version 450
layout(local_size_x = 16, local_size_y = 16, local_size_z = 1) in;
layout(rgba32f, set = 0, binding = 0) uniform image2D vel_in;
layout(rgba32f, set = 0, binding = 1) uniform image2D vel_out;
layout(rgba32f, set = 0, binding = 2) uniform image2D mat_in;
layout(rgba32f, set = 0, binding = 3) uniform image2D mat_out;
layout(push_constant, std430) uniform Params {
	float dt;
	float sim_t;
	float step_idx;
	float total_steps;
} p;

float h21(vec2 x) {
	x = fract(x * vec2(123.34, 456.21));
	x += dot(x, x + 45.32);
	return fract(x.x * x.y);
}

float n2(vec2 x) {
	vec2 i = floor(x);
	vec2 f = fract(x);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(mix(h21(i), h21(i + vec2(1, 0)), u.x), mix(h21(i + vec2(0, 1)), h21(i + vec2(1, 1)), u.x), u.y);
}

float fbm(vec2 x) {
	float v = n2(x) * 0.50;
	x = mat2(0.8, 0.6, -0.6, 0.8) * x * 2.07 + vec2(7.3, 4.1);
	v += n2(x) * 0.27;
	x = mat2(0.8, 0.6, -0.6, 0.8) * x * 2.05 + vec2(13.9, 9.7);
	v += n2(x) * 0.14;
	x = mat2(0.8, 0.6, -0.6, 0.8) * x * 2.03 + vec2(21.4, 15.2);
	v += n2(x) * 0.09;
	return v;
}

// Divergence-free 2D curl-noise velocity field (survives Navier-Stokes pressure projection 100%!)
vec2 curl_field(vec2 uv, float t) {
	float eps = 0.008;
	vec2 q = uv * 9.5 + vec2(3.4, -t * 1.6);
	float pR = fbm(q + vec2(eps, 0.0));
	float pL = fbm(q - vec2(eps, 0.0));
	float pT = fbm(q + vec2(0.0, eps));
	float pB = fbm(q - vec2(0.0, eps));
	vec2 c1 = vec2(pT - pB, -(pR - pL)) / (2.0 * eps);

	vec2 q2 = uv * 21.0 + vec2(14.2, -t * 2.9);
	float qR = fbm(q2 + vec2(eps, 0.0));
	float qL = fbm(q2 - vec2(eps, 0.0));
	float qT = fbm(q2 + vec2(0.0, eps));
	float qB = fbm(q2 - vec2(0.0, eps));
	vec2 c2 = vec2(qT - qB, -(qR - qL)) / (2.0 * eps);
	return c1 * 0.68 + c2 * 0.32;
}

void main() {
	ivec2 ip = ivec2(gl_GlobalInvocationID.xy);
	ivec2 sz = imageSize(vel_in);
	if (ip.x >= sz.x || ip.y >= sz.y) return;

	vec2 uv = (vec2(ip) + 0.5) / vec2(sz);
	vec4 vel = imageLoad(vel_in, ip);
	vec4 mat = imageLoad(mat_in, ip);

	// Detonation origin slightly below center so pyroclastic plume billows upward cleanly inside frame!
	vec2 ctr = vec2(0.50, 0.58);
	vec2 d = uv - ctr;
	float r = length(d);
	vec2 rdir = r > 0.0005 ? (d / r) : vec2(0.0, -1.0);
	float ang = atan(d.y, d.x);

	float life = p.step_idx / max(p.total_steps, 1.0);
	// Very fast explosive ignition (first 8% of frames) + short burning core sustain (first 20%).
	float blast_env = exp(-life * 34.0);
	float core_env = exp(-life * 16.0) * smoothstep(0.24, 0.0, life);

	float n_ang = fbm(vec2(cos(ang) * 3.2 + 4.1, sin(ang) * 3.2 + 8.3));
	float n_cell = fbm(uv * 16.5 + vec2(p.sim_t * 1.4, -p.sim_t * 2.1));
	float n_fine = fbm(uv * 32.0 + vec2(-p.sim_t * 2.8, p.sim_t * 1.9));
	float ridge = 1.0 - abs(n_cell * 2.0 - 1.0);

	// Ongoing multi-scale divergence-free curl turbulence (keeps fire & smoke actively churning, rolling & shredding!)
	vec2 curl_v = curl_field(uv, p.sim_t);
	// Asymmetric chaotic blast (4 big irregular erupting plumes + fine shear tearing — ZERO symmetrical star!)
	float jets = 0.0;
	const float j_ang[5] = float[](-2.35, -1.78, -1.24, -0.32, 2.45);
	const float j_str[5] = float[](1.45, 1.85, 1.60, 1.15, 0.90);
	const float j_wid[5] = float[](9.5, 13.0, 11.0, 15.0, 10.0);
	for (int k = 0; k < 5; k++) {
		float da = atan(sin(ang - j_ang[k]), cos(ang - j_ang[k]));
		jets += exp(-da * da * j_wid[k]) * j_str[k];
	}

	float r_warp = r + (n_ang - 0.5) * 0.085 + (n_cell - 0.5) * 0.055;
	float core_mask = exp(-r_warp * r_warp / 0.0048);
	float lobe_mask = exp(-pow(r_warp - 0.062, 2.0) / 0.0032) * (0.28 + 0.85 * jets);

	float kick = (0.36 + 0.52 * jets) * lobe_mask + 0.28 * core_mask;
	vel.xy += (rdir * kick + vec2(0.0, -0.32) * core_mask) * blast_env * 0.42;

	// Strong continuous vortex stirring keeps the rolling mushroom billows alive all the way through frame 63!
	float active_mass = clamp(mat.x * 0.85 + mat.y * 0.75 + mat.z * 0.85, 0.0, 1.0);
	vel.xy += curl_v * (0.095 * blast_env + 0.048 * active_mass) * p.dt * 22.0;

	// High-contrast patchy ignition (creates blazing molten veins tearing inside dark billowing charcoal soot!).
	float patchy = smoothstep(0.28, 0.78, n_cell * 0.58 + n_fine * 0.42);
	float t_add = (core_mask * (0.45 + 1.15 * ridge) + lobe_mask * patchy * 1.10) * blast_env * 0.82;
	float f_add = (core_mask * (0.40 + 0.90 * patchy) + lobe_mask * pow(max(patchy, 0.001), 1.6) * 1.05) * core_env * 0.58;
	float s_add = (lobe_mask * (0.36 + 0.72 * (1.0 - patchy)) + core_mask * 0.14) * core_env * 0.26;

	mat.x = min(mat.x + t_add, 2.6);
	mat.y = min(mat.y + f_add, 2.0);
	mat.z = min(mat.z + s_add, 2.4);

	// Buoyancy lifts the hot fireball & curls smoke upward without hitting top border!
	float buoy = mat.x * 0.42 + mat.y * 0.24 + mat.z * 0.12;
	vel.y -= buoy * p.dt * 0.68;

	// Balanced drag: explosive initial snap, then fluid rolling curl motion continues through late smoke!
	vel.xy *= exp(-p.dt * mix(1.45, 1.95, life));

	// Soft radial containment so ZERO fire or smoke ever touches the square tile boundaries!
	float dist_edge = length((uv - vec2(0.50, 0.48)) * vec2(1.06, 1.04));
	float contain = 1.0 - smoothstep(0.35, 0.46, dist_edge);
	vel.xy *= contain;
	mat.xyz *= mix(0.86, 1.0, contain);

	imageStore(vel_out, ip, vel);
	imageStore(mat_out, ip, mat);
}
"""

const GLSL_VORTICITY := """
#version 450
layout(local_size_x = 16, local_size_y = 16, local_size_z = 1) in;
layout(rgba32f, set = 0, binding = 0) uniform image2D vel_in;
layout(rgba32f, set = 0, binding = 1) uniform image2D vel_out;
layout(push_constant, std430) uniform Params {
	float dt;
	float sim_t;
	float step_idx;
	float total_steps;
} p;

vec2 v_at(ivec2 ip, ivec2 sz) {
	return imageLoad(vel_in, clamp(ip, ivec2(0), sz - ivec2(1))).xy;
}

float curl_at(ivec2 ip, ivec2 sz) {
	float vR = v_at(ip + ivec2(1, 0), sz).y;
	float vL = v_at(ip - ivec2(1, 0), sz).y;
	float uT = v_at(ip + ivec2(0, 1), sz).x;
	float uB = v_at(ip - ivec2(0, 1), sz).x;
	return 0.5 * ((vR - vL) - (uT - uB));
}

void main() {
	ivec2 ip = ivec2(gl_GlobalInvocationID.xy);
	ivec2 sz = imageSize(vel_in);
	if (ip.x >= sz.x || ip.y >= sz.y) return;

	vec4 vel = imageLoad(vel_in, ip);
	float cC = curl_at(ip, sz);
	float cL = abs(curl_at(ip - ivec2(1, 0), sz));
	float cR = abs(curl_at(ip + ivec2(1, 0), sz));
	float cB = abs(curl_at(ip - ivec2(0, 1), sz));
	float cT = abs(curl_at(ip + ivec2(0, 1), sz));

	vec2 grad = vec2(cR - cL, cT - cB);
	float gl = length(grad) + 1e-5;
	vec2 n = grad / gl;
	// Strong vorticity confinement rolls shear edges into authentic Diablo 4 pyroclastic curls!
	vec2 f_vort = vec2(n.y, -n.x) * cC * 28.0;
	vel.xy += clamp(f_vort * p.dt, vec2(-0.18), vec2(0.18));
	vel.z = cC;

	imageStore(vel_out, ip, vel);
}
"""

const GLSL_DIVERGENCE := """
#version 450
layout(local_size_x = 16, local_size_y = 16, local_size_z = 1) in;
layout(rgba32f, set = 0, binding = 0) uniform image2D vel_in;
layout(rgba32f, set = 0, binding = 1) uniform image2D mat_in;
layout(rgba32f, set = 0, binding = 2) uniform image2D pres_out;
layout(push_constant, std430) uniform Params {
	float dt;
	float sim_t;
	float step_idx;
	float total_steps;
} p;

void main() {
	ivec2 ip = ivec2(gl_GlobalInvocationID.xy);
	ivec2 sz = imageSize(vel_in);
	if (ip.x >= sz.x || ip.y >= sz.y) return;

	vec2 vL = imageLoad(vel_in, clamp(ip - ivec2(1, 0), ivec2(0), sz - ivec2(1))).xy;
	vec2 vR = imageLoad(vel_in, clamp(ip + ivec2(1, 0), ivec2(0), sz - ivec2(1))).xy;
	vec2 vB = imageLoad(vel_in, clamp(ip - ivec2(0, 1), ivec2(0), sz - ivec2(1))).xy;
	vec2 vT = imageLoad(vel_in, clamp(ip + ivec2(0, 1), ivec2(0), sz - ivec2(1))).xy;
	float div = 0.5 * ((vR.x - vL.x) + (vT.y - vB.y));

	// Subtle initial combustion expansion only during the first 10% of the blast.
	vec4 mat = imageLoad(mat_in, ip);
	float life = p.step_idx / max(p.total_steps, 1.0);
	float expand = mat.y * mat.x * 0.0045 * exp(-life * 16.0);
	div -= expand;

	imageStore(pres_out, ip, vec4(0.0, div, 0.0, 0.0));
}
"""

const GLSL_JACOBI := """
#version 450
layout(local_size_x = 16, local_size_y = 16, local_size_z = 1) in;
layout(rgba32f, set = 0, binding = 0) uniform image2D pres_in;
layout(rgba32f, set = 0, binding = 1) uniform image2D pres_out;

void main() {
	ivec2 ip = ivec2(gl_GlobalInvocationID.xy);
	ivec2 sz = imageSize(pres_in);
	if (ip.x >= sz.x || ip.y >= sz.y) return;

	float pL = imageLoad(pres_in, clamp(ip - ivec2(1, 0), ivec2(0), sz - ivec2(1))).x;
	float pR = imageLoad(pres_in, clamp(ip + ivec2(1, 0), ivec2(0), sz - ivec2(1))).x;
	float pB = imageLoad(pres_in, clamp(ip - ivec2(0, 1), ivec2(0), sz - ivec2(1))).x;
	float pT = imageLoad(pres_in, clamp(ip + ivec2(0, 1), ivec2(0), sz - ivec2(1))).x;
	float div = imageLoad(pres_in, ip).y;
	float p_new = (pL + pR + pB + pT - div) * 0.25;
	imageStore(pres_out, ip, vec4(p_new, div, 0.0, 0.0));
}
"""

const GLSL_PROJECT := """
#version 450
layout(local_size_x = 16, local_size_y = 16, local_size_z = 1) in;
layout(rgba32f, set = 0, binding = 0) uniform image2D vel_in;
layout(rgba32f, set = 0, binding = 1) uniform image2D pres_in;
layout(rgba32f, set = 0, binding = 2) uniform image2D vel_out;

void main() {
	ivec2 ip = ivec2(gl_GlobalInvocationID.xy);
	ivec2 sz = imageSize(vel_in);
	if (ip.x >= sz.x || ip.y >= sz.y) return;

	vec4 vel = imageLoad(vel_in, ip);
	float pL = imageLoad(pres_in, clamp(ip - ivec2(1, 0), ivec2(0), sz - ivec2(1))).x;
	float pR = imageLoad(pres_in, clamp(ip + ivec2(1, 0), ivec2(0), sz - ivec2(1))).x;
	float pB = imageLoad(pres_in, clamp(ip - ivec2(0, 1), ivec2(0), sz - ivec2(1))).x;
	float pT = imageLoad(pres_in, clamp(ip + ivec2(0, 1), ivec2(0), sz - ivec2(1))).x;
	vel.xy -= 0.5 * vec2(pR - pL, pT - pB);
	imageStore(vel_out, ip, vel);
}
"""

const GLSL_ADVECT := """
#version 450
layout(local_size_x = 16, local_size_y = 16, local_size_z = 1) in;
layout(rgba32f, set = 0, binding = 0) uniform image2D vel_in;
layout(rgba32f, set = 0, binding = 1) uniform image2D mat_in;
layout(rgba32f, set = 0, binding = 2) uniform image2D vel_out;
layout(rgba32f, set = 0, binding = 3) uniform image2D mat_out;
layout(push_constant, std430) uniform Params {
	float dt;
	float sim_t;
	float step_idx;
	float total_steps;
} p;

vec4 bilerp_vel(vec2 pos, ivec2 sz) {
	vec2 c = clamp(pos - 0.5, vec2(0.0), vec2(sz) - 1.001);
	ivec2 i0 = ivec2(floor(c));
	vec2 f = fract(c);
	vec4 a = imageLoad(vel_in, i0);
	vec4 b = imageLoad(vel_in, min(i0 + ivec2(1, 0), sz - ivec2(1)));
	vec4 d = imageLoad(vel_in, min(i0 + ivec2(0, 1), sz - ivec2(1)));
	vec4 e = imageLoad(vel_in, min(i0 + ivec2(1, 1), sz - ivec2(1)));
	return mix(mix(a, b, f.x), mix(d, e, f.x), f.y);
}

vec4 bilerp_mat(vec2 pos, ivec2 sz) {
	vec2 c = clamp(pos - 0.5, vec2(0.0), vec2(sz) - 1.001);
	ivec2 i0 = ivec2(floor(c));
	vec2 f = fract(c);
	vec4 a = imageLoad(mat_in, i0);
	vec4 b = imageLoad(mat_in, min(i0 + ivec2(1, 0), sz - ivec2(1)));
	vec4 d = imageLoad(mat_in, min(i0 + ivec2(0, 1), sz - ivec2(1)));
	vec4 e = imageLoad(mat_in, min(i0 + ivec2(1, 1), sz - ivec2(1)));
	return mix(mix(a, b, f.x), mix(d, e, f.x), f.y);
}

void main() {
	ivec2 ip = ivec2(gl_GlobalInvocationID.xy);
	ivec2 sz = imageSize(vel_in);
	if (ip.x >= sz.x || ip.y >= sz.y) return;

	vec2 pos = vec2(ip) + 0.5;
	vec4 v0 = imageLoad(vel_in, ip);
	vec2 mid_pos = pos - v0.xy * p.dt * float(sz.x) * 0.5;
	vec2 v_mid = bilerp_vel(mid_pos, sz).xy;
	vec2 prev_pos = pos - v_mid * p.dt * float(sz.x);

	vec4 v_adv = bilerp_vel(prev_pos, sz);
	vec4 m_adv = bilerp_mat(prev_pos, sz);

	float life = p.step_idx / max(p.total_steps, 1.0);
	float temp = max(m_adv.x, 0.0);
	float fuel = max(m_adv.y, 0.0);
	float soot = max(m_adv.z, 0.0);

	// Combustion converts fiery fuel pockets into roaring plasma crevices + dense curling volcanic charcoal soot!
	float react = min(fuel, temp * 0.72) * p.dt * 7.2;
	fuel = max(fuel - react, 0.0);
	temp += react * 1.48;
	soot += react * 1.15;

	// Turbulent spatial variation in cooling & dissipation shreds the late plume into authentic wispy tendrils!
	vec2 uv_p = pos / vec2(sz);
	float t_var = 0.5 + 0.5 * sin(uv_p.x * 29.0 + sin(uv_p.y * 23.0 + p.sim_t * 3.1)) * cos(uv_p.y * 31.0 - p.sim_t * 2.4);
	float cool_rate = mix(1.45, 4.65, life) * (0.72 + 0.65 * t_var) + (1.0 - smoothstep(0.18, 0.90, temp)) * 1.95;
	temp *= exp(-p.dt * cool_rate);

	// Smoke tears open into curling wispy ribbons in the second half instead of sitting as a flat blob!
	float smoke_diss = mix(0.26, 3.80, smoothstep(0.38, 1.0, life)) * (0.55 + 1.15 * t_var);
	soot *= exp(-p.dt * smoke_diss);

	// Vorticity-sharp flame ridge channel for razor-crisp licking tendrils!
	float vort_mag = clamp(abs(v0.z) * 5.2, 0.0, 1.0);
	float ridge = clamp(fuel * 0.95 + vort_mag * smoothstep(0.04, 0.40, temp + soot * 0.35) * 0.85, 0.0, 1.5);

	imageStore(vel_out, ip, vec4(v_adv.xy, v0.z, 0.0));
	imageStore(mat_out, ip, vec4(temp, fuel, soot, ridge));
}
"""


func _initialize() -> void:
	_bake.call_deferred()


func _compile(rd: RenderingDevice, src: String, label: String) -> Dictionary:
	var ssrc := RDShaderSource.new()
	ssrc.source_compute = src
	var spirv := rd.shader_compile_spirv_from_source(ssrc)
	if spirv.compile_error_compute != "":
		push_error("Shader compile error (%s): %s" % [label, spirv.compile_error_compute])
		quit(1)
		return {}
	var sh := rd.shader_create_from_spirv(spirv)
	var pipe := rd.compute_pipeline_create(sh)
	return {"shader": sh, "pipe": pipe}


func _make_tex(rd: RenderingDevice) -> RID:
	var fmt := RDTextureFormat.new()
	fmt.width = CELL
	fmt.height = CELL
	fmt.format = RenderingDevice.DATA_FORMAT_R32G32B32A32_SFLOAT
	fmt.usage_bits = RenderingDevice.TEXTURE_USAGE_STORAGE_BIT | RenderingDevice.TEXTURE_USAGE_CAN_COPY_FROM_BIT | RenderingDevice.TEXTURE_USAGE_CAN_UPDATE_BIT
	var zero := PackedByteArray()
	zero.resize(CELL * CELL * 16)
	zero.fill(0)
	return rd.texture_create(fmt, RDTextureView.new(), [zero])


func _make_set(rd: RenderingDevice, shader: RID, texs: Array[RID]) -> RID:
	var uniforms: Array[RDUniform] = []
	for i in texs.size():
		var u := RDUniform.new()
		u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
		u.binding = i
		u.add_id(texs[i])
		uniforms.append(u)
	return rd.uniform_set_create(uniforms, shader, 0)


func _dispatch(rd: RenderingDevice, pipe: RID, uset: RID, pc: PackedByteArray = PackedByteArray()) -> void:
	var cl := rd.compute_list_begin()
	rd.compute_list_bind_compute_pipeline(cl, pipe)
	rd.compute_list_bind_uniform_set(cl, uset, 0)
	if not pc.is_empty():
		rd.compute_list_set_push_constant(cl, pc, pc.size())
	rd.compute_list_dispatch(cl, CELL / 16, CELL / 16, 1)
	rd.compute_list_end()


func _bake() -> void:
	var t0 := Time.get_ticks_msec()
	var rd := RenderingServer.create_local_rendering_device()
	if rd == null:
		push_error("Could not create local RenderingDevice (run without --headless)!")
		quit(1)
		return

	var p_inj := _compile(rd, GLSL_INJECT, "inject")
	var p_vor := _compile(rd, GLSL_VORTICITY, "vorticity")
	var p_div := _compile(rd, GLSL_DIVERGENCE, "divergence")
	var p_jac := _compile(rd, GLSL_JACOBI, "jacobi")
	var p_prj := _compile(rd, GLSL_PROJECT, "project")
	var p_adv := _compile(rd, GLSL_ADVECT, "advect")

	var vel_a := _make_tex(rd)
	var vel_b := _make_tex(rd)
	var pres_a := _make_tex(rd)
	var pres_b := _make_tex(rd)
	var mat_a := _make_tex(rd)
	var mat_b := _make_tex(rd)

	var u_inj := _make_set(rd, p_inj.shader, [vel_a, vel_b, mat_a, mat_b])
	var u_vor := _make_set(rd, p_vor.shader, [vel_b, vel_a])
	var u_div := _make_set(rd, p_div.shader, [vel_a, mat_b, pres_a])
	var u_jac_ab := _make_set(rd, p_jac.shader, [pres_a, pres_b])
	var u_jac_ba := _make_set(rd, p_jac.shader, [pres_b, pres_a])
	var u_prj := _make_set(rd, p_prj.shader, [vel_a, pres_a, vel_b])
	var u_adv := _make_set(rd, p_adv.shader, [vel_b, mat_b, vel_a, mat_a])

	var atlas := Image.create(CELL * GRID, CELL * GRID, false, Image.FORMAT_RGBA8)
	atlas.fill(Color(0, 0, 0, 0))

	var total_steps := float(FRAMES * SUBSTEPS)
	var dt := 0.0085
	var sim_t := 0.0
	var step_idx := 0.0

	for f in FRAMES:
		for _sub in SUBSTEPS:
			var pc := PackedFloat32Array([dt, sim_t, step_idx, total_steps]).to_byte_array()
			_dispatch(rd, p_inj.pipe, u_inj, pc)
			_dispatch(rd, p_vor.pipe, u_vor, pc)
			_dispatch(rd, p_div.pipe, u_div, pc)
			for _j in JACOBI_ITERS / 2:
				_dispatch(rd, p_jac.pipe, u_jac_ab)
				_dispatch(rd, p_jac.pipe, u_jac_ba)
			_dispatch(rd, p_prj.pipe, u_prj)
			_dispatch(rd, p_adv.pipe, u_adv, pc)
			sim_t += dt
			step_idx += 1.0
		rd.submit()
		rd.sync()

		var raw := rd.texture_get_data(mat_a, 0)
		var flts := raw.to_float32_array()
		var tb := PackedByteArray()
		tb.resize(CELL * CELL * 4)
		var life_f := float(f) / float(FRAMES - 1)
		var end_fade := 1.0 - smoothstep(0.84, 1.0, life_f)

		for y in CELL:
			var fy := (float(y) + 0.5) / float(CELL)
			for x in CELL:
				var fx := (float(x) + 0.5) / float(CELL)
				var d_rad := Vector2(fx - 0.5, fy - 0.5).length()
				var edge := clampf(1.0 - smoothstep(0.40, 0.49, d_rad), 0.0, 1.0)
				var i4 := (y * CELL + x) * 4
				var temp := flts[i4 + 0]
				var soot := flts[i4 + 2]
				var ridge := flts[i4 + 3]

				var r_val := clampf(temp / 1.35, 0.0, 1.0) * edge * end_fade
				var g_val := clampf(ridge / 0.85, 0.0, 1.0) * edge * end_fade
				# Wide dynamic range for soot so internal billowing cauliflower topography NEVER clips flat!
				var b_val := clampf(pow(clampf(soot / 1.55, 0.0, 1.0), 0.85), 0.0, 1.0) * edge * end_fade
				var dens := maxf(smoothstep(0.015, 0.24, temp * 1.25 + ridge * 0.45), smoothstep(0.020, 0.34, soot * 1.05))
				var a_val := clampf(dens * edge * end_fade, 0.0, 1.0)

				tb[i4 + 0] = int(roundf(r_val * 255.0))
				tb[i4 + 1] = int(roundf(g_val * 255.0))
				tb[i4 + 2] = int(roundf(b_val * 255.0))
				tb[i4 + 3] = int(roundf(a_val * 255.0))

		var tile := Image.create_from_data(CELL, CELL, false, Image.FORMAT_RGBA8, tb)
		var gx := (f % GRID) * CELL
		var gy := (f / GRID) * CELL
		atlas.blit_rect(tile, Rect2i(0, 0, CELL, CELL), Vector2i(gx, gy))

	var abs_out := ProjectSettings.globalize_path(OUT_PATH)
	DirAccess.make_dir_recursive_absolute(abs_out.get_base_dir())
	var err := atlas.save_png(abs_out)
	var ms := Time.get_ticks_msec() - t0
	print("FIREBALL_FLIPBOOK_BAKED ok=%s ms=%d path=%s" % [str(err == OK), ms, OUT_PATH])

	for rid: RID in [u_inj, u_vor, u_div, u_jac_ab, u_jac_ba, u_prj, u_adv,
			p_inj.pipe, p_vor.pipe, p_div.pipe, p_jac.pipe, p_prj.pipe, p_adv.pipe,
			p_inj.shader, p_vor.shader, p_div.shader, p_jac.shader, p_prj.shader, p_adv.shader,
			vel_a, vel_b, pres_a, pres_b, mat_a, mat_b]:
		rd.free_rid(rid)
	rd.free()
	quit(0 if err == OK else 1)
