shader_type spatial;
// Dark Blood-Crimson & Obsidian-Heart Crystal Shader (S5-14, BogOasis3D, v5 — matched to reference art).
// Reuses mi_crystal_wall_a/b faceted crystal clusters nestled in shadowed sandstone canyon crevices:
// dark obsidian-garnet crystal body, deep translucent ruby-crimson internal refraction, razor-sharp
// specular glints, and subtle pulsing crimson & dark-violet inner heart light.
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 obsidian_base : source_color = vec3(0.035, 0.004, 0.008);
uniform vec3 vein_red : source_color = vec3(0.95, 0.045, 0.055);
uniform vec3 vein_violet : source_color = vec3(0.42, 0.05, 0.58);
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
	if (w3_voxel > 0.0) {
		at = floor(at / w3_voxel) * w3_voxel + w3_voxel * 0.5;
	}

	float ndv = clamp(dot(wn, TO_CAMERA), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.8);
	float pulse = 0.62 + 0.38 * sin(TIME * pulse_speed + v_phase * 6.2831853);
	vec3 ruby = mix(vein_violet, vein_red, clamp(v_hue_mix * 0.85 + 0.15, 0.0, 1.0));

	// Translucent faceted ruby depth: dark obsidian core -> glowing ruby-crimson crystal ridges & tips!
	float tip = smoothstep(0.02, 0.24, local_pos.y);
	float facet_edge = smoothstep(0.35, 0.92, abs(sin(at.x * 9.0 + at.z * 7.5)) * 0.5 + fres * 0.75);
	float inner_glow = (0.28 + 0.62 * tip + 0.35 * fres) * (0.55 + 0.45 * facet_edge);

	vec3 alb = mix(obsidian_base, ruby * 0.32, tip * 0.55);
	vec3 em = ruby * inner_glow * 0.82 * pulse + vec3(0.04, 0.008, 0.014) * fres;

	ALBEDO = alb;
	ROUGHNESS = 0.10;
	SPECULAR = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	EMISSION = em;
}

void light() {
	vec3 c = LIGHT_COLOR * ATTENUATION / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c * 0.16;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0001), 96.0);
	SPECULAR_LIGHT += s * c * 2.6;
}
