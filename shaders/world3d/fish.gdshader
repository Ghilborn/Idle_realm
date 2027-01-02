shader_type spatial;
// The fish of the waters (FishLayer), all kinds in one draw: the net has no shape of its own, each corner of a triangle takes its place out of `bodies` (three rows for each kind:
// place and part; which way it looks; where on the skins). A body is 1 long, its nose to +z. Parts: 0 the body, 0.5 a fin on its ridges or its tail, 1 a fin at its sides; 2 more: it lies
// on its side; 4 more: it is as long as an eel. INSTANCE_CUSTOM: the beat of its tail (radians), how hard, which way it is bent, how much of it is there. Instance colour: water over its middle, which water, which kind,
// 1 = it leaps. Drawn after the sheets of water, so it puts the water over itself: tone, light that dances on its back, and the glitter of the face that hides it here and there.
render_mode ambient_light_disabled, blend_mix, depth_draw_always, cull_disabled, shadows_disabled;
global uniform vec3 w3_sky;
global uniform vec3 w3_sun;
global uniform vec3 w3_sun_dir;
global uniform vec4 w3_grid_rect;
global uniform sampler2D w3_grid : filter_linear, repeat_disable;
uniform sampler2D skins : source_color, filter_linear_mipmap_anisotropic, repeat_disable;
uniform sampler2D foam : filter_linear_mipmap, repeat_enable;
uniform sampler2D bodies : filter_nearest, repeat_disable;
uniform vec4 waters[8];  // tone, how fast it hides what is in it
uniform vec2 glares[8];  // how much the glitter of its face hides them, how much brighter they are than the day (in black water)
varying vec3 at;
varying vec4 water;
varying vec3 up;
varying float there;
varying float under;
varying vec2 skin_at;
varying flat float part;
varying flat vec2 glare;

void vertex() {
	int row = int(COLOR.b + 0.5) * 3;
	vec4 body = texelFetch(bodies, ivec2(VERTEX_ID, row), 0);
	vec3 p = body.xyz;
	vec3 n = texelFetch(bodies, ivec2(VERTEX_ID, row + 1), 0).xyz;
	skin_at = texelFetch(bodies, ivec2(VERTEX_ID, row + 2), 0).xy;
	part = mod(body.a, 2.0);
	float u = 0.5 - p.z;  // 0 at the nose, 1 at the tip of the tail
	float beat = INSTANCE_CUSTOM.x;
	float hard = INSTANCE_CUSTOM.y;
	float bend = INSTANCE_CUSTOM.z;
	float wide = (0.018 + 0.105 * u * u) * hard;
	float curl = 5.2;
	if (body.a > 3.5) {  // (an eel winds all its length)
		curl = 9.0;
		wide = (0.014 + 0.055 * u) * (0.75 + 0.5 * hard);
	}
	float wave = sin(beat - u * curl) * wide;
	float lean = cos(beat - u * curl) * wide * curl - 0.21 * u * hard * sin(beat - u * curl);  // how it slopes there
	float arc = bend * (u - 0.32) * (u - 0.32) * 0.52;
	if (part > 0.75) {  // the fins at its sides row slowly
		p.y += abs(p.x) * 0.35 * sin(beat * 0.5 + 1.0) * (1.0 - 0.6 * hard);
	}
	float slope = lean - bend * (u - 0.32) * 1.04;
	if (mod(body.a, 4.0) > 1.9) {  // (a flat one lies on its side and waves up and down)
		p.y += wave;
		p.x -= arc;
		n = normalize(n + vec3(0.0, 0.0, 1.0) * n.y * lean);
	} else {
		p.x += wave - arc;
		n = normalize(n + vec3(0.0, 0.0, 1.0) * n.x * slope);
	}
	vec3 w = (MODEL_MATRIX * vec4(p, 1.0)).xyz;
	float wob = 0.010 * (1.0 - COLOR.a);  // the face above it bends the light
	w.x += sin(w.z * 7.0 + TIME * 2.3) * wob;
	w.z += sin(w.x * 6.0 - TIME * 1.9) * wob;
	at = w;
	up = normalize((MODEL_MATRIX * vec4(n, 0.0)).xyz);
	VERTEX = (inverse(MODEL_MATRIX) * vec4(w, 1.0)).xyz;
	NORMAL = n;
	int which = int(COLOR.g + 0.5);
	water = waters[which];
	glare = glares[which];
	there = INSTANCE_CUSTOM.w;
	under = COLOR.r + (MODEL_MATRIX * vec4(0.0, 0.0, 0.0, 1.0)).y - w.y;  // water over this part of it
}

void fragment() {
	float shown = smoothstep(0.03, -0.02, under);  // (what is out of the water)
	vec4 skin = texture(skins, skin_at);
	if (skin.a < 0.25) {
		discard;
	}
	vec3 n = normalize(up);
	const vec3 TO_CAMERA = vec3(0.6123724, 0.5, 0.6123724);
	if (dot(n, TO_CAMERA) < 0.0 && part > 0.25) {
		n = -n;
	}
	vec3 lamp = texture(w3_grid, (at.xz - w3_grid_rect.xy) * w3_grid_rect.z).rgb * w3_grid_rect.w;
	float sun = max(dot(n, -w3_sun_dir), 0.0);
	vec3 lit = w3_sky * (0.72 + 0.42 * n.y) + w3_sun * (0.16 + 0.85 * sun) + lamp * 0.7;
	float net = texture(foam, at.xz * 0.34 + vec2(TIME * 0.021, -TIME * 0.017)).r * texture(foam, at.zx * 0.29 - vec2(TIME * 0.016, TIME * 0.023)).r;
	lit += w3_sun * smoothstep(0.16, 0.42, net) * max(n.y, 0.0) * 0.55 * (1.0 - shown);
	vec3 col = skin.rgb * lit * mix(1.25 * glare.y, 0.82, shown);
	vec3 half_ = normalize(TO_CAMERA - w3_sun_dir);
	col += (w3_sun * 0.5 + w3_sky * 0.35) * pow(max(dot(n, half_), 0.0), 26.0) * 0.28 * step(part, 0.25);  // wet scales
	float alpha = skin.a;
	{
		float over = max(under, 0.0);
		float hid = 1.0 - exp(-over * water.a);
		col *= exp(-over * water.a * vec3(1.70, 0.32, 0.30));
		col = mix(col, water.rgb * (w3_sky * 1.3 + w3_sun * 0.42), hid);
		float glint = smoothstep(0.50, 0.74, texture(foam, at.xz * 0.21 + vec2(-TIME * 0.05, TIME * 0.033)).r * 0.6 + texture(foam, at.zx * 0.47 + TIME * 0.041).r * 0.4);
		alpha *= there * (1.0 - glare.x * glint * (1.0 - shown)) * mix(0.96, 0.80, hid);
		alpha *= part > 0.25 ? mix(0.80, 0.95, shown) : 1.0;
	}
	ALBEDO = vec3(0.0);
	EMISSION = col;
	ALPHA = alpha;
	ROUGHNESS = 1.0;
}
void light() {
}
