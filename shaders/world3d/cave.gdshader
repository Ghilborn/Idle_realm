shader_type spatial;
// AAA Sculpted Underground Cavern & Mine Shader (S5-10: scripts/world3d/cave_3d.gd).
// Drives both the watertight chunk floor/void core AND the Blender-sculpted, Cycles-AO-baked modular rock kit
// (mi_rock_cliff/rim/boulder/scree/stalag) using dedicated 100%-seamless 1024x1024 PBR rock & gravelly floor maps:
// - Walls & rock formations: triplanar cleaved quarry rock (macro + micro pores), Cycles-baked crevice/contact AO
//   in COLOR.r, back-crown black-void fade in COLOR.g, crisp fractured ridge highlights, mineral ochre crevices,
//   fine ore nodules, and rare wall-only crystal flecks.
// - Floors: dark gritty cavern earth + weathered bedrock + dusty gravel with glistening shallow damp puddles
//   catching pinpoint warm torch reflections.
// - Smooth by default + crisp --voxel=0.0625 block-size slider support.
render_mode ambient_light_disabled, cull_back;

global uniform vec3 w3_sky;
global uniform vec4 w3_grid_rect;
global uniform float w3_voxel;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
global uniform vec4 w3_hero;

uniform sampler2D rock_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D rock_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D floor_albedo : source_color, repeat_enable, filter_linear_mipmap_anisotropic;
uniform sampler2D floor_nrm : repeat_enable, filter_linear_mipmap_anisotropic;
uniform vec2 origin = vec2(0.0);

uniform vec3 rock_tint = vec3(0.42, 0.41, 0.40);
uniform vec3 floor_tint = vec3(0.42, 0.36, 0.31);
uniform vec3 gravel_tint = vec3(0.40, 0.39, 0.38);
uniform vec3 ambient_col = vec3(0.068, 0.112, 0.215);
uniform float wetness = 0.45;
uniform float puddle_level = 0.24;
uniform vec3 ore_col = vec3(0.96, 0.58, 0.24);
uniform float ore_amount = 0.24;
uniform vec3 crystal_col = vec3(0.24, 0.80, 0.98);
uniform float crystal_amount = 0.08;
uniform float lava_glow = 0.0;
uniform bool prop_mode = false;

const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
const vec3 CAMERA_RIGHT = vec3(0.7071068, 0.0, -0.7071068);
const vec3 CAMERA_UP = vec3(-0.3535534, 0.8660254, -0.3535534);
const float HOLE_R = 4.2;
const mat2 ROT_A = mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80));
const mat2 ROT_B = mat2(vec2(0.5403, -0.8415), vec2(0.8415, 0.5403));

varying vec3 world_pos;
varying vec3 world_nrm;
varying vec4 v_col;
varying vec2 v_uv;
varying flat float v_eye;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float hash31(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.x + p.y) * p.z);
}

float vnoise2(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	vec2 u = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x),
		u.y
	);
}

float fbm2(vec2 p) {
	p = ROT_B * p;
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 3; i++) {
		v += a * vnoise2(p);
		p = ROT_A * p * 2.07 + vec2(17.1, 31.7);
		a *= 0.5;
	}
	return v;
}

vec2 voronoi_spot(vec2 p) {
	vec2 n = floor(p);
	vec2 f = fract(p);
	float d1 = 8.0;
	float id = 0.0;
	for (int j = -1; j <= 1; j++) {
		for (int i = -1; i <= 1; i++) {
			vec2 g = vec2(float(i), float(j));
			vec2 cell_id = n + g;
			vec2 o = vec2(hash21(cell_id), hash21(cell_id + vec2(37.2, 17.9)));
			vec2 r = g + o - f;
			float d = dot(r, r);
			if (d < d1) {
				d1 = d;
				id = o.x;
			}
		}
	}
	return vec2(sqrt(d1), id);
}

