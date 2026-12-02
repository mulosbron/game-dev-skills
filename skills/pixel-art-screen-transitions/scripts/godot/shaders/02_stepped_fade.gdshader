shader_type canvas_item;
// Stepped fade: the same blend to black, in a few hard steps instead of a smooth ramp.
uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform int steps = 4;                                   // 4: 25%, 50%, 75% black, then all black

void fragment() {
	COLOR = vec4(0.0, 0.0, 0.0, floor(progress * float(steps)) / float(steps));
}
