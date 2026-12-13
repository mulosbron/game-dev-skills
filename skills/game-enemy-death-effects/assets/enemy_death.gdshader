shader_type canvas_item;
// Sprite shader for scripts/godot/enemy_death.gd: white flash, ghost tint,
// floor clipping, pixel dissolve and opacity. Defaults leave the sprite untouched.

uniform float flash = 0.0;
uniform float ghost = 0.0;
uniform float opacity = 1.0;
uniform bool clip_floor = false;
uniform float floor_y = 0.0;          // world space
uniform float threshold = -1.0;       // dissolve sweep, -0.12 to 1.12
uniform vec2 hit_point = vec2(0.0);   // texture pixels
uniform float dist_min = 0.0;
uniform float dist_max = 1.0;

varying float world_y;

void vertex() {
	world_y = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).y;
}

// Same integer hash as enemy_death.gd, so embers leave from the pixels that burn.
float hash01(ivec2 p) {
	int h = (p.x * 374761393 + p.y * 668265263) & 0x7fffffff;
	h = ((h ^ (h >> 13)) * 1274126177) & 0x7fffffff;
	return float(h % 100000) / 100000.0;
}

void fragment() {
	vec4 col = texture(TEXTURE, UV);
	if (col.a <= 0.0 || (clip_floor && world_y >= floor_y)) {
		discard;
	}
	if (threshold > -0.5) {
		ivec2 p = ivec2(floor(UV / TEXTURE_PIXEL_SIZE));
		float noise = 0.85 * hash01(p / 3 + ivec2(17, 31)) + 0.15 * hash01(p);
		float reach = (distance(vec2(p), hit_point) - dist_min) / max(dist_max - dist_min, 1e-5);
		float v = 0.3 * noise + 0.7 * reach;
		if (v <= threshold) {
			discard;
		}
		if (v <= threshold + 0.035) {
			col.rgb = vec3(1.0);
		} else if (v <= threshold + 0.075) {
			col.rgb = vec3(200.0 / 255.0);
		}
	}
	float light = dot(col.rgb, vec3(0.299, 0.587, 0.114));
	vec3 pale = vec3(110.0, 150.0, 190.0) / 255.0 + light * vec3(0.55, 0.45, 0.30);
	col.rgb = mix(col.rgb, pale, ghost);
	col.rgb = mix(col.rgb, vec3(1.0), flash);
	col.a *= opacity;
	COLOR = col;
}
