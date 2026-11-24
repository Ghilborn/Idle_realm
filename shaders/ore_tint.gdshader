shader_type canvas_item;
// Recolours what a hero wears to the ore or leather each piece is made of (HeroSprites.set_tints).
// The sheets mark those pixels by alpha, one value per slot (HeroSprites.TINT_SLOTS): 254 armour,
// 253 metal weapon, 252 legs, 251 hands, 250 feet, 249 head. Their shading is kept and mapped from
// the material's colour (shadows) to its second colour (highlights).
uniform vec4 tint[6] : source_color;
uniform vec4 tint2[6] : source_color;
uniform float on[6];
uniform float two_tone[6];
varying vec4 modulate;

void vertex() {
	modulate = COLOR;
}

vec3 material(vec3 rgb, vec3 a, vec3 b, float two) {
	float lum = clamp(dot(rgb, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	float shade = clamp(0.35 + lum * 1.6, 0.0, 1.6);
	vec3 base = mix(a, b, two * smoothstep(0.55, 0.95, lum));  // the second colour only on the brightest highlights
	return min(vec3(1.0), base * shade);
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	// The marker is read unfiltered: blended between two pixels it would look like another slot's.
	float a255 = texelFetch(TEXTURE, ivec2(UV / TEXTURE_PIXEL_SIZE), 0).a * 255.0;
	int slot = 254 - int(round(a255));
	if (slot >= 0 && slot < 6) {
		c.rgb = mix(c.rgb, material(c.rgb, tint[slot].rgb, tint2[slot].rgb, two_tone[slot]), on[slot] * 0.9);
	}
	if (c.a > 248.5 / 255.0) {
		c.a = 1.0;
	}
	COLOR = c * modulate;
}
