shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Vertical Sky-to-Ground Lightning Strike Shader (CombatFx, S5-22, v3).
// Authentic 3-stroke lightning photography timing: blinding primary return stroke -> split-second dip ->
// crisp secondary restrike -> rapid ionized violet-blue plasma decay!
// COLOR.r: 0.0 = main vertical sky trunk, 0.5 = mid-air branching forks, 1.0 = ground-crawling tendrils.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 mid_color : source_color = vec3(0.56, 0.84, 1.0);
uniform vec3 edge_color : source_color = vec3(0.26, 0.42, 1.0);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

varying float v_branch;

void vertex() {
	v_branch = COLOR.r;
}

void fragment() {
	float along = UV.x;
	float across = UV.y * 2.0 - 1.0;
	float u = clamp(life_u, 0.0, 1.0);
	float t = age + phase * 17.3;

	// High-frequency crisp electric micro-jaggedness
	float jitter = sin(along * 54.0 - t * 80.0) * 0.11 + cos(along * 112.0 + t * 95.0) * 0.06;
	float d = abs(across + jitter * (0.35 + 0.65 * v_branch));

	// Razor pure-white plasma filament + ionized electric-violet/cyan corona!
	float core_w = mix(0.20, 0.11, v_branch);
	float core = exp(-pow(d / core_w, 2.0) * 4.5);
	float corona = exp(-d * d * mix(5.8, 9.5, v_branch)) * (1.0 - smoothstep(0.68, 1.0, abs(across)));

	// Authentic 3-phase lightning strike envelope:
	//   Primary blinding return stroke (u ~ 0.04..0.24) + crisp secondary restrike (u ~ 0.34..0.52) -> ionized fade!
	float stroke1 = exp(-pow((u - 0.10) / 0.10, 2.0)) * 1.45;
	float stroke2 = exp(-pow((u - 0.38) / 0.08, 2.0)) * 1.05;
	float afterglow = exp(-u * 4.8) * 0.45 * (1.0 - smoothstep(0.65, 1.0, u));
	float envelope = stroke1 + stroke2 + afterglow;

	// Downward sky-to-ground slam wave in the very first 0.04s!
	float slam = smoothstep(along - 0.12, along, clamp(u * 14.0, 0.0, 1.25));
	float tip_fade = v_branch > 0.25 ? (1.0 - smoothstep(0.75, 1.0, along)) : 1.0;

	vec3 col = mix(edge_color * 1.55, mid_color * 2.45, smoothstep(0.10, 0.62, corona));
	col += core_color * (core * 4.8);

	float inten = (corona * 0.85 + core * 1.65) * envelope * slam * tip_fade * mix(1.0, 0.62, v_branch);
	ALBEDO = col * inten * power;
}
