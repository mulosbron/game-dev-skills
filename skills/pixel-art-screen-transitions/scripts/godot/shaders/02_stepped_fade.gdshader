shader_type canvas_item;
render_mode unshaded;

uniform float progress : hint_range(0.0, 1.0) = 0.0;
uniform int steps : hint_range(1, 32) = 4;

void fragment() {
	float bands = float(max(steps, 1));
	float opacity = floor(progress * bands) / bands;
	COLOR = vec4(0.0, 0.0, 0.0, opacity);
}
