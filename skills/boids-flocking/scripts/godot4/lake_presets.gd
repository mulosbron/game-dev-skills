class_name LakePresets
extends RefCounted

## Reference presets for 10 px swallows and 11 px fish in a 480x268 scene
## (visible viewport x: 20..404, y: 30..246, water surface y: 173).


static func swallows() -> Dictionary:
	return {
		"name": "swallows",
		"count": 24,
		"radius": 30.0,
		"sep_radius": 12.0,
		"w_sep": 1.5,
		"w_ali": 0.9,
		"w_coh": 0.4,
		"w_goal": 2.4,
		"w_walls": 2.6,
		"w_flee": 0.0,
		"vmin": 25.0,
		"vmax": 200.0,
		"acc": 500.0,
		"slack": 22.0,
		"a": 160.0,
		"period": 6.0,
		"b": 28.0,
		"c": 20.0,
		"cx": 255.0,
		"cy": 106.0,
		"lag_l": 1.34,
		"wander": 4.0,
		"margin": 6.0,
		"wall_y_max": 165.0,
		"flip_vx": 6.0,
	}


static func fish() -> Dictionary:
	return {
		"name": "fish",
		"count": 20,
		"radius": 34.0,
		"sep_radius": 12.0,
		"w_sep": 1.8,
		"w_ali": 2.5,
		"w_coh": 0.7,
		"w_goal": 1.3,
		"w_walls": 3.0,
		"w_flee": 3.5,
		"flee_radius": 40.0,
		"vmin": 25.0,
		"vmax": 56.0,
		"acc": 200.0,
		"slack": 16.0,
		"a": 95.0,
		"period": 12.0,
		"b": 9.0,
		"c": 0.0,
		"cx": 285.0,
		"cy": 206.0,
		"lag_l": 1.5,
		"wander": 1.5,
		"margin": 9.0,
		"wall_x_min": 172.0,
		"wall_x_max": 398.0,
		"wall_y_min": 184.0,
		"wall_y_max": 230.0,
		"flip_vx": 6.0,
	}


static func scaled(preset: Dictionary, scale_factor: float) -> Dictionary:
	var out := preset.duplicate(true)
	for key in ["radius", "sep_radius", "vmin", "vmax", "acc", "slack", "a", "b", "c", "wander", "margin", "flee_radius", "flip_vx"]:
		if out.has(key):
			out[key] = float(out[key]) * scale_factor
	return out
