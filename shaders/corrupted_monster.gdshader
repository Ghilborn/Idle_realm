shader_type canvas_item;
// Recolours reused creature sheets (e.g. Ophidian Warrior/Slinger/Shaman) into charred
// obsidian-purple bodies with glowing crimson accents at 0 MB extra sheet cost.
uniform vec3 dark_tint : source_color = vec3(0.16, 0.10, 0.18);
uniform vec3 accent_tint : source_color = vec3(1.0, 0.14, 0.20);
uniform float intensity = 0.88;
varying vec4 modulate;

void vertex() {
	modulate = COLOR;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float lum = dot(c.rgb, vec3(0.299, 0.587, 0.114));
	float maxc = max(c.r, max(c.g, c.b));
	float minc = min(c.r, min(c.g, c.b));
	float sat = maxc > 0.001 ? (maxc - minc) / maxc : 0.0;
	// Obsidian-purple shaded base keeping all baked voxel lighting depth.
	vec3 body = dark_tint * (0.30 + lum * 1.55);
	// Bright or vivid highlights (eyes, venom glands, ornaments, blade edges) glow crimson.
	float accent_mask = smoothstep(0.58, 0.88, lum) * 0.65 + smoothstep(0.42, 0.78, sat) * smoothstep(0.32, 0.72, lum) * 0.75;
	accent_mask = clamp(accent_mask, 0.0, 1.0);
	vec3 corrupted = mix(body, accent_tint * (0.75 + lum * 0.55), accent_mask);
	c.rgb = mix(c.rgb, clamp(corrupted, 0.0, 1.0), intensity);
	COLOR = c * modulate;
}
