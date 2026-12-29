shader_type spatial;
// Ground-Up Corrupted Oasis Deep Blood-Garnet & Obsidian Crystal Shader (S5-14, v21).
// Rich dark wine-garnet translucent crystals with crisp beveled facet edges & subtle deep-crimson inner heart
// (matched directly to the subtle dark ruby crystals in the Corrupted Oasis reference art — ZERO neon scarlet!).
render_mode ambient_light_disabled, cull_back;

uniform vec3 obsidian_base : source_color = vec3(0.032, 0.006, 0.010);
uniform vec3 ruby_deep : source_color = vec3(0.28, 0.014, 0.024);
uniform vec3 ruby_core : source_color = vec3(0.76, 0.040, 0.055);
uniform vec3 ruby_edge : source_color = vec3(0.95, 0.18, 0.16);
uniform vec3 vein_violet : source_color = vec3(0.36, 0.024, 0.24);
uniform float pulse_speed = 1.55;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec3 local_pos;
varying float v_phase;
varying float v_hue_mix;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	local_pos = VERTEX;
	v_phase = INSTANCE_CUSTOM.x;
	v_hue_mix = INSTANCE_CUSTOM.y;
}

void fragment() {
	vec3 wn = normalize(world_nrm);
	float ndv = clamp(dot(wn, TO_CAMERA), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.3);
	float pulse = 0.74 + 0.26 * sin(TIME * pulse_speed + v_phase * 6.2831853);
	vec3 core_col = mix(vein_violet, ruby_core, clamp(v_hue_mix * 0.85 + 0.15, 0.0, 1.0));

	float ridge = clamp(length(fwidth(wn)) * 1.75, 0.0, 1.0);
	float tip = smoothstep(0.02, 0.28, local_pos.y);
	float plane_v = 0.30 + 0.70 * abs(sin(dot(wn, vec3(9.1, 13.7, 7.3))));
	float internal_fire = (0.10 + 0.62 * tip * plane_v + 0.40 * fres) * pulse;

	vec3 h_cam = normalize(TO_CAMERA + vec3(-0.38, 0.80, -0.28));
	float glass_glint = pow(max(dot(wn, h_cam), 0.0), 88.0) * 0.78;

	vec3 alb = mix(obsidian_base, ruby_deep * 0.52, tip * 0.50);
	vec3 em = core_col * internal_fire * 0.92 + ruby_edge * (ridge * 0.48 * (0.30 + 0.70 * tip) + glass_glint * 0.62);

	ALBEDO = alb;
	ROUGHNESS = 0.14;
	SPECULAR = 0.55;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	EMISSION = em;
}

void light() {
	vec3 c = min(LIGHT_COLOR * ATTENUATION, vec3(0.90)) / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c * 0.14;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0001), 96.0);
	SPECULAR_LIGHT += s * c * vec3(0.75, 0.24, 0.24);
}
