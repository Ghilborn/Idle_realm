shader_type spatial;
render_mode cull_disabled;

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
uniform float shadow_lift : hint_range(0.0, 0.5) = 0.0;  // light on the shaded side too: eyes and mouth under a sun from above
uniform float rough_min : hint_range(0.0, 1.0) = 0.30;
uniform float metal_amount : hint_range(0.0, 1.0) = 1.0;
uniform float specular_amount : hint_range(0.0, 1.0) = 0.5;
// Worn armour (Hero3DSprite.ARMOR): its metal is painted dark, for studio lamps; under the game's sun it was nearly black.
// 1 = as painted; lower = the dark metal is drawn lighter, the bright edges hardly. Cloth and leather are left alone.
uniform float metal_lift : hint_range(0.3, 1.0) = 1.0;

// skin hidden under close-fitting clothes (assets/hero3d/masks, docs/outfit_install_guide.md)
uniform sampler2D body_mask_tex : hint_default_black, filter_linear;
uniform bool use_body_mask = false;

void fragment() {
	if (use_body_mask && texture(body_mask_tex, UV).r > 0.45) {
		discard;
	}
	vec3 col = use_albedo_tex ? texture(albedo_tex, UV).rgb : vec3(0.55);
	vec3 orm = use_orm_map ? texture(orm_tex, UV).rgb : vec3(1.0, 0.55, 0.25);
	float ao = orm.r;
	float rough = clamp(orm.g, rough_min, 0.92);
	float metal = orm.b * metal_amount;
	if (metal_lift < 0.999) {
		float l0 = max(dot(col, vec3(0.299, 0.587, 0.114)), 0.0005);
		col = min(col * mix(1.0, pow(l0, metal_lift - 1.0), smoothstep(0.15, 0.55, orm.b)), vec3(1.0));
	}

	if (tint_mix > 0.001) {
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
		if (is_skin) {
			mask = smoothstep(0.20, 0.45, sat);
		}

		// Preserve full dark-to-bright micro-contrast (seams stay dark, bevels shine)
		vec3 dyed = tint_color * (pow(luma, tint_contrast) * tint_gain);
		// Subtle ridge highlight only on metallic/armor surfaces (never blow out skin/hair/cloth)
		float ridge_amt = selective_metal ? (pow(luma, 2.4) * 0.35 * smoothstep(0.15, 0.7, metal)) : 0.0;
		vec3 ridge = mix(tint_color, vec3(1.0), 0.35) * ridge_amt;
		col = mix(col, clamp(dyed + ridge, vec3(0.0), vec3(1.0)), tint_mix * mask);
	}

	ALBEDO = col * exposure;
	SPECULAR = specular_amount;
	EMISSION = col * shadow_lift;
	if (use_glow) {
		EMISSION += texture(glow_tex, UV).rgb;
	}
	AO = ao;
	AO_LIGHT_AFFECT = 0.65;
	ROUGHNESS = rough;
	METALLIC = metal;
	if (use_normal_map) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
		NORMAL_MAP_DEPTH = normal_depth;
	}
}
