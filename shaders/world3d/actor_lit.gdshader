shader_type spatial;
// People and animals in the 3D world: hero3d_lit.gdshader without its studio. The light is what arrives at the place they stand
// (six colours, w3_actor), the live flames at their feet (the light grid) and the live sun.
render_mode cull_disabled, ambient_light_disabled;

#include "res://shaders/world3d/w3_actor.gdshaderinc"

global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec3 w3_sun;      // sun or moon now, colour x strength
global uniform vec3 w3_sun_dir;  // the way its rays go
global uniform vec3 w3_sky;
global uniform vec3 w3_sun_in;   // the same in the rooms of finished sets, whose sun is stored
global uniform vec3 w3_sun_dir_in;
instance uniform float indoors = 0.0;  // 1 = in such a room

uniform float studio : hint_range(0.0, 1.0) = 0.65;  // how much of the studio's "exposure" of skin and hair is kept
uniform float rim_light : hint_range(0.0, 0.2) = 0.2;  // a thin edge of the strongest light, so figures stand out from dark rooms
uniform float least : hint_range(0.0, 0.5) = 0.52;  // the least light on a figure, however dark the place
uniform float moon_rim : hint_range(0.0, 3.0) = 2.2;  // a thin cool edge on the side of the moon (by day: of the sun)
uniform float sky_rim : hint_range(0.0, 3.0) = 1.3;  // outdoors: a soft edge of sky light, as strong by night as by day

varying flat vec2 feet;
varying float high;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap_anisotropic;

uniform sampler2D glow_tex : source_color, hint_default_black, filter_linear_mipmap_anisotropic;  // parts that shine by themselves (runes, magic stones)
uniform bool use_glow = false;
uniform bool use_albedo_tex = true;
uniform bool use_normal_map = true;
uniform bool use_orm_map = true;
uniform float normal_depth : hint_range(0.0, 2.0) = 1.15;

uniform vec3 tint_color : source_color = vec3(1.0, 1.0, 1.0);
uniform float tint_mix : hint_range(0.0, 1.0) = 0.0;
uniform float tint_gain : hint_range(0.5, 6.0) = 1.65;
uniform float tint_contrast : hint_range(0.2, 1.5) = 1.0;  // below 1 evens out light and dark parts before dyeing (a white horse has no black legs)
uniform bool selective_metal = true;
uniform bool bare_metal_only = false;  // dye only grey metal: wood, leather, gold, stones and paint keep their colours

// Skin and hair (Hero3DSprite.SKIN / HAIR). The lamps are set for dark cloth and metal: bare skin under them burnt
// out to white, so it takes less light and shines less.
uniform bool is_skin = false;  // the dye leaves the painted underwear and the eyes alone
uniform float exposure : hint_range(0.0, 1.0) = 1.0;
uniform float rough_min : hint_range(0.0, 1.0) = 0.30;
uniform float metal_amount : hint_range(0.0, 1.0) = 1.0;
uniform float specular_amount : hint_range(0.0, 1.0) = 0.5;
// Worn armour (Hero3DSprite.ARMOR): its metal is painted dark, for studio lamps; under the game's sun it was nearly black.
// 1 = as painted; lower = the dark metal is drawn lighter, the bright edges hardly. Cloth and leather are left alone.
uniform float metal_lift : hint_range(0.3, 1.0) = 1.0;

// skin hidden under close-fitting clothes (assets/hero3d/masks, docs/outfit_install_guide.md)
uniform sampler2D body_mask_tex : hint_default_black, filter_linear;
uniform bool use_body_mask = false;

// Townsfolk (Crowd): body, clothes and hair are one mesh with one picture, whose alpha says what is what: 1 skin, 0.5 hair, 0 clothes
uniform bool zones = false;
uniform vec3 skin_tint : source_color = vec3(0.9, 0.77, 0.63);
uniform vec3 hair_tint : source_color = vec3(0.48, 0.32, 0.19);
uniform float zones_lift = 1.5;  // times as light in the dark tones, white stays white: clothes stay readable when the person is 60 pixels tall

void vertex() {
	feet = MODEL_MATRIX[3].xz;
	high = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y;
}

