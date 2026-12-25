shader_type spatial;
// A walker without a 3D model (ActorCard): the picture of its 2D sprite, standing upright in the 3D world. Its shading is painted
// in already, so the light of the place is taken softly: the mean of what comes from the front, the sides and above.
render_mode cull_disabled, ambient_light_disabled, shadows_disabled, specular_disabled;

#include "res://shaders/world3d/w3_actor.gdshaderinc"

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec3 w3_sun;
global uniform float w3_live_sun;
instance uniform float indoors = 0.0;  // 1 = in a room of a finished set, whose sun is stored (as in actor_lit)

uniform sampler2D pic : source_color, filter_linear_mipmap, repeat_disable;
uniform vec4 part = vec4(0.0, 0.0, 1.0, 1.0);  // where the frame lies in the picture: corner and size, 0 to 1
uniform vec3 tone = vec3(1.0);  // the sprite's own colour
uniform float gain = 1.25;  // the pictures were painted for a world without light
uniform float least : hint_range(0.0, 0.5) = 0.20;  // as actor_lit: nobody is lost in the dark

// the dyes of ore_tint.gdshader and corrupted_monster.gdshader, under their names there
uniform int dye = 0;  // 0 = none, 1 = ore tint, 2 = corrupted
uniform vec4 tint[8] : source_color;
uniform vec4 tint2[8] : source_color;
uniform float on[8];
uniform float two_tone[8];
uniform vec3 dark_tint : source_color = vec3(0.16, 0.10, 0.18);
uniform vec3 accent_tint : source_color = vec3(1.0, 0.14, 0.20);
uniform float intensity = 0.88;

instance uniform float gone = 0.0;  // 1 = faded away (a corpse)

instance uniform float fold = 1.0;  // how far down the picture its feet line lies: what is painted below it lies on the ground

varying flat vec2 feet;
varying float high;

void vertex() {
	feet = MODEL_MATRIX[3].xz;
	if (UV.y > 0.4) {  // three rows of corners: the top, the feet line, and the bottom laid down towards the camera
		float below = UV.y > 0.9 ? (1.0 - fold) * length(MODEL_MATRIX[1].xyz) : 0.0;
		UV.y = UV.y > 0.9 ? 1.0 : fold;
		VERTEX.y = 0.5 - fold;
		VERTEX.z += below * 1.7320508;  // (as far down on the screen as it was)
	}
	high = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
	VERTEX += (inverse(MODEL_MATRIX) * vec4(INV_VIEW_MATRIX[2].xyz * 0.06, 0.0)).xyz;  // off the ground, straight at the camera
}

vec3 to_screen(vec3 c) {  // the dyes were made for colours as they are on the screen
	return pow(c, vec3(1.0 / 2.2));
}

vec3 dyed(vec3 rgb, vec3 a, vec3 b, float two, int slot) {
	float lum = clamp(dot(rgb, vec3(0.3, 0.59, 0.11)), 0.0, 1.0);
	vec2 k = slot == 6 ? vec2(0.30, 1.05) : slot == 7 ? vec2(0.45, 2.1) : vec2(0.35, 1.6);
	return min(vec3(1.0), mix(a, b, two * smoothstep(0.55, 0.95, lum)) * clamp(k.x + lum * k.y, 0.0, 1.6));
}

void fragment() {
	vec2 uv = part.xy + UV * part.zw;
	vec4 c = texture(pic, uv);
	if (c.a < 0.5 || (c.a < 0.93 && max(c.r, max(c.g, c.b)) < 0.006)) {  // (black glass: the shadow painted into some monsters' sheets)
		discard;
	}
	const float BAYER[16] = {0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0};
	if ((BAYER[(int(FRAGCOORD.y) % 4) * 4 + int(FRAGCOORD.x) % 4] + 0.5) / 16.0 < gone) {
		discard;
	}
	vec3 col = c.rgb;
	if (dye == 1) {
		int slot = 254 - int(round(texelFetch(pic, ivec2(uv * vec2(textureSize(pic, 0))), 0).a * 255.0));
		if (slot >= 0 && slot < 8) {
			vec3 s = to_screen(col);
			s = mix(s, dyed(s, to_screen(tint[slot].rgb), to_screen(tint2[slot].rgb), two_tone[slot], slot), on[slot] * 0.9);
			col = pow(s, vec3(2.2));
		}
	} else if (dye == 2) {
		vec3 s = to_screen(col);
		float lum = dot(s, vec3(0.299, 0.587, 0.114));
		float most = max(s.r, max(s.g, s.b));
		float sat = most > 0.001 ? (most - min(s.r, min(s.g, s.b))) / most : 0.0;
		float accent = clamp(smoothstep(0.58, 0.88, lum) * 0.65 + smoothstep(0.42, 0.78, sat) * smoothstep(0.32, 0.72, lum) * 0.75, 0.0, 1.0);
		vec3 bad = mix(to_screen(dark_tint) * (0.30 + lum * 1.55), to_screen(accent_tint) * (0.75 + lum * 0.55), accent);
		col = pow(mix(s, clamp(bad, 0.0, 1.0), intensity), vec3(2.2));
	}
	col *= tone;
	vec3 lit = (cube_0 + cube_4) * 0.32 + cube_2 * 0.28 + (cube_1 + cube_5) * 0.04;  // (the camera sees the +x and +z sides)
	vec2 g = (feet - w3_grid_rect.xy) * w3_grid_rect.z;
	lit += texture(w3_grid, g).rgb * w3_grid_rect.w * exp(-max(high - 1.2, 0.0)) * 0.8;
	lit = w3_least(lit, vec3(0.0, 0.7, 0.7), least);
	ALBEDO = col * gain;
	EMISSION = col * gain * lit;
	NORMAL = normalize((VIEW_MATRIX * vec4(0.35, 0.86, 0.35, 0.0)).xyz);  // the sun falls on it as on the ground it stands on
	ROUGHNESS = 1.0;
}

void light() {
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * ATTENUATION * LIGHT_COLOR / PI * 0.8 * (1.0 - step(0.5, indoors));
}
