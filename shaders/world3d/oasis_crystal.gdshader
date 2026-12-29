shader_type spatial;
// Translucent Blood-Ruby & Dark Garnet Crystal Cluster Shader (S5-14, BogOasis3D, v8 — matched to reference art).
// Rich dark obsidian-garnet root -> deep blood-ruby internal luminescence & crisp faceted highlights
// (NEVER bubblegum pink in sunlight, ZERO flat white specular blowout!).
render_mode ambient_light_disabled, cull_back;

uniform vec3 obsidian_base : source_color = vec3(0.032, 0.003, 0.006);
uniform vec3 vein_red : source_color = vec3(0.95, 0.032, 0.042);
uniform vec3 vein_violet : source_color = vec3(0.48, 0.025, 0.24);  // deep dark wine-amethyst, not bright pink!
uniform float pulse_speed = 1.65;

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
	vec3 at = world_pos;

	float ndv = clamp(dot(wn, TO_CAMERA), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.5);
	float pulse = 0.68 + 0.32 * sin(TIME * pulse_speed + v_phase * 6.2831853);
	vec3 ruby = mix(vein_violet, vein_red, clamp(v_hue_mix * 0.85 + 0.15, 0.0, 1.0));

	// Dark garnet core -> glowing faceted ruby ridges & tips!
	float tip = smoothstep(0.02, 0.28, local_pos.y);
	float facet_var = 0.58 + 0.42 * abs(sin(dot(wn, vec3(7.3, 11.1, 5.9)) + at.x * 4.5 + at.z * 3.8));
	float inner_glow = (0.18 + 0.68 * tip + 0.42 * fres) * facet_var;

	vec3 h_cam = normalize(TO_CAMERA + vec3(-0.35, 0.80, -0.30));
	float glint = pow(max(dot(wn, h_cam), 0.0), 56.0) * 0.38;

	vec3 alb = mix(obsidian_base, ruby * 0.22, tip * 0.45);
	vec3 em = ruby * inner_glow * 0.86 * pulse + (ruby * 0.65 + vec3(0.28, 0.08, 0.10)) * glint * (0.40 + 0.60 * tip);

	ALBEDO = alb;
	ROUGHNESS = 0.24;
	SPECULAR = 0.22;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	EMISSION = em;
}

void light() {
	vec3 c = min(LIGHT_COLOR * ATTENUATION, vec3(0.95)) / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c * 0.14;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0001), 72.0);
	SPECULAR_LIGHT += s * c * vec3(0.45, 0.10, 0.12);
}
