shader_type canvas_item;
render_mode unshaded, blend_mul;

uniform float cool_amount : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec3 summer = vec3(0.56, 0.62, 0.74);
	vec3 winter = vec3(0.66, 0.74, 0.92);
	// Transparent pixels multiply by 1.0 and leave the backdrop unchanged.
	vec3 multiplier = mix(vec3(1.0), mix(summer, winter, cool_amount), COLOR.a);
	COLOR = vec4(multiplier, 1.0);
}
