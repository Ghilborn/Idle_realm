shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Hexagonal Runic Arcane Shield Dome Shader (CombatFx, S5-22).
// Ultra-clean translucent center (Hero stays 100% crisp inside!) with glowing Fresnel crystal rim,
// crisp hexagonal energy-lattice lines, rising harmonic protective shimmer wave, and vertical
// cast-up materialize sweep from feet to crown!
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

uniform vec3 core_color : source_color = vec3(0.90, 0.97, 1.0);
uniform vec3 mid_color : source_color = vec3(0.40, 0.72, 1.0);
uniform vec3 edge_color : source_color = vec3(0.14, 0.34, 0.85);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;

// Clean procedural hexagonal lattice distance in 2D
float hex_edge(vec2 p) {
	p *= vec2(1.0, 1.1547005);
	vec2 r = vec2(1.0, 1.7320508);
	vec2 h = r * 0.5;
	vec2 a = mod(p, r) - h;
	vec2 b = mod(p - h, r) - h;
	vec2 gv = dot(a, a) < dot(b, b) ? a : b;
	float edge_d = 0.5 - max(abs(gv.x), dot(abs(gv), normalize(r)));
	return edge_d;
}

void vertex() {
	v_obj = VERTEX;
	// Subtle harmonic breathing along surface normal
	float breath = 1.0 + 0.015 * sin(age * 4.5 + VERTEX.y * 5.0 + phase * 6.283);
	vec3 pos = VERTEX * breath;
	VERTEX = pos;
	v_wpos = (MODEL_MATRIX * vec4(pos, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 2.4);
	float rim_sharp = pow(1.0 - ndv, 4.2);

	float h = clamp(v_obj.y * 0.5 + 0.5, 0.0, 1.0); // 0 = base, 1 = crown
	float u = clamp(life_u, 0.0, 1.0);
	float t = age + phase * 8.3;

	// Vertical materialize sweep from feet -> crown in first 0.14 of life!
	float build_h = smoothstep(0.0, 0.14, u);
	if (h > build_h + 0.04) {
		discard;
	}
	float build_front = exp(-pow((h - build_h) * 14.0, 2.0)) * (1.0 - smoothstep(0.12, 0.22, u));

	// Spherical hex grid mapping (clean seamless wrap around dome!)
	float ang = atan(v_obj.z, v_obj.x);
	vec2 hex_uv = vec2(ang * 2.8648, asin(clamp(v_obj.y, -0.99, 0.99)) * 4.2);
	float hd = hex_edge(hex_uv);
	float hex_line = 1.0 - smoothstep(0.018, 0.068, hd);

	// Sweeping upward protective shimmer band + subtle energy pulse
	float scan_y = fract(t * 0.55 + phase);
	float scan = exp(-pow((h - scan_y) * 9.5, 2.0));
	float pulse = 0.86 + 0.14 * sin(t * 5.5 + h * 4.0);

	// Soft fade near bottom skirt so it kisses the ground rune ring seamlessly
	float base_ground = smoothstep(0.02, 0.16, h);
	float base_glow = exp(-h * 11.0) * 0.85;
	float dissolve = 1.0 - smoothstep(0.84, 1.0, u);
	float hex_vis = hex_line * (0.28 + 0.95 * fres + 0.72 * scan + 0.95 * build_front);

	float energy = (fres * 0.92 + rim_sharp * 1.15 + hex_vis * 0.88 + scan * 0.34 + build_front * 1.55 + base_glow * 0.65) * pulse * dissolve * base_ground;
	vec3 col = mix(edge_color * 1.45, mid_color * 2.05, smoothstep(0.10, 0.65, energy));
	col = mix(col, core_color * 2.85, smoothstep(0.72, 1.35, rim_sharp * 1.1 + hex_vis * 0.65 + build_front * 1.2));

	// Keep interior ultra-translucent (ALPHA ~ 0.08..0.38) so the Hero inside reads with AAA clarity!
	float tint_a = clamp((0.06 + 0.30 * fres + 0.16 * hex_vis) * dissolve * base_ground, 0.0, 0.44);
	ALBEDO = col * energy * power;
	ALPHA = tint_a;
	PREMUL_ALPHA_FACTOR = 1.0;
}
