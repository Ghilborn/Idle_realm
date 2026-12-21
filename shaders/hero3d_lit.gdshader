shader_type spatial;
render_mode cull_disabled;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic;
uniform sampler2D orm_tex : hint_default_white, filter_linear_mipmap_anisotropic;

uniform bool use_albedo_tex = true;
uniform bool use_normal_map = true;
uniform bool use_orm_map = true;
uniform float normal_depth : hint_range(0.0, 2.0) = 1.15;

uniform vec3 tint_color : source_color = vec3(1.0, 1.0, 1.0);
uniform float tint_mix : hint_range(0.0, 1.0) = 0.0;
uniform float tint_gain : hint_range(0.5, 3.0) = 1.65;
uniform bool selective_metal = true;

void fragment() {
	vec3 col = use_albedo_tex ? texture(albedo_tex, UV).rgb : vec3(0.55);
	vec3 orm = use_orm_map ? texture(orm_tex, UV).rgb : vec3(1.0, 0.55, 0.25);
	float ao = orm.r;
	float rough = clamp(orm.g, 0.30, 0.92);
	float metal = orm.b;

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

		// Preserve full dark-to-bright micro-contrast (seams stay dark, bevels shine)
		vec3 dyed = tint_color * (luma * tint_gain);
		// Subtle ridge highlight only on metallic/armor surfaces (never blow out skin/hair/cloth)
		float ridge_amt = selective_metal ? (pow(luma, 2.4) * 0.35 * smoothstep(0.15, 0.7, metal)) : 0.0;
		vec3 ridge = mix(tint_color, vec3(1.0), 0.35) * ridge_amt;
		col = mix(col, clamp(dyed + ridge, vec3(0.0), vec3(1.0)), tint_mix * mask);
	}

	ALBEDO = col;
	AO = ao;
	AO_LIGHT_AFFECT = 0.65;
	ROUGHNESS = rough;
	METALLIC = metal;
	if (use_normal_map) {
		NORMAL_MAP = texture(normal_tex, UV).rgb;
		NORMAL_MAP_DEPTH = normal_depth;
	}
}
