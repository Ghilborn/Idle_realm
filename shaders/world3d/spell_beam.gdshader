shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 High-Resolution Sky Lightning Strike Shader (CombatFx, S5-22, v4).
// Razor-crisp photographic plasma filament: pure white-hot core, electric-violet/cyan corona,
// authentic 3-stroke restrike strobe, and hairline tapering on primary forks & recursive sub-branches!
// COLOR.r: 0.0 = main angled sky trunk, 0.45 = primary mid-air forks, 0.80 = recursive sub-twigs, 1.0 = ground tendrils.
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 1.0, 1.0);
uniform vec3 mid_color : source_color = vec3(0.54, 0.84, 1.0);
uniform vec3 edge_color : source_color = vec3(0.28, 0.38, 1.0);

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

	// Crisp electrical micro-crackle along filament
	float jitter = sin(along * 68.0 - t * 92.0) * 0.09 + cos(along * 134.0 + t * 105.0) * 0.05;
	float d = abs(across + jitter * (0.28 + 0.65 * v_branch));

	// Razor-sharp pure-white electrical filament (thin & photographic, NOT a bloated neon tube!)
	float core_w = mix(0.15, 0.08, v_branch);
	float core = exp(-pow(d / core_w, 2.0) * 5.2);
	float corona = exp(-d * d * mix(7.2, 11.5, v_branch)) * (1.0 - smoothstep(0.65, 1.0, abs(across)));

	// Authentic high-speed lightning restrike envelope:
	//   Blinding primary return stroke (0.04..0.22) -> brief crisp dark dip -> snapping restrike (0.34..0.48) -> ionized decay!
	float stroke1 = exp(-pow((u - 0.10) / 0.09, 2.0)) * 1.55;
	float stroke2 = exp(-pow((u - 0.38) / 0.075, 2.0)) * 1.15;
	float afterglow = exp(-u * 5.4) * 0.36 * (1.0 - smoothstep(0.62, 1.0, u));
	float envelope = stroke1 + stroke2 + afterglow;

	// Downward sky-to-ground slam propagation in the first 0.035s
	float slam = smoothstep(along - 0.10, along, clamp(u * 18.0, 0.0, 1.25));
	float tip_fade = v_branch > 0.20 ? (1.0 - smoothstep(0.70, 1.0, along)) : 1.0;

	vec3 col = mix(edge_color * 1.65, mid_color * 2.45, smoothstep(0.12, 0.62, corona));
	col += core_color * (core * 5.2);

	float inten = (corona * 0.78 + core * 1.75) * envelope * slam * tip_fade * mix(1.0, 0.56, v_branch);
	ALBEDO = col * inten * power;
}
