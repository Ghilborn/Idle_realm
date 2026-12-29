shader_type spatial;
// Sun-Bleached Weathered Ancient Beast Bone & Ribcage Shader (S5-14, BogOasis3D, v8).
// Clean matte weathered ivory bone dusted with warm canyon sand in crevices — ZERO bark stripes!
render_mode ambient_light_disabled, cull_back;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 bone_ivory : source_color = vec3(0.62, 0.54, 0.43);
uniform vec3 bone_dust : source_color = vec3(0.36, 0.23, 0.15);
uniform vec3 shadow_ambient = vec3(0.16, 0.095, 0.070);

varying vec3 world_pos;
varying vec3 world_nrm;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(world_nrm);
	vec3 g = texture(grain, world_pos.xz * 1.4 + world_pos.y * 0.8).xyz;
	float grime = smoothstep(0.35, -0.25, wn.y) * 0.55 + (1.0 - g.z) * 0.25;
	vec3 alb = mix(bone_ivory, bone_dust, clamp(grime, 0.0, 0.65)) * (0.85 + 0.30 * g.z);
	float amb_dir = clamp(dot(wn, normalize(vec3(-0.25, 0.85, -0.35))) * 0.55 + 0.55, 0.30, 1.15);
	ALBEDO = alb;
	ROUGHNESS = 0.86;
	SPECULAR = 0.08;
	EMISSION = alb * shadow_ambient * amb_dir;
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT) * 0.80 + 0.20, 0.0, 1.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * 0.95 / PI;
}
