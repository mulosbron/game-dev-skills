// Bends a sprite by sliding whole pixel rows sideways.
// The bottom row never moves; the top row moves by `lean` pixels; rows in between
// follow a quadratic curve, so trunks, grass blades and reeds bend instead of tilting.
// Give the sprite some transparent margin on the side it bends toward.
shader_type canvas_item;

uniform float lean = 0.0; // pixels of slide at the top row (set from script)

varying vec4 modulate;

void vertex() {
	modulate = COLOR;
}

void fragment() {
	vec2 texel = TEXTURE_PIXEL_SIZE;
	float rows = 1.0 / texel.y;
	float row = floor(UV.y * rows);
	float height = clamp((rows - 1.0 - row) / max(rows - 1.0, 1.0), 0.0, 1.0);
	float slide = round(lean * height * height);
	vec2 src = vec2(UV.x - slide * texel.x, UV.y);
	if (src.x < 0.0 || src.x > 1.0) {
		COLOR = vec4(0.0);
	} else {
		COLOR = texture(TEXTURE, src) * modulate;
	}
}
