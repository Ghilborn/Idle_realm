shader_type spatial;
// AAA 3D Creeping Blood-Crimson Corruption Root-Tendrils & Thorny Veins Shader (S5-14, BogOasis3D, R5/v11).
// Glossy dark dried-blood wine-maroon & obsidian-bark tendrils physically crawling across boulders & canyon sand,
// fusing the floor corruption webs, dead desert tree roots, and blood-ruby crystal beds together!
render_mode ambient_light_disabled, cull_back;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 vein_dark : source_color = vec3(0.055, 0.006, 0.010);
uniform vec3 vein_blood : source_color = vec3(0.28, 0.022, 0.030);
uniform vec3 vein_pulse : source_color = vec3(0.75, 0.035, 0.045);

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);

varying vec3 world_pos;
varying vec3 world_nrm;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(world_nrm);
	vec3 g = texture(grain, world_pos.xz * 2.2 + world_pos.y * 1.4).xyz;
	float fres = pow(1.0 - clamp(dot(wn, TO_CAMERA), 0.0, 1.0), 2.4);
	float pulse = 0.65 + 0.35 * sin(TIME * 1.65 + world_pos.x * 1.1 + world_pos.z * 0.9);
	vec3 alb = mix(vein_dark, vein_blood, smoothstep(0.25, 0.82, g.z + fres * 0.35));
	vec3 amb = vec3(0.14, 0.05, 0.04) * (0.55 + 0.45 * max(wn.y, 0.0));
	vec3 em = alb * amb + vein_pulse * fres * 0.22 * pulse;

	ALBEDO = alb;
	ROUGHNESS = 0.64;
	SPECULAR = 0.14;
	EMISSION = em;
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT) * 0.80 + 0.20, 0.0, 1.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * 0.85 / PI;
}
