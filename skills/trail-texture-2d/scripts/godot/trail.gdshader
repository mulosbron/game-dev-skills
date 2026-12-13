shader_type canvas_item;
render_mode unshaded, blend_disabled;
// One step of the shared trail canvas (see trail_canvas.gd): take last frame's
// canvas, follow the camera scroll, fade it, then stamp this frame's dots.

uniform sampler2D prev : filter_nearest, repeat_disable;
uniform vec2 size = vec2(160.0, 104.0);
uniform vec2 scroll = vec2(0.0);
uniform float fade = 0.011764706;   // 3 / 255 per frame
uniform int count = 0;
uniform vec4 dots[16];              // x, y in canvas px, then x and y radius
uniform float peaks[16];

float carried(vec2 cell) {
	vec2 from = cell + scroll;
	if (any(lessThan(from, vec2(0.0))) || any(greaterThanEqual(from, size))) {
		return 0.0;
	}
	return max(texture(prev, from / size).r - fade, 0.0);
}

void fragment() {
	vec2 cell = floor(UV * size) + 0.5;
	float value = carried(cell);
	for (int i = 0; i < min(count, 16); i++) {
		vec2 d = (cell - 0.5 - dots[i].xy) / max(dots[i].zw, vec2(0.001));
		value = max(value, min(peaks[i] * exp(-dot(d, d)), 1.0));
	}
	COLOR = vec4(vec3(value), 1.0);
}
