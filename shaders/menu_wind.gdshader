shader_type canvas_item;
// Main menu background: a still of the game, with wind moving through the green (grass,
// leaves) in slow gusts, and a gentle darkening so the menu reads on top.
uniform float strength = 0.0022;
uniform float dim = 0.55;

void fragment() {
	vec4 base = texture(TEXTURE, UV);
	float green = clamp((base.g - max(base.r, base.b)) * 6.0, 0.0, 1.0);  // foliage only, not roofs or people
	float gust = 0.6 + 0.4 * sin(TIME * 0.35 + UV.x * 3.0);
	float sway = sin(TIME * 1.7 + UV.y * 60.0 + UV.x * 25.0) * strength * gust;
	vec4 c = texture(TEXTURE, UV + vec2(sway, sway * 0.3) * green);
	float g2 = clamp((c.g - max(c.r, c.b)) * 6.0, 0.0, 1.0);
	c = mix(base, c, max(green, g2));
	c.rgb *= 1.0 + 0.06 * green * sin(TIME * 1.1 + UV.x * 18.0 - UV.y * 9.0);  // light flickering over the leaves
	COLOR = vec4(c.rgb * dim, 1.0);
}
