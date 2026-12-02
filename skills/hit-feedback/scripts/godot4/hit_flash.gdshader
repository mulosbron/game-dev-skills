// hit_flash.gdshader: turns a sprite pure white while keeping its shape. flash 0 = normal, 1 = white.
shader_type canvas_item;

uniform float flash : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec4 c = COLOR;   // COLOR already holds the texture color (times modulate)
	COLOR = vec4(mix(c.rgb, vec3(1.0), flash), c.a);
}
