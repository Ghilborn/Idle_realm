shader_type canvas_item;
// Re-hues reused desert_flora.png and desert_ruins.png props into charred obsidian-ash
// and dark corrupted sandstone/foliage with faint crimson ember shadows (0 KB duplicate sheets).
uniform vec3 char_tint : source_color = vec3(0.22, 0.16, 0.21);
uniform vec3 ember_tint : source_color = vec3(0.62, 0.14, 0.18);
uniform float char_strength = 0.78;
uniform float ember_strength = 0.18;
varying vec4 modulate;

void vertex() {
	modulate = COLOR;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float lum = dot(c.rgb, vec3(0.299, 0.587, 0.114));
	// Charred darkened silhouette keeping voxel shading and crisp edge highlights.
	vec3 charred = char_tint * (0.28 + lum * 1.15);
	// Warm/bright green palm fronds or sunlit sandstone highlights pick up faint dark-crimson ash sheen.
	float warm = clamp((c.r - c.b) * 0.6 + (c.g - c.b) * 0.4, 0.0, 1.0);
	charred += ember_tint * smoothstep(0.45, 0.92, lum) * (0.35 + warm * 0.65) * ember_strength;
	c.rgb = mix(c.rgb, clamp(charred, 0.0, 1.0), char_strength);
	COLOR = c * modulate;
}
