shader_type canvas_item;
// Recolours metal on a voxel hero sprite to its ore (HeroSprites.set_ore_tint / set_weapon_tint).
// Plate armour pixels carry alpha 254 and metal weapon pixels alpha 253 in the sheets; their grey
// shading is kept and mapped from the ore's colour (shadows) to its second colour (highlights).
uniform vec4 tint : source_color = vec4(0.55, 0.55, 0.57, 1.0);
uniform vec4 tint2 : source_color = vec4(0.55, 0.55, 0.57, 1.0);
uniform float two_tone = 0.0;
uniform float armor_on = 0.0;
uniform vec4 wtint : source_color = vec4(0.55, 0.55, 0.57, 1.0);
uniform vec4 wtint2 : source_color = vec4(0.55, 0.55, 0.57, 1.0);
uniform float wtwo_tone = 0.0;
uniform float weapon_on = 0.0;
varying vec4 modulate;

void vertex() {
	modulate = COLOR;
}

vec3 metal(vec3 rgb, vec3 a, vec3 b, float two) {
	float lum = clamp(dot(rgb, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	float shade = clamp(0.35 + lum * 1.6, 0.0, 1.6);
	vec3 base = mix(a, b, two * smoothstep(0.55, 0.95, lum));  // the second colour only on the brightest highlights
	return min(vec3(1.0), base * shade);
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float a255 = c.a * 255.0;
	float w = armor_on * (1.0 - clamp(abs(a255 - 254.0), 0.0, 1.0));
	if (w > 0.0) {
		c.rgb = mix(c.rgb, metal(c.rgb, tint.rgb, tint2.rgb, two_tone), w * 0.9);
	}
	float v = weapon_on * (1.0 - clamp(abs(a255 - 253.0), 0.0, 1.0));
	if (v > 0.0) {
		c.rgb = mix(c.rgb, metal(c.rgb, wtint.rgb, wtint2.rgb, wtwo_tone), v * 0.9);
	}
	if (c.a > 252.5 / 255.0) {
		c.a = 1.0;
	}
	COLOR = c * modulate;
}
