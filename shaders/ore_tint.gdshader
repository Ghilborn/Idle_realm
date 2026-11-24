shader_type canvas_item;
// Recolours what a hero wears to the ore or leather each piece is made of (HeroSprites.set_tints).
// The sheets mark those pixels by alpha, one value per slot (HeroSprites.TINT_SLOTS): 254 armour,
// 253 metal weapon, 252 legs, 251 hands, 250 feet, 249 head, 248 skin, 247 hair. Townsfolk sheets use
// 254, 253, 252 for their main dye, second dye and leather (PeopleLook). Their shading is kept and mapped from
// the material's colour (shadows) to its second colour (highlights).
uniform vec4 tint[8] : source_color;
uniform vec4 tint2[8] : source_color;
uniform float on[8];
uniform float two_tone[8];
varying vec4 modulate;

void vertex() {
	modulate = COLOR;
}

vec3 material(vec3 rgb, vec3 a, vec3 b, float two, int slot) {
	float lum = clamp(dot(rgb, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	vec2 k = slot == 6 ? vec2(0.30, 1.05) : slot == 7 ? vec2(0.45, 2.1) : vec2(0.35, 1.6);  // skin is drawn light, hair dark
	float shade = clamp(k.x + lum * k.y, 0.0, 1.6);
	vec3 base = mix(a, b, two * smoothstep(0.55, 0.95, lum));  // the second colour only on the brightest highlights
	return min(vec3(1.0), base * shade);
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	// The marker is read unfiltered: blended between two pixels it would look like another slot's.
	ivec2 at = ivec2(UV / TEXTURE_PIXEL_SIZE);
	float a255 = texelFetch(TEXTURE, at, 0).a * 255.0;
	int slot = 254 - int(round(a255));
	if (slot >= 8 && c.a > 0.02) {  // the soft outer edge carries no marker: it takes the slot of a marked pixel beside it
		for (int i = 0; i < 12 && slot >= 8; i++) {
			int d = i < 8 ? 1 : 2;
			ivec2 o = i < 4 || i >= 8 ? ivec2((i % 4 == 0 ? d : (i % 4 == 1 ? -d : 0)), (i % 4 == 2 ? d : (i % 4 == 3 ? -d : 0))) : ivec2(i % 2 == 0 ? 1 : -1, i < 6 ? 1 : -1);
			int near = 254 - int(round(texelFetch(TEXTURE, at + o, 0).a * 255.0));
			if (near >= 0 && near < 8) {
				slot = near;
			}
		}
	}
	if (slot >= 0 && slot < 8) {
		c.rgb = mix(c.rgb, material(c.rgb, tint[slot].rgb, tint2[slot].rgb, two_tone[slot], slot), on[slot] * 0.9);
	}
	if (c.a > 246.5 / 255.0) {
		c.a = 1.0;
	}
	COLOR = c * modulate;
}
