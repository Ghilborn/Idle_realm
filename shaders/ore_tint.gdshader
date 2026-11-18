shader_type canvas_item;
// Recolours plate armour on a voxel hero sprite to its ore (HeroSprites.set_ore_tint).
// Plate pixels carry alpha 254/255 in the sheets; their grey shading is kept and mapped
// from `tint` (shadows) to `tint2` (highlights), like ItemIcons.tinted.
uniform vec4 tint : source_color = vec4(0.55, 0.55, 0.57, 1.0);
uniform vec4 tint2 : source_color = vec4(0.55, 0.55, 0.57, 1.0);
uniform float two_tone = 0.0;
varying vec4 modulate;

void vertex() {
	modulate = COLOR;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float w = 1.0 - clamp(abs(c.a * 255.0 - 254.0), 0.0, 1.0);
	if (w > 0.0) {
		float lum = clamp(dot(c.rgb, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
		float shade = clamp(0.35 + lum * 1.6, 0.0, 1.6);
		vec3 base = mix(tint.rgb, tint2.rgb, two_tone * smoothstep(0.55, 0.95, lum));  // the second colour only on the brightest highlights (as rendered)
		vec3 t = min(vec3(1.0), base * shade);
		c.rgb = mix(c.rgb, t, w * 0.9);
	}
	if (c.a > 253.0 / 255.0) {
		c.a = 1.0;
	}
	COLOR = c * modulate;
}
