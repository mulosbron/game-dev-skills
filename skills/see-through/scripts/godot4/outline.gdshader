// outline.gdshader: draws only the edge pixels of a sprite's shape in one color. Used for the outline copy of the character.
// An edge pixel is an opaque pixel with a transparent pixel above, below, left or right of it.
// NOTE: Every frame in the character's sprite sheet must have at least a 1 px transparent border.
shader_type canvas_item;

uniform vec4 color : source_color = vec4(0.98, 0.98, 0.941, 1.0);

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	float inside = step(0.5, texture(TEXTURE, UV).a);
	float around = min(
		min(texture(TEXTURE, UV + vec2(px.x, 0.0)).a, texture(TEXTURE, UV - vec2(px.x, 0.0)).a),
		min(texture(TEXTURE, UV + vec2(0.0, px.y)).a, texture(TEXTURE, UV - vec2(0.0, px.y)).a)
	);
	COLOR = vec4(color.rgb, inside * (1.0 - step(0.5, around)) * color.a);
}
