shader_type spatial;
// AAA Diablo 4 / Path of Exile 2 Ultra-Transparent Glass-Crystal Mage Armour Dome (CombatFx, S5-22, v3).
// Keeps the Hero 97% crystal-clear inside, showing only a whisper-thin sapphire Fresnel crystal rim,
// subtle screen-space glass edge refraction, and a delicate shimmering hexagonal arcane weave!
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled, fog_disabled;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear_mipmap, repeat_disable;
uniform vec3 core_color : source_color = vec3(0.90, 0.97, 1.0);
uniform vec3 mid_color : source_color = vec3(0.36, 0.72, 1.0);
uniform vec3 edge_color : source_color = vec3(0.12, 0.34, 0.86);

instance uniform float power = 1.0;
instance uniform float life_u = 0.0;
instance uniform float age = 0.0;
instance uniform float phase = 0.0;

varying vec3 v_obj;
varying vec3 v_wpos;
varying vec3 v_wnrm;

float hex_edge(vec2 p) {
	p *= vec2(1.0, 1.1547005);
	vec2 r = vec2(1.0, 1.7320508);
	vec2 h = r * 0.5;
	vec2 a = mod(p, r) - h;
	vec2 b = mod(p - h, r) - h;
	vec2 gv = dot(a, a) < dot(b, b) ? a : b;
	return 0.5 - max(abs(gv.x), dot(abs(gv), normalize(r)));
}

void vertex() {
	v_obj = VERTEX;
	float breath = 1.0 + 0.012 * sin(age * 3.8 + VERTEX.y * 4.5 + phase * 6.283);
	vec3 pos = VERTEX * breath;
	VERTEX = pos;
	v_wpos = (MODEL_MATRIX * vec4(pos, 1.0)).xyz;
	v_wnrm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
}

void fragment() {
	vec3 wn = normalize(v_wnrm);
	vec3 vw = normalize(CAMERA_POSITION_WORLD - v_wpos);
	float ndv = clamp(dot(wn, vw), 0.0, 1.0);
	float fres = pow(1.0 - ndv, 3.2);
	float rim_sharp = pow(1.0 - ndv, 5.4);

	float h = clamp(v_obj.y * 0.5 + 0.5, 0.0, 1.0);
	float u = clamp(life_u, 0.0, 1.0);
	float t = age + phase * 8.3;

	// Fast clean cast-up sweep from feet -> crown in first 0.22s, then STAYS steadily for full duration!
	float build_h = clamp(age / 0.24, 0.0, 1.0);
	if (h > build_h + 0.03) {
		discard;
	}
	float build_front = exp(-pow((h - build_h) * 16.0, 2.0)) * (1.0 - smoothstep(0.20, 0.34, age));

	// Subtle spherical hex lattice visible primarily along grazing rim & gentle scan wave!
	float ang = atan(v_obj.z, v_obj.x);
	vec2 hex_uv = vec2(ang * 3.50, asin(clamp(v_obj.y, -0.99, 0.99)) * 5.2);
	float hd = hex_edge(hex_uv);
	float hex_line = 1.0 - smoothstep(0.012, 0.048, hd);

	// Gentle harmonic upward ripple every ~2.2s
	float scan_y = fract(t * 0.42 + phase);
	float scan = exp(-pow((h - scan_y) * 11.0, 2.0)) * 0.55;
	float base_ground = smoothstep(0.02, 0.14, h);
	float dissolve = 1.0 - smoothstep(0.95, 1.0, u);

	// Subtle optical glass refraction right along the curved outer shell!
	vec3 vn = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);
	vec2 refr_uv = clamp(SCREEN_UV + vn.xy * 0.012 * fres, vec2(0.002), vec2(0.998));
	vec3 bg = texture(screen_tex, refr_uv).rgb;

	float hex_vis = hex_line * (0.04 + 0.78 * fres + 0.55 * scan + 0.95 * build_front);
	float rim_e = (fres * 0.72 + rim_sharp * 1.15 + hex_vis * 0.62 + build_front * 1.35) * dissolve * base_ground;

	vec3 ward_col = mix(edge_color * 1.25, mid_color * 1.75, smoothstep(0.08, 0.62, rim_e));
	ward_col = mix(ward_col, core_color * 2.25, smoothstep(0.75, 1.35, rim_sharp * 1.1 + build_front));

	// Ultra-clean glass transparency: almost 0% opacity in center, crisp glowing rim at silhouette!
	float alpha = clamp((0.025 + 0.42 * fres + 0.22 * hex_vis + 0.35 * build_front) * dissolve * base_ground, 0.0, 0.62);
	ALBEDO = mix(bg, bg + ward_col * rim_e * power, clamp(alpha * 1.8, 0.0, 1.0));
	ALPHA = alpha;
}
