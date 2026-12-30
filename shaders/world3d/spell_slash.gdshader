shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 3D Crescent Weapon Slash Trail Shader (CombatFx, S5-22).
// Renders a razor-sharp sweeping metallic/elemental blade arc: blinding white-hot leading steel edge,
// kinetic motion-streaked slash wake, and crisp wispy trailing blade-wind erosion!
render_mode unshaded, blend_add, depth_draw_never, cull_disabled, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(1.0, 0.98, 0.90);
uniform vec3 mid_color : source_color = vec3(0.88, 0.92, 1.0);
uniform vec3 edge_color : source_color = vec3(0.45, 0.68, 1.0);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;   // 0..1 swing lifetime (~0.32s)
instance uniform float phase = 0.0;

float snoise(vec2 p) {
	return (sin(p.x * 1.7 + cos(p.y * 2.1)) * 0.5 + cos(p.y * 2.7 - sin(p.x * 1.9)) * 0.5) * 0.5 + 0.5;
}

void fragment() {
	// UV.x = 0 (swing start tail) -> 1 (leading blade tip)
	// UV.y = 0 (inner handle edge) -> 1 (outer razor blade edge)
	float along = UV.x;
	float across = UV.y;
	float u = clamp(life_u, 0.0, 1.0);

	// Sweeping front zips from 0 -> 1 quickly, while tail trails gracefully behind for a bold 135-deg heroic crescent!
	float head_u = clamp(pow(u / 0.38, 0.70), 0.0, 1.05);
	float tail_u = clamp((u - 0.28) / 0.72, 0.0, 1.0);

	if (along > head_u || along < tail_u) {
		discard;
	}
	float span = max(head_u - tail_u, 0.05);
	float rel = clamp((along - tail_u) / span, 0.0, 1.0); // 0 = fading tail, 1 = blazing blade tip

	// Motion-blur kinetic slash streaks running parallel to the swing arc!
	float streak1 = snoise(vec2(along * 4.5 - u * 4.0 + phase * 7.0, across * 14.0));
	float streak2 = snoise(vec2(along * 9.0 - u * 7.0, across * 28.0 + phase * 3.0));
	float streaks = smoothstep(0.28, 0.82, streak1 * 0.6 + streak2 * 0.4);

	// Razor outer blade edge (across ~ 0.88..1.0) + soft inner feathering
	float outer_razor = exp(-pow((across - 0.90) * 10.5, 2.0));
	float blade_body = smoothstep(0.08, 0.82, across) * (1.0 - smoothstep(0.92, 1.0, across));
	float tip_taper = smoothstep(0.0, 0.18, rel) * (1.0 - smoothstep(0.94, 1.0, rel));

	float fade = 1.0 - smoothstep(0.60, 1.0, u);
	float energy = (outer_razor * 1.95 * pow(rel, 0.8) + blade_body * (0.45 + 0.85 * streaks) * pow(rel, 1.35)) * tip_taper * fade;

	vec3 col = mix(edge_color * 1.45, mid_color * 2.15, smoothstep(0.15, 0.65, energy));
	col = mix(col, core_color * 3.25, smoothstep(0.75, 1.55, outer_razor * rel * 1.6 + energy * 0.45));

	ALBEDO = col * energy * power;
}
