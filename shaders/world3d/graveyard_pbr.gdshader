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
float n3(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(hash31(i), hash31(i + vec3(1,0,0)), f.x), mix(hash31(i + vec3(0,1,0)), hash31(i + vec3(1,1,0)), f.x), f.y),
		mix(mix(hash31(i + vec3(0,0,1)), hash31(i + vec3(1,0,1)), f.x), mix(hash31(i + vec3(0,1,1)), hash31(i + vec3(1,1,1)), f.x), f.y),
		f.z
	);
}
float fbm3(vec3 p) {
	return n3(p) * 0.54 + n3(p * 2.17 + 4.3) * 0.30 + n3(p * 4.63 - 2.1) * 0.16;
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
	float ao = mix(0.32, 1.0, n_smp.a);

	// Infinite-resolution world-space chiseled granite / ashlar mortar / weathered moss & rainwater grime overlay on cathedral!
	if (crypt_glow_mode > 0.5 && v_col.a < 0.32) {
		float stone_g = fbm3(at * 5.8);
		float fine_g = n3(at * 24.0) * 0.65 + n3(at * 48.0) * 0.35;
		// Coursed ashlar horizontal/vertical mortar joints on vertical walls (|wn.y| < 0.55)
		float wall_m = 1.0 - smoothstep(0.35, 0.65, abs(wn.y));
		float row_idx = floor(local_pos.y * 3.2);
		float m_y = smoothstep(0.06, 0.015, abs(fract(local_pos.y * 3.2) - 0.5));
		float horiz = (abs(wn.x) > abs(wn.z)) ? local_pos.z : local_pos.x;
		float m_x = smoothstep(0.055, 0.012, abs(fract(horiz * 1.45 + row_idx * 0.5) - 0.5));
		float mortar = max(m_y, m_x * 0.85) * wall_m;
		// Vertical dark rainwater weathering streaks & foot dampness
		float streak = fbm3(vec3(at.x * 2.8, at.y * 0.55, at.z * 2.8));
		float foot_grime = smoothstep(1.25, 0.0, local_pos.y);
		// Upward-facing damp olive moss & roof lichen clinging to stone ledges & slate seams
		float moss_n = fbm3(at * 1.65 + 7.2);
		float moss_mask = smoothstep(0.28, 0.72, wn.y) * smoothstep(0.46, 0.72, moss_n);
		alb *= mix(0.68, 1.24, stone_g) * mix(0.82, 1.16, fine_g);
		alb *= (1.0 - mortar * 0.42);
		alb *= mix(1.0, 0.70, smoothstep(0.42, 0.76, streak) * 0.55 + foot_grime * 0.32);
		alb = mix(alb, vec3(0.085, 0.135, 0.052), moss_mask * 0.52);
		// Micro-chisel normal perturbation so sunlight rakes across weathered stone grain!
		vec3 dp = vec3(
			n3((at + vec3(0.025, 0.0, 0.0)) * 18.0) - n3((at - vec3(0.025, 0.0, 0.0)) * 18.0),
			n3((at + vec3(0.0, 0.025, 0.0)) * 18.0) - n3((at - vec3(0.0, 0.025, 0.0)) * 18.0),
			n3((at + vec3(0.0, 0.0, 0.025)) * 18.0) - n3((at - vec3(0.0, 0.0, 0.025)) * 18.0)
		);
		wn = normalize(wn - dp * 0.42);
	}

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
		// Deep fiery molten amber-orange dungeon radiance radiating from inside the hollowed Gothic Cathedral nave!
		// Outer cathedral stone/slate/spires (tag < 0.30) receive ZERO internal glow -> zero outer light leaks!
		// Swung-open oak cathedral doors (tag ~0.40) catch warm doorway rim firelight; inner vault ribs & back wall (tag >= 0.50) blaze!
		if (tag >= 0.30) {
			vec3 core_pos = vec3(0.0, 1.35, -0.95);
			vec3 to_core = core_pos - local_pos;
			float dist = length(to_core);
			vec3 dir_c = to_core / max(dist, 0.001);
			float facing = 0.28 + 0.72 * max(dot(normalize(local_nrm), dir_c), 0.0);
			float atten = exp(-dist * 0.52);
			float deep_core = smoothstep(0.68, 0.90, tag) * smoothstep(0.25, -1.60, local_pos.z);
			float door_rim = smoothstep(0.32, 0.44, tag) * (1.0 - smoothstep(0.44, 0.50, tag));
			float night_boost = mix(0.72, 1.24, night);
			// Warm fiery molten amber-orange glow illuminating the cathedral vault & open oak doors + subtle green threshold spill!
			vec3 brick_fire = alb * vec3(5.8, 1.85, 0.26) * atten * facing * mix(2.15, 1.35, door_rim) * night_boost;
			vec3 throat_glow = vec3(2.25, 0.82, 0.14) * (deep_core * 1.15 + atten * atten * 0.42 * (1.0 - door_rim)) * night_boost;
			float low_green = smoothstep(1.10, 0.05, local_pos.y) * smoothstep(0.20, 2.50, local_pos.z) * (1.0 - deep_core);
			vec3 mist_bounce = alb * vec3(0.55, 1.65, 0.85) * low_green * 0.95 * night_boost;
			self_glow = brick_fire + throat_glow + mist_bounce;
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