// Crisp height-masked rotated dual-tap sampling on 100%-seamless 1024x1024 floor PBR maps (zero repeat!)
void sample_floor_crisp(vec2 uv, float mix_field, out vec3 alb, out vec4 nrm) {
	vec2 uv2 = ROT_A * uv + vec2(0.37, 0.53);
	vec3 a1 = texture(floor_albedo, uv).rgb;
	vec4 n1 = texture(floor_nrm, uv);
	vec3 a2 = texture(floor_albedo, uv2).rgb;
	vec4 n2 = texture(floor_nrm, uv2);
	vec2 t2 = (n2.rg * 2.0 - 1.0) * mat2(vec2(0.80, -0.60), vec2(0.60, 0.80));
	n2.rg = t2 * 0.5 + 0.5;
	float s = clamp(mix_field * 2.0 - 1.0, -1.0, 1.0);
	float t = smoothstep(-0.22, 0.22, s + (n2.a - n1.a) * 0.55);
	alb = mix(a1, a2, t);
	nrm = mix(n1, n2, t);
}

// Triplanar sampling of our 1024x1024 sculpted quarry rock PBR maps
void triplanar_rock(vec3 wp, vec3 wn, float inv_span, float bump_strength, out vec3 alb, out vec3 n_out, out float rough, out float cav) {
	vec3 w = pow(abs(wn), vec3(5.0));
	w /= max(w.x + w.y + w.z, 1e-4);

	vec2 uv_x = wp.zy * inv_span;
	vec2 uv_y = wp.xz * inv_span;
	vec2 uv_z = wp.xy * inv_span;

	vec3 ax = texture(rock_albedo, uv_x).rgb;
	vec3 ay = texture(rock_albedo, uv_y).rgb;
	vec3 az = texture(rock_albedo, uv_z).rgb;
	alb = ax * w.x + ay * w.y + az * w.z;

	vec4 nx = texture(rock_nrm, uv_x);
	vec4 ny = texture(rock_nrm, uv_y);
	vec4 nz = texture(rock_nrm, uv_z);

	vec2 tx = (nx.rg * 2.0 - 1.0) * bump_strength;
	vec2 ty = (ny.rg * 2.0 - 1.0) * bump_strength;
	vec2 tz = (nz.rg * 2.0 - 1.0) * bump_strength;

	vec3 wx = normalize(vec3(wn.x, wn.y + tx.y, wn.z + tx.x * sign(wn.x)));
	vec3 wy = normalize(vec3(wn.x + ty.x, wn.y, wn.z - ty.y));
	vec3 wz = normalize(vec3(wn.x + tz.x * sign(wn.z), wn.y + tz.y, wn.z));
	n_out = normalize(wx * w.x + wy * w.y + wz * w.z);

	rough = nx.b * w.x + ny.b * w.y + nz.b * w.z;
	cav = nx.a * w.x + ny.a * w.y + nz.a * w.z;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	world_nrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_col = COLOR;
	v_uv = UV;
	v_eye = dot(INV_VIEW_MATRIX[2].xyz, TO_CAMERA) > 0.999 ? 1.0 : 0.0;
}

