shader_type spatial;
// Outdoor Cycles-PBR Graveyard & Monument Shader (S5-15: scripts/world3d/poi_layer.gd).
// Drives Cycles-baked albedo + tangent-space normal/AO atlases (gy_crypt, gy_props, cr_furnish, cr_stubs) with:
//   - Full SkyClock day/dusk/night lighting + moonlight desaturation in unlit shadows
//   - Directional 5-tap LightGrid gradient bump lighting for crisp brick & bark relief
//   - Physically-inspired deep subterranean orange dungeon glow inside gy_crypt_entrance (zero flat sticker, zero outer bleed!)
//   - Exact set_lit.gdshader --voxel=0.0625 block-size snapping.
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform float w3_live_sun;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;

uniform sampler2D col_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D nrm_tex : filter_linear_mipmap_anisotropic, repeat_enable;
uniform float crypt_glow_mode = 0.0;  // 1.0 on gy_crypt_entrance: deep radial warm dungeon glow inside stairwell!
uniform float glow_tag_enabled = 0.0; // 1.0 ONLY on gy_props (lantern glass/candle tips); 0.0 on cr_furnish/cr_stubs!
uniform float albedo_boost = 1.15;
uniform float spec_boost = 0.28;

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec3 local_pos;
varying vec3 local_nrm;
varying vec4 v_col;

float hash31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.yzx + 33.33);
	return fract((p.x + p.y) * p.z);
}

void vertex() {
	local_pos = VERTEX;
	local_nrm = normalize(NORMAL);
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_col = COLOR;
}