void fragment() {
	if (use_body_mask && texture(body_mask_tex, UV).r > 0.45) {
		discard;
	}
	vec4 pic = use_albedo_tex ? texture(albedo_tex, UV) : vec4(0.55, 0.55, 0.55, 0.0);
	vec3 col = pic.rgb;
	bool skin_here = is_skin;
	vec3 dye = tint_color;
	float dye_mix = tint_mix;
	float least_rough = rough_min;
	float metals = metal_amount;
	float shiny = specular_amount;
	if (zones && pic.a > 0.25) {  // (as ActorRig.SKIN, HAIR and their dyes)
		skin_here = pic.a > 0.75;
		dye = skin_here ? skin_tint : hair_tint;
		dye_mix = 0.0;  // (dyed below)
		least_rough = skin_here ? 0.62 : 0.55;
		metals = 0.0;
		shiny = skin_here ? 0.3 : 0.4;
	}
	vec3 orm = use_orm_map ? texture(orm_tex, UV).rgb : vec3(1.0, 0.55, 0.25);
	float ao = orm.r;
	float rough = clamp(orm.g, least_rough, 0.92);
	float metal = orm.b * metals;
	if (metal_lift < 0.999) {
		float l0 = max(dot(col, vec3(0.299, 0.587, 0.114)), 0.0005);
		col = min(col * mix(1.0, pow(l0, metal_lift - 1.0), smoothstep(0.15, 0.55, orm.b)), vec3(1.0));
	}

	if (dye_mix > 0.001) {
		float cmax = max(col.r, max(col.g, col.b));
		float cmin = min(col.r, min(col.g, col.b));
		float sat = (cmax > 0.001) ? ((cmax - cmin) / cmax) : 0.0;
		float luma = dot(col, vec3(0.299, 0.587, 0.114));

		// Selective masking: dye neutral/metallic steel plates while keeping colored accents
		// (crimson tabard, gold trim, brown leather) crisp and intact.
		float mask = 1.0;
		if (selective_metal) {
			float is_neutral = 1.0 - smoothstep(0.16, 0.38, sat);
			float is_metal = smoothstep(0.15, 0.65, metal);
			mask = clamp(max(is_neutral, is_metal * 0.9), 0.0, 1.0);
		}
		if (bare_metal_only) {
			mask = (1.0 - smoothstep(0.16, 0.38, sat)) * smoothstep(0.15, 0.45, orm.b);
		}
		if (skin_here) {
			mask = smoothstep(0.20, 0.45, sat);
		}

		// Preserve full dark-to-bright micro-contrast (seams stay dark, bevels shine)
		vec3 dyed = dye * (pow(luma, tint_contrast) * tint_gain);
		// Subtle ridge highlight only on metallic/armor surfaces (never blow out skin/hair/cloth)
		float ridge_amt = selective_metal ? (pow(luma, 2.4) * 0.35 * smoothstep(0.15, 0.7, metal)) : 0.0;
		vec3 ridge = mix(dye, vec3(1.0), 0.35) * ridge_amt;
		col = mix(col, clamp(dyed + ridge, vec3(0.0), vec3(1.0)), dye_mix * mask);
	}

	if (zones && pic.a > 0.25) {  // their own colour as the old pictures show it (ore_tint.gdshader's dye), not the studio's
		vec3 painted = pow(pic.rgb, vec3(1.0 / 2.2));
		float lum = dot(painted, vec3(0.30, 0.59, 0.11));
		vec3 own = pow(dye, vec3(1.0 / 2.2)) * clamp(skin_here ? 0.26 + lum * 0.92 : 0.38 + lum * 0.95, 0.0, 1.4);
		col = pow(mix(painted, own, 0.9), vec3(2.2));
	} else if (zones) {
		col = pow(col * zones_lift / (1.0 + col * (zones_lift - 1.0)), vec3(1.2));
	} else {
		// Skin and hair were set for the hero's own studio lamps (exposure 0.20 and 0.45); in the room's light they are what they are.
		col = pow(col, vec3(1.2)) * pow(exposure, studio);  // (deeper too: the studio's film did that)
	}
	if (zones) {
		metal *= 0.6;  // (buckles and studs would glitter as single pixels)
		rough = max(rough, 0.5);
	}
	vec3 n = NORMAL;
	if (use_normal_map) {
		vec3 t = texture(normal_tex, UV).rgb * 2.0 - 1.0;
		t.z = sqrt(max(0.0, 1.0 - dot(t.xy, t.xy)));
		n = normalize(mix(NORMAL, TANGENT * t.x + BINORMAL * t.y + NORMAL * t.z, normal_depth));
	}
	float shade = mix(1.0, ao, 0.65);
	vec3 lit = w3_cube(n, INV_VIEW_MATRIX) * shade;
	vec3 back = w3_cube(reflect(-VIEW, n), INV_VIEW_MATRIX);  // what a shiny surface mirrors, as blurred as six colours are
	vec2 g = (feet - w3_grid_rect.xy) * w3_grid_rect.z;
	vec3 grid = texture(w3_grid, g).rgb * w3_grid_rect.w * exp(-max(high - 1.2, 0.0));
	lit += grid * (0.7 + 0.3 * n.y);
	lit = w3_least(lit, n, least * shade);
	back = w3_least(back, n, least * 0.8);
	back += grid * 0.6;
	vec3 f0 = mix(vec3(0.08 * shiny), col, metal);
	// a thin edge from the side the most light comes from
	vec3 wn = (INV_VIEW_MATRIX * vec4(n, 0.0)).xyz;
	vec3 most = cube_0;
	float side = wn.x;
	if (dot(cube_1, vec3(1.0)) > dot(most, vec3(1.0))) { most = cube_1; side = -wn.x; }
	if (dot(cube_2, vec3(1.0)) > dot(most, vec3(1.0))) { most = cube_2; side = wn.y; }
	if (dot(cube_4, vec3(1.0)) > dot(most, vec3(1.0))) { most = cube_4; side = wn.z; }
	if (dot(cube_5, vec3(1.0)) > dot(most, vec3(1.0))) { most = cube_5; side = -wn.z; }
	float rim = pow(1.0 - clamp(dot(n, VIEW), 0.0, 1.0), 4.0) * rim_light * smoothstep(-0.1, 0.6, side);
	// and a second one from the moon's side, as strong by night as by day: its colour counts, not its strength
	vec3 from = indoors > 0.5 ? w3_sun_dir_in : w3_sun_dir;
	vec3 moon = indoors > 0.5 ? w3_sun_in : w3_sun;
	moon /= max(max(moon.r, max(moon.g, moon.b)), 0.001);
	vec3 smooth_n = normalize(NORMAL);  // (without the bumps, or the edge falls apart into dots)
	float edge = pow(1.0 - clamp(dot(smooth_n, VIEW), 0.0, 1.0), 1.8) * smoothstep(0.05, 0.75, dot((INV_VIEW_MATRIX * vec4(smooth_n, 0.0)).xyz, -from)) * smoothstep(-0.05, 0.12, dot(smooth_n, VIEW)) * moon_rim;
	EMISSION = (0.10 + 0.60 * col) * moon * edge * shade;
	if (indoors < 0.5) {  // under the open sky its light also catches head, shoulders and arms from behind
		float over = pow(1.0 - clamp(dot(smooth_n, VIEW), 0.0, 1.0), 2.2) * smoothstep(-0.05, 0.12, dot(smooth_n, VIEW)) * smoothstep(-0.55, 0.45, (INV_VIEW_MATRIX * vec4(smooth_n, 0.0)).y);
		EMISSION += (0.16 + 0.70 * col) * w3_sky / max(w3_sky.b, 0.001) * over * sky_rim * shade;
	}
	EMISSION += col * (1.0 - metal * 0.75) * lit + f0 * back * (1.15 - rough) * mix(0.5, 1.6, metal) + (0.05 + 0.95 * col) * most * rim * shade;
	if (use_glow) {
		EMISSION += texture(glow_tex, UV).rgb;
	}
	ALBEDO = col;
	SPECULAR = shiny;
	ROUGHNESS = rough;
	METALLIC = metal;
	NORMAL = n;
}

void light() {
	// only the live sun or moon reaches this; everything else is in EMISSION
	vec3 c = ATTENUATION * LIGHT_COLOR / PI * (1.0 - step(0.5, indoors));
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c;
	vec3 h = normalize(LIGHT + VIEW);
	SPECULAR_LIGHT += pow(max(dot(NORMAL, h), 0.0), mix(120.0, 4.0, ROUGHNESS)) * (1.0 - ROUGHNESS) * SPECULAR_AMOUNT * c;
}
