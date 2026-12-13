shader_type canvas_item;
// Put on a Sprite2D whose texture is the map from ShoreDistance.bake(), drawn under
// the land layer. Keep its texture filter on Nearest so bands stay on the pixel grid.
// Python reference: tools/water_shorelines.py (render_water_frame).

uniform float max_dist = 32.0;    // must equal ShoreDistance.MAX_DIST
uniform vec4 deep : source_color = vec4(0.110, 0.290, 0.502, 1.0);
uniform vec4 mid : source_color = vec4(0.133, 0.384, 0.588, 1.0);
uniform vec4 shallow : source_color = vec4(0.204, 0.549, 0.690, 1.0);
uniform vec4 shoal : source_color = vec4(0.376, 0.745, 0.769, 1.0);
uniform vec4 wave : source_color = vec4(0.588, 0.839, 0.855, 1.0);
uniform vec4 foam : source_color = vec4(0.925, 0.965, 0.957, 1.0);

uniform float shoal_dist = 5.0;
uniform float shallow_dist = 13.0;
uniform float mid_dist = 26.0;
uniform float wave_spacing = 11.0;
uniform float wave_speed = 4.4;      // px per second, toward the coast
uniform float wave_thickness = 1.6;
uniform float wave_min_dist = 4.0;
uniform float wave_max_dist = 20.0;
uniform float foam_base = 2.2;
uniform float foam_amp = 1.1;
uniform float foam_freq = 2.5;
uniform bool waves_on = true;
uniform bool foam_on = true;
uniform bool flat_water = false;
uniform float time_override = -1.0;  // >= 0 freezes the clock (screenshots, tests)

void fragment() {
	float t = time_override >= 0.0 ? time_override : TIME;
	float d = texture(TEXTURE, UV).r * max_dist;
	vec4 col = deep;
	if (!flat_water) {
		if (d < mid_dist) {
			col = mid;
		}
		if (d < shallow_dist) {
			col = shallow;
		}
		if (d < shoal_dist) {
			col = shoal;
		}
		if (waves_on && d > wave_min_dist && d < wave_max_dist
				&& mod(d + t * wave_speed, wave_spacing) < wave_thickness) {
			col = wave;
		}
		if (foam_on && d < foam_base + foam_amp * sin(t * foam_freq)) {
			col = foam;
		}
	}
	COLOR = col;
}
