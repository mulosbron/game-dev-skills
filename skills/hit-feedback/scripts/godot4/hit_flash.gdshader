shader_type canvas_item;

uniform float flash : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	COLOR.rgb += (vec3(1.0) - COLOR.rgb) * flash;
}
