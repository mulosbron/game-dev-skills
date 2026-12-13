// Outline ghost: draws only the character's edge texels (opaque texels with at
// least one empty 4-neighbour). Texels past the frame edge count as empty, so pad
// sprite-sheet frames by 1 px or the edge test reads the next frame.
shader_type canvas_item;

uniform vec4 color : source_color = vec4(1.0);

float in_frame(vec2 uv) {
	return (uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0) ? 0.0 : 1.0;
}

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	vec2 r = UV + vec2(px.x, 0.0);
	vec2 l = UV - vec2(px.x, 0.0);
	vec2 d = UV + vec2(0.0, px.y);
	vec2 u = UV - vec2(0.0, px.y);
	float neighbours = min(
		min(texture(TEXTURE, r).a * in_frame(r), texture(TEXTURE, l).a * in_frame(l)),
		min(texture(TEXTURE, d).a * in_frame(d), texture(TEXTURE, u).a * in_frame(u)));
	bool solid_here = texture(TEXTURE, UV).a >= 0.5;
	COLOR = (solid_here && neighbours < 0.5) ? color : vec4(0.0);
}
