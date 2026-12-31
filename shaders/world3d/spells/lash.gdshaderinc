// When the whip of Flamestrike comes by, and where it is (flame_lash.gd has the same sums).
uniform float reach = 4.5;
uniform float arc = 2.44;
uniform float yaw = 0.0;
uniform float wake = 0.1;
uniform float sweep = 0.34;
uniform float lag = 0.1;

float when(float a, float r) {
	float p = clamp(0.5 - a / arc, 0.0, 1.0);
	return wake + sweep * (1.0 - pow(1.0 - p, 0.62)) + lag * pow(r / reach, 2.0);
}

float where_at(float t) {
	float p = 1.0 - pow(1.0 - clamp((t - wake) / sweep, 0.0, 1.0), 1.613);
	return arc * (0.5 - p);
}
