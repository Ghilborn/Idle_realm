shader_type spatial;
// Corrupted Oasis Jagged Obsidian & Deep Blood-Garnet Crystal Shader (S5-14, v22 pass 2).
// Dark glossy obsidian bases transitioning into razor-faceted deep blood-ruby & violet crystal tips
// with crisp specular ridge highlights and subtle pulsing internal crimson/violet heart!
render_mode ambient_light_disabled, cull_back;

uniform vec3 obsidian_base : source_color = vec3(0.024, 0.006, 0.012);
uniform vec3 ruby_deep : source_color = vec3(0.22, 0.012, 0.024);
uniform vec3 ruby_core : source_color = vec3(0.86, 0.048, 0.072);
uniform vec3 ruby_edge : source_color = vec3(1.00, 0.26, 0.24);
uniform vec3 vein_violet : source_color = vec3(0.44, 0.032, 0.34);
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
	float fres = pow(1.0 - ndv, 2.5);
	float pulse = 0.72 + 0.28 * sin(TIME * pulse_speed + v_phase * 6.2831853);
	vec3 core_col = mix(vein_violet, ruby_core, clamp(v_hue_mix * 0.80 + 0.16, 0.0, 1.0));

	float ridge = clamp(length(fwidth(wn)) * 2.15, 0.0, 1.0);
	float tip = smoothstep(0.06, 0.42, local_pos.y);
	float plane_v = 0.22 + 0.78 * abs(sin(dot(wn, vec3(9.1, 13.7, 7.3))));
	float internal_fire = (0.06 + 0.66 * tip * plane_v + 0.38 * fres) * pulse;

	vec3 h_cam = normalize(TO_CAMERA + vec3(-0.36, 0.78, -0.32));
	float glass_glint = pow(max(dot(wn, h_cam), 0.0), 108.0) * 0.95;

	vec3 alb = mix(obsidian_base, ruby_deep * 0.46, tip * 0.52);
	vec3 em = core_col * internal_fire * 0.95 + ruby_edge * (ridge * 0.55 * (0.25 + 0.75 * tip) + glass_glint * 0.75);

	ALBEDO = alb;
	ROUGHNESS = 0.10;
	SPECULAR = 0.72;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	EMISSION = em;
}

void light() {
	vec3 c = min(LIGHT_COLOR * ATTENUATION, vec3(0.95)) / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c * 0.12;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0001), 112.0);
	SPECULAR_LIGHT += s * c * vec3(0.92, 0.34, 0.32);
}