void fragment() {
	vec2 uv = UV;
	vec3 at = world_pos;
	vec3 wn = normalize(world_nrm);
	float block = 1.0;

	if (w3_voxel > 0.0) {
		vec3 cell = floor((world_pos - wn * w3_voxel * 0.45) / w3_voxel);
		vec3 d = (cell + 0.5) * w3_voxel - world_pos;
		d -= wn * dot(d, wn);
		vec3 px = dFdx(world_pos);
		vec3 py = dFdy(world_pos);
		float xx = dot(px, px);
		float xy = dot(px, py);
		float yy = dot(py, py);
		float det = max(xx * yy - xy * xy, 1e-12);
		float dpx = dot(d, px);
		float dpy = dot(d, py);
		vec2 k = vec2(yy * dpx - xy * dpy, xx * dpy - xy * dpx) / det;
		uv += dFdx(UV) * k.x + dFdy(UV) * k.y;
		at += d;
		vec3 q = -d / (w3_voxel * 0.5);
		float edge = max(abs(q.x), max(abs(q.y), abs(q.z)));
		block = (0.90 + 0.20 * hash31(cell)) * mix(1.0, 0.76, smoothstep(0.70, 0.98, edge));
	}

	vec4 c_smp = texture(col_tex, uv);
	vec4 n_smp = texture(nrm_tex, uv);
	vec3 alb = c_smp.rgb * albedo_boost * block;
	float ao = mix(0.45, 1.0, n_smp.a);

	// Safe tangent-space normal bump (works cleanly with or without explicit glTF tangents!)
	vec3 tn = vec3(n_smp.rg * 2.0 - 1.0, 0.0);
	tn.z = sqrt(max(1.0 - dot(tn.xy, tn.xy), 0.05));
	vec3 bn = wn;
	if (length(TANGENT) > 0.1 && length(BINORMAL) > 0.1) {
		NORMAL_MAP = vec3(n_smp.rg, tn.z * 0.5 + 0.5);
		NORMAL_MAP_DEPTH = 0.85;
		vec3 w_tan = normalize((INV_VIEW_MATRIX * vec4(TANGENT, 0.0)).xyz);
		vec3 w_bin = normalize((INV_VIEW_MATRIX * vec4(BINORMAL, 0.0)).xyz);
		bn = normalize(w_tan * tn.x * 0.65 + w_bin * tn.y * 0.65 + wn);
	} else {
		// Derive tangent basis from UV derivatives for un-triangulated meshes
		vec3 dp1 = dFdx(world_pos);
		vec3 dp2 = dFdy(world_pos);
		vec2 duv1 = dFdx(uv);
		vec2 duv2 = dFdy(uv);
		vec3 dp2perp = cross(dp2, wn);
		vec3 dp1perp = cross(wn, dp1);
		vec3 T = dp2perp * duv1.x + dp1perp * duv2.x;
		vec3 B = dp2perp * duv1.y + dp1perp * duv2.y;
		float invmax = inversesqrt(max(dot(T, T), dot(B, B)) + 1e-8);
		bn = normalize((T * tn.x + B * tn.y) * invmax * 0.65 + wn);
	}

	// Outdoor SkyClock ambient + directional sun/moon lighting
	vec3 sky_eff = max(w3_sky, vec3(0.032, 0.052, 0.095));
	float ndl = max(dot(bn, -w3_sun_dir), 0.0);
	vec3 lit = sky_eff * (0.55 + 0.42 * max(bn.y, 0.0))
		+ w3_sun * (0.10 + (1.0 - w3_live_sun) * ndl);
	lit *= ao;

	// 5-tap LightGrid lookup with directional gradient catch on stone & bark relief!
	vec2 g = (at.xz + bn.xz * 0.28 - w3_grid_rect.xy) * w3_grid_rect.z;
	vec2 ge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
	float gm = ge.x * ge.y;
	vec3 l_c = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * gm;
	float hstep = 0.45 * w3_grid_rect.z;
	vec3 l_px = texture(w3_grid, clamp(g + vec2(hstep, 0.0), vec2(0.01), vec2(0.99))).rgb;
	vec3 l_nx = texture(w3_grid, clamp(g - vec2(hstep, 0.0), vec2(0.01), vec2(0.99))).rgb;
	vec3 l_pz = texture(w3_grid, clamp(g + vec2(0.0, hstep), vec2(0.01), vec2(0.99))).rgb;
	vec3 l_nz = texture(w3_grid, clamp(g - vec2(0.0, hstep), vec2(0.01), vec2(0.99))).rgb;
	vec3 ldir = normalize(vec3(dot(l_px - l_nx, vec3(0.333)), 0.42, dot(l_pz - l_nz, vec3(0.333))) + vec3(0.0, 0.15, 0.0));
	float l_catch = 0.58 + 0.56 * max(dot(bn, ldir), 0.0);
	vec3 lamp_raw = l_c * l_catch * (1.0 - 0.78 * smoothstep(0.32, 0.52, w3_sky.g));
	vec3 lamp = lamp_raw / (vec3(1.0) + lamp_raw * 0.34);

	// Cool moonlight blue shift in unlit night shadows
	const vec3 GREY = vec3(0.30, 0.55, 0.15);
	float night = smoothstep(0.34, 0.14, w3_sky.g);
	float dark = night * 0.72;
	dark *= dot(lit, GREY) / (dot(lit, GREY) + 1.8 * dot(lamp, GREY) + 0.02);
	alb = mix(alb, dot(alb, GREY) * vec3(0.64, 0.88, 1.36), dark);
	lit += lamp;

	vec3 self_glow = vec3(0.0);
	float rough = 0.86;
	float tag = v_col.a;

	if (crypt_glow_mode > 0.5) {
		// Deep subterranean molten amber-orange dungeon radiance strictly inside the recessed vaulted stairwell!
		// Outer mossy masonry (tag < 0.30) receives ZERO internal glow -> zero side-cheek light leaks!
		if (tag >= 0.30) {
			vec3 core_pos = vec3(0.0, -0.58, -1.65);
			vec3 to_core = core_pos - local_pos;
			float dist = length(to_core);
			vec3 dir_c = to_core / max(dist, 0.001);
			float facing = 0.34 + 0.66 * max(dot(normalize(local_nrm), dir_c), 0.0);
			float atten = exp(-dist * 0.92);
			float deep_core = smoothstep(0.68, 0.90, tag) * smoothstep(-0.75, -1.55, local_pos.z);
			float night_boost = mix(0.62, 1.18, night);
			// Rich fiery amber-orange gradient illuminating EVERY descending stone step & brick vault, hottest deep in arch!
			vec3 brick_fire = alb * vec3(6.2, 1.95, 0.28) * atten * facing * 2.10 * night_boost;
			vec3 throat_glow = vec3(1.85, 0.66, 0.11) * (deep_core * 1.05 + atten * atten * 0.52) * night_boost;
			self_glow = brick_fire + throat_glow;
		}
	} else if (glow_tag_enabled > 0.5 && tag >= 0.75 && tag <= 0.95) {
		// Warm amber glowing lantern glass & beeswax candle tips ONLY on tagged gy_props!
		float night_boost = mix(0.65, 1.10, night);
		self_glow = vec3(1.45, 0.82, 0.24) * night_boost;
		rough = 0.25;
	}

	ALBEDO = alb;
	ROUGHNESS = rough;
	SPECULAR = spec_boost;
	EMISSION = alb * lit + self_glow;
}

void light() {
	vec3 c = ATTENUATION * LIGHT_COLOR / PI;
	DIFFUSE_LIGHT += max(dot(NORMAL, LIGHT), 0.0) * c;
}
