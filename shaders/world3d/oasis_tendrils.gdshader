shader_type spatial;
// Matte Dusty Dried-Burgundy Desert Corruption Root-Tendrils (S5-14, v21).
// Desiccated dark wine-plum tangled roots hugging rock bases & dusty sand (ZERO glossy red neon!).
render_mode ambient_light_disabled, cull_back;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 vein_dark : source_color = vec3(0.085, 0.022, 0.028);
uniform vec3 vein_blood : source_color = vec3(0.24, 0.052, 0.058);

varying vec3 world_pos;
varying vec3 world_nrm;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(world_nrm);
	vec3 g = texture(grain, world_pos.xz * 2.2 + world_pos.y * 1.4).xyz;
	vec3 alb = mix(vein_dark, vein_blood, smoothstep(0.22, 0.84, g.z));
	vec3 amb = vec3(0.24, 0.145, 0.115) * (0.62 + 0.38 * max(wn.y, 0.0));

	ALBEDO = alb;
	ROUGHNESS = 0.88;
	SPECULAR = 0.05;
	EMISSION = alb * amb;
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT) * 0.78 + 0.22, 0.0, 1.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * 0.84 / PI;
}
