// Same window rule as see_through.gdshader for scenes where one art pixel spans
// `pixel_scale` world units (sprite scaled up in the editor). The Bayer grid and
// the radii stay in art pixels, so the pattern keeps the art's pixel size.
shader_type canvas_item;

uniform vec2 target = vec2(0.0);       // character center, world units
uniform float amount : hint_range(0.0, 1.0) = 0.0;
uniform float radius = 18.0;           // art pixels
uniform float soft = 16.0;             // art pixels; 0 = hard edge
uniform float keep : hint_range(0.0, 1.0) = 0.0;
uniform float pixel_scale = 1.0;       // world units per art pixel

varying vec2 world_pos;

float ordered_step(vec2 cell) {
	int x = int(mod(cell.x, 4.0));
	int y = int(mod(cell.y, 4.0));
	int row0[4] = int[](0, 8, 2, 10);
	int row1[4] = int[](12, 4, 14, 6);
	int row2[4] = int[](3, 11, 1, 9);
	int row3[4] = int[](15, 7, 13, 5);
	int v = y == 0 ? row0[x] : (y == 1 ? row1[x] : (y == 2 ? row2[x] : row3[x]));
	return (float(v) + 0.5) / 16.0;
}

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	float s = max(pixel_scale, 0.0001);
	vec2 cell = floor(world_pos / s);
	float dist = length(cell + vec2(0.5) - target / s);
	float reach = (radius + soft) * amount;
	float solid = soft > 0.0 ? clamp((dist - reach) / soft + 1.0, 0.0, 1.0) : step(reach, dist);
	if (max(solid, keep) <= ordered_step(cell)) {
		discard;
	}
}
