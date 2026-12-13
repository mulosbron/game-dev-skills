shader_type canvas_item;

uniform int effect = 0;
uniform vec4 paint : source_color = vec4(1.0);
uniform int radius : hint_range(0, 6) = 0;
uniform vec2 local_middle = vec2(0.0);
uniform vec2 uv_start = vec2(0.0);
uniform vec2 uv_end = vec2(1.0);
varying vec4 sprite_color;

void vertex() {
	sprite_color = COLOR;
	vec2 uv_side = sign(UV - (uv_start + uv_end) * 0.5);
	VERTEX += sign(VERTEX - local_middle) * float(radius);
	UV += uv_side * TEXTURE_PIXEL_SIZE * float(radius);
}

bool is_inside(vec2 uv) {
	return all(greaterThanEqual(uv, uv_start)) && all(lessThan(uv, uv_end));
}

void fragment() {
	vec4 base = is_inside(UV) ? texture(TEXTURE, UV) : vec4(0.0);
	if (effect == 1 && dot(base.rgb, vec3(0.3, 0.59, 0.11)) > 60.0 / 255.0 + 0.01) {
		base.rgb = mix(base.rgb, paint.rgb, 0.6);
	} else if (effect == 2) {
		base.rgb = paint.rgb;
	} else if (effect == 3 && base.a <= 0.0) {
		float nearby = 0.0;
		float shell = 0.0;
		for (int x = -6; x <= 6; x++) {
			for (int y = -6; y <= 6; y++) {
				int steps = abs(x) + abs(y);
				if (steps > radius) {
					continue;
				}
				vec2 lookup = UV + vec2(float(x), float(y)) * TEXTURE_PIXEL_SIZE;
				float coverage = is_inside(lookup) ? texture(TEXTURE, lookup).a : 0.0;
				if (steps == radius) {
					shell = max(shell, coverage);
				} else {
					nearby = max(nearby, coverage);
				}
			}
		}
		base = vec4(paint.rgb, paint.a * shell * (1.0 - nearby));
	}
	COLOR = base * sprite_color;
}
