// Window rule for occluders drawn at 1 world unit per art pixel.
// Cells near `target` are dropped in a 4x4 ordered (Bayer) pattern; the rest of
// the sprite is untouched. soft = 0 gives a hard cutout; keep > 0 leaves a fixed
// share of the pattern inside the hole (dithered fade).
// Set every uniform on this sprite's own material, never as a global.
shader_type canvas_item;

uniform vec2 target = vec2(0.0);       // character center, world pixels
uniform float amount : hint_range(0.0, 1.0) = 0.0;
uniform float radius = 18.0;           // fully clear radius, art pixels
uniform float soft = 16.0;             // dithered ring width; 0 = hard edge
uniform float keep : hint_range(0.0, 1.0) = 0.0;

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
	vec2 cell = floor(world_pos);
	float dist = length(cell + vec2(0.5) - target);
	float reach = (radius + soft) * amount;
	float solid = soft > 0.0 ? clamp((dist - reach) / soft + 1.0, 0.0, 1.0) : step(reach, dist);
	if (max(solid, keep) <= ordered_step(cell)) {
		discard;
	}
}
