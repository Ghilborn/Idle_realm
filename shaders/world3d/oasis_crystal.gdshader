shader_type spatial;
// Sunlit & Shadowed Volcanic Jet-Black Obsidian Crystal Shader (S5-14, BogOasis3D, v3.1).
// Reuses existing mi_crystal_wall_a/b faceted crystal meshes:
// - TRUE glossy jet-black volcanic obsidian glass (NEVER pastel pink/lavender in bright daylight!)
// - Razor-crisp sunlit facet specular glints under DirectionalLight3D desert sun
// - Deep molten crimson & arcane violet internal corruption veins pulsing ONLY in tight facet cracks!
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform vec3 obsidian_base : source_color = vec3(0.004, 0.004, 0.009);
uniform vec3 vein_red : source_color = vec3(1.10, 0.07, 0.04);
uniform vec3 vein_violet : source_color = vec3(0.38, 0.08, 0.98);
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

	float fres = pow(1.0 - max(dot(wn, TO_CAMERA), 0.0), 4.0);
	float pulse = 0.54 + 0.46 * sin(TIME * pulse_speed + v_phase * 6.2831853);
	vec3 vein_col = mix(vein_violet, vein_red, v_hue_mix);

	// Razor-thin world-space glowing corruption fissures (95%+ glossy jet-black obsidian glass, ZERO magenta blocks!).
	float v1 = abs(sin(at.y * 8.5 + at.x * 6.2 - at.z * 5.4 - TIME * 0.7 + v_phase * 6.283));
	float v2 = abs(cos(at.x * 11.0 - at.y * 7.0 + at.z * 9.0 + v_phase * 4.1));
	float vein_crack = smoothstep(0.975, 0.998, v1) * smoothstep(0.25, 0.85, v2);
	float base_heat = smoothstep(0.045, 0.0, local_pos.y) * 0.35;

	vec3 rim_sheen = vec3(0.045, 0.048, 0.068) * fres;
	vec3 internal = vein_col * (vein_crack * 1.45 + base_heat + fres * 0.05) * pulse;

	ALBEDO = obsidian_base;
	ROUGHNESS = 0.06;
	SPECULAR = 1.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	EMISSION = obsidian_base * 0.20 + rim_sheen + internal;
}

void light() {
	// Crisp razor-sharp white sunlit glassy specular glints on jet-black obsidian crystal facets!
	vec3 c = LIGHT_COLOR * ATTENUATION / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c * 0.04;
	vec3 h = normalize(LIGHT + VIEW);
	float s = pow(max(dot(NORMAL, h), 0.0001), 110.0);
	SPECULAR_LIGHT += s * c * 3.8;
}
