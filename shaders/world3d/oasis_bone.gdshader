shader_type spatial;
// Sun-Bleached Dusty Desert Canyon Beast Bone & Ribcage Shader (S5-14, v21).
// Clean matte weathered sandy-ivory bone dusted with warm desert clay in crevices.
render_mode ambient_light_disabled, cull_back;

uniform sampler2D grain : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec3 bone_ivory : source_color = vec3(0.66, 0.56, 0.45);
uniform vec3 bone_dust : source_color = vec3(0.42, 0.28, 0.19);
uniform vec3 shadow_ambient = vec3(0.29, 0.195, 0.142);

varying vec3 world_pos;
varying vec3 world_nrm;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(world_nrm);
	vec3 g = texture(grain, world_pos.xz * 1.4 + world_pos.y * 0.8).xyz;
	float grime = (1.0 - smoothstep(-0.25, 0.35, wn.y)) * 0.52 + (1.0 - g.z) * 0.24;
	vec3 alb = mix(bone_ivory, bone_dust, clamp(grime, 0.0, 0.62)) * (0.86 + 0.28 * g.z);
	float amb_dir = clamp(dot(wn, normalize(vec3(-0.25, 0.85, -0.35))) * 0.50 + 0.58, 0.38, 1.12);
	ALBEDO = alb;
	ROUGHNESS = 0.88;
	SPECULAR = 0.06;
	EMISSION = alb * shadow_ambient * amb_dir;
}

void light() {
	float ndl = clamp(dot(NORMAL, LIGHT) * 0.78 + 0.22, 0.0, 1.0);
	DIFFUSE_LIGHT += ndl * ATTENUATION * LIGHT_COLOR * 0.88 / PI;
}
