shader_type spatial;
// AAA Translucent Blood-Ruby & Obsidian-Garnet Glass Crystal Shader (S5-14, BogOasis3D, R7/v13).
// Uses geometric derivative facet-edge detection (length(fwidth(wn))) to light razor-sharp ruby crystal bevel ridges,
// deep near-black obsidian-garnet core contrast, glowing internal scarlet-crimson subsurface refraction,
// and crisp ruby-tinted glass glints — matched directly to Corrupted Oasis reference art!
render_mode ambient_light_disabled, cull_back;

uniform vec3 obsidian_base : source_color = vec3(0.018, 0.002, 0.004);
uniform vec3 ruby_deep : source_color = vec3(0.42, 0.012, 0.022);
uniform vec3 ruby_core : source_color = vec3(1.0, 0.055, 0.065);
uniform vec3 ruby_edge : source_color = vec3(1.0, 0.26, 0.22);
uniform vec3 vein_violet : source_color = vec3(0.42, 0.020, 0.28);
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
	float fres = pow(1.0 - ndv, 2.2);
	float pulse = 0.70 + 0.30 * sin(TIME * pulse_speed + v_phase * 6.2831853);
	vec3 core_col = mix(vein_violet, ruby_core, clamp(v_hue_mix * 0.85 + 0.15, 0.0, 1.0));

	// Geometric facet-crease edge detection -> razor-sharp glowing translucent crystal bevel ridges!
	float ridge = clamp(length(fwidth(wn)) * 1.85, 0.0, 1.0);
	// Vertical crystal translucency: pitch-dark obsidian-garnet root -> bright glowing ruby apex!
	float tip = smoothstep(0.02, 0.28, local_pos.y);
	// Per-facet internal refraction variation (each crystal plane catches a distinct ruby depth!)
	float plane_v = 0.35 + 0.65 * abs(sin(dot(wn, vec3(9.1, 13.7, 7.3))));
	float internal_fire = (0.12 + 0.72 * tip * plane_v + 0.48 * fres) * pulse;

	// Crisp glass-like crystalline highlight on angled planes (tinted rose-ruby, NEVER flat white blowout!)
	vec3 h_cam = normalize(TO_CAMERA + vec3(-0.40, 0.78, -0.32));
	float glass_glint = pow(max(dot(wn, h_cam), 0.0), 84.0) * 0.85;

	vec3 alb = mix(obsidian_base, ruby_deep * 0.52, tip * 0.50);
	vec3 em = core_col * internal_fire * 1.04 + ruby_edge * (ridge * 0.52 * (0.35 + 0.65 * tip) + glass_glint * 0.72);

	ALBEDO = alb;
	ROUGHNESS = 0.11;
	SPECULAR = 0.68;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	EMISSION = em;
}

void light() {
	vec3 c = min(LIGHT_COLOR * ATTENUATION, vec3(0.95)) / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c * 0.12;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0001), 96.0);
	SPECULAR_LIGHT += s * c * vec3(0.75, 0.22, 0.22);
}