void fragment() {
	float openness = clamp(v_col.r, 0.0, 1.0);
	float black_fade = clamp(v_col.g, 0.0, 1.0);
	float kind = v_col.b;  // 0.0 = backing void/core, 0.5 = Blender-sculpted Cycles-baked rock, 1.0 = cavern floor
	float rock_var = v_col.a;
	bool is_floor = kind > 0.75;

	// Hero cutout dither when behind tall rock walls
	if (!is_floor && w3_hero.w > 0.0 && v_eye > 0.5 && world_pos.y > w3_hero.y + 0.45) {
		vec3 d_hero = world_pos - w3_hero.xyz - vec3(0.0, 0.9, 0.0);
		if (dot(d_hero, TO_CAMERA) > 0.35) {
			float dist2 = length(vec2(dot(d_hero, CAMERA_RIGHT), dot(d_hero, CAMERA_UP)));
			float hole_off = 0.92 * (1.0 - smoothstep(0.75, 1.0, dist2 / HOLE_R));
			if (hole_off > 0.01) {
				const float BAYER[16] = {0.0, 8.0, 2.0, 10.0, 12.0, 4.0, 14.0, 6.0, 3.0, 11.0, 1.0, 9.0, 15.0, 7.0, 13.0, 5.0};
				int px = int(FRAGCOORD.x) % 4;
				int py = int(FRAGCOORD.y) % 4;
				if ((BAYER[py * 4 + px] + 0.5) / 16.0 < hole_off) {
					discard;
				}
			}
		}
	}

	if (!prop_mode && black_fade > 0.985) {
		ALBEDO = vec3(0.0);
		ROUGHNESS = 1.0;
		SPECULAR = 0.0;
		EMISSION = vec3(0.0);
	} else {
		vec3 at = world_pos;
		vec3 wn = normalize(world_nrm);
		bool blocky = w3_voxel > 0.0;
		float block_shade = 1.0;
		vec3 block_tilt = vec3(0.0);

		if (blocky) {
			// True 3D voxel block quantization: cohesive 6.25 cm carved blocks on BOTH walls and loose cobbles
			// (ZERO stretched diagonal ceramic mosaic-tile grout wallpaper on steep rock facets!)
			vec3 cell = floor((world_pos - wn * w3_voxel * 0.35) / w3_voxel);
			vec3 d = (cell + 0.5) * w3_voxel - world_pos;
			d -= wn * dot(d, wn);
			at += d;
			vec3 same = mod(cell + vec3(origin.x, 0.0, origin.y) / w3_voxel + 0.5, 256.0) - 0.5;
			float rnd = hash31(round(same));
			vec3 av = abs(wn);
			vec3 box_n = (av.y >= av.x && av.y >= av.z)
				? vec3(0.0, sign(wn.y), 0.0)
				: ((av.x >= av.z) ? vec3(sign(wn.x), 0.0, 0.0) : vec3(0.0, 0.0, sign(wn.z)));
			block_shade = 0.86 + 0.28 * rnd;
			block_tilt = box_n;
		}

		vec3 wp = at + vec3(origin.x, 0.0, origin.y);
		vec3 alb;
		vec3 n_world;
		float rough;
		float cav;
		float wet_val = 0.0;
		float puddle = 0.0;
		vec3 self_glow = vec3(0.0);

		if (prop_mode) {
			// --- S5-11 Sculpted Mine Props & Continuous Curved 3D Rails (Cycles-AO vertex RGB + tag in alpha!) ---
			// COLOR.a: <0.32 weathered timber/rope/stone, 0.35..0.60 hammered iron/steel/brass,
			//          0.62..0.74 glittering copper/gold ore, >=0.75 glow C (crystals, lantern glass, mining embers!)
			float tag = v_col.a;
			vec3 g_alb, g_nrm;
			float g_r, g_c;
			triplanar_rock(wp, wn, 1.0 / 0.58, 0.68, g_alb, g_nrm, g_r, g_c);
			float grain = mix(0.76, 1.24, dot(g_alb, vec3(0.333)));
			alb = v_col.rgb * grain;
			n_world = normalize(mix(wn, g_nrm, tag >= 0.75 ? 0.08 : 0.46));
			cav = mix(0.76, 1.0, g_c);
			openness = 0.88;
			black_fade = 0.0;
			is_floor = false;
			if (tag >= 0.75) {
				rough = 0.20;
				wet_val = 0.45;
				self_glow = v_col.rgb * 1.15;
			} else if (tag >= 0.60) {
				// Glittering raw ore nuggets
				rough = 0.28;
				wet_val = 0.55;
				self_glow = v_col.rgb * 0.12;
			} else if (tag >= 0.34) {
				// Oil-darkened forged-iron rails, brackets, brass fittings (zero plastic hotspot!)
				rough = 0.54;
				wet_val = 0.16;
			} else {
				// Matte weathered creosote sleepers, oak timbers, rope, organic bats
				rough = 0.96;
				wet_val = 0.0;
			}
		} else if (is_floor) {
			// --- AAA Cavern Floor (razor-crisp multi-scale grit, embedded cobbles, cracked bedrock, crisp dark puddles!) ---
			vec2 warp = vec2(fbm2(wp.xz * 0.34 + vec2(2.1, 8.4)), fbm2(wp.xz * 0.34 + vec2(15.7, 3.9))) - 0.5;
			vec2 wp_w = wp.xz + warp * 0.55;
			float macro1 = fbm2(wp_w * 0.26 + vec2(4.7, 11.3));
			float macro2 = fbm2(wp_w * 0.62 + vec2(17.9, 29.4));
			float fine_n = fbm2(wp_w * 2.10 + vec2(3.7, 8.9));
			float wall_d = clamp(v_uv.x + (macro2 - 0.5) * 0.44 + (fine_n - 0.5) * 0.18, 0.0, 1.0);
			float wall_hug = clamp(v_uv.y + (macro2 - 0.5) * 0.38, 0.0, 1.0);

			// Seamless multi-scale 1024px floor & gravel sampling (smooth organic blend — ZERO straight seams or mush!)
			vec2 uv_main = wp.xz / 1.48;
			vec2 uv_grit = wp.xz / 0.61 + warp * 0.14 + vec2(0.31, 0.57);
			vec3 base_a = texture(floor_albedo, uv_main).rgb;
			vec4 base_n = texture(floor_nrm, uv_main);
			vec3 grit_a = texture(floor_albedo, uv_grit).rgb;
			vec4 grit_n = texture(floor_nrm, uv_grit);

			// Exposed fractured dark bedrock slabs peeking organically along worn ridges & wall margins
			vec3 bed_a = texture(rock_albedo, wp.xz / 1.42 + vec2(0.14, 0.33)).rgb * gravel_tint * 1.75;
			vec4 bed_n = texture(rock_nrm, wp.xz / 1.42 + vec2(0.14, 0.33));

			// Height-blended grit overlay keeps individual embedded cobbles & crushed pebbles razor-crisp!
			float grit_w = smoothstep(-0.14, 0.14, (grit_n.a - base_n.a) * 0.85 + (0.40 + 0.26 * wall_hug - 0.50));
			alb = mix(base_a, grit_a, grit_w * 0.72) * floor_tint * 2.65;
			vec4 fn = mix(base_n, grit_n, grit_w * 0.72);

			float rock_patch = smoothstep(0.32, 0.68, macro2 * 0.62 + (1.0 - wall_d) * 0.44 + (bed_n.a - fn.a) * 0.28);
			alb = mix(alb, bed_a, rock_patch * 0.60);
			fn = mix(fn, bed_n, rock_patch * 0.64);

			// Painterly macro dusty earth & cool charcoal-slate contrast (exact Image 1 & 2 desaturated cavern earth!)
			float macro_val = fbm2(wp_w * 0.44 + vec2(9.0, 13.0));
			alb *= (0.56 + 0.80 * macro_val);
			alb *= mix(vec3(0.84, 0.88, 0.96), vec3(1.04, 0.96, 0.89), smoothstep(0.25, 0.75, macro1));

			// Crisp-edged dark glossy micro-puddles (Ref 1 df70c12a.jpg!) — NEVER a blurry beige oval specular smudge!
			float p_n = fbm2(wp_w * 0.58 + vec2(31.7, 14.3));
			float p_n2 = fbm2(wp_w * 1.75 + vec2(9.2, 47.6));
			float p_val = p_n * 0.74 + p_n2 * 0.26 - (1.0 - fn.a) * 0.08;
			float p_thresh = 0.61 - puddle_level * 0.13;
			puddle = smoothstep(p_thresh, p_thresh + 0.075, p_val) * smoothstep(0.24, 0.56, wall_d);
			float damp_rim = smoothstep(p_thresh - 0.12, p_thresh + 0.04, p_val) * wetness * smoothstep(0.14, 0.48, wall_d);
			wet_val = clamp(max(damp_rim * 0.36, puddle * 0.90), 0.0, 1.0);

			alb *= mix(1.0, 0.40, puddle) * (1.0 - 0.18 * damp_rim);

			vec2 rip = vec2(
				fbm2(wp.xz * 6.8 + vec2(3.1, 7.2)) - 0.5,
				fbm2(wp.xz * 6.8 + vec2(19.4, 2.8)) - 0.5
			) * 0.26 * puddle;
			vec2 lean = (fn.rg * 2.0 - 1.0) * vec2(1.0, -1.0) * mix(2.75, 0.22, puddle) + rip;
			n_world = normalize(wn + vec3(lean.x, 0.0, lean.y));
			rough = mix(clamp(fn.b, 0.56, 0.96), 0.14, puddle);
			rough = mix(rough, 0.34, damp_rim * 0.45);
			cav = mix(clamp(fn.a, 0.18, 1.0), 0.88, puddle * 0.40);
		} else {
			// --- AAA Blender-Sculpted Fractured Rock Cliffs, Broken Front Rims, Boulders, Scree & Stalagmites ---
			vec3 a_macro, n_macro;
			float r_macro, c_macro;
			triplanar_rock(wp, wn, 1.0 / 1.60, 1.55, a_macro, n_macro, r_macro, c_macro);

			vec3 a_micro, n_micro;
			float r_micro, c_micro;
			triplanar_rock(wp + vec3(4.7, 2.3, 9.1), wn, 1.0 / 0.58, 1.35, a_micro, n_micro, r_micro, c_micro);

			// Blend macro quarry fracture planes + fine granular close-up stone pores
			alb = a_macro * (0.72 + 0.58 * dot(a_micro, vec3(0.333))) * rock_tint * 2.55;
			n_world = normalize(mix(n_macro, n_micro, 0.40));
			rough = clamp(mix(r_macro, r_micro, 0.35), 0.44, 0.96);
			cav = clamp(c_macro * mix(0.68, 1.15, c_micro), 0.14, 1.0);

			// World-space geological patina (subtle cool slate vs dusty ochre strata so modular rocks weld seamlessly!)
			float w_hue = fbm2(wp.xz * 0.46 + vec2(wp.y * 0.28, 11.4));
			vec3 mass_hue = mix(vec3(0.86, 0.91, 1.02), vec3(1.12, 0.98, 0.85), w_hue);
			alb *= mass_hue * (0.94 + 0.12 * rock_var);

			// Crisp chipped mineral highlight along upper rock ledges & broken front-rim top facets (muted on flat floor slabs!)
			float top_edge = pow(max(wn.y, 0.0), 2.0) * (1.0 - black_fade) * smoothstep(0.06, 0.22, v_uv.x);
			alb *= 1.0 + 0.28 * top_edge;

			// Vertical damp seepage streaks
			float drip = smoothstep(0.48, 0.80, fbm2(vec2((wp.x + wp.z * 1.27) * 1.35, wp.y * 0.24))) * wetness;
			drip *= 1.0 - smoothstep(0.65, 0.95, v_uv.x);
			wet_val = clamp(drip, 0.0, 1.0);
			alb *= 1.0 - 0.26 * wet_val;
			rough = mix(rough, 0.18, wet_val);

			// Fine natural metallic ore nodules tucked inside rock wall faces
			float wall_band = smoothstep(0.14, 0.32, v_uv.x) * (1.0 - smoothstep(0.74, 0.92, v_uv.x)) * (1.0 - black_fade);
			if (ore_amount > 0.01 && wall_band > 0.01) {
				vec2 ore_v = voronoi_spot(vec2((wp.x - wp.z) * 4.5, wp.y * 5.2));
				float nodule = smoothstep(0.20, 0.05, ore_v.x) * smoothstep(0.74, 0.95, ore_v.y);
				float cluster = smoothstep(0.58, 0.82, fbm2(wp.xz * 0.65 + vec2(wp.y * 0.45, 3.1)));
				float ore_fleck = clamp(nodule * cluster * wall_band * ore_amount * 2.2, 0.0, 0.85);
				alb = mix(alb, ore_col * 0.78, ore_fleck * 0.78);
				rough = mix(rough, 0.18, ore_fleck);
				wet_val = max(wet_val, ore_fleck * 0.65);
			}

			// Rare tiny crystal flecks strictly inside deep wall pockets (few, walls only, NEVER on floors!)
			if (crystal_amount > 0.01 && wall_band > 0.01) {
				float c_patch = smoothstep(0.82, 0.93, fbm2(wp.xz * 0.58 + vec2(37.4, 14.2)));
				vec2 c_v = voronoi_spot(vec2((wp.x + wp.z) * 5.0, wp.y * 5.4));
				float c_fleck = smoothstep(0.18, 0.04, c_v.x) * smoothstep(0.76, 0.96, c_v.y);
				float crys = clamp(c_patch * c_fleck * wall_band * crystal_amount * 3.4, 0.0, 1.0);
				alb = mix(alb, crystal_col * 0.82, crys);
				self_glow += crystal_col * crys * 1.9;
				rough = mix(rough, 0.08, crys);
			}

			// Deep mine level 3: subtle hot ember glow in deep lower cracks
			if (lava_glow > 0.01) {
				float low_seam = (1.0 - cav) * (1.0 - smoothstep(0.08, 0.44, v_uv.x)) * smoothstep(0.56, 0.82, w_hue);
				self_glow += vec3(1.35, 0.28, 0.04) * low_seam * lava_glow * (1.0 - black_fade);
			}

			// Subtle dusty earth patina right at the wall-to-floor foot seam
			float foot_ao = smoothstep(0.0, 0.18, v_uv.x);
			alb *= mix(vec3(0.55, 0.48, 0.42), vec3(1.0), foot_ao);
			// Gentle dark taper near top lip into black void
			float top_dark = mix(1.0, 0.36, smoothstep(0.78, 1.0, v_uv.x));
			alb *= top_dark;
		}

		// Voxel slider support (--voxel=0.0625): snap toward world-axis voxel cube faces (ZERO mosaic wallpaper!)
		alb *= block_shade;
		if (blocky) {
			n_world = normalize(mix(n_world, block_tilt, is_floor ? 0.35 : 0.62));
		}

		// --- Directional Light-Grid Illumination (one winning warm torch vs cool dark slate cavern shadows) ---
		vec2 g_at = at.xz + (is_floor ? vec2(0.0) : wn.xz * 0.35);
		vec2 g = (g_at - w3_grid_rect.xy) * w3_grid_rect.z;
		vec2 g_edge = smoothstep(vec2(0.01), vec2(0.08), g) * smoothstep(vec2(0.99), vec2(0.92), g);
		float in_grid = g_edge.x * g_edge.y;

		vec2 eps = vec2(1.35 * w3_grid_rect.z, 0.0);
		vec3 l0 = texture(w3_grid, clamp(g, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lpx = texture(w3_grid, clamp(g + eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lnx = texture(w3_grid, clamp(g - eps.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lpz = texture(w3_grid, clamp(g + eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lnz = texture(w3_grid, clamp(g - eps.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;

		const vec3 LUMA = vec3(0.30, 0.59, 0.11);
		vec2 grad = vec2(dot(lpx - lnx, LUMA), dot(lpz - lnz, LUMA));
		float g_len = length(grad);
		vec3 l_dir = normalize(vec3(grad.x, max(0.34 * g_len, 0.06) + (is_floor ? 0.34 : clamp(1.18 - at.y, -0.35, 0.65) * 0.28), grad.y));

		float ndotl = dot(n_world, l_dir);
		// Gentle rock-face wrap so deep rock niches read as rich sculpted dark stone instead of black triangular cutouts!
		float wrap_diff = is_floor ? clamp(ndotl * 0.85 + 0.44, 0.12, 1.48) : clamp(ndotl * 0.96 + 0.30, 0.10, 1.44);
		float h_falloff = exp(-max(at.y - 1.35, 0.0) * 0.44);
		vec3 warm_raw = l0 * wrap_diff * h_falloff * (is_floor ? 1.9 : 1.4);  // (dark earth and rock: a torch still has to show on them)
		vec3 warm_diff = warm_raw / (vec3(1.0) + warm_raw * (is_floor ? 0.11 : 0.20));

		// Crisp grazing rock edge specular & tight dark-puddle pinpoint torch glints (ZERO blurry beige smudges!)
		vec2 eps_s = vec2(2.8 * w3_grid_rect.z, 0.0);
		vec3 lspx = texture(w3_grid, clamp(g + eps_s.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lsnx = texture(w3_grid, clamp(g - eps_s.xy, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lspz = texture(w3_grid, clamp(g + eps_s.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 lsnz = texture(w3_grid, clamp(g - eps_s.yx, vec2(0.01), vec2(0.99))).rgb * w3_grid_rect.w * in_grid;
		vec3 l_soft = (l0 * 2.0 + lspx + lsnx + lspz + lsnz) / 6.0;
		vec2 grad_s = vec2(dot(lspx - lsnx, LUMA), dot(lspz - lsnz, LUMA));
		vec3 l_spec_dir = is_floor ? normalize(vec3(grad_s.x * 0.65, 0.78 + length(grad_s) * 0.25, grad_s.y * 0.65)) : l_dir;

		vec3 half_v = normalize(l_spec_dir + TO_CAMERA);
		float fres = pow(1.0 - max(dot(n_world, TO_CAMERA), 0.0), 3.0);
		float spec_pow = is_floor ? mix(135.0, 22.0, rough) : mix(96.0, 14.0, rough);
		float spec_gain = is_floor ? (0.08 + 0.10 * wet_val) : (prop_mode ? (0.04 + 0.22 * wet_val) : (0.34 + 0.80 * wet_val + 0.30 * fres));
		float spec = pow(max(dot(n_world, half_v), 0.0), spec_pow) * (1.0 - rough * 0.84) * spec_gain;
		vec3 l_shine = is_floor ? (l_soft / (vec3(1.0) + l_soft * 0.35)) : l0;
		vec3 shine = l_shine * spec * h_falloff * mix(0.24, 1.0, openness);

		if (puddle > 0.05 && in_grid > 0.01) {
			// Delicate rippled torch shimmer inside crisp-edged dark puddles (zero flat mirror rectangles!)
			float glint = pow(max(dot(n_world, half_v), 0.0), 120.0);
			float rim_sh = pow(max(dot(n_world, half_v), 0.0), 32.0) * 0.09;
			shine += l_shine * (glint * 0.45 + rim_sh) * puddle * (1.0 - rough);
		}

		// Cool charcoal-slate directional ambient so every chiseled rock facet reads sharply even outside fire reach!
		float cool_dir = clamp(dot(n_world, normalize(vec3(-0.42, 0.76, -0.50))) * 0.96 + 0.38, 0.14, 1.48);
		float ao_curve = openness * openness * 0.48 + openness * 0.52;
		vec3 cool_amb = ambient_col * 1.28 * cool_dir * mix(0.24, 1.36, ao_curve);
		if (!is_floor) {
			float rim_catch = pow(max(n_world.y, 0.0), 1.6) * (1.0 - black_fade);
			cool_amb += ambient_col * vec3(0.92, 1.06, 1.24) * rim_catch * 0.88 * ao_curve;
		}

		float fire_luma = dot(warm_diff, LUMA);
		float cool_luma = dot(cool_amb, LUMA);
		float fire_share = fire_luma / (fire_luma + cool_luma * 2.25 + 0.03);
		vec3 cool_alb = mix(vec3(dot(alb, LUMA)) * vec3(0.76, 0.88, 1.12), alb, clamp(fire_share * 1.45 + 0.14, 0.0, 1.0));

		float cav_ao = clamp(cav * cav * 0.50 + cav * 0.50, 0.14, 1.0);
		vec3 total_lit = (cool_amb * mix(1.0, cav_ao, 0.94)) + (warm_diff * mix(1.0, cav_ao, 0.88) * mix(0.24, 1.0, openness));
		if (blocky) {
			total_lit *= 0.94 + 0.14 * max(dot(block_tilt, vec3(-0.35, 0.82, -0.35)), -0.35);
		}

		float vis = 1.0 - smoothstep(0.0, 1.0, black_fade);
		vis = vis * vis;

		ALBEDO = cool_alb * vis;
		ROUGHNESS = rough;
		SPECULAR = 0.0;
		NORMAL = normalize((VIEW_MATRIX * vec4(n_world, 0.0)).xyz);
		EMISSION = (cool_alb * total_lit + shine + self_glow) * vis;
	}
}

void light() {
	// Underground caverns are sealed from outdoor sunlight/moonlight; all lighting comes from EMISSION.
}
