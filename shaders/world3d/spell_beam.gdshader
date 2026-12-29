shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Crackling 3D Lightning & Plasma Beam Shader (CombatFx, S5-22).
// Renders a blinding electric plasma ribbon along jagged 3D lightning geometry: razor-sharp
// pure white core, vibrant electric-blue/violet ionized corona, high-frequency crackle strobe,
// and tapering electrical tips (works for main bolt AND branching side forks via COLOR.r).
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 mid_color : source_color = vec3(0.58, 0.86, 1.0);
uniform vec3 edge_color : source_color = vec3(0.22, 0.48, 1.0);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

varying float v_branch;

void vertex() {
	v_branch = COLOR.r; // 0.0 = main trunk bolt, 1.0 = thinner crackling side fork
}

void fragment() {
	float along = UV.x;            // 0 = caster hand, 1 = target impact
	float across = UV.y * 2.0 - 1.0;
	float t = age + phase * 17.3;

	// High-frequency electrical micro-wobble along the beam core
	float jitter = sin(along * 46.0 - t * 65.0) * 0.14 + cos(along * 92.0 + t * 88.0) * 0.07;
	float d = abs(across + jitter * (0.45 + 0.55 * v_branch));

	// Razor white-hot plasma filament + wide ionized corona
	float core_w = mix(0.24, 0.14, v_branch);
	float core = exp(-pow(d / core_w, 2.0) * 3.8);
	float corona = exp(-d * d * mix(5.5, 8.5, v_branch)) * (1.0 - smoothstep(0.68, 1.0, abs(across)));

	// Rapid travelling charge surge from caster -> target + violent electrical flicker!
	float surge = 0.72 + 0.55 * exp(-pow((along - clamp(life_u * 4.5, 0.0, 1.2)) * 4.5, 2.0));
	float strobe = 0.65 + 0.35 * sin(t * 95.0 + along * 14.0) * cos(t * 53.0 - v_branch * 5.0);
	float ends = smoothstep(0.0, 0.05, along) * (1.0 - smoothstep(0.94, 1.0, along));
	float fade = smoothstep(0.0, 0.04, life_u) * (1.0 - smoothstep(0.58, 1.0, life_u));

	vec3 col = mix(edge_color * 1.65, mid_color * 2.55, smoothstep(0.12, 0.62, corona));
	col += core_color * (core * 4.2);

	float inten = (corona * 0.95 + core * 1.45) * surge * strobe * ends * fade * mix(1.0, 0.68, v_branch);
	ALBEDO = col * inten * power;
}
