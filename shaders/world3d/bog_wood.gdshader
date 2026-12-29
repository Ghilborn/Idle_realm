shader_type spatial;
// AAA Weathered Deeply-Fissured Bark, Roots, Fallen Logs, Plank Boardwalk & Desert Dead-Tree Shader (BogOasis3D, v9).
// Uses procedural longitudinal wood-grain furrows + isotropic mineral grain (ZERO horizontal texture stripes!),
// mossy upward ridges (Swamp Cave), LightGrid bounce, AND real DirectionalLight3D shadows (Corrupted Oasis)!
render_mode ambient_light_disabled, cull_back;

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D grain_tex : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 wood_tint : source_color = vec3(0.46, 0.37, 0.28);
uniform vec3 moss_tint : source_color = vec3(0.068, 0.135, 0.054);
uniform float moss_amount = 0.45;
uniform vec3 ambient_col = vec3(0.12, 0.13, 0.13);
uniform float use_sun = 0.0;
uniform float sun_strength = 1.05;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 LUMA = vec3(0.30, 0.59, 0.11);

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec3 world_tan;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 up_ref = abs(world_nrm.y) < 0.9 ? vec3(0.0, 1.0, 0.0) : vec3(1.0, 0.0, 0.0);
	world_tan = normalize(cross(up_ref, world_nrm));
}

void fragment() {
	vec3 at = world_pos;
	vec3 wn = normalize(world_nrm);
	vec3 wt = normalize(world_tan);
	vec3 wb = normalize(cross(wn, wt));

	// Longitudinal fibrous bark furrows (UV.x = around circumference / across board, UV.y = along trunk/plank length!)
	// ZERO horizontal bands!
	vec3 gr = texture(grain_tex, vec2(UV.x * 2.2, UV.y * 0.55)).xyz;
	float furrow_a = sin(UV.x * 34.0 + sin(UV.y * 2.8) * 1.6 + gr.z * 3.0);
	float furrow_b = cos(UV.x * 68.0 - UV.y * 1.4 + gr.x * 4.0);
	float bark_ridge = clamp(0.5 + 0.32 * furrow_a + 0.18 * furrow_b, 0.0, 1.0);
	float bark_bump = (cos(UV.x * 34.0 + sin(UV.y * 2.8) * 1.6) * 0.42 + (gr.x - 0.5) * 0.55);

	vec3 bn = normalize(wn + wt * bark_bump * 0.45 + wb * ((gr.y - 0.5) * 0.28));

	vec3 wood = wood_tint * mix(0.48, 1.28, bark_ridge) * (0.78 + 0.44 * gr.z);
	float up_moss = smoothstep(0.28, 0.78, bn.y + (gr.z - 0.5) * 0.25) * moss_amount;
	vec3 alb = mix(wood, moss_tint * (0.65 + 0.75 * gr.z), up_moss);

	vec2 g_uv = (at.xz - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.07), g_uv) * smoothstep(vec2(0.99), vec2(0.93), g_uv);
	float in_g = ge.x * ge.y;
	vec3 l0 = texture(w3_grid, clamp(g_uv, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_g;
	vec3 direct = (l0 * (0.45 + 0.55 * max(bn.y, 0.0))) / (1.0 + dot(l0, LUMA) * 0.48);

	float key = clamp(dot(bn, normalize(vec3(-0.28, 0.86, -0.35))) * 0.68 + 0.46, 0.24, 1.22);
	float rim = pow(1.0 - clamp(dot(bn, TO_CAMERA), 0.0, 1.0), 2.8) * 0.34;

	ALBEDO = alb * use_sun;
	ROUGHNESS = 0.84;
	SPECULAR = 0.10;
	NORMAL = normalize((VIEW_MATRIX * vec4(bn, 0.0)).xyz);
	EMISSION = alb * (ambient_col * (key + rim) + direct * 0.70);
}

void light() {
	if (use_sun > 0.5) {
		float ndl = clamp(dot(NORMAL, LIGHT) * 0.82 + 0.18, 0.0, 1.0);
		DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * sun_strength / PI;
	}
}
