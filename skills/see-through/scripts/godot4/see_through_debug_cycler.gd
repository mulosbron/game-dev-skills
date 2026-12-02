# see_through_debug_cycler.gd: Press F8 (configurable) to cycle all 6 see-through presets + OFF
# across all occluders in the `see_through_occluders` group.
extends Node

@export var cycle_key := KEY_F8
@export var occluder_group := &"see_through_occluders"

const PRESETS := [
	{"name": "FADE (40%)", "mode": 0, "fade_to": 0.4, "keep": 0.0},
	{"name": "DITHER (clear 18, soft 16)", "mode": 1, "clear_radius": 18.0, "soft": 16.0, "keep": 0.0},
	{"name": "DITHERED_FADE (keep 0.375)", "mode": 1, "clear_radius": 18.0, "soft": 16.0, "keep": 0.375},
	{"name": "CUTOUT (hole 22)", "mode": 2, "hole_radius": 22.0, "keep": 0.0},
	{"name": "SILHOUETTE_LIGHT", "mode": 3, "silhouette": Color8(118, 214, 255)},
	{"name": "SILHOUETTE_DARK", "mode": 3, "silhouette": Color8(38, 42, 58)},
	{"name": "OUTLINE (near white)", "mode": 4, "outline": Color8(250, 250, 240)},
	{"name": "NONE (fade_to 1.0)", "mode": 0, "fade_to": 1.0, "keep": 0.0},
]

var _index := 0

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == cycle_key:
		_index = (_index + 1) % PRESETS.size()
		_apply_preset(PRESETS[_index])

func _apply_preset(p: Dictionary) -> void:
	for node in get_tree().get_nodes_in_group(occluder_group):
		node.mode = p["mode"]
		if p.has("fade_to"):
			node.fade_to = p["fade_to"]
		if p.has("clear_radius"):
			node.clear_radius = p["clear_radius"]
		if p.has("soft"):
			node.soft = p["soft"]
		if p.has("keep"):
			node.keep = p["keep"]
		if p.has("hole_radius"):
			node.hole_radius = p["hole_radius"]
		if p.has("silhouette"):
			node.silhouette = p["silhouette"]
		if p.has("outline"):
			node.outline = p["outline"]
	print("[SeeThrough Debug] Switched to: ", p["name"])
