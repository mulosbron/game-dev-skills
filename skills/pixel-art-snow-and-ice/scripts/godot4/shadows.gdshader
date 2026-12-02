shader_type canvas_item;
render_mode blend_mul;
// Turns cast shadows cooler blue as winter advances.
// Lerp shade from summer (0.56, 0.62, 0.74) to winter (0.66, 0.74, 0.92).

uniform vec3 shade = vec3(0.56, 0.62, 0.74);

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	COLOR = vec4(mix(vec3(1.0), shade, c.a), 1.0);
}
